// © 2026 TechnoLibre (http://www.technolibre.ca)
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
/* global ol */

import {before, describe, expect, test} from "@odoo/hoot";
import {queryAll, queryOne} from "@odoo/hoot-dom";
import {reactive} from "@odoo/owl";
import {
    contains,
    defineWebModels,
    mountWithCleanup,
    onRpc,
    preloadBundle,
} from "@web/../tests/web_test_helpers";
import {loadJS} from "@web/core/assets";
import {registry} from "@web/core/registry";
import {GeoengineRenderer} from "@base_geoengine/js/views/geoengine/geoengine_renderer/geoengine_renderer.esm";
import {RecordsPanel} from "@base_geoengine/js/views/geoengine/records_panel/records_panel.esm";
import {trackLineStyles} from "@geo_track/track_colors";
import {TrackVisibility} from "@geo_track/track_map/track_visibility";
import {TrackRecordsPanel} from "@geo_track/track_map/track_records_panel";
import {
    TrackGeoengineRenderer,
    trackFeatureStyle,
    trackSelectStyle,
} from "@geo_track/track_map/track_geoengine_renderer";
import "@geo_track/track_map/track_geoengine_view";

// chroma (used by base_geoengine's styles) and OpenLayers, as the renderer
// loads them in its onWillStart.
preloadBundle("base_geoengine.assets_jsLibs_geoengine");
before(() => loadJS("/base_geoengine/static/lib/ol-10.5.0/ol.js"));

defineWebModels();

// A feature of the view's own layer, as base_geoengine builds it: the
// record's id, no model.
function ownFeature(id) {
    const feature = new ol.Feature({
        geometry: new ol.geom.MultiLineString([
            [
                [0, 0],
                [1, 1],
            ],
        ]),
        attributes: {label: ""},
    });
    feature.setId(id);
    return feature;
}

// Every prototype method of the renderer (base_geoengine's included)
// without mounting a map.
function bareRenderer() {
    return Object.assign(Object.create(TrackGeoengineRenderer.prototype), {
        trackVisibility: new TrackVisibility(),
        vectorSource: {changed: () => expect.step("changed")},
    });
}

function panelProps() {
    const visibility = reactive(new TrackVisibility());
    return {
        list: {
            resModel: "geo.track",
            records: [1, 2, 3].map((resId) => ({
                id: `r${resId}`,
                resId,
                data: {display_name: `Example track ${"ABC"[resId - 1]}`},
            })),
        },
        visibility,
        onToggleTrack: (resId) => {
            expect.step(`toggle ${resId}`);
            visibility.toggle(resId);
        },
        onSetTracksVisible: (resIds, visible) => {
            expect.step(`${visible ? "show" : "hide"} ${resIds.join(",")}`);
            visibility.setVisible(resIds, visible);
        },
        onDisplayPopupRecord: () => {},
        zoomOnFeature: () => {},
        zoomOutOnFeature: () => {},
    };
}

