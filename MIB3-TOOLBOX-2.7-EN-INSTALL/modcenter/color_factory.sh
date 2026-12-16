#!/bin/sh
# MOI3 Mod Center - request "color_factory" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/color_factory 2>/dev/null || { echo "Cannot send the command - is the Toolbox running?"; exit 0; }
echo "Working..."
i=0
while [ -e $B/req/color_factory ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/color_factory ]; then
    rm -f $B/req/color_factory
    echo "The Toolbox is not responding - restart the radio and try again."
else
    cat $B/view/result_color_factory.txt
fi
