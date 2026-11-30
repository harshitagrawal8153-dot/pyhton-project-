"""Screen 2: Plan a Ride"""

from campusride.data.mock_data import (
    SUGGESTED_DESTINATIONS,
    SUGGESTED_ORIGINS,
    TIME_WINDOWS,
    TRAVEL_MODES,
)
from campusride.utils.dom import escape_html


def render_plan_ride(plan: dict, errors: dict | None = None) -> str:
    errors = errors or {}

    origin_options = "".join(
        f'<option value="{escape_html(item)}"></option>' for item in SUGGESTED_ORIGINS
    )
    destination_options = "".join(
        f'<option value="{escape_html(item)}"></option>' for item in SUGGESTED_DESTINATIONS
    )
    window_options = "".join(
        f'<option value="{escape_html(w["id"])}" {"selected" if plan.get("timeWindowId") == w["id"] else ""}>'
        f'{escape_html(w["label"])}</option>'
        for w in TIME_WINDOWS
    )
    mode_options = "".join(
        f'<option value="{escape_html(mode)}" {"selected" if plan.get("mode") == mode else ""}>'
        f'{escape_html(mode)}</option>'
        for mode in TRAVEL_MODES
    )
    try:
        cur_size = int(plan.get("groupSize", 4))
    except (TypeError, ValueError):
        cur_size = 4
    group_size_options = "".join(
        f'<option value="{n}" {"selected" if cur_size == n else ""}>{n} students</option>'
        for n in (2, 3, 4, 5)
    )

    def err_cls(key: str) -> str:
        return " has-error" if errors.get(key) else ""

    def err_msg(key: str) -> str:
        return escape_html(errors.get(key, ""))

    return f"""
    <div class="container container-narrow">
      <div class="page-header">
        <span class="eyebrow">Step 1 of 3</span>
        <h1 class="page-title">Plan a ride</h1>
        <p>Enter your route and approximate departure window to find compatible student trips.</p>
      </div>

      <form class="card" id="plan-ride-form" method="POST" action="/plan" novalidate>
        <div class="form-grid">
          <div class="field">
            <label for="plan-from">From (campus or pickup area)</label>
            <input
              id="plan-from"
              name="from"
              type="text"
              class="input{err_cls('from')}"
              list="origin-suggestions"
              placeholder="e.g. Greater Noida"
              value="{escape_html(plan.get('from', ''))}"
              autocomplete="off"
              required
            />
            <datalist id="origin-suggestions">{origin_options}</datalist>
            <span class="field-error" id="err-from" aria-live="polite">{err_msg('from')}</span>
          </div>

          <div class="field">
            <label for="plan-to">To (destination city or hub)</label>
            <input
              id="plan-to"
              name="to"
              type="text"
              class="input{err_cls('to')}"
              list="destination-suggestions"
              placeholder="e.g. Ranchi, Lucknow, Jaipur"
              value="{escape_html(plan.get('to', ''))}"
              autocomplete="off"
              required
            />
            <datalist id="destination-suggestions">{destination_options}</datalist>
            <span class="field-error" id="err-to" aria-live="polite">{err_msg('to')}</span>
          </div>

          <div class="field">
            <label for="plan-date">Travel date</label>
            <input
              id="plan-date"
              name="date"
              type="date"
              class="input{err_cls('date')}"
              value="{escape_html(plan.get('date', ''))}"
              required
            />
            <span class="field-error" id="err-date" aria-live="polite">{err_msg('date')}</span>
          </div>

          <div class="field">
            <label for="plan-window">Approximate time window</label>
            <select id="plan-window" name="timeWindowId" class="select{err_cls('timeWindowId')}" required>
              {window_options}
            </select>
            <span class="field-error" id="err-timeWindowId" aria-live="polite">{err_msg('timeWindowId')}</span>
          </div>

          <div class="field">
            <label for="plan-mode">Travel mode</label>
            <select id="plan-mode" name="mode" class="select">
              {mode_options}
            </select>
          </div>

          <div class="field">
            <label for="plan-size">Preferred group size</label>
            <select id="plan-size" name="groupSize" class="select{err_cls('groupSize')}">
              {group_size_options}
            </select>
            <span class="field-error" id="err-groupSize" aria-live="polite">{err_msg('groupSize')}</span>
          </div>
        </div>

        <p class="field-hint" style="margin: 16px 0 0;">
          Nearby campus zones and destination areas are matched automatically (for example, Knowledge Park and Pari Chowk).
        </p>

        <div class="form-actions">
          <button type="submit" class="btn btn-primary btn-full">Find compatible trips</button>
        </div>
      </form>
    </div>
    """
