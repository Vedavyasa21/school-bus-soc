#!/usr/bin/env bash
# Screenshot 3: compares the C results with the separate Python version.
cd "$(dirname "$0")"
# script 2 rewrites the result files that script 3 reads, so they never run together
exec 9> /tmp/school_bus_results.lock
flock -n 9 || { echo "waiting for the other script to finish ..."; flock 9; }
echo "checking all crossings with the Python version (under a minute) ..."
python3 verify_crossing.py
