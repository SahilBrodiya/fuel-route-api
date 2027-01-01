from django.apps import AppConfig


class PlannerConfig(AppConfig):
    name = "planner"

    def ready(self):
        # Load data at startup so the first request is not slower than the rest.
        from . import data

        data.cities()
        data.stations()
