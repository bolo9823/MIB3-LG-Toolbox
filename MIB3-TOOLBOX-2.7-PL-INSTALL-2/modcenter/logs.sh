#!/bin/sh
# MOI3 Mod Center - request "logs" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/logs 2>/dev/null || { echo "Nie moge wyslac polecenia - Mod Center nie dziala?"; exit 0; }
echo "Wykonuje..."
i=0
while [ -e $B/req/logs ] && [ $i -lt 150 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/logs ]; then
    rm -f $B/req/logs
    echo "Mod Center nie odpowiada - zrestartuj radio i sprobuj ponownie."
else
    cat $B/view/result_logs.txt
fi
