"""Station plots (the blank worksheet) and the reference analysis (the answer)."""
from dataclasses import dataclass

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import maximum_filter, minimum_filter, gaussian_filter

from .fields import KT, Field, temperature_advection
from .levels import (ISOTACH_BASE, ISOTACH_INTERVAL, ISOTHERM_BASE, ISOTHERM_INTERVAL, LEVELS,
                     contour_levels, isotherm_colour)

try:
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    HAS_CARTOPY = True
except ImportError:      # works without cartopy: plain lat/lon frame, no coastlines
    HAS_CARTOPY = False


@dataclass
class Stations:
    lon: np.ndarray
    lat: np.ndarray
    value: np.ndarray
    temp: np.ndarray | None
    u: np.ndarray
    v: np.ndarray


def interpolator(field, arr):
    return RegularGridInterpolator((field.lat, field.lon), arr, bounds_error=False, fill_value=np.nan)


def sample_stations(field: Field, spacing=5.5, seed=None, noise=True):
    """Stations on a jittered grid, values read from the field (+ small observation noise)."""
    rng = np.random.default_rng(seed)
    lon = np.arange(field.lon.min() + 2, field.lon.max() - 1, spacing)
    lat = np.arange(field.lat.min() + 2, field.lat.max() - 1, spacing * 0.8)
    LO, LA = np.meshgrid(lon, lat)
    LO = LO + rng.uniform(-1.4, 1.4, LO.shape)
    LA = LA + rng.uniform(-1.1, 1.1, LA.shape)
    keep = rng.random(LO.shape) > 0.12                      # some gaps, like a real network
    LO, LA = LO[keep], LA[keep]
    pts = np.c_[LA, LO]
    val = interpolator(field, field.value)(pts)
    tmp = None if field.temp is None else interpolator(field, field.temp)(pts)
    u, v = interpolator(field, field.u)(pts), interpolator(field, field.v)(pts)
    if noise:
        val = val + rng.normal(0, 0.3 if field.level == "surface" else 0.5, val.shape)
        if tmp is not None:
            tmp = tmp + rng.normal(0, 0.3, tmp.shape)
    if field.level == "surface":                             # surface wind: turn ~20° towards low pressure, slow down
        a = np.radians(20)
        u, v = 0.7 * (u * np.cos(a) - v * np.sin(a)), 0.7 * (u * np.sin(a) + v * np.cos(a))
    return Stations(LO, LA, val, tmp, u, v)


def new_axes(fig, rect=(0.04, 0.05, 0.70, 0.80), field=None):
    extent = [field.lon.min(), field.lon.max(), field.lat.min(), field.lat.max()]
    if HAS_CARTOPY:
        ax = fig.add_axes(rect, projection=ccrs.PlateCarree())
        ax.set_extent(extent, ccrs.PlateCarree())
        ax.add_feature(cfeature.COASTLINE.with_scale("50m"), linewidth=0.5, edgecolor="0.55")
        ax.add_feature(cfeature.BORDERS.with_scale("50m"), linewidth=0.3, edgecolor="0.75")
        gl = ax.gridlines(draw_labels=True, linewidth=0.3, color="0.85")
        gl.top_labels = gl.right_labels = False
    else:
        ax = fig.add_axes(rect)
        ax.set_xlim(extent[:2]); ax.set_ylim(extent[2:])
        ax.set_aspect(1 / np.cos(np.radians(45)))
        ax.grid(color="0.88", lw=0.4)
        ax.set_xlabel("Longitude (°E)"); ax.set_ylabel("Latitude (°N)")
    return ax


def plot_stations(ax, st: Stations, level):
    """Station model: value upper-right, temperature upper-left, wind barb from the station circle."""
    ax.barbs(st.lon, st.lat, st.u * KT, st.v * KT, length=5, linewidth=0.5, color="0.2", zorder=4)
    ax.plot(st.lon, st.lat, "o", ms=3, mfc="white", mec="k", mew=0.7, zorder=5)
    for i in range(len(st.lon)):
        if level == "surface":
            code = f"{int(round(st.value[i] * 10)) % 1000:03d}"     # 1012.4 hPa -> "124"
            ax.text(st.lon[i] + 0.35, st.lat[i] + 0.25, code, fontsize=6.5, color="navy", zorder=6)
        else:
            ax.text(st.lon[i] + 0.35, st.lat[i] + 0.25, f"{st.value[i]:.0f}", fontsize=6.5, color="navy", zorder=6)
            if st.temp is not None:
                ax.text(st.lon[i] - 0.35, st.lat[i] + 0.25, f"{st.temp[i]:.0f}", fontsize=6.5, color="firebrick",
                        ha="right", zorder=6)


