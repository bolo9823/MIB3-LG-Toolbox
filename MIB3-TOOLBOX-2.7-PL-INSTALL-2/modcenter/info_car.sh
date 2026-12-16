#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Kolor do auta (TEST) ===
Wysyla wybrany kolor z radia do auta - tym samym poleceniem,
ktore wysyla fabryczne menu ambientu przy zmianie koloru.
Np. dla wirtualnego kokpitu, ktory nasluchuje koloru ambientu.
SPRAWDZ - tylko pokazuje, czy radio ma obsluge ambientu auta.
WYSLIJ - wysyla zapamietany kolor (fabryczny: niebieski).
Jesli auto nie ma modulu ambientu, komunikat moze nie wyjsc.
TXT
