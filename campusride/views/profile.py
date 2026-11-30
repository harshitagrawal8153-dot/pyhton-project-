"""Screen 5: Profile (Basic)
Displays a peer's basic profile or lets the current user update their own profile.
"""

from campusride.state.store import AppStore
from campusride.utils.dom import escape_html

COMMUNICATION_OPTIONS = [
    "In-app chat first",
    "WhatsApp after group forms",
    "Quick call before pickup",
]


def render_profile(
    store: AppStore,
    student_id: str | None = None,
    from_trip_id: str | None = None,
    updated: bool = False,
    name_error: str = "",
) -> str:
    current_user = store.data["currentUser"]
    target_id = student_id or store.data.get("viewingStudentId") or current_user["id"]
    student = store.get_student_by_id(target_id) or current_user
    is_self = student["id"] == current_user["id"]
    show_back_to_group = (not is_self) or bool(from_trip_id) or store.data.get("previousScreen") == "group"

    back_trip = from_trip_id or store.data.get("selectedTripId") or ""
    back_href = f"/?screen=group&trip={escape_html(back_trip)}" if back_trip else "/?screen=group"

    if not is_self:
        tags_html = "".join(
            f'<span class="tag">{escape_html(pref)}</span>'
            for pref in (student.get("preferences") or [])
        )
        return f"""
        <div class="container container-narrow">
          <div class="back-row">
            <a href="{back_href}" class="btn btn-ghost" id="profile-back-btn">← Back to group</a>
          </div>

          <section class="card" aria-labelledby="profile-name">
            <div class="profile-header">
              <span class="avatar avatar-lg" aria-hidden="true">{escape_html(student['initials'])}</span>
              <div>
                <h1 id="profile-name" class="page-title" style="font-size: 1.5rem;">{escape_html(student['name'])}</h1>
                <p class="muted" style="margin: 4px 0 0;">{escape_html(student['yearDept'])} · {escape_html(student['campusArea'])}</p>
              </div>
            </div>

            <div class="profile-rows">
              <div>
                <div class="profile-item-label">Home city</div>
                <div class="profile-item-value">{escape_html(student['homeCity'])}</div>
              </div>

              <div>
                <div class="profile-item-label">Travel preferences</div>
                <div class="tag-list">{tags_html}</div>
              </div>

              <div>
                <div class="profile-item-label">Communication comfort</div>
                <div class="profile-item-value">{escape_html(student['communicationComfort'])}</div>
              </div>
            </div>
          </section>
        </div>
        """

    comm_options_html = "".join(
        f'<option value="{escape_html(opt)}" {"selected" if student.get("communicationComfort") == opt else ""}>'
        f'{escape_html(opt)}</option>'
        for opt in COMMUNICATION_OPTIONS
    )

    back_row_html = (
        f'<div class="back-row"><a href="{back_href}" class="btn btn-ghost" id="profile-back-btn">← Back to group</a></div>'
        if show_back_to_group
        else ""
    )
    status_html = '<div class="status-banner">Profile updated</div>' if updated else ""
    name_err_cls = " has-error" if name_error else ""

    return f"""
    <div class="container container-narrow">
      {back_row_html}

      <div class="page-header">
        <span class="eyebrow">Your student profile</span>
        <h1 class="page-title">Profile &amp; travel comfort</h1>
        <p>Shown to fellow campus travellers when you join a group.</p>
      </div>

      <form class="card" id="profile-form" method="POST" action="/profile" novalidate>
        <input type="hidden" name="trip" value="{escape_html(from_trip_id or '')}" />
        <div class="profile-header">
          <span class="avatar avatar-lg" aria-hidden="true">{escape_html(student['initials'])}</span>
          <div>
            <div style="font-weight: 600; font-size: 1rem;">{escape_html(student['name'])}</div>
            <div class="muted">{escape_html(student['yearDept'])} · {escape_html(student['campusArea'])}</div>
          </div>
        </div>

        <div class="form-grid">
          <div class="field">
            <label for="prof-name">Name</label>
            <input
              id="prof-name"
              name="name"
              type="text"
              class="input{name_err_cls}"
              value="{escape_html(student['name'])}"
              required
            />
            <span class="field-error" id="err-prof-name" aria-live="polite">{escape_html(name_error)}</span>
          </div>

          <div class="field">
            <label for="prof-city">Home city</label>
            <input
              id="prof-city"
              name="homeCity"
              type="text"
              class="input"
              value="{escape_html(student['homeCity'])}"
              placeholder="e.g. Ranchi"
            />
          </div>

          <div class="field field-full">
            <label for="prof-prefs">Travel preferences (comma-separated)</label>
            <input
              id="prof-prefs"
              name="preferences"
              type="text"
              class="input"
              value="{escape_html(', '.join(student.get('preferences') or []))}"
              placeholder="e.g. Quiet ride, 1 cabin bag, On-time departure"
            />
          </div>

          <div class="field field-full">
            <label for="prof-comm">Communication comfort</label>
            <select id="prof-comm" name="communicationComfort" class="select">
              {comm_options_html}
            </select>
          </div>
        </div>

        <div class="form-actions">
          <button type="submit" class="btn btn-primary">Save profile</button>
        </div>

        <div id="profile-status" aria-live="polite">{status_html}</div>
      </form>
    </div>
    """
