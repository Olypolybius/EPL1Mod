# EPL1Mod

Modified firmware for the **Olympus PEN E-PL1**, with an installer for Windows. It turns the ART filters into ten film looks and adds focus peaking.

> [!CAUTION]
> **Any firmware update can permanently break your camera, and there is no known way to repair it at home.**
> This is unofficial, experimental firmware without any warranty. You use it at your own risk. It is only for the E-PL1.
> The project is not connected to, or approved by, Olympus or OM Digital Solutions.

![The ten film looks as the camera's ART pages show them](docs/film-looks.jpg)

## Tested on

| Version | Stabilizer | For | Tested |
|---|---|---|---|
| **3.8** | Off | Cameras with a **broken** stabilizer | Installed and used on **two different E-PL1 bodies**, both with a broken stabilizer (IBIS) |
| **4.8** | On | Cameras with a **working** stabilizer | **Not on a camera yet.** It differs from 3.8 in two bytes: the stabilizer switch and the version number. |

The camera shows the number under MENU > Setup > FIRMWARE. The original firmware is 1.3.

## What changed, and where to find it

The new settings are in the **Custom Menu** (the gears icon). The camera hides this menu at first: switch it on with **MENU > Setup > MENU DISPLAY**.

| New | Where | Choices |
|---|---|---|
| **Ten film looks** instead of the art filters | Mode dial on **ART** | Koda 64, Portra 400, Tri-X 400, Superia, Velvia, Cine 800, Ektachrome, Gold 200, Provia 100, Portra 800 |
| **Film grain** | Custom Menu **G**, last row: **FILM GRAIN** | Off, Low (30 %), Standard (60 %), High (100 %) |
| **Focus peaking** | Custom Menu **A**, last row: **PEAKING** | Off, Red, Yellow, White |
| **Fn button** | Custom Menu **B**, **Fn FUNCTION** | New: Peaking on/off, ISO, WB, Metering |
| **Record button** (red dot) | Custom Menu **B**, **record button FUNCTION** | New: Peaking on/off, ISO, WB, Metering |
| **Stabilizer off** (3.8 only) | Nothing to set | No grinding noise at start, no flashing red IS icon |

Peaking and film grain are **off** until you switch them on. All settings stay when you switch the camera off.

### Film looks

The mode dial position **ART** now shows ten film looks instead of six art filters, each with its own page and new pictures. The original art filters are gone while this firmware is installed. The looks work for photos, and for movies started with the record button while the dial is on ART.

### Film grain

Adds grain to photos taken with a film look. It has no effect in P, A, S or M. Live view does not show the grain, only the photo does.

### Focus peaking

Draws colored marks on the edges that are in focus, to help with manual lenses. It works with **manual focus (MF)** only. The marks are never in the photo.

### Buttons

- **Peaking:** press to switch the marks off, press again to bring them back in the last color.
- **ISO, WB, Metering:** press to open the setting on the live view, change it with the arrow buttons.
- The camera's own functions are still in the list. Both buttons cannot have the same function.

[Every setting step by step, and the limits](docs/features.md)

## Install

1. Download `EPL1Mod.exe` from the [latest release](../../releases/latest).
2. Start it. It opens a page in your web browser and guides you through the steps. Windows may warn you about an unknown publisher, because the program is not signed.
3. Follow the [install guide](docs/install.md) to update the camera. Read it to the end before you start.

The installer downloads the original firmware from Olympus' own update server, checks it, applies the changes on your computer and writes the result to your SD card. It can also put the original firmware on a card.

On macOS or Linux, build it with [Go](https://go.dev) and use the terminal:

    go build -o epl1mod . && ./epl1mod -out /path/to/sdcard -firmware 3.8

## No Olympus firmware in here

This repository contains only the changes and the program that applies them. Please never post original or modified firmware files here, in issues either. [How it works](docs/how-it-works.md)

## Credits

EPL1Mod exists because of the work of others:

- **[pen-ep-mods](https://github.com/Ilia/pen-ep-mods)** by Ilia Mogilevsky: the tools for the firmware file, the request to Olympus' update server and the focus peaking for the E-P1 that ours started from.
- **[EPM2Mod](https://github.com/cfu288/EPM2Mod)** by Christopher Fu: the pioneering work on this firmware family, the file format and the film fits.
- **[ep1-film-mod](https://github.com/MrJoshMurray/ep1-film-mod)** and **[ep1-no-ibis-mod](https://github.com/MrJoshMurray/ep1-no-ibis-mod)** by MrJoshMurray: the Tri-X 400 and Cine 800 looks, and the way to leave a broken stabilizer off.
- **[spektrafilm](https://github.com/andreavolpato/spektrafilm)** by Andrea Volpato: the film simulation behind the other eight looks (CC BY-SA 4.0).
- **[cc0pictures](https://github.com/cslr/cc0pictures)** by Tomas Ukkonen, and the Unsplash photographers in it: the CC0 photos on the filter pages ([list](dev/research/artwork/public/SOURCES.txt)).
- **[xz](https://github.com/ulikunitz/xz)** by Ulrich Kunitz: used by the installer to unpack the download.

Made with heavy use of AI assistance (Claude).

## License

The code is under the [MIT License](LICENSE). The film look data is under CC BY-SA 4.0. [NOTICE.md](NOTICE.md) says what comes from where.

Film and brand names only describe which look a filter imitates. They belong to their owners, who have no part in this project.
