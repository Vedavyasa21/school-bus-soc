#!/usr/bin/env bash
# Screenshot 2: runs the whole crossing simulation again and prints Tables 25 and 26.
set -e
cd "$(dirname "$0")"
# script 2 rewrites the result files that script 3 reads, so they never run together
exec 9> /tmp/school_bus_results.lock
flock -n 9 || { echo "waiting for the other script to finish ..."; flock 9; }
echo "running 4,800 crossings and 31,200 queue simulations (about 20 s) ..."
bash run_crossing.sh > /dev/null
[ -n "$NO_CLEAR" ] || clear
python3 print_results.py
