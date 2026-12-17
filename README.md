# MIB3 Toolbox

**A mod manager for Volkswagen MIB3 LG (MOI3) head units, controlled entirely from the engineering menu (GEM).**

Install the Toolbox once from a USB stick. After that, every mod can be installed, removed, switched on or off and diagnosed from a single GEM screen, `MIB3_Toolbox`. You do not need a computer, SSH or a new USB package for each mod.

**Toolbox author: Bolo9823.** This project is **completely free** — see [Price](#price).

> **Use at your own risk.** Modifying the head unit can damage it and may void your warranty. This project is not affiliated with, endorsed by or supported by Volkswagen AG or LG Electronics.

Available in **English** and **Polish**. Each language is a separate USB package.

---

## Supported units

| | |
|---|---|
| Head unit | VW MIB3 LG / MOI3 (e.g. part no. 3G5035816), MQB platform |
| Software trains | `MOI3_EU_VW_R8830L` (0883), `MOI3_EU_VW_R8890L` (0889), `MOI3_EU_VW_R8900L` (0890) |
| Screens | 9.2" (1280×640) and 8". Some mods are 9.2" only, see below |
| Requirement | GEM enabled (5F adaptation) |

The Toolbox was developed and tested on 0883 / 9.2". Individual mods list their own requirements.

---

## What's inside

| GEM menu | Mod | Author | Notes |
|---|---|---|---|
| `GPS_on_USB` | **GPS on USB**: feeds a u-blox USB receiver into the factory navigation | Bolo9823 (MIT) | For units without a GNSS module. Live satellite view, test options (test on U-blox 7) |
| `Climate` | **Climate screen** v3.7: dual zone, heated seats, A/C and recirculation, pop-ups | Bolo9823, based on **James111223**'s climate mod | **9.2" only**. The installer refuses on 8" |
| `Sport_Monitor` | **Extended Sport Monitor** 1.0.1: an extra Sport page with car data | **James111223** | Needs 5F adaptation `menu_display_SportHMI` and `menu_display_SportHMI_over_threshold_high` = activated |
| `Tyre_temperature` | **MOI3 TPMS Temperature** 1.0.6: tyre temperatures on the TPMS screen | **James111223** | May need modified RDKS (module 65) software to send temperatures |
| `CarPlay_AA` | **SmartLink** 1.0.2, **FULL** or **LITE** | **James111223** (published with permission) | See below |
| `FAZIT` | **Removes component protection and unlocks navigation, CarPlay/Android Auto Prototype** | another author | One-shot change. The radio state is saved to the USB stick first |
| `Offroad` | **Offroad tab** in Driving data: compass, altitude, wheel angle | Bolo9823 (MIT) | **Prototype**. Own page, not the factory offroad monitor |
| `Screen_colour` | **Accent colour** of the radio (VW palette + custom colours) | Bolo9823 (MIT) | Works without ambient lighting. Remembered across restarts |
| `Tools` | Car data scanner, screen scanner, logs, safe mode, restart | Bolo9823 (MIT) | Scanners are read-only |

Third-party mods are installed with **their own, unchanged installers** from checksum-verified packages. The Toolbox only starts them and shows the result.

### CarPlay / Android Auto: FULL vs LITE

| | FULL | LITE |
|---|---|---|
| CarPlay multitouch, improved contacts and calls | ✅ | ✅ |
| Android Auto in full screen | ✅ | ✅ |
| CarPlay / AA map in the instrument cluster (Active Info Display) | ✅ | — |
| Map zoom with the steering wheel buttons | ✅ | — |
| Recent CarPlay calls in the cluster | ✅ | — |
| Changes to the unit | more | fewer, lighter |
| Recommended for | digital cluster (AID) | analogue cluster |

To switch between versions: **REMOVE → Restart radio → INSTALL** the other one.

---

## Installation

> **First: unlock the engineering menu (GEM).** The `MIB3_Toolbox` screen only appears if the radio's GEM is enabled. This is done with a diagnostic program — VCDS, OBDeleven or ODIS — as an adaptation in module **5F**. Without it, the Toolbox installs but its screen never shows up.

1. Download `MIB3-TOOLBOX-<version>-EN-INSTALL.zip` (or `-PL-` for Polish).
2. Extract it to the **root of an empty USB stick** (FAT32).
3. With the car parked, plug the stick into the USB data port.
4. Hold **MENU** → *Software update / versions* → choose the USB stick → follow the prompts.
5. When the unit has restarted, wait about **2 minutes**. Then open GEM → `MIB3_Toolbox`.

Updating works the same way: install the newer package over the old one. Installed mods and their settings are kept.

### Using it

- **Mod status** (main screen) shows the installed Toolbox version and, for every mod, whether it is installed, enabled and running, with its version. It also shows **"UPDATE AVAILABLE"** when the Toolbox contains a newer version than the one installed.
- Each mod has a **What this mod does** button with a short description and its requirements.
- Mods marked *USB stick* need any FAT32 stick in the USB port while installing. It may be empty.
- The unit restarts by itself after installing or removing a mod.

### Removal

Run `MIB3-TOOLBOX-<version>-XX-REMOVE.zip` the same way. It removes only the Toolbox. Mods you installed stay as they are, so remove them from the GEM first if you want a completely stock unit.

---

## Safety

- **Safe mode.** After 4 unfinished boots in a row, all mods are switched off automatically. Turn it off in `Tools`.
- **In-memory changes.** The screen colour, the Offroad tab and the GEM script fix live only in the HMI's memory. A radio restart always brings back the factory state.
- **Read-only scanners.** The car data and screen scanners only observe. Nothing is sent to the car.
- **Region patch.** `AA_wireless` saves the radio state to the USB stick before the change. Without a stick, nothing is changed.
- **No licence bypass.** The Toolbox does not unlock licensed (FeC/SWaP) features.

---

## Diagnostics

- `Tools → Save mod logs to USB` writes all logs (Toolbox, mods, GPS, SmartLink, agents) to a folder on the stick.
- `Tools → Car data scanner` records for 10 minutes which vehicle data reaches the radio, e.g. steering angle, accelerations, voltage.
- `Tools → Screen scanner` records the widget tree of the screens you open. It is used to develop new pages.

---

## Credits

- **Bolo9823**: the MIB3 Toolbox itself — GPS bridge, screen colour, Offroad tab, scanners, GEM fix and the GEM manager. Released under the MIT licence.
- **James111223**: SmartLink (CarPlay / Android Auto), MOI3 TPMS Temperature, Extended Sport Monitor and the original climate mod the Toolbox's climate screen is based on. Published in the Toolbox with the author's permission.
- The author of the wireless-AA region patch.

## Price

**This project is completely free.** You pay nothing to download, install or use any of it.

If anyone — a "specialist", a workshop, or a listing on a marketplace — charges you for this software or claims it is their paid service, **they are scamming you.** Everything here you can install yourself, for free, from this page.

## Licence

The Toolbox's own code is MIT-licensed. Third-party mods keep their authors' terms.

---

<details>
<summary>🇵🇱 Po polsku</summary>

**MIB3 Toolbox** (autor: **Bolo9823**) to menedżer modów do radia VW MIB3 LG (MOI3), sterowany z menu serwisowego GEM. Toolbox wgrywasz raz z pendrive'a. Wszystkie mody instalujesz, usuwasz, włączasz i wyłączasz potem z ekranu `MIB3_Toolbox` w GEM.

- Paczka polska: `MIB3-TOOLBOX-<wersja>-PL-INSTALL.zip`.
- **Menu inżynierskie (GEM) trzeba najpierw odblokować programem diagnostycznym** (VCDS / OBDeleven / ODIS) — adaptacja w module 5F. Bez tego ekran `MIB3_Toolbox` się nie pojawi.
- Instalacja: rozpakuj na pusty pendrive (FAT32), przytrzymaj MENU → Aktualizacja oprogramowania → USB. Po starcie odczekaj ok. 2 min.
- „Stan modów” pokazuje wersje i informuje o dostępnych aktualizacjach.
- CarPlay/AA: wersja PEŁNA (mapa w wirtualnych zegarach, zoom z kierownicy) albo LITE (bez mapy w zegarach, lżejsza, do zegarów analogowych).
- Autorzy modów: **James111223** (SmartLink, temperatura opon, Sport Monitor, pierwotny mod klimatyzacji).
- **Projekt całkowicie darmowy.** Jeśli ktoś („specjalista”, warsztat, ogłoszenie) każe sobie za to zapłacić — naciąga Cię. Wszystko wgrasz sam za darmo.
- Używasz na własne ryzyko. Projekt nie jest powiązany z Volkswagen AG ani LG Electronics.

</details>
