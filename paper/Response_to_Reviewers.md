# Response to Reviewers

**Manuscript:** Detecting Children Around a School Bus and Scheduling Alerts: A RISC-V/gem5 Simulation Study
**Authors:** Pasupuleti Vedavyasa, Srikanth Annamareddy, Venkata Sowmya Kambhampati (K L University, Vijayawada, India)
**Corresponding author:** Pasupuleti Vedavyasa (pvedavyasa21@gmail.com)
**Date:** 4 December 2026
**Data and code:** available upon reasonable request from the corresponding author (see the Data and Code Availability section).

**Note on the title.** The manuscript was first titled "Safety-Aware Event Scheduling for a School Bus Pedestrian Protection Controller: A RISC-V/gem5 Simulation Study". We changed it to the title above because it describes the study more accurately (child detection plus alert scheduling, not one scheduling policy). Please use the new title in the submission system.

We thank the reviewer for a careful and constructive report. Each comment is quoted (shortened where it was long) and followed by our response. Section, table and figure numbers refer to the revised manuscript. Every number in the revision was recomputed from the code and logs in the repository.

## Major comments

### M1. "400% = four sensor nodes" contradicts the single-cone model

> "Dividing one stream's arrival times by four is not the same as merging four independent streams ... Either drop the four-node interpretation, or call 400% a 'time-compressed stress test' and leave it at that."

**Response.** Agreed. The four-node interpretation is removed from Sections 4.5 and 5.3. Both now say that 400% is a time-compressed stress test in which the arrival times of one stream are divided by four, and that it does not model four independent sensor nodes (which would produce separate scenes and keep a 25 ms coalescing window in real time, not 6.25 ms).

### M2. The Table 11 weight labels do not match "normalized"

> "Show the effective weights after renormalizing, or remove 'normalized'."

**Response.** The code does renormalize (it divides the weighted sum by the sum of the weights). Section 4.3 now says so, with the full Eq. (1). The Abstract says "weights 35/25/40 (sum 100)". Table 11 labels now show the effective shares, for example "W_US −20% (28/25/40 → 30.1/26.9/43.0)", and the caption says that perturbed weights are renormalized by their sum.

### M3. The Abstract's sensitivity claim hides the worst case for standing children

> "Mention this range in §5.1, and ideally in the Abstract."

**Response.** Section 5.1 now reports that in the least favorable of the 200 random draws, standing-child detection falls to 160/559 (28.6%) on design seeds and 135/565 (23.9%) on held-out seeds, from 298 and 219, and explains why (a standing child has a zero motion score, so only the ultrasonic and proximity shares count). The Abstract also states the 160/559 figure.

### M4. The backlog explanation for nominal-load misses is incomplete

> "Reword this so it's clear that one tight burst is enough to cause misses; back-to-back scenes aren't required."

**Response.** The backlog paragraph in Section 5.3 is rewritten. At the 4 ms minimum gap, latency is 9 + 5(k − 1) ms, so the 8th frame of a single isolated burst already finishes at 44 ms. Child bursts last 6–10 frames, so one tight burst is enough; back-to-back scenes only add to it.

### M5. Drop-Expired beats Zone-FIFO at every load, and the paper never says so

> "State this plainly, and either add the pair to the tests or explain why it's left out. Also note the cost the other way round: Zone-LIFO (0.077) and Latest-Slot (0.140) are worse than Zone-FIFO at 100%."

**Response.** We added the pair. The Holm family now has five contrasts × 13 loads = 65 tests (it was 52), and Table 19 has a new column, "DE vs Zone-FIFO". Section 5.3 states that Drop-Expired beats Zone-FIFO at every load from 100% upward (0.009 vs. 0.026 at 100%, p_Holm = 3.3 × 10⁻¹⁵), that Bounded-Q4 and P-Zone also do at 100%, and that Zone-LIFO (0.077) and Latest-Slot (0.140) are worse at nominal load. The Abstract, contribution 4 and Section 5.5 report the Drop-Expired result, and Section 5.5 now recommends Zone-LIFO only under heavy overload. The Zone-FIFO vs. EDF contrast (0.026 vs. 0.037) is outside the 65-test family and is labeled as an additional unadjusted test.

### M6. In full Safety-Aware, the aging term changes nothing

> "Say this explicitly; reviewers will ask why the policy includes a term that has no effect."

**Response.** Section 5.3 now says it. An aged SAFE job gets the key 1000 + risk with risk ≤ 34, below every WARNING key (1035–1069), so aging only reorders SAFE jobs among themselves. Safety-Aware and SA-Risk-Only have identical CRITICAL and WARNING misses and latencies in all 6,513 seed–load–mode runs (four 1,000-event modes × 13 loads × 100 seeds, plus the coalesced 40-event trace). Their SAFE misses do differ in 1,126 runs, with either sign, so we state "no effect on CRITICAL and WARNING" and not "identical in every column". We keep the term as a starvation guard within the SAFE class. Aging matters only in SA-Aging-Only.

