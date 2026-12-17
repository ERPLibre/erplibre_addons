// © 2026 TechnoLibre (http://www.technolibre.ca)
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import {registry} from "@web/core/registry";
import {
    FieldGeoEngineEditMapMultiLine,
    fieldGeoEngineEditMapMultiLine,
} from "@base_geoengine/js/widgets/geoengine_edit_map/field_geoengine_edit_map.esm";
import {trackColor, trackLineStyles} from "@geo_track/track_colors";

/**
 * The geo_multi_line widget, drawing the track in its own colour. The layer
 * is built once at mount and the pager re-renders the same component with
 * another record: the style is a function, so it reads the record shown at
 * each render.
 */
export class TrackLineField extends FieldGeoEngineEditMapMultiLine {
    createVectorLayer() {
        const layer = super.createVectorLayer();
        layer.setStyle(() => trackLineStyles(trackColor(this.props.record.resId)));
        return layer;
    }
}

registry.category("fields").add("geo_track_line", {
    ...fieldGeoEngineEditMapMultiLine,
    component: TrackLineField,
});
