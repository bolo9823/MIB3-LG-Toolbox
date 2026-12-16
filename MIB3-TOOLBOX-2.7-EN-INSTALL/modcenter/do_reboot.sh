#!/bin/sh
# MOI3 Mod Center - restart helper (own systemd unit, steps logged to reboot.log).
# Uses the unit's own VW/LG restart script - the one behind dsi.powermanagement.rebootSystem
# (sync, emergency read-only remount, reset line to the car-side controller, halt).
# "systemctl reboot" is NOT used: on this unit it stops the services but never resets the hardware.
L=/data/moi3-modcenter/reboot.log
log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> $L; sync; }
log "start (delay ${1:-3} s), system state: $(systemctl is-system-running 2>&1)"
sleep ${1:-3}
sync; sync
if [ -f /etc/vw_fs_reboot_pso.sh ]; then
    log "try: /etc/vw_fs_reboot_pso.sh (factory rebootSystem path)"
    /bin/bash /etc/vw_fs_reboot_pso.sh >> $L 2>&1
    log "returned rc=$? - restart by hand"
else
    log "/etc/vw_fs_reboot_pso.sh missing - restart by hand"
fi
