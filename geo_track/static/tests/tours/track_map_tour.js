// © 2026 TechnoLibre (http://www.technolibre.ca)
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import {registry} from "@web/core/registry";

// Selector of the panel row whose name contains the given text.
const row = (name) => `.o_geo_track_record:contains(${name})`;

/**
 * Drives the track map of action_geo_track: every listed track starts
 * checked, Hide all unchecks them, one checkbox shows its track alone, and a
 * search in the control panel reloads the list with every track visible.
 */
registry.category("web_tour.tours").add("geo_track_map", {
    steps: () => [
        {
            content: "The OpenLayers map is drawn",
            trigger: "#olmap .ol-viewport",
        },
        {
            content: "Track A starts visible",
            trigger: `${row("Example track A")} .o_geo_track_toggle:checked`,
        },
        {
            content: "Track B starts visible",
            trigger: `${row("Example track B")} .o_geo_track_toggle:checked`,
        },
        {
            content: "Track C starts visible",
            trigger: `${row("Example track C")} .o_geo_track_toggle:checked`,
        },
        {
            content: "Track A's row shows its colour swatch",
            trigger: `${row("Example track A")} .o_geo_track_swatch`,
        },
        {
            content: "Hide every listed track",
            trigger: ".o_geo_track_hide_all",
            run: "click",
        },
        {
            content: "Track A is now hidden",
            trigger: `${row("Example track A")} .o_geo_track_toggle:not(:checked)`,
        },
        {
            content: "Track C is now hidden",
            trigger: `${row("Example track C")} .o_geo_track_toggle:not(:checked)`,
        },
        {
            content: "Show track B alone",
            trigger: `${row("Example track B")} .o_geo_track_toggle`,
            run: "click",
        },
        {
            content: "Track B is checked again",
            trigger: `${row("Example track B")} .o_geo_track_toggle:checked`,
        },
        {
            content: "The row of a hidden track is dimmed",
            trigger: `${row("Example track A")}.o_geo_track_hidden`,
        },
        {
            content: "Search the tracks by name in the control panel",
            trigger: ".o_control_panel .o_searchview_input",
            run: "edit Example track",
        },
        {
            content: "Apply the search",
            trigger: ".o_control_panel .o_searchview_input",
            run: "press Enter",
        },
        {
            content: "The search facet is applied",
            trigger: ".o_control_panel .o_facet_value:contains(Example track)",
        },
        {
            content: "The new search shows track A again",
            trigger: `${row("Example track A")} .o_geo_track_toggle:checked`,
        },
        {
            content: "The new search shows track C again",
            trigger: `${row("Example track C")} .o_geo_track_toggle:checked`,
        },
    ],
});
