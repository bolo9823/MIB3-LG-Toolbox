#!/bin/sh
# MOI3 Mod Center - request "tyre_install" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/tyre_install 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/tyre_install ] && [ $i -lt 240 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/tyre_install ]; then
    rm -f $B/req/tyre_install
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_tyre_install.txt
fi
