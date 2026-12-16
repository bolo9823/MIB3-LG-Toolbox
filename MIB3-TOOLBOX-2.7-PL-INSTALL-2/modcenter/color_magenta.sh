#!/bin/sh
# MOI3 Mod Center - request "color_magenta" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/color_magenta 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/color_magenta ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/color_magenta ]; then
    rm -f $B/req/color_magenta
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_color_magenta.txt
fi
