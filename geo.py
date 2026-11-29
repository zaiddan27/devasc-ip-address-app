"""Offline geography helpers for the "IP location on a map" feature.

Owner: Francis (branch: feature/map-geo)

Standard library only (math), no network. Every function except
haversine_km is total: bad input yields None / a safe default, never an
exception, so the UI can call them on whatever a geolocation API returned.
"""

import math

EARTH_RADIUS_KM = 6371.0088  # mean Earth radius (IUGG)

# Values that mean "the provider did not know" in the app's details dicts.
_UNKNOWN = {"", "n/a", "not available"}


def parse_coords(lat, lon):
    """Return (lat, lon) as floats rounded to 4 dp, or None if unusable.

    Accepts int/float/numeric str. Rejects None, "N/A", "", non-numeric,
    NaN/inf, bool, out-of-range values and exactly (0, 0).
    """
    def to_float(value):
        if isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            number = float(value)
        elif isinstance(value, str):
            try:
                number = float(value.strip())
            except ValueError:
                return None
        else:
            return None
        return number if math.isfinite(number) else None

    la, lo = to_float(lat), to_float(lon)
    if la is None or lo is None:
        return None
    if abs(la) > 90 or abs(lo) > 180:
        return None
    la, lo = round(la, 4), round(lo, 4)
    # (0, 0) is "Null Island" in the Gulf of Guinea: broken or missing
    # geolocation records commonly return it, so treat it as "no location".
    if la == 0 and lo == 0:
        return None
    return (la, lo)


def haversine_km(a, b):
    """Great-circle distance in km between two (lat, lon) points, 1 dp.

    Raises ValueError if a or b is not a pair of numbers.
    """
    try:
        (lat1, lon1), (lat2, lon2) = a, b
        lat1, lon1, lat2, lon2 = (float(v) for v in (lat1, lon1, lat2, lon2))
    except (TypeError, ValueError) as exc:
        raise ValueError("haversine_km needs two (lat, lon) pairs") from exc
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlam = math.radians(lon2 - lon1)
    h = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlam / 2) ** 2
    h = min(1.0, max(0.0, h))  # guard float error before asin
    return round(2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h)), 1)


def format_coords(lat, lon):
    """Format as '14.5995° N, 120.9842° E' (4 dp, hemisphere letters).

    Zero latitude shows N and zero longitude shows E. Unparseable input
    returns "N/A" rather than raising.
    """
    try:
        la, lo = float(lat), float(lon)
        if not (math.isfinite(la) and math.isfinite(lo)):
            return "N/A"
    except (TypeError, ValueError):
        return "N/A"
    ns = "S" if la < 0 else "N"
    ew = "W" if lo < 0 else "E"
    return f"{abs(la):.4f}° {ns}, {abs(lo):.4f}° {ew}"


def _known(value):
    return value is not None and str(value).strip().lower() not in _UNKNOWN


def approx_radius_km(details):
    """Return a rough uncertainty radius in km for an IP geolocation result.

    City known -> 25, else Region -> 100, else Country -> 500, else 1000.
    These are honest rough radii, not provider-measured accuracy: IP
    geolocation is only approximate. Non-dict input counts as nothing known.
    """
    if not isinstance(details, dict):
        return 1000
    if _known(details.get("City")):
        return 25
    if _known(details.get("Region")):
        return 100
    if _known(details.get("Country")):
        return 500
    return 1000


def zoom_for_radius(radius_km):
    """Return a web-map zoom level for an uncertainty radius in km."""
    try:
        r = float(radius_km)
    except (TypeError, ValueError):
        return 3
    if r != r:  # NaN
        return 3
    if r <= 25:
        return 10
    if r <= 100:
        return 8
    if r <= 500:
        return 6
    return 3


def describe_distance(km):
    """Return 'less than 1 km away' or 'about 2,994 km away'."""
    try:
        value = float(km)
        if not math.isfinite(value):
            return "distance unknown"
    except (TypeError, ValueError):
        return "distance unknown"
    if value < 1:
        return "less than 1 km away"
    return f"about {round(value):,} km away"
