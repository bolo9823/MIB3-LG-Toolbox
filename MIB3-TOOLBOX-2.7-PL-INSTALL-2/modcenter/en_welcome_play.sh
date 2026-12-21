#!/bin/sh
# MOI3 Mod Center - request "welcome_play" (GEM button): welcome_play of the radio screen after 15 s, saved on the USB stick
unset LD_PRELOAD
B=/data/moi3-modcenter
: > $B/req/welcome_play 2>/dev/null || { echo "Cannot send the command - is the Toolbox running?"; exit 0; }
echo "Working..."
i=0
while [ -e $B/req/welcome_play ] && [ $i -lt 60 ]; do sleep 1; i=$((i+1)); done
if [ -e $B/req/welcome_play ]; then
    rm -f $B/req/welcome_play
    echo "The Toolbox is not responding - restart the radio and try again."
else
    cat $B/view/result_welcome_play.txt
fi
