

# ERPLibre Mobile Sync

Wakes the owners' phones through ntfy when a record of a model declared in
`sync_models.py` is created, changed or deleted. The message is empty: the
app answers it with its usual pull sync, so no record data travels through
ntfy. `readme/USAGE.md` shows how to declare a model in `SYNC_MODELS`.

## Sync traceability

The table `erplibre.mobile.sync.link` traces who synchronizes each record
from the app. It only traces: the sync never reads it, and without this
module the app syncs the same way and nothing is traced.

- A **row** is one note of the app linked to one Odoo record for one user:
  model, record ID, note ID, user, paired phone and app version last
  reported, first and last sync, last exchange.
- An **exchange** is one send, receive or delete, with its date, phone and
  app version. A row keeps its 20 newest exchanges; its first sync stays.
- The app calls `mobile_trace(entries, device_uuid, app_version)` and gets
  back the number of entries recorded. It records nothing for a user who is
  not internal, and skips an entry that is malformed, names an unknown
  model, or names a record missing or unreadable for the caller. A delete
  updates an existing row only. The phone is credited only when it is an
  active device of the caller; a date in the future counts as now.
- **Rights**: a user reads their own rows and exchanges, read only; an
  administrator reads and deletes every one. Nobody writes them by hand. A
  bridge may open the rows of its model to a group of managers, who then
  see only the rows of the records they can read: the search and the access
  check of the table test the record each row names, in SQL.
- **Settings › Users & Companies › Mobile sync links** (administrators):
  every row, each with its exchanges.
- The bridges `project_task_mobile_sync` and `crm_lead_mobile_sync` show a
  read-only **Mobile sync** tab on the task and the opportunity.

## In the ERPLibre Mobile application

The module adds a **Sync** menu to the ERPLibre Mobile application, for
every internal user, with the same rights as above: a user sees their own
rows, an administrator every row. On a database where this module is
already installed, update `erplibre_mobile_pairing` (it updates this module
too), not this module alone: the menu hangs under the application root of
`erplibre_mobile_pairing`, and Odoo does not update the dependencies of the
module it updates.

- **Sync › Links**: the rows, searchable by user, phone, model and note ID;
  filters "My links", last exchange (sent, received, deleted) and last
  sync date; grouped by user, phone, model, last exchange or day of the
  last sync.
- **Sync › Exchanges**: every exchange kept, read only, with its date,
  user, model, row, phone and app version; filters by kind of exchange and
  by date; grouped by exchange, phone or day.
- **Dashboard**: **Synced records** (the rows) and **Exchanges today**
  (since midnight in the user's timezone) are buttons that open what they
  count; **Last traced exchange** is the latest last sync of the rows.
  Each row keeps only its 20 newest exchanges, so a row exchanged more
  than 20 times in a day counts 20 that day.
- **Paired devices**: the form of a phone has two buttons, **Syncs** (the
  rows whose latest exchange came from that phone, latest sync first, each
  opening on its form with its exchanges) and **Exchanges** (the exchanges
  traced from that phone). Each counts only the rows the reader may see:
  on the phone of another user, an administrator counts every row.
- **Record** and **Open record**: the links, the exchanges and the
  exchanges of a link's form show a **Record** column naming the synced
  record, which opens it; the exchanges have an **Open record** button on
  each row, a link's form in its header. Both appear only for a reader of
  that record: the column stays empty and the button hidden when the
  record is deleted or the reader cannot read it, a private task
  reassigned to someone else for instance, even though the reader still
  sees their own row. The link list keeps **Record ID** as an optional
  column, hidden by default.

## Detailed traceability

- **Settings › ERPLibre Mobile › Sync traceability** (administrators only)
  holds three settings, stored as system parameters.
- **Detailed sync traceability**, off by default: each exchange may then
  keep which fields changed and how many paragraphs, never the text.
- **Purge old sync exchanges**, off by default, so an upgrade deletes no
  history: while it is off, the daily purge deletes nothing. Turned on, it
  shows **Keep (days)**, 90 by default, from 1 to 3650, and the daily
  purge deletes every exchange older than that, whatever the detail
  setting. The rows stay with their first and last sync. Either way, a
  row keeps only its 20 newest exchanges. A stored value that is not a
  whole number between 1 and 3650 counts as 90.
- The app calls `mobile_trace_settings()` and gets back `{"detail": bool}`,
  nothing else. `detail` is always `false` for a user who is not internal.
- **What a summary holds**: a `send` or `receive` entry may carry
  `changes = {"fields": [...], "added": n, "changed": n, "moved": n,
  "removed": n}`. `fields` names among `title`, `tags`, `date`, `done`,
  `archived` and `pinned`, each once; the four counts are paragraphs, whole
  numbers from 0 to 10000. Never the text itself.
- **When it is stored**: only while the detail setting is on, and only on
  a `send` or a `receive`, never on a `delete`. The **Changes** column of
  the exchanges spells it out, for example « Title, Tags; Paragraphs: 2
  added, 1 changed, 0 moved, 3 removed », or « No change ».
- An invalid summary (another key, an unknown or repeated field, a count
  that is not a whole number or out of bounds) is dropped: the exchange is
  still recorded, without it.
