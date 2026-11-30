"""User appearance personalization: theme mode, accent colour (presets + custom),
background surface tone, font size scale, and font family style.
"""

import re

from campusride.utils.dom import escape_html

DEFAULT_APPEARANCE = {
    "theme": "light",
    "accentPreset": "teal",
    "customColor": "#1e5b63",
    "surfaceTone": "warm",
    "fontSize": "default",
    "fontStyle": "sans",
}

ACCENT_PRESETS = {
    "teal": {"label": "Slate Teal", "light": "#1e5b63", "dark": "#4ea1ac"},
    "indigo": {"label": "Indigo", "light": "#3b4c8a", "dark": "#8093e8"},
    "sage": {"label": "Forest Sage", "light": "#285e47", "dark": "#54b48c"},
    "terracotta": {"label": "Terracotta", "light": "#8b4630", "dark": "#d9896c"},
    "graphite": {"label": "Graphite", "light": "#27272a", "dark": "#a1a1aa"},
}

SURFACE_TONES = {
    "warm": {
        "label": "Warm",
        "lightBg": "#f8f8f7",
        "lightSurface": "#ffffff",
        "lightSubtle": "#f1f1ef",
        "darkBg": "#0e1114",
        "darkSurface": "#151a1f",
        "darkSubtle": "#1c2229",
    },
    "crisp": {
        "label": "Crisp",
        "lightBg": "#ffffff",
        "lightSurface": "#ffffff",
        "lightSubtle": "#f4f4f5",
        "darkBg": "#09090b",
        "darkSurface": "#111114",
        "darkSubtle": "#18181b",
    },
    "cool": {
        "label": "Cool",
        "lightBg": "#f3f6f9",
        "lightSurface": "#ffffff",
        "lightSubtle": "#e9eef4",
        "darkBg": "#0b1017",
        "darkSurface": "#121923",
        "darkSubtle": "#1a2330",
    },
    "sand": {
        "label": "Sand",
        "lightBg": "#f5f2eb",
        "lightSurface": "#fdfcf9",
        "lightSubtle": "#ece7dc",
        "darkBg": "#141210",
        "darkSurface": "#1c1916",
        "darkSubtle": "#26221d",
    },
}

FONT_SIZES = {
    "small": {"label": "S", "title": "Compact", "scale": 0.9},
    "default": {"label": "M", "title": "Default", "scale": 1.0},
    "large": {"label": "L", "title": "Comfortable", "scale": 1.1},
    "xlarge": {"label": "XL", "title": "Large", "scale": 1.2},
}

FONT_STYLES = {
    "sans": {
        "label": "Clean Sans",
        "family": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
    },
    "rounded": {
        "label": "Geometric",
        "family": "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    },
    "serif": {
        "label": "Editorial",
        "family": "'Newsreader', Georgia, 'Times New Roman', serif",
    },
    "mono": {
        "label": "Monospace",
        "family": "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace",
    },
}


def sanitize_appearance(raw: dict | None) -> dict:
    if not isinstance(raw, dict):
        return dict(DEFAULT_APPEARANCE)
    custom_color = raw.get("customColor", "")
    return {
        "theme": "dark" if raw.get("theme") == "dark" else "light",
        "accentPreset": (
            raw.get("accentPreset")
            if raw.get("accentPreset") == "custom" or raw.get("accentPreset") in ACCENT_PRESETS
            else DEFAULT_APPEARANCE["accentPreset"]
        ),
        "customColor": (
            custom_color
            if re.match(r"^#[0-9a-fA-F]{6}$", str(custom_color))
            else DEFAULT_APPEARANCE["customColor"]
        ),
        "surfaceTone": (
            raw.get("surfaceTone")
            if raw.get("surfaceTone") in SURFACE_TONES
            else DEFAULT_APPEARANCE["surfaceTone"]
        ),
        "fontSize": (
            raw.get("fontSize")
            if raw.get("fontSize") in FONT_SIZES
            else DEFAULT_APPEARANCE["fontSize"]
        ),
        "fontStyle": (
            raw.get("fontStyle")
            if raw.get("fontStyle") in FONT_STYLES
            else DEFAULT_APPEARANCE["fontStyle"]
        ),
    }


def hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    clean = str(hex_str or "").lstrip("#")
    if not re.match(r"^[0-9a-fA-F]{6}$", clean):
        return (30, 91, 99)
    return (int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))


def rgb_to_hex(r: float, g: float, b: float) -> str:
    def clamp(n: float) -> int:
        return max(0, min(255, round(n)))

    return f"#{clamp(r):02x}{clamp(g):02x}{clamp(b):02x}"


def shift_hex(hex_str: str, amount: float) -> str:
    r, g, b = hex_to_rgb(hex_str)
    if amount >= 0:
        return rgb_to_hex(
            r + (255 - r) * amount,
            g + (255 - g) * amount,
            b + (255 - b) * amount,
        )
    factor = 1 + amount
    return rgb_to_hex(r * factor, g * factor, b * factor)


