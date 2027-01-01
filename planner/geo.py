"""Offline location lookup and the geometry needed to place stations on a route."""
import math
import re
from collections import defaultdict

from .data import cities
from .errors import PlanError

EARTH_RADIUS_MILES = 3958.8

STATES = dict(pair.split(":") for pair in (
    "alabama:AL,alaska:AK,arizona:AZ,arkansas:AR,california:CA,colorado:CO,connecticut:CT,"
    "delaware:DE,district of columbia:DC,florida:FL,georgia:GA,hawaii:HI,idaho:ID,illinois:IL,"
    "indiana:IN,iowa:IA,kansas:KS,kentucky:KY,louisiana:LA,maine:ME,maryland:MD,massachusetts:MA,"
    "michigan:MI,minnesota:MN,mississippi:MS,missouri:MO,montana:MT,nebraska:NE,nevada:NV,"
    "new hampshire:NH,new jersey:NJ,new mexico:NM,new york:NY,north carolina:NC,north dakota:ND,"
    "ohio:OH,oklahoma:OK,oregon:OR,pennsylvania:PA,rhode island:RI,south carolina:SC,"
    "south dakota:SD,tennessee:TN,texas:TX,utah:UT,vermont:VT,virginia:VA,washington:WA,"
    "west virginia:WV,wisconsin:WI,wyoming:WY"
).split(","))


def miles_between(a, b):
    """Great-circle distance between two (lat, lon) points."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(h))


def _normalise(name):
    name = re.sub(r"[.'’]", "", name.lower()).replace("-", " ")
    name = " ".join(name.split())
    name = re.sub(r"^st ", "saint ", name)
    name = re.sub(r"^ft ", "fort ", name)
    return re.sub(r"^mt ", "mount ", name)


def locate(text):
    """Turn "City, ST" or "lat,lon" into (lat, lon) without any network call."""
    parts = [p.strip() for p in (text or "").split(",")]
    if parts and parts[-1].lower() in ("usa", "us", "united states"):
        parts.pop()
    if len(parts) != 2 or not all(parts):
        raise PlanError('Locations must look like "Dallas, TX" or "32.78,-96.80".')
    first, second = parts
    try:
        point = (float(first), float(second))
    except ValueError:
        state = STATES.get(second.lower(), second.upper())
        found = cities().get(f"{_normalise(first)}|{state}")
        if not found:
            raise PlanError(f'Unknown US city: "{text}".')
        return tuple(found)
    in_range = -90 <= point[0] <= 90 and -180 <= point[1] <= 180
    if not in_range or not any(
        abs(lat - point[0]) < 1 and miles_between(point, (lat, lon)) <= 30
        for lat, lon in cities().values()
    ):
        raise PlanError(f'Coordinates are not within the USA: "{text}".')
    return point


def stations_along(coordinates, total_miles, stations, corridor_miles):
    """Return (mile_marker, off_route_miles, station) for stations near the route.

    coordinates are GeoJSON [lon, lat] pairs. The route is sampled about every mile and
    the samples go into a grid, so each station is compared with nearby samples only.
    """
    samples = [(coordinates[0][1], coordinates[0][0], 0.0)]
    travelled = 0.0
    for (lon1, lat1), (lon2, lat2) in zip(coordinates, coordinates[1:]):
        length = miles_between((lat1, lon1), (lat2, lon2))
        steps = max(1, math.ceil(length))
        for i in range(1, steps + 1):
            t = i / steps
            mile = travelled + length * t
            if mile - samples[-1][2] >= 1 or i == steps and length >= 1:
                samples.append((lat1 + (lat2 - lat1) * t, lon1 + (lon2 - lon1) * t, mile))
        travelled += length
    # Scale our straight-segment mile markers to the road distance reported by the router.
    scale = total_miles / travelled if travelled else 1

    size = 0.25  # degrees; about 17 miles north-south
    grid = defaultdict(list)
    for lat, lon, mile in samples:
        grid[(int(lat // size), int(lon // size))].append((lat, lon, mile * scale))

    lat_reach = math.ceil(corridor_miles / (69 * size))
    nearby = []
    for station in stations:
        lat, lon = station["lat"], station["lon"]
        lon_reach = math.ceil(corridor_miles / (69 * size * max(math.cos(math.radians(lat)), 0.2)))
        row, col = int(lat // size), int(lon // size)
        best = None
        for r in range(row - lat_reach, row + lat_reach + 1):
            for c in range(col - lon_reach, col + lon_reach + 1):
                for s_lat, s_lon, mile in grid.get((r, c), ()):
                    off = miles_between((lat, lon), (s_lat, s_lon))
                    if off <= corridor_miles and (best is None or off < best[1]):
                        best = (mile, off)
        if best:
            nearby.append((best[0], best[1], station))
    return sorted(nearby, key=lambda item: (item[0], item[2]["price"]))
