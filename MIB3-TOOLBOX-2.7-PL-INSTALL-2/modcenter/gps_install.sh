#!/bin/sh
# MOI3 Mod Center - request "gps_install" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/gps_install 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/gps_install ] && [ $i -lt 240 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/gps_install ]; then
    rm -f $B/req/gps_install
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_gps_install.txt
fi
