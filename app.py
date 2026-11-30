"""CampusRide Python web application entry point."""

import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

from campusride.state.store import store
from campusride.utils.appearance import DEFAULT_APPEARANCE
from campusride.utils.matching import validate_ride_plan
from campusride.views.group import render_group
from campusride.views.landing import render_landing
from campusride.views.layout import render_layout
from campusride.views.matches import render_matches
from campusride.views.plan_ride import render_plan_ride
from campusride.views.profile import render_profile

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))


class CampusRideHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def _send_html(self, html_body: str, status: int = 200) -> None:
        encoded = html_body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _redirect(self, location: str) -> None:
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()

    def _serve_static(self, rel_path: str) -> bool:
        clean = rel_path.lstrip("/")
        if clean not in ("styles.css",) and not clean.startswith("assets/"):
            return False
        abs_path = os.path.abspath(os.path.join(ROOT_DIR, clean))
        if not abs_path.startswith(ROOT_DIR + os.sep) or not os.path.isfile(abs_path):
            return False
        mime_type, _ = mimetypes.guess_type(abs_path)
        if abs_path.endswith(".svg"):
            mime_type = "image/svg+xml"
        elif abs_path.endswith(".css"):
            mime_type = "text/css; charset=utf-8"
        with open(abs_path, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", mime_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)
        return True

    def _read_form_data(self) -> dict[str, str]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        parsed = parse_qs(raw, keep_blank_values=True)
        return {k: v[0] for k, v in parsed.items()}

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        if path != "/" and path != "/index.html":
            if self._serve_static(path):
                return
            self.send_error(404, "Not Found")
            return

        query = parse_qs(parsed.query, keep_blank_values=True)
        screen = query.get("screen", ["landing"])[0]
        if screen not in ("landing", "plan", "matches", "group", "profile"):
            screen = "landing"

        appearance_open = query.get("appearance", ["0"])[0] == "1"
        safety_open = query.get("safety", ["0"])[0] == "1"

        if screen == "profile":
            if query.get("self", ["0"])[0] == "1":
                store.data["viewingStudentId"] = store.data["currentUser"]["id"]
                store.data["previousScreen"] = store.data.get("screen", "landing")
            elif query.get("student"):
                store.data["viewingStudentId"] = query["student"][0]
                store.data["previousScreen"] = "group"

        if screen == "group" and query.get("trip"):
            store.data["selectedTripId"] = query["trip"][0]

        store.data["screen"] = screen

        if screen == "landing":
            main_html = render_landing(safety_open=safety_open)
        elif screen == "plan":
            main_html = render_plan_ride(store.data["plan"])
        elif screen == "matches":
            main_html = render_matches(store)
        elif screen == "group":
            trip_id = query.get("trip", [None])[0]
            main_html = render_group(store, trip_id=trip_id)
        else:
            student_id = query.get("student", [None])[0]
            from_trip = query.get("trip", [None])[0]
            updated = query.get("updated", ["0"])[0] == "1"
            main_html = render_profile(
                store,
                student_id=student_id,
                from_trip_id=from_trip,
                updated=updated,
            )

        current_url = self.path if self.path.startswith("/?") else f"/?screen={screen}"
        page_html = render_layout(
            screen=screen,
            main_html=main_html,
            appearance_prefs=store.data["appearance"],
            appearance_open=appearance_open,
            current_url=current_url,
        )
        self._send_html(page_html)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        form = self._read_form_data()

        if path == "/plan":
            try:
                group_size = int(form.get("groupSize", 4))
            except ValueError:
                group_size = 4
            candidate_plan = {
                "from": (form.get("from") or "").strip(),
                "to": (form.get("to") or "").strip(),
                "date": form.get("date") or "",
                "timeWindowId": form.get("timeWindowId") or "",
                "mode": form.get("mode") or "Cab / Sedan",
                "groupSize": group_size,
            }
            validation = validate_ride_plan(candidate_plan)
            if not validation["isValid"]:
                main_html = render_plan_ride(candidate_plan, errors=validation["errors"])
                page_html = render_layout(
                    screen="plan",
                    main_html=main_html,
                    appearance_prefs=store.data["appearance"],
                    appearance_open=False,
                    current_url="/?screen=plan",
                )
                self._send_html(page_html)
                return

            store.data["plan"] = candidate_plan
            store.data["hasSearched"] = True
            store.persist()
            self._redirect("/?screen=matches")
            return

        if path == "/groups/create":
            new_trip = store.create_group_from_plan(store.data["plan"])
            self._redirect(f"/?screen=group&trip={new_trip['id']}")
            return

        if path == "/groups/toggle":
            trip_id = form.get("tripId") or store.data.get("selectedTripId") or ""
            trip = store.get_trip_by_id(trip_id)
            if trip:
                user_id = store.data["currentUser"]["id"]
                if user_id in trip["members"]:
                    store.leave_trip_group(trip_id)
                else:
                    store.join_trip_group(trip_id)
            self._redirect(f"/?screen=group&trip={trip_id}")
            return

        if path == "/groups/chat":
            trip_id = form.get("tripId") or store.data.get("selectedTripId") or ""
            text = form.get("text") or ""
            if text.strip():
                store.add_chat_message(trip_id, text)
            self._redirect(f"/?screen=group&trip={trip_id}")
            return

        if path == "/profile":
            name_val = (form.get("name") or "").strip()
            from_trip = (form.get("trip") or "").strip()
            if not name_val:
                main_html = render_profile(
                    store,
                    student_id=store.data["currentUser"]["id"],
                    from_trip_id=from_trip or None,
                    updated=False,
                    name_error="Please enter your name.",
                )
                page_html = render_layout(
                    screen="profile",
                    main_html=main_html,
                    appearance_prefs=store.data["appearance"],
                    appearance_open=False,
                    current_url="/?screen=profile",
                )
                self._send_html(page_html)
                return

            prefs_raw = form.get("preferences") or ""
            prefs_list = [s.strip() for s in prefs_raw.split(",") if s.strip()]
            store.update_current_user_profile(
                name=name_val,
                home_city=(form.get("homeCity") or "").strip(),
                preferences=prefs_list if prefs_list else ["Flexible"],
                communication_comfort=form.get("communicationComfort") or "In-app chat first",
            )
            params = {"screen": "profile", "updated": "1"}
            if from_trip:
                params["trip"] = from_trip
            self._redirect("/?" + urlencode(params))
            return

        if path == "/appearance":
            return_to = form.get("return_to") or "/?screen=landing&appearance=1"
            if form.get("reset") == "1":
                store.update_appearance(dict(DEFAULT_APPEARANCE))
            else:
                patch = {}
                if "theme" in form:
                    patch["theme"] = form["theme"]
                if "accentPreset" in form:
                    patch["accentPreset"] = form["accentPreset"]
                if form.get("applyCustom") == "1" and "customColor" in form:
                    patch["accentPreset"] = "custom"
                    patch["customColor"] = form["customColor"]
                if "surfaceTone" in form:
                    patch["surfaceTone"] = form["surfaceTone"]
                if "fontSize" in form:
                    patch["fontSize"] = form["fontSize"]
                if "fontStyle" in form:
                    patch["fontStyle"] = form["fontStyle"]
                if patch:
                    store.update_appearance(patch)
            self._redirect(return_to)
            return

        self.send_error(404, "Not Found")


# def run_server(host: str = "127.0.0.1", port: int | None = None) -> None:
#     listen_port = port if port is not None else int(os.environ.get("PORT", "8000"))
#     server = ThreadingHTTPServer((host, listen_port), CampusRideHandler)
#     print(f"CampusRide Python server running at http://{host}:{listen_port}")
#     try:
#         server.serve_forever()
#     except KeyboardInterrupt:
#         pass
#     finally:
#         server.server_close()


# if __name__ == "__main__":
#     run_server()
