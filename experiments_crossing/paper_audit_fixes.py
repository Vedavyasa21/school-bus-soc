# Corrections found in the final audit of the crossing-assist paper.
# Run by build_paper.py on the open document `d`, just before it is saved.
# Every text correction must match exactly once, otherwise the build stops.
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt


def all_paras():
    for x in d.element.body.iterchildren():
        if x.tag.endswith("}p"):
            yield Paragraph(x, d)
        elif x.tag.endswith("}tbl"):
            for row in Table(x, d).rows:
                for c in row.cells:
                    yield from c.paragraphs


def body_paras():
    """Paragraphs outside tables, before the reference list."""
    for p in d.paragraphs:
        if p.text == "REFERENCES":
            return
        yield p


def fix(a, b, times=1):
    hits = [r for p in all_paras() for r in p.runs if a in r.text]
    assert sum(r.text.count(a) for r in hits) == times, (a, [r.text for r in hits])
    for r in hits:
        r.text = r.text.replace(a, b)


def fix_cell(caption, row, col, a, b):
    """Changes one table cell; the row is found by the text of its first cells."""
    cap = next(p for p in d.paragraphs if p.text.startswith(caption))
    x = cap._p.getnext()
    while not x.tag.endswith("}tbl"):
        x = x.getnext()
    rows = [r for r in Table(x, d).rows if [c.text for c in r.cells][:len(row)] == row]
    assert len(rows) == 1, (caption, row, len(rows))
    c = rows[0].cells[col]
    assert c.text.count(a) == 1, (caption, row, c.text)
    cell(c, c.text.replace(a, b))


# ---- 1. numbers that were rounded twice (4 decimals, then 3) ----------------
fix_cell("TABLE 9.", ["Hold-out (101–200): both_close"], 5, "0.825", "0.824")
fix_cell("TABLE 10.", ["Weighted+both_close", "Hold-out (101–200)"], 6, "0.825", "0.824")
fix_cell("TABLE 10.", ["2-of-3 voting", "Hold-out (101–200)"], 6, "0.837", "0.836")
fix_cell("TABLE 10.", ["Max-of-sensors", "Design (1–100)"], 3, "0.996", "0.995")
fix_cell("TABLE 11.", ["W_PR -20% (35/20/40 → 36.8/21.1/42.1)"], 1, "0.876", "0.877")
fix("(0.791–0.851)", "(0.791–0.850)")

# ---- 2. SAFE miss ratios: mean over seeds, as in every table ----------------
fix("0.803 vs. 0.725 at 150% LONG_RAW, and 0.167 vs. 0.251 at 300% and 0.758 vs. 0.681 at 400% LONG_REFRAC25",
    "0.809 vs. 0.733 at 150% LONG_RAW, and 0.169 vs. 0.252 at 300% and 0.761 vs. 0.684 at 400% LONG_REFRAC25")
fix("Zone-FIFO misses 0.907 of SAFE", "Zone-FIFO misses 0.906 of SAFE")

# ---- 3. statements that did not match the data or the code ------------------
fix("and SciPy's exact distribution is used only when there are no ties and at most 50 non-zero differences, otherwise the normal approximation.",
    "and p-values use the normal approximation, which SciPy selects for 100 pairs.")
fix("Child bursts last 6–10 frames, so one tight burst is enough to cause misses;",
    "Child scenes last 4–10 frames, so one tight burst of eight or more critical frames is enough to cause a miss;")
fix("Two orders change. Safety-Aware and EDF swap at 100%", "Some orders change at 100%. Safety-Aware and EDF swap")
fix("and with 1.3× Zone-LIFO (0.229) also beats Zone-FIFO (0.306) at 100%, which at 1.0× happens only under overload (0.077 vs. 0.026 at 100%). "
    "Bounded-Q4, P-Zone and Drop-Expired beat Zone-FIFO at 100% with both scalings (0.210, 0.265 and 0.114 at 1.3×).",
    "and with 1.3× Zone-LIFO (0.229), Latest-Slot (0.277) and Global-LIFO (0.282) also beat Zone-FIFO (0.306), which at 1.0× happens only at higher loads "
    "(0.077, 0.140 and 0.103 vs. 0.026 at 100%), while Fixed (0.418) beats EDF. Bounded-Q4 (0.210), P-Zone and Drop-Expired still beat Zone-FIFO at 1.3×.")
