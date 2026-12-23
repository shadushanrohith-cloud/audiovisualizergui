import settings

# =========================================
# VOXY THEME COLORS
# =========================================

DARK = {
    "BG": "#000000",
    "PANEL": "#141414",
    "TEXT": "#efefef",
    "MUTED": "#9a9a9a",
    "ACCENT": "#d3d3d3",
    "BORDER": "#333333",
}

LIGHT = {
    "BG": "#f5f5f5",
    "PANEL": "#ffffff",
    "TEXT": "#171717",
    "MUTED": "#666666",
    "ACCENT": "#333333",
    "BORDER": "#dddddd",
}


# =========================================
# CURRENT THEME
# =========================================

def get_theme():

    selected = settings.get(
        "appearance.theme",
        "Dark"
    )

    if selected == "Light":
        return LIGHT

    return DARK


# =========================================
# GET INDIVIDUAL COLOR
# =========================================

def get_color(name):

    colors = get_theme()

    return colors.get(
        name,
        DARK.get(name)
    )


# =========================================
# FONT SIZE
# =========================================

FONT_SCALES = {
    "Small": 0.9,
    "Medium": 1.0,
    "Large": 1.15,
}


def fs(size):

    selected = settings.get(
        "appearance.font_size",
        "Medium"
    )

    scale_factor = FONT_SCALES.get(
        selected,
        1.0
    )

    return round(size * scale_factor)


# =========================================
# UI SCALE
# =========================================

UI_SCALES = {
    "90%": 0.90,
    "100%": 1.00,
    "110%": 1.10,
    "125%": 1.25,
    "150%": 1.50,
}


def get_ui_scale():

    scale_value = settings.get(
        "general.ui_scale",
        1.0
    )

    try:
        scale_value = float(scale_value)

    except (ValueError, TypeError):
        return 1.0

    if scale_value not in UI_SCALES.values():
        return 1.0

    return scale_value


# =========================================
# SCALE DIMENSIONS
# =========================================

def scale(value):

    return round(
        value * get_ui_scale()
    )


# =========================================
# SCALE FONT
# =========================================

def scale_font(size):

    return scale(
        fs(size)
    )


# =========================================
# COMBINED FONT + UI SCALE
# =========================================

def ui_font(size):

    return scale_font(size)


# =========================================
# DEFAULT COLORS
# =========================================

COLORS = get_theme()

BG = COLORS["BG"]
PANEL = COLORS["PANEL"]
TEXT = COLORS["TEXT"]
MUTED = COLORS["MUTED"]
ACCENT = COLORS["ACCENT"]
BORDER = COLORS["BORDER"]
