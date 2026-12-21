#!/bin/sh
# MOI3 Mod Center - request "smartlink_update" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/smartlink_update 2>/dev/null || { echo "Cannot send the command - is the Toolbox running?"; exit 0; }
echo "Working..."
i=0
while [ -e $B/req/smartlink_update ] && [ $i -lt 240 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/smartlink_update ]; then
    rm -f $B/req/smartlink_update
    echo "The Toolbox is not responding - restart the radio and try again."
else
    cat $B/view/result_smartlink_update.txt
fi
