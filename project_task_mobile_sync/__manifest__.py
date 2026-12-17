# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "ERPLibre Mobile Sync on Tasks",
    "summary": "Mobile sync tab on the task: who syncs it from the app",
    "author": "TechnoLibre",
    "website": "https://erplibre.ca",
    "category": "Technical",
    "version": "18.0.1.0.0",
    "license": "AGPL-3",
    "depends": ["erplibre_mobile_sync", "project"],
    "data": [
        "security/project_task_mobile_sync_security.xml",
        "views/project_task_views.xml",
    ],
    "assets": {
        "web.assets_tests": [
            "project_task_mobile_sync/static/tests/tours/**/*",
        ],
    },
    "installable": True,
    "auto_install": True,
    "application": False,
}
