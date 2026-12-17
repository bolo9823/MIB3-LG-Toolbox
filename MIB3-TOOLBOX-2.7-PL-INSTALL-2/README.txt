MIB3 Toolbox 2.8 (Polski) - VW MIB3 LG / MOI3 (SW 0883 / 0889 / 0890)
================================================================
Autor Toolboxa: Bolo9823.

Paczka USB instaluje tylko Toolbox: ekran "MIB3_Toolbox" w menu
serwisowym (GEM). Mody instalujesz, usuwasz i wlaczasz wlasnie tam
(MIB3_Toolbox > Mody):
  GPS_na_USB        GPS na USB - odbiornik u-blox USB dla nawigacji (most 1.2.1, MIT)
  Klimatyzacja      mod ekranu klimatyzacji v3.7 (dwie strefy, grzane fotele, okienka),
                    na bazie moda Jamesa111223 - tylko ekran 9.2"
  Sport_Monitor     Extended Sport Monitor 1.0.1, autor James111223 (wymaga adaptacji 5F
                    menu_display_SportHMI i menu_display_SportHMI_over_threshold_high = activated)
  Temperatura_opon  MOI3 TPMS Temperature 1.0.6, autor James111223 (temperatury opon na
                    ekranie TPMS; moze wymagac zmodyfikowanego oprogramowania RDKS / modul 65)
  CarPlay_AA        SmartLink 1.0.2, autor James111223 (publikacja za zgoda autora),
                    wersja PELNA albo LITE
                    obslugiwane: MOI3_EU_VW_R8830L (0883), R8890L (0889), R8900L (0890)
  FAZIT             Zdejmuje ochronę komponentu, odblokowuje nawigację oraz CarPlay/AA,
                    jednorazowa zmiana; stan radia zapisywany najpierw na pendrive)
  Offroad           wlasna zakladka Offroad w Danych jazdy (PROTOTYP: kompas, wysokosc,
                    skret kol)
  Kolor_ekranu      kolor akcentow radia (zapamietywany, ustawiany po kazdym starcie)
  Narzedzia         skanery danych auta i ekranow (tylko odczyt), logi, tryb awaryjny,
                    restart radia
Klimatyzacja, Sport Monitor, temperatura opon i CarPlay/AA instaluja sie i usuwaja ich
wlasnymi, niezmienionymi instalatorami, ktore wymagaja pendrive (FAT32) w porcie USB
radia; potem radio sie restartuje.

MENU INZYNIERSKIE (GEM):
Zanim cokolwiek wgrasz, menu inzynierskie radia musi byc odblokowane
programem diagnostycznym (VCDS / OBDeleven / ODIS) - adaptacja w module 5F.
Bez tego ekran "MIB3_Toolbox" w ogole sie nie pojawi.

Instalacja: rozpakuj na pusty pendrive, MENU (przytrzymaj) -> Aktualizacja
oprogramowania -> USB. Po starcie odczekaj ok. 2 min, potem otworz GEM.
Tryb awaryjny: po 4 nieudanych startach z rzedu mody sa wylaczane
("Wylacz tryb awaryjny" w Narzedziach).
Usuwanie: paczka MIB3-TOOLBOX-REMOVE usuwa tylko Toolbox (zainstalowane mody zostaja).

PROJEKT CALKOWICIE DARMOWY.
Nie placisz za to ani zlotowki. Jesli ktos ("specjalista", warsztat, ogloszenie
na OLX/Allegro) kaze sobie za to zaplacic albo twierdzi, ze to jego platna usluga -
naciaga Cie. Wszystko, co tu jest, mozesz wgrac sam za darmo.
