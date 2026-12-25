# Corrections after the second audit (Dec. 25, 2026).  Run by
# paper_audit_fixes.py before the references are renumbered, so the numbers in
# brackets are still the old ones ([54]-[57] related work, [60], [61] new).
# New numbers are read from results/audit_*.csv and results/gem5_50mhz.txt.
from collections import defaultdict


def par(start_):
    hit = [p for p in d.paragraphs if p.text.startswith(start_)]
    assert len(hit) == 1, (start_, len(hit))
    return hit[0]


def add_after(p, text, src=None):
    e_ = copy.deepcopy((src or p)._p)
    p._p.addnext(e_)
    put(Paragraph(e_, d), text)
    return Paragraph(e_, d)


rows_of = lambda f: list(csv.DictReader(open(R + f)))
RNG = {(r["split"], r["dmax_cm"], r["gap_min_ms"], r["design"]): r for r in rows_of("audit_range.csv")}
WIN = {(r["split"], r["last_appear_s"], r["watch_s"]): r for r in rows_of("audit_window.csv")}
STP = defaultdict(int)
for r_ in rows_of("audit_stopq.csv"):
    STP["design" if int(r_["seed"]) <= 100 else "heldout", r_["stream"], int(r_["gap_min_ms"]), int(r_["load"]), r_["policy"], int(r_["stop_class"])] += int(r_["conflict"])
GAP = defaultdict(list)
for r_ in rows_of("audit_gap.csv"):
    if int(r_["seed"]) <= 100 and r_["stream"] == "LONG_RAW":
        GAP[int(r_["gap_min_ms"]), int(r_["load"]), r_["policy"]].append((int(r_["crit_miss"]), int(r_["crit_n"]), float(r_["rho"])))
miss = lambda g, l, p: sum(a / b for a, b, _ in GAP[g, l, p]) / 100
g3 = lambda g, l, p: f"{miss(g, l, p):.3f}"
EQ_ = rows_of("audit_equipped.csv")
eqp = lambda des, share: (lambda a, b: a + (b - a) * (1 - share))(*[sum(int(r[c]) for r in EQ_ if (int(r["seed"]) <= 100) == des) for c in ("full_all_stop", "full_none_stop")])
one = lambda x: f"{x:.0f}" if x == int(x) else f"{x:.1f}"
cf = lambda sp, dm, g, k, c="conflict": int(RNG[sp, str(dm), str(g), k][c])
full250, full250h = cf("design", 250, 0, "FULL"), cf("heldout", 250, 0, "FULL")
assert (cf("design", 150, 0, "FULL"), cf("heldout", 150, 0, "FULL")) == (D["full"]["k"], H["full"]["k"])
assert eqp(True, 1) == D["full"]["k"] and eqp(True, 0) == D["once"]["k"] and eqp(False, 0) == H["once"]["k"]
six = ("FIFO", "SAFETY-AWARE", "ZONE-FIFO", "EDF", "P-ZONE-FIFO", "DROP-EXPIRED")
assert all(miss(60, l, p) == 0 for l in (100, 200, 300, 400) for p in six)
assert all(miss(24, l, p) == 0 for l in (100, 200) for p in six) and all(miss(24, 300, p) < 0.0005 for p in six)
low = sum(cf("design", 250, 0, k_, "detected") for k_ in ("FULL",))

mix250 = lambda sp, share: cf(sp, 250, 0, 'FULL') + (cf(sp, 250, 0, 'CHECK-ONCE') - cf(sp, 250, 0, 'FULL')) * (1 - share)
CMB = {r['split']: r for r in rows_of('audit_combined.csv')}       # direct count, verify_combined.py
assert all((int(CMB[s_]['all_obey']), int(CMB[s_]['none_obeys'])) == (mix250(s_, 1), mix250(s_, 0)) for s_ in CMB) and len(CMB) == 2

