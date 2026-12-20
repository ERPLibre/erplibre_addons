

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
- **Html history of the Notes**: the opportunity's **Notes** keep Odoo's
  html history (`html.field.history.mixin`, as tasks do), so that **See
  before/after** of `erplibre_mobile_sync` can rebuild them around an
  exchange. The history starts with the update of this module: an
  exchange before it shows « History unavailable ». On a database where
  the module is already installed, update it (`-u crm_lead_mobile_sync`)
  to add the history column.
- **Tracked title, tags and closing date**: the opportunity's
  **Opportunity** (its title), **Tags** and **Expected Closing**, the
  fields a mobile note writes besides its notes, are logged in the chatter
  at each change, so that **See before/after** shows them. Odoo does not
  track them by default; only a changed value is logged, and changes made
  before the update of this module are not.
