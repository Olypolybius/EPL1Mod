# How it works

## The installer

1. It asks Olympus' update server for the E-PL1 firmware. The request holds the camera model, but no serial number and nothing about you. The file is kept on your computer for the next time, in the folder `EPL1Mod` of your user cache.
2. It compares the SHA-256 of the file with the one of the original firmware 1.3 and stops if it differs.
3. It applies the patch. Before each change it checks that the original bytes are the expected ones.
4. It compares the SHA-256 of the finished file with the one of the version that was built and checked, and stops if it differs.
5. It writes the file to the SD card, reads it back and compares it. It only writes to removable drives, only into the folder `DCOLYMP`, and never formats or deletes anything else.

The page in your browser comes from the program itself and is only reachable from your own computer. The program ends a few minutes after you close the page.

## The patch

`patch/epl1mod-3.8.json` and `epl1mod-4.8.json` list about a thousand changes, each with a note:

| Field | Meaning |
|---|---|
| `block`, `offset` | Place in the unpacked firmware |
| `expect` or `expect_sha256` | What the original firmware holds there |
| `new` | The new bytes |
| `parts` | The new bytes in pieces: `hex`, `copy` (taken from the original firmware) or `file` (a picture from `patch/pages`) |
| `note` | What the change is for |

## Rebuild the patch

`dev/` holds the scripts that the patch was made with. The notes at the top of each one explain how that part of the firmware works.

    python3 dev/build.py OLY_E_074_1302_0000_0000.BIN

This runs all steps and checks that the result is the published patch. It needs Python 3.12 or newer, numpy and Pillow, and the original firmware file, which the installer leaves in its cache folder.

## Tests

    EPL1_STOCK=/path/to/OLY_E_074_1302_0000_0000.BIN go test ./...

Without `EPL1_STOCK`, the tests that need the original firmware are skipped.
