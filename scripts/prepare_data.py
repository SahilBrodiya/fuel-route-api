"""One-off step: attach coordinates to every US station and build an offline city list.

Run again only if data/fuel-prices.csv changes:  python scripts/prepare_data.py
"""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

import geonamescache
import zipcodes

DATA = Path(__file__).resolve().parent.parent / "data"


def normalise(name):
    name = re.sub(r"[.'’]", "", name.lower()).replace("-", " ")
    name = " ".join(name.split())
    name = re.sub(r"^st ", "saint ", name)
    name = re.sub(r"^ft ", "fort ", name)
    return re.sub(r"^mt ", "mount ", name)


def build_cities():
    points = defaultdict(list)
    for z in zipcodes.list_all():
        if not z["lat"] or z["country"] != "US":
            continue
        for name in [z["city"], *z.get("acceptable_cities", [])]:
            primary = name == z["city"]
            points[(normalise(name), z["state"])].append((primary, float(z["lat"]), float(z["long"])))
    cities = {}
    for (name, state), values in points.items():
        # Prefer zip codes where this is the main city name.
        chosen = [v for v in values if v[0]] or values
        cities[f"{name}|{state}"] = [
            round(sum(v[1] for v in chosen) / len(chosen), 5),
            round(sum(v[2] for v in chosen) / len(chosen), 5),
        ]
    # GeoNames places override zip averages because they mark the town itself.
    places = geonamescache.GeonamesCache(min_city_population=500).get_cities().values()
    for p in sorted(places, key=lambda p: p["population"]):
        if p["countrycode"] == "US":
            cities[f"{normalise(p['name'])}|{p['admin1code']}"] = [p["latitude"], p["longitude"]]
    return cities


def main():
    cities = build_cities()
    states = {key.split("|")[1] for key in cities}
    compact = {k.replace(" ", ""): v for k, v in cities.items()}
    stations, missed, non_us = {}, [], 0
    with open(DATA / "fuel-prices.csv", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            city, state = row["City"].strip(), row["State"].strip()
            if state not in states:
                non_us += 1
                continue
            key = f"{normalise(city)}|{state}"
            point = cities.get(key) or compact.get(key.replace(" ", ""))
            if not point:
                missed.append((city, state))
                continue
            ident = (row["OPIS Truckstop ID"], row["Address"].strip())
            price = round(float(row["Retail Price"]), 3)
            # Repeated rows for one station: keep the lowest listed price.
            if ident not in stations or price < stations[ident]["price"]:
                stations[ident] = {
                    "name": row["Truckstop Name"].strip(), "address": row["Address"].strip(),
                    "city": city, "state": state, "price": price,
                    "lat": point[0], "lon": point[1],
                }
    (DATA / "cities.json").write_text(json.dumps(cities, separators=(",", ":")))
    (DATA / "stations.json").write_text(json.dumps(list(stations.values()), separators=(",", ":")))
    print(f"cities={len(cities)} stations={len(stations)} non_us_rows={non_us} unmatched_rows={len(missed)}")
    print("unmatched sample:", sorted(set(missed))[:25], "distinct:", len(set(missed)))


if __name__ == "__main__":
    main()
