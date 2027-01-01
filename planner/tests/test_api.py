from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase

from planner.data import cities
from planner.routing import METERS_PER_MILE


def fake_osrm(*waypoints):
    """A stand-in route drawn as straight lines through real cities."""
    points = [cities()[w][::-1] for w in waypoints]

    class Response:
        status_code = 200

        def json(self):
            return {"code": "Ok", "routes": [{
                "distance": 1600 * METERS_PER_MILE, "duration": 86400,
                "geometry": {"coordinates": points},
            }]}

    return Response()


class ApiTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    @patch("planner.routing.session.get")
    def test_long_trip_and_one_routing_call(self, get):
        get.return_value = fake_osrm("chicago|IL", "saint louis|MO", "oklahoma city|OK",
                                     "albuquerque|NM", "flagstaff|AZ", "los angeles|CA")
        params = {"start": "Chicago, IL", "finish": "Los Angeles, California"}
        body = self.client.get("/api/route", params).json()
        self.assertAlmostEqual(body["total_gallons"], 160, places=1)
        self.assertGreaterEqual(len(body["fuel_stops"]), 4)
        self.assertEqual(body["routing_api_calls"], 1)
        self.assertEqual(self.client.get("/map", params).status_code, 200)
        self.assertEqual(self.client.post("/api/route", params, "application/json").json()["routing_api_calls"], 0)
        self.assertEqual(get.call_count, 1)

    def test_bad_input(self):
        for params in ({}, {"start": "Dallas, TX"}, {"start": "Nowhere, TX", "finish": "Dallas, TX"},
                       {"start": "51.5,-0.12", "finish": "Dallas, TX"}):
            self.assertEqual(self.client.get("/api/route", params).status_code, 400, params)
        self.assertEqual(self.client.post("/api/route", "[1]", "application/json").status_code, 400)
