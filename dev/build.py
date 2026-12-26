"""Rebuild the patch from the scripts that describe each change, and check that it is the published one.

    python3 dev/build.py <original firmware file>        (Python 3.12 or newer, with numpy and Pillow)

The original firmware file is the one the installer downloads. Everything is written to dev/work/, which git ignores.
base/ holds the two early builds that the later scripts start from (the film looks and the grain, made with films.py);
every following step adds one feature. The notes at the top of each script explain what it changes and why."""
import json, shutil, subprocess, sys
from pathlib import Path
D = Path(__file__).resolve().parent; W = D/"work"; sys.path.insert(0, str(D/"tools"))
STEPS = ["peaking_menu.py art", "more_films.py", "ten_films.py", "buttons.py", "with_ibis.py", "public_pictures.py"]
if len(sys.argv) != 2: sys.exit(__doc__)
for n in ("tools", "research"): shutil.copytree(D/n, W/n, dirs_exist_ok=True)
for n in ("builds", "firmware"): (W/n).mkdir(exist_ok=True)
stock = Path(sys.argv[1]).read_bytes(); (W/"firmware/OLY_E_074_1302_0000_0000.BIN").write_bytes(stock)
import make, oe
blocks = [b.code for b in oe.unpack(stock)[0]]
for f in sorted((D/"base").glob("*.json")):      # put in the pieces that come from the original firmware
    s = json.loads(f.read_text())
    for o in s["ops"]:
        if "parts" in o: o["new"] = b"".join(make.part(blocks[o["block"]], p) for p in o.pop("parts")).hex()
    (W/"builds"/f.name).write_text(json.dumps(s))
for step in STEPS: print("==", step, flush=True); subprocess.run([sys.executable, *(f"{W}/tools/{step}".rsplit(" ", 1) if " " in step else [f"{W}/tools/{step}"])], check=True)
good = True
for name, patch in (("e-pl1-22-public-pictures", "epl1mod-3.8.json"), ("e-pl1-23-public-pictures-ibis", "epl1mod-4.8.json")):
    ops = json.loads((W/f"builds/{name}.json").read_text())["ops"]; import hashlib
    same = hashlib.sha256(make.apply(stock, ops)[0]).hexdigest() == json.loads((D.parent/"patch"/patch).read_text())["sha256"]; good &= same
    print(name, "is the published build" if same else "DIFFERS from the published build (another version of Pillow draws the pages slightly differently)")
sys.exit(not good)