# ---- Abstract ---------------------------------------------------------------
put(par("ABSTRACT:"), (
    "ABSTRACT: Children are most at risk around a school bus when boarding, alighting or crossing. We simulate a bus-mounted controller that detects a person at the door, gives GO only when "
    "no vehicle can arrive during the crossing, keeps watching, and broadcasts a STOP alert if one appears. The sensors detect a person, not specifically a child. "
    f"In 2,400 simulated crossings with a person within 150 cm and vehicles that stop only for the STOP message, conflicts fall from {pc(D['none']['pct'])} without assistance to {pc(D['once']['pct'])} with a single check and "
    f"{pc(D['full']['pct'])} with continuous monitoring ({pc(H['none']['pct'])}, {pc(H['once']['pct'])} and {pc(H['full']['pct'])} on held-out seeds). This assumes that every vehicle obeys. "
    f"With people up to 250 cm away, half are not detected and {full250 / 24:.1f}% of crossings end in conflict ({full250h / 24:.1f}% held-out), or {mix250('design', .5) / 24:.1f}% if only half the vehicles obey. Of the STOP alerts, {100 * D['needless'] / D['aborts']:.0f}% are needless ({100 * H['needless'] / H['aborts']:.0f}% held-out). "
    "In a stress test of the shared alert queue, synthetic frames 4–14 ms apart, faster than low-cost ultrasonic sensors allow, are compressed fourfold (400% load). "
    f"Safety-Aware scheduling leaves {q('SAFETY-AWARE', 400, 'cft')} conflicts, close to the {D['full']['k']} without queueing; Zone-FIFO leaves {q('ZONE-FIFO', 400, 'cft')}, FIFO {q('FIFO', 400, 'cft')}, "
    f"and Drop-Expired {q('DROP-EXPIRED', 400, 'cft')} because it discards STOP alerts. Coalescing repeated alerts within 25 ms gives Zone-FIFO 0.000 misses among dispatched critical alerts. With frames at least 60 ms apart, the queue causes no critical misses. "
    "A dual close-range check raises stationary-child recall from 0.0% to 53.3% (38.8% held-out). On gem5 RISC-V models the alert pipeline takes 3.7–8.3 µs per event at 1 GHz. All results are simulated."))

# ---- Sections 1 and 2: closest systems, contribution ------------------------
fix("that warns both driver and pedestrian within 1.5 m.", "that detects objects up to 1.5 m away, warns the pedestrian within 1 m, and also warns the driver within 0.5 m.")
fix("We found no study among these that combines a GO/STOP crossing decision with the question of whether the STOP alert still leaves the bus in time when many alerts are queued.",
    "Two systems in use or on trial are closer to ours. The Predictive Stop Arm [60] uses radar to predict whether an oncoming vehicle will pass the stopped bus and warns the bus driver and the students. In a 2021 deployment in Georgia, USA, "
    "a school bus sent C-V2X messages to equipped vehicles when its stop arm was extended [61]. The descriptions we read do not say whether the road is checked again while a student is crossing, or how the alert is queued on the bus. "
    "We therefore do not claim the radar warning or the V2V message as new; we study the repeated check during the crossing and the effect of the queue policy on a STOP alert that is sent only once.")
fix("A crossing-assist stage that gives GO only when the road is clear and sends a STOP alert to vehicles if one appears during the crossing,",
    "A crossing-assist stage that gives GO only when the road is clear, checks the road again during the crossing and sends a STOP alert if a vehicle appears,")
t1b = Table(B[27], d)
i60 = next(i for i, r in enumerate(t1b.rows) if r.cells[0].text == "[56]")
add_row(t1b, i60, i60, ["[60], [61]", "Radar stop-arm warning; C-V2X stop-arm message", "Recheck during crossing and alert queue not described"])
fix("National Highway Traffic Safety Administration (NHTSA), “School Bus Safety,” U.S. Dept. of Transportation, Washington, DC, USA. Accessed: Dec. 2, 2026. [Online]. Available: https://www.nhtsa.gov/road-safety/school-bus-safety",
    "National Highway Traffic Safety Administration (NHTSA), “The bus is your best bet,” Safety in Numbers newsletter, U.S. Dept. of Transportation, Washington, DC, USA, Aug. 2014. Accessed: Dec. 25, 2026. [Online]. Available: https://www.nhtsa.gov/sites/nhtsa.gov/files/s1n_school_bus_issue-august.pdf")
