"""Tests for map_view.py and main.option_map - offline, no browser, no network.

Owner: Elijah (branch: feature/map-view)
"""

import json
import re

import main
import map_view

EVIL = "</script><img src=x onerror=alert(1)>"
QUOTES = '"quotes" & <b>'

MANILA = {
    "Query": "8.8.8.8", "IP": "8.8.8.8", "Latitude": 14.5995, "Longitude": 120.9842,
    "City": "Manila", "Region": "NCR", "Country": "Philippines", "ISP": "Example ISP",
    "Source": "test", "Radius km": 25,
}
TOKYO = dict(MANILA, IP="1.1.1.1", Query="1.1.1.1", Latitude=35.6762, Longitude=139.6503, City="Tokyo")


def _data(page):
    block = re.search(r'id="place-data">(.*?)</script>', page, re.S).group(1)
    return json.loads(block)


def test_osm_url_format():
    assert map_view.osm_url(14.5, 120.9, 8) == (
        "https://www.openstreetmap.org/?mlat=14.5&mlon=120.9#map=8/14.5/120.9"
    )
    assert map_view.osm_url(1, 2).endswith("#map=10/1/2")


def test_html_has_pinned_assets_csp_and_data():
    page = map_view.build_map_html(MANILA)
    assert page.startswith("<!DOCTYPE html>")
    assert f'src="{map_view.JS_URL}" integrity="{map_view.JS_SRI}" crossorigin="anonymous"' in page
    assert f'href="{map_view.CSS_URL}" integrity="{map_view.CSS_SRI}" crossorigin="anonymous"' in page
    assert 'http-equiv="Content-Security-Policy"' in page
    assert "default-src &#x27;none&#x27;" in page
    assert "Open in OpenStreetMap" in page and "<noscript>" in page
    data = _data(page)
    assert data["place"]["lat"] == 14.5995 and data["radius_km"] == 25
    assert "approximate (about \u00b125 km)" in data["note"]
    assert data["distance"] is None


def test_untrusted_strings_never_appear_raw():
    place = dict(MANILA, ISP=EVIL, City=QUOTES, IP="9.9.9.9<x>")
    page = map_view.build_map_html(place)
    assert EVIL not in page and "<img" not in page
    assert QUOTES not in page and "<b>" not in page
    assert "\\u003c/script\\u003e\\u003cimg src=x onerror=alert(1)\\u003e" in page
    assert "\\u0026" in page
    # The data still round-trips intact through JSON.
    assert _data(page)["card"]["ISP"] == EVIL
    # Only our own script blocks exist (CDN, data, code).
    assert page.count("</script>") == 3


def test_title_is_escaped():
    page = map_view.build_map_html(dict(MANILA, IP="<i>&"))
    assert "<title>IP_PAPI map - &lt;i&gt;&amp;</title>" in page


def test_origin_adds_distance_and_second_point():
    data = _data(map_view.build_map_html(MANILA, TOKYO))
    assert data["distance"].startswith("Distance: about ")
    assert data["origin"]["ip"] == "1.1.1.1"


def test_overlay_uses_style_load_and_legend_only_with_origin():
    page = map_view.build_map_html(MANILA, TOKYO)
    assert "map.on('style.load', function () { styleReady = true; addOverlay(); })" in page
    assert "isStyleLoaded" not in page and "styledata" not in page
    assert "if (!styleReady) { fail(); }" in page
    assert "map.on('load'" not in page
    assert ".setText(" in page and "setHTML" not in page
    legend = _data(page)["legend"]
    assert "8.8.8.8 (looked up)" in legend and "You, 1.1.1.1" in legend
    assert _data(map_view.build_map_html(MANILA))["legend"] is None


def test_no_origin_or_same_ip_means_no_distance():
    assert _data(map_view.build_map_html(MANILA))["origin"] is None
    same = _data(map_view.build_map_html(MANILA, dict(TOKYO, IP="8.8.8.8")))
    assert same["origin"] is None and same["distance"] is None


def test_save_map_filename_safe_for_ipv4_and_ipv6(tmp_path):
    for ip in ("8.8.8.8", "2001:4860:4860::8888"):
        path = map_view.save_map(dict(MANILA, IP=ip), folder=str(tmp_path / "maps"))
        name = path.replace("\\", "/").rsplit("/", 1)[1]
        assert ":" not in name and re.fullmatch(r"map_[A-Za-z0-9-]+_\d{8}_\d{6}\.html", name)
        with open(path, encoding="utf-8") as f:
            assert ip in f.read()


def test_save_map_writes_utf8(tmp_path):
    path = map_view.save_map(dict(MANILA, City="Mal\u00e9"), folder=str(tmp_path))
    assert "Mal\u00e9" in open(path, encoding="utf-8").read()


