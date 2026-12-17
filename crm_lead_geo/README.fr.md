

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
- Menu **CRM › Analyse › Traces GPS** : toutes les traces, carte en
  premier, ouvertes sur **Mes traces**. La vue de recherche ajoute le champ
  **Opportunités** et un filtre **Avec une opportunité**.

Le champ, l'onglet, son bouton et le menu n'existent que pour le groupe
**Traces GPS / Utilisateur** de `geo_track` ; un vendeur hors du groupe voit
l'opportunité sans eux.

La fusion d'opportunités réunit leurs traces sur celle qui reste, même quand
l'utilisateur qui fusionne est hors du groupe. Une trace liée à une
opportunité, même archivée, n'est pas orpheline :
`geo.track.unlink_orphans()` la garde.