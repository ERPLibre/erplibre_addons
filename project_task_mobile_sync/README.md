

# ERPLibre Mobile Sync on Tasks

Shows on the task who synchronizes it from the ERPLibre mobile app, from the
table `erplibre.mobile.sync.link` of `erplibre_mobile_sync`. Installed
automatically with `erplibre_mobile_sync` and `project`.

- **Mobile sync** tab on the task form, read only and shown once the reader
  sees a row of the task: user, phone, app version, first and last sync,
  last exchange. Rows are written by the app only, through `mobile_trace`.
  A task without a project opens the To-do form of `project_todo` instead:
  `project_todo_mobile_sync` puts the same tab there.
- **Who sees which rows**: a user sees their own rows; a project manager
  sees the rows of the tasks they can read, never those of another
  company's task or of another user's private task; an administrator sees
  every row.
- The app signs the description of a task it creates with a hidden
  paragraph, `<p class="d-none"><small>erplibre-mobile:<uuid></small></p>`,
  invisible in Odoo web and kept in the database. The tour
  `project_task_mobile_sync_hidden_marker` edits the visible text of such a
  description in Odoo's web editor, saves, and checks that the hidden
  signature is still stored.
