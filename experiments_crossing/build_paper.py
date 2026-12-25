"""Builds the crossing-assist version of the paper from the v1.6 DOCX.
usage: python build_paper.py <repo root> <out.docx>
All new result numbers are read from the result files, not typed in."""
import copy, csv, json, sys
import docx
from docx.shared import Inches
from docx.table import Table
from docx.text.paragraph import Paragraph

root, out = sys.argv[1], sys.argv[2]
R = root + "/experiments_crossing/results/"
S = json.load(open(R + "crossing_summary.json"))
Q = {(r["split"], r["stream"], r["policy"], int(r["load"])): r
     for r in csv.DictReader(open(R + "scheduler_summary.csv"))}
D, H = S["design"], S["holdout"]
sw = lambda f, v, d="FULL": next(r for r in S["sweep"][f] if r["value"] == v and r["design"] == d)
q = lambda p, l, c, st="LONG_RAW", sp="design": Q[(sp, st, p, l)][c]
m3 = lambda p, l, st="LONG_RAW": f"{float(q(p, l, 'miss_ratio', st)):.3f}"
pc = lambda x: f"{x:.1f}%"

d = docx.Document(root + "/paper/School_Bus_Alert_Scheduling_Paper.docx")
B = list(d.element.body.iterchildren())
P = lambda n: Paragraph(B[n], d)


def put(p, text):
    p.runs[0].text = text
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)


def sub(n, a, b):
    t = P(n).text
    assert t.count(a) == 1, (n, a, t.count(a))
    put(P(n), t.replace(a, b))


# ---- renumber the last two references (new ones are cited earlier) ----------
def renum(p):
    for r in p.runs:
        for a, b in (("[55]", "[59]"), ("[54]", "[58]")):
            if a in r.text:
                r.text = r.text.replace(a, b)


for p in d.paragraphs:
    renum(p)
refs = [p for p in d.paragraphs if p.text.startswith("[58] S. Holm")]
assert len(refs) == 1
NEW = [
    "[54] S. A. Johnston, E. N. Mazzae, and W. R. Garrott, “An evaluation of electronic pedestrian detection systems for school buses,” SAE Technical Paper 960518, 1996, doi: 10.4271/960518.",
    "[55] National Highway Traffic Safety Administration, “Examination of three districts implementing stop-arm camera programs to enforce laws against illegal passing of stopped school buses,” Traffic Tech, U.S. Dept. of Transportation, Apr. 2021, doi: 10.21949/1526003.",
    "[56] C. Zhang et al., “Implementation of a V2P-based VRU warning system with C-V2X technology,” IEEE Access, vol. 11, pp. 69903–69915, 2023, doi: 10.1109/ACCESS.2023.3293122.",
    "[57] V. S. Reddy, C. U. Reddy, H. Sunkesula, Sudhanva M. S., and S. Hanasoge, “Safe Perimeter: An embedded real-time blind-spot detection and pedestrian warning system for school buses,” Research Square preprint, Jul. 2026, doi: 10.21203/rs.3.rs-10266765/v1.",
]
for t in NEW:
    e = copy.deepcopy(refs[0]._p)
    refs[0]._p.addprevious(e)
    put(Paragraph(e, d), t)

