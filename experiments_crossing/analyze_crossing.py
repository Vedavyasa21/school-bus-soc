"""Statistics, tables and figures for the crossing-assist extension.
Run from experiments_crossing/ with the project venv.  Every number quoted in
the paper section comes from results/crossing_summary.json."""
import json
import re
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from scipy import stats

plt.rcParams["font.family"] = "DejaVu Serif"
plt.rcParams["axes.linewidth"] = 0.9
OUT = "../figures/"
S = {}


def wilson(k, n, z=1.959964):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(100 * (c - h), 2), round(100 * (c + h), 2)]


def mcnemar(a, b):
    """exact two-sided McNemar on paired 0/1 outcomes"""
    n10, n01 = int(((a == 1) & (b == 0)).sum()), int(((a == 0) & (b == 1)).sum())
    return n10, n01, float(stats.binomtest(min(n10, n01), n10 + n01, 0.5).pvalue)


E = pd.read_csv("results/episodes.csv")
E["split"] = np.where(E.seed <= 100, "design", "holdout")
for sp, d in E.groupby("split"):
    n = len(d)
    v = d[d.veh > 0]
    r = {"n": n, "veh": len(v)}
    for name, col in (("none", "exp_noassist"), ("once", "exp_once"), ("full", "cft_full")):
        k = int(d[col].sum())
        r[name] = {"k": k, "pct": round(100 * k / n, 2), "ci": wilson(k, n)}
    r["mcn_none_once"] = mcnemar(d.exp_noassist, d.exp_once)
    r["mcn_once_full"] = mcnemar(d.exp_once, d.cft_full)
    wait = d.go_full - d.confirm_ms
    r["confirm_ms"] = {"mean": round(d.confirm_ms.mean(), 1), "max": int(d.confirm_ms.max()),
                       "timeouts": int((d.confirm_ms < 0).sum())}
    r["wait_ms"] = {"mean": round(wait.mean(), 1), "median": float(wait.median()),
                    "p95": float(np.percentile(wait, 95)), "max": int(wait.max()),
                    "gt1s": int((wait > 1000).sum())}
    ab = d[d.abort_full >= 0]
    r["aborts"] = len(ab)
    r["needless"] = int((ab.exp_full == 0).sum())
    # Floor: conflicts left if a STOP were sent the instant the vehicle is both
    # visible and relevant (GO given), with only service + V2V delay (109 ms).
    x = d[d.exp_full == 1]
    t0 = np.maximum(x.go_full, x.emerge_ms) + 109
    dist = x.d0_cm - x.v_cms * t0 // 1000
    stop = x.v_cms + x.v_cms ** 2 // 1000
    r["exposed_full"] = len(x)
    r["floor"] = int((dist < stop).sum())
    r["conflict_by_class"] = {int(k): int(g) for k, g in d[d.cft_full == 1].groupby("veh").size().items()}
    r["exposed_full_slow_child"] = int((x.child_cms < 75).sum())
    # conflict-free gain relative to the physical floor
    S[sp] = r

C = pd.read_csv("results/controller_sweep.csv")
S["sweep"] = {f: g[["value", "design", "conflict", "cft_noabort", "cft_late", "aborts", "aborts_needless",
                    "held_gt1s", "wait_sum_ms"]].to_dict("records") for f, g in C.groupby("factor")}

Q = pd.read_csv("results/scheduler_sweep.csv")
Q["split"] = np.where(Q.seed <= 100, "design", "holdout")
G = Q.groupby(["split", "stream", "policy", "load"]).agg(
    alerts=("alerts", "sum"), miss=("miss", "sum"), drop=("drop", "sum"), lat=("lat_sum_ms", "sum"),
    mx=("lat_max_ms", "max"), cft=("conflict", "sum"), cft0=("conflict_noqueue", "sum"),
    bg=("bg_crit", "sum"), bgm=("bg_crit_miss", "sum")).reset_index()
G["miss_ratio"] = (G.miss / G.alerts).round(3)
G["mean_lat"] = (G.lat / (G.alerts - G["drop"])).round(1)
G["bg_ratio"] = (G.bgm / G.bg).round(3)
G.to_csv("results/scheduler_summary.csv", index=False)
W = {}
for sp in ("design", "holdout"):
    P = Q[(Q.split == sp) & (Q.stream == "LONG_RAW") & (Q.load == 400)].pivot(
        index="seed", columns="policy", values="conflict")
    for o in ("FIFO", "ZONE-FIFO", "EDF", "P-ZONE-FIFO", "DROP-EXPIRED"):
        dff = P[o] - P["SAFETY-AWARE"]
        W[f"{sp}:{o}"] = float(stats.wilcoxon(dff, zero_method="wilcox").pvalue)
# Holm over the ten 400 % LONG_RAW contrasts
names = sorted(W, key=W.get)
adj, run = {}, 0.0
for i, k in enumerate(names):
    run = max(run, min(1.0, W[k] * (len(names) - i)))
    adj[k] = run
S["wilcoxon_400_raw_vs_SA_holm"] = adj

for cpu in ("timing", "minor"):
    t = open(f"results/gem5_crossing_{cpu}.txt").read()
    S["gem5_" + cpu] = {k: float(v) for k, v in re.findall(r"(\w+)=([\d.]+)", t) if k != "acts"}
json.dump(S, open("results/crossing_summary.json", "w"), indent=1)