def mark_highs_lows(ax, field, size=9):
    z = gaussian_filter(field.value, 1)
    for filt, lab, col in ((maximum_filter, "H", "blue"), (minimum_filter, "L", "red")):
        ys, xs = np.where(filt(z, size=size, mode="nearest") == z)
        for y, x in zip(ys, xs):
            if 3 < y < z.shape[0] - 4 and 3 < x < z.shape[1] - 4:
                ax.text(field.lon[x], field.lat[y], lab, color=col, fontsize=15, weight="bold", ha="center",
                        va="center", zorder=7)


def plot_answer(ax, field: Field, alpha=1.0):
    """Reference analysis drawn with the course conventions."""
    title, _, unit, base, step, _ = LEVELS[field.level]
    LO, LA = np.meshgrid(field.lon, field.lat)
    z = field.value
    artists = []
    if field.level == "850" and field.temp is not None:
        adv = gaussian_filter(temperature_advection(field.temp, field.u, field.v, field.lat, field.lon), 1)
        artists.append(ax.contourf(LO, LA, adv, levels=[-12, -8, -4, -1, 1, 4, 8, 12], cmap="RdBu_r",
                                   extend="both", alpha=0.35 * alpha, zorder=1))
    if field.level == "300":
        spd = np.hypot(field.u, field.v) * KT
        lv = list(range(ISOTACH_BASE, int(max(np.nanmax(spd), ISOTACH_BASE)) + ISOTACH_INTERVAL, ISOTACH_INTERVAL))
        if len(lv) > 1:
            artists.append(ax.contourf(LO, LA, spd, levels=lv, cmap="YlOrRd", alpha=0.45 * alpha, zorder=1))
    lv = contour_levels(np.nanmin(z), np.nanmax(z), base, step)
    cs = ax.contour(LO, LA, z, levels=lv, colors="k", linewidths=1.3, alpha=alpha, zorder=3)
    ax.clabel(cs, fmt="%g", fontsize=7)
    artists.append(cs)
    if field.temp is not None:
        tl = contour_levels(np.nanmin(field.temp), np.nanmax(field.temp), ISOTHERM_BASE, ISOTHERM_INTERVAL)
        for t in tl:
            c = isotherm_colour(t)
            special = c != "red"
            cs = ax.contour(LO, LA, field.temp, levels=[t], colors=c, linewidths=1.6 if special else 0.8,
                            linestyles="solid" if special else "--", alpha=alpha, zorder=3)
            ax.clabel(cs, fmt="%g", fontsize=6)
            artists.append(cs)
    mark_highs_lows(ax, field)
    return artists


def header(fig, field, answer=False, extra=""):
    title, name, unit, base, step, task = LEVELS[field.level]
    kind = "ANSWER KEY" if answer else "WORKSHEET"
    fig.text(0.04, 0.965, f"{title} – {kind}   (scenario: {field.scenario})", fontsize=12, weight="bold")
    lines = [task, f"{name} in {unit}: base {base}, interval {step}."]
    if field.temp is not None:
        lines.append("Isotherms every 2.5 °C: 0 & −20 blue, −25 green, −30 yellow, −35 brown, −40 black; others red dashed.")
    if field.level == "300":
        lines.append("Isotachs from 60 kt every 20 kt (shade the jet core).")
    if field.level == "surface":
        lines.append("Station pressure is coded: '124' = 1012.4 hPa, '978' = 997.8 hPa (add 9 or 10 in front).")
    fig.text(0.04, 0.945, "\n".join(lines) + (("\n" + extra) if extra else ""), fontsize=8, va="top", color="0.25")