# ---- front matter -----------------------------------------------------------
TITLE = "A Simulated School-Bus Crossing Assistant with Vehicle STOP Alerts on RISC-V and gem5"
put(P(0), TITLE.replace(" with ", "\nwith "))          # line break only for a balanced title
d.core_properties.title = TITLE
put(P(5), (
    "ABSTRACT: Children are most at risk around a school bus while boarding, alighting or crossing the road. We simulate a bus-mounted "
    "controller that detects a person at the door, gives a GO signal only when no approaching vehicle can arrive during the crossing, "
    "keeps watching, and broadcasts a STOP alert to vehicles if one appears. The low-cost sensors detect a person, not specifically a child. "
    f"In 2,400 simulated crossings with vehicles that never stop on their own, conflicts fall from {pc(D['none']['pct'])} without assistance to {pc(D['once']['pct'])} "
    f"with a single check and {pc(D['full']['pct'])} with continuous monitoring ({pc(H['none']['pct'])}, {pc(H['once']['pct'])} and {pc(H['full']['pct'])} on held-out seeds), "
    f"but {100 * D['needless'] / D['aborts']:.0f}% of STOP alerts prove needless. The STOP alert shares one queue with all other alerts, so we compare scheduling "
    f"policies at 50%–400% load. At 400% without coalescing, Safety-Aware scheduling leaves {q('SAFETY-AWARE', 400, 'cft')} conflicts, close to the {D['full']['k']} without queueing; Zone-FIFO leaves {q('ZONE-FIFO', 400, 'cft')}, "
    f"FIFO {q('FIFO', 400, 'cft')}, and Drop-Expired, which has the lowest critical miss ratio of the 14 policies for repeated alerts (0.481), leaves {q('DROP-EXPIRED', 400, 'cft')} because it discards STOP alerts. "
    "Coalescing repeated alerts within 25 ms gives Zone-FIFO 0.000 misses among dispatched critical alerts at every load with the assumed service times. For detection, a dual close-range check raises "
    "stationary-child recall from 0.0% to 53.3% (38.8% held-out). On gem5 RISC-V models the alert pipeline takes 3.7–8.3 µs per event at 1 GHz and the crossing "
    f"stage {S['gem5_minor']['cyc_per_tick']:.0f}–{S['gem5_timing']['cyc_per_tick']:.0f} cycles per radar tick. All results are from simulation; no road or hardware tests were made."))
put(P(6), "Keywords: school bus safety; crossing assistance; vehicle-to-vehicle alert; multi-sensor fusion; deadline scheduling; overload; RISC-V; gem5")

e = copy.deepcopy(B[10]); B[10].addnext(e)
put(Paragraph(e, d), (
    "This paper studies one situation: a bus has stopped, the door is open, and a child has to cross the road. The controller (i) detects a person "
    "waiting at the door, (ii) checks the road and shows GO only if no approaching vehicle can arrive before the crossing is finished, (iii) keeps "
    "checking while the person crosses, and (iv) if a vehicle appears, changes the signal to STOP and broadcasts a STOP alert to nearby vehicles. "
    "Ultrasonic, proximity and motion sensors cannot tell a child from an adult; “child” below is the label of the simulated scene, and in practice "
    "it rests on the context of a stopped school bus."))
sub(13, "we implement a five-stage C controller and evaluate how detection rules, queue policies under overload, and 25 ms coalescing interact",
    "we implement a five-stage C controller plus a crossing-assist stage and evaluate how detection rules, the GO/STOP decision, queue policies under overload, and 25 ms coalescing interact")
e = copy.deepcopy(B[22]); B[21].addprevious(e)
put(Paragraph(e, d), (
    "Pedestrian detection for school buses is not new. Johnston et al. [54] evaluated electronic detection systems for school buses in 1996, and a recent "
    "preprint [57] reports an Arduino prototype with ultrasonic sensors that warns both driver and pedestrian within 1.5 m. Stop-arm camera programs [55] address "
    "vehicles that illegally pass a stopped bus, but they record the violation rather than warn the child. Zhang et al. [56] warn drivers and pedestrians over C-V2X using "
    "time to collision. We found no study among these that combines a GO/STOP crossing decision with the question of whether the STOP alert still leaves the bus in time when many alerts are queued."))
e = copy.deepcopy(B[31]); B[31].addprevious(e)
put(Paragraph(e, d), (
    "A crossing-assist stage that gives GO only when the road is clear and sends a STOP alert to vehicles if one appears during the crossing, tested on 2,400 design and 2,400 "
    "held-out crossings against no assistance and a single check, and served through the same alert queue at 50%–400% load;"))
