"""Recomputes the quoted crossing-assist numbers from the raw CSV files (not
from crossing_summary.json) and checks that each one is in the paper text.
usage: python check_paper_numbers.py <results dir> <paper.docx>"""
import csv, math, re, sys
import docx

R, paper = sys.argv[1], sys.argv[2]
d = docx.Document(paper)
text = "\n".join(p.text for p in d.paragraphs)
tabs = {}
for t in d.tables:
    for r in t.rows:
        tabs[r.cells[0].text] = [c.text for c in r.cells[1:]]
E = [{k: int(v) for k, v in r.items()} for r in csv.DictReader(open(R + "/episodes.csv"))]
Q = list(csv.DictReader(open(R + "/scheduler_sweep.csv")))
bad = n = 0


def want(label, got, exp):
    global bad, n
    n += 1
    if got != exp:
        bad += 1
        print("MISMATCH", label, "paper:", got, "raw data:", exp)


def says(s):
    want("text", s if s in text else "(absent) " + s, s)


def wilson(k, m, z=1.959964):
    p = k / m
    c, h, q = p + z * z / 2 / m, z * math.sqrt(p * (1 - p) / m + z * z / 4 / m / m), 1 + z * z / m
    return f"{100 * (c - h) / q:.2f}–{100 * (c + h) / q:.2f}%"


for nm, sel in (("Design", [e for e in E if e["seed"] <= 100]), ("Held-out", [e for e in E if e["seed"] > 100])):
    m = len(sel)
    ab = [e for e in sel if e["abort_full"] >= 0]
    nd = sum(1 for e in ab if not e["exp_full"])
    for lab, col in (("no assistance", "exp_noassist"), ("single check", "exp_once"), ("full design", "cft_full")):
        k = sum(e[col] for e in sel)
        extra = [str(len(ab)), str(nd)] if col == "cft_full" else ["–", "–"]
        want(f"T25 {nm} {lab}", tabs[f"{nm}: {lab}"], [str(k), f"{(20000 * k + m) // (2 * m) / 100:.2f}%", wilson(k, m)] + extra)
        says(f"{100 * k / m:.1f}%")
    if nm == "Design":
        w = sorted(e["go_full"] - e["confirm_ms"] for e in sel)
        says(f"The median wait for GO is {(w[m // 2 - 1] + w[m // 2]) / 2:.0f} ms and the mean {sum(w) / m / 1000:.2f} s")
        g = sum(x > 1000 for x in w)
        says(f"{g} people ({100 * g / m:.1f}%) wait more than 1 s, at most {w[-1] / 1000:.1f} s")
        says(f"{nd} of {len(ab)} STOP alerts ({100 * nd / len(ab):.1f}%) were needless")
        says(f"in {sum(e['exp_once'] and not e['exp_noassist'] for e in sel)} design crossings")
        fl = 0
        for e in sel:
            if e["exp_full"]:
                t = max(e["go_full"], e["emerge_ms"]) + 109
                fl += (e["d0_cm"] - e["v_cms"] * t / 1000) < e["v_cms"] + e["v_cms"] ** 2 / 1000
        says(f"For {fl} of them even an alert")


def agg(p, l, c, st="LONG_RAW", des=True):
    return sum(int(r[c]) for r in Q if r["policy"] == p and r["load"] == str(l) and r["stream"] == st
               and (int(r["seed"]) <= 100) == des)


for p, l in (("FIFO", "FIFO"), ("EDF", "EDF"), ("ZONE-FIFO", "Zone-FIFO"), ("P-ZONE-FIFO", "P-Zone"),
             ("DROP-EXPIRED", "Drop-Expired"), ("SAFETY-AWARE", "Safety-Aware")):
    row = [f"{agg(p, x, 'miss') / agg(p, x, 'alerts'):.3f}" for x in (100, 200, 400)]
    row += [str(agg(p, 200, "conflict")), str(agg(p, 400, "conflict")), str(agg(p, 400, "conflict", des=False)),
            str(agg(p, 400, "conflict", "LONG_REFRAC25"))]
    # Table 26 is the last table but one
    got = [[c.text for c in r.cells[1:]] for r in d.tables[-2].rows if r.cells[0].text == l][0]
    want("T26 " + l, got, row)
