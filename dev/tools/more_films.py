"""Write builds/e-pl1-18-six-films.json = build 17 + the last two stock art filters replaced: DIORAMA (art code 86,
live view / movie code 88) -> VELVIA, GENTLE SEPIA (91 / 93) -> CINE 800. BODY 3.5.

    python3 -I tools/more_films.py

VELVIA: EPM2Mod's fit velvia100-n2 (spektrafilm, CC BY-SA 4.0), used as in films.py: mean tone curve, white lifted to
985. The fit's own overall saturation (1.126) without its matrix would look like SUPERIA, so VELVIA gets 1.375 on all
axes (VIVID, an estimate; stock DIORAMA has 32 to 64 of 128, KODA 64 about 1.08, PORTRA 1.23). CINE 800: ep1-film-mod's data (MIT) as it ran in builds 0-4 in the PIN HOLE slot, without
the dark corners.

How the two filters work in 1.3 (setting 416 = chosen art filter, values 70 69 74 73 86 91 at 0x6F4E1A20):
- photo step table 0x6F5EFFF4: 86/88 = blur 0x6F5A7202, 91/93 = sepia 0x6F5A7209. Photo class and thumbnail groups are
  already those of the grain step.
- live view class table 0x6F5D88A0 (0x6F55EA8C = slow, with an extra step) and delay table 0x6F5D8968.
- saturation / hue records by hash table 0x6F31BC0C {code-20, jump}: 86/88 use slot 17, 91/93 have none (normal
  colour). Slot 23 belongs to the hidden filter 92; free hash places 7 and 11 are where 91 and 93 are looked up.
- edge tables by index: 0x6F1FD8A2 (86/88: 16) and 0x6F1FD8AC (91/93: 21, no colour); 8 = the SOFT FOCUS slot's,
  same bytes as normal pictures.
- 91/93 switch on a fixed colour in three job builders and a flag in the live view job; 86/88 have own weights.
- red / blue gains (0x6F207DBE) exist for 71, 73 and the hidden 92 only: the test for 92/94 becomes 91/93.
- drive rules and lists of codes already hold 86 and 91 next to 69, 73 and 74.
"""
import importlib.util, json, struct, sys, zipfile
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sp = importlib.util.spec_from_file_location("luts", R/"research/films/epm2mod_luts.py"); L = importlib.util.module_from_spec(sp); sp.loader.exec_module(L)
sys.path.insert(0, str(R/"tools")); import oe
fw = oe.unpack((R/"firmware/OLY_E_074_1302_0000_0000.BIN").read_bytes())[0]
B0 = 0x6F181420
VIVID = 48
base = json.loads((R/"builds/e-pl1-17-art-rows.json").read_text()); ops = base["ops"]
for o in ops:
    if o["block"] == 0 and int(o["offset"], 16) == 0x2156f8: o.update(new="2c3500", note="FIRMWARE screen: minor digit 5")

def put(a, new, note, old=None, block=0):
    off = a-B0 if block == 0 else a
    cur = fw[block].code[off:off+len(new)]
    assert old is None or cur == bytes(old), (hex(a), cur.hex(), bytes(old).hex())
    ops.append({"block": block, "offset": hex(off), "expect": cur.hex(), "new": bytes(new).hex(), "note": note})
w = lambda v: struct.pack("<I", v)

# ---- photo step and live view: as the other film looks
for c in (86, 88, 91, 93):
    n = {86: "DIORAMA", 88: "DIORAMA live view", 91: "GENTLE SEPIA", 93: "GENTLE SEPIA live view"}[c]; i = 4*(c-69); d = c < 90
    put(0x6F5EFFF4+i, w(0x6F5A71FB), f"code {c} ({n}): photo step -> grain", w(0x6F5A7202 if d else 0x6F5A7209))
    put(0x6F5D88A0+i, w(0x6F55EA4F), f"code {c} ({n}): live view class -> plain path", w(0x6F55EA8C))
    put(0x6F5D8968+i, w(0x6F55EB78), f"code {c} ({n}): no extra live view delay", w(0x6F55EB71 if d else 0x6F55EB76))
