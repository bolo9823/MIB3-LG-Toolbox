#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Tyre temperature (TPMS) - MOI3 TPMS Temperature 1.0.6 ===
(author: James111223)
Shows the temperature of every tyre on the radio's tyre
pressure (TPMS) screen - as long as the car has TPMS sensors in
the wheels and passes this data to the radio.
NOTE: if no temperature is shown, the RDKS control unit
(module 65 - tyre pressure monitoring) needs modified software
so that it sends temperatures to the radio.
The radio mod itself does not change that.
Works on 8" and 9.2" screens (SW 0883 / 0890, original HMI).
ON / OFF after a radio restart.
INSTALL / REMOVE: USB stick in the USB port, then restart.
TXT
