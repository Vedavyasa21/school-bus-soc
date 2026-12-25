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
    # the last table whose first column holds this policy name is Table 26
    got = [[c.text for c in r.cells[1:]] for r in d.tables[-1].rows if r.cells[0].text == l][0]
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
# every citation number used must exist, and every reference must be cited
body, refs = text.split("REFERENCES", 1)
have = {int(x) for x in re.findall(r"^\[(\d+)\]", refs, re.M)}
body += " ".join(c.text for t in d.tables for r in t.rows for c in r.cells)
cited = {int(x) for x in re.findall(r"\[(\d+)\]", body)}
for a, b in re.findall(r"\[(\d+)\]–\[(\d+)\]", body):
    cited |= set(range(int(a), int(b) + 1))
want("references", sorted(cited), sorted(have))
caps = re.findall(r"^(?:TABLE|Fig\.) (\d+)\.", text, re.M)
want("table/figure numbers", sorted(map(int, caps)), sorted(list(range(1, 27)) + list(range(1, 20))))
print(f"{n} checks, {bad} mismatches")
sys.exit(bool(bad))
