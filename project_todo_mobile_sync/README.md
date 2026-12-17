

# ERPLibre Mobile Sync on To-dos

The **Mobile sync** tab of `project_task_mobile_sync` on the To-do form of
`project_todo`, the form a task without a project opens, such as a note
sent from the ERPLibre mobile app. Same page, same columns, read only and
shown once the reader sees a row of the task; it sits in the tab area of
`project_todo_tabs`.

Installed automatically with `project_todo` and `project_task_mobile_sync`,
`project_todo_tabs` following as a dependency. On a database where both are
already installed, install it once (`-i project_todo_mobile_sync` or Apps):
Odoo installs an automatic module only together with one of its
dependencies, never on an update (`-u`).

**Who sees which rows**: the access of `erplibre.mobile.sync.link`, as on
the task form. Every internal user can hold a to-do and reads their own
rows, project group or not.
