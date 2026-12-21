# MIB3 Toolbox

**PL** · [English below](#english)

Zestaw modów do radia **VW MIB3 LG (MOI3)** sterowany z menu inżynierskiego (GEM) oraz z menu **MIB3 Toolbox** w ustawieniach systemu radia. Jedna paczka USB instaluje Toolbox; mody włączasz, wyłączasz i usuwasz już w samym radiu. Autor Toolboxa: **Bolo9823**.

> **Projekt jest całkowicie darmowy.** Jeśli ktoś („specjalista”, warsztat, ogłoszenie na OLX/Allegro) każe sobie za to zapłacić albo twierdzi, że to jego płatna usługa – naciąga Cię. Wszystko tu możesz wgrać sam, za darmo.

**Język:** Toolbox (menu GEM, menu w HMI i komunikaty) jest **po polsku, gdy w radiu ustawiony jest język polski**, a przy każdym innym języku radia przełącza się na **angielski**. Zmiana języka w radiu działa od razu, bez restartu.

**Wydanie: 2.22.8** · testowane na jednym samochodzie: Golf 7, MIB3 LG (MOI3) 9,2", SW 0883, firmware H40.272.304. Obsługiwane wersje: SW 0883 / 0889 / 0890. Na innych radiach i autach nie sprawdzałem – instalujesz na własną odpowiedzialność.

## Co to daje

### CarPlay / Android Auto (SmartLink) – główny mod
Mod **SmartLink 1.0.2** (James111223) rozszerza CarPlay i Android Auto w radiu MIB3 LG. Toolbox instaluje go w wersji **PEŁNEJ** albo **LITE** (z GEM i z menu w HMI) i potrafi go zaktualizować lub usunąć.

Obie wersje:
- **CarPlay z obsługą wielodotyku** (multi-touch) na ekranie głównym,
- **Android Auto na pełnym ekranie** radia, także z multi-touch,
- naprawiona obsługa listy **iAP2** oraz most listy **połączeń i kontaktów CarPlay**,
- CarPlay **nie robi się czarny**, gdy pojawia się małe okienko czujników parkowania (PDC).

Dodatkowo wersja **PEŁNA** (funkcje Active Info Display, czyli zestawu wskaźników):
- **mapa z CarPlay / Android Auto na ekranie w zestawie wskaźników** (liczniki),
- **zmiana skali (zoom) mapy na zestawie wskaźników** klawiszami na kierownicy.

W wersji **LITE** nie ma funkcji zestawu wskaźników (mapa i zoom są wyłączone, opcja mapy na zestawie jest domyślnie wyłączona i ma tak zostać).

### Offroad – zakładka w „Danych jazdy”
Dodaje fabryczny monitor offroad (kąt kół, wysokość, kompas) jako zakładkę obok Sport. Wymaga aktywnego kodu SWaP „offroad” – Toolbox niczego nie aktywuje, tylko pokazuje zakładkę.

![Offroad](docs/img/offroad.png)

### Sport Monitor – druga strona „Wskaźnika mocy”
Lista z obrotami, mocą, momentem, ciśnieniem doładowania, temperaturami (olej, płyn, skrzynia), biegiem, napięciem i przyspieszeniami. Wymaga adaptacji w module 5F: `menu_display_SportHMI` i `menu_display_SportHMI_over_threshold_high` = activated. Dane, których auto nie wysyła, są pokazane jako „—”.

![Sport Monitor](docs/img/sport-monitor-list.png)

### Klimatyzacja – przyciski A/C i obiegu zamkniętego, ikony w okienku popup
Mod ekranu klimatyzacji (na bazie moda Jamesa111223, który wymagał poprawki dla dwóch stref). Dodano przycisk **A/C** i przycisk **obiegu zamkniętego** oraz ikony w okienku **popup** po zmianie nawiewu. Tylko ekran 9,2".

![Klimatyzacja](docs/img/climate.png)

### Menu „MIB3 Toolbox” w ustawieniach systemu
Mody włączasz i wyłączasz bez wchodzenia do GEM: Offroad, Sport Monitor, temperatura opon, kolor ekranu, klimatyzacja, CarPlay / Android Auto, stan GPS na USB, narzędzia (restart radia, zapis logów, zrzut ekranu). Menu jest włączone domyślnie, wyłączysz je w GEM (Narzędzia → Menu Toolbox w HMI). Język: polski, gdy radio ma język polski, w pozostałych przypadkach angielski.

![Menu Toolbox w HMI](docs/img/toolbox-menu-hmi.png)

### Pozostałe mody (instalacja i włączanie w GEM: MIB3_Toolbox → Mody)

| Mod | Co robi |
|---|---|
| **Temperatura_opon** | temperatury opon na ekranie TPMS; może wymagać zmodyfikowanego oprogramowania RDKS / modułu 65 |
| **CarPlay_AA** | SmartLink 1.0.2 (patrz wyżej), wersja LITE lub PEŁNA |
| **FAZIT** | Usuwa CP oraz aktywuje FEC/SWAP (eksperymentalne); jednorazowa zmiana, stan radia zapisywany wcześniej na pendrive) |
| **GPS_na_USB** | odbiornik u-blox na USB dla nawigacji – tylko dla aut **bez** modułu OCU (most 1.2.1, MIT) |
| **Kolor_ekranu** | kolor akcentów radia, zapamiętywany i ustawiany po każdym starcie; „Fabryczny / wyłączony” niczego nie wysyła (bezpieczne w aucie z prawdziwym ambiente) |
| **Narzędzia** | logi, tryb awaryjny, menu w HMI, GPS (testy), szybki start (eksperymentalny, domyślnie nieinstalowany), zrzut ekranu, restart |

