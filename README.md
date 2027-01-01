# Fuel route API

Django 6.1 API that takes a start and finish in the USA and returns the driving route,
cost-effective fuel stops and the total fuel cost.

## Run

Needs Python 3.12 or newer.

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python manage.py runserver
    python manage.py test

## Use

    GET  /api/route?start=Chicago, IL&finish=Los Angeles, CA
    POST /api/route   {"start": "Chicago, IL", "finish": "Los Angeles, CA"}
    GET  /map?start=Chicago, IL&finish=Los Angeles, CA     (map in a browser)

Locations are `City, ST` or `lat,lon`. The response includes `fuel_stops`,
`total_fuel_cost_usd`, `route` (GeoJSON) and `map_url`.

## How it works

1. Start and finish are looked up in a local city list (no geocoding calls).
2. One call to OSRM returns the route. It is cached for an hour.
3. Stations within 10 miles of the route are placed on it by mile marker.
4. The cheapest station in each 25-mile stretch is kept.
5. A greedy algorithm picks the stops: buy just enough to reach a cheaper station,
   otherwise fill up and move to the cheapest one in range. A test compares it with
   brute force on 500 random cases.
6. Stops that would save less than $2 are removed.

Station and city coordinates are prepared once by `scripts/prepare_data.py`
(needs `requirements-dev.txt`).

## Assumptions and limits

- The trip starts with an empty tank and fills near the start, so all fuel used is paid for.
  The "near the start" station is the cheapest on the route's first 25 miles.
- Stations are located at their city centre, so positions are approximate.
- Fuel used for detours off the route is not counted.
- Where a station is listed with several prices, the lowest is used.
- Canadian rows in the price list are ignored.
- Steps 4 and 6 trade a few dollars for fewer, more realistic stops.
- The public OSRM server is for light, non-commercial use. Set `OSRM_URL` to use another.
