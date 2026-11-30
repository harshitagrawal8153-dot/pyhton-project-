"""Screen 4: Group Page
Shows confirmed members, seats left, live per-person fare split, join/leave, and chat panel.
"""

from campusride.state.store import AppStore
from campusride.utils.dom import escape_html
from campusride.utils.matching import (
    calculate_fare_split,
    format_currency,
    format_date_label,
)


def render_group(store: AppStore, trip_id: str | None = None) -> str:
    trips = store.data["trips"]
    selected_id = trip_id or store.data.get("selectedTripId")
    trip = store.get_trip_by_id(selected_id) if selected_id else None
    if not trip and trips:
        trip = trips[0]

    if not trip:
        return """
        <div class="container container-narrow">
          <div class="card empty-state">
            <h2>No trip selected</h2>
            <p>Search for compatible student trips to view a group.</p>
            <a href="/?screen=matches" class="btn btn-primary">Back to matches</a>
          </div>
        </div>
        """

    user_id = store.data["currentUser"]["id"]
    is_joined = user_id in trip["members"]
    confirmed_count = len(trip["members"])
    seats_left = max(0, trip["maxSeats"] - confirmed_count)
    is_full = seats_left == 0 and not is_joined
    per_person_split = calculate_fare_split(trip["estimatedTotalFare"], confirmed_count)

    if is_joined:
        action_button_html = (
            '<button type="submit" class="btn btn-secondary btn-full" id="group-toggle-membership">'
            "Leave group</button>"
        )
    elif is_full:
        action_button_html = (
            '<button type="button" class="btn btn-secondary btn-full" disabled>Group is full</button>'
        )
    else:
        action_button_html = (
            '<button type="submit" class="btn btn-primary btn-full" id="group-toggle-membership">'
            "Join group</button>"
        )

    if confirmed_count == 0:
        members_html = (
            '<p class="muted" style="margin: 16px 0 0;">'
            "No confirmed members yet. Join this group to lock the first seat.</p>"
        )
    else:
        rows = []
        for member_id in trip["members"]:
            student = store.get_student_by_id(member_id)
            if not student:
                continue
            self_tag = " (You)" if student["id"] == user_id else ""
            rows.append(
                f"""
                <a href="/?screen=profile&amp;student={escape_html(student['id'])}&amp;trip={escape_html(trip['id'])}" class="member-row" style="text-decoration: none; color: inherit;">
                  <span class="member-left">
                    <span class="avatar" aria-hidden="true">{escape_html(student['initials'])}</span>
                    <span>
                      <span class="member-name">{escape_html(student['name'])}{self_tag}</span><br />
                      <span class="member-sub">{escape_html(student['homeCity'])} · {escape_html(student['communicationComfort'])}</span>
                    </span>
                  </span>
                  <span class="member-action-hint">Profile</span>
                </a>
                """
            )
        members_html = f'<div class="member-list">{"".join(rows)}</div>'

    if len(trip["messages"]) == 0:
        messages_html = (
            '<p class="muted" style="margin: auto; text-align: center;">'
            "No messages yet. Say hello to coordinate pickup.</p>"
        )
    else:
        bubbles = []
        for msg in trip["messages"]:
            sender = store.get_student_by_id(msg["senderId"])
            sender_name = sender["name"] if sender else "Student"
            is_self = msg["senderId"] == user_id
            bubbles.append(
                f"""
                <div class="chat-bubble {'is-self' if is_self else ''}">
                  <div class="chat-meta">
                    <span class="chat-sender">{escape_html('You' if is_self else sender_name)}</span>
                    <span class="chat-time">{escape_html(msg['timestamp'])}</span>
                  </div>
                  <p class="chat-text">{escape_html(msg['text'])}</p>
                </div>
                """
            )
        messages_html = "".join(bubbles)

    back_target = "matches" if store.data.get("hasSearched") else "plan"
    back_label = "← Back to matches" if store.data.get("hasSearched") else "← Plan a ride"
    seat_badge_cls = "badge-score" if seats_left > 0 else "badge-neutral"
    seat_label = "1 seat left" if seats_left == 1 else f"{seats_left} seats left"
    zero_note = (
        "Per-person split updates once at least 1 member confirms. "
        if confirmed_count == 0
        else ""
    )

    return f"""
    <div class="container">
      <div class="back-row">
        <a href="/?screen={back_target}" class="btn btn-ghost" id="group-back-btn">{back_label}</a>
      </div>

      <div class="group-grid">
        <div class="group-stack">
          <section class="card" aria-labelledby="group-route-title">
            <div class="match-top">
              <span class="badge badge-neutral">{escape_html(trip['mode'])}</span>
              <span class="badge {seat_badge_cls} tabular">
                {escape_html(seat_label)}
              </span>
            </div>

            <h1 id="group-route-title" class="page-title" style="font-size: 1.625rem; margin-top: 8px;">
              {escape_html(trip['from'])} → {escape_html(trip['to'])}
            </h1>
            <p class="muted" style="margin: 6px 0 0;">
              {escape_html(format_date_label(trip['date']))} · {escape_html(trip['timeDisplay'])}
            </p>
            <p class="muted" style="margin: 4px 0 0;">
              {escape_html(trip.get('pickupNote') or '')}
            </p>

            <div class="fare-grid">
              <div>
                <div class="fare-stat-label">Est. total fare</div>
                <div class="fare-stat-value tabular">{escape_html(format_currency(trip['estimatedTotalFare']))}</div>
              </div>
              <div>
                <div class="fare-stat-label">Confirmed</div>
                <div class="fare-stat-value tabular">{confirmed_count} / {trip['maxSeats']}</div>
              </div>
              <div>
                <div class="fare-stat-label">Per-person split</div>
                <div class="fare-stat-value is-highlight tabular" id="live-fare-split">
                  {escape_html(format_currency(per_person_split))}
                </div>
              </div>
            </div>

            <form method="POST" action="/groups/toggle">
              <input type="hidden" name="tripId" value="{escape_html(trip['id'])}" />
              {action_button_html}
            </form>

            <p class="fare-note">
              {zero_note}Estimates only. CampusRide does not book cabs or verify identity.
            </p>
          </section>

          <section class="card" aria-labelledby="confirmed-members-heading">
            <h2 id="confirmed-members-heading" class="section-title">Confirmed members</h2>
            <p class="muted" style="margin: 4px 0 0;">Select any member to view their preferences and communication comfort.</p>
            {members_html}
          </section>
        </div>

        <section class="card chat-card" aria-labelledby="group-chat-heading">
          <div class="chat-header">
            <h2 id="group-chat-heading">Group chat</h2>
            <p class="muted" style="margin: 4px 0 0;">Coordinate pickup timing and luggage before you travel.</p>
          </div>

          <div class="chat-messages" id="chat-messages">
            {messages_html}
          </div>

          <form class="chat-form" id="chat-form" method="POST" action="/groups/chat">
            <input type="hidden" name="tripId" value="{escape_html(trip['id'])}" />
            <label for="chat-input" class="sr-only">Message the group</label>
            <input
              id="chat-input"
              name="text"
              type="text"
              class="input"
              placeholder="Write a message (e.g., meeting at main gate at 5:45 PM)..."
              autocomplete="off"
              maxlength="240"
            />
            <button type="submit" class="btn btn-primary">Send</button>
          </form>
        </section>
      </div>
    </div>
    """
