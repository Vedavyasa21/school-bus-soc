"""Reviewer round 2 analysis (M2, M5, M6, M7, m1, m5, m7).

Reads the unchanged v1.0-paper CSVs plus the two new round-2 files and prints
every number quoted in the round-2 revision. Writes results/round2_summary.txt
and results/round2_tables.json. Does not modify any existing result file.
"""
import json
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon, t as tdist

R = "results/"
out = {}
lines = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


def ci(d):
    d = np.asarray(d, float)
    if d.std(ddof=1) == 0:
        return d.mean(), 0.0
    return d.mean(), tdist.ppf(0.975, len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d))


def wil(d):
    d = np.asarray(d, float)
    if np.all(d == 0):
        return 1.0
    return wilcoxon(d, zero_method="wilcox", alternative="two-sided", method="auto").pvalue


ext = pd.read_csv(R + "sweep_ext.csv")
ext["cr"] = ext.crit_miss / ext.crit_n
raw = ext[ext["mode"] == "LONG_RAW"]
loads = sorted(raw.load.unique())

# ---------------- M2: effective (renormalised) weights ----------------
p("== M2 effective weights (conf = sum(w*s)/sum(w)) ==")
for lbl, w in [("base", (35, 25, 40)), ("US-20", (28, 25, 40)), ("US+20", (42, 25, 40)),
               ("PR-20", (35, 20, 40)), ("PR+20", (35, 30, 40)), ("MO-20", (35, 25, 32)),
               ("MO+20", (35, 25, 48))]:
    s = sum(w)
    p(lbl, w, "sum", s, "eff %", "/".join(f"{100*x/s:.1f}" for x in w))

# ---------------- M6: SA vs SA-risk-only identical? ----------------
key = ["mode", "seed", "load"]
cols = ["crit_miss", "warn_miss", "safe_miss", "crit_sum", "warn_sum", "safe_sum", "all_sum"]
a = ext[ext.policy == "SAFETY-AWARE"].set_index(key)[cols]
b = ext[ext.policy == "SA-RISK-ONLY"].set_index(key)[cols]
diff = (a - b).abs().sum(axis=1)
p("== M6 SA vs SA-RISK-ONLY: rows", len(diff), "rows differing", int((diff > 0).sum()),
  "max abs diff", float(diff.max()))
out["M6_rows_differing"] = int((diff > 0).sum())
out["M6_rows_total"] = int(len(diff))

# ---------------- M5: Drop-Expired vs Zone-FIFO + new Holm family (m=65) ----------------
def piv(df, pol):
    return df[df.policy == pol].set_index(["seed", "load"]).cr.unstack()

pairs = [("SA vs FIFO", "SAFETY-AWARE", "FIFO"),
         ("SA vs Fixed", "SAFETY-AWARE", "FIXED-SENSOR"),
         ("SA vs Zone-FIFO", "SAFETY-AWARE", "ZONE-FIFO"),
         ("P-Zone vs SA", "P-ZONE-FIFO", "SAFETY-AWARE"),
         ("Drop-Exp vs Zone-FIFO", "DROP-EXPIRED", "ZONE-FIFO")]
rows = []
for name, x, y in pairs:
    X, Y = piv(raw, x), piv(raw, y)
    for L in loads:
        d = (X[L] - Y[L]).values
        m, h = ci(d)
        rows.append(dict(pair=name, load=int(L), diff=m, ci=h, p=wil(d), allzero=bool(np.all(d == 0))))
tab = pd.DataFrame(rows)
for fam, sub in [("m52", tab[tab.pair != "Drop-Exp vs Zone-FIFO"]), ("m65", tab)]:
    order = np.argsort(sub.p.values)
    mm = len(sub)
    adj = np.empty(mm)
    run = 0.0
    for rank, idx in enumerate(order):
        run = max(run, min(1.0, (mm - rank) * sub.p.values[idx]))
        adj[idx] = run
    tab.loc[sub.index, "pH_" + fam] = adj
p("== M5/m5 Table 19 (m = 65) ==")
for _, r in tab.iterrows():
    p(f"{r.pair:22s} {r.load:3d}% {r['diff']:+.4f} ± {r.ci:.4f}  p_raw={r.p:.2e} "
      f"pH52={r.pH_m52 if not np.isnan(r.pH_m52) else float('nan'):.2e} pH65={r.pH_m65:.2e} allzero={r.allzero}")
out["table19"] = tab.to_dict(orient="records")

p("== M5 mean critical miss by load (LONG_RAW) ==")
for pol in ["ZONE-FIFO", "DROP-EXPIRED", "BOUNDED-Q4", "ZONE-LIFO", "LATEST-SLOT", "P-ZONE-FIFO",
            "SAFETY-AWARE", "EDF"]:
    s = raw[raw.policy == pol].groupby("load").cr.mean()
    p(f"{pol:14s}", " ".join(f"{L}:{s[L]:.3f}" for L in loads))

