import json
import time
from urllib.parse import urlencode

from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods
from django.views.decorators.csrf import csrf_exempt

from .errors import PlanError
from .service import build_plan


def _inputs(request):
    if request.method == "GET":
        source = request.GET
    else:
        try:
            source = json.loads(request.body)
        except ValueError:
            raise PlanError("The request body must be JSON.")
        if not isinstance(source, dict):
            raise PlanError("The request body must be a JSON object.")
    start, finish = source.get("start"), source.get("finish")
    if not isinstance(start, str) or not isinstance(finish, str) or not start or not finish:
        raise PlanError('Both "start" and "finish" are required.')
    return start, finish


@csrf_exempt  # stateless JSON API with no cookies or login
@require_http_methods(["GET", "POST"])
def route_api(request):
    began = time.perf_counter()
    try:
        start, finish = _inputs(request)
        plan = build_plan(start, finish)
    except PlanError as error:
        return JsonResponse({"error": str(error)}, status=error.status)
    query = urlencode({"start": start, "finish": finish})
    plan["map_url"] = request.build_absolute_uri(f"{reverse('map')}?{query}")
    plan["response_time_ms"] = round((time.perf_counter() - began) * 1000)
    return JsonResponse(plan)


@require_GET
def route_map(request):
    try:
        plan = build_plan(*_inputs(request))
    except PlanError as error:
        return JsonResponse({"error": str(error)}, status=error.status)
    return render(request, "planner/map.html", {"plan": plan})
