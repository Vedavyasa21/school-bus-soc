# Round-2 revision: exact manuscript edits

Every number below comes from re-running code in this repository. The v1.0-paper result files are unchanged. All new outputs are in new files:

| New file | What it gives |
|---|---|
| `experiments_extra/svc_sensitivity.c` → `results/svc_sensitivity.csv` | M7: service times ×0.7 / ×1.0 / ×1.3, 14 policies, LONG_RAW and LONG_REFRAC25, 100 seeds, 8 loads |
| `experiments_extra/dump_holdout.c` → `results/holdout_frames.csv` | m1 and m8: hold-out frames and P2–P4 assertions on 8,040 frames |
| `experiments_extra/profile_sched_warm.c`, `run_sched_warm.sh` → `experiments/results/schedwarm_{timing,minor}/` | M9: warm-cache scheduler profile on gem5 |
| `experiments_extra/analyze_round2.py` → `results/round2_summary.txt`, `round2_tables.json` | M2, M5, M6, M7, m1, m5, m7 numbers; Holm family m = 65 |
| `experiments_extra/run_round2.sh` | Rebuilds and reruns the two C harnesses |

Run order: `bash experiments_extra/run_round2.sh`, then `bash experiments_extra/run_sched_warm.sh`, then `cd experiments_extra && ../.venv/bin/python analyze_round2.py`.

---

## Findings that differ from the reviewer's wording

- **M6.** Safety-Aware and SA-Risk-Only are *not* identical in every run. CRITICAL and WARNING misses and latencies are identical in all 6,513 seed × load × mode runs. SAFE misses differ in 1,126 runs, and the difference changes sign: SA vs. Risk-only is 0.803 vs. 0.725 at 150% LONG_RAW, 0.167 vs. 0.251 at 300% LONG_REFRAC25, and 0.758 vs. 0.681 at 400% LONG_REFRAC25. The tables look identical only because they show the CRITICAL/WARNING columns and the 400% raw SAFE value (0.992 for both). So the text says that aging changes nothing for CRITICAL and WARNING and only reorders SAFE jobs.
- **M7.** The ranking holds at ×0.7 and ×1.3. The coalescing claim does **not** hold at 400% with ×1.3: Zone-FIFO misses 0.052, and only 19/100 seeds have zero misses. It holds through 300% at ×1.3 and at every load at ×0.7. The Abstract and Conclusions are scoped to match.
- **M9.** The scheduler stage is not simulation bookkeeping. It times the whole `scheduler_run()` call: a linear scan of all ready entries for each dispatch (about 520 instructions per event) plus filling the stats. The FIFO excess is a cold-cache effect, which the warm-cache numbers confirm.

---

## Abstract

1. "with normalized weights (35/25/40)" → **"with weights 35/25/40 (sum 100)"**
2. "…and to 38.8% on unseen hold-out seeds" → **"…and to 38.8% on held-out seeds"**
3. "with design F1 staying in 0.864–0.876 under ±20% normalized weight shifts." →
   **"with design F1 staying in 0.864–0.876 under ±20% weight shifts (renormalized to sum 100), although the least favourable random draws lower standing-child recall to 160/559 (135/565 held-out)."**
4. After "…because intra-zone risk sorting reorders queue positions (Holm-adjusted p < 10⁻¹⁵)", insert:
   **"; Drop-Expired deadline shedding is lower still (0.9%)"**
5. "brings Zone-FIFO to 0.000 critical misses at every load tested, although most routine SAFE deadlines are missed at 400%." →
   **"brings Zone-FIFO to 0.000 critical misses at every load tested with the assumed 3/6/9 ms service times (through 300% if they are 30% longer), although most routine SAFE deadlines are missed at 400%."**
