# Test cases

This is the test inventory for IP_PAPI (team NEVER GROW OLD, Project Activity 4).

All tests are offline. Network calls, DNS and the web browser are mocked. So the suite gives the same result on any laptop and on the CI servers. Nothing here needs internet access.

The counts below come from `python -m pytest --collect-only -q`. Parametrized cases count one each.

## Summary

| Test file | Module under test | Owner | Tests |
|---|---|---|---|
| `tests/test_geo.py` | `geo.py` | Francis | 75 |
| `tests/test_subnet_tools.py` | `subnet_tools.py` | Francis | 44 |
| `tests/test_lookup.py` | `lookup.py` (incl. `locate`) | John Patrick | 32 |
| `tests/test_ip_info.py` | `ip_info.py` | Jerome | 25 |
| `tests/test_map_view.py` | `map_view.py`, `main.option_map` | Elijah | 21 |
| `tests/test_gui.py` | `gui.py` (logic, no window) | Jerome | 13 |
| `tests/test_ui.py` | `ui.py` | Elijah | 9 |
| **Total** | | | **219** |

## Key test cases for the map feature

| ID | What is checked | Input | Expected result | Test function |
|---|---|---|---|---|
| TC-GEO-01 | Distance Manila to Tokyo | two known city coordinates | between 2,970 and 3,030 km (about 3,000) | `test_manila_tokyo_distance` (`tests/test_geo.py`) |
| TC-GEO-02 | Null Island is "no location" | latitude 0, longitude 0 | `parse_coords` returns `None` | `test_parse_coords_rejected` |
| TC-GEO-03 | Out-of-range coordinates | 90.0001, 0 and 0, 180.0001 | rejected (`None`) | `test_parse_coords_rejected` |
| TC-GEO-04 | Valid edge values | 90, 180 and -90, -180 | accepted, as floats | `test_parse_coords_valid` |
| TC-GEO-05 | Junk values | `None`, "N/A", NaN, inf, True | rejected (`None`) | `test_parse_coords_rejected` |
| TC-GEO-06 | Bad input to distance | `None` or text instead of a pair | `ValueError` | `test_haversine_bad_input_raises_value_error` |
| TC-GEO-07 | Radius tiers | details with City / Region / Country / nothing | 25 / 100 / 500 / 1000 km | `test_approx_radius_km` |
| TC-GEO-08 | Zoom matches radius | 25, 100, 500, 1000 km (and edges) | zoom 10 / 8 / 6 / 3 | `test_zoom_for_radius` |
| TC-IP-01 | ip_info maps coordinates | provider sends numeric strings | floats | `test_coordinates_numeric_strings_become_floats` |
| TC-IP-02 | Coordinates are rounded | many decimal places | 4 decimals | `test_coordinates_rounded_to_four_decimals` |
| TC-IP-03 | Unusable coordinates | `None`, "abc", "12,5", NaN, inf, True | `"N/A"` | `test_coordinates_unusable_values_become_na` |
| TC-IP-04 | Out-of-range coordinates | latitude or longitude too big | `"N/A"` | `test_coordinates_out_of_range_become_na` |
| TC-LOC-01 | Blank target means my IP | `None`, `""`, `"  "` | looks up own IP | `test_locate_my_ip_when_target_blank` |
| TC-LOC-02 | Private address has no map | private IP | `ValueError` | `test_locate_private_address_raises_value_error` |
| TC-LOC-03 | Provider gave no coordinates | `"N/A"` coordinates | `LookupError` | `test_locate_na_coordinates_raises_lookup_error` |
| TC-LOC-04 | Result key order and radius | a public IP | keys in the contract order, ending with `Radius km` | `test_locate_key_order` |
| TC-MAP-01 | Hostile ISP string is escaped | ISP = `</script><img src=x onerror=alert(1)>` | never appears raw in the page | `test_untrusted_strings_never_appear_raw` |
| TC-MAP-02 | CSP and SRI present | any place | CSP meta tag, pinned JS/CSS URLs with integrity hashes, OSM fallback link | `test_html_has_pinned_assets_csp_and_data` |
| TC-MAP-03 | Title is escaped | IP = `<i>&` | `&lt;i&gt;&amp;` in `<title>` | `test_title_is_escaped` |
| TC-MAP-04 | Filename safe for IPv4 and IPv6 | `8.8.8.8`, `2001:4860:4860::8888` | no `:` in the name, matches `map_<ip>_<date>_<time>.html` | `test_save_map_filename_safe_for_ipv4_and_ipv6` |
| TC-MAP-05 | Distance line | place plus a different origin | "Distance: about ..." and a second point | `test_origin_adds_distance_and_second_point` |
| TC-MAP-06 | Own-location or browser failure | origin lookup raises, browser fails | menu option still works | `test_option_map_survives_own_location_failure_and_browser_failure` |
| TC-MAP-07 | Line takes the short way across the Pacific (bug found in real-browser testing) | Mountain View → Philippines | every step < 180° of longitude; path ends near 121° − 360° | `test_great_circle_path_crosses_pacific_not_atlantic` |
| TC-MAP-08 | Map frames both ends, not the whole world | same two places in `build_map_html` | bounds span less than 180° of longitude | `test_build_map_html_embeds_short_way_path` |
| TC-GUI-01 | GUI builds a place from a result | result with coordinates | place dict with radius | `test_place_from_result_builds_place` |
| TC-GUI-02 | No button without coordinates | result without coordinates | `None` | `test_place_from_result_none_without_coordinates` |
| TC-GUI-03 | Map action keeps working | own-location lookup fails | map still returned | `test_map_origin_failure_does_not_fail_action` |
| TC-CI-01 | The CI gate | push or PR with a failing test, lint error, or coverage under the floor | `ci-passed` is red, merge is blocked | not a pytest test: the workflow `.github/workflows/ci.yml` |

## Manual test checklist (live demo)

Automated tests mock the network, so we also check the real thing by hand.

- [ ] **My IP on the map.** Menu option 6, leave blank. The browser opens a map with a marker and circle near your city.
- [ ] **Look up google.com on the map.** Menu option 6, type `google.com`. The map shows the marker, your own point, a line and "Distance: about N km away".
- [ ] **Private address.** Menu option 6, type `192.168.1.1`. You get a friendly message that it has no location. No crash.
- [ ] **No internet.** Turn Wi-Fi off, use option 6. You get a friendly connection message. No crash.
- [ ] **GUI.** Run `python gui.py`, press Ctrl+6, then try a lookup (Ctrl+2) and click **Show on map**.
- [ ] **Exe from CI.** Download `IP_PAPI-windows` from the latest Actions run (Artifacts) and run `IP_PAPI.exe`. It opens and a map works.

## How CI uses these tests

On every push and pull request, GitHub Actions runs `pytest --cov=.` on Ubuntu and Windows, each with Python 3.11 and 3.13. A separate job runs `ruff`. The test job fails if coverage drops below 65%. The single check `ci-passed` must be green before a pull request can merge into `main`. Details are in [`CI_CD.md`](CI_CD.md).