last_ref = par("[59] ")
r60 = add_after(last_ref, "[60] Safe Fleet, “The Predictive Stop Arm,” product page. Accessed: Dec. 25, 2026. [Online]. Available: https://www.safefleet.net/products/predictive-stop-arm/")
add_after(r60, "[61] N. Schlosser, “Blue Bird, Georgia district complete V2X deployment with Audi,” School Bus Fleet, May 20, 2021. Accessed: Dec. 25, 2026. [Online]. Available: https://www.schoolbusfleet.com/10143944/blue-bird-georgia-district-complete-v2x-deployment-with-audi")

fix("defines a 10-ft (≈300 cm) danger perimeter where small pedestrians frequently fall outside direct driver sightlines [2]", "defines a 10-ft (≈300 cm) danger zone in front of, behind and on each side of the bus [2]")

# ---- Sections 3 and 4 -------------------------------------------------------
fix("this is our reporting floor, not an exact p-value.", "this is our reporting floor, not an exact p-value. Because simulated seeds can be added freely, p-values here mainly reflect the number of runs; effect sizes and intervals matter more.")
fix("initialized with 8 warm-up steps.", "initialized with 8 warm-up steps. These intervals are a synthetic stress input, not a real sampling rate: the HC-SR04 datasheet suggests a cycle of more than 60 ms [6], and an approaching child moves 25–50 cm per frame, "
    "which at 4–9 ms is far faster than any person. The overload and coalescing results describe this arrival process only; Section 5.3 also tests slower frames.")
fix("Otherwise it starts at 50 and rises as the distance falls.", "Otherwise it starts at 50 and rises as the distance u (cm) falls, s_US = 50 + ⌊50(350 − u)/345⌋, at most 100.")
fix("Otherwise it starts at 60 and rises to 100.", "Otherwise it is s_PR = 60 + ⌊40(150 − p)/147⌋ for a distance p.")
fix("The motion score is zero up to 20 and then rises to 100.", "The motion score is zero up to a level m of 20 and then s_MO = ⌊100(m − 20)/80⌋.")
fix("There is no upper clamp, so the bound keeps growing with speed.", "There is no upper clamp, so the bound keeps growing with speed. The risk score of a detected person at fused distance D is ⌊60(400 − D)/400⌋ + ⌊confidence/5⌋ + 10 (door open) + ⌊min(speed, 20)/2⌋, "
    "clamped to the band of its zone (Table 5); without a detection it is ⌊confidence/4⌋, at most 34.")
fix("(2) Fixed (sensor source);", "(2) Fixed (by the sensor with the highest score, in the order proximity, ultrasonic, motion, then events with all scores below 20);")
fix("and LONG_LATEST25 (latest frame of each bounded window).", "and LONG_LATEST25 (latest frame of each bounded window). Only WARNING and CRITICAL frames are coalesced; every SAFE frame stays in the queue.")
G50 = open(R + "gem5_50mhz.txt").read()
g50 = [int(x) for x in re.findall(r"SINGLE_SAFETY-AWARE\s+(\d+)", G50)]          # MinorCPU, TimingSimpleCPU
w50 = [float(x) for x in re.findall(r"SingleEventFull.*max=\s*([\d.]+)$", G50, re.M)]
assert len(g50) == len(w50) == 2 and g50[0] < 146712 and g50[1] < 333285
fix("is only a rough estimate, not cycle-accurate MCU execution.", f"is only a rough estimate, not cycle-accurate MCU execution. Running the same model directly at 50 MHz gives {g50[0]:,} cycles per 40 events on MinorCPU and {g50[1]:,} on TimingSimpleCPU, "
    f"{100 * (1 - g50[0] / 146712):.0f}% and {100 * (1 - g50[1] / 333285):.0f}% fewer than at 1 GHz because DRAM costs fewer cycles at a low clock, so the scaled values are slightly pessimistic for means and clearly so for maxima (Section 5.4).")

