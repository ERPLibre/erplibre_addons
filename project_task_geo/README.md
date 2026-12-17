

# GPS Tracks on Tasks

Links GPS tracks (`geo.track`, module `geo_track`) to project tasks. A track
may belong to several tasks, and to an opportunity through `crm_lead_geo`:
the link is a many-to-many, `project.task.geo_track_ids` on one side and
`geo.track.task_ids` on the other.

- **Tracks** tab on the task form, shown once the task holds a track: name,
  distance, duration and start of each track. A task without a project
  opens the To-do form of `project_todo` instead: `project_todo_geo` puts
  the same tab there.
- **View on map** button in that tab: the GPS Tracks map restricted to the
  tracks of the task.
- **Project › Reporting › GPS Tracks** menu: every track, map first, open
  on **My tracks**. The search view adds the **Tasks** field and a **With
  a task** filter.

The field, the tab, its button and the menu exist only for the **GPS
Tracks / User** group of `geo_track`; a project user outside it sees the
task without them.

A track linked to a task, even an archived one, is not an orphan:
`geo.track.unlink_orphans()` keeps it.