def get_readable_accent_text(hex_str: str) -> str:
    r, g, b = hex_to_rgb(hex_str)

    def to_linear(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    lum = 0.2126 * to_linear(r) + 0.7152 * to_linear(g) + 0.0722 * to_linear(b)
    return "#0f172a" if lum > 0.38 else "#ffffff"


def compute_appearance_attrs(prefs: dict) -> tuple[str, str]:
    """Returns (data_theme, inline_style_string) for the root <html> element."""
    is_dark = prefs.get("theme") == "dark"
    data_theme = "dark" if is_dark else "light"

    tone = SURFACE_TONES.get(prefs.get("surfaceTone", "warm"), SURFACE_TONES["warm"])
    bg = tone["darkBg"] if is_dark else tone["lightBg"]
    surface = tone["darkSurface"] if is_dark else tone["lightSurface"]
    subtle = tone["darkSubtle"] if is_dark else tone["lightSubtle"]

    accent_hex = prefs.get("customColor", DEFAULT_APPEARANCE["customColor"])
    if prefs.get("accentPreset") != "custom":
        preset = ACCENT_PRESETS.get(prefs.get("accentPreset", "teal"), ACCENT_PRESETS["teal"])
        accent_hex = preset["dark"] if is_dark else preset["light"]

    r, g, b = hex_to_rgb(accent_hex)
    hover_hex = shift_hex(accent_hex, 0.14) if is_dark else shift_hex(accent_hex, -0.18)
    accent_text = get_readable_accent_text(accent_hex)
    accent_soft = f"rgba({r}, {g}, {b}, {0.15 if is_dark else 0.09})"
    accent_border = f"rgba({r}, {g}, {b}, {0.34 if is_dark else 0.24})"

    size_obj = FONT_SIZES.get(prefs.get("fontSize", "default"), FONT_SIZES["default"])
    style_obj = FONT_STYLES.get(prefs.get("fontStyle", "sans"), FONT_STYLES["sans"])

    style_vars = (
        f"--bg: {bg}; "
        f"--surface: {surface}; "
        f"--surface-subtle: {subtle}; "
        f"--accent: {accent_hex}; "
        f"--accent-hover: {hover_hex}; "
        f"--accent-text: {accent_text}; "
        f"--accent-soft: {accent_soft}; "
        f"--accent-border: {accent_border}; "
        f"--font-scale: {size_obj['scale']}; "
        f"--font-family: {style_obj['family']};"
    )
    return data_theme, style_vars


def render_appearance_popover(prefs: dict, return_to: str) -> str:
    is_dark = prefs.get("theme") == "dark"
    safe_return = escape_html(return_to)

    accent_buttons = []
    for key, item in ACCENT_PRESETS.items():
        swatch_color = item["dark"] if is_dark else item["light"]
        active = "is-active" if prefs.get("accentPreset") == key else ""
        accent_buttons.append(
            f'<button type="submit" name="accentPreset" value="{escape_html(key)}" '
            f'class="swatch-btn {active}" aria-label="{escape_html(item["label"])}" '
            f'title="{escape_html(item["label"])}" style="--swatch: {swatch_color};"></button>'
        )

    surface_buttons = []
    for key, item in SURFACE_TONES.items():
        active = "is-active" if prefs.get("surfaceTone") == key else ""
        preview_color = item["darkBg"] if is_dark else item["lightBg"]
        surface_buttons.append(
            f'<button type="submit" name="surfaceTone" value="{escape_html(key)}" '
            f'class="tone-btn {active}">'
            f'<span class="tone-dot" style="background-color: {preview_color};"></span>'
            f'<span>{escape_html(item["label"])}</span>'
            f'</button>'
        )

    size_buttons = []
    for key, item in FONT_SIZES.items():
        active = "is-active" if prefs.get("fontSize") == key else ""
        size_buttons.append(
            f'<button type="submit" name="fontSize" value="{escape_html(key)}" '
            f'class="seg-btn {active}" title="{escape_html(item["title"])}">'
            f'{escape_html(item["label"])}</button>'
        )

    style_buttons = []
    for key, item in FONT_STYLES.items():
        active = "is-active" if prefs.get("fontStyle") == key else ""
        style_buttons.append(
            f'<button type="submit" name="fontStyle" value="{escape_html(key)}" '
            f'class="style-btn {active}" style="font-family: {escape_html(item["family"])};">'
            f'{escape_html(item["label"])}</button>'
        )

    custom_color = escape_html(prefs.get("customColor", DEFAULT_APPEARANCE["customColor"]))
    custom_active = "is-active" if prefs.get("accentPreset") == "custom" else ""

    return f"""
      <form method="POST" action="/appearance">
        <input type="hidden" name="return_to" value="{safe_return}" />
        <div class="popover-header">
          <span class="popover-title">Personalize</span>
          <button type="submit" name="reset" value="1" class="popover-reset" id="appearance-reset">Reset</button>
        </div>

        <div class="popover-section">
          <div class="popover-label">Mode</div>
          <div class="segmented">
            <button type="submit" name="theme" value="light" class="seg-btn {'is-active' if not is_dark else ''}">Light</button>
            <button type="submit" name="theme" value="dark" class="seg-btn {'is-active' if is_dark else ''}">Dark</button>
          </div>
        </div>

        <div class="popover-section">
          <div class="popover-label">Accent colour</div>
          <div class="swatch-row">
            {''.join(accent_buttons)}
            <label class="swatch-custom {custom_active}" title="Pick custom colour">
              <input type="color" name="customColor" id="appearance-custom-color" value="{custom_color}" aria-label="Custom accent colour" />
              <span class="swatch-custom-ring" style="--swatch: {custom_color};"></span>
            </label>
            <button type="submit" name="applyCustom" value="1" class="btn btn-ghost" style="min-height: 26px; padding: 2px 8px; font-size: 0.75rem;">Apply</button>
          </div>
        </div>

        <div class="popover-section">
          <div class="popover-label">Background tone</div>
          <div class="tone-grid">
            {''.join(surface_buttons)}
          </div>
        </div>

        <div class="popover-section">
          <div class="popover-label">Font size</div>
          <div class="segmented">
            {''.join(size_buttons)}
          </div>
        </div>

        <div class="popover-section">
          <div class="popover-label">Font style</div>
          <div class="style-grid">
            {''.join(style_buttons)}
          </div>
        </div>
      </form>
    """