# ---- Sections 5.1, 5.3 and 5.4 ----------------------------------------------
fix("but its FPR is 0.471 (0.491 on design).", "but its FPR is 0.471 (0.491 on design). We keep Weighted+both_close for the scheduling and crossing tests because its FPR is about a third of that (0.150 on design), which means far fewer false alerts in the queue; "
    "the price is lower standing recall (0.533 vs. 0.980).")
fix("The zero-miss coalescing result holds up to a coalesced load index of about 1.4–1.5, not unconditionally.", "The zero-miss coalescing result holds at a coalesced load index of 1.42 and fails at 1.85; values in between were not tested.")
sv = par("Service-time sensitivity.")
rho4 = lambda g: f"{sum(x[2] for x in GAP[g, 400, 'FIFO']) / 100:.2f}"
add_after(sv, ("Frame-interval sensitivity. The 4–14 ms frame intervals are shorter than an HC-SR04 allows, so we repeated LONG_RAW for six policies with a minimum interval of 24 ms and 60 ms before load scaling. "
    f"With 24 ms, critical misses stay at 0.000 up to 300% load; at 400% (ρ = {rho4(24)}) they are {g3(24, 400, 'FIFO')} for FIFO, {g3(24, 400, 'EDF')} for EDF, {g3(24, 400, 'SAFETY-AWARE')} for Safety-Aware, {g3(24, 400, 'ZONE-FIFO')} for Zone-FIFO, {g3(24, 400, 'P-ZONE-FIFO')} for P-Zone and {g3(24, 400, 'DROP-EXPIRED')} for Drop-Expired. "
    f"With 60 ms there are no critical misses at any tested load (100%–400%), because ρ is only {rho4(60)} even at 400%. The test stretches time only: an approaching child still moves 25–50 cm per frame, which at 60 ms means about 4–8 m/s, running speed or faster. One bus with such sensors would therefore not be overloaded, and the differences between policies matter only when alerts arrive much faster."))
fix("(max observed 585.2 µs scaled).", f"(max observed 585.2 µs scaled). Because input and scheduling cost are averaged, these maxima, and the peak utilization of 0.48 in Section 4.5 that uses them, may be too low for a single worst event. In direct 50 MHz runs, with the same 1.5× factor, the largest values are {w50[0]:.1f} and {w50[1]:.1f} µs, so the scaled maxima are {100 * (483.24 / w50[0] - 1):.0f}% and {100 * (585.21 / w50[1] - 1):.0f}% higher.")

# ---- Section 5.5 ------------------------------------------------------------
fix("and leaves the bus as the V2V STOP message.", "and leaves the bus as the V2V STOP message. The 40 ms deadline covers the time on the bus only; the 100 ms V2V delay added below stands for the radio link and the receiving vehicle. "
    "The 9 ms budget is the general one of Table 7, so for a stopped bus its brake share is an extra allowance.")
