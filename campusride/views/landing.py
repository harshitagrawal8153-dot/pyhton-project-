"""Screen 1: Landing Page"""


def render_landing(safety_open: bool = False) -> str:
    safety_modal_html = ""
    if safety_open:
        safety_modal_html = """
            <!-- Safety Modal -->
            <div id="safety-modal" class="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50" style="position: fixed; inset: 0; z-index: 50; display: flex; align-items: center; justify-content: center; background: rgba(0,0,0,0.5);">
              <div class="card" style="max-width: 28rem; width: 100%; padding: 24px;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
                  <h3 class="section-title" style="margin: 0;">Travel safely</h3>
                  <a href="/?screen=landing" id="safety-modal-close" aria-label="Close" class="btn btn-ghost" style="min-height: 28px; padding: 2px 8px;">&times;</a>
                </div>
                <ul class="comparison-list">
                  <li>Meet at public pickup points.</li>
                  <li>Share trip details with a friend.</li>
                  <li>Confirm members before leaving.</li>
                </ul>
              </div>
            </div>"""

    return f"""
    <div class="container">
      <section class="hero">
        <div class="hero-grid">
          <div class="hero-copy">
            <span class="eyebrow">Shared weekend &amp; holiday travel for students</span>
            <h1 class="hero-title">Find your route. Find your people. Share the journey.</h1>
            <p class="lead">
              Going home on the weekend or heading to the station? See who from your campus is travelling in the same direction around the same time.
            </p>
            <p class="hero-question">
              “Who from my campus is going in the same direction around the same time?”
            </p>
            <div class="hero-cta">
              <a href="/?screen=plan" class="btn btn-primary" id="landing-plan-btn">Plan a ride</a>
              <a href="/?screen=landing&amp;safety=1" class="btn btn-ghost" id="safety-modal-btn" style="margin-left:8px;">Travel safely</a>
            </div>
            {safety_modal_html}
          </div>
          <div class="hero-media">
            <img
              src="/assets/images/hero-campus.svg"
              alt="Minimalist illustration of campus students sharing a weekend ride"
            />
          </div>
        </div>
      </section>

      <section class="landing-section" aria-labelledby="how-it-works-heading">
        <div class="section-header">
          <h2 id="how-it-works-heading" class="section-title">How it works</h2>
        </div>
        <div class="steps-grid">
          <article class="card step-card">
            <img class="step-thumb" src="/assets/images/step-route.svg" alt="Route and departure time window illustration" />
            <span class="step-number">1</span>
            <h3>Enter your route &amp; window</h3>
            <p>Share where you’re leaving from, your destination city, date, and approximate departure window.</p>
          </article>
          <article class="card step-card">
            <img class="step-thumb" src="/assets/images/step-connect.svg" alt="Compatible campus peer cards illustration" />
            <span class="step-number">2</span>
            <h3>Discover compatible peers</h3>
            <p>See students heading to the same destination or nearby area within a compatible time window.</p>
          </article>
          <article class="card step-card">
            <img class="step-thumb" src="/assets/images/step-journey.svg" alt="Equal fare split and group coordination illustration" />
            <span class="step-number">3</span>
            <h3>Coordinate &amp; split estimates</h3>
            <p>Check profiles, chat before leaving, form a small group, and view the live per-person fare estimate.</p>
          </article>
        </div>
      </section>

      <section class="landing-section" aria-labelledby="why-campusride-heading">
        <div class="section-header">
          <h2 id="why-campusride-heading" class="section-title">Why students use CampusRide</h2>
        </div>
        <div class="comparison-grid">
          <article class="card comparison-card">
            <h3>Without shared discovery</h3>
            <ul class="comparison-list">
              <li>Paying the full solo cab fare to the station, airport, or home city</li>
              <li>Travelling alone on late evening or early morning highway stretches</li>
              <li>Scrolling scattered group chats at the last minute with no clear timing</li>
            </ul>
          </article>
          <article class="card comparison-card is-benefit">
            <h3>With CampusRide</h3>
            <ul class="comparison-list">
              <li>Predictable estimated cost split across confirmed co-passengers</li>
              <li>Calm pre-journey introductions with student preferences upfront</li>
              <li>Quiet, structured coordination by route, date, and time window</li>
            </ul>
          </article>
        </div>
      </section>
    </div>
    """