6. "Per-stage gem5 cycle counts measure 333,285 compute cycles (333.3 µs at 1 GHz) on RiscvTimingSimpleCPU and 146,712 cycles (146.7 µs) on RiscvMinorCPU (~3.7–8.3 µs per event) for one full pipeline, compared against assumed 3/6/9 ms vehicle response budgets, while verbose console printing accounts for +2.32M cycles." →
   **"Over the 40-event trace, one full pipeline takes 333,285 gem5 cycles on RiscvTimingSimpleCPU and 146,712 on RiscvMinorCPU (3.7–8.3 µs per event at 1 GHz), a small fraction of the assumed 3/6/9 ms vehicle-response budgets."** (This drops the +2.32M printf sentence. After round 2 the Abstract was 284 words; the round-3 framing and denominator edits bring the final version to 343 words.)

## 1. Introduction

7. "NHTSA defines a 10-ft (~305 cm) danger perimeter" → **"NHTSA defines a 10-ft (≈300 cm) danger perimeter"**

## 2.2 Contributions

8. Bullet 1: "100 design and 100 unseen hold-out seeds" → **"100 design and 100 held-out seeds"**
9. Bullet 4: replace from "showing that Zone-FIFO has the lowest…" to the end with:
   **"showing that, among Zone-FIFO, Safety-Aware and global EDF, Zone-FIFO has the lowest critical miss ratio at nominal load (0.026 vs. 0.039 and 0.037), that deadline shedding (Drop-Expired, 0.009) is lower than Zone-FIFO at every load from 100% upward, and that Zone-FIFO with bounded 25 ms coalescing gives 0.000 critical misses through 400% load (100/100 seeds) under the nominal service times;"**

## 3. Methodology

10. "seeds 101–200 form an unseen hold-out detection split" → **"seeds 101–200 form a held-out detection split (same generator, different seeds)"**
11. "across four policy contrasts and 13 loads yield m = 52 tests adjusted via Holm-Bonferroni [54]" →
    **"across five policy contrasts (SA vs. FIFO, Fixed and Zone-FIFO; P-Zone vs. SA; Drop-Expired vs. Zone-FIFO) and 13 loads yield m = 65 tests adjusted via Holm-Bonferroni [54]"**
12. Add a sentence at the end of that paragraph: **"A service-time sensitivity sweep repeats LONG_RAW and LONG_REFRAC25 for all 14 policies with the 3/6/9 ms service times scaled by 0.7× and 1.3× (deadlines, window and arrivals unchanged; 8 loads, 100 seeds)."**
13. Table 2: add a row: **"Service-time sensitivity | 0.7× / 1.0× / 1.3× of 3/6/9 ms; LONG_RAW & LONG_REFRAC25; 14 policies; 8 loads"**

## 4.2 Sensor model

14. "around the NHTSA 300 cm (10-ft) bus danger zone [2]" → **"around the NHTSA 10-ft (≈300 cm) bus danger zone [2]"**

## 4.3 Fusion and danger zones

15. After Eq. (1)'s sentence "We use normalized integer fusion weights (35 ultrasonic, 25 proximity, 40 motion; sum = 100)…", change "Section 5.1 tests ±20% weight changes on the design and hold-out seeds." to:
    **"The code divides the weighted sum by the sum of the weights, so the ±20% weight changes tested in Section 5.1 are renormalized (Table 11 lists the effective shares)."**
16. Before the integer equation (2), insert the physical form:
    **"The stopping distance is d_stop = v·τ + v²/(2a), with τ = 0.4 s and a = 500 cm/s², i.e. d_stop = 0.4·v + v²/1000 for v in cm/s; the C code evaluates it in integer arithmetic:"**
17. Replace the line "crit_cm = 100 (door = 0, v = 0), else max(150, 100 + d_stop)  (2)" with:
    **"crit_cm = 100 if the bus is stopped with the door closed (v = 0, door = 0); otherwise crit_cm = max(150, 100 + d_stop)   (2)"**
    and add after it: **"A stopped bus with the door open therefore uses 150 cm."**
