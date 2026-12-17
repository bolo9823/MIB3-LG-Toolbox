#!/bin/sh
# MOI3 Mod Center - request "offroad_icon_prev" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/offroad_icon_prev 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/offroad_icon_prev ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/offroad_icon_prev ]; then
    rm -f $B/req/offroad_icon_prev
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_offroad_icon_prev.txt
fi
