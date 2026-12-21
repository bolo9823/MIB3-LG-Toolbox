#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Tyre temperature (TPMS) - MOI3 TPMS Temperature 1.0.6 ===
(author: James111223)
On the tyre pressure (TPMS) screen of the radio it also shows
the temperature of each tyre - if the car has TPMS sensors in
the wheels and passes this data to the radio.
NOTE: if the temperature is not shown, the software of the
tyre pressure control unit (module 65) must be modified so
that it sends the temperatures to the radio.
The mod itself does not change that in the radio.
Works on 8" and 9.2" screens (SW 0883 / 0890, original HMI).
ON / OFF work IMMEDIATELY (no radio restart).
The mod (tyretemp.jar) is loaded by the Toolbox itself: no
background process, no installation from a USB stick.
An enabled mod starts about 15 s after the HMI starts.
The switch is also in the HMI menu:
System settings > MIB3 Toolbox.
TXT
