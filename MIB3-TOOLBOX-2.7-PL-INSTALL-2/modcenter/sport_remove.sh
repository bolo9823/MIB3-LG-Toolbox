#!/bin/sh
# MOI3 Mod Center - request "sport_remove" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/sport_remove 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/sport_remove ] && [ $i -lt 240 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/sport_remove ]; then
    rm -f $B/req/sport_remove
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_sport_remove.txt
fi
