#!/bin/sh
# MOI3 Mod Center - status (GEM button)
unset LD_PRELOAD
V=/data/moi3-modcenter/view
if [ -f $V/status.txt ]; then cat $V/status.txt; else echo "The Toolbox is still starting or not running - wait 2 min after the radio starts."; fi