says(f"it discards {agg('DROP-EXPIRED', 400, 'drop')} of the")
for cpu, sfx in (("timing", ""), ("minor", "")):
    t = open(f"{R}/gem5_crossing_{cpu}.txt").read()
    c = int(re.search(r"ticks=8000 cycles=(\d+)", t).group(1))
    says(f"{c:,}"); says(f"{c / 8000:.1f}"); says(f"{c / 8000 * 1.5 / 50:.1f}")
C = {(r["factor"], r["value"], r["design"]): r for r in csv.DictReader(open(R + "/controller_sweep.csv"))}
c = lambda f, v, k, ds="FULL": C[(f, str(v), ds)][k]
says(f"with 1 s, {c('margin_ms', 1000, 'conflict')} conflicts and {c('margin_ms', 1000, 'aborts_needless')} needless alerts; "
     f"with 3 s, {c('margin_ms', 3000, 'conflict')} and {c('margin_ms', 3000, 'aborts_needless')}.")
says(f"stay at {c('range_m', 120, 'conflict', 'CHECK-ONCE')} for ranges of 120 m or more but rise to "
     f"{c('range_m', 60, 'conflict', 'CHECK-ONCE')} at 60 m and {c('range_m', 40, 'conflict', 'CHECK-ONCE')} at 40 m")
says(f"with a 0.5 s reaction {c('tau_v_ms', 500, 'conflict')} conflicts remain, with 2.5 s {c('tau_v_ms', 2500, 'conflict')}.")
says(f"A 50 km/h vehicle covers {50 / 3.6 * 8:.0f} m in 8 s")
# ---- second audit: Table 27 and the related sentences, from the raw rows ----
A = lambda f: list(csv.DictReader(open(R + "/" + f)))
rng = {(r["split"], r["dmax_cm"], r["gap_min_ms"], r["design"]): r for r in A("audit_range.csv")}
sq, eq, wi = A("audit_stopq.csv"), A("audit_equipped.csv"), {(r["split"], r["last_appear_s"], r["watch_s"]): r for r in A("audit_window.csv")}
stop = lambda des, g, p, top: str(sum(int(r["conflict"]) for r in sq if (int(r["seed"]) <= 100) == des and r["stream"] == "LONG_RAW" and r["load"] == "400"
                                      and r["gap_min_ms"] == str(g) and r["policy"] == p and r["stop_class"] == str(top)))
none = str(sum(e["exp_noassist"] for e in E if e["seed"] <= 100)); once = str(sum(e["exp_once"] for e in E if e["seed"] <= 100))
exp = []
def obey(des, s):                      # conflicts that STOP prevents come back with probability 1 - s
    sel = [e for e in E if (e["seed"] <= 100) == des]
    a, b = sum(e["cft_full"] for e in sel), sum(e["exp_full"] for e in sel)
    return f"{a + (b - a) * (100 - s) / 100:.1f}".removesuffix(".0")
line = lambda dm, g: [rng["design", dm, g, k]["conflict"] for k in ("NO-ASSIST", "CHECK-ONCE", "FULL")] + [rng["heldout", dm, g, "FULL"]["conflict"]]
exp += [line("150", "0"), line("250", "0"), line("150", "60")]
exp += [[none, once, obey(True, s), obey(False, s)] for s in (75, 50, 25, 10, 0)]
cb = {r["split"]: (int(r["all_obey"]), int(r["none_obeys"])) for r in A("audit_combined.csv")}
both = lambda sp, s: cb[sp][0] * s / 100 + cb[sp][1] * (100 - s) / 100
exp += [line("250", "0")[:2] + [f"{both(sp, s):.1f}".removesuffix(".0") for sp in ("design", "heldout")] for s in (50, 25, 0)]
w1, w2 = wi["design", "10", "8"], wi["design", "10", "10"]
exp += [[w1["noassist"], w1["once"], w1["full"], wi["heldout", "10", "8"]["full"]]]
exp += [["–", "–", stop(True, 0, p, 1), stop(False, 0, p, 1)] for p in ("ZONE-FIFO", "DROP-EXPIRED")]
exp += [["–", "–", stop(True, g, "FIFO", 0), stop(False, g, "FIFO", 0)] for g in (24, 60)]
got = [[c.text for c in r.cells[2:]] for r in d.tables[-1].rows[1:]]
want("T27 rows", len(got), len(exp))
for i, (a, b) in enumerate(zip(got, exp)):
    want(f"T27 row {i + 1}", a, b)