describe("geo_track track map", () => {
    test("reset shows every track again", () => {
        const v = new TrackVisibility();
        expect(v.isVisible(1)).toBe(true);
        v.toggle(1);
        expect(v.isVisible(1)).toBe(false);
        v.toggle(1);
        expect(v.isVisible(1)).toBe(true);
        v.setVisible([1, 2], false);
        expect(v.isVisible(1)).toBe(false);
        expect(v.isVisible(2)).toBe(false);
        expect(v.isVisible(3)).toBe(true);
        v.reset();
        expect(v.isVisible(1)).toBe(true);
        expect(v.isVisible(2)).toBe(true);
    });

    test("the track layer style hides hidden ids", () => {
        const v = new TrackVisibility();
        const style = trackFeatureStyle(v);
        expect(style(ownFeature(2))).toBe(trackLineStyles("#EE3377"));
        v.toggle(2);
        expect(style(ownFeature(2))).toBe(null);
    });

    test("the select style keeps the colour, widens it, and hides hidden tracks", () => {
        const v = new TrackVisibility();
        const select = trackSelectStyle(v);
        expect(select(ownFeature(3))).toBe(trackLineStyles("#A6761D", true));
        v.toggle(3);
        expect(select(ownFeature(3))).toBe(null);
        const other = new ol.Feature({
            geometry: new ol.geom.Point([0, 0]),
            model: "res.partner",
        });
        expect(select(other).getImage()).toBeInstanceOf(ol.style.Circle);
    });

    test("toggling a track updates the state and redraws the source", () => {
        const renderer = bareRenderer();
        renderer.onToggleTrack(4);
        expect(renderer.trackVisibility.isVisible(4)).toBe(false);
        expect.verifySteps(["changed"]);
        renderer.onSetTracksVisible([4, 5], true);
        expect(renderer.trackVisibility.isVisible(4)).toBe(true);
        expect(renderer.trackVisibility.isVisible(5)).toBe(true);
        expect.verifySteps(["changed"]);
    });

    test("the view's own layer gets the track style, other models keep OCA's", () => {
        const renderer = bareRenderer();
        const own = renderer.styleVectorLayer({model: false}, []);
        expect(own.legend).toBe("");
        expect(own.style(ownFeature(1))).toBe(trackLineStyles("#332288"));
        renderer.trackVisibility.toggle(1);
        expect(own.style(ownFeature(1))).toBe(null);
        const other = renderer.styleVectorLayer(
            {
                model: "res.partner",
                geo_repr: "basic",
                begin_color: "#FF0000",
                layer_opacity: 1,
            },
            []
        );
        expect(other.style(ownFeature(1))[0].getStroke().getColor()).toBe("#333333");
    });

    test("only the track map is changed", () => {
        const views = registry.category("views");
        const trackView = views.get("geo_track_geoengine");
        expect(trackView.Renderer).toBe(TrackGeoengineRenderer);
        expect(trackView.ArchParser).toBe(views.get("geoengine").ArchParser);
        expect(trackView.Controller).toBe(views.get("geoengine").Controller);
        expect(views.get("geoengine").Renderer).toBe(GeoengineRenderer);
        expect(GeoengineRenderer.components.RecordsPanel).toBe(RecordsPanel);
        expect(TrackGeoengineRenderer.components.RecordsPanel).toBe(TrackRecordsPanel);
    });

    test("the panel shows a checkbox and a swatch per track", async () => {
        onRpc("ir.model", "display_name_for", () => [
            {model: "geo.track", display_name: "GPS track"},
        ]);
        await mountWithCleanup(TrackRecordsPanel, {props: panelProps()});
        expect(".o_geo_track_toggle:checked").toHaveCount(3);
        expect(queryAll(".o_geo_track_swatch").map((el) => el.style.backgroundColor)).toEqual([
            "rgb(51, 34, 136)",
            "rgb(238, 51, 119)",
            "rgb(166, 118, 29)",
        ]);
        await contains(".o_geo_track_record:nth-child(2) .o_geo_track_toggle").click();
        expect.verifySteps(["toggle 2"]);
        expect(".o_geo_track_toggle:checked").toHaveCount(2);
        expect(queryOne(".o_geo_track_record:nth-child(2)")).toHaveClass("o_geo_track_hidden");
    });

    test("Show all and Hide all act on the listed tracks only", async () => {
        onRpc("ir.model", "display_name_for", () => [
            {model: "geo.track", display_name: "GPS track"},
        ]);
        const props = panelProps();
        await mountWithCleanup(TrackRecordsPanel, {props});
        expect(".o_geo_track_toggle:checked").toHaveCount(3);
        await contains(".o_geo_track_hide_all").click();
        expect.verifySteps(["hide 1,2,3"]);
        expect(".o_geo_track_toggle:checked").toHaveCount(0);
        await contains(".o_geo_track_records_panel .o_searchview_input").edit(
            "Example track A"
        );
        expect(".o_geo_track_record").toHaveCount(1);
        await contains(".o_geo_track_show_all").click();
        expect.verifySteps(["show 1"]);
        expect(".o_geo_track_toggle:checked").toHaveCount(1);
        expect(props.visibility.isVisible(2)).toBe(false);
    });
});
