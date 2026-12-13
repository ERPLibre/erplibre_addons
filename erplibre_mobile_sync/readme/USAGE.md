To synchronize a model, add its entry to `SYNC_MODELS` in `sync_models.py`
and a test, then restart Odoo:

```python
SYNC_MODELS = {
    "project.task": {...},
    "res.partner": {
        "domain": [("is_company", "=", False)],
        "owners": ["user_id"],
        "fields": ["name", "email", "phone"],
    },
}
```

- `domain` (required): the records that wake someone, evaluated in sudo
  with `filtered_domain`; `[]` keeps every record.
- `owners` (required, may be empty): fields to `res.users`, many2one or
  many2many. A record whose owner fields are all empty belongs to its
  creator (`create_uid`), on a model that has one.
- `owners_method` (optional): the name of a model method, called on the
  records in sudo, that returns their owners in place of `owners`. With
  `fields`, list there the fields the method reads, or a change of owner
  does not wake the former owners.
- `fields` (optional): a write that touches none of these fields wakes
  nobody, which keeps a stored computed field or a scheduled action from
  waking phones at each recompute. The fields of the domain and the owner
  fields always count, so a record that leaves the domain or changes
  owners wakes its former owners. A name absent from the model is ignored,
  so that an optional module may add one. Without `fields`, every write
  counts.

A write wakes the owners before and after it, a deletion the owners before
it. The message leaves when the transaction commits; a write undone by a
rolled-back savepoint (the import test of `base_import`) may still wake
phones that then find nothing new. An entry with a problem (unknown owner field, owner field not to
`res.users`, invalid domain, unknown key) is logged as an error when the
registry loads and never signals; the other entries keep working, and
`test_shipped_declarations_valid` fails on it.

The test of a new entry builds on `tests/common.py`, whose fixtures give
two paired users and the ntfy URLs of their phones: create a record owned
by one user, commit, and compare the URLs posted with that user's devices,
as `tests/test_sync_signal.py` does for the tasks.
