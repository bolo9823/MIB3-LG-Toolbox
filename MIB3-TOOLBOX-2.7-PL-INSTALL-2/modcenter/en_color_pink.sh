#!/bin/sh
# MOI3 Mod Center - request "color_pink" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/color_pink 2>/dev/null || { echo "Cannot send the command - is the Toolbox running?"; exit 0; }
echo "Working..."
i=0
while [ -e $B/req/color_pink ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/color_pink ]; then
    rm -f $B/req/color_pink
    echo "The Toolbox is not responding - restart the radio and try again."
else
    cat $B/view/result_color_pink.txt
fi
