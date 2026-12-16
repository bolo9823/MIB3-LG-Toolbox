#!/bin/sh
# MOI3 Mod Center - request "tyre_remove" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/tyre_remove 2>/dev/null || { echo "Cannot send the command - is the Toolbox running?"; exit 0; }
echo "Working..."
i=0
while [ -e $B/req/tyre_remove ] && [ $i -lt 240 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/tyre_remove ]; then
    rm -f $B/req/tyre_remove
    echo "The Toolbox is not responding - restart the radio and try again."
else
    cat $B/view/result_tyre_remove.txt
fi
