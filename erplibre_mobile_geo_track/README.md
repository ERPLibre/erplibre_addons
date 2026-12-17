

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
