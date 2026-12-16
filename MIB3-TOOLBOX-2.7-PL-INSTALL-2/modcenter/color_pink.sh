#!/bin/sh
# MOI3 Mod Center - request "color_pink" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/color_pink 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/color_pink ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/color_pink ]; then
    rm -f $B/req/color_pink
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_color_pink.txt
fi
