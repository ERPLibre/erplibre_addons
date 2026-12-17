# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "GPS Tracks on To-dos",
    "summary": "Tracks tab on the To-do form, a task without a project",
    "author": "TechnoLibre",
    "website": "https://erplibre.ca",
    "category": "GeoBI",
    "version": "18.0.1.0.0",
    "license": "AGPL-3",
    "depends": ["project_todo", "project_todo_tabs", "project_task_geo"],
    "data": ["views/project_task_views.xml"],
    "installable": True,
    # project_todo_tabs follows as a dependency.
    "auto_install": ["project_todo", "project_task_geo"],
    "application": False,
}
