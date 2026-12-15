Wakes the owners' phones through ntfy when a record of a model declared in
`sync_models.py` is created, changed or deleted. The app answers the empty
message with its usual pull sync, so the message carries no record data.

One module serves every synchronized model: a model is declared by one entry
of the `SYNC_MODELS` dictionary, with no module per model or per Odoo app. A
declared model whose app is not installed is ignored, and the module depends
on `erplibre_mobile_pairing` only. It ships one entry, `project.task`: every
task, a note or a task in a project, wakes its assignees, or its creator when
it has none.

The signal is sent after the commit, once per transaction, and not at all
when ntfy is not configured or the transaction is rolled back. A write on a
model absent from `SYNC_MODELS` costs one dictionary lookup.

The table `erplibre.mobile.sync.link` traces who synchronizes each record
from the app: one row per note, record and user, with the paired phone, the
app version, the first and last sync and the 20 newest exchanges. The app
fills it through `mobile_trace`, which records nothing for a non-internal
user nor for a record the caller cannot read. Each user reads their own
rows; administrators read them all under Settings › Users & Companies.
