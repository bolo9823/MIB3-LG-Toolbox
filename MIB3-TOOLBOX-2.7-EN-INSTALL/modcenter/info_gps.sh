#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== GPS on USB - bridge 1.2.1 (MOI3 GNSS USB Bridge, MIT, free) ===
For MIB3 LG radios without their own GPS module.
A u-blox USB receiver (e.g. u-blox 7, VID 1546) plugged into the
radio's port (a powered USB 2.0 hub works) feeds the position
to the factory navigation.
- sets the receiver up: automotive mode, EGNOS (SBAS)
- remembers the last position and satellite data -> faster start
- sends positions to navigation only with a reliable 3D fix
- satellite and fix view in this menu
ON / OFF work immediately. INSTALL / REMOVE without a USB stick.
TXT