# ---- Fig. 16: state machine --------------------------------------------------
fig, ax = plt.subplots(figsize=(7.0, 2.55))
ax.set_xlim(0, 140); ax.set_ylim(0, 51); ax.axis("off")


def box(x, y, w, h, t, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.4", fc=fc, ec="#333", lw=0.9))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=7.4, linespacing=1.35)


def arr(a, b, t=None, xy=None, ha="center"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=9, lw=1.1, color="#222"))
    if t:
        ax.text(*xy, t, ha=ha, va="center", fontsize=6.6, linespacing=1.25)


box(1, 27, 25, 15, "IDLE\ndoor open,\nfusion running", "#EEEEEE")
box(43, 27, 25, 15, "WAIT\nsignal: STOP\nradar checked", "#FCEBC2")
box(85, 27, 25, 15, "CROSSING\nsignal: GO\nradar checked", "#DDEFD9")
box(43, 2, 25, 13, "ABORT\nsignal: STOP", "#F6CFCB")
box(1, 2, 25, 13, "V2V STOP to\nvehicles", "#DCE6F5")
box(121, 27, 18, 15, "DONE", "#EEEEEE")
arr((26.8, 34.5), (42.2, 34.5), "3 person\nframes", (34.5, 40.2))
arr((68.8, 34.5), (84.2, 34.5), "5 clear\nticks", (76.5, 40.2))
arr((110.8, 34.5), (120.2, 34.5), "8 s", (115.3, 38))
arr((97, 26.2), (68.8, 9), "2 threat ticks\n(TTA < need)", (92, 13), "left")
arr((42.2, 8.5), (26.8, 8.5), "CRITICAL\nqueue", (34.5, 14.2))
ax.add_patch(FancyArrowPatch((50, 42.8), (61, 42.8), connectionstyle="arc3,rad=-0.9", arrowstyle="-|>",
                             mutation_scale=9, lw=1.1, color="#222"))
ax.text(63.5, 47.4, "threat: hold", fontsize=6.6, va="center")
fig.savefig(OUT + "fig_crossing_states.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---- Fig. 17: results --------------------------------------------------------
fig, ax = plt.subplots(1, 3, figsize=(8.4, 3.0))
lab = ["No assist", "Check once", "Full"]
for j, (sp, c, t) in enumerate((("design", "#3B69A8", "Design seeds"), ("holdout", "#D9822B", "Held-out seeds"))):
    y = [S[sp][k]["pct"] for k in ("none", "once", "full")]
    ci = [S[sp][k]["ci"] for k in ("none", "once", "full")]
    x = np.arange(3) + (j - 0.5) * 0.36
    ax[0].bar(x, y, 0.34, color=c, label=t,
              yerr=[[a - b[0] for a, b in zip(y, ci)], [b[1] - a for a, b in zip(y, ci)]],
              capsize=3, error_kw=dict(lw=0.9))
    for xx, yy, b in zip(x, y, ci):
        ax[0].text(xx, b[1] + 0.35, f"{yy:.1f}", ha="center", fontsize=7.5)
ax[0].set_xticks(range(3)); ax[0].set_xticklabels(lab)
ax[0].set_ylabel("Conflicts (% of crossings)"); ax[0].set_ylim(0, 22)
ax[0].legend(fontsize=7.5, frameon=False); ax[0].set_title("(a) Three designs", fontsize=9.5)

m = C[(C.factor == "margin_ms") & (C.design == "FULL")]
ax[1].plot(m.value / 1000, m.conflict, "o-", color="#B54A42", label="Conflicts left")
ax[1].plot(m.value / 1000, m.aborts_needless, "s--", color="#4A4A4A", label="Needless STOP alerts")
ax[1].axvline(2, color="#999", lw=0.8, ls=":")
ax[1].set_xlabel("Time margin (s)"); ax[1].set_ylabel("Count (2,400 crossings)")
ax[1].set_ylim(0, 1050); ax[1].legend(fontsize=7.5, frameon=False, loc="upper left"); ax[1].set_title("(b) Margin trade-off", fontsize=9.5)

sty = [("FIFO", "#3B69A8", "o-", "FIFO"), ("EDF", "#7D3C98", "v-", "EDF"),
       ("DROP-EXPIRED", "#B54A42", "D-", "Drop-Expired"), ("ZONE-FIFO", "#D9822B", "s-", "Zone-FIFO"),
       ("SAFETY-AWARE", "#2E8B57", "^-", "Safety-Aware")]
for p, c, st, l in sty:
    g = G[(G.split == "design") & (G.stream == "LONG_RAW") & (G.policy == p)]
    ax[2].plot(g.load, g.cft, st, color=c, label=l, ms=4, lw=1.2)
ax[2].axhline(S["design"]["full"]["k"], color="#777", lw=0.8, ls=":")
ax[2].set_xlabel("Load (%)"); ax[2].set_ylabel("Conflicts (2,400 crossings)")
ax[2].set_ylim(40, 178)
ax[2].legend(fontsize=7.2, frameon=False, ncol=2, loc="upper left", columnspacing=0.7, handlelength=1.3, handletextpad=0.4); ax[2].set_title("(c) STOP alert in the raw queue", fontsize=9.5)
for a in ax:
    a.grid(axis="y", lw=0.4, alpha=0.5); a.tick_params(labelsize=8)
fig.tight_layout()
fig.savefig(OUT + "fig_crossing_results.png", dpi=300, bbox_inches="tight", facecolor="white")
print(json.dumps({k: S[k] for k in S if k != "sweep"}, indent=1))
