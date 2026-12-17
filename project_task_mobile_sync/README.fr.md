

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