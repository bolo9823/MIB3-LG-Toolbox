#!/bin/sh
# MOI3 Mod Center - request "car_send" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/car_send 2>/dev/null || { echo "Cannot send the command - is the Toolbox running?"; exit 0; }
echo "Working..."
i=0
while [ -e $B/req/car_send ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/car_send ]; then
    rm -f $B/req/car_send
    echo "The Toolbox is not responding - restart the radio and try again."
else
    cat $B/view/result_car_send.txt
fi