fix("At 0.7× all policies are ≤ 0.001 at 100%, and at 150%", "At 0.7× all policies are ≤ 0.001 at 100% except Latest-Slot (0.007), and at 150%")
fix("(Safety-Aware and EDF swap at 100%, and with 1.3× Zone-LIFO overtakes Zone-FIFO already at 100%)",
    "(at 100% load Safety-Aware and EDF swap, and with 1.3× the three LIFO-style policies overtake Zone-FIFO and Fixed overtakes EDF)")
fix("(deadlines, window and arrivals unchanged; 8 loads, 100 seeds).",
    "(deadlines, window and arrivals unchanged; 8 loads, 100 seeds). That sweep keeps scaled arrival times to 0.1 ms, while the main sweep rounds them down to whole milliseconds; "
    "at 1.0× their critical miss ratios are identical at 100% load and differ by at most 0.009 elsewhere.")

# ---- 4. definitions and clarifications --------------------------------------
fix("Around a stopped school bus, NHTSA defines", "Around a stopped school bus, the U.S. National Highway Traffic Safety Administration (NHTSA) defines")
fix("both in the functional safety and SOTIF standards", "both in the functional safety and the safety of the intended functionality (SOTIF) standards")
fix("with a 5.9 GHz C-V2X link", "with a 5.9 GHz cellular vehicle-to-everything (C-V2X) link")
fix("applied Simulink Design Verifier [28]", "applied Simulink Design Verifier (SLDV) [28]")
fix("without claiming formal HARA, ASIL decomposition", "without claiming formal hazard analysis and risk assessment (HARA), Automotive Safety Integrity Level (ASIL) decomposition")
fix("V2V alerts originally targeted DSRC [18] before FCC migration toward C-V2X",
    "Vehicle-to-vehicle (V2V) alerts originally targeted dedicated short-range communications (DSRC) [18] before the FCC migration toward C-V2X")
fix("using F1, F2, and FPR,", "using F1, F2, and the false positive rate (FPR),")
fix("cycle profiling in gem5 SE mode using", "cycle profiling in gem5 System Emulation (SE) mode using")
fix("Processor timing runs in gem5 System Emulation (SE) mode", "Processor timing runs in gem5 SE mode")
fix("(SA vs. FIFO, Fixed and Zone-FIFO;", "(Safety-Aware (SA) vs. FIFO, Fixed and Zone-FIFO;")
fix("the downstream MCU, CAN/C-V2X", "the downstream microcontroller unit (MCU), CAN/C-V2X")
fix("(1) FIFO; (2)", "(1) first-in-first-out (FIFO); (2)")
fix("with a 1.5× RTOS allowance", "with a 1.5× real-time operating system (RTOS) allowance")
fix("not a formal static WCET bound", "not a formal static worst-case execution time (WCET) bound")
fix("implies a speed of at least 7 km/h.", "implies a speed of at least 7 km/h. These scenes test detection for stopped and slowly moving buses; "
    "Section 5.5 uses only the standing scene, with the bus stopped and the door open.")
fix("onset-to-completion delay (T0) at 400% load (N = 1,000, 100 seeds)", "onset-to-completion delay (T0) at 400% load (N = 1,000; pooled over all episodes of the 100 seeds)")
fix("[Online]. Available: https://www.nhtsa.gov/road-safety/school-bus-safety [Accessed: Dec. 2, 2026]",
    "Accessed: Dec. 2, 2026. [Online]. Available: https://www.nhtsa.gov/road-safety/school-bus-safety")
fix("[Online]. Available: https://cdn.sparkfun.com/datasheets/Sensors/Proximity/HCSR04.pdf [Accessed: Dec. 2, 2026]",
    "Accessed: Dec. 2, 2026. [Online]. Available: https://cdn.sparkfun.com/datasheets/Sensors/Proximity/HCSR04.pdf")
fix("all results are in Section 5.", "the main results are in Section 5.")
fix("tested in Section 5.1 are renormalized (Table 11 lists the effective shares)", "tested in Section 5.1 are renormalized (the effective shares are listed there)")
fix("scaled to 50 MHz × 1.5, Table 23).", "scaled to 50 MHz × 1.5, Section 5.4).")
fix("ours tests cheap 3-channel C node", "ours uses 3 cheap channels")
fix("next-generation systems,” IEEE Comput.,", "next-generation systems,” Computer,")

