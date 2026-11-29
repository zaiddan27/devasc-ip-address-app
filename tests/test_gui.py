"""Tests for gui.run_action, the bridge between the window and the modules.

No window is opened: run_action is plain Python, and the network calls it
makes are mocked, so these tests run offline and on CI without a display.
"""

from unittest import mock

import pytest

import gui


def test_spaced_label():
    assert gui.spaced("subnet") == "S U B N E T"


def test_subnet_uses_subnet_tools():
    title, data = gui.run_action("subnet", " 192.168.10.0/26 ")
    assert title == "Subnet: 192.168.10.0/26"
    assert data["Netmask"] == "255.255.255.192"
    assert data["Usable hosts"] == 62


def test_classify_uses_subnet_tools():
    title, data = gui.run_action("classify", "10.0.0.5")
    assert title == "Address: 10.0.0.5"
    assert data["Type"] == "Private"


def test_lookup_calls_lookup_module():
    fake = {"Query": "8.8.8.8", "IP": "8.8.8.8", "ISP": "Google LLC"}
    with mock.patch.object(gui.lookup, "lookup", return_value=fake) as patched:
        title, data = gui.run_action("lookup", "8.8.8.8")
    patched.assert_called_once_with("8.8.8.8")
    assert title == "Lookup: 8.8.8.8"
    assert data == fake


def test_bad_input_raises_value_error():
    with pytest.raises(ValueError):
        gui.run_action("subnet", "999.1.1.1/40")


def test_my_ip_keeps_addresses_when_provider_fails():
    with mock.patch.object(gui.ip_info, "get_public_ipv4", return_value="203.0.113.7"), \
         mock.patch.object(gui.ip_info, "get_public_ipv6", return_value=None), \
         mock.patch.object(gui.ip_info, "get_ip_details", side_effect=ConnectionError("offline")):
        title, data = gui.run_action("my_ip")
    assert title == "My public IP"
    assert data["IPv4"] == "203.0.113.7"
    assert data["IPv6"] == "not available on this network"
    assert "offline" in data["Note"]


def test_unknown_feature_raises():
    with pytest.raises(ValueError):
        gui.run_action("nope")


# ---------- map feature ----------
PLACE = {"Query": "8.8.8.8", "IP": "8.8.8.8", "Latitude": 37.4056, "Longitude": -122.0775,
         "City": "Mountain View", "Region": "California", "Country": "United States",
         "ISP": "Google LLC", "Source": "ipwho.is", "Radius km": 25}
HOME = dict(PLACE, Query="", IP="203.0.113.7", Latitude=14.5995, Longitude=120.9842,
            City="Manila", Region="NCR", Country="Philippines")


def _locate(target=None):
    return dict(PLACE if target else HOME)


def test_map_blank_uses_my_ip_and_no_origin_call():
    with mock.patch.object(gui.lookup, "locate", side_effect=_locate) as loc, \
         mock.patch.object(gui.map_view, "save_map", return_value="exports/maps/a.html") as save:
        title, data = gui.run_action("map", "")
    loc.assert_called_once_with(None)
    save.assert_called_once()
    assert save.call_args.args[1] is None
    assert title == "Map: my public IP"
    assert data["Map file"] == "exports/maps/a.html"
    assert "Coordinates" in data and "Distance from you" not in data


def test_map_value_adds_origin_distance_and_caches_it():
    session = {}
    with mock.patch.object(gui.lookup, "locate", side_effect=_locate) as loc, \
         mock.patch.object(gui.map_view, "save_map", return_value="m.html"):
        title, data = gui.run_action("map", "8.8.8.8", session)
        gui.run_action("map", "8.8.8.8", session)
    assert title == "Map: 8.8.8.8"
    assert "km" in data["Distance from you"]
    assert session["origin"]["IP"] == "203.0.113.7"
    assert loc.call_count == 3  # target, origin once, target again


def test_map_origin_failure_does_not_fail_action():
    def locate(target=None):
        if target is None:
            raise ConnectionError("offline")
        return dict(PLACE)
    with mock.patch.object(gui.lookup, "locate", side_effect=locate), \
         mock.patch.object(gui.map_view, "save_map", return_value="m.html"):
        _title, data = gui.run_action("map", "8.8.8.8", {})
    assert data["Map file"] == "m.html"
    assert "Distance from you" not in data


def test_map_lookup_error_propagates():
    with mock.patch.object(gui.lookup, "locate", side_effect=LookupError("no coordinates")):
        with pytest.raises(LookupError):
            gui.run_action("map", "8.8.8.8")


def test_place_from_result_builds_place():
    place = gui.place_from_result({"IP": "8.8.8.8", "Latitude": "37.4056", "Longitude": -122.0775,
                                   "City": "Mountain View"})
    assert place["Latitude"] == 37.4056 and place["Longitude"] == -122.0775
    assert place["Radius km"] == 25 and place["IP"] == "8.8.8.8"


def test_place_from_result_none_without_coordinates():
    assert gui.place_from_result({"Latitude": "N/A", "Longitude": "N/A"}) is None
    assert gui.place_from_result({"Netmask": "255.255.255.0"}) is None
    assert gui.place_from_result(None) is None
