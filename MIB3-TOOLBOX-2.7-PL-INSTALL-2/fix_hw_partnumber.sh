#!/bin/sh
# MIB3 Toolbox 2.23.3 (MOI3 Mod Center) - installs ONLY the Mod Center (GEM screen MIB3_Toolbox) and keeps the mod packages on the unit.
# The mods (GPS bridge, climate, Sport Monitor, SmartLink) are installed / removed / switched from the GEM.
# Mods that are already installed stay as they are.
USB_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 0
export PYTHONDONTWRITEBYTECODE=1
L="$USB_ROOT/MOI3-MODCENTER-INSTALL.log"
{
    echo "MIB3 Toolbox 2.23.3 (MOI3 Mod Center) - instalacja / install $(date)"
    /usr/bin/python2.7 -B "$USB_ROOT/modcenter/modcenter.py" install "$USB_ROOT" || echo "rc=$?"
    cat "$USB_ROOT/MODCENTER-INSTALL.txt" 2>/dev/null | grep -E "stored|HOOK|ESD|RESULT"
    echo "koniec / done $(date)"
} > "$L" 2>&1
sync
exit 0