# ---- 5. one spelling for each name ------------------------------------------
fix("On hold-out, that setting", "On held-out seeds, that setting")
fix("reaches 0.846 on hold-out (", "reaches 0.846 on held-out seeds (")
fix("(0.935 on hold-out)", "(0.935 on held-out seeds)")
NAMES = [("Hold-Out", "Held-Out"), ("Hold-out", "Held-out"), ("hold-out", "held-out"), ("ZONE-LIFO", "Zone-LIFO"), ("GLOBAL-LIFO", "Global-LIFO"),
         ("DROP-EXPIRED", "Drop-Expired"), ("BOUNDED-Q4", "Bounded-Q4"), ("LATEST-SLOT", "Latest-Slot")]
for p in all_paras():
    for r in p.runs:
        for a, b in NAMES:
            if a in r.text:
                r.text = r.text.replace(a, b)
        if re.search(r"(?<=\w)'(?=s\b)", r.text):
            r.text = re.sub(r"(?<=\w)'(?=s\b)", "’", r.text)

# Table 19: real minus signs and powers of ten; Table 11: minus signs in labels
SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
for t in d.tables:
    for row in t.rows:
        for c in row.cells:
            for r in (x for p in c.paragraphs for x in p.runs):
                n = re.sub(r"<1e(-\d+)", lambda m: "<10" + m[1].translate(SUP), r.text)
                n = re.sub(r"(\d\.\d)e-0?(\d+)", lambda m: m[1] + "×10" + ("-" + m[2]).translate(SUP), n)
                n = re.sub(r"^-(?=\d)", "−", n)
                n = re.sub(r"^(W_\w\w) -20%", r"\1 −20%", n)
                if n != r.text:
                    r.text = n

# ---- 5b. corrections after the second audit -----------------------------------
exec(open(root + "/experiments_crossing/paper_audit2.py", encoding="utf-8").read())
exec(open(root + "/experiments_crossing/paper_audit3.py", encoding="utf-8").read())

# ---- 6. references in the order of first citation (IEEE) --------------------
CITE = re.compile(r"\[(\d{1,2})\](?:–\[(\d{1,2})\])?")
start = next(i for i, p in enumerate(d.paragraphs) if p.text == "REFERENCES")
refs = [p for p in d.paragraphs[start + 1:] if re.match(r"\[\d+\] ", p.text)]
ref_text = {int(re.match(r"\[(\d+)\]", p.text)[1]): p.text.split("] ", 1)[1] for p in refs}
ref_ids = {id(p._p) for p in refs}


def citations():
    out_ = []
    for p in all_paras():
        if any(p._p is x._p for x in refs):
            break
        for m in CITE.finditer(p.text):
            out_ += range(int(m[1]), int(m[2] or m[1]) + 1)
    return out_


before = citations()
order = list(dict.fromkeys(before))
assert sorted(order) == sorted(ref_text) == list(range(1, 62))
NEWNO = {old: i + 1 for i, old in enumerate(order)}
for p in all_paras():
    for r in p.runs:
        for m in CITE.finditer(r.text):
            if m[2]:                                  # a range must stay a range
                a, b = int(m[1]), int(m[2])
                assert [NEWNO[k] for k in range(a, b + 1)] == list(range(NEWNO[a], NEWNO[a] + b - a + 1))
        if CITE.search(r.text):
            r.text = re.sub(r"\[(\d{1,2})\]", lambda m: f"[{NEWNO[int(m[1])]}]", r.text)
slot = refs[0]._p.getprevious()
for p in sorted(refs, key=lambda p: int(re.match(r"\[(\d+)\]", p.text)[1]), reverse=True):
    slot.addnext(p._p)
refs = [p for p in d.paragraphs[start + 1:] if re.match(r"\[\d+\] ", p.text)]
now = {int(re.match(r"\[(\d+)\]", p.text)[1]): p.text.split("] ", 1)[1] for p in refs}
after = citations()
assert list(now) == list(range(1, 62)) and list(dict.fromkeys(after)) == list(range(1, 62))
assert [ref_text[k] for k in before] == [now[k] for k in after]      # every citation still points to the same work

