#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Climate - climate screen mod v3.8 ===
(based on James111223's climate mod)
- dual zone: driver and passenger temperature symmetrical
- driver and passenger seat heating above the temperatures,
  yellow level bars, factory pictograms
- A/C and recirculation buttons, Auto / Manual label
- button outlines react to the proximity sensor
- pop-ups for changes from the climate panel: temperature on
  top, bar at the bottom: seat / recirculation / airflow / A/C / seat
9.2" screen only (on 8" the installer refuses - nothing changes).
ON / OFF take effect after a radio restart.
The first ON installs the mod by itself: put a USB stick
(FAT32) in the radio's USB port, the radio restarts itself.
Later ON / OFF work after a radio restart.
A new Toolbox version may bring a newer mod: press UPDATE.
TXT