sub(36, "gem5 compute profile, and scheduling insights", "gem5 compute profile, crossing assistance, and scheduling insights")
sub(47, "all results are in Section 5.", "all results are in Section 5. The crossing-assist stage is described together with its results in Section 5.5.")
sub(97, "and engineering trade-offs (Section 5.5)", "the crossing-assist stage (Section 5.5), and engineering trade-offs (Section 5.6)")


def cell(c, text):
    p = c.paragraphs[0]
    if p.runs:
        put(p, text)
    else:
        p.add_run(text)
    for x in c.paragraphs[1:]:
        x._p.getparent().remove(x._p)


def add_row(tbl, src, before, vals):
    tr = copy.deepcopy(tbl.rows[src]._tr)
    tbl.rows[before]._tr.addprevious(tr)
    row = next(r for r in tbl.rows if r._tr is tr)
    for c, v in zip(row.cells, vals):
        cell(c, v)


t1 = Table(B[27], d)
last = len(t1.rows) - 1
add_row(t1, last - 1, last, ["[54], [57]", "School-bus pedestrian detection", "Proximity warning; no GO/STOP or alert-queue study"])
last += 1
add_row(t1, last - 1, last, ["[56]", "C-V2X vehicle-to-pedestrian warning", "Needs a pedestrian device; no bus-side alert queue"])
cell(t1.rows[-1].cells[1], "GO/STOP stage, 5 fusion rules, 14 queues, gem5")
t2 = Table(B[43], d)
tr = copy.deepcopy(t2.rows[-1]._tr); t2.rows[-1]._tr.addnext(tr)
for c, v in zip(t2.rows[-1].cells, ["Crossing assist (Section 5.5)", "24 crossings per seed; design seeds 1–100 and held-out seeds 101–200; 3 designs; 6 policies × 13 loads"]):
    cell(c, v)

# Fig. 1 block moves down so that page 1 is filled with text
for n in (14, 15, 16, 17):
    B[25].addprevious(B[n])
put(P(16), "Fig. 1. Structure of the crossing-assistance controller. The crossing-assist stage uses the fusion result and a simulated vehicle radar and sends its STOP alert through the same scheduler (states in Fig. 16).")


def swap_picture(n, name, scale=1.0):
    """Replaces the picture in body element n, with the new picture's aspect ratio."""
    from docx.oxml.ns import qn
    rid, img = d.part.get_or_add_image(root + "/figures/" + name)
    blip, = B[n].iter(qn("a:blip"))
    blip.set(qn("r:embed"), rid)
    exts = [x for x in B[n].iter() if x.tag in (qn("wp:extent"), qn("a:ext")) and x.get("cx")]
    assert len(exts) == 2
    for x in exts:
        x.set("cx", str(round(int(x.get("cx")) * scale)))
        x.set("cy", str(round(int(x.get("cx")) * img.px_height / img.px_width)))


swap_picture(15, "fig_system_arch_crossing.png", 0.86)
swap_picture(39, "fig_method_flow_crossing.png")

# ---- Section 5.5 ------------------------------------------------------------
anchor = B[199]
HEAD, BODY, CAPT, EQ = B[179], B[180], B[181], B[64]


def para(src, text):
    x = copy.deepcopy(src)
    anchor.addprevious(x)
    p = Paragraph(x, d)
    put(p, text)
    return p


def picture(src, path, width):
    x = copy.deepcopy(src)
    anchor.addprevious(x)
    p = Paragraph(x, d)
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    p.add_run().add_picture(path, width=Inches(width))
    return p


def table(src, rows):
    x = copy.deepcopy(src)
    anchor.addprevious(x)
    t = Table(x, d)
    while len(t.rows) > len(rows):
        t._tbl.remove(t.rows[-1]._tr)
    while len(t.rows) < len(rows):
        t._tbl.append(copy.deepcopy(t.rows[-1]._tr))
    for tr_, vals in zip(t.rows, rows):
        assert len(tr_.cells) == len(vals), (len(tr_.cells), vals)
        for c, v in zip(tr_.cells, vals):
            cell(c, v)


