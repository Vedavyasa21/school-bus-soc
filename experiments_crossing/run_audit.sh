#!/usr/bin/env bash
# Extra sensitivity runs of the second audit (Table 27, frame intervals) and
# their second computation in Python.  Writes only results/audit_*.csv.
set -e
cd "$(dirname "$0")"
SRC=../src
mkdir -p ../build results
gcc -O2 -Wall -Wextra -Wno-unused-function -I "$SRC" -I ../experiments_extra -o ../build/audit_sweeps \
    audit_sweeps.c $SRC/sensor_input.c $SRC/sensor_fusion.c $SRC/danger_detection.c $SRC/priority_scheduler.c $SRC/crossing_assist.c
../build/audit_sweeps
python3 verify_audit.py
python3 verify_combined.py
