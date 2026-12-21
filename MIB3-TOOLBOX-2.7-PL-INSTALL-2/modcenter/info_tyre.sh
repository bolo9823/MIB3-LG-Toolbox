#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Temperatura opon (TPMS) - MOI3 TPMS Temperature 1.0.6 ===
(autor: James111223)
Na ekranie kontroli cisnienia w oponach (TPMS) w radiu pokazuje
dodatkowo temperature kazdej opony - o ile auto ma czujniki
TPMS w kolach i podaje te dane do radia.
UWAGA: jesli temperatura sie nie wyswietla, potrzebna jest
modyfikacja oprogramowania sterownika RDKS (modul 65 - kontrola
cisnienia w oponach), zeby wysylal temperatury do radia.
Sam mod w radiu tego nie zmienia.
Dziala na ekranach 8" i 9.2" (SW 0883 / 0890, oryginalne HMI).
WLACZ / WYLACZ dziala OD RAZU (bez restartu radia).
Mod (tyretemp.jar) wczytuje sam Toolbox: nie ma procesu tla ani
instalacji z pendrive'a. Wlaczony mod startuje ok. 15 s po
starcie HMI. Przelacznik jest tez w menu HMI:
Ustawienia systemu > MIB3 Toolbox.
TXT
