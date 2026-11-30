"""Persistent application store for CampusRide.
Saves user account, trips, groups, search plan, appearance, reports, and feedback in JSON.
"""

import copy
import json
import os
import threading
import time
from datetime import datetime, timezone

from campusride.data.mock_data import (
    DEMO_PLAN,
    INITIAL_CURRENT_USER,
    SEED_STUDENTS,
    SEED_TRIPS,
    TIME_WINDOWS,
    UPCOMING_DATES,
)
from campusride.utils.appearance import DEFAULT_APPEARANCE, sanitize_appearance
from campusride.utils.matching import estimate_route_total_fare

STATE_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    ".campusride_state.json",
)


def compute_initials(name: str) -> str:
    clean = str(name or "").strip()
    if not clean:
        return "ST"
    words = [w for w in clean.split() if w]
    if len(words) >= 2:
        return f"{words[0][0]}{words[-1][0]}".upper()
    return clean[:2].upper()


def _default_state() -> dict:
    return {
        "screen": "landing",
        "previousScreen": "landing",
        "isSignedIn": False,
        "currentUser": copy.deepcopy(INITIAL_CURRENT_USER),
        "students": copy.deepcopy(SEED_STUDENTS),
        "trips": copy.deepcopy(SEED_TRIPS),
        "plan": {
            "from": "Greater Noida",
            "to": "",
            "date": UPCOMING_DATES["friday"],
            "timeWindowId": "evening",
            "mode": "Cab / Sedan",
            "groupSize": 4,
        },
        "hasSearched": False,
        "selectedTripId": "trip_1",
        "viewingStudentId": "stu_me",
        "reports": [],
        "feedbackList": [],
        "appearance": dict(DEFAULT_APPEARANCE),
    }