fix("The vehicle appears at 3.63 s and STOP is decided at 3.68 s, when", "The vehicle appears at 3.63 s. The radar ticks at 3.64 s and 3.68 s show a threat, while the reading at 3.66 s is one of the 5% that are missed, so STOP is decided at 3.68 s, when")
fix("TABLE 24. Assumed parameters of the crossing simulation", "TABLE 24. Assumed parameters of the crossing simulation (values are drawn uniformly from the given ranges; noise is triangular)")
fix("(worst case: vehicles never stop on their own)", "(person detected within 150 cm; vehicles never stop on their own but all obey the STOP message)")
fix("STOP alert under load. We then added the STOP alerts to the 1,000-event streams of Section 5.3, at random times,", "STOP alert under load. We then added the STOP alerts to the 1,000-event streams of Section 5.3, at random times,")
fix("at random times, and served them with six of the policies (Table 26, Fig. 17c).", "at random times, and served them with six of the policies (Table 26, Fig. 17c). These streams also contain scenes with a moving bus, so they are a synthetic background load, not a recording at a bus stop.")
w10, w10b = WIN["design", "10", "8"], WIN["design", "10", "10"]
assert w10["full"] == w10b["full"] and all(int(r["full_no_alert"]) == 0 for r in WIN.values())
Z = lambda sp, g, p, top: STP[sp, "LONG_RAW", g, 400, p, top]
assert Z("design", 0, "ZONE-FIFO", 0) == 91 and Z("design", 0, "DROP-EXPIRED", 0) == 97
assert all(Z(sp, 60, p, 0) == n for sp, n in (("design", 49), ("heldout", 56)) for p in six)
none_i = D["none"]["k"]
stop_p = par("STOP alert under load.")
add_after(stop_p, (
    f"Weaker assumptions (Table 27). The 2.0% holds only if the person is detected and every vehicle obeys. A standing child can be 50–250 cm away (Table 4), but the sensors confirm only {cf('design', 250, 0, 'FULL', 'detected'):,} of 2,400 people over that range. "
    f"If the others cross without help, {full250} conflicts ({full250 / 24:.1f}%) remain with the full design, against {cf('design', 250, 0, 'NO-ASSIST')} without assistance. The STOP message helps only vehicles that receive and obey it: "
    f"if half of them do, {eqp(True, .5) / 24:.1f}% of crossings end in conflict, and if none does, the {pc(D['once']['pct'])} of the single check. Both can happen together: with people at 50–250 cm and half of the vehicles obeying, the rate is {mix250('design', .5) / 24:.1f}% ({mix250('heldout', .5) / 24:.1f}% held-out). "
    f"With 60 ms frames {cf('design', 150, 60, 'FULL')} conflicts remain. The person is then confirmed about {(float(CMB['design']['start_ms_60']) - float(CMB['design']['start_ms_4_9'])) / 1000:.2f} s later, which shifts the crossing, so the count without assistance also changes ({none_i} to {cf('design', 150, 60, 'NO-ASSIST')}). "
    f"If hidden vehicles appear up to 10 s after the start, {w10['full']} conflicts remain. This is not a better result: without assistance, {100 * int(CMB['design']['after_crossing_1_10s']) / int(CMB['design']['hidden']):.0f}% instead of {100 * int(CMB['design']['after_crossing_1_5s']) / int(CMB['design']['hidden']):.0f}% of the hidden vehicles then arrive after the crossing, and the count falls from {none_i} to {w10['noassist']}. Monitoring ends 8 s after GO, although a person at 0.6 m/s needs 10 s; T_left is zero after 6 s. Watching for 10 s removes none of these conflicts and raises needless alerts from {w10['needless']} to {w10b['needless']}. "
    f"Finally, if STOP alerts get their own class above CRITICAL, Zone-FIFO and Drop-Expired each leave {Z('design', 0, 'ZONE-FIFO', 1)} conflicts at 400% load, as few as Safety-Aware. "
    f"With frames at least 60 ms apart all six policies equal the result without queueing."))
fix("which agrees for all 4,800 crossings,", "which agrees for all 4,800 crossings (a repeat calculation, not an independent review),")

assert Z('design', 0, 'ZONE-FIFO', 1) == Z('design', 0, 'DROP-EXPIRED', 1) == Z('design', 0, 'SAFETY-AWARE', 0)

cap26 = par("TABLE 26.")
t26 = cap26._p.getnext()
assert t26.tag.endswith("}tbl")
src27 = Table(par("TABLE 25.")._p.getnext(), d)
cap27 = copy.deepcopy(cap26._p)
t26.addnext(cap27)
put(Paragraph(cap27, d), "TABLE 27. Conflicts in 2,400 crossings when one or two assumptions are changed (design seeds; last column held-out seeds)")
x27 = copy.deepcopy(src27._tbl)
cap27.addnext(x27)
T27 = Table(x27, d)
none_, once_, full_ = str(D["none"]["k"]), str(D["once"]["k"]), str(D["full"]["k"])
W10h = WIN["heldout", "10", "8"]
rg = lambda dm, g: [str(cf("design", dm, g, k_)) for k_ in ("NO-ASSIST", "CHECK-ONCE", "FULL")] + [str(cf("heldout", dm, g, "FULL"))]
data27 = [["Changed assumption", "Setting", "No assistance", "Single check", "Full design", "Held-out full design"],
          ["Base case", "Table 24, no queueing", none_, once_, full_, str(H["full"]["k"])],
          ["Position of the person", f"50–250 cm; {low:,} of 2,400 detected"] + rg(250, 0),
          ["Sensor frame interval", "at least 60 ms"] + rg(150, 60)]
