#!/bin/sh
# MOI3 Mod Center - request "color_lavender" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/color_lavender 2>/dev/null || { echo "Cannot send the command - is the Toolbox running?"; exit 0; }
echo "Working..."
i=0
while [ -e $B/req/color_lavender ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/color_lavender ]; then
    rm -f $B/req/color_lavender
    echo "The Toolbox is not responding - restart the radio and try again."
else
    cat $B/view/result_color_lavender.txt
fi
