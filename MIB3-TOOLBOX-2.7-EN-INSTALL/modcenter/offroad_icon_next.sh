#!/bin/sh
# MOI3 Mod Center - request "offroad_icon_next" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/offroad_icon_next 2>/dev/null || { echo "Cannot send the command - is the Toolbox running?"; exit 0; }
echo "Working..."
i=0
while [ -e $B/req/offroad_icon_next ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/offroad_icon_next ]; then
    rm -f $B/req/offroad_icon_next
    echo "The Toolbox is not responding - restart the radio and try again."
else
    cat $B/view/result_offroad_icon_next.txt
fi
