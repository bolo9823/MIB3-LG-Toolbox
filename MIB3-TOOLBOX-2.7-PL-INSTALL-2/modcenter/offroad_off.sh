#!/bin/sh
# MOI3 Mod Center - request "offroad_off" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/offroad_off 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/offroad_off ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/offroad_off ]; then
    rm -f $B/req/offroad_off
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_offroad_off.txt
fi
