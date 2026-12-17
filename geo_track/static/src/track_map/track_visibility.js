// © 2026 TechnoLibre (http://www.technolibre.ca)
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

/**
 * Which tracks of the map are hidden, by record id. A track is visible
 * unless its id is marked hidden, so a track the map has not seen yet shows.
 * A plain class: its owner wraps it in `reactive` so that the panel
 * re-renders on each change.
 */
export class TrackVisibility {
    hidden = {};

    isVisible(resId) {
        return !this.hidden[resId];
    }

    toggle(resId) {
        this.hidden[resId] = this.isVisible(resId);
    }

    setVisible(resIds, visible) {
        for (const resId of resIds) {
            this.hidden[resId] = !visible;
        }
    }

    /** Shows every track: a new object, so every reader sees the change. */
    reset() {
        this.hidden = {};
    }
}
