

# GPS Tracks on Tasks

Links GPS tracks (`geo.track`, module `geo_track`) to project tasks. A track
may belong to several tasks, and to an opportunity through `crm_lead_geo`:
the link is a many-to-many, `project.task.geo_track_ids` on one side and
`geo.track.task_ids` on the other.

- **Tracks** tab on the task form, shown once the task holds a track: name,
  distance, duration and start of each track.
- **View on map** button in that tab: the GPS Tracks map restricted to the
  tracks of the task.
- **Project › Reporting › GPS Tracks** menu: the tracks the user can see,
  map first. The search view adds the **Tasks** field and a **With a task**
  filter.

A track linked to a task, even an archived one, is not an orphan:
`geo.track.unlink_orphans()` keeps it.

## Access rights

A user reads their own tracks (`geo_track`). A project manager
(`project.group_project_manager`) also reads the tracks linked to a task
they can read, without editing them; a private task they cannot read, or a
task of another company, keeps its tracks hidden from them, even when the
track is also linked to an opportunity they read. Another project user on
the same task sees only their own tracks in its Tracks tab.
