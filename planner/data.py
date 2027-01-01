"""Static data, read from disk once per process."""
import json
from functools import lru_cache

from django.conf import settings


def _read(name):
    return json.loads((settings.BASE_DIR / "data" / name).read_text())


@lru_cache(maxsize=None)
def cities():
    return _read("cities.json")


@lru_cache(maxsize=None)
def stations():
    return _read("stations.json")
