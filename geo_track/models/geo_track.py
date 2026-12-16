# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import functools
import json
import math

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.osv import expression

# Latitude limit of Web Mercator (EPSG:3857): beyond it the projected y
# grows without bound and reaches infinity at the poles.
WEB_MERCATOR_MAX_LAT = 85.05112878

# Projects a GeoJSON geometry in WGS 84 to the SRID of the `geometry` column
# and returns it as WKT, which the GeoMultiLine field accepts as written.
LONLAT_TO_3857_SQL = """
    SELECT ST_AsText(ST_Multi(ST_Force2D(ST_Transform(
        ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326), 3857))))
"""


def _is_finite_number(value):
    """Return whether `value` is an int or a float that a float can hold.

    A bool is not a number here. An int beyond the float range, which JSON
    allows, is not finite: math.isfinite raises OverflowError on it.
    """
    if isinstance(value, bool) or not isinstance(value, int | float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


class GeoTrack(models.Model):
    """A recorded GPS track: one line per piece between pause and resume.

    `geometry` holds the lines in EPSG:3857, the projection of the geoengine
    views. base_geoengine writes a value in the field's SRID without
    reprojecting it, so clients write `geometry_lonlat` instead: a GeoJSON
    MultiLineString in WGS 84 ([longitude, latitude]) that PostGIS projects.

    A user who is not an administrator reads their own tracks (the record
    rules), plus the tracks linked to a record they read through a link
    field whose manager group they hold (``_visible_domain``, applied by
    ``_apply_ir_rules`` and ``_check_access``). They write and delete only
    their own tracks.
    """

    _name = "geo.track"
    _description = "GPS track"
    _order = "started_at desc, id desc"

    name = fields.Char(required=True)
    geometry = fields.GeoMultiLine("Geometry")
    geometry_lonlat = fields.Text(
        "Geometry (GeoJSON, WGS 84)",
        compute="_compute_geometry_lonlat",
        inverse="_inverse_geometry_lonlat",
    )
    distance_m = fields.Float("Distance (m)")
    elapsed_s = fields.Float("Elapsed time (s)")
    moving_s = fields.Float("Moving time (s)")
    distance_km = fields.Float(
        "Distance (km)", digits=(16, 2), compute="_compute_units"
    )
    elapsed_hours = fields.Float("Elapsed time", compute="_compute_units")
    moving_hours = fields.Float("Moving time", compute="_compute_units")
    started_at = fields.Datetime("Started at")
    ended_at = fields.Datetime("Ended at")
    point_count = fields.Integer(
        "Points", help="Points recorded, before simplification."
    )
    simplify_m = fields.Integer(
        "Simplification (m)",
        help="Tolerance used to simplify the track before sending it; 0 = none.",
    )
    client_uuid = fields.Char(
        "Client id",
        copy=False,
        help="Id of the track in the app that sent it; makes a resend "
        "update the same record.",
    )

    # The unique constraint's index also serves searches on client_uuid,
    # so the field carries no index of its own.
    _sql_constraints = [
        (
            "client_uuid_uniq",
            "unique(client_uuid)",
            "A track with this client id already exists.",
        ),
    ]

    @api.depends("distance_m", "elapsed_s", "moving_s")
    def _compute_units(self):
        for rec in self:
            rec.distance_km = rec.distance_m / 1000
            rec.elapsed_hours = rec.elapsed_s / 3600
            rec.moving_hours = rec.moving_s / 3600

    @api.depends("geometry")
    def _compute_geometry_lonlat(self):
        """Read `geometry` back in WGS 84 as GeoJSON, 7 decimals (~1 cm).

        One query for the recordset; a record not yet in the database, or
        without geometry, gets False.
        """
        stored = self.filtered(lambda rec: isinstance(rec.id, int))
        values = {}
        if stored:
            stored.flush_recordset(["geometry"])
            self.env.cr.execute(
                """
                SELECT id, ST_AsGeoJSON(ST_Transform(geometry, 4326), 7)
                  FROM geo_track
                 WHERE id IN %s AND geometry IS NOT NULL
                """,
                [tuple(stored.ids)],
            )
            values = dict(self.env.cr.fetchall())
        for rec in self:
            rec.geometry_lonlat = values.get(rec.id, False)

    def _inverse_geometry_lonlat(self):
        for rec in self:
            rec.geometry = self._lonlat_to_wkt(rec.geometry_lonlat)

    def _lonlat_to_wkt(self, text):
        """Return the EPSG:3857 WKT of a WGS 84 GeoJSON MultiLineString.

        `text` is the GeoJSON string; falsy text or empty coordinates give
        False, which clears the geometry. The value is fully validated
        before PostGIS sees it, so a bad position raises ValidationError
        rather than a database error: type MultiLineString, each line of
        at least 2 positions, each position 2 or 3 finite numbers with the
        longitude in [-180, 180] and the latitude within Web Mercator.
        """
        if not text:
            return False
        try:
            geojson = json.loads(text)
        except (TypeError, ValueError) as error:
            raise ValidationError(
                self.env._("The track geometry is not valid JSON.")
            ) from error
        if not isinstance(geojson, dict) or geojson.get("type") != "MultiLineString":
            raise ValidationError(
                self.env._("The track geometry must be a GeoJSON MultiLineString.")
            )
        lines = geojson.get("coordinates")
        if not isinstance(lines, list):
            raise ValidationError(
                self.env._("The track geometry has no list of coordinates.")
            )
        if not lines:
            return False
        for line in lines:
            if not isinstance(line, list) or len(line) < 2:
                raise ValidationError(
                    self.env._("Each line of a track needs at least 2 positions.")
                )
            for position in line:
                self._check_position(position)
        self.env.cr.execute(
            LONLAT_TO_3857_SQL,
            [json.dumps({"type": "MultiLineString", "coordinates": lines})],
        )
        return self.env.cr.fetchone()[0]

    def _check_position(self, position):
        """Raise ValidationError unless `position` is [lon, lat(, alt)]."""
        if (
            not isinstance(position, list)
            or len(position) not in (2, 3)
            or not all(_is_finite_number(value) for value in position)
        ):
            raise ValidationError(
                self.env._(
                    "A track position must be 2 or 3 numbers: "
                    "longitude, latitude, optional altitude."
                )
            )
        lon, lat = position[0], position[1]
        if not -180 <= lon <= 180:
            raise ValidationError(
                self.env._("Longitude %(lon)s is outside [-180, 180].", lon=lon)
            )
        if not -WEB_MERCATOR_MAX_LAT <= lat <= WEB_MERCATOR_MAX_LAT:
            raise ValidationError(
                self.env._(
                    "Latitude %(lat)s is outside what Web Mercator can hold "
                    "(±%(max)s).",
                    lat=lat,
                    max=WEB_MERCATOR_MAX_LAT,
                )
            )

    def _map_action(self):
        """Return the GPS Tracks window action restricted to `self`.

        The map comes first in its view modes; the bridge modules open it
        from a task or an opportunity on the tracks they hold.
        """
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "geo_track.action_geo_track"
        )
        action["domain"] = [("id", "in", self.ids)]
        return action

    def _geo_track_link_fields(self):
        """Names of the fields that link a track to another record.

        Empty here; each bridge module extends it with its inverse field.
        `unlink_orphans` deletes a track only when all of them are empty.
        """
        return []

    @api.model
    def _geo_track_manager_links(self):
        """Return the ``(link field, manager group)`` pairs of the bridges.

        Empty here; a bridge module adds its inverse field with the group
        that its record rule lets read the linked tracks. A pair grants a
        reader the tracks of the records they read through that field, and
        only when they hold that group.
        """
        return []

    @api.model
    def _visible_domain(self):
        """Return the domain of the tracks the current user may read.

        Their own tracks, plus, for each pair of
        ``_geo_track_manager_links`` whose group the user holds, the tracks
        linked to a record the user reads: the right side is the query of
        the linked model's ``_search``, which applies its record rules
        (company, private tasks...) as a SQL subquery. Archived records
        count. A link field whose group the user lacks adds nothing, even
        when the linked record is readable, and so does a model the user
        has no read access to.
        """
        domain = [("create_uid", "=", self.env.uid)]
        for field_name, group in self._geo_track_manager_links():
            if not self.env.user.has_group(group):
                continue
            comodel = self.env[self._fields[field_name].comodel_name]
            if not comodel.has_access("read"):
                continue
            readable = comodel.with_context(active_test=False)._search([])
            domain = expression.OR([domain, [(field_name, "in", readable)]])
        return domain

    def _apply_ir_rules(self, query, mode="read"):
        """Add ``_visible_domain`` to the record rules of a non-administrator.

        The record rules are evaluated in sudo, so a manager rule on a link
        field alone would pass the tracks of a record the reader cannot
        read; ``_visible_domain`` keeps only the records they read. Every
        query on tracks goes through here: ``_search`` (``search``,
        ``search_read``, ``search_count``, ``read_group``) and the read of a
        Many2many listing tracks on a task or an opportunity. The own tracks
        are in the domain, so writing and deleting stay limited to them by
        the rules, whatever ``mode``.
        """
        super()._apply_ir_rules(query, mode=mode)
        if not self.env.su and not self.env.is_system():
            expression.expression(
                self._visible_domain(), self.sudo(), self._table, query
            )

    def _check_access(self, operation):
        """Refuse, beyond the record rules, the tracks a search hides.

        ``check_access`` and ``has_access`` on named tracks test the rules
        in sudo, without ``_apply_ir_rules``: the tracks of ``self`` that a
        search by id does not return are forbidden here.
        """
        result = super()._check_access(operation)
        if result or not any(self._ids) or self.env.is_system():
            return result
        forbidden = self - self.search([("id", "in", self.ids)])
        if forbidden:
            return forbidden, functools.partial(
                self.env["ir.rule"]._make_access_error, operation, forbidden
            )
        return None

    def unlink_orphans(self):
        """Delete the tracks of `self` that no record links to any more.

        Links are read as superuser and including archived records, so a
        link the caller cannot see, or to an archived record, keeps the
        track. The deletion runs with the caller's rights. Ids already
        deleted are ignored. Returns the deleted ids, sorted.

        The caller's unlink right is checked first, so a user without it
        learns nothing about which ids exist or are orphans.
        """
        tracks = self.exists()
        tracks.check_access("unlink")
        link_fields = self._geo_track_link_fields()
        probe = tracks.sudo().with_context(active_test=False)
        orphan_ids = sorted(
            track.id
            for track in probe
            if not any(track[field] for field in link_fields)
        )
        self.browse(orphan_ids).unlink()
        return orphan_ids
