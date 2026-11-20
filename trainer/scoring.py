"""Score hand-drawn contours against the true field."""
import numpy as np

from .levels import ISOTHERM_BASE, ISOTHERM_INTERVAL, LEVELS, contour_levels, nearest_level
from .plotting import interpolator


def score_lines(field, lines, isotherm=False):
    """lines: list of (N,2) arrays of (lon, lat). Returns per-line results and missing levels."""
    if isotherm:
        arr, base, step, unit = field.temp, ISOTHERM_BASE, ISOTHERM_INTERVAL, "°C"
    else:
        _, _, unit, base, step, _ = LEVELS[field.level]
        arr = field.value
    f = interpolator(field, arr)
    results = []
    for line in lines:
        line = np.asarray(line)
        if len(line) < 3:
            continue
        vals = f(np.c_[line[:, 1], line[:, 0]])
        vals = vals[~np.isnan(vals)]
        if len(vals) == 0:
            continue
        target = nearest_level(np.median(vals), base, step)
        err = float(np.mean(np.abs(vals - target)))
        ratio = err / step
        grade = "good" if ratio < 0.25 else "ok" if ratio < 0.5 else "poor"
        results.append({"level": target, "mean_error": round(err, 2), "unit": unit, "grade": grade})
    present = contour_levels(np.nanmin(arr), np.nanmax(arr), base, step)
    drawn = {r["level"] for r in results}
    missing = [lv for lv in present if lv not in drawn]
    good = sum(r["grade"] == "good" for r in results)
    score = 0 if not present else round(100 * (good + 0.5 * sum(r["grade"] == "ok" for r in results)) /
                                         max(len(present), len(results)))
    return results, missing, score


def report(results, missing, score, isotherm=False):
    kind = "isotherms" if isotherm else "contours"
    out = [f"Score ({kind}): {score}/100"]
    for r in sorted(results, key=lambda r: r["level"]):
        out.append(f"  {r['level']:g} {r['unit']}: mean error {r['mean_error']:g} → {r['grade']}")
    if missing:
        out.append("  Not drawn yet: " + ", ".join(f"{m:g}" for m in missing))
    return "\n".join(out)