## Wymagania

1. Odblokowane **menu inżynierskie** (GEM) – adaptacja w module 5F programem diagnostycznym (VCDS / OBDeleven / ODIS). Bez tego ekran „MIB3_Toolbox” się nie pojawi.
2. Pendrive **FAT32** (potrzebny też przy instalacji modów: klimatyzacja, Sport Monitor, temperatura opon, CarPlay/AA).
3. Mody poszczególne mają własne wymagania (kody SWaP, adaptacje) – patrz opisy powyżej.

## Instalacja

1. Rozpakuj `MIB3-TOOLBOX-2.22.8-INSTALL.zip` na pusty pendrive (FAT32).
2. Radio: przytrzymaj **MENU** → *Aktualizacja oprogramowania* → USB.
3. Po restarcie odczekaj ok. 2 minut, potem otwórz GEM i ekran **MIB3_Toolbox** (albo menu *MIB3 Toolbox* w ustawieniach systemu).
4. W **Mody** zainstaluj i włącz wybrane mody (jeden mod = zwykłe WŁĄCZ / WYŁĄCZ).

**Tryb awaryjny:** po 4 nieudanych startach z rzędu mody są wyłączane (włączysz je w Narzędzia → „Wyłącz tryb awaryjny”).

## Usuwanie

`MIB3-TOOLBOX-2.22.8-REMOVE.zip` usuwa **tylko Toolbox** (wpis w skrypcie startowym, ekran GEM, pliki). Zainstalowane mody (klimatyzacja, CarPlay/AA) zostają w radiu – usuń je wcześniej przyciskami USUŃ w GEM.

## Zmiany w modach Jamesa111223 (za jego zgodą)

- **Sport Monitor:** chwilowy błąd rysowania strony (np. `NullPointerException` / `IndexOutOfBoundsException` podczas przebudowy widoków) nie wyłącza już strony do restartu; błąd jest ponawiany co 0,1 s i zapisywany do `ui_error.txt`. Ciśnienie doładowania na liście jest pokazywane jako nadciśnienie (bezwzględne − 1,013 bar), a poniżej 1000 obr/min jako 0 (sygnał z auta potrafi zostać na ostatniej wartości). Duży fabryczny zegar doładowania nie jest zmieniany.
- **Klimatyzacja 3.8:** poprawiona ikona okienka dla nawiewu „szyba + twarz”.

## Podziękowania i uwagi

- **James111223** – pomysł i kod Sport Monitor (`page2.jar`), klimatyzacji, temperatury opon (TPMS) i SmartLink (CarPlay/AA). Dziękuję za zgodę na publikację i modyfikacje.
- Łatka regionu Android Auto bezprzewodowego – autor nieznany (nick nie jest mi znany).
- Toolbox (menu GEM, menu w HMI, kolor ekranu, agenci, instalator): **Bolo9823**.
- Toolbox nie omija licencji, kodów SWaP ani zabezpieczeń radia. Używasz na własne ryzyko; zawsze miej fabryczną kopię oprogramowania radia.

---

<a id="english"></a>

# MIB3 Toolbox (English)

A set of mods for the **VW MIB3 LG (MOI3)** head unit, controlled from the engineering menu (GEM) and from the **MIB3 Toolbox** menu in the radio's system settings. One USB package installs the Toolbox; you then switch the mods on, off and remove them from the radio itself. Toolbox author: **Bolo9823**.

> **This project is completely free.** If anyone (a "specialist", a garage, an online listing) asks you to pay for it or says it is their paid service, they are scamming you. You can install everything yourself for free.

**Language:** the Toolbox (GEM menu, HMI menu and messages) is **in Polish when the radio language is set to Polish**, and switches to **English for any other radio language**. Changing the radio language takes effect immediately, without a restart.

**Release: 2.22.8** · tested on a single car: Golf 7, MIB3 LG (MOI3) 9.2", SW 0883, firmware H40.272.304. Supported versions: SW 0883 / 0889 / 0890. Not tested on other radios or cars – install at your own risk.

## What it gives you

