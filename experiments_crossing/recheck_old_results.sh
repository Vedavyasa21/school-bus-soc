#!/usr/bin/env bash
# Re-runs the v1.6 experiments in a temporary copy and compares every result file
# with the committed one.  Nothing in the project folder is changed.
cd "$(dirname "$0")/.."
P=$PWD
T=$(mktemp -d)
mkdir -p "$T/build" "$T/figures"
cp -r src experiments_extra "$T/"
cd "$T/experiments_extra"
rm -f results/*.csv results/analysis_printout.txt results/round2_*
M="../src/sensor_input.c ../src/sensor_fusion.c ../src/danger_detection.c ../src/priority_scheduler.c"
F="-O2 -Wno-unused-function -I ../src -I ."
for p in sweep dump sensitivity svc_sensitivity dump_holdout; do
    if [ $p = sensitivity ]; then m="../src/sensor_input.c ../src/sensor_fusion.c"; else m="$M"; fi
    gcc $F -o ../build/$p $p.c $m || exit 1
done
../build/sweep > /dev/null &
../build/dump results/frames.csv results/seed2024.csv > /dev/null &
../build/sensitivity > results/sensitivity.csv &
../build/svc_sensitivity > /dev/null &
../build/dump_holdout results/holdout_frames.csv > /dev/null &
wait
PY=python3; [ -x "$P/.venv/bin/python" ] && PY="$P/.venv/bin/python"
"$PY" analyze.py > results/analysis_printout.txt 2> /dev/null &
"$PY" analyze_round2.py > /dev/null 2>&1 &
wait
cd "$P"
bad=0; n=0
for f in $(cd "$T/experiments_extra/results" && ls *.csv analysis_printout.txt round2_*); do
    b=$f; f="$T/experiments_extra/results/$b"; n=$((n + 1))
    if cmp -s "$f" "experiments_extra/results/$b"; then echo "identical  $b"; else echo "DIFFERENT  $b"; bad=$((bad + 1)); fi
done
echo "$n result files compared, $bad different"
rm -rf "$T"
