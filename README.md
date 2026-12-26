# EPL1Mod

Modified firmware for the **Olympus PEN E-PL1**, with an installer for Windows. It turns the ART filters into ten film looks and adds focus peaking.

> [!CAUTION]
> **Any firmware update can permanently break your camera, and there is no known way to repair it at home.**
> This is unofficial, experimental firmware without any warranty. You use it at your own risk. It is only for the E-PL1.
> The project is not connected to, or approved by, Olympus or OM Digital Solutions.

![The ten film looks as the camera's ART pages show them](docs/film-looks.jpg)

## What it adds

- **Ten film looks** on the ART dial: Koda 64, Portra 400, Tri-X 400, Superia, Velvia, Cine 800, Ektachrome, Gold 200, Provia 100 and Portra 800. They replace the art filters.
- **Focus peaking** in manual focus, in red, yellow or white.
- **Film grain** for the film looks: off, low, standard or high.
- **More button functions:** peaking, ISO, white balance and metering for the Fn and record buttons.
- **Stabilizer off** (version 3.8), for cameras with broken stabilizer gears: no grinding at start and no flashing red icon.

[All features and where to find them](docs/features.md)

## Which version

| Version | Stabilizer | For | Tested |
|---|---|---|---|
| **3.8** | Off | Cameras with a **broken** stabilizer | On one E-PL1 |
| **4.8** | On | Cameras with a **working** stabilizer | **Not on a camera yet.** It differs from 3.8 in two bytes: the stabilizer switch and the version number. |

The camera shows the number under MENU > Setup > FIRMWARE. The original firmware is 1.3.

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
