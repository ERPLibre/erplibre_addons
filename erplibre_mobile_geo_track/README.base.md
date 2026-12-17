<!---------------------------->
<!-- multilingual suffix: en, fr -->
<!-- no suffix: en -->
<!---------------------------->

<!-- [en] -->

# ERPLibre Mobile GPS Tracks

Puts the GPS tracks of `geo_track` in the ERPLibre Mobile application of
`erplibre_mobile_pairing`. Installed automatically with
`erplibre_mobile_pairing` and `geo_track`. On a database where both are
already installed, install it once (`-i erplibre_mobile_geo_track` or
Apps): Odoo installs an automatic module only together with one of its
dependencies, never on an update (`-u`).

- **GPS Tracks** menu of the application: the **GPS Tracks** action of
  `geo_track`, map first, then list and form. Its search view filters on
  **My tracks** and on the start date, and groups by user or by day.
- Two figures on the dashboard, computed at each read in the reader's
  rights: **Tracks today**, the tracks whose `started_at` is after today's
  midnight in the user's timezone (UTC when the user has none), and **Km
  today**, the sum of their `distance_m` in km. Each figure is a button
  that opens those tracks, map first.
- **Who sees which tracks**: the record rules of `geo_track`. A user sees
  and counts the tracks they recorded, an administrator every track; with
  `project_task_geo` or `crm_lead_geo`, a project or sales manager also the
  tracks of the tasks or opportunities they can read.

<!-- [fr] -->

# Traces GPS dans ERPLibre Mobile

Place les traces GPS de `geo_track` dans l'application ERPLibre Mobile
d'`erplibre_mobile_pairing`. Installé automatiquement avec
`erplibre_mobile_pairing` et `geo_track`. Sur une base où les deux sont
déjà installés, l'installer une fois (`-i erplibre_mobile_geo_track` ou
Applications) : Odoo n'installe un module automatique qu'en même temps que
l'une de ses dépendances, jamais lors d'une mise à jour (`-u`).

- Menu **Traces GPS** de l'application : l'action **Traces GPS** de
  `geo_track`, carte en premier, puis liste et formulaire. Sa vue de
  recherche filtre sur **Mes traces** et sur la date de début, et regroupe
  par utilisateur ou par jour.
- Deux chiffres au tableau de bord, calculés à chaque lecture avec les
  droits du lecteur : **Traces aujourd'hui**, les traces dont `started_at`
  suit le minuit d'aujourd'hui dans le fuseau horaire de l'utilisateur (UTC
  s'il n'en a pas), et **Km aujourd'hui**, la somme de leur `distance_m` en
  km. Chaque chiffre est un bouton qui ouvre ces traces, carte en premier.
- **Qui voit quelles traces** : les règles de `geo_track`. Un utilisateur
  voit et compte les traces qu'il a enregistrées, un administrateur toutes
  les traces ; avec `project_task_geo` ou `crm_lead_geo`, un gestionnaire
  de projet ou des ventes aussi les traces des tâches ou des opportunités
  qu'il peut lire.
