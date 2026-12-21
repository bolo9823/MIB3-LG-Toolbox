#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Sport Monitor - Extended Sport Monitor 1.0.1 ===
(autor: James111223)
Dodaje dodatkowa strone Sport Monitora w radiu z danymi z auta:
temperatury, cisnienia, predkosc, bieg - o ile gateway auta
przepuszcza te dane do radia.
Dziala na ekranach 8" i 9.2" (SW 0883, oryginalne HMI).
WYMAGA adaptacji w module 5F (VCDS/OBDeleven):
 5F > Adaptacja > Car_Function_Adaptations:
  menu_display_SportHMI = activated
  menu_display_SportHMI_over_threshold_high = activated
Bez tego strona Sport Monitora sie nie pokaze.
WLACZ / WYLACZ dziala OD RAZU (bez restartu radia).
Strone Sport Monitora (page2.jar) wczytuje teraz sam Toolbox:
nie ma procesu tla, instalacji z pendrive'a ani samowylaczania.
Wlaczony mod startuje ok. 15 s po starcie HMI.
Niezalezny od zakladki Offroad. Przelacznik jest tez w menu
HMI: Ustawienia systemu > MIB3 Toolbox.
TXT
