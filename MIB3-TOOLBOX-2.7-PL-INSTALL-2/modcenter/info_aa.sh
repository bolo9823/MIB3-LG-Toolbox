#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== FAZIT (BETA) ===
Odblokowuje Nawigacje,Carplay/AA, zdejmuje ochronę komponentu
Jednorazowa zmiana - przycisk ODBLOKUJ wysyla to samo
polecenie co oryginalna lata z pendrive (ksend),
potem radio samo sie restartuje.
Wymaga pendrive (FAT32): przed zmiana zapisuje na nim
kopie stanu radia (folder MIB3-TOOLBOX-AA-REGION).
Bez pendrive nic nie zostanie zmienione.
ODCZYTAJ - tylko zapis stanu na pendrive, bez zmian.
TXT
