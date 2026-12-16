#!/bin/sh
# MOI3 Mod Center - request "gps_test_off" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/gps_test_off 2>/dev/null || { echo "Cannot send the command - is the Toolbox running?"; exit 0; }
echo "Working..."
i=0
while [ -e $B/req/gps_test_off ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/gps_test_off ]; then
    rm -f $B/req/gps_test_off
    echo "The Toolbox is not responding - restart the radio and try again."
else
    cat $B/view/result_gps_test_off.txt
fi
