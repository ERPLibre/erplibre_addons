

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
