# Module interfaces

This is the contract between modules. Each owner can change *how* their module works, but not these names, arguments, return shapes or error types without agreeing with the team, because `main.py` and the other modules depend on them.

All results are plain `dict`s with **string keys in display order** (`ui.show_table` prints them top to bottom). Values are strings or numbers.

## ip_info.py (Jerome)

| Function | Returns | Errors |
|---|---|---|
| `get_public_ipv4()` | IPv4 string, or `None` if it can't be reached | never raises |
| `get_public_ipv6()` | IPv6 string, or `None` if the network has no IPv6 | never raises |
| `get_ip_details(ip=None)` | dict with keys, in order: `IP`, `ISP`, `ASN`, `Country`, `Country code`, `Region`, `City`, `Timezone`, `Latitude`, `Longitude`, `Source` | `ConnectionError` with a friendly message if every API fails |

- `ip=None` means "this computer's public IP".
- Tries ipapi.co first, then ip-api.com. `Source` names the API that answered (`"ipapi.co"` or `"ip-api.com"`).
- Missing fields are `"N/A"`, never absent.
- `Latitude` and `Longitude` are floats rounded to 4 decimals. If the provider gave no usable number (missing, non-numeric, NaN/inf, out of range, or a bool), the value is `"N/A"`. Each coordinate is checked on its own.
- Every HTTP request uses `TIMEOUT = 5` seconds.

## lookup.py (John Patrick)

| Function | Returns | Errors |
|---|---|---|
| `resolve_target(target)` | IP address string | `ValueError` with a friendly message for empty, invalid or unresolvable input |
| `lookup(target)` | dict: `Query`, `IP`, then the `get_ip_details` keys (without repeating `IP`) | `ValueError` for bad input; `ConnectionError` if the APIs fail |

- Private, loopback and other non-public addresses are not sent to the APIs. `lookup` returns `Query`, `IP`, `Note` (e.g. `"Private address - no public provider details"`) instead.

| Function | Returns | Errors |
|---|---|---|
| `locate(target=None)` | dict, in order: `Query`, `IP`, `Latitude`, `Longitude` (floats), `City`, `Region`, `Country`, `ISP`, `Source`, `Radius km` (int) | `ValueError` for bad input or a private/reserved address; `LookupError` if the provider gave no usable coordinates; `ConnectionError` if every API fails |

- `target=None` or blank means "my public IP"; `Query` is then `"My public IP"`.
- Coordinates are checked with `geo.parse_coords`. `Radius km` comes from `geo.approx_radius_km`.
- Missing text fields default to `"N/A"`.

## geo.py (Francis)

Offline only (standard library `math`). Every function except `haversine_km` is total: bad input gives `None` or a safe default, never an exception.

| Function | Returns | Errors |
|---|---|---|
| `parse_coords(lat, lon)` | `(lat, lon)` as floats rounded to 4 decimals, or `None` if unusable | never raises |
| `haversine_km(a, b)` | great-circle distance in km (1 decimal) between two `(lat, lon)` pairs | `ValueError` if either is not a pair of numbers |
| `format_coords(lat, lon)` | text like `14.5995° N, 120.9842° E` (4 decimals); `"N/A"` if unparseable | never raises |
| `approx_radius_km(details)` | rough radius in km: `25` if City known, else `100` if Region, else `500` if Country, else `1000` | never raises (non-dict gives `1000`) |
| `zoom_for_radius(radius_km)` | map zoom: `10` (up to 25 km), `8` (up to 100), `6` (up to 500), else `3` | never raises (bad input gives `3`) |
| `describe_distance(km)` | `"less than 1 km away"` or `"about 2,994 km away"`; `"distance unknown"` if bad | never raises |

- `parse_coords` accepts int, float and numeric strings. It rejects `None`, `"N/A"`, empty or non-numeric text, NaN/inf, bool, out-of-range values (latitude over 90, longitude over 180) and exactly `(0, 0)` ("Null Island", a common sign of a missing location).
- "Known" means not empty, `"N/A"` or `"not available"`.
- Radii are our rough estimate, not provider-measured accuracy.

## map_view.py (Elijah)

Builds a standalone HTML page. A `place` is a `locate()` result (needs at least `Latitude` and `Longitude`; `IP`, `City`, `Region`, `Country`, `ISP`, `Source`, `Radius km` are used when present).