18. Table 5, CRITICAL row: "(100 cm idle; else max(150, 100 + d_stop), e.g., 439 cm at 15 km/h)" →
    **"(100 cm stopped with door closed; 150 cm stopped with door open; else max(150, 100 + d_stop), e.g., 439 cm at 15 km/h)"**
19. "…in experiments_extra/dump.c across all 4,040 generated frames (seeds 1–100 plus seed 2024) and across…" →
    **"…in experiments_extra/dump.c and dump_holdout.c across all 8,040 generated frames (design seeds 1–100, held-out seeds 101–200 and seed 2024) and across…"**
20. Table 6, P3 cell: "across 4,040 frames" → **"across 8,040 frames"**
21. Standing-child paragraph: after "…frame recall is 0.388 and the episode mean is 0.443 ± 0.103 (SE = 0.052)." add:
    **"Only 226 of the 565 held-out standing frames (40.0%) lie within proximity range, against 309 of 559 (55.3%) on design seeds. Recall within range is almost the same (219/226 = 0.969 vs. 298/309 = 0.964), and no frame beyond range is detected in either set (339 and 250 frames). The drop from 0.533 to 0.388 therefore comes from the distance mix."**

## 4.4 Scheduling / Table 7

22. Table 7, header and total row: replace "~2.90 / 3.00 ms", "~5.90 / 6.00 ms", "~8.90 / 9.00 ms" with **"~2.90 / ≈3 ms"**, **"~5.90 / ≈6 ms"**, **"~8.90 / ≈9 ms"**. In the footnote, change "Totals use the MinorCPU compute share" to **"With the 0.11 ms MinorCPU compute share the totals are 3.01/6.01/9.01 ms; the scheduler uses 3/6/9 ms. TimingSimpleCPU adds about 0.14 ms per event."**

## 4.5 gem5 platform

23. **M1.** Replace "Physically, 400% arrival scaling models up to four perimeter ultrasonic/proximity nodes feeding one shared controller or 4× oversampling (up to ~1 kHz peak during 1 ms burst steps)." with:
    **"The 400% load is a time-compressed stress test: the arrival times of one stream are divided by four. It does not model four independent sensor nodes, which would produce separate scenes and would keep a 25 ms coalescing window in real time rather than 6.25 ms."**
24. **M8.** "…peak instantaneous CPU utilization reaches 0.11 / 1.0 = 0.11 on MinorCPU (0.25 on TimingSimpleCPU)." →
    **"…peak instantaneous CPU utilization is 0.11 on MinorCPU (0.25 on TimingSimpleCPU) with the mean per-event compute time, and 0.48 on MinorCPU (0.59 on TimingSimpleCPU) with the maximum observed per-event time (483.2 µs and 585.2 µs, Table 23)."**

## 5.1 Detection

25. "4,000 unseen hold-out frames" → **"4,000 held-out frames"**. Also "On unseen hold-out seeds" → **"On held-out seeds"**.
26. **M3.** After "…F1 is 0.841 ± 0.010 (0.791–0.851) and F2 is 0.817 ± 0.019." add:
    **"F1 stays stable, but the main safety metric does not. In the least favourable draws, standing-child detection falls to 160/559 (28.6%) on design seeds and 135/565 (23.9%) on held-out seeds, from 298 and 219. A standing child has a zero motion score, so its confidence comes only from the ultrasonic and proximity shares, and draws that shrink those shares push close stationary frames below the threshold of 40."**
27. **M2.** Table 11 caption: add **"Perturbed raw weights are renormalized by their sum; effective shares (%) are given in brackets."** Row labels:
    - W_US −20% (28/25/40) → **W_US −20% (28/25/40 → 30.1/26.9/43.0)**
    - W_US +20% (42/25/40) → **W_US +20% (42/25/40 → 39.3/23.4/37.4)**
    - W_PR −20% (35/20/40) → **W_PR −20% (35/20/40 → 36.8/21.1/42.1)**
    - W_PR +20% (35/30/40) → **W_PR +20% (35/30/40 → 33.3/28.6/38.1)**
    - W_MO −20% (35/25/32) → **W_MO −20% (35/25/32 → 38.0/27.2/34.8)**
    - W_MO +20% (35/25/48) → **W_MO +20% (35/25/48 → 32.4/23.1/44.4)**
