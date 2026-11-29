"""Map view for IP_PAPI: show an IP's approximate location on a map.

Owner: Elijah (branch: feature/map-view)
Tech: MapLibre GL JS (CDN, SRI-pinned) + OpenFreeMap vector tiles - free, no
API key. OSM's own raster tiles are avoided on purpose: their tile policy
needs a Referer header, which a local file:// page never sends.

Security note: place data comes from third-party APIs (ISP names etc.), so it
is never pasted into HTML or JS source. It travels in one JSON block and the
page fills the card with textContent only.
"""

import html
import json
import re
import webbrowser
from datetime import datetime
from pathlib import Path

import geo

# 6.x ships ES modules only (no classic <script> build), so we pin 5.24.1.
MAPLIBRE_VERSION = "5.24.1"
JS_URL = f"https://unpkg.com/maplibre-gl@{MAPLIBRE_VERSION}/dist/maplibre-gl.js"
CSS_URL = f"https://unpkg.com/maplibre-gl@{MAPLIBRE_VERSION}/dist/maplibre-gl.css"
JS_SRI = "sha384-nXMl9YiLoSG5KBPTFgvxVuIqQQcqIvo0bFrvoEaGJC6r7IibIzF1S36Zbf/sKBtL"
CSS_SRI = "sha384-uTttxo/aOKbdE5RlD/SPzSDoDmNvGlUYPjONi2MN/b7c9HPSvW07OIuyP7uL6jxK"
STYLE_URL = "https://tiles.openfreemap.org/styles/liberty"

CSP = (
    "default-src 'none'; "
    "script-src 'self' https://unpkg.com 'unsafe-inline'; "
    "style-src https://unpkg.com 'unsafe-inline'; "
    "img-src data: blob: https:; "
    "connect-src https://tiles.openfreemap.org; "
    "worker-src blob:; "
    "font-src https://tiles.openfreemap.org; "
    "child-src blob:"
)


def osm_url(lat, lon, zoom=10):
    """OpenStreetMap link - also the no-JavaScript / no-WebGL fallback."""
    return f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map={zoom}/{lat}/{lon}"


def _point(place):
    return {
        "lat": float(place["Latitude"]),
        "lon": float(place["Longitude"]),
        "ip": str(place.get("IP", "")),
        "label": ", ".join(
            str(place[k]) for k in ("City", "Region", "Country") if place.get(k)
        ),
    }


def _json_for_html(data):
    """JSON that is safe to embed inside a <script> element."""
    text = json.dumps(data, ensure_ascii=False)
    return (
        text.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace(" ", "\\u2028")
        .replace(" ", "\\u2029")
    )


def build_map_html(place, origin=None):
    """Return a complete standalone HTML5 page showing `place` (plus a line
    to `origin` when given and it is a different IP)."""
    radius = int(place.get("Radius km") or 0)
    zoom = int(geo.zoom_for_radius(radius))
    lat, lon = float(place["Latitude"]), float(place["Longitude"])
    link = osm_url(lat, lon, zoom)
    point = _point(place)

    data = {
        "place": point,
        "radius_km": radius,
        "zoom": zoom,
        "style": STYLE_URL,
        "card": {
            "IP": point["ip"],
            "Location": point["label"] or "unknown",
            "ISP": str(place.get("ISP", "") or "unknown"),
            "Coordinates": geo.format_coords(lat, lon),
            "Source": str(place.get("Source", "") or "unknown"),
        },
        "note": (
            f"IP geolocation is approximate (about ±{radius} km). "
            "It shows the provider's network location, not a street address."
        ),
        "origin": None,
        "distance": None,
        "legend": None,
    }
    # Same IP as the place -> a zero-length line is just noise, so skip it.
    if origin and str(origin.get("IP", "")) != point["ip"]:
        km = geo.haversine_km(
            (lat, lon), (float(origin["Latitude"]), float(origin["Longitude"]))
        )
        data["origin"] = _point(origin)
        data["legend"] = f"● {point['ip']} (looked up)   ○ You, {data['origin']['ip']}"
        data["distance"] = "Distance: " + geo.describe_distance(km)

    title = html.escape(f"IP_PAPI map - {point['ip']}")
    css = f'<link rel="stylesheet" href="{CSS_URL}" integrity="{CSS_SRI}" crossorigin="anonymous">'
    js = f'<script src="{JS_URL}" integrity="{JS_SRI}" crossorigin="anonymous"></script>'
    return (
        _TEMPLATE.replace("%%TITLE%%", title)
        .replace("%%CSP%%", html.escape(CSP, quote=True))
        .replace("%%CSS%%", css)
        .replace("%%JS%%", js)
        .replace("%%OSM%%", html.escape(link, quote=True))
        .replace("%%DATA%%", _json_for_html(data))
    )


