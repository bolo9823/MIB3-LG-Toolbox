#!/bin/sh
# MOI3 Mod Center - request "menu_hmi_on" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/menu_hmi_on 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/menu_hmi_on ] && [ $i -lt 240 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/menu_hmi_on ]; then
    rm -f $B/req/menu_hmi_on
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_menu_hmi_on.txt
fi
