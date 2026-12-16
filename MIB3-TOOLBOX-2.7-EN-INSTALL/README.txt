MIB3 Toolbox 2.7 (English) - VW MIB3 LG / MOI3 (SW 0883 / 0889 / 0890)
================================================================
The USB package installs only the Toolbox: screen "MIB3_Toolbox" in the
engineering menu (GEM). The mods are installed, removed and switched there
(MIB3_Toolbox > Mods):
  GPS_on_USB        GPS on USB - a u-blox USB receiver for the navigation (bridge 1.2.1, MIT)
  Climate           climate screen mod v3.7 (dual zone, seat heating, pop-ups) - 9.2" screen only
  Sport_Monitor     Extended Sport Monitor 1.0.1 (needs 5F adaptation menu_display_SportHMI
                    and menu_display_SportHMI_over_threshold_high = activated)
  Tyre_temperature  MOI3 TPMS Temperature 1.0.6 by James111223 (tyre temperatures on the
                    TPMS screen; may need modified RDKS / module 65 software)
  CarPlay_AA        SmartLink 1.0.2 by James111223 (published with permission), FULL or LITE
                    supported: MOI3_EU_VW_R8830L (0883), R8890L (0889), R8900L (0890)
  FAZIT             Removes component protection and unlocks navigation, CarPlay/Android Auto,
                    one-shot ksend; the radio state is saved to the USB stick first)
  Offroad           own Offroad tab in Driving data (PROTOTYPE: compass, altitude, wheel angle)
  Screen_colour     screen accent colour (remembered, re-applied after each start)
  Tools             car data / screen scanners (read-only), logs, safe mode, restart
Climate, Sport Monitor, tyre temperature and CarPlay/AA are installed/removed with their
own unchanged installers, which need a USB stick (FAT32) in the unit's USB port;
the unit restarts afterwards.

Install: extract to an empty USB stick, MENU (hold) -> Software update -> USB.
The GEM must be enabled (5F adaptation). Wait ~2 min after start-up.
Safe mode: after 4 unfinished boots in a row the mods are switched off ("Turn safe mode off").
Remove: MIB3-TOOLBOX-REMOVE removes only the Toolbox.
Free software. Not for sale - if you paid for it, you were scammed.
