// © 2026 TechnoLibre (http://www.technolibre.ca)
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import {onWillUpdateProps, reactive} from "@odoo/owl";
import {GeoengineRenderer} from "@base_geoengine/js/views/geoengine/geoengine_renderer/geoengine_renderer.esm";
import {trackColor, trackLineStyles} from "@geo_track/track_colors";
import {TrackRecordsPanel} from "@geo_track/track_map/track_records_panel";
import {TrackVisibility} from "@geo_track/track_map/track_visibility";

/**
 * Style of the view's own layer, whose features carry the track's id:
 * each track in its colour, nothing for a hidden one.
 */
export function trackFeatureStyle(visibility) {
    return (feature) =>
        visibility.isVisible(feature.getId())
            ? trackLineStyles(trackColor(feature.getId()))
            : null;
}

/**
 * Style of a hovered or clicked feature. OpenLayers' Select sets it on the
 * feature itself, over the layer style: a track keeps its colour, wider,
 * and stays hidden when its checkbox is off. A feature of another layer
 * (it carries that layer's model) keeps base_geoengine's style.
 */
export function trackSelectStyle(visibility) {
    return (feature) => {
        if (feature.get("model")) {
            return GeoengineRenderer.prototype.selectStyle(feature);
        }
        return visibility.isVisible(feature.getId())
            ? trackLineStyles(trackColor(feature.getId()), true)
            : null;
    };
}

/**
 * The GeoEngine renderer of the track map: one colour per track and a
 * checkbox per track in the record panel. Layers of other models keep
 * base_geoengine's styles.
 */
export class TrackGeoengineRenderer extends GeoengineRenderer {
    static template = "geo_track.TrackGeoengineRenderer";
    static components = {...GeoengineRenderer.components, RecordsPanel: TrackRecordsPanel};

    setup() {
        super.setup();
        this.trackVisibility = reactive(new TrackVisibility());
        // registerInteraction reads this.selectStyle when onMounted runs
        // renderMap: set here in setup(), before that, this instance
        // property shadows base_geoengine's selectStyle method.
        this.selectStyle = trackSelectStyle(this.trackVisibility);
        onWillUpdateProps((nextProps) => {
            // The model builds a new root on each search or filter: every
            // track of the new result shows.
            if (nextProps.data !== this.props.data) {
                this.trackVisibility.reset();
            }
        });
    }

    styleVectorLayer(cfg, data) {
        if (cfg.model) {
            return super.styleVectorLayer(cfg, data);
        }
        return {style: trackFeatureStyle(this.trackVisibility), legend: ""};
    }

    onToggleTrack(resId) {
        this.trackVisibility.toggle(resId);
        this.redrawTracks();
    }

    onSetTracksVisible(resIds, visible) {
        this.trackVisibility.setVisible(resIds, visible);
        this.redrawTracks();
    }

    /**
     * OpenLayers redraws a layer when its source's revision changes, not when
     * the state its style function reads does.
     */
    redrawTracks() {
        this.vectorSource?.changed();
    }
}
