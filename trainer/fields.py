"""Synthetic but physically consistent weather fields for practice.

Every map is built on a 1° latitude–longitude grid over Europe and the Mediterranean.
Upper levels: a westerly flow with a planetary wave (ridges and troughs), an optional
cut-off low, and a temperature field that is coupled to the height field (cold troughs,
warm ridges, with a phase shift so that there is warm and cold advection).
Surface: highs and lows added to 1013 hPa.
"""
from dataclasses import dataclass

import numpy as np

G = 9.80665
OMEGA = 7.292e-5
R_EARTH = 6.371e6
KT = 1.94384

LON = np.arange(-20.0, 50.01, 1.0)
LAT = np.arange(28.0, 68.01, 1.0)

# mean height (gpdm) at 45°N, meridional gradient (gpdm / °lat), mean T at 45°N, T gradient (K / °lat)
UPPER = {
    "850": (150.0, 0.55, 5.0, 0.55),
    "700": (300.0, 0.95, -5.0, 0.50),
    "500": (562.0, 1.55, -20.0, 0.45),
    "300": (920.0, 2.40, -45.0, 0.30),
}
SCENARIOS = ("cyclone", "trough_ridge", "cutoff", "blocking")


@dataclass
class Field:
    level: str
    scenario: str
    lon: np.ndarray
    lat: np.ndarray
    value: np.ndarray        # MSLP (hPa) or height (gpdm), shape (lat, lon)
    temp: np.ndarray | None  # °C at upper levels, None at the surface
    u: np.ndarray            # m/s (geostrophic)
    v: np.ndarray


def _blob(LO, LA, lon0, lat0, amp, sx, sy=None):
    sy = sx if sy is None else sy
    return amp * np.exp(-(((LO - lon0) * np.cos(np.radians(lat0))) ** 2 / (2 * sx ** 2) + (LA - lat0) ** 2 / (2 * sy ** 2)))


def geostrophic(value_m_or_pa, lat, lon, surface=False, rho=1.2):
    """u, v (m/s) from height (m) or pressure (Pa)."""
    f = 2 * OMEGA * np.sin(np.radians(lat))[:, None]
    dy = R_EARTH * np.radians(np.gradient(lat))[:, None]
    dx = R_EARTH * np.cos(np.radians(lat))[:, None] * np.radians(np.gradient(lon))[None, :]
    dfdy = np.gradient(value_m_or_pa, axis=0) / dy
    dfdx = np.gradient(value_m_or_pa, axis=1) / dx
    k = (1 / rho) if surface else G
    return -k / f * dfdy, k / f * dfdx


def temperature_advection(t, u, v, lat, lon):
    """−V·∇T in K per day (negative = cold advection)."""
    dy = R_EARTH * np.radians(np.gradient(lat))[:, None]
    dx = R_EARTH * np.cos(np.radians(lat))[:, None] * np.radians(np.gradient(lon))[None, :]
    return -(u * np.gradient(t, axis=1) / dx + v * np.gradient(t, axis=0) / dy) * 86400


def make_field(level="500", scenario="trough_ridge", seed=None):
    rng = np.random.default_rng(seed)
    LO, LA = np.meshgrid(LON, LAT)
    if level == "surface":
        p = np.full(LO.shape, 1013.0)
        n_low, n_high = {"cyclone": (2, 2), "trough_ridge": (1, 2), "cutoff": (2, 1), "blocking": (1, 1)}.get(scenario, (2, 2))
        for _ in range(n_low):
            p += _blob(LO, LA, rng.uniform(-10, 40), rng.uniform(38, 62), -rng.uniform(14, 30), rng.uniform(5, 9))
        for _ in range(n_high):
            p += _blob(LO, LA, rng.uniform(-15, 40), rng.uniform(35, 60), rng.uniform(10, 22), rng.uniform(8, 13))
        if scenario == "blocking":
            p += _blob(LO, LA, rng.uniform(5, 25), rng.uniform(52, 62), 20, 10)
        p += 0.15 * (LA - 45) * rng.choice([-1, 1])           # weak background gradient
        u, v = geostrophic(p * 100, LAT, LON, surface=True)
        return Field(level, scenario, LON, LAT, p, None, u, v)

    z0, dz, t0, dt = UPPER[level]
    scale = dz / UPPER["500"][1]                  # wave amplitude grows with height
    k = 2 * np.pi / rng.uniform(45, 60)           # zonal wavelength (degrees)
    phase = rng.uniform(0, 360)
    amp = {"trough_ridge": 9, "cyclone": 7, "cutoff": 8, "blocking": 6}[scenario] * scale * rng.uniform(0.8, 1.2)
    env = np.exp(-((LA - 48) / 14) ** 2)
    ph2 = rng.uniform(0, 2 * np.pi)
    shape = np.cos(k * (LO - phase)) + 0.35 * np.cos(2 * k * (LO - phase) + ph2)   # less regular wave train
    wave = amp * shape * env
    jet = 12 * np.tanh((LA - 45) / 12)                 # strongest gradient (jet) near 45°N
    z = z0 - dz * jet + wave
    shape_t = np.cos(k * (LO - phase) + 0.6) + 0.35 * np.cos(2 * k * (LO - phase) + ph2 + 0.6)
    tw = -0.35 * shape_t * env * amp / scale          # cold troughs, shifted → warm/cold advection
    t = t0 - dt * jet + tw
    if scenario in ("cutoff", "cyclone"):
        lon0, lat0 = rng.uniform(5, 35), rng.uniform(36, 46) if scenario == "cutoff" else rng.uniform(48, 58)
        depth = (12 if scenario == "cutoff" else 8) * scale
        z += _blob(LO, LA, lon0, lat0, -depth, 6)
        t += _blob(LO, LA, lon0 - 1.5, lat0, -(6 if scenario == "cutoff" else 4), 6)
    if scenario == "blocking":
        lon0, lat0 = rng.uniform(5, 30), rng.uniform(55, 62)
        z += _blob(LO, LA, lon0, lat0, 10 * scale, 9)
        t += _blob(LO, LA, lon0, lat0, 4, 9)
        z += _blob(LO, LA, lon0 + 2, lat0 - 15, -7 * scale, 6)
    u, v = geostrophic(z * 10, LAT, LON)
    return Field(level, scenario, LON, LAT, z, t, u, v)


def field_from_stations(level, lon_st, lat_st, val_st, temp_st=None):
    """Grid user-supplied station values (e.g. typed from a homework map) with cubic interpolation."""
    from scipy.interpolate import griddata
    lon = np.arange(np.floor(lon_st.min()), np.ceil(lon_st.max()) + 0.01, 0.5)
    lat = np.arange(np.floor(lat_st.min()), np.ceil(lat_st.max()) + 0.01, 0.5)
    LO, LA = np.meshgrid(lon, lat)
    val = griddata((lon_st, lat_st), val_st, (LO, LA), method="cubic")
    tmp = None if temp_st is None else griddata((lon_st, lat_st), temp_st, (LO, LA), method="cubic")
    filled = np.where(np.isnan(val), np.nanmean(val), val)
    u, v = geostrophic(filled * (100 if level == "surface" else 10), lat, lon, surface=level == "surface")
    return Field(level, "stations", lon, lat, val, tmp, u, v)
