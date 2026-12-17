

# Onglets sur les à-faire

Une tâche sans projet s'ouvre dans le formulaire À faire de `project_todo`,
une vue à part qui n'hérite pas du formulaire de tâche de `project` et n'a
pas d'onglets. Ce module ajoute une zone d'onglets vide, le notebook
`todo_tabs`, sous la description de ce formulaire. Des modules ponts y
placent leurs pages : `project_todo_mobile_sync` et `project_todo_geo`, qui
l'installent comme dépendance. Sans page visible, la zone n'affiche rien.

Un seul notebook partagé plutôt qu'un par pont : un héritage de vue ne peut
pas tester si un autre module a déjà ajouté un notebook, et deux notebooks
empileraient deux rangées d'onglets.