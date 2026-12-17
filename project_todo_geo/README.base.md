<!---------------------------->
<!-- multilingual suffix: en, fr -->
<!-- no suffix: en -->
<!---------------------------->

<!-- [en] -->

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

<!-- [fr] -->

# Traces GPS sur les à-faire

L'onglet **Traces** de `project_task_geo` sur le formulaire À faire de
`project_todo`, celui qu'ouvre une tâche sans projet. Même page : les
traces de la tâche avec leur distance, leur durée et leur début, et le
bouton **Voir sur la carte** ; affichée dès que la tâche porte une trace,
dans la zone d'onglets de `project_todo_tabs`.

Installé automatiquement avec `project_todo` et `project_task_geo`,
`project_todo_tabs` suivant comme dépendance. Sur une base où les deux sont
déjà installés, l'installer une fois (`-i project_todo_geo` ou
Applications) : Odoo n'installe un module automatique qu'en même temps que
l'une de ses dépendances, jamais lors d'une mise à jour (`-u`).

L'onglet, comme le champ `geo_track_ids`, n'existe que pour le groupe
**Traces GPS / Utilisateur** de `geo_track` ; un autre utilisateur voit
l'à-faire sans lui.
