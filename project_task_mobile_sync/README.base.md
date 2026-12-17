<!---------------------------->
<!-- multilingual suffix: en, fr -->
<!-- no suffix: en -->
<!---------------------------->

<!-- [en] -->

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

<!-- [fr] -->

# ERPLibre Mobile Sync sur les tâches

Montre sur la tâche qui la synchronise depuis l'appli mobile ERPLibre, à
partir de la table `erplibre.mobile.sync.link` d'`erplibre_mobile_sync`.
Installé automatiquement avec `erplibre_mobile_sync` et `project`.

- Onglet **Synchro mobile** du formulaire de tâche, en lecture seule et
  affiché dès que le lecteur voit une ligne de la tâche : utilisateur,
  téléphone, version de l'appli, première et dernière synchro, dernier
  échange. Seule l'appli écrit les lignes, par `mobile_trace`. Une tâche
  sans projet ouvre plutôt le formulaire À faire de `project_todo` :
  `project_todo_mobile_sync` y place le même onglet.
- **Qui voit quelles lignes** : un utilisateur voit ses propres lignes ; un
  gestionnaire de projet voit les lignes des tâches qu'il peut lire, jamais
  celles d'une tâche d'une autre société ou de la tâche privée d'un autre
  utilisateur ; un administrateur voit toutes les lignes.
- L'appli signe la description d'une tâche qu'elle crée d'un paragraphe
  caché, `<p class="d-none"><small>erplibre-mobile:<uuid></small></p>`,
  invisible dans Odoo web et conservé en base. Le tour
  `project_task_mobile_sync_hidden_marker` modifie le texte visible d'une
  telle description dans l'éditeur web d'Odoo, enregistre, et vérifie que
  la signature cachée est toujours enregistrée.