para(HEAD, "5.5. Crossing Assistance: GO/STOP Signal and Vehicle Alert")
para(BODY, (
    "Design. The stage starts when the fusion of Section 4.3 has reported a person at the door in three consecutive frames (Fig. 16). A vehicle radar is read every 20 ms and gives "
    "the distance and closing speed of an approaching vehicle. The vehicle is a threat if its time to arrival (TTA) is shorter than the crossing time that is left plus a margin:"))
para(EQ, "TTA = distance / closing speed;  threat if TTA < T_left + T_margin   (3)")
para(BODY, (
    "T_left is the design crossing time (6 m at 1.0 m/s = 6 s) before GO and the remaining part of it after GO, and T_margin = 2 s. GO needs five clear radar ticks in a row (80 ms from the first to the fifth). "
    "If a threat track is lost, the gap is not trusted for 500 ms. After GO, two threat ticks change the signal to STOP and create one CRITICAL alert with risk 100, which enters the "
    "queue of Section 4.4 (9 ms service, 40 ms deadline) and leaves the bus as the V2V STOP message."))
para(BODY, (
    "Simulation. Each seed has 24 crossings (Table 24). In 30% of them there is no vehicle, in 40% a vehicle is visible from the start, and in 30% it is hidden, for example behind the bus, and appears "
    "20–70 m away. Vehicles never stop on their own; this is a deliberate worst case, as with a driver who ignores the stop arm [55], so the conflict rates below are not real accident rates. "
    "A conflict is counted when a vehicle reaches the crossing line while the person is still on the road. The vehicle avoids it only if the STOP message arrives while its distance x is at least its "
    "reaction distance plus braking distance:"))
para(EQ, "x(t_msg) ≥ v·t_r + v² / (2a),  t_r = 1.0 s, a = 5 m/s²   (4)")
para(BODY, "Here t_msg is the time of the STOP decision plus 9 ms service, any queueing delay, and 100 ms V2V delay. We compare no assistance, a single check before GO, and the full design.")
# worked example: every value is computed from the logged crossing
W = next({k: int(v) for k, v in r.items()} for r in csv.DictReader(open(R + "episodes.csv")) if r["seed"] == "2" and r["ep"] == "9")
v_, x0_, go_, ab_ = W["v_cms"] / 100, W["d0_cm"] / 100, W["go_full"] / 1000, W["abort_full"] / 1000
msg_ = ab_ + 0.109
left_, need_ = x0_ - v_ * msg_, v_ + v_ * v_ / 10
import re
case3 = open(R + "gem5_crossing_demo.txt").read().split("--- Case 3")[1].split("--- Case 4")[0]
assert "(seed 2, crossing 9)" in case3 and f"{left_:.1f} m left, vehicle needs {need_:.1f} m" in case3
rad_m, rad_s, rad_need = re.search(r"radar: ([\d.]+) m, arrives in ([\d.]+) s < ([\d.]+) s", case3).groups()
assert rad_need == f"{8 - (ab_ - go_):.2f}"
assert W["exp_noassist"] == W["exp_full"] == 1 and W["cft_full"] == 0 and left_ >= need_ and x0_ / v_ < go_ + W["cross_ms"] / 1000
para(BODY, (
    f"Worked example (seed 2, crossing 9). A hidden vehicle drives at {v_:.2f} m/s and is {x0_:.2f} m away at t = 0, so it reaches the crossing at {x0_:.2f} / {v_:.2f} = {x0_ / v_:.2f} s. GO is given at {go_:.2f} s and the "
    f"person walks at {W['child_cms'] / 100:.2f} m/s, so they are across only at {go_:.2f} + 6 / {W['child_cms'] / 100:.2f} = {go_ + W['cross_ms'] / 1000:.2f} s: without an alert this is a conflict. The vehicle appears at {W['emerge_ms'] / 1000:.2f} s and "
    f"STOP is decided at {ab_:.2f} s, when T_left + T_margin = 6 − {ab_ - go_:.2f} + 2 = {8 - (ab_ - go_):.2f} s and the vehicle is only {(x0_ - v_ * ab_) / v_:.2f} s away (the noisy radar reads {rad_m} m and {rad_s} s). The message arrives at {msg_:.2f} s with {left_:.1f} m left. The vehicle needs "
    f"{v_:.2f} + {v_:.2f}² / 10 = {need_:.1f} m, so it stops in time."))