### M7. No sensitivity test on the assumed 3/6/9 ms service times

> "Add one sweep, for example ±30% or a 2/4/6 ms variant, to show that the policy ranking and the coalescing result still hold."

**Response.** We ran the sweep (`experiments_extra/svc_sensitivity.c`; LONG_RAW and LONG_REFRAC25, all 14 policies, service times × 0.7 and × 1.3, 8 loads, 100 seeds). It is described in Section 3 and reported in Section 5.3. The result is that the ranking is largely unchanged, not fully unchanged. Drop-Expired stays lowest or tied-lowest at every load and scale, and Zone-FIFO stays below EDF and FIFO. Two orders change: Safety-Aware and EDF swap at 100% load, and with 1.3× Zone-LIFO (0.229) already beats Zone-FIFO (0.306) at 100%, which at 1.0× happens only under overload. The coalescing result does not hold unconditionally. Zone-FIFO keeps 0.000 misses among the dispatched critical alerts at every load with 0.7× and through 300% with 1.3×, but at 400% with 1.3× it misses 0.052 and only 19/100 seeds have no miss. The Abstract, Section 5.5 and Limitation (2) are scoped accordingly.

### M8. Peak CPU utilization uses mean compute time, not worst case

> "Report both values."

**Response.** Sections 4.5 and 5.4 now give both: 0.11 on MinorCPU (0.25 on TimingSimpleCPU) with the mean per-event compute time, and 0.48 (0.59) with the maximum observed per-event time of 483.2 µs (585.2 µs), scaled to 50 MHz × 1.5 (Table 23).

### M9. The scheduler-stage cycle counts may include a cold-cache effect

> "Clarify what the stage measures, and run each policy on its own or with warmed caches."

**Response.** Section 5.4 now says that the scheduler rows time the whole `scheduler_run()` call (a linear scan of all ready entries per dispatch, about 520 instructions per event, plus filling the statistics), with no simulator bookkeeping inside the timed region. FIFO is measured first, so its row includes a cold-cache penalty. We added a gem5 profile with an unmeasured warm-up call before each policy (`profile_sched_warm.c`, Fig. 14d). With warm caches FIFO, Fixed and Safety-Aware take 39,471, 40,040 and 40,168 MinorCPU cycles (means of the forward and reverse policy-order runs). Table 22 keeps the cold first-call values, which is stated in its caption. The text also notes that the warm-cache binary is separate, so its own cold first-call cycles differ from Table 22. With warm-cache dispatch, the single-pipeline estimate rises by about 3% (151,203 vs. 146,712 MinorCPU cycles), and the binary-framing estimate in Section 5.5 becomes about 45 µs instead of 41.5 µs.

## Minor comments

### m1. Hold-out standing breakdown

> "Give the same split for hold-out, so readers can see whether the drop from 0.533 to 0.388 is due to the distance mix."

**Response.** Added to Section 4.3. Only 226 of 565 held-out standing frames (40.0%) lie within proximity range, against 309 of 559 (55.3%) on design seeds. Recall within range is almost the same (219/226 = 0.969 vs. 298/309 = 0.964), and no frame beyond range is detected in either set. The drop therefore comes from the distance mix.

### m2. Episode coverage by an earlier alert

> "Say this, and link it to the 160 masked frames in Limitation (7)."

**Response.** Section 5.3 now says that the other 4.8% of episodes are covered only by an earlier alert that carries the earlier frame's distance and risk, links this to the 160 suppressed higher-risk frames in Limitation (7), and names the policy (Zone-FIFO with LONG_REFRAC25). The Abstract and Conclusions give 95.2% exact coverage next to the 4.8%.

### m3. Eq. (2)

> "Write the physical form d = vτ + v²/(2a) before the integer version ... Explain the door flag."

**Response.** Section 4.3 now gives d_stop = v·τ + v²/(2a) with τ = 0.4 s and a = 500 cm/s² before the integer form. The equation and Table 5 state that crit_cm = 100 cm for a stopped bus with the door closed, 150 cm for a stopped bus with the door open, and max(150, 100 + d_stop) otherwise.

### m4. Table 7

> "2.90 + 0.11 = 3.01 ms, not 3.00."

**Response.** The totals are written "≈3", "≈6" and "≈9 ms", and the footnote states that with the 0.11 ms MinorCPU compute share the totals are 3.01/6.01/9.01 ms while the scheduler uses 3/6/9 ms.

### m5. Table 19 at 75%

> "'+0.000 ± 0.000 (p = 0.018)' looks contradictory. Show one more decimal place."

