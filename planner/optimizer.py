"""Cheapest way to buy fuel along a fixed route.

Rule at each stop: if a cheaper station is within range, buy just enough to reach it.
Otherwise buy as much as is useful (a full tank, or enough to finish) and drive to the
cheapest station in range.
"""
from .errors import PlanError


def plan_fuel(stops, total_miles, max_range, mpg):
    """stops: list of (mile, price) sorted by mile, the first at mile 0.

    The vehicle starts empty. Returns a list of (stop_index, gallons).
    """
    if not stops or stops[0][0] > 0:
        raise PlanError("No fuel station near the start.", 422)
    miles = [m for m, _ in stops] + [total_miles]
    if any(b - a > max_range for a, b in zip(miles, miles[1:])):
        raise PlanError(f"There is a gap longer than {max_range} miles with no fuel station.", 422)

    purchases = []
    i, fuel = 0, 0.0  # fuel is measured in miles of range
    while True:
        mile, price = stops[i]
        reachable = []
        cheaper = None
        for j in range(i + 1, len(stops)):
            if stops[j][0] - mile > max_range:
                break
            if stops[j][1] < price:
                cheaper = j
                break
            reachable.append(j)

        if cheaper is not None:
            target, following = stops[cheaper][0] - mile, cheaper
        elif total_miles - mile <= max_range:
            target, following = total_miles - mile, None
        else:
            target = max_range
            following = min(reachable, key=lambda j: (stops[j][1], -stops[j][0]))

        bought = max(0.0, target - fuel)
        if bought > 1e-9:
            purchases.append((i, bought / mpg))
        if following is None:
            return purchases
        fuel = fuel + bought - (stops[following][0] - mile)
        i = following


def drop_minor_stops(stops, total_miles, max_range, mpg, stop_penalty):
    """Remove stops that save less than stop_penalty dollars each.

    plan_fuel gives the lowest fuel bill, which can include pulling over for a gallon to
    save a few cents. This repeatedly drops the least worthwhile stop and plans again.
    """
    def solve(indexes):
        chosen = [stops[i] for i in indexes]
        purchases = [(indexes[i], g) for i, g in plan_fuel(chosen, total_miles, max_range, mpg)]
        score = sum(g * stops[i][1] + stop_penalty for i, g in purchases)
        return score, purchases

    active = list(range(len(stops)))
    score, purchases = solve(active)
    while True:
        best = None
        for index, _ in purchases:
            if index == 0:  # the initial fill is required
                continue
            trial = [i for i in active if i != index]
            try:
                result = solve(trial)
            except PlanError:  # this stop is needed to stay within range
                continue
            if result[0] < score - 1e-9 and (best is None or result[0] < best[0]):
                best = (*result, trial)
        if best is None:
            return purchases
        score, purchases, active = best