para(CAPT, "TABLE 24. Assumed parameters of the crossing simulation")
table(B[87], [
    ["Parameter", "Value"],
    ["Road width; design walking speed", "6 m; 1.0 m/s (true speed 0.6–1.6 m/s)"],
    ["Vehicle speed; start distance", "20–50 km/h; 30–150 m, or hidden and appearing at 20–70 m after 1–5 s"],
    ["Radar", "150 m range, 20 ms period, 5% missed readings; noise ±(1 m + 2%) and ±1.5 km/h"],
    ["Vehicle response", "100 ms V2V delay, 1.0 s reaction, 5 m/s² braking"],
    ["Person at the door", "50–150 cm from the sensors, standing (Table 4)"],
])
para(B[88], "") if P(88).runs else anchor.addprevious(copy.deepcopy(B[88]))
f2, s0 = sw("margin_ms", 1000), sw("margin_ms", 3000)
para(BODY, (
    f"Results. Table 25 and Fig. 17a show {D['none']['k']} conflicts in 2,400 crossings ({pc(D['none']['pct'])}) without assistance, {D['once']['k']} ({pc(D['once']['pct'])}) with a single check and "
    f"{D['full']['k']} ({pc(D['full']['pct'])}) with the full design. On held-out seeds the counts are {H['none']['k']}, {H['once']['k']} and {H['full']['k']}. Both steps are significant on both seed sets "
    f"(exact McNemar tests, p < 10⁻¹⁵). Checking once is not always harmless: in {D['mcn_none_once'][1]} design crossings the wait itself moved the person into the path of a vehicle. "
    f"All {D['full']['k']} remaining conflicts had a STOP alert that came too late. For {D['floor']} of them even an alert sent at the moment the vehicle became visible would not have left enough "
    f"distance to stop, so detection speed alone could avoid at most {D['full']['k'] - D['floor']} more."))
para(BODY, (
    f"The cost is caution. {D['needless']} of {D['aborts']} STOP alerts ({100 * D['needless'] / D['aborts']:.1f}%) were needless, because the vehicle would have arrived after the crossing. "
    f"The margin controls this trade-off (Fig. 17b): with 1 s, {f2['conflict']} conflicts and {f2['aborts_needless']} needless alerts; with 3 s, {s0['conflict']} and {s0['aborts_needless']}. "
    f"The median wait for GO is {D['wait_ms']['median']:.0f} ms and the mean {D['wait_ms']['mean'] / 1000:.2f} s; {D['wait_ms']['gt1s']} people ({100 * D['wait_ms']['gt1s'] / 2400:.1f}%) wait more than 1 s, "
    f"at most {D['wait_ms']['max'] / 1000:.1f} s. The radar range matters for the first check. A 50 km/h vehicle covers 111 m in 8 s, and in the simulation conflicts after a single check stay at "
    f"{sw('range_m', 120, 'CHECK-ONCE')['conflict']} for ranges of 120 m or more but rise to {sw('range_m', 60, 'CHECK-ONCE')['conflict']} at 60 m and {sw('range_m', 40, 'CHECK-ONCE')['conflict']} at 40 m. "
    f"The result is most sensitive to the driver: with a 0.5 s reaction {sw('tau_v_ms', 500)['conflict']} conflicts remain, with 2.5 s {sw('tau_v_ms', 2500)['conflict']}."))
