// © 2026 TechnoLibre (http://www.technolibre.ca)
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import {useState} from "@odoo/owl";
import {RecordsPanel} from "@base_geoengine/js/views/geoengine/records_panel/records_panel.esm";
import {trackColor} from "@geo_track/track_colors";

/**
 * base_geoengine's record panel with, on each row, a checkbox that shows or
 * hides the track and a swatch of its colour, and the Show all / Hide all
 * buttons. The visibility state belongs to the renderer, which redraws the
 * map; the panel only reads it and reports the user's clicks.
 */
export class TrackRecordsPanel extends RecordsPanel {
    static template = "geo_track.TrackRecordsPanel";
    static props = {
        ...RecordsPanel.props,
        visibility: {type: Object},
        onToggleTrack: {type: Function},
        onSetTracksVisible: {type: Function},
    };

    setup() {
        super.setup();
        this.visibility = useState(this.props.visibility);
    }

    colorOf(resId) {
        return trackColor(resId);
    }

    /**
     * Acts on the rows the panel lists, i.e. those matching the name typed in
     * its own search box: a track filtered out of the list keeps its state.
     */
    setListedTracksVisible(visible) {
        this.props.onSetTracksVisible(
            this.state.records.map((record) => record.resId),
            visible
        );
    }
}
