"""Tests for geo.py (Francis's module).

Reference distances are computed independently in the tests (or are
well-known published values), not copied from the implementation output.
"""

import math

import pytest

from geo import (
    approx_radius_km,
    describe_distance,
    format_coords,
    haversine_km,
    parse_coords,
    zoom_for_radius,
)

MANILA = (14.5995, 120.9842)
TOKYO = (35.6762, 139.6503)


def _independent_haversine(a, b, r=6371.0088):
    # Spherical law of cosines, a different formula from the module's.
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dl = math.radians(b[1] - a[1])
    c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)
    return r * math.acos(max(-1.0, min(1.0, c)))


# --- haversine_km -----------------------------------------------------------

def test_manila_tokyo_distance():
    d = haversine_km(MANILA, TOKYO)
    assert d == pytest.approx(_independent_haversine(MANILA, TOKYO), rel=0.01)
    assert 2970 <= d <= 3030  # published ~3,000 km


def test_same_point_is_zero():
    assert haversine_km(MANILA, MANILA) == 0.0


def test_antipodes():
    assert haversine_km((0, 0), (0, 180)) == pytest.approx(20015, abs=5)
    assert haversine_km((90, 0), (-90, 0)) == pytest.approx(20015, abs=5)


@pytest.mark.parametrize("a,b", [(None, MANILA), (MANILA, "x"), ((1,), (2, 3)), ((1, "a"), (2, 3))])
def test_haversine_bad_input_raises_value_error(a, b):
    with pytest.raises(ValueError):
        haversine_km(a, b)


# --- parse_coords -----------------------------------------------------------

@pytest.mark.parametrize("lat,lon,expected", [
    (14.5995, 120.9842, (14.5995, 120.9842)),
    ("14.5995", " 120.9842 ", (14.5995, 120.9842)),
    (10, -20, (10.0, -20.0)),
    (14.59951234, 120.98424999, (14.5995, 120.9842)),
    (90, 180, (90.0, 180.0)),
    (-90, -180, (-90.0, -180.0)),
    (0, 5, (0.0, 5.0)),
])
def test_parse_coords_valid(lat, lon, expected):
    assert parse_coords(lat, lon) == expected


@pytest.mark.parametrize("lat,lon", [
    (None, 1), (1, None), (None, None),
    ("N/A", 1), (1, "N/A"), ("", 1), (1, ""),
    ("abc", 1), (1, "1,2"), ([], 1), ({}, 1),
    (float("nan"), 1), (1, float("inf")), (float("-inf"), 1), ("nan", 1), ("inf", 1),
    (True, 1), (1, False),
    (90.0001, 0), (-90.5, 0), (0, 180.0001), (0, -181),
    (0, 0), (0.0, 0.0), ("0", "0"), (0.00001, -0.00001),
])
def test_parse_coords_rejected(lat, lon):
    assert parse_coords(lat, lon) is None


# --- format_coords ----------------------------------------------------------

@pytest.mark.parametrize("lat,lon,expected", [
    (14.5995, 120.9842, "14.5995° N, 120.9842° E"),
    (14.5995, -120.9842, "14.5995° N, 120.9842° W"),
    (-33.8688, 151.2093, "33.8688° S, 151.2093° E"),
    (-33.8688, -70.6693, "33.8688° S, 70.6693° W"),
    (0, 0, "0.0000° N, 0.0000° E"),
    (0, -10, "0.0000° N, 10.0000° W"),
    (-5, 0, "5.0000° S, 0.0000° E"),
])
def test_format_coords(lat, lon, expected):
    assert format_coords(lat, lon) == expected


@pytest.mark.parametrize("lat,lon", [(None, 1), ("x", 1), (float("nan"), 1)])
def test_format_coords_bad_input_does_not_raise(lat, lon):
    assert format_coords(lat, lon) == "N/A"


# --- approx_radius_km / zoom_for_radius -------------------------------------

@pytest.mark.parametrize("details,expected", [
    ({"City": "Manila", "Region": "NCR", "Country": "PH"}, 25),
    ({"City": "N/A", "Region": "NCR", "Country": "PH"}, 100),
    ({"City": "", "Region": "not available", "Country": "PH"}, 500),
    ({"City": None, "Region": "N/A", "Country": "NOT AVAILABLE"}, 1000),
    ({"City": " n/a ", "Region": "N/A", "Country": "Philippines"}, 500),
    ({"Region": "NCR"}, 100),
    ({}, 1000),
    (None, 1000),
    ("junk", 1000),
])
def test_approx_radius_km(details, expected):
    assert approx_radius_km(details) == expected


@pytest.mark.parametrize("radius,expected", [
    (0, 10), (25, 10), (25.1, 8), (100, 8), (100.1, 6),
    (500, 6), (500.1, 3), (1000, 3), (None, 3), ("x", 3),
])
def test_zoom_for_radius(radius, expected):
    assert zoom_for_radius(radius) == expected


# --- describe_distance ------------------------------------------------------

@pytest.mark.parametrize("km,expected", [
    (0, "less than 1 km away"),
    (0.9, "less than 1 km away"),
    (1, "about 1 km away"),
    (2994.4, "about 2,994 km away"),
    (20015.1, "about 20,015 km away"),
    (1234567, "about 1,234,567 km away"),
])
def test_describe_distance(km, expected):
    assert describe_distance(km) == expected