para(BODY, (
    "STOP alert under load. We then added the STOP alerts to the 1,000-event streams of Section 5.3, at random times, and served them with six of the policies (Table 26, Fig. 17c). "
    f"On the raw stream at 400% load, FIFO leaves {q('FIFO', 400, 'cft')} conflicts, EDF {q('EDF', 400, 'cft')}, Zone-FIFO {q('ZONE-FIFO', 400, 'cft')} and Safety-Aware {q('SAFETY-AWARE', 400, 'cft')}, "
    f"against {D['full']['k']} without queueing. The ranking differs from Section 5.3. Drop-Expired had the lowest critical miss ratio there, but it discards {q('DROP-EXPIRED', 400, 'drop')} of the {D['aborts']} STOP alerts and "
    f"leaves {q('DROP-EXPIRED', 400, 'cft')} conflicts. Dropping a late detection frame costs little because another follows a few milliseconds later; a STOP alert is sent once. Safety-Aware does well because the "
    "STOP alert carries the highest risk score and is served first within the CRITICAL class, not because risk sorting is better in general. Its advantage over each of the other five policies at 400% is "
    "significant on both seed sets (paired Wilcoxon tests over seeds, Holm-adjusted over ten tests, p < 10⁻⁵). With 25 ms coalescing of the background alerts, all six policies stay within one conflict "
    f"of the no-queue result up to 200% load, and at 400% only FIFO ({q('FIFO', 400, 'cft', 'LONG_REFRAC25')}) and EDF ({q('EDF', 400, 'cft', 'LONG_REFRAC25')}) fall behind."))
g1, g2 = S["gem5_timing"], S["gem5_minor"]
para(BODY, (
    f"Compute cost. On gem5, 8,000 radar ticks take {g1['cycles']:,.0f} cycles on TimingSimpleCPU and {g2['cycles']:,.0f} on MinorCPU, or {g1['cyc_per_tick']:.1f} and {g2['cyc_per_tick']:.1f} cycles per tick; the slowest "
    f"single tick took {g1['max']:.0f} and {g2['max']:.0f} cycles. At 50 MHz × 1.5 the mean is {g1['cyc_per_tick'] * 1.5 / 50:.1f} and {g2['cyc_per_tick'] * 1.5 / 50:.1f} µs of a 20 ms period, so the stage adds almost no load. "
    "Radar signal processing is not included."))
para(BODY, (
    "Terminal output. Fig. 18 shows five crossings step by step on gem5: case 3 is the worked example, in case 4 the STOP alert comes too late, and in case 5 it is needless. "
    "Fig. 19 shows the printed results of Tables 25 and 26, the comparison with a separate Python version, which agrees for all 4,800 crossings, and the gem5 cycle profile."))
# guard: statements above that depend on data
for p_ in ("FIFO", "EDF", "ZONE-FIFO", "P-ZONE-FIFO", "DROP-EXPIRED", "SAFETY-AWARE"):
    for l_ in (50, 75, 100, 110, 120, 125, 130, 140, 150, 175, 200):
        assert abs(int(q(p_, l_, "cft", "LONG_REFRAC25")) - D["full"]["k"]) <= 1, (p_, l_)
assert all(abs(int(q("P-ZONE-FIFO", l_, "cft")) - int(q("ZONE-FIFO", l_, "cft"))) <= 1 for l_ in (50, 75, 100, 110, 120, 125, 130, 140, 150, 175, 200, 300, 400))
assert max(S["wilcoxon_400_raw_vs_SA_holm"].values()) < 1e-5
for s_ in (D, H):
    assert s_["mcn_none_once"][2] < 1e-15 and s_["mcn_once_full"][2] < 1e-15
