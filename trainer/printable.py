"""Printable worksheets (to draw by hand, as the assignment requires) with answer keys."""
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from .fields import make_field
from .levels import LEVELS
from .plotting import header, new_axes, plot_answer, plot_stations, sample_stations

A4_LANDSCAPE = (11.69, 8.27)


def page(field, st, answer=False):
    fig = plt.figure(figsize=A4_LANDSCAPE)
    ax = new_axes(fig, rect=(0.05, 0.06, 0.9, 0.76), field=field)
    plot_stations(ax, st, field.level)
    if answer:
        plot_answer(ax, field)
    header(fig, field, answer=answer)
    return fig


def make_pdf(path, levels=("surface", "850", "700", "500", "300"), scenario="trough_ridge", n=1, seed=0,
             answers_at_end=True):
    """For every level and repetition: one worksheet page, plus its answer key."""
    items = []
    for i in range(n):
        for j, lev in enumerate(levels):
            s = seed + 100 * i + j
            f = make_field(lev, scenario, s)
            items.append((f, sample_stations(f, seed=s)))
    with PdfPages(path) as pdf:
        if answers_at_end:
            for f, st in items:
                fig = page(f, st); pdf.savefig(fig); plt.close(fig)
            for f, st in items:
                fig = page(f, st, answer=True); pdf.savefig(fig); plt.close(fig)
        else:
            for f, st in items:
                for ans in (False, True):
                    fig = page(f, st, answer=ans); pdf.savefig(fig); plt.close(fig)
    return path


def save_png(field, st, path, answer=False, dpi=150):
    fig = page(field, st, answer=answer)
    fig.savefig(path, dpi=dpi)
    plt.close(fig)