put(0x6F1FD8A2, b"\x80\x08", "codes 86/88: edge tables of a normal picture", b"\x80\x10")
put(0x6F1FD8AC, b"\x80\x08", "codes 91/93: edge tables of a normal picture (stock 21 has no colour)", b"\x80\x15")
def never(a, c1, c2, note):   # cmp c1,d0; beq X; ...; cmp c2,d0; bne Y  ->  nothing; bra Y
    k = fw[0].code[a-B0:a-B0+16]; j = k.index(bytes([0xa0, c2]))
    assert k[:3] == bytes([0xa0, c1, 0xc8]) and k[j+2] == 0xc9, k.hex()
    put(a, b"\xcb"*4, f"{note}: not for code {c1}"); put(a+j+2, b"\xca", f"{note}: not for code {c2}", b"\xc9")
for a in (0x6F1FDA78, 0x6F1FEFBE, 0x6F1FF298): never(a, 91, 93, "fixed sepia colour")
never(0x6F562C23, 91, 93, "sepia flag of the live view job")
for a in (0x6F202E5E, 0x6F202E79): never(a, 86, 88, "own weights of DIORAMA")
# ---- colour
HASH = 0x6F31BC0C
for slot, c in ((7, 91), (11, 93)):
    put(HASH+8*slot, struct.pack("<2I", c-20, 0x6F1FD83F), f"code {c}: saturation / hue slot 23", struct.pack("<2I", 0, 0x6F1FD843))
put(0x6F207DD3, b"\xa0\x5b", "red / blue gains: code 92 -> 91", b"\xa0\x5c")
put(0x6F207DD7, b"\xa0\x5d", "red / blue gains: code 94 -> 93", b"\xa0\x5e")
# ---- film data
with zipfile.ZipFile(R/"research/films/velvia100-n2.npz") as z: g, s = L.npy(z, "G.npy"), L.npy(z, "sat.npy")[0]
v = L.curve(g); top = v[255]; v = [min(1023, round(x+max(0, 985-top)*(i/255)**4)) for i, x in enumerate(v)]
assert all(a <= b for a, b in zip(v, v[1:]))
print("velvia curve", v[::32]+[v[255]], "sat of the fit", round(s, 3), "used", 1+VIVID/128)
cine = {int(o["offset"], 16): bytes.fromhex(o["new"]) for o in json.loads((R/"builds/e-pl1-3-smooth-cine.json").read_text())["ops"] if o["block"] == 0}
C = cine[0x195ac4]; print("cine curve", struct.unpack("<256H", C)[::32], "sat", struct.unpack("<6h", cine[0x19a420]), "hue", struct.unpack("<6h", cine[0x19a42c]), "gains", struct.unpack("<2H", cine[0x19a040]))
put(0x195EC4+B0, struct.pack("<256H", *v), "VELVIA tone curve")
put(0x19A438+B0, struct.pack("<6h", *[VIVID]*6), "VELVIA saturation")
put(0x19A444+B0, bytes(12), "VELVIA hue: none")
put(0x1962C4+B0, C, "CINE 800 tone curve (ep1-film-mod)")
put(0x19A468+B0, cine[0x19a420], "CINE 800 saturation (ep1-film-mod)")
put(0x19A474+B0, cine[0x19a42c], "CINE 800 hue (ep1-film-mod)")
put(0x19A044+B0, cine[0x19a040], "CINE 800 red / blue gains (ep1-film-mod)")
enc = lambda t: bytes([len(t), 0, 1, 0])+t.encode("utf-16-le")+b"\0\0"
for off, a, b in ((0x2da154, "DIORAMA", "VELVIA"), (0x2dc90c, "GENTLE SEPIA", "CINE 800")):
    put(off, enc(b).ljust(len(enc(a)), b"\0"), f"English menu text {a} -> {b}", enc(a), block=1)

base.update(name="e-pl1-18-six-films", description="Build 17 with film looks in the last two art modes: DIORAMA -> VELVIA, GENTLE SEPIA -> CINE 800, both in colour with grain. BODY 3.5. UNTESTED.")
(R/"builds/e-pl1-18-six-films.json").write_text(json.dumps(base, indent=1)+"\n")
