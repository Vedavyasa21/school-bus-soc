#!/usr/bin/env bash
# Screenshot 4: gem5 cycle profile of the crossing-assist stage on both CPU models.
cd "$(dirname "$0")"
echo "gem5 cycle profile of the crossing-assist stage (8,000 radar ticks, 1 GHz)"
bash run_gem5_crossing.sh
