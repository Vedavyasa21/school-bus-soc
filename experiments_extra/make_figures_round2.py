"""Round-2 figure variants (reviewer item m10). Run from experiments_extra/.

The terminal-capture panels move to supplementary material, so:
  * Fig. 5 (old Fig. 6 b-c) is redrawn with panel labels (a) and (b);
  * Fig. 9 (old Fig. 10 a) is redrawn as a single panel without the gem5
    configuration box (which repeated Table 8).
Same data and styling as make_figures3.py; outputs go to new files only.
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "DejaVu Serif"
plt.rcParams["axes.linewidth"] = 0.9
R = "results/"
OUT = "../figures/"


def save(fig, name):
    fig.savefig(OUT + name, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---- Fig. 5: Stage 1 seed-2024 classification + pooled outcomes ----
s = pd.read_csv(R + "seed2024.csv")
fr = pd.read_csv(R + "frames.csv")
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.4, 3.1), gridspec_kw={"width_ratios": [1.35, 1.0]})
for z, c, mk in [("SAFE", "#3E9B5A", "o"), ("WARNING", "#D9822B", "s"), ("CRITICAL", "#C0392B", "^")]:
    sub = s[s.zone == z]
    ax1.scatter(sub.id, sub.dist, c=c, marker=mk, s=28, edgecolors="#222", lw=0.5, label=f"{z} ({len(sub)})")
for _, r in s[(s.det == "YES") & (s.tru == "no")].iterrows():
    ax1.scatter([r.id], [r.dist], s=85, facecolors="none", edgecolors="#8E44AD", lw=1.4)
for _, r in s[(s.det == "no") & (s.tru == "YES")].iterrows():
    ax1.scatter([r.id], [r.dist], s=85, facecolors="none", edgecolors="#000", lw=1.4, ls="--")
ax1.axhline(150, color="#555", ls=":", lw=1.0, label="Prox. max (150 cm)")
ax1.axhline(300, color="#D9822B", ls="--", lw=1.0, label="Warning limit (300 cm)")
ax1.annotate("Ev.20 NOISE FP", xy=(20, 71), xytext=(4.0, 20), fontsize=7.0,
             bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="#8E44AD", lw=0.5),
             arrowprops=dict(arrowstyle="->", lw=0.7, color="#8E44AD"))
ax1.annotate("Ev.28/37 FN", xy=(28, 285), xytext=(28.5, 428), fontsize=7.0,
             bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="#222", lw=0.5),
             arrowprops=dict(arrowstyle="->", lw=0.7, color="#222"))
ax1.set_xlabel("Event ID (seed 2024)", fontsize=8.4)
ax1.set_ylabel("Estimated distance (cm)", fontsize=8.4)
ax1.set_title("(a) Seed 2024 classification & errors", fontsize=8.8, fontweight="bold")
ax1.set_ylim(0, 520)
ax1.tick_params(labelsize=7.5)
ax1.legend(fontsize=6.6, ncol=2, frameon=False, loc="upper left")
ax1.grid(axis="y", ls=":", alpha=0.35)
scenes = ["APPROACH", "CROSSING", "STANDING", "OBSTACLE", "NOISE", "IDLE"]
short_sc = ["Appr.", "Cross.", "Stand.", "Obst.", "Noise", "Idle"]
tp_c = [len(fr[(fr.scene == sc) & (fr.present == 1) & (fr.truth == 1)]) for sc in scenes]
fn_c = [len(fr[(fr.scene == sc) & (fr.present == 0) & (fr.truth == 1)]) for sc in scenes]
fp_c = [len(fr[(fr.scene == sc) & (fr.present == 1) & (fr.truth == 0)]) for sc in scenes]
tn_c = [len(fr[(fr.scene == sc) & (fr.present == 0) & (fr.truth == 0)]) for sc in scenes]
xi = np.arange(len(scenes))
ax2.bar(xi, tp_c, color="#3E9B5A", edgecolor="#222", lw=0.45, label=f"TP ({sum(tp_c):,})")
ax2.bar(xi, fn_c, bottom=tp_c, color="#E67E22", edgecolor="#222", lw=0.45, label=f"FN ({sum(fn_c):,})")
ax2.bar(xi, tn_c, bottom=np.array(tp_c) + np.array(fn_c), color="#7FB3D5", edgecolor="#222", lw=0.45,
        label=f"TN ({sum(tn_c):,})")
ax2.bar(xi, fp_c, bottom=np.array(tp_c) + np.array(fn_c) + np.array(tn_c), color="#8E44AD", edgecolor="#222",
        lw=0.45, label=f"FP ({sum(fp_c):,})")
ax2.set_xticks(xi)
ax2.set_xticklabels(short_sc, fontsize=7.5)
ax2.set_ylabel("Frames (n = 4,000, 100 seeds)", fontsize=8.4)
ax2.set_title("(b) Detection outcomes by scene", fontsize=8.8, fontweight="bold")
ax2.tick_params(labelsize=7.5)
ax2.legend(fontsize=6.8, frameon=False, loc="upper right")
ax2.grid(axis="y", ls=":", alpha=0.35)
ax2.set_axisbelow(True)
for a in (ax1, ax2):
    for sp in ("top", "right"):
        a.spines[sp].set_visible(False)
fig.tight_layout()
save(fig, "fig_stage1_seed2024_r2.png")

# ---- Fig. 9: Seed 2024 400% raw vs. strict-coalesced misses (single panel) ----
sw_all = pd.read_csv(R + "sweep_all.csv")
ex_all = pd.read_csv(R + "sweep_ext.csv")
s24_r = sw_all[(sw_all["mode"] == "RAW_40") & (sw_all["seed"] == 2024)]
s24_c = ex_all[(ex_all["mode"] == "COAL_40_REFRAC") & (ex_all["seed"] == 2024)]
fig, b1 = plt.subplots(1, 1, figsize=(4.4, 3.0))
pol_list = ["FIFO", "FIXED-SENSOR", "SAFETY-AWARE", "ZONE-FIFO", "P-EDF"]
pol_labs = ["FIFO", "Fixed", "Safety-\nAware", "Zone-\nFIFO", "P-EDF"]
r0 = s24_r[(s24_r.load == 400) & (s24_r.policy == "FIFO")].iloc[0]
crit_n, warn_n, rho = int(r0.crit_n), int(r0.warn_n), float(r0.rho)
crit400 = [s24_r[(s24_r.load == 400) & (s24_r.policy == p)].iloc[0].crit_miss for p in pol_list]
warn400 = [s24_r[(s24_r.load == 400) & (s24_r.policy == p)].iloc[0].warn_miss for p in pol_list]
coal400 = [s24_c[(s24_c.load == 400) & (s24_c.policy == p)].iloc[0].crit_miss for p in pol_list]
xi = np.arange(len(pol_list))
w = 0.28
r1 = b1.bar(xi - w, crit400, w, color="#C0392B", edgecolor="#222", lw=0.5, label=f"Raw critical (of {crit_n})")
r2 = b1.bar(xi, warn400, w, color="#E08A2B", edgecolor="#222", lw=0.5, label=f"Raw warning (of {warn_n})")
r3 = b1.bar(xi + w, coal400, w, color="#2E8B57", edgecolor="#222", lw=0.5, label="Strict 25 ms coal. crit (of 6)")
for bar in list(r1) + list(r2) + list(r3):
    h = bar.get_height()
    b1.text(bar.get_x() + bar.get_width() / 2, h + 0.3, f"{int(h)}", ha="center", va="bottom", fontsize=6.8)
b1.set_xticks(xi)
b1.set_xticklabels(pol_labs, fontsize=7.5)
b1.set_ylim(0, max(crit400) + 8.0)
b1.set_ylabel("Missed deadlines (seed 2024)", fontsize=8.3)
b1.set_title(f"Seed 2024 400% misses (raw ρ = {rho:.2f})", fontsize=8.4, fontweight="bold")
b1.legend(fontsize=6.9, frameon=False, loc="upper left")
b1.grid(axis="y", ls=":", alpha=0.35)
b1.set_axisbelow(True)
for sp in ("top", "right"):
    b1.spines[sp].set_visible(False)
fig.tight_layout()
save(fig, "fig_seed2024_misses_r2.png")
print("wrote fig_stage1_seed2024_r2.png, fig_seed2024_misses_r2.png")