28. Table 10 caption: "Unseen Hold-out" → **"Held-out"**.

## 5.3 Long-horizon sweeps

29. **M1.** Delete "Physically, 400% scaling represents four perimeter sensing channels feeding one shared controller/bus (mean spacing 1.94 ms)." and replace it with **"The 400% case is a time-compressed stress test (mean spacing 1.94 ms), not a model of four independent sensor nodes."**
30. **M4.** Replace the backlog paragraph from "Queue backlog explains the misses at nominal load." up to "…or backlog left by an earlier encounter." with:
    **"Queue backlog explains the misses at nominal load. Active child scenes emit frames every 4–9 ms while CRITICAL service takes 9.0 ms, so each consecutive critical frame adds 9.0 − g ms of queued delay, where g is the gap before it. At the mean gap of 6.5 ms, latency after k frames is about 9 + 2.5(k − 1) ms, and a 10-frame burst still fits within 40 ms (31.5 ms). At the 4 ms minimum gap, latency is 9 + 5(k − 1) ms, so the 8th frame of a single isolated burst already finishes at 44 ms. Child bursts last 6–10 frames, so one tight burst is enough to cause misses; back-to-back child scenes and backlog left by an earlier encounter add more. This is why P-EDF cannot schedule 98/100 seeds at nominal load."**
31. **M5.** After "…and shields them from waiting WARNING and SAFE jobs." add a new paragraph:
    **"Zone-FIFO is the best of these three policies, but not the best overall. Deadline shedding beats it at every load from 100% upward (both are 0.000 at 50–75%). DROP-EXPIRED misses 0.009 at 100% vs. 0.026 for Zone-FIFO (−0.017 ± 0.003, p_Holm = 3.3 × 10⁻¹⁵), 0.100 vs. 0.292 at 150% and 0.206 vs. 0.674 at 200% (Tables 17 and 19). BOUNDED-Q4 (0.011) and P-Zone (0.022) are also below Zone-FIFO at 100%. The LIFO-style controls pay at nominal load: ZONE-LIFO (0.077) and LATEST-SLOT (0.140) miss more than Zone-FIFO, because serving the newest frame first lets older frames of the same burst expire."**
32. **M6.** After "…because aged SAFE jobs are served before fresher WARNING frames." add:
    **"In the full Safety-Aware policy the aging term does not change CRITICAL or WARNING outcomes. An aged SAFE job gets the key 1000 + risk with risk ≤ 34, which is below every WARNING key (1035–1069), so aging only reorders SAFE jobs among themselves. CRITICAL and WARNING misses and latencies of Safety-Aware and SA-Risk-Only are identical in all 6,513 seed–load–mode runs, which is why the two rows of Tables 16–17 match. Only SAFE misses differ, with either sign: 0.803 vs. 0.725 at 150% LONG_RAW, and 0.167 vs. 0.251 at 300% and 0.758 vs. 0.681 at 400% LONG_REFRAC25. Aging affects WARNING jobs only in SA-Aging-Only, where an aged SAFE job ties with WARNING and, being older, is served first. We keep the term as a starvation guard within the SAFE class."**