- **CarPlay / Android Auto (SmartLink) – the main mod.** **SmartLink 1.0.2** (James111223) extends CarPlay and Android Auto on the MIB3 LG radio. The Toolbox installs it as **FULL** or **LITE** (from GEM and from the HMI menu) and can update or remove it.
  - Both versions: **CarPlay multi-touch** on the main screen; **Android Auto full screen** on the main display, also with multi-touch; iAP2 list fix and a bridge for the **CarPlay calls / contacts list**; CarPlay **no longer goes black** when the small parking-sensor (PDC) window appears.
  - **FULL** also has the Active Info Display (instrument cluster) features: the **CarPlay / Android Auto map on the cluster display** and **map zoom on the cluster** with the steering-wheel keys.
  - **LITE** has no cluster features (map and zoom are off; the cluster-map option defaults to OFF and should stay off).
- **Offroad** – the radio's factory offroad monitor (wheel angle, altitude, compass) as a tab next to Sport. Needs an active SWaP "offroad" code; the Toolbox does not activate anything. ![Offroad](docs/img/offroad.png)
- **Sport Monitor** – a second "Performance monitor" page: RPM, power, torque, charging pressure, oil / coolant / gearbox temperatures, gear, voltage and accelerations. Needs 5F adaptation: `menu_display_SportHMI` and `menu_display_SportHMI_over_threshold_high` = activated. Values the car does not send are shown as "—". ![Sport Monitor](docs/img/sport-monitor-list.png)
- **Climate** – climate screen mod (based on James111223's mod, which needed a fix for dual-zone cars). Added an **A/C** button, a **recirculation** button and icons in the **popup** shown when the airflow changes. 9.2" screen only. ![Climate](docs/img/climate.png)
- **MIB3 Toolbox in system settings** – switch Offroad, Sport Monitor, tyre temperature, screen colour, climate and CarPlay / Android Auto, see the GPS-on-USB state, and use tools (restart, save logs, screenshot) without opening GEM. It is on by default and can be turned off in GEM (Tools → Toolbox menu in HMI). The language is Polish when the radio is set to Polish, English otherwise. ![Toolbox menu in HMI](docs/img/toolbox-menu-hmi.png)

| Mod | What it does |
|---|---|
| **Tyre_temperature** | tyre temperatures on the TPMS screen; may need modified RDKS software / module 65 |
| **CarPlay_AA** | SmartLink 1.0.2 (see above), LITE or FULL |
| **FAZIT** | cleaning FAZIT and activation FEC/SWAP; one-time change, radio state saved to the USB stick first) |
| **GPS_on_USB** | u-blox USB receiver for navigation – only for cars **without** an OCU module (bridge 1.2.1, MIT) |
| **Screen_colour** | accent colour of the radio, remembered and applied after every start; "Factory / off" sends nothing (safe in a car with real ambient lighting) |
| **Tools** | logs, safe mode, HMI menu, GPS tests, fast start (experimental, not installed by default), screenshot, restart |

## Requirements

1. Unlocked **engineering menu** (GEM): adaptation in module 5F with a diagnostic tool (VCDS / OBDeleven / ODIS). Without it the "MIB3_Toolbox" screen will not appear.
2. A **FAT32** USB stick (also needed to install the mods that use it: climate, Sport Monitor, tyre temperature, CarPlay/AA).
3. Individual mods have their own requirements (SWaP codes, adaptations) – see above.

## Install

1. Unzip `MIB3-TOOLBOX-2.22.8-INSTALL.zip` onto an empty FAT32 USB stick.
2. Radio: hold **MENU** → *Software update* → USB.
3. After the restart wait about 2 minutes, then open GEM → **MIB3_Toolbox** (or *MIB3 Toolbox* in system settings).
4. Under **Mods** install and enable the mods you want (one mod = a plain ON / OFF).

**Safe mode:** after 4 failed starts in a row the mods are switched off (turn them back on in Tools → "Turn safe mode off").

## Remove

`MIB3-TOOLBOX-2.22.8-REMOVE.zip` removes **only the Toolbox** (start-script entry, GEM screen, files). Installed mods (climate, CarPlay/AA) stay in the radio – remove them first with the REMOVE buttons in GEM.

## Changes to James111223's mods (with his permission)

- **Sport Monitor:** a momentary drawing error (e.g. `NullPointerException` / `IndexOutOfBoundsException` while views are rebuilt) no longer switches the page off until restart; it retries every 0.1 s and writes `ui_error.txt`. Charging pressure on the list is shown as gauge pressure (absolute − 1.013 bar) and as 0 below 1000 rpm (the car's signal can stay at its last value). The large factory boost gauge is not changed.
- **Climate 3.8:** fixed the popup icon for "windshield + face" airflow.

## Credits and notes

- **James111223** – idea and code of Sport Monitor (`page2.jar`), climate, tyre temperature (TPMS) and SmartLink (CarPlay/AA). Thank you for the permission to publish and modify.
- Wireless Android Auto region patch – author unknown (I do not know the nickname).
- Toolbox (GEM menu, HMI menu, screen colour, agents, installer): **Bolo9823**.
- The Toolbox does not bypass licences, SWaP codes or radio protections. Use at your own risk and always keep a factory backup of the radio software.
