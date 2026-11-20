"""Contouring conventions (MTO302E map-analysis assignment, İTÜ)."""

LEVELS = {
    # key: (title, field name, unit, base, interval, task)
    "surface": ("Surface chart", "MSLP", "hPa", 1000, 4, "Isobars every 4 hPa from 1000 hPa; mark H and L centres"),
    "850": ("850 hPa chart", "Geopotential height", "gpdm", 150, 3, "Contours every 3 gpdm from 150; ADVECTION analysis"),
    "700": ("700 hPa chart", "Geopotential height", "gpdm", 300, 6, "Contours every 6 gpdm from 300; RIDGE and TROUGH analysis"),
    "500": ("500 hPa chart", "Geopotential height", "gpdm", 552, 6, "Contours every 6 gpdm from 552; RIDGE and TROUGH analysis"),
    "300": ("300 hPa chart", "Geopotential height", "gpdm", 900, 6, "Contours every 6 gpdm from 900; JET STREAM analysis"),
}

ISOTHERM_BASE, ISOTHERM_INTERVAL = 0.0, 2.5
# Mandatory isotherm colours
ISOTHERM_COLOURS = {0.0: "blue", -20.0: "blue", -25.0: "green", -30.0: "gold", -35.0: "saddlebrown", -40.0: "black"}
OTHER_ISOTHERM_COLOUR = "red"

ISOTACH_BASE, ISOTACH_INTERVAL = 60, 20   # kt, for 300 hPa jet analysis


def contour_levels(vmin, vmax, base, interval):
    """All contour values base + n*interval that fall inside [vmin, vmax]."""
    import math
    lo = base + interval * math.ceil((vmin - base) / interval)
    out, v = [], lo
    while v <= vmax + 1e-9:
        out.append(round(v, 3))
        v += interval
    return out


def nearest_level(value, base, interval):
    return base + interval * round((value - base) / interval)


def isotherm_colour(t):
    return ISOTHERM_COLOURS.get(round(t, 1), OTHER_ISOTHERM_COLOUR)
