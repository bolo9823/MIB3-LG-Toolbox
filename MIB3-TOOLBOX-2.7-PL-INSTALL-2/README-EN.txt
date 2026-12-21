MIB3 Toolbox 2.23.3 (English) - VW MIB3 LG / MOI3 (SW 0883 / 0889 / 0890)
================================================================
Toolbox author: Bolo9823.

The USB package installs only the Toolbox: screen "MIB3_Toolbox" in the
engineering menu (GEM). The mods are installed, removed and switched there
(MIB3_Toolbox > Mods):
  GPS_on_USB        GPS on USB - a u-blox USB receiver for the navigation (bridge 1.2.1, MIT)
  Climate           climate screen mod v3.8 (dual zone, seat heating, pop-ups), based on
                    James111223's mod - 9.2" screen only
  Sport_Monitor     Extended Sport Monitor 1.0.1 by James111223 (needs 5F adaptation
                    menu_display_SportHMI and ..._over_threshold_high = activated)
                    (Toolbox fix: a momentary drawing error no longer switches the page off)
  Tyre_temperature  MOI3 TPMS Temperature 1.0.6 by James111223 (tyre temperatures on the
                    TPMS screen; may need modified RDKS / module 65 software)
  CarPlay_AA        SmartLink 1.0.2 by James111223 (published with permission), FULL or LITE
                    supported: MOI3_EU_VW_R8830L (0883), R8890L (0889), R8900L (0890)
  FAZIT.            cleaning Fazit and activation FEC/SWAP (experience),
                    one-shot ksend; the radio state is saved to the USB stick first)
  Offroad           own Offroad tab in Driving data (PROTOTYPE: compass, altitude, wheel angle)
  Screen_colour     screen accent colour (remembered, re-applied after each start)
  Tools             car data / screen scanners (read-only), logs, safe mode, restart
Climate, Sport Monitor, tyre temperature and CarPlay/AA are installed/removed with their
own unchanged installers, which need a USB stick (FAT32) in the unit's USB port;
the unit restarts afterwards.

ENGINEERING MENU (GEM):
Before installing anything, the radio's engineering menu must be unlocked with a
diagnostic program (VCDS / OBDeleven / ODIS) - an adaptation in module 5F.
Without it the "MIB3_Toolbox" screen does not appear at all.

Install: extract to an empty USB stick, MENU (hold) -> Software update -> USB.
Wait ~2 min after start-up, then open the GEM.
Safe mode: after 4 unfinished boots in a row the mods are switched off ("Turn safe mode off").
Remove: MIB3-TOOLBOX-REMOVE removes only the Toolbox.

COMPLETELY FREE PROJECT.
You pay nothing for this. If anyone (a "specialist", a shop, a listing) charges you
for it or claims it is their paid service, they are scamming you. Everything here you
can install yourself for free.
