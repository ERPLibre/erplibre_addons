<!---------------------------->
<!-- multilingual suffix: en, fr -->
<!-- no suffix: en -->
<!---------------------------->

<!-- [en] -->

# GPS Tracks on Opportunities

Links GPS tracks (`geo.track`, module `geo_track`) to CRM leads and
opportunities. A track may belong to several opportunities, and to a task
through `project_task_geo`: the link is a many-to-many, `crm.lead.geo_track_ids`
on one side and `geo.track.lead_ids` on the other.

- **Tracks** tab on the opportunity form, shown once the opportunity holds a
  track: name, distance, duration and start of each track.
- **View on map** button in that tab: the GPS Tracks map restricted to the
  tracks of the opportunity.
- **CRM › Reporting › GPS Tracks** menu: every track, map first, open on
  **My tracks**. The search view adds the **Opportunities** field and a
  **With an opportunity** filter.

The field, the tab, its button and the menu exist only for the **GPS
Tracks / User** group of `geo_track`; a salesperson outside it sees the
opportunity without them.

Merging opportunities gathers their tracks on the one that remains, also
when the merging user is outside the group. A track linked to an
opportunity, even an archived one, is not an orphan:
`geo.track.unlink_orphans()` keeps it.

<!-- [fr] -->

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