assert all(sw("range_m", v, "CHECK-ONCE")["conflict"] == D["once"]["k"] for v in (120, 150, 200))
assert sw("default", 0)["cft_noabort"] == 0

anchor.addprevious(copy.deepcopy(B[187]))          # end of the two-column part
picture(B[196], root + "/figures/fig_crossing_states.png", 5.6)
para(B[197], "Fig. 16. Crossing-assist stage. TTA is the time to arrival of the vehicle and “need” is T_left + T_margin in Eq. (3).")
para(CAPT, "TABLE 25. Conflicts in 2,400 simulated crossings per seed set (worst case: vehicles never stop on their own)")
half_up = lambda k, n: f"{(20000 * k + n) // (2 * n) / 100:.2f}%"   # exact ties round up, as in Table 22
assert half_up(171, 2400) == "7.13%" and half_up(49, 2400) == "2.04%"
rows = [["Seeds / design", "Conflicts", "Rate", "95% CI (Wilson)", "STOP alerts", "Needless"]]
for nm, s_ in (("Design", D), ("Held-out", H)):
    for k, l in (("none", "no assistance"), ("once", "single check"), ("full", "full design")):
        c = s_[k]
        rows.append([f"{nm}: {l}", str(c["k"]), half_up(c["k"], 2400), f"{c['ci'][0]:.2f}–{c['ci'][1]:.2f}%",
                     str(s_["aborts"]) if k == "full" else "–", str(s_["needless"]) if k == "full" else "–"])
table(B[189], rows)
para(CAPT, f"TABLE 26. STOP alerts in the shared queue. Design seeds unless noted ({D['aborts']} alerts, {D['full']['k']} conflicts without queueing; held-out seeds: {H['aborts']} and {H['full']['k']}). Dropped alerts count as missed")
rows = [["Policy", "Raw 100% miss", "Raw 200% miss", "Raw 400% miss", "Raw 200% conflicts", "Raw 400% conflicts", "Held-out raw 400% conflicts", "Coalesced 400% conflicts"]]
for k, l in (("FIFO", "FIFO"), ("EDF", "EDF"), ("ZONE-FIFO", "Zone-FIFO"), ("P-ZONE-FIFO", "P-Zone"),
             ("DROP-EXPIRED", "Drop-Expired"), ("SAFETY-AWARE", "Safety-Aware")):
    rows.append([l, m3(k, 100), m3(k, 200), m3(k, 400), q(k, 200, "cft"), q(k, 400, "cft"),
                 q(k, 400, "cft", sp="holdout"), q(k, 400, "cft", "LONG_REFRAC25")])
table(B[191], rows)
picture(B[196], root + "/figures/fig_crossing_results.png", 7.0)
para(B[197], ("Fig. 17. Crossing-assist results. (a) Conflict rate of the three designs with 95% Wilson intervals; (b) conflicts and needless STOP alerts against the time margin "
              "(dotted line: 2 s used); (c) conflicts when the STOP alert shares the raw LONG_RAW queue (dotted line: 49 without queueing; axis starts at 40). P-Zone is not drawn; it stays within one conflict of Zone-FIFO at every load."))
anchor.addprevious(copy.deepcopy(B[198]))          # end of the one-column part

# ---- discussion, conclusions, limitations, disclosure -----------------------
put(P(199), "5.6. Discussion")
put(P(200), "The results support five conclusions.")
e = copy.deepcopy(B[201]); B[201].addprevious(e)
put(Paragraph(e, d), (
    f"Continuous monitoring is needed in addition to the first check: it removes {D['once']['k'] - D['full']['k']} of the {D['once']['k']} conflicts that remain after a single check. It also changes which scheduler is "
    "preferable. Deadline shedding suits repeated detection alerts, but a one-time STOP alert must not be dropped and should be served first. A practical controller should therefore mark STOP alerts as non-droppable."))
