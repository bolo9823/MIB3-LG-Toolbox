#!/bin/sh
# MOI3 Mod Center - GPS live, 30 s (GEM button)
unset LD_PRELOAD
V=/data/moi3-modcenter/view
echo "GPS live (every 2 s for 30 s):"
i=0
while [ $i -lt 15 ]; do
    if [ -f $V/gps_line.txt ]; then cat $V/gps_line.txt; else echo "no data"; fi
    sleep 2; i=$((i+1))
done
echo ""
[ -f $V/gps.txt ] && cat $V/gps.txt
