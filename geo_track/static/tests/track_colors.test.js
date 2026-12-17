// © 2026 TechnoLibre (http://www.technolibre.ca)
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
/* global ol */

import {before, describe, expect, test} from "@odoo/hoot";
import {preloadBundle} from "@web/../tests/web_test_helpers";
import {loadJS} from "@web/core/assets";
import {registry} from "@web/core/registry";
import {FieldGeoEngineEditMapMultiLine} from "@base_geoengine/js/widgets/geoengine_edit_map/field_geoengine_edit_map.esm";
import {TRACK_PALETTE, trackColor, trackLineStyles} from "@geo_track/track_colors";
import {TrackLineField} from "@geo_track/track_line_field/track_line_field";

// chroma (used by base_geoengine's layer) and OpenLayers, as the widget
// loads them in its onWillStart.
preloadBundle("base_geoengine.assets_jsLibs_geoengine");
before(() => loadJS("/base_geoengine/static/lib/ol-10.5.0/ol.js"));

// "#RRGGBB" → [r, g, b], each channel linearised to [0, 1] (sRGB transfer).
function linearRgb(hex) {
    return [1, 3, 5].map((start) => {
        const channel = parseInt(hex.slice(start, start + 2), 16) / 255;
        return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
    });
}

// WCAG 2 relative luminance.
function luminance(hex) {
    const [r, g, b] = linearRgb(hex);
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

// WCAG 2 contrast ratio, from 1 (same) to 21 (black on white).
function contrast(a, b) {
    const [high, low] = [luminance(a), luminance(b)].sort((x, y) => y - x);
    return (high + 0.05) / (low + 0.05);
}

// CIE L*a*b* through XYZ under the D65 white point.
function lab(hex) {
    const [r, g, b] = linearRgb(hex);
    const xyz = [
        (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047,
        0.2126 * r + 0.7152 * g + 0.0722 * b,
        (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883,
    ];
    const [fx, fy, fz] = xyz.map((t) =>
        t > (6 / 29) ** 3 ? Math.cbrt(t) : t / (3 * (6 / 29) ** 2) + 4 / 29
    );
    return [116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)];
}

// CIE76 colour difference: Euclidean distance in L*a*b*.
function deltaE(a, b) {
    const [la, lb] = [lab(a), lab(b)];
    return Math.hypot(la[0] - lb[0], la[1] - lb[1], la[2] - lb[2]);
}

describe("geo_track track colours", () => {
    test("the palette is legible on OpenStreetMap and distinct", () => {
        expect(TRACK_PALETTE.length).toBe(7);
        expect(new Set(TRACK_PALETTE).size).toBe(7);
        for (const colour of TRACK_PALETTE) {
            expect(contrast(colour, "#F2EFE9")).toBeGreaterThan(3, {message: colour});
        }
        for (let i = 0; i < TRACK_PALETTE.length; i++) {
            for (let j = i + 1; j < TRACK_PALETTE.length; j++) {
                const [a, b] = [TRACK_PALETTE[i], TRACK_PALETTE[j]];
                expect(deltaE(a, b)).toBeGreaterThan(30, {message: `${a} ${b}`});
            }
        }
    });

    test("trackColor is stable and derived from the id", () => {
        expect(trackColor(1)).toBe("#332288");
        expect(trackColor(2)).toBe("#EE3377");
        expect(trackColor(3)).toBe("#A6761D");
        expect(trackColor(8)).toBe("#332288");
        expect(trackColor(15)).toBe(trackColor(1));
        expect(new Set([1, 2, 3, 4, 5, 6, 7].map(trackColor)).size).toBe(7);
        expect(trackColor(false)).toBe(TRACK_PALETTE[0]);
        expect(trackColor(undefined)).toBe(TRACK_PALETTE[0]);
    });

    test("trackLineStyles draws a white casing under the coloured line", () => {
        const styles = trackLineStyles("#EE3377");
        expect(styles.length).toBe(2);
        expect(styles[0].getStroke().getColor()).toBe("#FFFFFF");
        expect(styles[0].getStroke().getWidth()).toBe(6);
        expect(styles[1].getStroke().getColor()).toBe("#EE3377");
        expect(styles[1].getStroke().getWidth()).toBe(3);
        expect(trackLineStyles("#EE3377")).toBe(styles);
        const selected = trackLineStyles("#EE3377", true);
        expect(selected[0].getStroke().getWidth()).toBe(9);
        expect(selected[1].getStroke().getWidth()).toBe(5);
        expect(selected).not.toBe(styles);
    });

    test("the track form line follows its record", () => {
        // The pager re-renders the same field with another record: the
        // layer, built once, must read the record shown at each render.
        const field = {props: {record: {resId: 1}}};
        const layer = TrackLineField.prototype.createVectorLayer.call(field);
        const feature = new ol.Feature();
        expect(layer.getStyle()(feature)[1].getStroke().getColor()).toBe("#332288");
        field.props.record = {resId: 2};
        expect(layer.getStyle()(feature)[1].getStroke().getColor()).toBe("#EE3377");
    });

    test("the geo_track_line widget is opt-in", () => {
        const fields = registry.category("fields");
        expect(fields.get("geo_track_line").component).toBe(TrackLineField);
        expect(fields.get("geo_multi_line").component).toBe(FieldGeoEngineEditMapMultiLine);
    });
});
