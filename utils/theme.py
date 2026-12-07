"""Single-sourced color palette for the whole UI.

Using one explicit palette (instead of ttkbootstrap theme inheritance)
guarantees every surface in the app is consistent, with no white boxes or
half-themed widgets.
"""

DARK = {
    "app": "#12161d",
    "sidebar": "#0d1117",
    "card": "#1b222c",
    "border": "#2b3542",
    "field": "#151b24",
    "text": "#e7ecf4",
    "muted": "#8fa0b5",
    "accent": "#4f8ef7",
    "accent2": "#2f6fe0",
    "success": "#2fd07a",
    "danger": "#f0506e",
    "warning": "#f5a623",
}

LIGHT = {
    "app": "#eef1f5",
    "sidebar": "#e2e7ee",
    "card": "#ffffff",
    "border": "#d3dae3",
    "field": "#f7f9fb",
    "text": "#1b2431",
    "muted": "#5f6c7d",
    "accent": "#2563eb",
    "accent2": "#1d4ed8",
    "success": "#16a34a",
    "danger": "#dc2626",
    "warning": "#d97706",
}

DARK_NAMES = {"darkly", "cyborg", "superhero", "vapor", "solar", "midnight", "dark"}

_CURRENT = "dark"


def set_current(mode):
    global _CURRENT
    _CURRENT = "dark" if mode == "dark" else "light"


def current_mode():
    return _CURRENT


def palette_for(theme):
    mode = "dark" if (theme or "").lower() in DARK_NAMES else "light"
    return DARK if mode == "dark" else LIGHT


def mode_for(theme):
    return "dark" if (theme or "").lower() in DARK_NAMES else "light"


def current():
    return DARK if _CURRENT == "dark" else LIGHT
