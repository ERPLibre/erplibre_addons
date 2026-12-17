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
  `geo_track`, map first, then list and form. It opens on **My tracks**,
  a filter to remove or widen with **All tracks**; the search view also
  filters on the start date, and groups by user or by day.
- Two figures on the dashboard, computed at each read, both on the
  reader's own tracks (`create_uid`): **My tracks today**, the tracks whose
  `started_at` is after today's midnight in the user's timezone (UTC when
  the user has none), and **My km today**, the sum of their `distance_m` in
  km. Each figure is a button that opens those tracks, map first.
- **Who sees which tracks**: the **GPS Tracks / User** group of
  `geo_track`. The menu and both figures exist only for its members; the
  menu shows every track, the figures count only the reader's own.

<!-- [fr] -->

# Traces GPS dans ERPLibre Mobile

Place les traces GPS de `geo_track` dans l'application ERPLibre Mobile
d'`erplibre_mobile_pairing`. Installé automatiquement avec
`erplibre_mobile_pairing` et `geo_track`. Sur une base où les deux sont
déjà installés, l'installer une fois (`-i erplibre_mobile_geo_track` ou
Applications) : Odoo n'installe un module automatique qu'en même temps que
l'une de ses dépendances, jamais lors d'une mise à jour (`-u`).

- Menu **Traces GPS** de l'application : l'action **Traces GPS** de
  `geo_track`, carte en premier, puis liste et formulaire. Elle s'ouvre
  sur **Mes traces**, un filtre à retirer ou à élargir par **Toutes les
  traces** ; la vue de recherche filtre aussi sur la date de début, et
  regroupe par utilisateur ou par jour.
- Deux chiffres au tableau de bord, calculés à chaque lecture, tous deux
  sur les propres traces du lecteur (`create_uid`) : **Mes traces
  aujourd'hui**, les traces dont `started_at` suit le minuit d'aujourd'hui
  dans le fuseau horaire de l'utilisateur (UTC s'il n'en a pas), et **Mes
  km aujourd'hui**, la somme de leur `distance_m` en km. Chaque chiffre est
  un bouton qui ouvre ces traces, carte en premier.
- **Qui voit quelles traces** : le groupe **Traces GPS / Utilisateur** de
  `geo_track`. Le menu et les deux chiffres n'existent que pour ses
  membres ; le menu montre toutes les traces, les chiffres ne comptent que
  celles du lecteur.