class AppStore:
    def __init__(self, state_file: str = STATE_FILE):
        self._lock = threading.Lock()
        self._state_file = state_file
        self.data = self._load_persisted_state()

    def _load_persisted_state(self) -> dict:
        base = _default_state()
        try:
            if not os.path.exists(self._state_file):
                return base
            with open(self._state_file, "r", encoding="utf-8") as f:
                saved = json.load(f)
            if isinstance(saved.get("currentUser"), dict) and isinstance(saved["currentUser"].get("name"), str):
                base["currentUser"] = {**base["currentUser"], **saved["currentUser"]}
            base["isSignedIn"] = bool(saved.get("isSignedIn", False))
            if isinstance(saved.get("trips"), list) and len(saved["trips"]) > 0:
                base["trips"] = saved["trips"]
            if isinstance(saved.get("plan"), dict):
                base["plan"] = {**base["plan"], **saved["plan"]}
            base["hasSearched"] = bool(saved.get("hasSearched", False))
            if saved.get("selectedTripId"):
                base["selectedTripId"] = saved["selectedTripId"]
            if isinstance(saved.get("reports"), list):
                base["reports"] = saved["reports"]
            if isinstance(saved.get("feedbackList"), list):
                base["feedbackList"] = saved["feedbackList"]
            if isinstance(saved.get("appearance"), dict):
                base["appearance"] = sanitize_appearance(saved["appearance"])
        except Exception:
            pass
        return base

    def persist(self) -> None:
        try:
            snapshot = {
                "isSignedIn": self.data["isSignedIn"],
                "currentUser": self.data["currentUser"],
                "trips": self.data["trips"],
                "plan": self.data["plan"],
                "hasSearched": self.data["hasSearched"],
                "selectedTripId": self.data["selectedTripId"],
                "reports": self.data["reports"],
                "feedbackList": self.data["feedbackList"],
                "appearance": self.data["appearance"],
            }
            with open(self._state_file, "w", encoding="utf-8") as f:
                json.dump(snapshot, f, indent=2)
        except Exception:
            pass

    def get_student_by_id(self, student_id: str) -> dict | None:
        if student_id == self.data["currentUser"]["id"]:
            return self.data["currentUser"]
        return self.data["students"].get(student_id)

    def get_trip_by_id(self, trip_id: str) -> dict | None:
        return next((t for t in self.data["trips"] if t["id"] == trip_id), None)

    def get_user_trips(self) -> list[dict]:
        user_id = self.data["currentUser"]["id"]
        return [
            t
            for t in self.data["trips"]
            if user_id in t["members"] or t.get("createdBy") == user_id
        ]

    def join_trip_group(self, trip_id: str) -> dict:
        with self._lock:
            trip = self.get_trip_by_id(trip_id)
            if not trip:
                return {"ok": False, "reason": "Trip not found."}
            user_id = self.data["currentUser"]["id"]
            if user_id in trip["members"]:
                return {"ok": True}
            if len(trip["members"]) >= trip["maxSeats"]:
                return {"ok": False, "reason": "This group is already full."}
            trip["members"].append(user_id)
            self.persist()
            return {"ok": True}

    def leave_trip_group(self, trip_id: str) -> dict:
        with self._lock:
            trip = self.get_trip_by_id(trip_id)
            if not trip:
                return {"ok": False}
            user_id = self.data["currentUser"]["id"]
            trip["members"] = [m for m in trip["members"] if m != user_id]
            self.persist()
            return {"ok": True}

    def add_chat_message(self, trip_id: str, text: str) -> bool:
        with self._lock:
            trip = self.get_trip_by_id(trip_id)
            trimmed = (text or "").strip()
            if not trip or not trimmed:
                return False
            now = datetime.now()
            hour_12 = now.strftime("%I").lstrip("0") or "12"
            timestamp = f"{hour_12}:{now.strftime('%M %p').lower()}"
            trip["messages"].append(
                {
                    "id": f"m_{int(time.time() * 1000)}",
                    "senderId": self.data["currentUser"]["id"],
                    "text": trimmed,
                    "timestamp": timestamp,
                }
            )
            self.persist()
            return True

    def create_group_from_plan(self, plan: dict) -> dict:
        with self._lock:
            win = next(
                (w for w in TIME_WINDOWS if w["id"] == plan.get("timeWindowId")),
                TIME_WINDOWS[3],
            )
            from_place = (plan.get("from") or "").strip()
            to_place = (plan.get("to") or "").strip()
            now_ms = int(time.time() * 1000)
            new_trip = {
                "id": f"trip_{now_ms}",
                "createdBy": self.data["currentUser"]["id"],
                "from": from_place,
                "to": to_place,
                "date": plan["date"],
                "startHour": win["startHour"],
                "endHour": win["endHour"],
                "timeDisplay": win["shortLabel"],
                "mode": plan["mode"],
                "maxSeats": int(plan.get("groupSize") or 4),
                "members": [self.data["currentUser"]["id"]],
                "estimatedTotalFare": estimate_route_total_fare(from_place, to_place, plan["mode"]),
                "pickupNote": f"Pickup around {from_place}",
                "messages": [
                    {
                        "id": f"m_{now_ms}",
                        "senderId": self.data["currentUser"]["id"],
                        "text": f"Started a group for {from_place} → {to_place} ({win['shortLabel']}). Feel free to join and coordinate pickup.",
                        "timestamp": "Just now",
                    }
                ],
            }
            self.data["trips"].insert(0, new_trip)
            self.data["selectedTripId"] = new_trip["id"]
            self.persist()
            return new_trip

    def update_current_user_profile(
        self,
        name: str,
        home_city: str,
        preferences: list[str],
        communication_comfort: str,
    ) -> bool:
        with self._lock:
            clean_name = (name or "").strip()
            if not clean_name:
                return False
            user = self.data["currentUser"]
            user["name"] = clean_name
            user["initials"] = compute_initials(clean_name)
            user["homeCity"] = (home_city or "").strip() or user["homeCity"]
            user["preferences"] = preferences
            user["communicationComfort"] = communication_comfort
            self.persist()
            return True

    def sign_in_user(self, name: str, college_email: str, home_city: str) -> bool:
        with self._lock:
            clean_name = (name or "").strip()
            clean_email = (college_email or "").strip().lower()
            clean_city = (home_city or "").strip()
            if not clean_name or not clean_email or not clean_city:
                return False
            user = self.data["currentUser"]
            user["name"] = clean_name
            user["initials"] = compute_initials(clean_name)
            user["collegeEmail"] = clean_email
            user["homeCity"] = clean_city
            self.data["isSignedIn"] = True
            self.persist()
            return True

    def sign_out_user(self) -> None:
        with self._lock:
            self.data["isSignedIn"] = False
            self.persist()

    def submit_report(self, target_type: str, target_id: str, reason: str) -> None:
        with self._lock:
            self.data["reports"].append(
                {
                    "id": f"rep_{int(time.time() * 1000)}",
                    "targetType": target_type,
                    "targetId": target_id,
                    "reason": reason,
                    "createdAt": datetime.now(timezone.utc).isoformat(),
                }
            )
            self.persist()

    def submit_feedback(self, rating: int, message: str) -> None:
        with self._lock:
            self.data["feedbackList"].append(
                {
                    "id": f"fb_{int(time.time() * 1000)}",
                    "rating": rating,
                    "message": (message or "").strip(),
                    "createdAt": datetime.now(timezone.utc).isoformat(),
                }
            )
            self.persist()

    def apply_demo_plan(self) -> None:
        with self._lock:
            self.data["plan"] = dict(DEMO_PLAN)
            self.data["hasSearched"] = True
            self.persist()

    def update_appearance(self, patch: dict) -> None:
        with self._lock:
            merged = {**self.data["appearance"], **patch}
            self.data["appearance"] = sanitize_appearance(merged)
            self.persist()


store = AppStore()
