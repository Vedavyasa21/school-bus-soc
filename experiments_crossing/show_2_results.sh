#!/usr/bin/env bash
# Screenshot 2: runs the whole crossing simulation again and prints Tables 25 and 26.
set -e
cd "$(dirname "$0")"
echo "running 4,800 crossings and 31,200 queue simulations (about 20 s) ..."
bash run_crossing.sh > /dev/null
[ -n "$NO_CLEAR" ] || clear
python3 print_results.py
