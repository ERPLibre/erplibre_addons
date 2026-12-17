

# GPS Tracks on Opportunities

Links GPS tracks (`geo.track`, module `geo_track`) to CRM leads and
opportunities. A track may belong to several opportunities, and to a task
through `project_task_geo`: the link is a many-to-many, `crm.lead.geo_track_ids`
on one side and `geo.track.lead_ids` on the other.

- **Tracks** tab on the opportunity form, shown once the opportunity holds a
  track: name, distance, duration and start of each track.
- **View on map** button in that tab: the GPS Tracks map restricted to the
  tracks of the opportunity.
- **CRM › Reporting › GPS Tracks** menu: every track, map first. The
  search view adds the **Opportunities** field and a **With an
  opportunity** filter.

Merging opportunities gathers their tracks on the one that remains. A track
linked to an opportunity, even an archived one, is not an orphan:
`geo.track.unlink_orphans()` keeps it.