data27 += [["Vehicles that obey STOP*", f"{s_}%", none_, once_, one(eqp(True, s_ / 100)), one(eqp(False, s_ / 100))] for s_ in (75, 50, 25, 10, 0)]
data27 += [["50–250 cm and vehicles that obey STOP*", f"{s_}%"] + rg(250, 0)[:2] + [one(mix250("design", s_ / 100)), one(mix250("heldout", s_ / 100))] for s_ in (50, 25, 0)]
data27 += [["Hidden vehicle appears", "after 1–10 s", w10["noassist"], w10["once"], w10["full"], W10h["full"]]]
data27 += [[f"Raw queue at 400%, {n_}", "STOP in its own top class", "–", "–", str(Z("design", 0, p_, 1)), str(Z("heldout", 0, p_, 1))] for n_, p_ in (("Zone-FIFO", "ZONE-FIFO"), ("Drop-Expired", "DROP-EXPIRED"))]
data27 += [["Raw queue at 400%, FIFO", f"frames at least {g} ms apart", "–", "–", str(Z("design", g, "FIFO", 0)), str(Z("heldout", g, "FIFO", 0))] for g in (24, 60)]
while len(T27.rows) < len(data27):
    x27.append(copy.deepcopy(T27.rows[-1]._tr))
while len(T27.rows) > len(data27):
    x27.remove(T27.rows[-1]._tr)
for tr_, vals_ in zip(T27.rows, data27):
    for c_, v_ in zip(tr_.cells, vals_):
        cell(c_, v_)
note = add_after(cap26, "* Expected value: each vehicle obeys with this probability.")
x27.addnext(note._p)
for r_ in note.runs:
    r_.bold = None
note.paragraph_format.keep_with_next = None

from docx.oxml.ns import qn as qn_
for t_ in (src27._tbl, t26, x27):                     # tables may stand on different pages
    print("keepNext in table rows:", sum(1 for _ in t_.iter(qn_("w:keepNext"))))
    for k_ in list(Table(t_, d).rows[-1]._tr.iter(qn_("w:keepNext"))):
        k_.getparent().remove(k_)

# ---- Sections 5.6 and 6, disclosure -----------------------------------------
fix("A practical controller should therefore mark STOP alerts as non-droppable.", "A practical controller should therefore put STOP alerts in their own top class, which brings Zone-FIFO and Drop-Expired to the Safety-Aware result (Table 27).")
fix("In a worst-case simulation it cut conflicts", "In simulation, with the person detected within 150 cm and every vehicle obeying the STOP message, it cut conflicts")
fix("the STOP alert stayed on time only when it was served first.", f"the STOP alert stayed on time only when it was served first. With people up to 250 cm away, half are not detected and {full250 / 24:.1f}% of crossings ({full250h / 24:.1f}% held-out) still end in conflict, or {mix250('design', .5) / 24:.1f}% if only half the vehicles obey.")
fix("(1) sensor frames and noise are synthetically generated alongside hand-tuned rules, so they do not establish real-world street accuracy;",
    "(1) sensor frames and noise are synthetically generated alongside hand-tuned rules, so they do not establish real-world street accuracy, the held-out seeds come from the same generator, and frames arrive 4–14 ms apart, so the overload results are a stress test (with frames at least 60 ms apart there is no overload);")
fix("which most vehicles today cannot; and", f"which most vehicles today cannot, and obeys them (without this, {pc(D['once']['pct'])} instead of {pc(D['full']['pct'])} conflicts); and")
fix("For the crossing-assist extension (Section 5.5), an AI", "For the crossing-assist extension (Section 5.5) and the frame-interval and 50 MHz runs (Sections 4.5, 5.3 and 5.4), an AI")
