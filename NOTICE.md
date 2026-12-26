# Where things come from

The [MIT License](LICENSE) covers the code and text written for this project. Other parts keep their own terms:

| Material | Where | Terms |
|---|---|---|
| **pen-ep-mods** by Ilia Mogilevsky: `oe.py`, `make.py`, the update server request, the format of the patch and the first version of focus peaking. Modified here and partly rewritten in Go. | `dev/tools/`, `internal/firmware/` | MIT, [copy](licenses/pen-ep-mods.txt) |
| **EPM2Mod** by Christopher Fu: description of the firmware format, film fits | `dev/research/films/`, `internal/firmware/` | Code MIT, [copy](licenses/EPM2Mod.txt). Film fits: next row |
| **Film look data from spektrafilm** by Andrea Volpato, https://github.com/andreavolpato/spektrafilm. The curves and saturation values of KODA 64, PORTRA 400, SUPERIA, VELVIA, EKTACHROME, GOLD 200, PROVIA 100 and PORTRA 800. Fitted to an Olympus camera by EPM2Mod, then simplified here to one tone curve and one saturation value per film; some gains and saturation values were changed by hand. | `dev/research/films/*.npz`, the film data in `patch/` and `dev/base/` | **CC BY-SA 4.0**, [copy](licenses/spektrafilm-CC-BY-SA-4.0.txt). The data derived from it here is shared under the same license. |
| **ep1-film-mod** by MrJoshMurray: data of the TRI-X 400 and CINE 800 looks, converted for the E-PL1. **ep1-no-ibis-mod**: the idea of leaving the stabilizer unstarted. | `patch/`, `dev/base/` | MIT, [copy](licenses/ep1-film-mod.txt) |
| **Photos on the filter pages** | `patch/pages/`, `docs/film-looks.jpg`, `dev/research/artwork/public/` | CC0, [sources](dev/research/artwork/public/SOURCES.txt) |
| **Test photos** coffee and cat (CC0) and rocket (NASA, public domain) from [scikit-image](https://github.com/scikit-image/scikit-image) | `dev/research/artwork/src/` | Public domain |
| **xz for Go** by Ulrich Kunitz, and the **Go** standard library | compiled into the installer | BSD 3-Clause, [xz](licenses/xz.txt), [Go](licenses/go.txt) |

## Olympus

The firmware is copyright Olympus / OM Digital Solutions and is **not** in this repository. What the patch says about it:

- Addresses, and at most 16 original bytes at a time (`expect`), which the installer compares before it changes anything. Longer runs are checked by their SHA-256 only.
- Tables that had to be moved or extended are copied from the firmware file that the user downloads.
- Four small menu icons (ART7 to ART10, about 200 bytes each) are redrawn from the camera's own larger icons.

The project is not affiliated with Olympus or OM Digital Solutions. "Olympus" and "PEN" are used only to say which camera this is for. Film names belong to Kodak, Fujifilm and other owners, and only say which look a filter imitates.
