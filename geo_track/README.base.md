<!---------------------------->
<!-- multilingual suffix: en, fr -->
<!-- no suffix: en -->
<!---------------------------->

<!-- [en] -->

# GPS Tracks

Stores a recorded GPS track as a geometry: a `geo.track` record holds one
line per piece of the track between a pause and a resume, in a PostGIS
column that the GeoEngine map views draw.

The module ships the model, its list, form, map and search views, and the
**GPS Tracks** action, map first. It adds no menu of its own:
`project_task_geo` and `crm_lead_geo` link tracks to tasks and opportunities
and put the menu under their reporting menus.

The list shows the **User** who recorded each track. The action opens on
**My tracks**, a filter the user removes or widens with **All tracks**; the
search view also filters on the start date, and groups by user or by day.

## Requirements

`base_geoengine` (OCA geospatial), hence **PostGIS** on the database server:
`base_geoengine` creates the extension at installation, which needs a
database user allowed to `CREATE EXTENSION`.

## The record

- `name`: name of the track.
- `geometry`: MultiLineString in EPSG:3857 (Web Mercator), the projection
  of the GeoEngine views.
- `geometry_lonlat`: the same lines as GeoJSON in WGS 84,
  `[longitude, latitude]`; the field to write.
- `distance_m`, `elapsed_s`, `moving_s`: distance and durations as
  recorded; shown in km and hours.
- `started_at`, `ended_at`: start and end of the recording.
- `point_count`: points recorded, before simplification.
- `simplify_m`: tolerance used to simplify the track before sending it, in
  metres; 0 = none.
- `client_uuid`: id of the track in the sending app, unique; a resend
  updates the same record.

## Writing a geometry

`base_geoengine` writes a value in the SRID of the field **without
reprojecting it**: longitude/latitude written straight into `geometry` would
be read as metres, and the track would land near (0, 0). A client therefore
writes `geometry_lonlat`, a GeoJSON `MultiLineString` in WGS 84; PostGIS
projects it to EPSG:3857 (`ST_Transform`) before it is stored. Read back,
`geometry_lonlat` gives the stored lines in WGS 84, 7 decimals.

The value is checked before PostGIS sees it, and refused with a validation
error otherwise:

- type `MultiLineString`, each line of at least 2 positions;
- each position 2 or 3 numbers: longitude, latitude, optional altitude
  (dropped);
- longitude in [-180, 180], latitude in ±85.05112878, the limit of Web
  Mercator.

Empty coordinates clear the geometry.

## The map

The map lists the tracks of the search in its left panel. A checkbox before
each name shows or hides the track on the map. **Show all** and **Hide all**
act on the tracks the panel lists, i.e. those matching the name typed in its
own search box. The choice lasts while the view is open: a new search or
filter shows every track again. Other GeoEngine maps are unchanged: this map
is its own view (`js_class="geo_track_geoengine"`).

Each track has its own colour, derived from its id, so it stays the same
from one visit to the next. The seven colours are dark enough to read on
OpenStreetMap, outlined in white, and stay distinct for the common forms of
colour blindness. The track form draws its line in that colour.

## Orphan tracks

`unlink_orphans()`, callable by RPC, deletes the tracks of the recordset that
no task or opportunity links to any more. A link to an archived record, or
to a record the caller cannot read, keeps the track. The deletion runs with
the caller's rights.

## Access rights

One group, **GPS Tracks / User** (`geo_track.group_geo_track_user`,
category **GPS Tracks**): its members read, create, edit and delete every
track, whoever recorded it. An internal user outside it has no access to
any track, cannot send one from the phone, and sees neither the **GPS
Tracks** menus nor the **Tracks** tab of tasks and opportunities.

- Administrators (`base.group_system`) hold it: the group is implied.
- Updating from an earlier version gives it to every internal user who
  already created a track, so a phone in service keeps sending its tracks.
  Any other user gets it from their user form.
- Portal and public users have no access.

<!-- [fr] -->

# Traces GPS

Enregistre une trace GPS comme géométrie : un enregistrement `geo.track`
porte une ligne par morceau de la trace entre une pause et une reprise, dans
une colonne PostGIS que dessinent les vues carte GeoEngine.

Le module fournit le modèle, ses vues liste, formulaire, carte et
recherche, et l'action **Traces GPS**, carte en premier. Il n'ajoute aucun
menu à lui : `project_task_geo` et `crm_lead_geo` lient les traces aux
tâches et aux opportunités et placent le menu sous leurs menus de rapports.

