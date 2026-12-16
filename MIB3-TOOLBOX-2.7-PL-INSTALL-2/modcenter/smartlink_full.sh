#!/bin/sh
# MOI3 Mod Center - request "smartlink_full" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/smartlink_full 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/smartlink_full ] && [ $i -lt 240 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/smartlink_full ]; then
    rm -f $B/req/smartlink_full
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_smartlink_full.txt
fi
