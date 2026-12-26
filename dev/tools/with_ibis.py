"""Build 21: build 20 with the stabilizer working again, for a body whose IBIS gears are repaired. BODY 4.7 (4 = stabilizer on, otherwise the same as 3.7).
Leaves out the one byte of tools/no_ibis.py. Run:  python3 -I tools/with_ibis.py  then make.py builds/e-pl1-21-buttons-ibis.json  then  python3 -I tools/with_ibis.py check"""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R/"tools")); import oe
SITE, MAJOR = 0x3B9CC, 0x2156EC
if sys.argv[1:] != ["check"]:
    s = json.loads((R/"builds/e-pl1-20-buttons.json").read_text()); k = len(s["ops"]); s["ops"] = [o for o in s["ops"] if (o["block"], int(o["offset"], 16)) != (0, SITE)]; assert len(s["ops"]) == k-1
    m = [o for o in s["ops"] if o["block"] == 0 and int(o["offset"], 16) == MAJOR]; assert len(m) == 1 and m[0]["new"] == "2c3300"; m[0]["new"], m[0]["note"] = "2c3400", "FIRMWARE screen: major digit 4 (stabilizer on)"
    s["name"] = "e-pl1-21-buttons-ibis"; s["description"] = "Build 20 with the stabilizer working. BODY 4.7. UNTESTED."
    (R/"builds/e-pl1-21-buttons-ibis.json").write_text(json.dumps(s, indent=1)+"\n"); sys.exit()
load = lambda p: oe.unpack((R/p).read_bytes()); new, tn = load("card/21-buttons-ibis/DCOLYMP/E0749999.BIN"); old, to = load("card/20-buttons/DCOLYMP/E0749999.BIN"); st = load("firmware/OLY_E_074_1302_0000_0000.BIN")[0]; n, o = new[0].code, old[0].code
good = len(n) == len(o) and [(i, o[i], n[i]) for i in range(len(n)) if n[i] != o[i]] == [(SITE, 0, 1), (MAJOR+1, 0x33, 0x34)] and tn == to and len(new) == len(old) and all(a.code == b.code for a, b in zip(new[1:], old[1:]))
good = good and n[SITE-16:SITE+32] == st[0].code[SITE-16:SITE+32]
print("PASS: two bytes differ from build 20 (stabilizer type, version digit); stabilizer code as stock" if good else "FAIL"); sys.exit(not good)
