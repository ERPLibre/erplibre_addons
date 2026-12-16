

# Traces GPS sur les opportunités

Lie des traces GPS (`geo.track`, module `geo_track`) aux pistes et
opportunités du CRM. Une trace peut appartenir à plusieurs opportunités, et
à une tâche par `project_task_geo` : le lien est un plusieurs-à-plusieurs,
`crm.lead.geo_track_ids` d'un côté et `geo.track.lead_ids` de l'autre.

- Onglet **Traces** du formulaire d'opportunité, affiché dès que
  l'opportunité porte une trace : nom, distance, durée et début de chaque
  trace.
- Bouton **Voir sur la carte** dans cet onglet : la carte des traces GPS
  restreinte aux traces de l'opportunité.
- Menu **CRM › Analyse › Traces GPS** : les traces que l'utilisateur peut
  voir, carte en premier. La vue de recherche ajoute le champ
  **Opportunités** et un filtre **Avec une opportunité**.

La fusion d'opportunités réunit leurs traces sur celle qui reste, toutes les
traces des opportunités fusionnées, y compris celles que l'utilisateur qui
fusionne ne peut pas lire. Une trace liée à une opportunité, même archivée,
n'est pas orpheline : `geo.track.unlink_orphans()` la garde.

## Droits d'accès

Un utilisateur lit ses propres traces (`geo_track`). Un gestionnaire des
ventes (`sales_team.group_sale_manager`) lit aussi les traces liées à une
opportunité qu'il peut lire, sans les modifier ; une opportunité d'une autre
société lui garde ses traces cachées, même quand la trace est aussi liée à
une tâche qu'il lit. Un vendeur ne voit que ses propres traces dans l'onglet
Traces d'une opportunité.