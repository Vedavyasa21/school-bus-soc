#!/usr/bin/env bash
# Screenshot 1: five crossings step by step, RISC-V binary on gem5.
set -e
cd "$(dirname "$0")"
GEM5=${GEM5:-$HOME/gem5/build/RISCV/gem5.opt}
riscv64-linux-gnu-gcc -O2 -static -Wno-unused-function -march=rv64gc -mabi=lp64d -I../src -I../experiments_extra \
    crossing_demo.c ../src/sensor_input.c ../src/sensor_fusion.c ../src/danger_detection.c \
    ../src/priority_scheduler.c ../src/crossing_assist.c -o ../build/crossing_demo
"$GEM5" --outdir=../m5out/crossing_demo ../configs/school_bus_soc.py --binary ../build/crossing_demo --args "" \
    > results/gem5_crossing_demo.txt 2>/dev/null
[ -n "$NO_CLEAR" ] || clear
grep -E "CPU Model|Clock  " results/gem5_crossing_demo.txt
sed -n '/^CROSSING-ASSIST/,$p' results/gem5_crossing_demo.txt
