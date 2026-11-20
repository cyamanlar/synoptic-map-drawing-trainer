"""Interactive practice: draw contours with the mouse, then check them against the answer."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from .fields import make_field
from .plotting import header, new_axes, plot_answer, plot_stations, sample_stations
from .scoring import report, score_lines

HELP = """MOUSE
  left-drag : draw a line
  or click points, then Enter
  right-click : delete last line

KEYS
  t : switch contour / isotherm mode
  c : check (score) your lines
  a : show / hide the answer
  u : undo last line
  x : clear all your lines
  n : new map
  w : save picture to output/
  q : quit"""

# free the letters we use from matplotlib's default shortcuts
for k in [k for k in plt.rcParams if k.startswith("keymap.")]:
    if k != "keymap.quit":
        plt.rcParams[k] = []
# no pan/zoom toolbar: in pan or zoom mode the mouse cannot draw
plt.rcParams["toolbar"] = "None"


class Practice:
    def __init__(self, level="500", scenario="trough_ridge", seed=None, field=None, stations=None):
        self.level, self.scenario = level, scenario
        self.seed = seed if seed is not None else np.random.randint(0, 10_000)
        self.fixed = field is not None
        self.fig = plt.figure(figsize=(14, 8.6))
        self.fig.canvas.manager.set_window_title("Synoptic map drawing trainer")
        self.field, self.st = field, stations
        self._new_map(first=True)
        self.fig.canvas.mpl_connect("button_press_event", self.on_press)
        self.fig.canvas.mpl_connect("motion_notify_event", self.on_move)
        self.fig.canvas.mpl_connect("button_release_event", self.on_release)
        self.fig.canvas.mpl_connect("key_press_event", self.on_key)

    # ------------------------------------------------------------------ map
    def _new_map(self, first=False):
        self.fig.clf()
        if not self.fixed:
            self.field = make_field(self.level, self.scenario, self.seed)
            self.st = sample_stations(self.field, seed=self.seed)
        self.ax = new_axes(self.fig, field=self.field)
        plot_stations(self.ax, self.st, self.level)
        header(self.fig, self.field)
        self.lines = {"contour": [], "isotherm": []}
        self.line_artists = {"contour": [], "isotherm": []}
        self.mode = "contour"
        self.drawing, self.cur, self.cur_artist = False, [], None
        self.click_pts, self.click_artist = [], None
        self.answer = []
        self.fig.text(0.77, 0.86, HELP, fontsize=8.5, family="monospace", va="top")
        self.status = self.fig.text(0.77, 0.42, "", fontsize=8.5, family="monospace", va="top")
        self._set_status("Draw the height / pressure lines.")
        self.fig.canvas.draw_idle()

    def _set_status(self, msg):
        import textwrap
        wrapped = "\n".join(textwrap.fill(l, 42) if not l.startswith("  ") else l for l in msg.split("\n"))
        self.status.set_text(f"[{self.mode.upper()} mode]\n\n{wrapped}")
        self.fig.canvas.draw_idle()

    # ------------------------------------------------------------------ drawing
    def _toolbar_busy(self):
        tb = getattr(self.fig.canvas, "toolbar", None)
        mode = getattr(tb, "mode", None) if tb is not None else None
        return bool(mode) and str(getattr(mode, "value", mode)) != ""

    def _style(self):
        return dict(color="k", lw=1.6) if self.mode == "contour" else dict(color="red", lw=1.2, ls="--")

    def on_press(self, ev):
        try:
            if ev.inaxes is not self.ax or self._toolbar_busy() or ev.xdata is None:
                return
            if ev.button == 3:
                if self.click_pts:                       # cancel the line being clicked
                    self.click_pts = []; self._update_click_preview()
                else:
                    self.undo()
                return
            if ev.button == 1:
                if getattr(ev, "dblclick", False) and len(self.click_pts) >= 2:
                    self.finish_click_line(); return
                self.drawing, self.cur = True, [(ev.xdata, ev.ydata)]
                (self.cur_artist,) = self.ax.plot([ev.xdata], [ev.ydata], zorder=8, **self._style())
        except Exception as e:                           # show problems in the window instead of failing silently
            self._set_status(f"Error: {e}")

    def on_move(self, ev):
        if self.drawing and ev.inaxes is self.ax and ev.xdata is not None:
            self.cur.append((ev.xdata, ev.ydata))
            xs, ys = zip(*self.cur)
            self.cur_artist.set_data(xs, ys)
            self.fig.canvas.draw_idle()

    def on_release(self, ev):
        if not self.drawing:
            return
        self.drawing = False
        self.cur_artist.remove()
        if len(self.cur) < 4:                            # a click, not a drag -> add a point
            self.click_pts.append(self.cur[0])
            self._update_click_preview()
            return
        self._store_line(np.array(self.cur), smooth=True)

    # click-by-click drawing (for touchpads): click points, Enter or double-click to finish
    def _update_click_preview(self):
        if self.click_artist is not None:
            self.click_artist.remove(); self.click_artist = None
        if self.click_pts:
            xs, ys = zip(*self.click_pts)
            (self.click_artist,) = self.ax.plot(xs, ys, marker="o", ms=3, zorder=8, **self._style())
            self._set_status(f"{len(self.click_pts)} point(s). Keep clicking along the line;\n"
                             "press Enter (or double-click) to finish, right-click to cancel.")
        self.fig.canvas.draw_idle()

    def finish_click_line(self):
        pts = np.array(self.click_pts)
        self.click_pts = []
        self._update_click_preview()
        if len(pts) >= 2:
            # densify so the scoring samples the whole line
            fine = [np.linspace(pts[i], pts[i + 1], 10, endpoint=False) for i in range(len(pts) - 1)]
            self._store_line(np.vstack(fine + [pts[-1:]]), smooth=False)
            self._set_status("Line saved. Draw the next one, or press c to check.")

    def _store_line(self, pts, smooth):
        if smooth and len(pts) > 5:                      # light smoothing of the hand-drawn line
            k = 3
            sm = np.vstack([np.convolve(pts[:, i], np.ones(k) / k, mode="valid") for i in range(2)]).T
            pts = np.vstack([pts[:1], sm, pts[-1:]])
        (art,) = self.ax.plot(pts[:, 0], pts[:, 1], zorder=8, **self._style())
        self.lines[self.mode].append(pts)
        self.line_artists[self.mode].append(art)
        self.fig.canvas.draw_idle()

    def undo(self):
        if self.lines[self.mode]:
            self.lines[self.mode].pop()
            self.line_artists[self.mode].pop().remove()
            self.fig.canvas.draw_idle()

    # ------------------------------------------------------------------ keys
    def on_key(self, ev):
        k = (ev.key or "").lower()
        if k in ("enter", "return", " "):
            self.finish_click_line(); return
        if k == "t":
            if self.field.temp is None:
                self._set_status("The surface chart has no isotherms – stay in contour mode.")
                return
            self.mode = "isotherm" if self.mode == "contour" else "contour"
            self._set_status("Draw isotherms (red dashed). Colours are checked in the answer." if self.mode == "isotherm"
                             else "Draw the height / pressure lines.")
        elif k == "c":
            txt = []
            for m in ("contour", "isotherm"):
                if self.lines[m]:
                    txt.append(report(*score_lines(self.field, self.lines[m], isotherm=m == "isotherm"),
                                      isotherm=m == "isotherm"))
            self._set_status("\n\n".join(txt) if txt else "Draw some lines first.")
        elif k == "a":
            if self.answer:
                for a in self.answer:
                    try:
                        a.remove()
                    except (ValueError, NotImplementedError):   # labels already removed with their contour set
                        pass
                self.answer = []
            else:
                before = set(self.ax.get_children())
                plot_answer(self.ax, self.field, alpha=0.75)
                self.answer = [c for c in self.ax.get_children() if c not in before]
            self.fig.canvas.draw_idle()
        elif k == "u":
            self.undo()
        elif k == "x":
            for m in self.lines:
                for a in self.line_artists[m]:
                    a.remove()
            self.lines = {"contour": [], "isotherm": []}
            self.line_artists = {"contour": [], "isotherm": []}
            self.fig.canvas.draw_idle()
        elif k == "n" and not self.fixed:
            self.seed += 1
            self._new_map()
        elif k == "w":
            out = Path("output"); out.mkdir(exist_ok=True)
            fn = out / f"practice_{self.level}_{self.scenario}_{self.seed}.png"
            self.fig.savefig(fn, dpi=150)
            self._set_status(f"Saved {fn}")


def run(level="500", scenario="trough_ridge", seed=None, field=None, stations=None):
    Practice(level, scenario, seed, field, stations)
    plt.show()
