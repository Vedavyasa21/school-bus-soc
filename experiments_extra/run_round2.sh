#!/usr/bin/env bash
# Round-2 reviewer additions. Writes only NEW result files; the v1.0-paper CSVs are untouched.
#   results/svc_sensitivity.csv  - M7 service-time +/-30 % sweep (14 policies, LONG_RAW & LONG_REFRAC25)
#   results/holdout_frames.csv   - m1/m8 hold-out frames (seeds 101-200) with P1-P4 assertions
set -e
cd "$(dirname "$0")"
SRC=../src
MODS="$SRC/sensor_input.c $SRC/sensor_fusion.c $SRC/danger_detection.c $SRC/priority_scheduler.c"
mkdir -p ../build results
gcc -O2 -Wall -Wextra -Wno-unused-function -I "$SRC" -I . -o ../build/svc_sensitivity svc_sensitivity.c $MODS
gcc -O2 -Wall -Wextra -I "$SRC" -o ../build/dump_holdout dump_holdout.c $MODS
../build/dump_holdout results/holdout_frames.csv
../build/svc_sensitivity
md5sum results/svc_sensitivity.csv results/holdout_frames.csv
