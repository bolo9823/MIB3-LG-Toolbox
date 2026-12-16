#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Zakladka Offroad (PROTOTYP 1) ===
Dodaje przycisk "Offroad" w dolnym pasku Danych jazdy
(obok "Sport"). Strona Offroad pokazuje:
 - kompas i wysokosc (z GPS USB - most GPS musi dzialac),
 - skret kol (z kata kierownicy z auta).
Wlasna strona Toolboxa, nie fabryczny monitor offroad.
Wszystko tylko w pamieci - restart radia = oryginal.
WLACZ dziala od razu i po kazdym starcie, WYLACZ po restarcie.
TXT
