#!/bin/sh
# MOI3 Mod Center - remove (GEM screen, boot hook, /data/moi3-modcenter). The mods themselves stay.
USB_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 0
export PYTHONDONTWRITEBYTECODE=1
/usr/bin/python2.7 -B "$USB_ROOT/modcenter/modcenter.py" remove "$USB_ROOT" > "$USB_ROOT/MOI3-MODCENTER-REMOVE.log" 2>&1
sync
exit 0