33. **M7.** After the paragraph ending "…Zone-FIFO misses 0.907 of SAFE and 0.024 of WARNING deadlines." add:
    **"Service-time sensitivity. All of these results use assumed 3/6/9 ms service times, so we repeated LONG_RAW and LONG_REFRAC25 with them scaled by 0.7× and 1.3× (deadlines unchanged). The policy ranking holds. At 100% LONG_RAW with 1.3×, Drop-Expired (0.114) < P-Zone (0.265) < Zone-FIFO (0.306) < Safety-Aware (0.314) < EDF (0.637); at 0.7× all of them are ≤ 0.001 at 100% and keep the same order at 150%. At 400%, Safety-Aware still beats Zone-FIFO (0.733 vs. 0.920 at 0.7×; 0.847 vs. 0.989 at 1.3×), and Drop-Expired, Bounded-Q4 and Zone-LIFO stay lowest. Bounded 25 ms coalescing keeps Zone-FIFO at 0.000 critical misses at every load with 0.7× and through 300% with 1.3×. At 400% with 1.3× (coalesced load index 1.85) it misses 0.052, and only 19/100 seeds have no miss. The zero-miss coalescing result therefore holds up to a coalesced load index of about 1.4–1.5, not unconditionally."**
34. **m2.** "The other 4.8% begin inside a window opened by a CRITICAL alert at most 25 ms earlier (unscaled), so every one of the 9,264 episodes starts with, or inside the window of, an on-time CRITICAL alert." →
    **"The other 4.8% begin inside a window opened by a CRITICAL alert at most 25 ms earlier (unscaled). They are covered only by that earlier alert, which carries the earlier frame's distance and risk rather than the new episode's. This is the same masking effect as the 160 suppressed higher-risk frames in Limitation (7). Counting these, every one of the 9,264 episodes starts with, or inside the window of, an on-time CRITICAL alert."**
35. **m7.** Table 16, column "400% CritAvg" → **"400% Crit. mean lat. (served, ms)"**. Table 17, column "400% AvgLat (ms)" → **"400% Crit. mean lat. (served, ms)"**. Both columns hold the mean latency of served CRITICAL events. For comparison, the all-event mean for Zone-FIFO is 2,670.4 ms.
36. **m5 / M5.** Table 19: replace the caption with **"Paired Wilcoxon effect sizes (mean diff ± 95% CI) and m = 65 Holm-Bonferroni p-values across 13 loads on LONG_RAW. p = 1.000 at 50% (and 75% for Drop-Expired) because all 100 paired differences are zero; the 75% row is shown to four decimals."** Add a fifth column, "DE vs Zone-FIFO". New rows:

