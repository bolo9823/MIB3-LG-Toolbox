#!/bin/sh
# MOI3 Mod Center - request "carscan" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/carscan 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/carscan ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/carscan ]; then
    rm -f $B/req/carscan
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_carscan.txt
fi
