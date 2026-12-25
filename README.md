# Event Coalescing and Zone-Priority Scheduling for a Low-Cost School-Bus Child-Detection Controller

**A Simulation and gem5 Profiling Study**

[![Release](https://img.shields.io/badge/release-v1.0--paper-blue)](https://github.com/Vedavyasa21/school-bus-soc/releases/tag/v1.0-paper)

---

## Overview

This repository contains the modular five-stage C controller model, gem5 RISC-V (`rv64gc`) platform configuration (`gem5 v25.1.0.1`), single-pipeline and per-event cycle-distribution profilers (`rdcycle`/`rdinstret` CSRs + gem5 `m5ops`), 100-seed / 13-load schedulability harness (`N=40` bursts, `N=1,000` finite long-horizon sweeps across 14 scheduling policies including `ZONE-LIFO`, `GLOBAL-LIFO`, `DROP-EXPIRED`, `BOUNDED-Q4`, and `LATEST-SLOT`), four 25 ms coalescing modes (`COAL_40_REFRAC`, `LONG_COAL`, `LONG_REFRAC25`, `LONG_LATEST25`) with staleness and episode-coverage audits, design (`1–100`) and unseen hold-out (`101–200`) fusion ROC/F1/F2, episode-clustered standing recall & 200-MC weight sweeps, C runtime invariant assertions (`P1–P4`), raw CSV logs, terminal captures (`evidence/`), and publication scripts supporting:

> *Event Coalescing and Zone-Priority Scheduling for a Low-Cost School-Bus Child-Detection Controller: A Simulation and gem5 Profiling Study*

### Controller & Experiment Artifacts (`src/` & `experiments_extra/`)

1. **Sensor Input (`src/sensor_input.c/.h`)**: Generates xorshift32-seeded synthetic multi-sensor frames (`ultrasonic 0–400 cm`, `proximity 3–150 cm`, `motion 0–100`, door state, and vehicle speed `km/h`) across six scenarios (`IDLE`, `APPROACH`, `CROSSING`, `STANDING`, `OBSTACLE`, `NOISE`), with `SENSOR_NOISE` emitting `24–76 cm` spurious echoes in `35%` of frames.
2. **Sensor Fusion (`src/sensor_fusion.c/.h` & `experiments_extra/sensitivity.c`)**: Normalized `35/25/40` weighted fusion with dual close-range confirmation (`both_close`) compared across four baselines (`Weighted-motion-only`, `2-of-3`, `Max-of-sensors`, `AND-fusion`) on 4,000 design seeds (`1–100`) and 4,000 unseen hold-out seeds (`101–200`) using F1, F2, FPR, episode-clustered `STANDING` SEs, and 200-draw ±20% Monte Carlo perturbations.
3. **Danger-Zone Classification & Invariants (`src/danger_detection.c/.h` & `experiments_extra/dump.c`)**: C integer floor arithmetic (`v_cms = ⌊1000*v/36⌋`, `d_stop = ⌊4*v_cms/10⌋ + ⌊v_cms^2/1000⌋`, `crit_cm = 100` idle else `max(150, 100 + d_stop)` up to `439 cm` at `15 km/h`). Verified via explicit C `assert()` checks for Properties `P1–P4` across all 4,040 frames and Seed 2024 Safety-Aware dispatch traces.
4. **Scheduling, Overload Baselines & Coalescing (`src/priority_scheduler.c/.h` & `experiments_extra/sweep.c`)**: Compares 14 queue policies (`FIFO`, `FIXED-SENSOR`, `SAFETY-AWARE`, `SA-RISK-ONLY`, `SA-AGING-ONLY`, `ZONE-FIFO`, `EDF`, `P-ZONE-FIFO`, `P-EDF`, `ZONE-LIFO`, `GLOBAL-LIFO`, `DROP-EXPIRED`, `BOUNDED-Q4`, `LATEST-SLOT`), four coalescing semantics (`COAL_40_REFRAC`, gap-chained DL-refreshed `LONG_COAL`, strict 40 ms `LONG_REFRAC25`, and `LONG_LATEST25`), and track/episode-level onset-to-completion safety coverage (`episode_metrics.csv`).
5. **gem5 RISC-V & Per-Event Cycle Profilers (`src/profile_stages.c` & `experiments_extra/profile_wcet.c`)**: Measures isolated stage cycles, single-pipeline deployment totals, and empirical per-event `min / p50 / p95 / max observed (cold-cache)` cycle distributions isolating `snprintf` formatting (`62.3%–64.5%`) on both `TimingSimpleCPU` and `MinorCPU`.

---

## Single-Command Reproduction

```bash
# 1) Compile & run 100-seed/13-load sweeps (14 policies), P1-P4 C assertions,
#    design + hold-out fusion sweeps, Holm-Bonferroni CIs, tables.json & 300-DPI figures
cd experiments_extra && bash run_all.sh && cd ..

# 2) Run gem5 RISC-V SE case studies, stage profiles, and per-event WCET distributions
make gem5-prof
~/gem5/build/RISCV/gem5.opt --outdir=experiments/results/prof_minor   configs/school_bus_soc.py --binary build/school_bus_soc_prof  --args "40 2024" --cpu-type minor
~/gem5/build/RISCV/gem5.opt --outdir=experiments/results/wcet_timing  configs/school_bus_soc.py --binary build/school_bus_soc_wcet  --args "40 2024" --cpu-type timing
~/gem5/build/RISCV/gem5.opt --outdir=experiments/results/wcet_minor   configs/school_bus_soc.py --binary build/school_bus_soc_wcet  --args "40 2024" --cpu-type minor
```

---

## Paper-to-Artifact Mapping

| Paper Artifact | Generator / Source | Raw Data / Archived Evidence |
|---|---|---|
| **Tables 1–8 & Figs. 1–4** | Static model parameters & diagrams (`src/*.h`, `make_figures3.py`) | `src/*.h`, `figures/fig_{system_arch,method_flow,danger_flow,gem5_arch}.png` |
| **Fig. 5 (gem5 banner)** | `experiments/run_experiments.py --demo` | `evidence/real_01_banner.png` |
| **Table 9 & Figs. 6–7** | `experiments_extra/dump.c` (P1–P4 assertions), `make_figures3.py` | `experiments_extra/results/{det,frames,seed2024}.csv`, `evidence/real_02_stage1.png` |
| **Tables 10–11 & Fig. 8** | `experiments_extra/sensitivity.c`, `make_figures3.py` | `experiments_extra/results/{sensitivity*,fusion_roc,fusion_holdout,standing_episodes}.csv`, `figures/fig_fusion_roc.png` |
| **Tables 12–13 & Figs. 9–10** | `experiments_extra/sweep.c`, `make_tables.py` | `experiments_extra/results/{sweep_all,sweep_ext}.csv`, `evidence/real_03_stage3.png` |
| **Tables 14–20 & Figs. 11–13** | `experiments_extra/sweep.c`, `make_tables.py`, `make_figures3.py` | `experiments_extra/results/{sweep_ext,coalesce_audit,episode_metrics,sweep_all}.csv`, `tables.json`, `figures/fig_{crit_vs_load,overload_baselines,tradeoff}.png` |
| **Tables 21–23 & Figs. 14–15** | `src/profile_stages.c`, `experiments_extra/profile_wcet.c` | `experiments/results/{demo_*,prof_*,wcet_*}/*`, `evidence/real_{04_prof,05_md5}.png`, `figures/fig_gem5_{profile,wcet}.png` |

---

## Deterministic Output Checksums (`run_all.sh`)

```text
29aff614915fff4e6ebff6b3c159508b  experiments_extra/results/sweep.csv
5da8b11ac371991f4fed03437d112601  experiments_extra/results/sweep_all.csv
1035cad44bb9817ba1fa4be1132b7776  experiments_extra/results/det.csv
d9e58dede65ae0fbb97d84b73ac69763  experiments_extra/results/sensitivity.csv
e3feb035ec456694c9250dace0eb4325  experiments_extra/results/fusion_roc.csv
d3fd0ed7b045ac2b7360de13c41a76e5  experiments_extra/results/sensitivity_mc.csv
```

## License

Released under the [MIT License](LICENSE).

## Extension: crossing assistance (branch `extension/crossing-assist`)

When the bus is stopped with the door open, the controller detects a person at the door, checks the road
with a (simulated) vehicle radar, signals GO only when it is clear, keeps watching during the crossing, and
sends a CRITICAL V2V STOP alert through the existing scheduler if a vehicle appears.

| Path | Purpose |
|---|---|
| `src/crossing_assist.c/.h` | GO / HOLD / ABORT state machine (integer C) |
| `experiments_crossing/run_crossing.sh` | builds and runs the simulation (about 20 s) |
| `experiments_crossing/verify_crossing.py` | separate Python re-implementation; compares all 4,800 crossings |
| `experiments_crossing/run_gem5_crossing.sh` | gem5 cycle profile on both CPU models |
| `experiments_crossing/analyze_crossing.py` | statistics and Figs. 16-17 |
| `experiments_crossing/build_paper.py` | builds the extended paper from the v1.6 DOCX |
| `experiments_crossing/paper_audit_fixes.py` | audit corrections, applied by `build_paper.py` |
| `experiments_crossing/check_old_tables.py` | recomputes Tables 9-23 from the result files and the stored gem5 output and compares them with the paper |
| `experiments_crossing/check_paper_numbers.py` | checks the numbers of Section 5.5, the citations and the numbering |
| `experiments_crossing/show_1_demo.sh` ... `show_4_gem5.sh` | short terminal output for screenshots |
| `experiments_crossing/recheck_old_results.sh` | re-runs the v1.6 experiments in a temporary copy and compares the CSV files |

Simulation only: the sensors do not identify a child, and all road, radar and driver parameters are assumptions.
