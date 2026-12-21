#!/bin/sh
# MOI3 Mod Center - request "screenshot" (GEM button): screenshot of the radio screen after 15 s, saved on the USB stick
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/screenshot 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/screenshot ] && [ $i -lt 60 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/screenshot ]; then
    rm -f $B/req/screenshot
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_screenshot.txt
fi
