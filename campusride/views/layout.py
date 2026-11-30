"""App shell layout for CampusRide."""

from urllib.parse import urlencode

from campusride.utils.appearance import (
    compute_appearance_attrs,
    render_appearance_popover,
)
from campusride.utils.dom import escape_html


def _build_url(base_screen: str, extra_params: dict | None = None) -> str:
    params = {"screen": base_screen}
    if extra_params:
        for k, v in extra_params.items():
            if v is not None and v != "":
                params[k] = v
    return "/?" + urlencode(params)


def render_layout(
    screen: str,
    main_html: str,
    appearance_prefs: dict,
    appearance_open: bool = False,
    current_url: str = "/?screen=landing",
) -> str:
    data_theme, style_vars = compute_appearance_attrs(appearance_prefs)

    def nav_attrs(target: str) -> str:
        is_active = target == screen or (screen == "group" and target == "matches")
        cls = "nav-link is-active" if is_active else "nav-link"
        aria = "page" if is_active else "false"
        return f'class="{cls}" aria-current="{aria}"'

    # Toggle appearance popover URL
    if "?" in current_url:
        base_path, qs = current_url.split("?", 1)
        pairs = [p for p in qs.split("&") if p and not p.startswith("appearance=")]
        if not appearance_open:
            pairs.append("appearance=1")
        toggle_href = f"{base_path}?{'&'.join(pairs)}" if pairs else base_path
    else:
        toggle_href = f"{current_url}?appearance=1" if not appearance_open else current_url

    popover_hidden = "" if appearance_open else "hidden"
    popover_html = render_appearance_popover(appearance_prefs, current_url) if appearance_open else ""
    trigger_active = " is-active" if appearance_open else ""
    trigger_expanded = "true" if appearance_open else "false"

    return f"""<!DOCTYPE html>
<html lang="en" data-theme="{escape_html(data_theme)}" style="{escape_html(style_vars)}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CampusRide — Shared Student Travel</title>
  <meta name="description" content="Find your route. Find your people. Share the journey. Discover fellow students heading in the same direction around the same time." />
  <link rel="icon" type="image/svg+xml" href="/assets/images/favicon.svg" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Newsreader:opsz,wght@6..72,400;6..72,500;6..72,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="/styles.css" />
</head>
<body>
  <div class="app-shell">
    <header class="site-header">
      <div class="container header-inner">
        <a href="/?screen=landing" class="brand" data-nav="landing" aria-label="CampusRide home">
          <span class="brand-mark" aria-hidden="true">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="6" cy="18" r="2.5"></circle>
              <circle cx="18" cy="6" r="2.5"></circle>
              <path d="M8.5 17.5C13 17.5 11 6.5 15.5 6.5"></path>
            </svg>
          </span>
          <span class="brand-name">CampusRide</span>
        </a>

        <nav class="site-nav" aria-label="Primary">
          <a href="/?screen=plan" {nav_attrs('plan')} data-nav="plan">Plan a ride</a>
          <a href="/?screen=matches" {nav_attrs('matches')} data-nav="matches">Matches</a>
          <a href="/?screen=profile&amp;self=1" {nav_attrs('profile')} data-nav="profile">Profile</a>
          <a href="/?screen=landing" class="nav-link" data-nav="landing" id="header-search-btn" aria-label="Search cities">Search City</a>
          <div class="appearance-wrap">
            <a
              href="{escape_html(toggle_href)}"
              class="appearance-trigger{trigger_active}"
              id="appearance-toggle"
              aria-label="Personalize appearance"
              aria-expanded="{trigger_expanded}"
              aria-controls="appearance-popover"
              title="Personalize colours &amp; typography"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <line x1="4" y1="21" x2="4" y2="14"></line>
                <line x1="4" y1="10" x2="4" y2="3"></line>
                <line x1="12" y1="21" x2="12" y2="12"></line>
                <line x1="12" y1="8" x2="12" y2="3"></line>
                <line x1="20" y1="21" x2="20" y2="16"></line>
                <line x1="20" y1="12" x2="20" y2="3"></line>
                <line x1="1" y1="14" x2="7" y2="14"></line>
                <line x1="9" y1="8" x2="15" y2="8"></line>
                <line x1="17" y1="16" x2="23" y2="16"></line>
              </svg>
            </a>
            <div
              class="appearance-popover"
              id="appearance-popover"
              role="dialog"
              aria-label="Personalize appearance"
              {popover_hidden}
            >{popover_html}</div>
          </div>
        </nav>
      </div>
    </header>

    <main id="app-main" class="app-main screen-enter" tabindex="-1">
      {main_html}
    </main>

    <footer class="site-footer">
      <div class="container footer-inner">
        <p class="footer-brand">CampusRide · Student-to-student route discovery</p>
        <p class="footer-disclaimer">Estimates only. CampusRide does not book cabs or verify identity.</p>
      </div>
    </footer>
  </div>
</body>
</html>"""
