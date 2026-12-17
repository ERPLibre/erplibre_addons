# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json
import math

from odoo import api, fields, models
from odoo.exceptions import ValidationError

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
        from a task or an opportunity on the tracks they hold. The context
        is emptied, so the action's default My tracks filter does not hide
        the tracks of `self` that another user recorded.
        """
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "geo_track.action_geo_track"
        )
        action["domain"] = [("id", "in", self.ids)]
        action["context"] = {}
        return action

    def _geo_track_link_fields(self):
        """Names of the fields that link a track to another record.

        Empty here; each bridge module extends it with its inverse field.
        `unlink_orphans` deletes a track only when all of them are empty.
        """
        return []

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
