#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Wireless Android Auto - region ===
Removes component protection and unlocks navigation, CarPlay/Android Auto
One-time change - Cleaning sends the same command as the
original USB patch (ksend), then the radio restarts.
Needs a USB stick (FAT32): before the change the radio state
is backed up to it (folder MIB3-TOOLBOX-AA-REGION).
Without a USB stick nothing is changed.
READ - only saves the state to the stick, no changes.
TXT