# ---- 7. layout: one text size, one caption style, no split captions ----------
for p in body_paras():
    t = p.text
    if not t.strip():
        continue
    sz = p.runs[0].font.size.pt if p.runs[0].font.size else None
    if p.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY and sz in (9.0, 10.0) and not t.startswith(("ABSTRACT", "Keywords")):
        for r in p.runs:
            r.font.size = Pt(9.5)
    if re.match(r"\d\.\d(\.\d)?\. ", t):
        p.runs[0].font.size = Pt(10)
    if t.startswith("Event latency equals"):
        p.runs[0].italic = None
    if t == "AI ASSISTANCE DISCLOSURE":
        p.runs[0].font.size = Pt(10.5)
        p.paragraph_format.space_after = Pt(4)
    if re.search(r"\(\d\)$", t) and p.alignment == WD_ALIGN_PARAGRAPH.CENTER:
        for r in p.runs:
            r.font.size = Pt(8.5)
    m = re.match(r"(TABLE|Fig\.) \d+\.", t)
    if m and len(p.runs) == 1:                        # label bold, caption text regular
        r = p.runs[0]
        e = copy.deepcopy(r._r)
        r._r.addnext(e)
        r.text = m[0]
        p.runs[1].text = t[m.end():]
        p.runs[1].bold = None
    if t.startswith("TABLE "):
        p.paragraph_format.keep_with_next = True
    if t.startswith("Fig. "):
        x = p._p.getprevious()
        while x is not None and next(x.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}blip"), None) is not None:
            Paragraph(x, d).paragraph_format.keep_with_next = True
            x = x.getprevious()
# Fig. 8: same plot, with "Held-out" spelled as in the text
cap8 = next(p for p in d.paragraphs if p.text.startswith("Fig. 8."))
swap_picture(next(i for i, e in enumerate(B) if e is cap8._p.getprevious()), "fig_fusion_roc_crossing.png")
# Fig. 15 slightly smaller, so that its caption stays on the same page
cap15 = next(p for p in d.paragraphs if p.text.startswith("Fig. 15."))
for x in cap15._p.getprevious().iter():
    if x.tag.endswith(("}extent", "}ext")) and x.get("cx"):
        x.set("cx", str(round(int(x.get("cx")) * 0.91)))
        x.set("cy", str(round(int(x.get("cy")) * 0.91)))
for p in refs:
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT             # no wide gaps around long links
name = next(p for p in d.paragraphs if p.text.startswith("Pasupuleti Vedavyasa1,"))
assert name.runs[1].text == "1" and name.runs[1].font.superscript
name.runs[1].text = "1,*"

# ---- 8. final wording ---------------------------------------------------------
exec(open(root + "/experiments_crossing/paper_wording.py", encoding="utf-8").read())
fix("m = 65 Holm-Bonferroni p-values across 13 loads on LONG_RAW.", "m = 65 Holm-Bonferroni p-values (p_H) across 13 loads on LONG_RAW. DE is Drop-Expired.")
fix("252.6 ± 40.4 (N/A)", "252.6 ± 40.4")
fix(" (−25..50 ± noise(8))", ", then 25–50 cm closer per frame, ± noise(8)")

# mathematical symbols: real subscripts instead of underscores (code names stay as they are)
SYM = re.compile(r"(?<![A-Za-z_])([wsW])_(US|PR|MO)(?![A-Za-z_])|(?<![A-Za-z_])(d)_(stop)|(?<![A-Za-z_])(v)_(cms|kmh)|(?<![A-Za-z_])(T)_(left|margin)"
                 r"|(?<![A-Za-z_])(t)_(msg|r)(?![A-Za-z_])|(ρ)_(CPU,mean)|(?<![A-Za-z_])(p)_(Holm|H)(?![A-Za-z_])")
for p in all_paras():
    for r in list(p.runs):
        t, pos, parts = r.text, 0, []
        for m in SYM.finditer(t):
            a, b = [g for g in m.groups() if g]
            parts += [(t[pos:m.start()] + a, False), (b, True)]
            pos = m.end()
        if not parts:
            continue
        parts.append((t[pos:], False))
        prev = r
        for i, (txt, low) in enumerate(parts):
            if i == 0:
                r.text = txt
                continue
            if not txt:
                continue
            e = copy.deepcopy(r._r)
            prev._r.addnext(e)
            prev = next(x for x in p.runs if x._r is e)
            prev.text = txt
            if low:
                prev.font.subscript = True

# ---- page layout after the third audit ---------------------------------------
exec(open(root + "/experiments_crossing/paper_layout.py", encoding="utf-8").read())
