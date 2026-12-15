

# ERPLibre Mobile Sync on Opportunities

Shows on the opportunity who synchronizes it from the ERPLibre mobile app,
from the table `erplibre.mobile.sync.link` of `erplibre_mobile_sync`.
Installed automatically with `erplibre_mobile_sync` and `crm`.

- **Mobile sync** tab on the opportunity form, read only and shown once the
  reader sees a row of the opportunity: user, phone, app version, first and
  last sync, last exchange. Rows are written by the app only, through
  `mobile_trace`.
- **Who sees which rows**: a user sees their own rows; a sales manager sees
  the rows of the opportunities they can read, never those of another
  company's opportunity; an administrator sees every row.
