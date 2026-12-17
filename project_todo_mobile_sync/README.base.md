<!---------------------------->
<!-- multilingual suffix: en, fr -->
<!-- no suffix: en -->
<!---------------------------->

<!-- [en] -->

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

<!-- [fr] -->

# ERPLibre Mobile Sync sur les à-faire

L'onglet **Synchro mobile** de `project_task_mobile_sync` sur le formulaire
À faire de `project_todo`, celui qu'ouvre une tâche sans projet, comme une
note envoyée depuis l'appli mobile ERPLibre. Même page, mêmes colonnes, en
lecture seule et affichée dès que le lecteur voit une ligne de la tâche ;
elle se place dans la zone d'onglets de `project_todo_tabs`.

Installé automatiquement avec `project_todo` et `project_task_mobile_sync`,
`project_todo_tabs` suivant comme dépendance. Sur une base où les deux sont
déjà installés, l'installer une fois (`-i project_todo_mobile_sync` ou
Applications) : Odoo n'installe un module automatique qu'en même temps que
l'une de ses dépendances, jamais lors d'une mise à jour (`-u`).

**Qui voit quelles lignes** : les accès d'`erplibre.mobile.sync.link`,
comme sur le formulaire de tâche. Tout utilisateur interne peut avoir un
à-faire et lit ses propres lignes, groupe projet ou non.
