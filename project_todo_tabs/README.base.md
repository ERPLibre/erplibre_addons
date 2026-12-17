<!---------------------------->
<!-- multilingual suffix: en, fr -->
<!-- no suffix: en -->
<!---------------------------->

<!-- [en] -->

# Tabs on To-dos

A task without a project opens the To-do form of `project_todo`, a view of
its own that does not inherit the task form of `project` and has no tabs.
This module adds an empty tab area, the notebook `todo_tabs`, under the
description of that form. Bridge modules put their pages in it:
`project_todo_mobile_sync` and `project_todo_geo`, which install it as a
dependency. Without a visible page the area shows nothing.

One shared notebook, rather than one per bridge: a view inheritance cannot
test whether another module already added a notebook, and two notebooks
would stack two rows of tabs.

<!-- [fr] -->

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
