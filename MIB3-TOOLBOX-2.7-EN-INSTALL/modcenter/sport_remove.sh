#!/bin/sh
# MOI3 Mod Center - request "sport_remove" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/sport_remove 2>/dev/null || { echo "Cannot send the command - is the Toolbox running?"; exit 0; }
echo "Working..."
i=0
while [ -e $B/req/sport_remove ] && [ $i -lt 240 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/sport_remove ]; then
    rm -f $B/req/sport_remove
    echo "The Toolbox is not responding - restart the radio and try again."
else
    cat $B/view/result_sport_remove.txt
fi
