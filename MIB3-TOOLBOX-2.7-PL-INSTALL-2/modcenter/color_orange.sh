#!/bin/sh
# MOI3 Mod Center - request "color_orange" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/color_orange 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/color_orange ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/color_orange ]; then
    rm -f $B/req/color_orange
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_color_orange.txt
fi
