

# GPS Tracks on To-dos

The **Tracks** tab of `project_task_geo` on the To-do form of
`project_todo`, the form a task without a project opens. Same page: the
tracks of the task with their distance, duration and start, and the
**View on map** button; shown once the task holds a track, in the tab area
of `project_todo_tabs`.

Installed automatically with `project_todo` and `project_task_geo`,
`project_todo_tabs` following as a dependency. On a database where both are
already installed, install it once (`-i project_todo_geo` or Apps): Odoo
installs an automatic module only together with one of its dependencies,
never on an update (`-u`).

The tab, like the field `geo_track_ids`, exists only for the **GPS Tracks
/ User** group of `geo_track`; another user sees the to-do without it.
