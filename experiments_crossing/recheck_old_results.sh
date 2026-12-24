#!/usr/bin/env bash
# Re-runs the v1.6 experiments in a temporary copy and compares every result file
# with the committed one.  Nothing in the project folder is changed.
cd "$(dirname "$0")/.."
T=$(mktemp -d)
mkdir -p "$T/build" "$T/figures"
cp -r src experiments_extra "$T/"
cd "$T/experiments_extra"
rm -f results/*.csv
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
cd "$OLDPWD"
bad=0; n=0
for f in "$T"/experiments_extra/results/*.csv; do
    b=$(basename "$f"); n=$((n + 1))
    if cmp -s "$f" "experiments_extra/results/$b"; then echo "identical  $b"; else echo "DIFFERENT  $b"; bad=$((bad + 1)); fi
done
echo "$n result files compared, $bad different"
rm -rf "$T"
