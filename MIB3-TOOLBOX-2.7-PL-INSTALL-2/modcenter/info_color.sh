#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Kolor ekranu ===
Zmienia kolor akcentow radia (domyslnie niebieski) tak,
jakby kolor ustawial ambient auta. Kolory "(VW)" to kolory
z fabrycznej tabeli radia, reszta to kolory wlasne.
Wybrany kolor jest zapamietywany i wraca sam ok. 1 min
po kazdym starcie radia (takze po przejsciu dzien/noc).
"Niebieski - fabryczny" = powrot do oryginalu.
Dziala bez ambientu w aucie. Nic nie zmienia w plikach radia.
TXT