La liste montre l'**Utilisateur** qui a enregistré chaque trace. L'action
s'ouvre sur **Mes traces**, un filtre que l'utilisateur retire ou élargit
par **Toutes les traces** ; la vue de recherche filtre aussi sur la date de
début, et regroupe par utilisateur ou par jour.

## Prérequis

`base_geoengine` (OCA geospatial), donc **PostGIS** sur le serveur de bases
de données : `base_geoengine` crée l'extension à l'installation, ce qui exige
un utilisateur de base autorisé à `CREATE EXTENSION`.

## L'enregistrement

- `name` : nom de la trace.
- `geometry` : MultiLineString en EPSG:3857 (Web Mercator), la projection
  des vues GeoEngine.
- `geometry_lonlat` : les mêmes lignes en GeoJSON WGS 84,
  `[longitude, latitude]` ; le champ à écrire.
- `distance_m`, `elapsed_s`, `moving_s` : distance et durées telles
  qu'enregistrées ; affichées en km et en heures.
- `started_at`, `ended_at` : début et fin de l'enregistrement.
- `point_count` : points enregistrés, avant simplification.
- `simplify_m` : tolérance de simplification appliquée avant l'envoi, en
  mètres ; 0 = aucune.
- `client_uuid` : identifiant de la trace dans l'application qui l'envoie,
  unique ; un nouvel envoi met à jour le même enregistrement.

## Écrire une géométrie

`base_geoengine` écrit une valeur dans le SRID du champ **sans la
reprojeter** : une longitude/latitude écrite directement dans `geometry`
serait lue comme des mètres, et la trace tomberait près de (0, 0). Un client
écrit donc `geometry_lonlat`, un `MultiLineString` GeoJSON en WGS 84 ;
PostGIS le projette en EPSG:3857 (`ST_Transform`) avant de l'enregistrer.
Relu, `geometry_lonlat` rend les lignes enregistrées en WGS 84, à 7
décimales.

La valeur est vérifiée avant que PostGIS ne la voie, et refusée par une
erreur de validation sinon :

- type `MultiLineString`, chaque ligne d'au moins 2 positions ;
- chaque position de 2 ou 3 nombres : longitude, latitude, altitude
  facultative (abandonnée) ;
- longitude dans [-180, 180], latitude dans ±85,05112878, la limite de Web
  Mercator.

Des coordonnées vides effacent la géométrie.

## La carte

La carte liste les traces de la recherche dans son panneau de gauche. Une
case à cocher devant chaque nom montre ou cache la trace sur la carte.
**Tout montrer** et **Tout cacher** agissent sur les traces que liste le
panneau, c'est-à-dire celles dont le nom correspond à ce qui est tapé dans
sa propre boîte de recherche. Le choix vaut tant que la vue reste ouverte :
une nouvelle recherche ou un nouveau filtre montre de nouveau toutes les
traces. Les autres cartes GeoEngine ne changent pas : cette carte est sa
propre vue (`js_class="geo_track_geoengine"`).

Chaque trace a sa couleur, dérivée de son identifiant : elle reste la même
d'une visite à l'autre. Les sept couleurs sont assez foncées pour se lire sur
OpenStreetMap, bordées de blanc, et restent distinctes pour les formes
courantes de daltonisme. La fiche d'une trace dessine sa ligne de cette
couleur.

## Traces orphelines

`unlink_orphans()`, appelable par RPC, supprime les traces du jeu
d'enregistrements qu'aucune tâche ni opportunité ne lie plus. Un lien vers un
enregistrement archivé, ou vers un enregistrement que l'appelant ne peut pas
lire, garde la trace. La suppression se fait avec les droits de l'appelant.

## Droits d'accès

Un groupe, **Traces GPS / Utilisateur** (`geo_track.group_geo_track_user`,
catégorie **Traces GPS**) : ses membres lisent, créent, modifient et
suppriment toutes les traces, quel que soit leur auteur. Un utilisateur
interne hors du groupe n'a accès à aucune trace, ne peut en envoyer aucune
depuis le téléphone, et ne voit ni les menus **Traces GPS** ni l'onglet
**Traces** des tâches et des opportunités.

- Les administrateurs (`base.group_system`) l'ont : le groupe est impliqué.
- La mise à jour depuis une version antérieure le donne à tout utilisateur
  interne qui a déjà créé une trace, pour qu'un téléphone en service
  continue d'envoyer ses traces. Tout autre utilisateur le reçoit depuis sa
  fiche d'utilisateur.
- Les utilisateurs portail et publics n'y ont pas accès.
