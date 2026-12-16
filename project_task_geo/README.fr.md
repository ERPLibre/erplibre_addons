

# Traces GPS sur les tâches

Lie des traces GPS (`geo.track`, module `geo_track`) aux tâches de projet.
Une trace peut appartenir à plusieurs tâches, et à une opportunité par
`crm_lead_geo` : le lien est un plusieurs-à-plusieurs,
`project.task.geo_track_ids` d'un côté et `geo.track.task_ids` de l'autre.

- Onglet **Traces** du formulaire de tâche, affiché dès que la tâche porte
  une trace : nom, distance, durée et début de chaque trace.
- Bouton **Voir sur la carte** dans cet onglet : la carte des traces GPS
  restreinte aux traces de la tâche.
- Menu **Projet › Analyse › Traces GPS** : les traces que l'utilisateur
  peut voir, carte en premier. La vue de recherche ajoute le champ
  **Tâches** et un filtre **Avec une tâche**.

Une trace liée à une tâche, même archivée, n'est pas orpheline :
`geo.track.unlink_orphans()` la garde.

## Droits d'accès

Un utilisateur lit ses propres traces (`geo_track`). Un gestionnaire de
projet (`project.group_project_manager`) lit aussi les traces liées à une
tâche qu'il peut lire, sans les modifier ; une tâche privée qu'il ne peut
pas lire, ou une tâche d'une autre société, lui garde ses traces cachées,
même quand la trace est aussi liée à une opportunité qu'il lit. Un autre
utilisateur de projet sur la même tâche ne voit que ses propres traces dans
son onglet Traces.