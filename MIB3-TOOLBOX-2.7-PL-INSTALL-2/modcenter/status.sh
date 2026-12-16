#!/bin/sh
# MOI3 Mod Center - status (GEM button)
unset LD_PRELOAD
V=/data/moi3-modcenter/view
if [ -f $V/status.txt ]; then cat $V/status.txt; else echo "Mod Center jeszcze startuje albo nie dziala - odczekaj 2 min po starcie radia."; fi
