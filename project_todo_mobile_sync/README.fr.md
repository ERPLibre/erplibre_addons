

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