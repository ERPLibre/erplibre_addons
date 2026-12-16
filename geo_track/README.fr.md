

# Traces GPS

Enregistre une trace GPS comme géométrie : un enregistrement `geo.track`
porte une ligne par morceau de la trace entre une pause et une reprise, dans
une colonne PostGIS que dessinent les vues carte GeoEngine.

Le module fournit le modèle, ses vues liste, formulaire, carte et
recherche, et l'action **Traces GPS**, carte en premier. Il n'ajoute aucun
menu à lui : `project_task_geo` et `crm_lead_geo` lient les traces aux
tâches et aux opportunités et placent le menu sous leurs menus de rapports.

La liste montre l'**Utilisateur** qui a enregistré chaque trace. La vue de
recherche filtre sur **Mes traces** et sur la date de début, et regroupe par
utilisateur ou par jour.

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

## Traces orphelines

`unlink_orphans()`, appelable par RPC, supprime les traces du jeu
d'enregistrements qu'aucune tâche ni opportunité ne lie plus. Un lien vers un
enregistrement archivé, ou vers un enregistrement que l'appelant ne peut pas
lire, garde la trace. La suppression se fait avec les droits de l'appelant.

## Droits d'accès

- Un utilisateur interne (`base.group_user`) lit, crée, modifie et supprime
  ses propres traces, celles qu'il a enregistrées (`create_uid`), et aucune
  autre.
- Un administrateur (`base.group_system`) lit, modifie et supprime toutes
  les traces.
- Un module pont laisse un groupe de gestionnaires lire les traces liées à
  ses enregistrements : `project_task_geo` pour les gestionnaires de
  projet, `crm_lead_geo` pour les gestionnaires des ventes. Le gestionnaire
  ne lit que les traces des enregistrements qu'il peut lui-même lire (une
  tâche privée, un enregistrement d'une autre société restent cachés), et
  n'en modifie aucune.
- Les utilisateurs portail et publics n'y ont pas accès.

Un simple collègue sur une tâche ou une opportunité partagée ne voit donc
plus, dans son onglet Traces, les traces qu'un autre utilisateur a
enregistrées.