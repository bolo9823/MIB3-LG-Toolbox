#!/bin/sh
# MOI3 Mod Center - request "color_green" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/color_green 2>/dev/null || { echo "Cannot send the command - is the Toolbox running?"; exit 0; }
echo "Working..."
i=0
while [ -e $B/req/color_green ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/color_green ]; then
    rm -f $B/req/color_green
    echo "The Toolbox is not responding - restart the radio and try again."
else
    cat $B/view/result_color_green.txt
fi
