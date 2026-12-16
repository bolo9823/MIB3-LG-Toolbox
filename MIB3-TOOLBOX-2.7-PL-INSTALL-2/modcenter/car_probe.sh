#!/bin/sh
# MOI3 Mod Center - request "car_probe" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/car_probe 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/car_probe ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/car_probe ]; then
    rm -f $B/req/car_probe
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_car_probe.txt
fi
