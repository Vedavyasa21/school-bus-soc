"""Prints the crossing-assist results from the raw CSV files (standard library only)."""
import csv

E = [{k: int(v) for k, v in r.items()} for r in csv.DictReader(open("results/episodes.csv"))]
Q = list(csv.DictReader(open("results/scheduler_sweep.csv")))
print("CONFLICTS IN SIMULATED CROSSINGS (Table 25)")
print(f"{'seeds':<10}{'crossings':>10}{'no assist':>14}{'check once':>14}{'full design':>14}{'STOP':>7}{'needless':>10}")
for name, S in (("design", [e for e in E if e["seed"] <= 100]), ("held-out", [e for e in E if e["seed"] > 100])):
    n = len(S)
    c = [sum(e[k] for e in S) for k in ("exp_noassist", "exp_once", "cft_full")]
    ab = [e for e in S if e["abort_full"] >= 0]
    print(f"{name:<10}{n:>10}" + "".join(f"{f'{x} ({100 * x / n:.1f}%)':>14}" for x in c)
          + f"{len(ab):>7}{sum(not e['exp_full'] for e in ab):>10}")


def s(p, l, col, st="LONG_RAW", held=False):
    return sum(int(r[col]) for r in Q if r["policy"] == p and r["load"] == str(l)
               and r["stream"] == st and (int(r["seed"]) > 100) == held)


print("\nSTOP ALERTS IN THE SHARED QUEUE, DESIGN SEEDS (Table 26)")
print(f"{'':<15}{'---- deadline misses ----':>27}{'-------- conflicts --------':>31}")
print(f"{'policy':<15}{'100%':>9}{'200%':>9}{'400%':>9}{'200%':>9}{'400%':>9}{'400% coalesced':>16}")
for p in ("FIFO", "EDF", "ZONE-FIFO", "P-ZONE-FIFO", "DROP-EXPIRED", "SAFETY-AWARE"):
    print(f"{p:<15}" + "".join(f"{s(p, l, 'miss') / s(p, l, 'alerts'):>9.3f}" for l in (100, 200, 400))
          + f"{s(p, 200, 'conflict'):>9}{s(p, 400, 'conflict'):>9}{s(p, 400, 'conflict', 'LONG_REFRAC25'):>16}")
print(f"conflicts without queueing: {s('FIFO', 100, 'conflict_noqueue')}")
