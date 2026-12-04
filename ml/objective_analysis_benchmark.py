"""Objective analysis benchmark: classic meteorology vs machine learning.

Hand analysis of a station map (drawing isobars/contours) is, in ML terms, *spatial
regression*: learn a continuous field f(lon, lat) from scattered, noisy station values.
This script compares five ways of doing it on synthetic maps from trainer.fields, where the
true field is known, so the error can be measured exactly.

Methods
  nearest   nearest-neighbour (1-NN)                          – naive baseline
  cressman  Cressman (1959) successive correction, 1 pass     – classic objective analysis
  barnes    Barnes (1964) Gaussian weighting, 2 passes        – classic objective analysis
  tps       thin-plate-spline radial basis functions          – smooth interpolation
  gpr       Gaussian Process regression (= kriging), RBF + noise kernel, hyper-parameters
            learned by maximising the marginal likelihood   – ML, also gives uncertainty

Metric: RMSE of the analysed field against the true field on interior grid points
(edges excluded, where every method extrapolates), in hPa (surface) or gpdm (upper air).

Usage
  python ml/objective_analysis_benchmark.py                 # 10 maps per level
  python ml/objective_analysis_benchmark.py --n 30 --levels 500 surface --plot
Outputs: ml/results/objective_analysis_rmse.csv (+ figure with --plot)
"""
import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from trainer.fields import make_field, SCENARIOS  # noqa: E402
from trainer.plotting import sample_stations      # noqa: E402

from scipy.interpolate import RBFInterpolator      # noqa: E402
from sklearn.gaussian_process import GaussianProcessRegressor   # noqa: E402
from sklearn.gaussian_process.kernels import RBF, WhiteKernel, ConstantKernel  # noqa: E402

KM_PER_DEG = 111.0


def to_xy(lon, lat):
    """Flat-earth coordinates in units of 100 km (good enough for a regional map)."""
    return np.c_[lon * np.cos(np.radians(48)) * KM_PER_DEG / 100, lat * KM_PER_DEG / 100]


def nearest(xs, ys, vals, xg):
    d = ((xg[:, None, :] - xs[None, :, :]) ** 2).sum(-1)
    return vals[d.argmin(1)]


def cressman(xs, vals, xg, R=7.0):
    """One-pass Cressman correction of a first guess = mean of the stations."""
    d2 = ((xg[:, None, :] - xs[None, :, :]) ** 2).sum(-1)
    w = np.clip((R ** 2 - d2) / (R ** 2 + d2), 0, None)
    fg = vals.mean()
    out = fg + (w * (vals - fg)).sum(1) / np.maximum(w.sum(1), 1e-9)
    return out


def barnes(xs, vals, xg, kappa=8.0, gamma=0.3):
    """Two-pass Barnes analysis (kappa in (100 km)^2, gamma = smoothing factor of pass 2)."""
    def pass_(targets, data, k):
        d2 = ((targets[:, None, :] - xs[None, :, :]) ** 2).sum(-1)
        w = np.exp(-d2 / k)
        return (w * data).sum(1) / w.sum(1)
    g0 = pass_(xg, vals, kappa)
    s0 = pass_(xs, vals, kappa)                      # first-pass value at stations
    return g0 + pass_(xg, vals - s0, gamma * kappa)


def tps(xs, vals, xg):
    return RBFInterpolator(xs, vals, kernel="thin_plate_spline", smoothing=1.0)(xg)


def gpr(xs, vals, xg, return_std=False):
    k = ConstantKernel(1.0, (1e-2, 1e3)) * RBF(length_scale=8.0, length_scale_bounds=(1, 60)) \
        + WhiteKernel(noise_level=0.05, noise_level_bounds=(1e-4, 1.0))
    mu, sd = vals.mean(), vals.std()
    model = GaussianProcessRegressor(kernel=k, normalize_y=False, n_restarts_optimizer=2, random_state=0)
    model.fit(xs, (vals - mu) / sd)
    pred, std = model.predict(xg, return_std=True)
    return (pred * sd + mu, std * sd) if return_std else pred * sd + mu


METHODS = {"nearest": lambda xs, v, xg: nearest(xs, None, v, xg), "cressman": cressman,
           "barnes": barnes, "tps": tps, "gpr": gpr}


def run(levels, n, plot):
    rows = []
    for level in levels:
        for k in range(n):
            scen = SCENARIOS[k % len(SCENARIOS)]
            F = make_field(level, scen, seed=1000 + k)
            st = sample_stations(F, seed=2000 + k)
            ok = np.isfinite(st.value)
            xs, vals = to_xy(st.lon[ok], st.lat[ok]), st.value[ok]
            LO, LA = np.meshgrid(F.lon, F.lat)
            inner = (LO > F.lon.min() + 4) & (LO < F.lon.max() - 4) & (LA > F.lat.min() + 4) & (LA < F.lat.max() - 4)
            xg, truth = to_xy(LO[inner], LA[inner]), F.value[inner]
            for name, fn in METHODS.items():
                est = fn(xs, vals, xg)
                rows.append((level, scen, k, name, float(np.sqrt(np.mean((est - truth) ** 2)))))
            if plot and k == 0:
                make_plot(F, st, ok, level)
    out = ROOT / "ml" / "results"
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "objective_analysis_rmse.csv", "w") as f:
        f.write("level,scenario,map,method,rmse\n")
        for r in rows:
            f.write(",".join(map(str, r)) + "\n")
    print(f"\nMean RMSE over {n} maps (lower is better):")
    print(f"{'level':>8} " + " ".join(f"{m:>9}" for m in METHODS))
    for level in levels:
        vals = [np.mean([r[4] for r in rows if r[0] == level and r[3] == m]) for m in METHODS]
        print(f"{level:>8} " + " ".join(f"{v:9.2f}" for v in vals))
    print(f"\nwritten {out / 'objective_analysis_rmse.csv'}")


def make_plot(F, st, ok, level):
    import matplotlib.pyplot as plt
    LO, LA = np.meshgrid(F.lon, F.lat)
    xs, vals = to_xy(st.lon[ok], st.lat[ok]), st.value[ok]
    mean, std = gpr(xs, vals, to_xy(LO.ravel(), LA.ravel()), return_std=True)
    step = 4 if level == "surface" else (3 if level == "850" else 6)
    lv = np.arange(np.floor(F.value.min() / step) * step, F.value.max() + step, step)
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2), constrained_layout=True)
    for a, arr, t in [(ax[0], F.value, "truth"), (ax[1], mean.reshape(LO.shape), "Gaussian Process analysis")]:
        a.contour(F.lon, F.lat, arr, lv, colors="k", linewidths=0.8)
        a.scatter(st.lon[ok], st.lat[ok], s=8, c="tab:red")
        a.set_title(f"{level}: {t}")
    c = ax[2].contourf(F.lon, F.lat, std.reshape(LO.shape), 12, cmap="viridis")
    ax[2].scatter(st.lon[ok], st.lat[ok], s=8, c="w")
    ax[2].set_title("GP uncertainty (1σ) – largest far from stations")
    fig.colorbar(c, ax=ax[2])
    p = ROOT / "ml" / "results" / f"gpr_analysis_{level}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(p, dpi=110)
    plt.close(fig)
    print("figure", p)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--levels", nargs="+", default=["surface", "850", "500", "300"])
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--plot", action="store_true")
    a = ap.parse_args()
    run(a.levels, a.n, a.plot)