def save_map(place, origin=None, folder="exports/maps"):
    """Write the map page to <folder>/map_<ip>_<timestamp>.html; return the path."""
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    # ':' and '.' are awkward in filenames (and ':' is illegal on Windows).
    safe_ip = re.sub(r"[^A-Za-z0-9]+", "-", str(place.get("IP", "ip"))).strip("-") or "ip"
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = out / f"map_{safe_ip}_{stamp}.html"
    path.write_text(build_map_html(place, origin), encoding="utf-8")
    return str(path)


def open_in_browser(path_or_url):
    """Open a file path or URL in the default browser. Never raises."""
    try:
        target = str(path_or_url)
        if not re.match(r"^[A-Za-z][A-Za-z0-9+.-]+://", target):
            target = Path(target).resolve().as_uri()
        return bool(webbrowser.open(target))
    except Exception:
        return False


# Colours are the "paper" palette from ui.py: ink 111111/333333, grey 777777,
# taupe BEB8AD / E6E1D7, paper F6F4EE.
_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="%%CSP%%">
<title>%%TITLE%%</title>
%%CSS%%
<style>
  :root { --ink:#111; --ink2:#333; --mute:#777; --taupe:#beb8ad; --sand:#e6e1d7; --paper:#f6f4ee; }
  html, body { height:100%; margin:0; }
  body { font:14px/1.45 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color:var(--ink); background:var(--paper); }
  #map { position:absolute; inset:0; }
  #card { position:absolute; top:12px; left:12px; z-index:2; box-sizing:border-box; width:min(340px, calc(100vw - 24px));
          max-height:calc(100vh - 24px); overflow:auto; padding:14px 16px; background:var(--paper);
          border:1px solid var(--taupe); box-shadow:0 2px 10px rgba(0,0,0,.15); }
  #card h1 { margin:0 0 8px; font-size:11px; letter-spacing:.25em; text-transform:uppercase; }
  #card dl { margin:0; display:grid; grid-template-columns:auto 1fr; gap:3px 12px; }
  #card dt { color:var(--mute); }
  #card dd { margin:0; font-weight:600; overflow-wrap:anywhere; }
  #card p { margin:10px 0 0; color:var(--ink2); font-size:12.5px; }
  #card a { color:var(--ink); }
  #dist { font-weight:700; border-top:1px solid var(--taupe); padding-top:8px; }
  #fallback { display:none; position:absolute; inset:0; z-index:3; padding:24px; background:var(--sand); }
  #fallback p { max-width:420px; margin:80px auto 0; padding:16px; background:var(--paper); border:1px solid var(--taupe); }
  .mark { width:16px; height:16px; border-radius:50%; background:var(--ink); border:3px solid var(--paper); box-shadow:0 0 0 1px var(--ink); cursor:pointer; }
  .mark.origin { width:18px; height:18px; box-sizing:border-box; background:transparent; border:4px solid var(--ink); box-shadow:0 0 0 2px var(--paper); }
  #legend { font-weight:600; }
  .maplibregl-ctrl-attrib { font-size:11px; }
</style>
</head>
<body>
<div id="map" role="img" aria-label="Map of the approximate IP location"></div>
<section id="card" aria-label="IP location details">
  <h1>IP_PAPI &middot; Map</h1>
  <dl id="rows"></dl>
  <p id="legend" hidden></p>
  <p id="dist" hidden></p>
  <p id="note"></p>
  <p><a href="%%OSM%%" target="_blank" rel="noopener noreferrer">Open in OpenStreetMap</a></p>
  <p>Circle: approximate area. Map data: OpenFreeMap &copy; OpenMapTiles, data from OpenStreetMap.</p>
