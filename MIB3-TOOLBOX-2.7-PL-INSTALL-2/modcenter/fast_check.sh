#!/bin/sh
# MOI3 Mod Center - request "fast_check" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/fast_check 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/fast_check ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/fast_check ]; then
    rm -f $B/req/fast_check
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_fast_check.txt
fi
