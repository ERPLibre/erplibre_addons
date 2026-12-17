// © 2026 TechnoLibre (http://www.technolibre.ca)
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import {registry} from "@web/core/registry";
import {geoengineView} from "@base_geoengine/js/views/geoengine/geoengine_view.esm";
import {TrackGeoengineRenderer} from "@geo_track/track_map/track_geoengine_renderer";

/**
 * The GeoEngine view with the track renderer, chosen by the arch's
 * js_class: other GeoEngine views keep base_geoengine's renderer.
 * geoengineView's props() passes view.Renderer to the controller.
 */
export const trackGeoengineView = {...geoengineView, Renderer: TrackGeoengineRenderer};

registry.category("views").add("geo_track_geoengine", trackGeoengineView);