| Load | SA vs FIFO | SA vs Fixed | SA vs Zone-FIFO | P-Zone vs SA | DE vs Zone-FIFO |
|---|---|---|---|---|---|
| 50% | +0.000 ± 0.000 (1.000) | +0.000 ± 0.000 (1.000) | +0.000 ± 0.000 (1.000) | +0.000 ± 0.000 (1.000) | +0.000 ± 0.000 (1.000) |
| 75% | +0.0004 ± 0.0002 (0.022) | −0.0017 ± 0.0005 (3.2e-07) | +0.0004 ± 0.0002 (0.022) | −0.0004 ± 0.0002 (0.022) | +0.0000 ± 0.0000 (1.000) |
| 100% | −0.048 ± 0.008 (<1e-15) | −0.044 ± 0.004 (<1e-15) | +0.013 ± 0.001 (<1e-15) | −0.017 ± 0.001 (<1e-15) | −0.017 ± 0.003 (3.3e-15) |
| 110% | −0.170 ± 0.017 (<1e-15) | −0.064 ± 0.006 (<1e-15) | +0.021 ± 0.002 (<1e-15) | −0.029 ± 0.002 (<1e-15) | −0.040 ± 0.005 (<1e-15) |
| 120% | −0.359 ± 0.025 (<1e-15) | −0.089 ± 0.009 (<1e-15) | +0.023 ± 0.003 (2.4e-15) | −0.036 ± 0.003 (<1e-15) | −0.070 ± 0.007 (<1e-15) |
| 125% | −0.478 ± 0.025 (<1e-15) | −0.104 ± 0.011 (<1e-15) | +0.021 ± 0.003 (3.2e-14) | −0.038 ± 0.003 (<1e-15) | −0.089 ± 0.008 (<1e-15) |
| 130% | −0.586 ± 0.024 (<1e-15) | −0.121 ± 0.011 (<1e-15) | +0.020 ± 0.003 (2.6e-13) | −0.038 ± 0.004 (<1e-15) | −0.107 ± 0.009 (<1e-15) |
| 140% | −0.678 ± 0.014 (<1e-15) | −0.161 ± 0.013 (<1e-15) | +0.012 ± 0.004 (3.3e-07) | −0.032 ± 0.004 (1.1e-14) | −0.145 ± 0.010 (<1e-15) |
| 150% | −0.663 ± 0.013 (<1e-15) | −0.201 ± 0.015 (<1e-15) | −0.000 ± 0.005 (1.000) | −0.024 ± 0.005 (2.3e-11) | −0.191 ± 0.013 (<1e-15) |
| 175% | −0.544 ± 0.017 (<1e-15) | −0.311 ± 0.019 (<1e-15) | −0.046 ± 0.008 (2.1e-14) | +0.018 ± 0.009 (0.004) | −0.324 ± 0.019 (<1e-15) |
| 200% | −0.411 ± 0.017 (<1e-15) | −0.357 ± 0.015 (<1e-15) | −0.100 ± 0.009 (<1e-15) | +0.078 ± 0.010 (1.3e-15) | −0.467 ± 0.020 (<1e-15) |
| 300% | −0.217 ± 0.008 (<1e-15) | −0.208 ± 0.007 (<1e-15) | −0.183 ± 0.006 (<1e-15) | +0.180 ± 0.006 (<1e-15) | −0.589 ± 0.007 (<1e-15) |
| 400% | −0.194 ± 0.006 (<1e-15) | −0.188 ± 0.006 (<1e-15) | −0.180 ± 0.005 (<1e-15) | +0.178 ± 0.005 (<1e-15) | −0.497 ± 0.006 (<1e-15) |

## 5.4 gem5

37. **M8.** "…and peaks at 0.11 during the 1 ms minimum scaled child gaps." → **"…and peaks at 0.11 with the mean compute time and 0.48 (TimingSimpleCPU 0.59) with the maximum observed per-event time during the 1 ms minimum scaled child gaps."**
38. **M9.** After the paragraph about the WarningGen stage, add:
    **"The scheduler rows of Table 22 time the complete scheduler_run() call for the 40-event trace. That call does a linear scan of all ready entries for each dispatch (about 520 instructions per event) and then fills the statistics. No simulator bookkeeping falls inside the timed region, so the cost of roughly 1,000 MinorCPU cycles per event is real on-target dispatch work, which a per-zone FIFO or heap would reduce. FIFO is measured first, so its row includes a cold-cache penalty. With an unmeasured warm-up call before each policy (profile_sched_warm.c; gem5 runs schedwarm_timing and schedwarm_minor), FIFO takes 69,044 TimingSimpleCPU cycles (39,471 MinorCPU), against 68,949 (40,040) for Fixed and 71,495 (40,168) for Safety-Aware. With warm caches all three policies cost about 1,000 MinorCPU cycles per event, and Safety-Aware is the most expensive. Table 22 keeps the cold first-call values, so its single-pipeline totals are conservative."**
39. Table 22 caption: append **"Scheduler rows are cold first calls, measured in the order FIFO, Fixed, Safety-Aware; see text for warm-cache values."**

## 5.5 Discussion

40. Second conclusion: "At nominal load it outperforms global non-preemptive EDF and intra-zone risk sorting (0.026 vs. 0.037 and 0.039)." →
    **"At nominal load it outperforms global non-preemptive EDF and intra-zone risk sorting (0.026 vs. 0.037 and 0.039), although DROP-EXPIRED is lower still at every load from 100% (0.009 at 100%)."**
    After "…DROP-EXPIRED (0.481, no served event late) do better [39]…[44].", add: **"Zone-LIFO is a better choice only under heavy overload: at nominal load it misses 0.077 of critical deadlines against 0.026 for Zone-FIFO."**
