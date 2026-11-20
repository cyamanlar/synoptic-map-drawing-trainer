"""Synoptic map drawing trainer – command line.

Examples
  python draw.py practice --level 500 --scenario cutoff      # draw on screen with the mouse
  python draw.py print --n 2 --out worksheets.pdf             # printable worksheets + answer keys (all levels)
  python draw.py print --levels 850 500 --scenario cutoff
  python draw.py csv examples/stations_850_example.csv --level 850            # answer for your own station values
  python draw.py csv examples/stations_850_example.csv --level 850 --practice # practise on them
"""
import argparse
import csv

import numpy as np

from trainer.fields import SCENARIOS, field_from_stations
from trainer.levels import LEVELS
from trainer.plotting import Stations

LEVEL_CHOICES = list(LEVELS)


def read_stations(path, level):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    lon = np.array([float(r["lon"]) for r in rows])
    lat = np.array([float(r["lat"]) for r in rows])
    val = np.array([float(r["value"]) for r in rows])
    tmp = np.array([float(r["temp"]) for r in rows]) if rows and rows[0].get("temp") not in (None, "") else None
    if rows and rows[0].get("wdir") not in (None, ""):
        d = np.radians([float(r["wdir"]) for r in rows]); s = np.array([float(r["wspd_kt"]) for r in rows]) / 1.94384
        u, v = -s * np.sin(d), -s * np.cos(d)
    else:
        u = v = np.zeros_like(lon)
    field = field_from_stations(level, lon, lat, val, tmp)
    return field, Stations(lon, lat, val, tmp, u, v)


def main():
    p = argparse.ArgumentParser(description="Practise synoptic map analysis (MTO302E conventions).")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("practice", help="draw contours on screen and get a score")
    a.add_argument("--level", choices=LEVEL_CHOICES, default="500")
    a.add_argument("--scenario", choices=SCENARIOS, default="trough_ridge")
    a.add_argument("--seed", type=int)

    b = sub.add_parser("print", help="printable PDF worksheets with answer keys")
    b.add_argument("--levels", nargs="+", choices=LEVEL_CHOICES, default=LEVEL_CHOICES)
    b.add_argument("--scenario", choices=SCENARIOS, default="trough_ridge")
    b.add_argument("--n", type=int, default=1, help="sets of maps")
    b.add_argument("--seed", type=int, default=0)
    b.add_argument("--out", default="worksheets.pdf")
    b.add_argument("--interleave", action="store_true", help="answer right after each worksheet")

    c = sub.add_parser("csv", help="use your own station values (lon,lat,value[,temp,wdir,wspd_kt])")
    c.add_argument("file")
    c.add_argument("--level", choices=LEVEL_CHOICES, required=True)
    c.add_argument("--practice", action="store_true")
    c.add_argument("--out", default="csv_answer.png")

    args = p.parse_args()
    if args.cmd == "practice":
        from trainer.app import run
        run(args.level, args.scenario, args.seed)
    elif args.cmd == "print":
        from trainer.printable import make_pdf
        make_pdf(args.out, args.levels, args.scenario, args.n, args.seed, answers_at_end=not args.interleave)
        print("written", args.out)
    else:
        field, st = read_stations(args.file, args.level)
        if args.practice:
            from trainer.app import run
            run(args.level, "stations", field=field, stations=st)
        else:
            import matplotlib
            matplotlib.use("Agg")
            from trainer.printable import save_png
            save_png(field, st, args.out, answer=True)
            print("written", args.out)


if __name__ == "__main__":
    main()
