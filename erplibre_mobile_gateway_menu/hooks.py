# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

# Sequence of menu_erplibre_sms_root in erplibre_mobile_gateway's menus.xml,
# where the menu is a top-level application.
GATEWAY_ROOT_SEQUENCE = 95


def uninstall_hook(env):
    """Put the gateway menu back on top, where its own module declares it.

    The menu is a record of erplibre_mobile_gateway: uninstalling this module
    deletes only the records it created and reverts nothing it wrote on
    another module's record, so the menu would stay inside the ERPLibre
    Mobile application. Does nothing when the menu no longer exists.
    """
    menu = env.ref(
        "erplibre_mobile_gateway.menu_erplibre_sms_root", raise_if_not_found=False
    )
    if menu:
        menu.write({"parent_id": False, "sequence": GATEWAY_ROOT_SEQUENCE})