41. Third conclusion: "…removes critical deadline misses through 400% load under zone-ordered scheduling" → **"…removes critical deadline misses through 400% load under zone-ordered scheduling with the nominal service times (through 300% with 30% longer service times)"**

## 6. Conclusions and limitations

42. "100 design and 100 unseen hold-out seeds" → **"100 design and 100 held-out seeds"**
43. "Zone-FIFO with bounded 25 ms coalescing and the 40 ms deadline unchanged gives 0.000 critical misses in all 100 seeds through 400% load" → **"…through 400% load with the assumed 3/6/9 ms service times (through 300% if they are 30% longer)"**
44. Limitation (2): append **"; Section 5.3 shows that the policy ranking is unchanged for ±30% service times, but the zero-miss coalescing result fails at 400% when they are 30% longer"**

## Figures (m10)

45. The gem5 terminal output stays in the main paper, with figure numbers 1–15 unchanged. To make it readable (m10), the gem5 runs were repeated on 3 Dec 2026 and new terminal screenshots were taken that show only the relevant output. They are in `evidence/shots/` (`fig*.png` are the originals). In `paper_fig*.png`, only the window tab bar is cropped from Fig. 6a and the two Fig. 10b shots are stacked. All screenshots are placed at one scale (6.5 in per 1,530 px), keeping their aspect ratios, so the text prints at the same size everywhere. Every number in them matches the logs in `experiments/results/`.
    - Fig. 5: gem5 launch output (`demo_timing`): platform banner and the DRAM geometry warning. The text now says "Fig. 5 shows the gem5 launch output for the RISC-V binary."
    - Fig. 6a: Stage 1 output for all 40 events plus the detection summary (`demo_timing`).
    - Fig. 10: (a) the single-panel miss chart (`fig_seed2024_misses_r2.png`); (b) the Stage 3 scheduler comparison at 100% (`demo_timing`) and 400% (`demo_stress`). The old gem5 configuration panel is dropped because it repeats Table 8.
    - Fig. 14: (c) the per-stage profile (`prof_minor`); (d) **new**: the warm-cache scheduler profile (`schedwarm_minor`, M9). The `run_all.sh` MD5 screenshot is dropped; the Data Availability statement points to `evidence/term_md5_2024.txt` and the original screenshots in `evidence/`.

## References (m12)

46. [2] and [6]: append **"[Accessed: Dec. 2, 2026]"**. This uses today's date; change it if you checked the links on another day.
47. [19] (IJSREM) and [20] (Nat. Resour. Hum. Health): left in place. Whether to keep, replace or drop them is the authors' decision; see the note to the user.

## Round 5 (second external review)

- §5.3 service-time sensitivity: only Zone-LIFO newly overtakes Zone-FIFO at 100% with 1.3× (0.229 vs. 0.306; 0.077 vs. 0.026 at 1.0×). Bounded-Q4, P-Zone and Drop-Expired already beat Zone-FIFO at 1.0×. Limitation (2) now names Zone-LIFO only.
- 6,513 runs explained: 4 long modes × 13 loads × 100 seeds + COAL_40_REFRAC (seeds 1–100 and 2024) × 13 loads.
- Wilcoxon method stated: zero differences discarded (zero_method="wilcox"), normal approximation for > 50 non-zero differences (SciPy method="auto"); "< 10⁻¹⁵" is a reporting floor.
- 9,264-episode claim tied to Zone-FIFO with LONG_REFRAC25.
- §5.5: 64% of the 41.5 µs binary-framing estimate (35,677 of 55,382 MinorCPU cycles) is the linear-scan scheduler dispatch.
- Eq. (1): c₁, c₂ written as 0/1 indicators.
- Abstract: F1 given for design (0.824 → 0.875) and held-out (0.812 → 0.846) seeds; still 250 words.
- Fig. 2 regenerated: coalescing (on the 100% timeline) now comes before load scaling; "WCET" replaced by "cycles".
- Fig. 6 moved after Table 9 so panels (a)–(c) and the caption are on one page.
- Tables use one set of policy names (Zone-FIFO, Safety-Aware, P-Zone, P-EDF).
- Ref. [53] notes Amendment No. 10 (Feb. 2019); ref. [19] gains pp. 1–9 (Crossref). DOIs of [12], [19], [20], [26], [27] checked in Crossref.
- Plainer wording in §1, §2, §4, §5.4; US spelling throughout. Release tag v1.2-paper.