# ---- terminal screenshots, whole and at one common scale, on top of the page after Fig. 17
anchor = B[202]
anchor.addprevious(copy.deepcopy(B[187]))          # end of the two-column part


def shot(name):
    from PIL import Image
    from docx.shared import Pt
    path = f"{root}/evidence/{name}.png"
    p = picture(B[196], path, 6.7 * Image.open(path).width / 1223)
    p.alignment = 0
    p.paragraph_format.space_after = Pt(5)


shot("ca_1_demo")
cap18 = para(B[197], "Fig. 18. Terminal output of five simulated crossings, RISC-V binary on gem5 (TimingSimpleCPU). Case 3 is the worked example.")
cap18.paragraph_format.space_after = 76200          # 6 pt
for s_ in ("ca_2_results", "ca_3_verify", "ca_4_gem5"):
    shot(s_)
para(B[197], ("Fig. 19. Terminal output, from top to bottom: (a) results of the crossing simulation (Tables 25 and 26); (b) comparison with the separate Python version (the program calls a crossing an “episode”); "
              "(c) gem5 cycle profile of the crossing-assist stage on both CPU models."))
anchor.addprevious(copy.deepcopy(B[198]))          # end of the one-column part

t = P(206).text
put(P(206), ("We presented a school-bus crossing-assist controller that detects a person at the door, signals GO or STOP, and alerts vehicles. In a worst-case simulation it cut conflicts from "
             f"{pc(D['none']['pct'])} to {pc(D['full']['pct'])} of crossings ({pc(H['none']['pct'])} to {pc(H['full']['pct'])} on held-out seeds), at the price of many needless STOP alerts, and under overload without coalescing the STOP alert stayed on time only when it was served first. "
             + t.replace("We presented a five-stage C school-bus pedestrian protection controller and evaluated it", "The underlying five-stage C controller was evaluated")))
sub(207, "Seven boundaries define", "Nine boundaries define")
sub(207, "; and (7) 25 ms coalescing", "; (7) 25 ms coalescing")
t = P(207).text
assert t.endswith("risk-escalation override.")
put(P(207), t[:-1] + ("; (8) the crossing model uses one vehicle, one person, constant speeds, a simple radar and assumed reaction and V2V delays, and it assumes every vehicle can receive V2V messages, which most vehicles today cannot; and "
    "(9) the sensors do not identify a child, the person’s reaction to the signal is not modeled, and a GO signal is a safety claim that would need hazard analysis and supervised trials before any use with children."))
sub(208, "Future work will calibrate", "Future work will add a camera or radar classifier to recognize children, test the GO/STOP signal with several vehicles, calibrate")
put(P(210), P(210).text.replace("P.V. wrote the C and Python code, ran the experiments and prepared the figures.",
    "P.V. developed the C and Python code, ran the experiments, prepared the figures and wrote the first draft, with the AI assistance disclosed below.")
    .replace("The first draft was written by P.V., and all authors commented on it.", "All authors commented on the draft."))
assert "All authors commented on the draft." in P(210).text
put(P(217), "AI ASSISTANCE DISCLOSURE")
put(P(218), ("Generative AI tools were used for language editing, for checking the manuscript against the result files, and for Python plotting and build scripts. For the crossing-assist extension (Section 5.5), an AI coding assistant also wrote and ran the "
             "C stage, the simulation, the analysis and the first draft of the related text, including its parts of the Abstract and of Sections 1, 2, 5.6 and 6. Its crossing results were compared with a separate Python re-implementation, also written by the assistant. "
             "The authors are responsible for reviewing the code, the results and the text."))
exec(open(root + "/experiments_crossing/paper_audit_fixes.py", encoding="utf-8").read())
d.save(out)

d2 = docx.Document(out)
a = next(p.text for p in d2.paragraphs if p.text.startswith("ABSTRACT"))
print("abstract words:", len(a.replace("ABSTRACT:", "").split()))
