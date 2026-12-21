#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Sport Monitor - Extended Sport Monitor 1.0.1 ===
(author: James111223)
Adds an extra Sport Monitor page in the radio with car data:
temperatures, pressures, speed, gear - as far as the car's
gateway passes this data to the radio.
Works on 8" and 9.2" screens (SW 0883, original HMI).
REQUIRES an adaptation in module 5F (VCDS/OBDeleven):
 5F > Adaptation > Car_Function_Adaptations:
  menu_display_SportHMI = activated
  menu_display_SportHMI_over_threshold_high = activated
Without it the Sport Monitor page does not appear.
ON / OFF work IMMEDIATELY (no radio restart).
The Sport Monitor page (page2.jar) is now loaded by the
Toolbox itself: no background process, no installation
from a USB stick, no self-disabling.
An enabled mod starts about 15 s after the HMI starts.
Independent of the Offroad tab. The switch is also in the
HMI menu: System settings > MIB3 Toolbox.
TXT
