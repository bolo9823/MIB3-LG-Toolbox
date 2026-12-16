#!/bin/sh
# MOI3 Mod Center - request "color_red" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/color_red 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/color_red ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/color_red ]; then
    rm -f $B/req/color_red
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_color_red.txt
fi
