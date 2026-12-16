#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Colour to the car (TEST) ===
Sends the chosen colour from the radio to the car - with the
same command the factory ambient menu sends on a colour change.
E.g. for a virtual cockpit that listens to the ambient colour.
CHECK - only shows whether the radio runs ambient support.
SEND - sends the saved colour (factory: blue).
If the car has no ambient module the message may not leave.
TXT
