#!/bin/sh
# MOI3 Mod Center
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/welcome_diag 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/welcome_diag ] && [ $i -lt 60 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/welcome_diag ]; then
    rm -f $B/req/welcome_diag
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_welcome_diag.txt
fi