</section>
<div id="fallback"><p>The interactive map could not be shown (WebGL or the network may be unavailable). <a href="%%OSM%%" target="_blank" rel="noopener noreferrer">Open this location in OpenStreetMap</a>.</p></div>
<noscript><div style="position:absolute;inset:0;z-index:4;padding:24px;background:#e6e1d7"><p>This map needs JavaScript. <a href="%%OSM%%">Open this location in OpenStreetMap</a>.</p></div></noscript>
<script type="application/json" id="place-data">%%DATA%%</script>
%%JS%%
<script>
(function () {
  var d = JSON.parse(document.getElementById('place-data').textContent);
  var rows = document.getElementById('rows');
  Object.keys(d.card).forEach(function (k) {
    var dt = document.createElement('dt'), dd = document.createElement('dd');
    dt.textContent = k; dd.textContent = d.card[k];
    rows.appendChild(dt); rows.appendChild(dd);
  });
  document.getElementById('note').textContent = d.note;
  if (d.legend) { var lg = document.getElementById('legend'); lg.textContent = d.legend; lg.hidden = false; }
  if (d.distance) { var el = document.getElementById('dist'); el.textContent = d.distance; el.hidden = false; }

  function fail() { document.getElementById('fallback').style.display = 'block'; }
  function ring(lon, lat, km) {
    var pts = [], r = km / 6371, la = lat * Math.PI / 180, lo = lon * Math.PI / 180;
    for (var i = 0; i <= 64; i++) {
      var b = 2 * Math.PI * (i % 64) / 64;
      var la2 = Math.asin(Math.sin(la) * Math.cos(r) + Math.cos(la) * Math.sin(r) * Math.cos(b));
      var lo2 = lo + Math.atan2(Math.sin(b) * Math.sin(r) * Math.cos(la), Math.cos(r) - Math.sin(la) * Math.sin(la2));
      pts.push([((lo2 * 180 / Math.PI + 540) % 360) - 180, la2 * 180 / Math.PI]);
    }
    return pts;
  }
  function marker(p, cls, map) {
    var who = cls === 'origin' ? 'You: ' : '';
    var text = who + p.ip + (p.label ? ' - ' + p.label : '');
    var el = document.createElement('div'); el.className = 'mark ' + cls;
    el.title = text; el.setAttribute('aria-label', text); el.setAttribute('role', 'img');
    var popup = new maplibregl.Popup({ offset: 12 }).setText(text);  // setText: data is never parsed as HTML
    new maplibregl.Marker({ element: el }).setLngLat([p.lon, p.lat]).setPopup(popup).addTo(map);
  }
  try {
    var p = d.place, o = d.origin;
    var map = new maplibregl.Map({ container: 'map', style: d.style, center: [p.lon, p.lat], zoom: d.zoom, attributionControl: false });
    map.addControl(new maplibregl.AttributionControl({ compact: false }));
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
    map.on('error', function () { if (!styleReady) { fail(); } });  // one failed tile must not hide a working map
    // style.load fires when the style is parsed; 'load' and the style-loaded check wait for every tile.
    var overlayDone = false, styleReady = false;
    function addOverlay() {
      if (overlayDone) { return; }
      overlayDone = true;
      map.addSource('area', { type: 'geojson', data: { type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [ring(p.lon, p.lat, d.radius_km)] } } });
      map.addLayer({ id: 'area-fill', type: 'fill', source: 'area', paint: { 'fill-color': '#333333', 'fill-opacity': 0.15 } });
      map.addLayer({ id: 'area-line', type: 'line', source: 'area', paint: { 'line-color': '#111111', 'line-width': 1.5, 'line-dasharray': [2, 2] } });
      if (o) {
        map.addSource('link', { type: 'geojson', data: { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: [[o.lon, o.lat], [p.lon, p.lat]] } } });
        map.addLayer({ id: 'link-line', type: 'line', source: 'link', paint: { 'line-color': '#111111', 'line-width': 2, 'line-dasharray': [3, 2] } });
      }
    }
    map.on('style.load', function () { styleReady = true; addOverlay(); });
    setTimeout(function () { if (!styleReady) { fail(); } }, 15000);
    marker(p, 'place', map);
    if (o) {
      marker(o, 'origin', map);
      map.fitBounds([[Math.min(p.lon, o.lon), Math.min(p.lat, o.lat)], [Math.max(p.lon, o.lon), Math.max(p.lat, o.lat)]],
                    { padding: { top: 60, bottom: 60, left: 60, right: 60 }, animate: false });
    }
  } catch (err) { fail(); }
})();
</script>
</body>
</html>
"""
