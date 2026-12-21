#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Offroad tab ===
Shows an "Offroad" button in the bottom bar of Driving data
(next to "Sport"), which the radio hides from the factory.
The button opens the radio's own offroad monitor - it needs
an active offroad SWaP code (bought/activated by the user).
The Toolbox activates nothing, it only shows the button.
Everything in memory only - radio restart = original.
ON and OFF work immediately (the tab appears / disappears
within a second). Independent of Sport Monitor.
TXT
