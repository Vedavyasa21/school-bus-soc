"""Figs. 1 and 2 of the crossing-assist paper: the v1.6 diagrams plus the new stage.
Writes new files; the figures of the v1.6 paper are not touched."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.family"] = "DejaVu Serif"
OUT = "../figures/"


def box(ax, x, y, w, h, fc, pad=0.3, r=1.2, lw=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad={pad},rounding_size={r}", fc=fc, ec="#222", lw=lw))


def arrow(ax, a, b, **k):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=9, lw=1.1, color="#222", **k))


fig, ax = plt.subplots(figsize=(8.2, 3.35))
ax.set_xlim(0, 100); ax.set_ylim(-10.5, 37); ax.axis("off")
B = [
    (1.5, 17.5, "Sensor Input", "Ultrasonic 0-400 cm\nProximity 3-150 cm\nMotion 0-100\n6 scenes (w/ STANDING)\nxorshift, fixed seed", "#DCE6F5"),
    (21.5, 17.5, "Sensor Fusion", "Scores 0-100\nNormalized 35/25/40\nCross-check penalties\nStationary dual check\nPerson present?", "#DDEFD9"),
    (41.5, 17.5, "Danger Detection", "SAFE (risk 0-34)\nWARNING ≤ 300 cm\nCRITICAL ≤ crit_cm\n100+d_stop (door/v>0)\nRisk score 0-100", "#FCEBC2"),
    (61.5, 17.5, "Priority Scheduler", "FIFO / Fixed / SA\nZone / LIFO / EDF / Pre.\nDrop-Exp. / Bounded-Q4\n25 ms track coalescing", "#E6DDF2"),
    (81.5, 17.0, "Warning System", "Driver alert\nV2V/C-V2X text\nProcessing log\nPolicy summary", "#F6CFCB"),
]
for x, w, t, b, c in B:
    box(ax, x, 13, w, 20.5, c)
    ax.text(x + w / 2, 31.0, t, ha="center", va="center", fontsize=7.4, fontweight="bold")
    ax.text(x + w / 2, 21, b, ha="center", va="center", fontsize=5.8, linespacing=1.45)
for i, l in enumerate(["SensorFrame", "FusionResult", "DangerResult", "SchedEvent"]):
    x0, x1 = B[i][0] + B[i][1] + 0.35, B[i + 1][0] - 0.35
    arrow(ax, (x0, 27.5), (x1, 27.5))
    ax.text((x0 + x1) / 2, 35.4, l, ha="center", va="center", fontsize=6.0, style="italic")
box(ax, 1.5, -3.5, 17.5, 9, "#DCE6F5")
ax.text(10.25, 1, "Vehicle radar\n(simulated, 20 ms)", ha="center", va="center", fontsize=6.4, linespacing=1.4)
box(ax, 25, -3.5, 50.5, 9, "#CFE8E6", lw=1.6)
ax.text(50.25, 3.1, "Crossing Assist", ha="center", va="center", fontsize=7.4, fontweight="bold")
ax.text(50.25, -0.9, "GO only if no vehicle in view is expected before the crossing ends",
        ha="center", va="center", fontsize=5.9)
box(ax, 81.5, -3.5, 17.0, 9, "#DDEFD9")
ax.text(90, 1, "Signal at the door\nGO / STOP", ha="center", va="center", fontsize=6.4, linespacing=1.4)
arrow(ax, (19.4, 1), (24.6, 1)); arrow(ax, (75.9, 1), (81.1, 1))
arrow(ax, (30.2, 12.6), (30.2, 5.9)); arrow(ax, (70.2, 5.9), (70.2, 12.6))
ax.text(31.2, 9.3, "person at the door", ha="left", va="center", fontsize=6.0, style="italic")
ax.text(69.2, 9.3, "STOP alert (CRITICAL, risk 100)", ha="right", va="center", fontsize=6.0, style="italic")
box(ax, 1.5, -9.7, 97, 3.9, "#EEEEEE", pad=0.2, r=0.9, lw=0.9)
ax.text(50, -7.75, "C code compiled static for RISC-V (rv64gc) and profiled in gem5 SE mode", ha="center", va="center", fontsize=6.7)
fig.savefig(OUT + "fig_system_arch_crossing.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.close(fig)

steps = [
    ("Set events, seed, load", "#EEEEEE"),
    ("Build C program\n(static, RISC-V gcc)", "#DCE6F5"),
    ("Generate sensor frames\n(6 scenes inc. STANDING)", "#DCE6F5"),
    ("Fuse sensors (35/25/40)\n+ stopping-dist zones", "#DDEFD9"),
    ("Coalesce (25 ms, at 100% timeline),\nthen scale arrivals by load", "#FCEBC2"),
    ("Run 14 scheduling policies\n(raw N=40, 1000 & 50 MHz CPU)", "#E6DDF2"),
    ("Simulate 4,800 crossings; serve\nSTOP alerts with 6 policies", "#CFE8E6"),
    ("Profile per-event & per-stage\ncycles in gem5 (m5ops + rdcycle)", "#F6CFCB"),
    ("100 design + 100 held-out seeds\nHolm-adjusted tests & 200-MC eval.", "#EEEEEE"),
]
fig, ax = plt.subplots(figsize=(3.4, 4.75))
ax.set_xlim(0, 100); ax.set_ylim(0, 162); ax.axis("off")
y = 149
for i, (t, c) in enumerate(steps):
    box(ax, 10, y, 80, 11, c, pad=0.4, lw=0.9)
    ax.text(50, y + 5.5, t, ha="center", va="center", fontsize=6.8, linespacing=1.3)
    if i < len(steps) - 1:
        arrow(ax, (50, y - 0.5), (50, y - 6.5))
    y -= 18
fig.savefig(OUT + "fig_method_flow_crossing.png", dpi=300, bbox_inches="tight", facecolor="white")

# Fig. 8 of the extended paper: the plotting code of make_figures3.py, only with "Held-out" for "Hold-out"
src = open("../experiments_extra/make_figures3.py", encoding="utf-8").read()
part = src[src.index("# Fusion Rule ROC Sweep"):]
part = part[:part.index('save(fig, "fig_fusion_roc.png")')]
code = src[:src.index("# Architecture & Methodology")] + "\n" + part + 'save(fig, "fig_fusion_roc_crossing.png")\n'
code = code.replace('R = "results/"', 'R = "../experiments_extra/results/"').replace("Hold-out", "Held-out").replace("hold-out", "held-out")
exec(compile(code, "fig8", "exec"), {})
