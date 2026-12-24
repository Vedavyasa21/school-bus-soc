#!/usr/bin/env bash
# gem5 cycle profile of the crossing-assist stage on both CPU models.
set -e
cd "$(dirname "$0")/.."
GEM5=${GEM5:-$HOME/gem5/build/RISCV/gem5.opt}
riscv64-linux-gnu-gcc -O2 -static -Wall -Wextra -march=rv64gc -mabi=lp64d -Isrc \
    experiments_crossing/profile_crossing.c src/crossing_assist.c src/sensor_input.c \
    -o build/crossing_prof
for cpu in timing minor; do
    "$GEM5" --outdir=m5out/crossing_$cpu configs/school_bus_soc.py \
        --binary build/crossing_prof --args "" --cpu-type $cpu \
        > experiments_crossing/results/gem5_crossing_$cpu.txt 2>&1
    grep -E "CPU Model|CA_" experiments_crossing/results/gem5_crossing_$cpu.txt
done