def test_open_in_browser_file_path_becomes_uri(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(map_view.webbrowser, "open", lambda u: seen.append(u) or True)
    f = tmp_path / "m.html"
    assert map_view.open_in_browser(str(f)) is True
    assert seen[0].startswith("file://") and seen[0].endswith("m.html")


def test_open_in_browser_url_passthrough_and_failure(monkeypatch):
    seen = []
    monkeypatch.setattr(map_view.webbrowser, "open", lambda u: seen.append(u) or True)
    map_view.open_in_browser("https://example.org/x")
    assert seen == ["https://example.org/x"]

    def boom(_):
        raise RuntimeError("no browser")

    monkeypatch.setattr(map_view.webbrowser, "open", boom)
    assert map_view.open_in_browser("x.html") is False


# ---------------------------------------------------------------------------
# main.option_map
# ---------------------------------------------------------------------------


def _wire(monkeypatch, answer, locate, opened=True):
    shown = []
    monkeypatch.setattr(main.ui, "ask", lambda p: answer)
    monkeypatch.setattr(main.ui, "show_table", lambda t, d: shown.append((t, d)))
    monkeypatch.setattr(main.lookup, "locate", locate)
    monkeypatch.setattr(main.map_view, "save_map", lambda place, origin=None: "exports/maps/x.html")
    monkeypatch.setattr(main.map_view, "open_in_browser", lambda p: opened)
    monkeypatch.setattr(main, "_my_place", None)
    monkeypatch.setattr(main, "_my_place_tried", False)
    return shown


def test_option_map_with_target_adds_distance(monkeypatch):
    calls = []

    def locate(target=None):
        calls.append(target)
        return TOKYO if target is None else MANILA

    shown = _wire(monkeypatch, "8.8.8.8", locate)
    result = main.option_map()
    assert calls == ["8.8.8.8", None]
    assert result["Distance from you"].startswith("about ")
    assert result["Map file"] == "exports/maps/x.html"
    assert "Coordinates" in result and "OpenStreetMap" in result and "Note" not in result
    assert shown[0][0] == "Map: 8.8.8.8"


def test_option_map_survives_own_location_failure_and_browser_failure(monkeypatch):
    def locate(target=None):
        if target is None:
            raise ConnectionError("down")
        return MANILA

    _wire(monkeypatch, "8.8.8.8", locate, opened=False)
    result = main.option_map()
    assert "Distance from you" not in result
    assert "Note" in result


def test_option_map_blank_means_my_ip_and_no_origin_lookup(monkeypatch):
    calls = []
    _wire(monkeypatch, "", lambda target=None: calls.append(target) or MANILA)
    main.option_map()
    assert calls == [None]


def test_menu_has_map_option():
    assert main.MENU["6"][1] is main.option_map


# --- great_circle_path: the line must take the short way round the globe ---

MTV = (37.423, -122.0834)
PASIG = (14.5764, 121.0851)


def test_great_circle_path_endpoints():
    path = map_view.great_circle_path(MTV, PASIG)
    assert path[0] == [MTV[1], MTV[0]]
    assert path[-1][1] == PASIG[0]
    assert (path[-1][0] - PASIG[1]) % 360 in (0, 360) or abs((path[-1][0] - PASIG[1]) % 360) < 1e-9


def test_great_circle_path_crosses_pacific_not_atlantic():
    path = map_view.great_circle_path(MTV, PASIG)
    assert all(abs(b[0] - a[0]) < 180 for a, b in zip(path, path[1:], strict=False))
    assert path[-1][0] < -180  # went west: 121.0851 - 360
    assert abs(path[-1][0] - (PASIG[1] - 360)) < 1e-9
    assert 14 <= max(abs(p[1]) for p in path) <= 60


def test_great_circle_path_short_route_keeps_normal_longitudes():
    path = map_view.great_circle_path((14.5995, 120.9842), (35.6762, 139.6503))
    assert all(0 < p[0] < 180 for p in path)


def test_great_circle_path_identical_points():
    assert map_view.great_circle_path((10, 20), (10, 20)) == [[20, 10], [20, 10]]


def test_great_circle_path_antipodal_does_not_crash():
    path = map_view.great_circle_path((0, 0), (0, 180))
    assert len(path) > 1 and path[0] == [0, 0]


def test_build_map_html_embeds_short_way_path():
    mtv = dict(MANILA, IP="8.8.8.8", Latitude=MTV[0], Longitude=MTV[1], City="Mountain View")
    pasig = dict(MANILA, IP="2.2.2.2", Latitude=PASIG[0], Longitude=PASIG[1], City="Pasig")
    data = _data(map_view.build_map_html(mtv, pasig))
    lons = [p[0] for p in data["path"]]
    assert max(lons) - min(lons) < 180
    assert data["bounds"][1][0] - data["bounds"][0][0] < 180
    assert data["origin"]["lon"] == data["path"][-1][0]
    assert _data(map_view.build_map_html(mtv))["path"] is None
