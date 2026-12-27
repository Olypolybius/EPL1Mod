# Install guide

**Any firmware update can permanently break the camera.** Read this page to the end first, and only go on if you accept that.

## You need

- An Olympus PEN **E-PL1** that works normally. Not an E-PL1s, E-PL2 or any other model.
- A fully charged battery.
- An SD card of 32 GB or less, formatted in the camera. Copy your photos off it first.
- A Windows computer with an SD card reader and an internet connection.

## Prepare the card

1. In the camera, open MENU > Setup > FIRMWARE and write down the BODY version.
2. Start `EPL1Mod.exe` and follow the page it opens. Choose:
   - **3.8** if the stabilizer is broken (grinding noise at start, flashing red IS icon). Tested on two E-PL1 bodies.
   - **4.8** if the stabilizer works. This version has not run on a camera yet.
3. When the page says that the card is ready, eject the card in Windows.

The card then holds one file, `DCOLYMP/E0749999.BIN`. There must be no other file in that folder. On a Mac, delete any file there whose name starts with `._`.

## Update the camera

1. Set the picture mode to Natural and the mode dial to P. Switch the camera off and insert the card.
2. Hold **OK**, switch the camera on, then let go of OK. The screen stays black.
3. Watch the orange light on the front. It is on for a little over a minute, then it flashes.
   **While it is on, do not switch off the camera, open the battery door or remove the battery.**
4. When it has flashed for one to two minutes, switch the camera off and on.
5. Check MENU > Setup > FIRMWARE. BODY must show 3.8 or 4.8.
6. Delete the `DCOLYMP` folder from the card, or format the card in the camera.

If the light behaves differently, leave the camera on, do not remove the battery, and ask in the project's issues first.

## Go back to the original firmware

1. In Custom Menu B, set the Fn and record buttons to one of the camera's own functions.
2. Prepare a card with **Original Olympus firmware 1.3** and update the camera in the same way. BODY then shows 1.3.

This uses the same updater, but going back from 3.8 or 4.8 to 1.3 has not been tested on a camera.

## Problems

- **The download fails.** Try again later. If you already have the original file (`OLY_E_074_1302_0000_0000.BIN`), you can choose it on the error page.
- **The card is not listed.** The installer shows removable drives only. Take the card out and insert it again.
- **The card cannot be used.** Use a card of 32 GB or less and format it in the camera.
- **Windows blocks the program.** It is not signed. Compare its SHA-256 with the one on the release page, or build it yourself.
