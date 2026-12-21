#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== GPS na USB - most 1.2.1 (MOI3 GNSS USB Bridge, MIT, darmowy) ===
Dla ludzi, ktorzy NIE maja modulu OCU - radio nie ma wtedy
wlasnego GPS. Jesli auto ma OCU, ten mod nie jest potrzebny.
Odbiornik u-blox na USB (np. u-blox 7, VID 1546) wpiety do portu
radia (mozna przez hub USB 2.0 z zasilaniem) podaje pozycje do
fabrycznej nawigacji.
- ustawia odbiornik: tryb samochodowy, EGNOS (SBAS)
- pamieta ostatnia pozycje i dane satelitow -> szybszy start
- wysyla pozycje do nawigacji dopiero przy pewnym fixie 3D
- podglad satelitow i stanu fixa w tym menu
WLACZ / WYLACZ dziala od razu.
Pierwsze WLACZ samo instaluje most (bez pendrive).
ZAINSTALUJ / AKTUALIZUJ: tu. Testy i usuwanie: Narzedzia -> GPS.
TXT
