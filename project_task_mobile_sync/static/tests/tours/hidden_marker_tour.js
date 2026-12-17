/** @odoo-module **/
// © 2026 TechnoLibre (http://www.technolibre.ca)
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl)

// Edits the visible paragraph of a task description that also holds the
// hidden mobile signature, then saves: the test reads what Odoo stored.
import { registry } from "@web/core/registry";
import { stepUtils } from "@web_tour/tour_service/tour_utils";

registry.category("web_tour.tours").add("project_task_mobile_sync_hidden_marker", {
    steps: () => [
        {
            content: "Focus the description",
            trigger: ".o_field_html[name='description'] div.note-editable.odoo-editor-editable",
            run: "click",
        },
        {
            content: "Rewrite its first paragraph, the only visible one",
            trigger: ".o_field_html[name='description'] div.note-editable.odoo-editor-editable > p:first-child",
            run: "editor Edited in Odoo",
        },
        ...stepUtils.saveForm(),
    ],
});