**Response.** The 75% row is shown to four decimals, and the caption explains that p = 1.000 appears where all 100 paired differences are zero. Section 3 now also gives the Wilcoxon method (zero differences discarded, exact distribution only without ties and with at most 50 non-zero differences, normal approximation otherwise) and says that "< 10⁻¹⁵" is a reporting floor.

### m6. Abstract

> "'333,285 cycles … for one full pipeline' reads like a per-event figure ... At about 290 words, it will exceed many journals' limits."

**Response.** The Abstract now says "Over the 40-event trace, one pipeline takes 333,285 cycles ...". The printf sentence is removed, and the Abstract is 250 words. The unscaled times (3.7–8.3 µs at 1 GHz) are given as 0.12%–0.28% of a 3 ms budget so they are not confused with the scaled shares.

### m7. Table 16 vs. Table 17 column labels

> "Check which mean it is and label both tables the same way."

**Response.** Both columns hold the mean latency of served CRITICAL events. Both are now headed "400% Crit. mean lat. (served, ms)".

### m8. Table 6 assertion coverage

> "Extend them to the hold-out seeds, giving 8,040."

**Response.** Done with `dump_holdout.c`. Table 6 and Section 4.3 now report the assertions over 8,040 frames (design seeds 1–100, held-out seeds 101–200 and seed 2024), with zero violations.

### m9. "Unseen hold-out"

> "'Held-out seeds' is more accurate."

**Response.** "Unseen" is replaced by "held-out" throughout the text, tables and captions. The y-axis label of Fig. 8b still said "unseen" in an earlier draft; it now reads "Hold-out score (4,000 held-out frames)".

### m10. Terminal screenshots (Figs. 5, 6a, 10c, 14c–d), Fig. 10b, supplementary material

> "The terminal screenshots ... are unreadable at print size. Fig. 10b repeats Table 8. Move these to supplementary material."

**Response.** Partly followed. We kept the gem5 terminal output in the main paper because it is the primary evidence for the profiling results, but made it readable: we re-ran the gem5 jobs and took new screenshots that show only the relevant output (Fig. 5: launch output; Fig. 6a: Stage 1 output for all 40 events; Fig. 10b: Stage 3 at 100% and 400%; Fig. 14c: per-stage profile; Fig. 14d, new: warm-cache scheduler profile). All are placed at one scale with their true aspect ratios. The configuration panel of Fig. 10b, which repeated Table 8, and the MD5 screenshot are dropped. All screenshots match the logs of the runs and are available on request. We can move them to supplementary material if the editor prefers.

### m11. Units: ~305 cm vs. 300 cm

> "Pick one wording."

**Response.** The paper now uses "10-ft (≈300 cm)" everywhere.

### m12. References

> "Add access dates to the web sources [2] and [6]. Reviewers may question the venues of the self-citations [19] (IJSREM) and [20] (Nat. Resour. Hum. Health, which doesn't fit an ASIL-D topic)."

**Response.** Access dates ("Accessed: Dec. 2, 2026") are added to [2] and [6]. We also checked the DOIs, volumes and pages of [12], [19], [20], [26] and [27], added the page range to [19], and noted Amendment No. 10 (Feb. 2019) of AIS-063:2005 in [53].

We kept [19] and [20] on purpose, and we state plainly that both are co-authored by S. Annamareddy. [19] is the closest earlier vehicle-alert system from our group (a post-crash SOS alert from a single inertial sensor), and [20] is the earlier confidence-based fusion work with 2-of-3 brake release and a watchdog, which our fusion stage builds on. Both are cited only to describe what those papers did (Section 2.1 and Table 1), and no result or claim of this paper depends on them. We agree that their venues are less selective than the rest of the list, and we will remove either one if the editor prefers.

## Further corrections made in later checks

In later rounds of checking we also corrected the following, none of which changes a main conclusion:

- Fig. 2 now says m = 65, and shows that coalescing is applied before load scaling.
- Time units are marked as "1 GHz" or "scaled to 50 MHz × 1.5" wherever they appear.
- The warm-cache sentence in Section 5.4 no longer calls the cold-cache totals conservative (MinorCPU warm dispatch is slower).
- Table 22 and Table 23 are reconciled in the text (they time different code regions).
- The Abstract now says that gem5 cycles do not feed back into the scheduler, and that the 0.000 critical-miss result is among the dispatched post-coalescing alerts (120.7 instead of 375.5 per run).
- The both_close limit, Eq. (1) and the door and speed settings of Table 4 are stated in full.
- A sentence in Section 5.3 wrongly said Bounded-Q4 beats Zone-FIFO only with 1.3× service times. It already does at 1.0×, and only Zone-LIFO newly overtakes it.
- Policy names are the same in all tables and figures, and the spelling is US throughout.
