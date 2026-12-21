#!/bin/sh
# MOI3 Mod Center - request "fast_install" (GEM button)
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/fast_install 2>/dev/null || { echo "Cannot send the command - is the Toolbox running?"; exit 0; }
echo "Working..."
i=0
while [ -e $B/req/fast_install ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/fast_install ]; then
    rm -f $B/req/fast_install
    echo "The Toolbox is not responding - restart the radio and try again."
else
    cat $B/view/result_fast_install.txt
fi
