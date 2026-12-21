#!/bin/sh
# MOI3 Mod Center - request "fast_restore" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/fast_restore 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/fast_restore ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/fast_restore ]; then
    rm -f $B/req/fast_restore
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_fast_restore.txt
fi