# ---------------- m7: what is "400% CritAvg" vs "400% AvgLat" ----------------
r4 = raw[raw.load == 400].copy()
r4["crit_avg_all"] = r4.crit_sum / (r4.crit_n - r4.crit_drop)
r4["all_avg"] = r4.all_sum / (r4.crit_n + r4.warn_n + r4.safe_n - r4.crit_drop - r4.warn_drop - r4.safe_drop)
p("== m7 400% LONG_RAW latencies (mean over seeds) ==")
for pol, g in r4.groupby("policy"):
    p(f"{pol:14s} crit_avg(served)={g.crit_avg_all.mean():8.1f}  all_avg={g.all_avg.mean():8.1f}")

# ---------------- M7: service-time sensitivity ----------------
sv = pd.read_csv(R + "svc_sensitivity.csv")
sv["cr"] = sv.crit_miss / sv.crit_n
sv["wr"] = sv.warn_miss / sv.warn_n.replace(0, np.nan)
sv["sr"] = sv.safe_miss / sv.safe_n.replace(0, np.nan)
p("== M7 service-time sensitivity (mean critical miss ratio; rho) ==")
m7 = {}
for mode in ["LONG_RAW", "LONG_REFRAC25"]:
    for sc in ["0.7", "1.0", "1.3"]:
        d = sv[sv["mode"] == f"{mode}@{sc}"]
        for L in [100, 150, 200, 400]:
            dl = d[d.load == L]
            g = dl.groupby("policy")[["cr", "wr", "sr"]].mean()
            rho = dl.rho.mean()
            zero = dl[dl.policy == "ZONE-FIFO"].crit_miss.eq(0).sum()
            zero_sa = dl[dl.policy == "SAFETY-AWARE"].crit_miss.eq(0).sum()
            rank = g.cr.sort_values()
            p(f"{mode}@{sc} {L}% rho={rho:.2f} ZF={g.cr['ZONE-FIFO']:.3f} SA={g.cr['SAFETY-AWARE']:.3f} "
              f"EDF={g.cr['EDF']:.3f} FIFO={g.cr['FIFO']:.3f} DE={g.cr['DROP-EXPIRED']:.3f} "
              f"ZL={g.cr['ZONE-LIFO']:.3f} Q4={g.cr['BOUNDED-Q4']:.3f} PZ={g.cr['P-ZONE-FIFO']:.3f} "
              f"ZF0={zero}/100 SA0={zero_sa}/100 ZF_safe={g.sr['ZONE-FIFO']:.3f} ZF_warn={g.wr['ZONE-FIFO']:.3f}")
            m7[f"{mode}@{sc}@{L}"] = dict(rho=rho, zf_zero=int(zero), sa_zero=int(zero_sa),
                                         **{k: float(v) for k, v in g.cr.items()},
                                         zf_safe=float(g.sr["ZONE-FIFO"]), zf_warn=float(g.wr["ZONE-FIFO"]))
        # max ZF critical miss over all loads
        zf = d[d.policy == "ZONE-FIFO"].groupby("load").cr.mean()
        p(f"   {mode}@{sc} ZONE-FIFO crit by load:", " ".join(f"{L}:{v:.4f}" for L, v in zf.items()),
          " seeds with any ZF crit miss (max over loads):",
          int(d[d.policy == "ZONE-FIFO"].groupby("seed").crit_miss.max().gt(0).sum()))
out["M7"] = m7

# ---------------- m1: hold-out standing split ----------------
for name, f, lo, hi in [("design", "frames.csv", 1, 100), ("holdout", "holdout_frames.csv", 101, 200)]:
    fr = pd.read_csv(R + f)
    fr = fr[(fr.seed >= lo) & (fr.seed <= hi)]
    st = fr[fr.scene.str.contains("STAND")]
    near = st[st.pr < 150]
    far = st[st.pr >= 150]
    tp = int(st.present.sum())
    miss = st[st.present == 0]
    miss_far = int((miss.pr >= 150).sum())
    miss_near = int((miss.pr < 150).sum())
    p(f"== m1 {name}: standing frames {len(st)}, TP {tp} ({tp/len(st):.3f}); with prox echo {len(near)} "
      f"(TP {int(near.present.sum())}), beyond 150 cm {len(far)} (TP {int(far.present.sum())}); "
      f"misses {len(miss)} = {miss_far} beyond range + {miss_near} inside")
    out["m1_" + name] = dict(n=len(st), tp=tp, near=len(near), near_tp=int(near.present.sum()),
                            far=len(far), far_tp=int(far.present.sum()), miss_far=miss_far, miss_near=miss_near)

open(R + "round2_summary.txt", "w").write("\n".join(lines) + "\n")
json.dump(out, open(R + "round2_tables.json", "w"), indent=1, default=float)
