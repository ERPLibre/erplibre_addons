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
- **CRM › Reporting › GPS Tracks** menu: the tracks the user can see, map
  first. The search view adds the **Opportunities** field and a **With an
  opportunity** filter.

Merging opportunities gathers their tracks on the one that remains, every
track of the merged ones, including those the merging user cannot read. A
track linked to an opportunity, even an archived one, is not an orphan:
`geo.track.unlink_orphans()` keeps it.

## Access rights

A user reads their own tracks (`geo_track`). A sales manager
(`sales_team.group_sale_manager`) also reads the tracks linked to an
opportunity they can read, without editing them; an opportunity of another
company keeps its tracks hidden from them, even when the track is also
linked to a task they read. A salesperson sees only their own tracks in the
Tracks tab of an opportunity.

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