## Round 6 (third external review)

- Wilcoxon: exact distribution only with no ties and at most 50 non-zero differences, normal approximation otherwise; the Zone-FIFO vs. EDF contrast is stated to be an additional unadjusted test outside the m = 65 family (still significant with a factor of 66).
- Abstract: "Over the 40-event trace, one pipeline takes ...", Holm p-value attributed to Safety-Aware vs. Zone-FIFO; still 250 words.
- 41.5 µs (Sections 5.4, 5.5): cold-cache figure labelled; warm-cache dispatch gives 59,873 cycles = 1,497 cyc/evt = 44.9 µs, scheduler share 64% cold / 67% warm.
- "Drop-Expired lowest or tied-lowest"; Section 4.4 names both figure aliases (Zone, then arrival; Preemptive zone).
- Ref. [19] pages and ref. [53] Amendment No. 10 checked (Crossref; ARAI amendment document). Release tag v1.3-paper.

## Round 7 (final polish)

- Figs. 9, 11, 12 and 13 regenerated with the same policy names as the tables (Zone-FIFO, Safety-Aware, P-Zone); the alias note in Section 4.4 is removed.
- Abstract: "(3.7–8.3 µs per event at 1 GHz, 0.12%–0.28% of a 3 ms budget)" so the unscaled times are not confused with the scaled budget shares; still 250 words.
- Release tag v1.4-paper.

## Round 8 (submission checks)

- Fig. 8b y-axis now reads "Hold-out score (4,000 held-out frames)" (`make_figures3.py`, `figures/fig_fusion_roc.png`).
- Section 5.4: the warm-cache values are the means of the forward and reverse runs (39,495 and 39,446 give 39,471), and the warm-cache profile is a separate binary, so its cold first-call cycles (Fig. 14d: 47,724 / 41,013 / 40,947) differ from Table 22 (42,903 / 35,616 / 35,677).
- Title page: corresponding author line added.
- `paper/Response_to_Reviewers.md` and `.docx`: point-by-point letter quoting M1-M9 and m1-m12, with the new title and the reasons for keeping [19] and [20]. Repository confirmed public (HTTP 200 without sign-in, 4 Dec 2026).
- Release tag v1.5-paper.

## Round 9 (wording pass)

- Checked the Matt-Komiske/humanizer repo (local-only code, no data sent out) and used its phrase and structure rules (`humanizer/rules.py`, `structure.py`) as a scanner. Its automatic rewrite was not run: it would rewrite whole paragraphs and add contractions, which does not suit a paper with fixed numbers.
- Thirteen small wording edits: "This section covers" -> "Section 5 covers"; the "Four conclusions follow ... First/Second/Third/Fourth" list -> "The results support four conclusions." with the ordinal openers dropped; heading "Discussion and Practical Takeaways" -> "Discussion"; four "therefore" removed or replaced with "so"; "In addition," -> "Also,".
- No number, table, figure, equation or reference changed (checked by comparing every numeric token before and after). Release tag v1.6-paper.

## Round 10
- Data availability section replaced by the requested wording: heading "DATA AND CODE AVAILABILITY", text "Upon reasonable request, supporting simulation and experimental results and computer code can be obtained from the corresponding author." No other text changed. Response letter updated to match (no tag cited).

