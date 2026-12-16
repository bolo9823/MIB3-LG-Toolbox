#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Klimatyzacja - mod ekranu klimatyzacji v3.7 ===
(na bazie moda klimatyzacji innego autora)
- dwie strefy: temperatura kierowcy i pasazera symetrycznie
- grzanie foteli kierowcy i pasazera nad temperaturami,
  zolte kreski poziomu, fabryczne piktogramy
- przyciski A/C i obieg wewnetrzny, napis Auto / Recznie
- obwodki przyciskow reaguja na czujnik zblizeniowy
- okienka przy zmianach z panelu klimatyzacji: temperatura
  u gory, na dole pasek fotel / obieg / nawiew / A/C / fotel
Tylko ekran 9.2" (na 8" instalator odmowi - nic nie zmieni).
WLACZ / WYLACZ po restarcie radia.
ZAINSTALUJ / USUN: pendrive w porcie USB, potem restart.
TXT
