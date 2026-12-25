# Corrections after the third audit (Dec. 25, 2026), run after paper_audit2.py.
fix("Seed 2024 anchors single-seed", "A load of 100%, called nominal, means the uncompressed synthetic stream, not a measured sensor rate. Seed 2024 anchors single-seed")
fix("has the lowest critical miss ratio at nominal load (", "has the lowest critical miss ratio on the uncompressed synthetic stream (100% load; ")
fix("together with episode-level critical coverage and staleness audits;", "together with episode-level critical coverage and staleness audits, and a test showing that frames at least 60 ms apart cause no overload;")
fix("Continuous monitoring is needed in addition to the first check: it removes 122 of the 171 conflicts that remain after a single check. It also changes which scheduler is preferable.",
    f"Continuous monitoring is needed in addition to the first check. When the person is detected and every vehicle obeys, it removes {D['once']['k'] - D['full']['k']} of the {D['once']['k']} conflicts that remain after a single check; "
    f"with people at 50–250 cm it removes {cf('design', 250, 0, 'CHECK-ONCE') - full250} of {cf('design', 250, 0, 'CHECK-ONCE')}. Under overload it also changes which scheduler is preferable.")
fix("Because all CRITICAL events share a 40 ms deadline, Zone-FIFO acts as EDF within the CRITICAL class. At nominal load it outperforms",
    "The policy ranking matters only when alerts arrive much faster than from one bus with low-cost ultrasonic sensors; with frames at least 60 ms apart no tested policy misses a critical deadline (Section 5.3). "
    "Because all CRITICAL events share a 40 ms deadline, Zone-FIFO acts as EDF within the CRITICAL class. On the uncompressed synthetic stream (100% load) it outperforms")
fix("only under heavy overload: at nominal load it misses", "only under heavy overload: at 100% load it misses")

# Tables 2 and 8: the extra runs
fix("TimingSimpleCPU & MinorCPU @ 1 GHz; 40-event per-event latency profiler", "TimingSimpleCPU & MinorCPU @ 1 GHz, repeated at 50 MHz; 40-event per-event latency profiler")
fix("1 GHz reference clock (plus 50 MHz × 1.5 RTOS = 110 µs/event Minor, 250 µs Timing)", "1 GHz reference clock (plus 50 MHz × 1.5 RTOS = 110 µs/event Minor, 250 µs Timing); direct 50 MHz runs as a check")
_c2 = par("TABLE 2.")._p.getnext()
while not _c2.tag.endswith("}tbl"):
    _c2 = _c2.getnext()
_t2 = Table(_c2, d)
_n = len(_t2.rows) - 1
assert _t2.rows[_n].cells[0].text.startswith("Crossing assist")
add_row(_t2, _n, _n, ["Frame-interval sensitivity", "Minimum interval 24 and 60 ms; LONG_RAW; 6 policies; loads 100%–400%"])
_t2._tbl.append(copy.deepcopy(_t2.rows[-1]._tr))
cell(_t2.rows[-1].cells[0], "Weaker assumptions (Table 27)")
cell(_t2.rows[-1].cells[1], "Person at 50–250 cm; 0–75% of vehicles obey; 60 ms frames; later vehicles; STOP in its own class")
