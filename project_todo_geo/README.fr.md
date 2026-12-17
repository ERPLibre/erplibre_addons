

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