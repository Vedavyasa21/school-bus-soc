#!/usr/bin/env bash
# Screenshot 3: compares the C results with the separate Python version.
cd "$(dirname "$0")"
echo "checking all crossings with the Python version (under a minute) ..."
python3 verify_crossing.py
