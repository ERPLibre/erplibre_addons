

# Traces GPS sur les tâches

Lie des traces GPS (`geo.track`, module `geo_track`) aux tâches de projet.
Une trace peut appartenir à plusieurs tâches, et à une opportunité par
`crm_lead_geo` : le lien est un plusieurs-à-plusieurs,
`project.task.geo_track_ids` d'un côté et `geo.track.task_ids` de l'autre.

- Onglet **Traces** du formulaire de tâche, affiché dès que la tâche porte
  une trace : nom, distance, durée et début de chaque trace. Une tâche
  sans projet ouvre plutôt le formulaire À faire de `project_todo` :
  `project_todo_geo` y place le même onglet.
- Bouton **Voir sur la carte** dans cet onglet : la carte des traces GPS
  restreinte aux traces de la tâche.
- Menu **Projet › Analyse › Traces GPS** : toutes les traces, carte en
  premier, ouvertes sur **Mes traces**. La vue de recherche ajoute le champ
  **Tâches** et un filtre **Avec une tâche**.

Le champ, l'onglet, son bouton et le menu n'existent que pour le groupe
**Traces GPS / Utilisateur** de `geo_track` ; un utilisateur de projet hors
du groupe voit la tâche sans eux.

Une trace liée à une tâche, même archivée, n'est pas orpheline :
`geo.track.unlink_orphans()` la garde.