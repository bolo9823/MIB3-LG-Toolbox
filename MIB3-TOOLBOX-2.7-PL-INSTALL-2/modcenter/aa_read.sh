#!/bin/sh
# MOI3 Mod Center - request "aa_read" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/aa_read 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/aa_read ] && [ $i -lt 90 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/aa_read ]; then
    rm -f $B/req/aa_read
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_aa_read.txt
fi
