"""The only code that talks to the network."""
import requests
from django.conf import settings
from django.core.cache import cache

from .errors import PlanError

METERS_PER_MILE = 1609.344
session = requests.Session()  # reuse the TLS connection between requests


def get_route(start, finish):
    """One OSRM call. Returns (route, number_of_api_calls_made)."""
    path = f"{start[1]:.5f},{start[0]:.5f};{finish[1]:.5f},{finish[0]:.5f}"
    key = f"route:{path}"
    cached = cache.get(key)
    if cached:
        return cached, 0
    try:
        response = session.get(
            f"{settings.OSRM_URL}/route/v1/driving/{path}",
            params={"overview": "full", "geometries": "geojson"},
            headers={"User-Agent": "fuel-route-api"},
            timeout=15,
        )
        body = response.json()
    except (requests.RequestException, ValueError):
        raise PlanError("The routing service is unavailable. Please retry.", 502)
    if body.get("code") == "NoRoute":
        raise PlanError("No driving route exists between these locations.", 422)
    if response.status_code != 200 or body.get("code") != "Ok":
        raise PlanError("The routing service returned an error.", 502)
    best = body["routes"][0]
    route = {
        "miles": best["distance"] / METERS_PER_MILE,
        "seconds": best["duration"],
        "coordinates": best["geometry"]["coordinates"],
    }
    cache.set(key, route)
    return route, 1
