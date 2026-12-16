#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Offroad tab (PROTOTYPE 1) ===
Adds an "Offroad" button to the bottom bar of Driving data
(next to "Sport"). The Offroad page shows:
 - compass and altitude (from the USB GPS - the GPS bridge
   must be running),
 - wheel angle (from the car's steering angle).
The Toolbox's own page, not the factory offroad monitor.
Everything in memory only - radio restart = original.
ON works immediately and after every start, OFF after restart.
TXT
