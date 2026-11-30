"""Route matching, time-window compatibility, scoring, and fare-split helpers."""

import math
import re
from datetime import date, datetime

from campusride.data.mock_data import AREA_CLUSTERS, CORRIDOR_PAIRS, TIME_WINDOWS


def normalize_place(text: str) -> str:
    cleaned = re.sub(r"[^\w\s]", " ", str(text or "").lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def resolve_area_cluster(place_text: str) -> str | None:
    norm = normalize_place(place_text)
    if not norm:
        return None

    for cluster, aliases in AREA_CLUSTERS.items():
        for alias in aliases:
            if norm == alias or alias in norm or norm in alias:
                return cluster
    return None


def _are_corridor_neighbors(cluster_a: str | None, cluster_b: str | None) -> bool:
    if not cluster_a or not cluster_b:
        return False
    return any(
        (a == cluster_a and b == cluster_b) or (a == cluster_b and b == cluster_a)
        for a, b in CORRIDOR_PAIRS
    )


def compute_route_score(query_from: str, query_to: str, trip_from: str, trip_to: str) -> int:
    norm_q_to = normalize_place(query_to)
    norm_t_to = normalize_place(trip_to)
    norm_q_from = normalize_place(query_from)
    norm_t_from = normalize_place(trip_from)

    if not norm_q_to or not norm_t_to or not norm_q_from or not norm_t_from:
        return 0

    q_to_cluster = resolve_area_cluster(norm_q_to)
    t_to_cluster = resolve_area_cluster(norm_t_to)

    if norm_q_to == norm_t_to:
        dest_score = 30
    elif q_to_cluster and t_to_cluster and q_to_cluster == t_to_cluster:
        dest_score = 27
    elif norm_q_to in norm_t_to or norm_t_to in norm_q_to:
        dest_score = 26
    else:
        return 0

    q_from_cluster = resolve_area_cluster(norm_q_from)
    t_from_cluster = resolve_area_cluster(norm_t_from)

    if norm_q_from == norm_t_from:
        origin_score = 15
    elif q_from_cluster and t_from_cluster and q_from_cluster == t_from_cluster:
        origin_score = 14
    elif norm_q_from in norm_t_from or norm_t_from in norm_q_from:
        origin_score = 13
    elif _are_corridor_neighbors(q_from_cluster, t_from_cluster):
        origin_score = 9
    else:
        origin_score = 4

    return dest_score + origin_score


def get_date_day_difference(date_a: str, date_b: str) -> float:
    if not date_a or not date_b:
        return math.inf
    try:
        a = date.fromisoformat(date_a)
        b = date.fromisoformat(date_b)
    except ValueError:
        return math.inf
    return abs((a - b).days)


def compute_time_score(query_date: str, query_window_id: str, trip: dict) -> dict:
    day_diff = get_date_day_difference(query_date, trip.get("date", ""))
    if day_diff > 1:
        return {"score": 0, "dayLabel": ""}

    win = next((w for w in TIME_WINDOWS if w["id"] == query_window_id), None)
    if not win:
        return {"score": 0, "dayLabel": ""}

    overlap_start = max(win["startHour"], trip["startHour"])
    overlap_end = min(win["endHour"], trip["endHour"])
    overlap_hours = max(0, overlap_end - overlap_start)

    win_mid = (win["startHour"] + win["endHour"]) / 2
    trip_mid = (trip["startHour"] + trip["endHour"]) / 2
    mid_diff = abs(win_mid - trip_mid)

    gap_hours = (
        0
        if overlap_hours > 0
        else max(win["startHour"] - trip["endHour"], trip["startHour"] - win["endHour"])
    )

    if gap_hours > 3.5:
        return {"score": 0, "dayLabel": ""}

    if overlap_hours > 0:
        time_points = round(28 + max(0, 7 - mid_diff * 2))
    else:
        time_points = round(max(12, 24 - gap_hours * 4))

    if day_diff == 1:
        time_points = max(10, time_points - 14)

    return {
        "score": min(35, time_points),
        "dayLabel": "Same day" if day_diff == 0 else "Adjacent day (±1d)",
    }


def compute_seat_score(trip: dict, preferred_group_size: int, current_user_id: str) -> int:
    is_member = current_user_id in trip["members"]
    seats_left = max(0, trip["maxSeats"] - len(trip["members"]))

    if seats_left == 0 and not is_member:
        return 0

    score = 15 if seats_left >= 2 else 11
    try:
        pref_size = int(preferred_group_size)
    except (TypeError, ValueError):
        pref_size = 4

    if trip["maxSeats"] == pref_size:
        score += 5
    elif abs(trip["maxSeats"] - pref_size) == 1:
        score += 3
    return min(20, score)


def calculate_fare_split(estimated_total_fare: float | int | None, confirmed_count: int) -> int | None:
    if estimated_total_fare is None or not math.isfinite(estimated_total_fare) or estimated_total_fare <= 0:
        return None
    if confirmed_count is None or not math.isfinite(confirmed_count) or confirmed_count <= 0:
        return None
    return round(estimated_total_fare / confirmed_count)


def _format_indian_int(value: int) -> str:
    s = str(abs(value))
    if len(s) <= 3:
        formatted = s
    else:
        last_three = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted = ",".join(groups) + "," + last_three
    return f"-{formatted}" if value < 0 else formatted


def format_currency(amount: float | int | None) -> str:
    if amount is None or not math.isfinite(amount):
        return "—"
    return f"₹{_format_indian_int(round(amount))}"


def format_date_label(iso_date: str) -> str:
    if not iso_date:
        return ""
    try:
        d = datetime.strptime(iso_date, "%Y-%m-%d").date()
    except ValueError:
        return iso_date
    return f"{d.strftime('%a')}, {d.day} {d.strftime('%b')}"


def find_matching_trips(trips: list[dict], plan: dict, current_user_id: str) -> list[dict]:
    if not plan or not plan.get("from") or not plan.get("to") or not plan.get("date"):
        return []

    results = []
    for trip in trips:
        route_score = compute_route_score(plan["from"], plan["to"], trip["from"], trip["to"])
        if route_score == 0:
            continue

        time_res = compute_time_score(plan["date"], plan["timeWindowId"], trip)
        time_score = time_res["score"]
        if time_score == 0:
            continue

        seat_score = compute_seat_score(trip, plan.get("groupSize", 4), current_user_id)
        if seat_score == 0:
            continue

        mode_bonus = 3 if trip["mode"] == plan.get("mode") else 0
        raw_score = min(99, route_score + time_score + seat_score + mode_bonus)

        seats_left = max(0, trip["maxSeats"] - len(trip["members"]))
        is_joined = current_user_id in trip["members"]
        projected_count = len(trip["members"]) if is_joined else len(trip["members"]) + 1
        estimated_per_person = calculate_fare_split(trip["estimatedTotalFare"], projected_count)

        results.append(
            {
                "trip": trip,
                "matchScore": raw_score,
                "dayLabel": time_res["dayLabel"],
                "seatsLeft": seats_left,
                "isJoined": is_joined,
                "estimatedPerPerson": estimated_per_person,
            }
        )

    results.sort(key=lambda r: r["matchScore"], reverse=True)
    return results


def estimate_route_total_fare(from_place: str, to_place: str, mode: str) -> int:
    dest_cluster = resolve_area_cluster(to_place)
    base_by_dest = {
        "delhi_hub": 1350,
        "jaipur": 2800,
        "dehradun": 3200,
        "lucknow": 3600,
        "chandigarh": 3800,
        "varanasi": 4200,
        "ranchi": 4800,
        "patna": 4600,
    }
    base = base_by_dest.get(dest_cluster, 2400)
    if mode == "SUV / Innova":
        base = round(base * 1.15)
    if mode == "Auto / Station Shuttle":
        base = min(base, 900)
    return base


def validate_ride_plan(plan: dict) -> dict:
    errors = {}
    from_val = (plan.get("from") or "").strip()
    to_val = (plan.get("to") or "").strip()

    if not from_val:
        errors["from"] = "Please enter your campus or pickup area."
    if not to_val:
        errors["to"] = "Please enter where you are heading."
    if from_val and to_val and normalize_place(from_val) == normalize_place(to_val):
        errors["to"] = "Pickup and destination look the same — enter a different destination."

    date_val = plan.get("date") or ""
    if not date_val:
        errors["date"] = "Choose a travel date."
    else:
        today = date.today()
        try:
            chosen = date.fromisoformat(date_val)
            if chosen < today:
                errors["date"] = "That date has already passed. Pick today or an upcoming date."
        except ValueError:
            errors["date"] = "Please pick a valid date."

    if not plan.get("timeWindowId"):
        errors["timeWindowId"] = "Pick an approximate time window."

    try:
        size = int(plan.get("groupSize"))
    except (TypeError, ValueError):
        size = 0

    if size < 2 or size > 6:
        errors["groupSize"] = "Group size should be between 2 and 6 students."

    return {
        "isValid": len(errors) == 0,
        "errors": errors,
    }
