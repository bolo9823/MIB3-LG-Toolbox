#!/bin/sh
# MOI3 Mod Center - GPS satellites (GEM button)
unset LD_PRELOAD
V=/data/moi3-modcenter/view
if [ -f $V/gps.txt ]; then cat $V/gps.txt; else echo "Brak danych GPS - Mod Center jeszcze startuje."; fi
