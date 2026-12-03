"""Round-2 Fig. 2: same diagram as make_figures3.py, with the Holm family updated to m = 65. Run from experiments_extra/."""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.family"] = "DejaVu Serif"
plt.rcParams["axes.linewidth"] = 0.9

OUT = "../figures/"
def save(fig, name):
    fig.savefig(OUT + name, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)

# ---------------------------------------------------------------------------
# Architecture & Methodology Flow Diagrams (updated: no 220 cm clamp!)
# ---------------------------------------------------------------------------
def box_fn(ax, x, y, w, h, t, fc, fs=6.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fc, ec="#333", lw=0.9))
    ax.text(x + w/2, y + h/2, t, ha="center", va="center", fontsize=fs, linespacing=1.3)

fig, ax = plt.subplots(figsize=(3.4, 5.0))
ax.set_xlim(0, 100); ax.set_ylim(0, 150); ax.axis("off")
steps = [
    ("Set events, seed, load", "#EEEEEE"),
    ("Build C program\n(static, RISC-V gcc)", "#DCE6F5"),
    ("Generate sensor frames\n(6 scenes inc. STANDING)", "#DCE6F5"),
    ("Fuse sensors (35/25/40)\n+ stopping-dist zones", "#DDEFD9"),
    ("Coalesce (25 ms, at 100% timeline),\nthen scale arrivals by load", "#FCEBC2"),
    ("Run 14 scheduling policies\n(raw N=40, 1000 & 50 MHz CPU)", "#E6DDF2"),
    ("Profile per-event & per-stage\ncycles in gem5 (m5ops + rdcycle)", "#F6CFCB"),
    ("100 design + 100 hold-out seeds\nm=65 Holm CIs & 200-MC eval.", "#EEEEEE"),
]
y = 136
for i, (t, c) in enumerate(steps):
    box_fn(ax, 10, y, 80, 11, t, c)
    if i < len(steps) - 1:
        ax.add_patch(FancyArrowPatch((50, y - 0.5), (50, y - 6.5), arrowstyle="-|>", mutation_scale=9, lw=1.1, color="#222"))
    y -= 18
save(fig, "fig_method_flow_r2.png")
