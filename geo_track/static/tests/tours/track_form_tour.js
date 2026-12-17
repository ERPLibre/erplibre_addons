// © 2026 TechnoLibre (http://www.technolibre.ca)
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import {registry} from "@web/core/registry";

/**
 * Opens a track's form and waits for the map of its line. OpenLayers adds
 * no layer canvas while its target has no area, so the step times out when
 * no rule gives the geo_track_line field a height.
 */
registry.category("web_tour.tours").add("geo_track_form", {
    steps: () => [
        {
            content: "The form shows the track's name",
            trigger: ".o_form_view .o_field_widget[name='name']",
        },
        {
            content: "The track's line is drawn on a sized map",
            trigger: ".o_field_geo_track_line .ol_map canvas",
        },
    ],
});
