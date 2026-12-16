#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Sport Monitor - Extended Sport Monitor 1.0.1 ===
(mod by another author)
Adds an extra Sport Monitor page with car data:
temperatures, pressures, speed, gear - as far as the car's
gateway passes this data to the radio.
Works on 8" and 9.2" screens (SW 0883, original HMI).
NEEDS an adaptation in module 5F (VCDS/OBDeleven):
 5F > Adaptation > Car_Function_Adaptations:
  menu_display_SportHMI = activated
  menu_display_SportHMI_over_threshold_high = activated
Without it the Sport Monitor page does not appear.
ON / OFF after a radio restart.
INSTALL / REMOVE: USB stick in the USB port, then restart.
TXT
