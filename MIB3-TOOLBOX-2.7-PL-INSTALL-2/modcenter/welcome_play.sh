#!/bin/sh
# MOI3 Mod Center - request "welcome_play" (GEM button): welcome_play of the radio screen after 15 s, saved on the USB stick
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/welcome_play 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/welcome_play ] && [ $i -lt 60 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/welcome_play ]; then
    rm -f $B/req/welcome_play
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_welcome_play.txt
fi
