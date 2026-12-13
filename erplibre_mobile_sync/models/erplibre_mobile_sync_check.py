# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import logging

from odoo import models

from ..sync_models import SYNC_MODELS

_logger = logging.getLogger(__name__)

_KEYS = {"domain", "owners", "owners_method", "fields"}
_OWNER_TYPES = ("many2one", "many2many")


class ErplibreMobileSyncCheck(models.AbstractModel):
    """Validation of ``SYNC_MODELS``, run each time the registry is set up.

    The names of the valid entries are kept in the registry attribute
    ``_erplibre_mobile_sync_valid``, read by ``base``: an entry with a problem
    is logged as an error and never signals, and the registry loads anyway.
    """

    _name = "erplibre.mobile.sync.check"
    _description = "ERPLibre Mobile Sync declaration check"

    def _register_hook(self):
        super()._register_hook()
        problems = self._check_declarations(SYNC_MODELS)
        for name, messages in problems.items():
            for message in messages:
                _logger.error("SYNC_MODELS[%r] ignored: %s", name, message)
        self.env.registry._erplibre_mobile_sync_valid = self._valid_names(
            SYNC_MODELS, problems
        )

    def _valid_names(self, declarations, problems):
        """Return the names of ``declarations`` present and without problems.

        ``problems`` is what ``_check_declarations`` returned for the same
        ``declarations``.
        """
        return frozenset(
            name for name in declarations if name in self.env and name not in problems
        )

    def _check_declarations(self, declarations):
        """Return the problems of ``declarations``, a list per model name.

        A model absent from the registry (its app is not installed) has no
        problem. Read only: the domain is compiled to SQL, never executed
        except for the sub-searches the compilation itself needs.
        """
        problems = {}
        for name, entry in declarations.items():
            if name not in self.env:
                _logger.debug("SYNC_MODELS[%r]: model absent, skipped", name)
                continue
            try:
                messages = self._check_entry(self.env[name].sudo(), entry)
            except Exception as error:  # never block the load
                messages = [f"the entry cannot be checked: {error}"]
            if messages:
                problems[name] = messages
        return problems

    def _check_entry(self, model, entry):
        """Return the problems of one entry of ``model``, as sentences."""
        if not isinstance(entry, dict):
            return ["the entry is not a dict"]
        messages = [f"unknown key {key!r}" for key in sorted(set(entry) - _KEYS)]
        for key in ("domain", "owners"):
            if key not in entry:
                messages.append(f"missing required key {key!r}")
        domain = entry.get("domain", [])
        if not isinstance(domain, list):
            messages.append("'domain' is not a list")
        else:
            try:
                # A sub-search that fails in SQL would leave the cursor in
                # error for the rest of the registry load.
                with self.env.cr.savepoint():
                    model._where_calc(domain, active_test=False)
            except Exception as error:  # any invalid domain
                messages.append(f"invalid 'domain' {domain!r}: {error}")
        owners = entry.get("owners", [])
        if not isinstance(owners, list):
            messages.append("'owners' is not a list")
            owners = []
        for owner in owners:
            field = model._fields.get(owner)
            if field is None:
                messages.append(f"owner field {owner!r} does not exist")
            elif field.type not in _OWNER_TYPES or field.comodel_name != "res.users":
                messages.append(
                    f"owner field {owner!r} is not a many2one or many2many "
                    "to res.users"
                )
        method = entry.get("owners_method")
        if method is not None and not (
            isinstance(method, str) and callable(getattr(model, method, None))
        ):
            messages.append(f"'owners_method' {method!r} is not a model method")
        fields = entry.get("fields", [])
        if not isinstance(fields, list):
            messages.append("'fields' is not a list")
        else:
            for absent in sorted(set(fields) - set(model._fields)):
                _logger.debug(
                    "SYNC_MODELS[%r]: field %r absent, ignored", model._name, absent
                )
        return messages
