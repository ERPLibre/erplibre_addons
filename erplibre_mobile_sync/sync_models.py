# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
"""Models whose changes wake the phones of their owners.

``SYNC_MODELS`` maps a model name to its entry:

- ``domain`` (list, required): the records that are synchronized, evaluated
  in sudo with ``filtered_domain``. ``[]`` keeps every record.
- ``owners`` (list of field names, required, may be empty): ``res.users``
  fields (many2one or many2many) whose users own a record. A record whose
  owner fields are all empty belongs to its ``create_uid``, on a model that
  has one.
- ``owners_method`` (str, optional): name of a model method that returns the
  owners of the records it is called on, in place of ``owners``. With
  ``fields``, list there the fields the method reads: they do not count
  otherwise, and a change of owner would not wake the former owners.
- ``fields`` (list, optional): a write that touches none of these fields
  wakes nobody; without ``fields``, every write counts. The fields of the
  ``domain`` leaves and the ``owners`` fields always count. Names absent from
  the model are ignored, so that an optional module may add one.

A model whose app is not installed is never called and needs no entry
removed. An entry with a problem (unknown owner field, owner field not to
``res.users``, invalid domain, unknown key) is logged as an error when the
registry loads and never signals; the other entries keep working.
"""

SYNC_MODELS: dict[str, dict] = {
    "project.task": {
        "domain": [],
        "owners": ["user_ids"],
        "fields": [
            "name",
            "description",
            "priority",
            "active",
            "tag_ids",
            "date_deadline",
            "state",
            "project_id",
            "geo_task_point",
        ],
    },
}
