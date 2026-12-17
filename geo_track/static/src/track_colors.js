// © 2026 TechnoLibre (http://www.technolibre.ca)
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
/* global ol */

// Each colour has a WCAG contrast of at least 3 against OpenStreetMap's land
// colour #F2EFE9; every pair stays apart under normal vision and under the
// deuteranopia, protanopia and tritanopia simulations, and two consecutive
// entries are far apart, since consecutive ids get consecutive entries. A
// track takes the entry (id - 1) % 7, so it keeps its colour from one visit
// to the next.
export const TRACK_PALETTE = [
    "#332288", // indigo
    "#EE3377", // pink
    "#A6761D", // ochre
    "#009988", // teal
    "#000000", // black
    "#7570B3", // lavender
    "#882255", // wine
];

// The white casing under the coloured line sets it apart from the roads of
// the map tiles and from another track it crosses.
export const CASING_COLOR = "#FFFFFF";
export const CASING_WIDTH = 6;
export const LINE_WIDTH = 3;
export const SELECTED_CASING_WIDTH = 9;
export const SELECTED_LINE_WIDTH = 5;

// One array per (colour, selected): OpenLayers calls a style function for
// every feature at every frame.
const stylesCache = new Map();

/**
 * Colour of a track: a positive integer id picks its palette entry; any
 * other value (false, undefined, a virtual id of an unsaved record) gets
 * the first entry.
 */
export function trackColor(resId) {
    if (!Number.isInteger(resId) || resId < 1) {
        return TRACK_PALETTE[0];
    }
    return TRACK_PALETTE[(resId - 1) % TRACK_PALETTE.length];
}

/**
 * [casing, line] styles, stroke only, drawn in that order. Reads the `ol`
 * global at call time: this module loads with the backend assets, before
 * the map widgets load OpenLayers.
 */
export function trackLineStyles(color, selected = false) {
    const key = `${color}|${selected}`;
    let styles = stylesCache.get(key);
    if (!styles) {
        styles = [
            new ol.style.Style({
                stroke: new ol.style.Stroke({
                    color: CASING_COLOR,
                    width: selected ? SELECTED_CASING_WIDTH : CASING_WIDTH,
                }),
            }),
            new ol.style.Style({
                stroke: new ol.style.Stroke({
                    color,
                    width: selected ? SELECTED_LINE_WIDTH : LINE_WIDTH,
                }),
            }),
        ];
        stylesCache.set(key, styles);
    }
    return styles;
}
