"""Screen 3: Matches"""

from campusride.data.mock_data import TIME_WINDOWS
from campusride.state.store import AppStore
from campusride.utils.dom import escape_html
from campusride.utils.matching import (
    find_matching_trips,
    format_currency,
    format_date_label,
)


def render_matches(store: AppStore) -> str:
    plan = store.data["plan"]
    if not store.data["hasSearched"] or not (plan.get("to") or "").strip():
        return """
        <div class="container container-narrow">
          <div class="card empty-state">
            <h2>Plan your route first</h2>
            <p>Enter your destination, date, and approximate departure window to discover compatible student trips.</p>
            <a href="/?screen=plan" class="btn btn-primary" id="matches-go-plan">Plan a ride</a>
          </div>
        </div>
        """

    matches = find_matching_trips(
        store.data["trips"],
        plan,
        store.data["currentUser"]["id"],
    )
    selected_window = next(
        (w for w in TIME_WINDOWS if w["id"] == plan.get("timeWindowId")),
        None,
    )
    window_label = selected_window["shortLabel"] if selected_window else ""

    summary_html = f"""
      <div class="matches-summary">
        <div>
          <div class="matches-summary-route">{escape_html(plan['from'])} → {escape_html(plan['to'])}</div>
          <div class="matches-summary-meta">
            {escape_html(format_date_label(plan['date']))} · {escape_html(window_label)} · {escape_html(plan['mode'])}
          </div>
        </div>
        <a href="/?screen=plan" class="btn btn-ghost" id="matches-edit-plan">Edit search</a>
      </div>
    """

    if len(matches) == 0:
        return f"""
        <div class="container container-narrow">
          <div class="page-header">
            <span class="eyebrow">Step 2 of 3</span>
            <h1 class="page-title">Compatible trips</h1>
          </div>
          {summary_html}
          <div class="card empty-state">
            <img class="empty-illustration" src="/assets/images/step-route.svg" alt="" aria-hidden="true" />
            <h2>No compatible trips found yet</h2>
            <p>
              No existing student group matches {escape_html(plan['to'])} on {escape_html(format_date_label(plan['date']))} around {escape_html(window_label)}. You can start a new group so others heading the same way can discover you.
            </p>
            <form method="POST" action="/groups/create">
              <button type="submit" class="btn btn-primary" id="empty-create-group">Create a group for this route</button>
            </form>
          </div>
        </div>
        """

    cards_html = []
    for item in matches:
        trip = item["trip"]
        match_score = item["matchScore"]
        day_label = item["dayLabel"]
        seats_left = item["seatsLeft"]
        is_joined = item["isJoined"]
        est_per_person = item["estimatedPerPerson"]

        seat_label = "1 seat left" if seats_left == 1 else f"{seats_left} seats left"
        day_chip = (
            f'<span class="badge badge-neutral">{escape_html(day_label)}</span>'
            if day_label and day_label != "Same day"
            else ""
        )
        joined_chip = '<span class="badge badge-joined">Joined</span>' if is_joined else ""

        cards_html.append(
            f"""
            <article class="card card-interactive match-card">
              <div class="match-main">
                <div class="match-top">
                  <span class="badge badge-score tabular">{match_score}% match</span>
                  <span class="badge badge-neutral">{escape_html(trip['mode'])}</span>
                  {day_chip}
                  {joined_chip}
                </div>
                <h2 class="match-route">{escape_html(trip['from'])} → {escape_html(trip['to'])}</h2>
                <div class="match-meta">
                  <span>{escape_html(format_date_label(trip['date']))} · {escape_html(trip['timeDisplay'])}</span>
                  <span class="tabular">{escape_html(seat_label)} ({len(trip['members'])}/{trip['maxSeats']} confirmed)</span>
                </div>
              </div>
              <div class="match-aside">
                <div class="match-price">
                  <div class="match-price-value tabular">{escape_html(format_currency(est_per_person))}</div>
                  <div class="match-price-label">{'current split / person' if is_joined else 'est. / person if you join'}</div>
                </div>
                <a href="/?screen=group&amp;trip={escape_html(trip['id'])}" class="btn btn-primary">
                  View &amp; connect
                </a>
              </div>
            </article>
            """
        )

    count_noun = "group" if len(matches) == 1 else "groups"
    return f"""
    <div class="container container-narrow">
      <div class="page-header">
        <span class="eyebrow">Step 2 of 3</span>
        <h1 class="page-title">Compatible trips</h1>
        <p>{len(matches)} student {count_noun} matched by route, date, time window, and seats.</p>
      </div>

      {summary_html}

      <div class="matches-list">
        {''.join(cards_html)}
      </div>

      <div class="matches-create-row">
        <span class="muted">Need a different time or group size?</span>
        <form method="POST" action="/groups/create">
          <button type="submit" class="btn btn-secondary" id="matches-create-group">Start a new group</button>
        </form>
      </div>
    </div>
    """
