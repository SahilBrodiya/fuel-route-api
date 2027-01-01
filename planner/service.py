"""Puts the pieces together: locate, route, find stations, choose stops."""
from django.conf import settings

from . import geo
from .data import stations
from .errors import PlanError
from .optimizer import drop_minor_stops
from .routing import get_route
import math
MAX_MAP_POINTS = 1500


def _cheapest_per_bucket(candidates, size):
    best = {}
    for item in candidates:
        bucket = int(item[0] // size)
        if bucket not in best or item[2]["price"] < best[bucket][2]["price"]:
            best[bucket] = item
    return [best[b] for b in sorted(best)]


def _simplify(coordinates):
    step = max(1, math.ceil(len(coordinates) / MAX_MAP_POINTS))
    points = coordinates[::step]
    if points[-1] != coordinates[-1]:
        points = [*points, coordinates[-1]]
    return points


def build_plan(start_text, finish_text):
    start, finish = geo.locate(start_text), geo.locate(finish_text)
    if geo.miles_between(start, finish) < 1:
        raise PlanError("Start and finish are the same place.")
    route, api_calls = get_route(start, finish)
    total = route["miles"]

    nearby = geo.stations_along(route["coordinates"], total, stations(), settings.CORRIDOR_MILES)
    if not nearby:
        raise PlanError("No fuel stations from the price list are near this route.", 422)
    # The trip starts empty: the first fill is the cheapest station in the first stretch.
    first_stretch = [n for n in nearby if n[0] <= settings.BUCKET_MILES] or nearby[:1]
    if first_stretch[0][0] > settings.MAX_RANGE_MILES / 10:
        raise PlanError("No fuel station near the start.", 422)
    origin = min(first_stretch, key=lambda n: n[2]["price"])
    rest = [n for n in nearby if n[0] > settings.BUCKET_MILES]
    candidates = [(0.0, origin[1], origin[2]), *_cheapest_per_bucket(rest, settings.BUCKET_MILES)]

    purchases = drop_minor_stops(
        [(mile, s["price"]) for mile, _, s in candidates],
        total, settings.MAX_RANGE_MILES, settings.MILES_PER_GALLON,
        settings.STOP_PENALTY_USD,
    )
    fuel_stops, total_cost, total_gallons = [], 0.0, 0.0
    for index, gallons in purchases:
        mile, off, station = candidates[index]
        cost = gallons * station["price"]
        total_cost += cost
        total_gallons += gallons
        fuel_stops.append({
            "name": station["name"], "address": station["address"],
            "city": station["city"], "state": station["state"],
            "lat": station["lat"], "lon": station["lon"],
            "mile": round(mile, 1), "approx_miles_off_route": round(off, 1),
            "price_per_gallon": station["price"],
            "gallons": round(gallons, 2), "cost": round(cost, 2),
        })

    return {
        "start": {"query": start_text, "lat": start[0], "lon": start[1]},
        "finish": {"query": finish_text, "lat": finish[0], "lon": finish[1]},
        "distance_miles": round(total, 1),
        "duration_hours": round(route["seconds"] / 3600, 2),
        "total_gallons": round(total_gallons, 2),
        "total_fuel_cost_usd": round(total_cost, 2),
        "fuel_stops": fuel_stops,
        "route": {"type": "LineString", "coordinates": _simplify(route["coordinates"])},
        "routing_api_calls": api_calls,
    }
