#!/bin/sh
# MOI3 Mod Center - request "climate_update" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/climate_update 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/climate_update ] && [ $i -lt 240 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/climate_update ]; then
    rm -f $B/req/climate_update
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_climate_update.txt
fi
