#!/usr/bin/env bash
# Builds and runs the crossing-assist experiments.  Writes only to
# experiments_crossing/results/; no file of the original paper is touched.
set -e
cd "$(dirname "$0")"
SRC=../src
MODS="$SRC/sensor_input.c $SRC/sensor_fusion.c $SRC/danger_detection.c $SRC/priority_scheduler.c $SRC/crossing_assist.c"
mkdir -p ../build results
gcc -O2 -Wall -Wextra -Wno-unused-function -I "$SRC" -I ../experiments_extra \
    -o ../build/crossing_sweep crossing_sweep.c $MODS
../build/crossing_sweep
md5sum results/episodes.csv results/controller_sweep.csv results/scheduler_sweep.csv
