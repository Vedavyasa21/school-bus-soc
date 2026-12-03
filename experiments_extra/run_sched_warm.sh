#!/usr/bin/env bash
# Reviewer round 2 (M9): warm-cache scheduler-stage profile on gem5 (new outdirs only).
set -e
cd "$(dirname "$0")/.."
GEM5=${GEM5:-$HOME/gem5/build/RISCV/gem5.opt}
riscv64-linux-gnu-gcc -O2 -static -Wall -Wextra -march=rv64gc -mabi=lp64d -Isrc \
    experiments_extra/profile_sched_warm.c src/sensor_input.c src/sensor_fusion.c \
    src/danger_detection.c src/priority_scheduler.c -o build/school_bus_soc_schedwarm
for cpu in timing minor; do
    out="experiments/results/schedwarm_${cpu}"
    mkdir -p "$out"
    "$GEM5" --outdir="$out" configs/school_bus_soc.py \
        --binary build/school_bus_soc_schedwarm --args "40 2024" --cpu-type "$cpu" > "$out/stdout.txt" 2>&1
    echo "== $cpu =="
    grep -E '^(policy|FIFO|FIXED|SAFETY)' "$out/stdout.txt"
done
