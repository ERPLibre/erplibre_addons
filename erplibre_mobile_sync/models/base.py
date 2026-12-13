# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, models

from ..sync_models import SYNC_MODELS


class Base(models.AbstractModel):
    """Wake the owners' phones when a record of a declared model changes.

    Every model inherits ``base``: a model absent from ``SYNC_MODELS`` goes
    straight to ``super()`` after one dict lookup. The override is a class
    in the registry, not a method set at runtime, so ``base_automation``,
    which deletes the CRUD methods set directly on every registry class when
    its rules change, cannot remove it.
    """

    _inherit = "base"

    def _erplibre_mobile_sync_spec(self):
        """Return the ``SYNC_MODELS`` entry of this model, or None.

        None as well for an entry that ``erplibre.mobile.sync.check`` found
        invalid. Its registry hook stores the valid names; before the hook
        has run (registry still loading), they are computed here, unlogged.
        """
        spec = SYNC_MODELS.get(self._name)
        if spec is None:
            return None
        registry = self.env.registry
        valid = getattr(registry, "_erplibre_mobile_sync_valid", None)
        if valid is None:
            check = self.env["erplibre.mobile.sync.check"]
            valid = check._valid_names(
                SYNC_MODELS, check._check_declarations(SYNC_MODELS)
            )
            registry._erplibre_mobile_sync_valid = valid
        return spec if self._name in valid else None

    def _erplibre_mobile_sync_trigger_fields(self, spec):
        """Return the fields whose write may wake someone, or None for all.

        None when the entry has no ``fields``. Otherwise its ``fields``
        present on the model, plus the fields that the ``domain`` leaves
        start from and the ``owners`` fields: a record leaving the domain or
        changing owners always wakes its former owners.
        """
        if "fields" not in spec:
            return None
        names = {name for name in spec["fields"] if name in self._fields}
        for leaf in spec["domain"]:
            if isinstance(leaf, (list, tuple)) and isinstance(leaf[0], str):
                names.add(leaf[0].split(".", 1)[0])
        names.update(spec["owners"])
        return names

    def _erplibre_mobile_sync_owners(self, spec):
        """Return the users owning the records of ``self`` inside the domain.

        Read in sudo: the owners of a record are not limited to what the
        current user may see. ``owners_method``, when set, names the model
        method that returns them; otherwise they are the users of the
        ``owners`` fields, or the ``create_uid`` of a record whose owner
        fields are all empty, on a model that has one (``_log_access``).
        """
        records = self.sudo().filtered_domain(spec["domain"])
        no_user = records.env["res.users"]
        if not records:
            return no_user
        method = spec.get("owners_method")
        if method:
            return getattr(records, method)()
        creator = "create_uid" in records._fields
        users = no_user
        for record in records:
            owners = no_user.union(*(record[name] for name in spec["owners"]))
            if not owners and creator:
                owners = record.create_uid
            users |= owners
        return users

    def _erplibre_mobile_sync_signal(self, owners):
        """Wake the phones of ``owners`` once the transaction commits.

        The message holds no record field: the app answers any message with
        a pull sync, and a sync it pushed itself only triggers one more pull,
        which writes nothing.
        """
        if owners:
            self.env["erplibre.mobile.device"]._ntfy_signal_users(owners)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        spec = records._erplibre_mobile_sync_spec()
        if spec:
            records._erplibre_mobile_sync_signal(
                records._erplibre_mobile_sync_owners(spec)
            )
        return records

    def write(self, vals):
        spec = self._erplibre_mobile_sync_spec()
        if not spec:
            return super().write(vals)
        trigger = self._erplibre_mobile_sync_trigger_fields(spec)
        if trigger is not None and trigger.isdisjoint(vals):
            return super().write(vals)
        # Owners before and after: a record leaving the domain or changing
        # owners wakes its former owners too.
        owners = self._erplibre_mobile_sync_owners(spec)
        result = super().write(vals)
        self._erplibre_mobile_sync_signal(
            owners | self._erplibre_mobile_sync_owners(spec)
        )
        return result

    def unlink(self):
        spec = self._erplibre_mobile_sync_spec()
        if not spec:
            return super().unlink()
        owners = self._erplibre_mobile_sync_owners(spec)
        result = super().unlink()
        self._erplibre_mobile_sync_signal(owners)
        return result
