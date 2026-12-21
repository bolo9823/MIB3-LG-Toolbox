#!/bin/sh
# MOI3 Mod Center - request "sport_on" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/sport_on 2>/dev/null || { echo "Cannot send the command - is the Toolbox running?"; exit 0; }
echo "Working..."
i=0
while [ -e $B/req/sport_on ] && [ $i -lt 240 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/sport_on ]; then
    rm -f $B/req/sport_on
    echo "The Toolbox is not responding - restart the radio and try again."
else
    cat $B/view/result_sport_on.txt
fi
