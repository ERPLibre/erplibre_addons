

# GPS Tracks

Stores a recorded GPS track as a geometry: a `geo.track` record holds one
line per piece of the track between a pause and a resume, in a PostGIS
column that the GeoEngine map views draw.

The module ships the model, its list, form, map and search views, and the
**GPS Tracks** action, map first. It adds no menu of its own:
`project_task_geo` and `crm_lead_geo` link tracks to tasks and opportunities
and put the menu under their reporting menus.

The list shows the **User** who recorded each track. The action opens on
**My tracks**, a filter the user removes or widens with **All tracks**; the
search view also filters on the start date, and groups by user or by day.

## Requirements

`base_geoengine` (OCA geospatial), hence **PostGIS** on the database server:
`base_geoengine` creates the extension at installation, which needs a
database user allowed to `CREATE EXTENSION`.

## The record

- `name`: name of the track.
- `geometry`: MultiLineString in EPSG:3857 (Web Mercator), the projection
  of the GeoEngine views.
- `geometry_lonlat`: the same lines as GeoJSON in WGS 84,
  `[longitude, latitude]`; the field to write.
- `distance_m`, `elapsed_s`, `moving_s`: distance and durations as
  recorded; shown in km and hours.
- `started_at`, `ended_at`: start and end of the recording.
- `point_count`: points recorded, before simplification.
- `simplify_m`: tolerance used to simplify the track before sending it, in
  metres; 0 = none.
- `client_uuid`: id of the track in the sending app, unique; a resend
  updates the same record.

## Writing a geometry

`base_geoengine` writes a value in the SRID of the field **without
reprojecting it**: longitude/latitude written straight into `geometry` would
be read as metres, and the track would land near (0, 0). A client therefore
writes `geometry_lonlat`, a GeoJSON `MultiLineString` in WGS 84; PostGIS
projects it to EPSG:3857 (`ST_Transform`) before it is stored. Read back,
`geometry_lonlat` gives the stored lines in WGS 84, 7 decimals.

The value is checked before PostGIS sees it, and refused with a validation
error otherwise:

- type `MultiLineString`, each line of at least 2 positions;
- each position 2 or 3 numbers: longitude, latitude, optional altitude
  (dropped);
- longitude in [-180, 180], latitude in ±85.05112878, the limit of Web
  Mercator.

Empty coordinates clear the geometry.

## The map

The map lists the tracks of the search in its left panel. A checkbox before
each name shows or hides the track on the map. **Show all** and **Hide all**
act on the tracks the panel lists, i.e. those matching the name typed in its
own search box. The choice lasts while the view is open: a new search or
filter shows every track again. Other GeoEngine maps are unchanged: this map
is its own view (`js_class="geo_track_geoengine"`).

Each track has its own colour, derived from its id, so it stays the same
from one visit to the next. The seven colours are dark enough to read on
OpenStreetMap, outlined in white, and stay distinct for the common forms of
colour blindness. The track form draws its line in that colour.

## Orphan tracks

`unlink_orphans()`, callable by RPC, deletes the tracks of the recordset that
no task or opportunity links to any more. A link to an archived record, or
to a record the caller cannot read, keeps the track. The deletion runs with
the caller's rights.

## Access rights

One group, **GPS Tracks / User** (`geo_track.group_geo_track_user`,
category **GPS Tracks**): its members read, create, edit and delete every
track, whoever recorded it. An internal user outside it has no access to
any track, cannot send one from the phone, and sees neither the **GPS
Tracks** menus nor the **Tracks** tab of tasks and opportunities.

- Administrators (`base.group_system`) hold it: the group is implied.
- Updating from an earlier version gives it to every internal user who
  already created a track, so a phone in service keeps sending its tracks.
  Any other user gets it from their user form.
- Portal and public users have no access.
