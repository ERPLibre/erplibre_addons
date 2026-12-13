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