f2 = rng["design", "250", "0", "FULL"]
says(f"only {int(f2['detected']):,} of 2,400 people"); says(f"{f2['conflict']} conflicts ({int(f2['conflict']) / 24:.1f}%) remain")
says(f"if half of them do, {float(obey(True, 50)) / 24:.1f}% of crossings")
says(f"raises needless alerts from {w1['needless']} to {w2['needless']}")
G = [r for r in A("audit_gap.csv") if r["stream"] == "LONG_RAW" and int(r["seed"]) <= 100]
gm = lambda g, l, p: sum(int(r["crit_miss"]) / int(r["crit_n"]) for r in G if (r["gap_min_ms"], r["load"], r["policy"]) == (g, l, p)) / 100
says(", ".join(f"{gm('24', '400', p):.3f} for {n_}" for p, n_ in (("FIFO", "FIFO"), ("EDF", "EDF"), ("SAFETY-AWARE", "Safety-Aware"), ("ZONE-FIFO", "Zone-FIFO"))))
want("60 ms: no misses", sum(int(r["crit_miss"]) for r in G if r["gap_min_ms"] == "60"), 0)
want("24 ms, up to 300%", max(f"{gm('24', l, p):.3f}" for l in ("100", "200", "300") for p in ("FIFO", "EDF", "SAFETY-AWARE", "ZONE-FIFO", "P-ZONE-FIFO", "DROP-EXPIRED")), "0.000")
a5 = [int(x) for x in re.findall(r"SINGLE_SAFETY-AWARE\s+(\d+)", open(R + "/gem5_50mhz.txt").read())]
says(f"{a5[0]:,} cycles per 40 events on MinorCPU and {a5[1]:,} on TimingSimpleCPU")
mx = [int(x) for x in re.findall(r"SingleEventFull\s.*?max=\s*(\d+) mean", open(R + "/gem5_50mhz.txt").read())]
says(f"with the same 1.5× factor, the largest values are {mx[0] / 50 * 1.5:.1f} and {mx[1] / 50 * 1.5:.1f} µs")   # cycles / 50 MHz x 1.5
says(f"the rate is {both('design', 50) / 24:.1f}% ({both('heldout', 50) / 24:.1f}% held-out)")
says(f"it removes {cb['design'][1] - cb['design'][0]} of {cb['design'][1]}")
says(f"the scaled maxima are {100 * (16108 / mx[0] - 1):.0f}% and {100 * (19507 / mx[1] - 1):.0f}% higher")
# every citation number used must exist, and every reference must be cited
body, refs = text.split("REFERENCES", 1)
have = {int(x) for x in re.findall(r"^\[(\d+)\]", refs, re.M)}
body += " ".join(c.text for t in d.tables for r in t.rows for c in r.cells)
cited = {int(x) for x in re.findall(r"\[(\d+)\]", body)}
for a, b in re.findall(r"\[(\d+)\]–\[(\d+)\]", body):
    cited |= set(range(int(a), int(b) + 1))
want("references", sorted(cited), sorted(have))
caps = re.findall(r"^(?:TABLE|Fig\.) (\d+)\.", text, re.M)
want("table/figure numbers", sorted(map(int, caps)), sorted(list(range(1, 28)) + list(range(1, 20))))
print(f"{n} checks, {bad} mismatches")
sys.exit(bool(bad))
