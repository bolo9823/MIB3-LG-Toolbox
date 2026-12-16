#!/bin/sh
# MOI3 Mod Center - GPS live, 30 s (GEM button)
unset LD_PRELOAD
V=/data/moi3-modcenter/view
echo "GPS na zywo (co 2 s przez 30 s):"
i=0
while [ $i -lt 15 ]; do
    if [ -f $V/gps_line.txt ]; then cat $V/gps_line.txt; else echo "brak danych"; fi
    sleep 2; i=$((i+1))
done
echo ""
[ -f $V/gps.txt ] && cat $V/gps.txt