| Function | Returns | Errors |
|---|---|---|
| `osm_url(lat, lon, zoom=10)` | OpenStreetMap link for the point (also the no-JavaScript fallback) | never raises |
| `build_map_html(place, origin=None)` | full HTML5 page as a string | `KeyError`/`ValueError` if coordinates are missing or not numbers |
| `save_map(place, origin=None, folder="exports/maps")` | path of the written file `map_<ip>_<timestamp>.html` (UTF-8) | `OSError` if it can't write |
| `open_in_browser(path_or_url)` | `True` if a browser took it, else `False` | never raises |

- With `origin` (another `locate()` result) the page also shows your location and the distance. If `origin` has the same IP as `place`, it is skipped.
- Safety: MapLibre GL JS 5.24.1 is loaded from unpkg with SRI hashes. The page has a Content-Security-Policy. Place data is in a JSON block (with `<`, `>` and `&` escaped) and written with `textContent`, so provider text can never run as HTML.
- Map tiles come from OpenFreeMap ("liberty" style, no API key).
- In `save_map` the IP is reduced to letters, digits and `-`, so IPv6 addresses make valid filenames on Windows.

## subnet_tools.py (Francis)

Offline only (Python's `ipaddress` module, no network).

| Function | Returns | Errors |
|---|---|---|
| `classify_address(address)` | dict: `Address`, `Version` (`"IPv4"`/`"IPv6"`), `Type`, plus for IPv6 `Expanded` | `ValueError` with a friendly message |
| `subnet_info(cidr)` | dict: `Network`, `Version`, `Prefix length`, `Netmask`, `Wildcard`, `Broadcast`, `First host`, `Last host`, `Usable hosts`, `Total addresses` | `ValueError` with a friendly message |

- `Type` is one of: `Loopback`, `Unspecified`, `Link-local`, `Multicast`, `Shared (CGNAT)`, `Private`, `Reserved`, `Public`.
  - `Private` means only RFC 1918 (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16) and IPv6 Unique Local fc00::/7.
  - `Shared (CGNAT)` is 100.64.0.0/10 (RFC 6598, carrier-grade NAT).
  - `Reserved` covers other special-purpose blocks: documentation (192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24, 2001:db8::/32), benchmarking 198.18.0.0/15, 192.0.0.0/24, 240.0.0.0/4 and 255.255.255.255.
- Accepts host bits set (`192.168.10.5/26` -> network `192.168.10.0/26`).
- IPv6 has no broadcast: `Broadcast` is `"N/A (IPv6)"`. `/31` and `/32` (and IPv6 `/127`, `/128`) follow RFC 3021 (no network/broadcast subtraction).
- Example: `192.168.10.0/26` -> Netmask `255.255.255.192`, Wildcard `0.0.0.63`, Broadcast `192.168.10.63`, First host `192.168.10.1`, Last host `192.168.10.62`, Usable hosts `62`, Total addresses `64`.

## ui.py and main.py (Elijah)

| Function | Returns | Errors |
|---|---|---|
| `show_table(title, data)` | prints a coloured two-column table (Field / Value) with `rich`; falls back to plain text if `rich` is not installed | never raises |
| `export_json(data, path=None)` | path of the written file | `OSError` if it can't write |
| `export_csv(data, path=None)` | path of the written file (`Field,Value` header, one row per key) | `OSError` if it can't write |

- With `path=None`, files go to `exports/result_YYYYMMDD_HHMMSS.json` / `.csv` (folder created if missing).
- `main.py` keeps the menu numbers used in the presentation: 1 My public IP, 2 Look up an IP or domain, 3 Classify an IP address, 4 Subnet calculator, 5 Export last result, 6 Show an IP on a map, 0 Exit.
- `main.py` option 6 (`option_map`) calls `lookup.locate`, saves the page with `map_view.save_map`, opens it, and returns a result table with the file path and OpenStreetMap link. A failure to look up your own location or to open the browser does not fail the option.
- `gui.py` has feature 6 "Map an IP or domain" (Ctrl+6) and a **Show on map** button for results with coordinates. `gui.place_from_result(result)` turns a result table into a `place`, or returns `None` if it has no usable coordinates.
- `main.py` catches `ValueError`, `LookupError` and `ConnectionError` and shows them as friendly messages; the menu never crashes.

## Tests

Each owner adds `tests/test_<module>.py` (pytest). Tests must not need the internet: mock HTTP calls with `unittest.mock`. Run all tests with:

```bash
pip install -r requirements-dev.txt
pytest
```
