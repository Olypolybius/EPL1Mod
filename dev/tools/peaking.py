"""Build 11: fixed white box on the face-frame plane in MF live view (first step to focus peaking).
Port of the E-P1 stage 2 overlay test in pen-ep-mods (MIT, research_notes/E-P1 focus peaking/overlay.md); the addresses were found for the E-PL1.
Run after tools/films.py:  python3 -I tools/peaking.py  then  python3 -I tools/make.py builds/e-pl1-11-box.json"""
import json, struct, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R/"tools")); import oe
B0 = 0x6F181420; stock = oe.unpack((R/"firmware/OLY_E_074_1302_0000_0000.BIN").read_bytes())[0][0].code
HOOK, T = 0x6F55D275, 0x6F345800      # wait step of the live view loop (one caller); free space
TIMER, OWN, KIND = 0x60470988, 0x6046CFD9, 0x6046F5BE   # 1000 = live view running; 0 = face detection holds the plane; 2 = plane shown
GETTER, GATE, SHOW, BOX = 0x6F1C0C89, 0x6F551FA3, 0x6F550B60, 0x6F55C71C
W = lambda v: struct.pack("<I", v & 0xFFFFFFFF)
class Asm:
    def __init__(s, at): s.at, s.b, s.lab, s.fix = at, bytearray(), {}, []
    def raw(s, h): s.b += bytes.fromhex(h) if isinstance(h, str) else h
    def L(s, n): s.lab[n] = len(s.b)
    def br(s, op, n): s.fix.append((len(s.b), n)); s.b += bytes([op, 0])
    def call(s, a, regs, size): s.b += b"\xdd"+W(a-s.at-len(s.b))+bytes([regs, size])
    def jmp(s, a): s.b += b"\xdc"+W(a-s.at-len(s.b))
    def done(s):
        for p, n in s.fix:
            d = s.lab[n]-p; assert -128 <= d <= 127; s.b[p+1] = d & 255
        return bytes(s.b)
BEQ, BNE, BRA = 0xC8, 0xC9, 0xCA
a = Asm(T)
a.call(T+7+9+5, 0x00, 16)                       # the body below, with its own 16-byte frame
a.raw("00 4208 fca4"); a.raw(W(TIMER)); a.jmp(HOOK+9)   # the 9 stock bytes, then the rest of the wait step
assert len(a.b) == 21
a.raw("fca4"); a.raw(W(TIMER)); a.raw("fac8e803"); a.br(BNE, "off")     # cmp 1000,d0
a.raw("fccc21c00000 9000 04"); a.call(GETTER, 0xC0, 12); a.raw("14 a001"); a.br(BNE, "off")   # focus mode 0xC021: 1 = MF
a.raw("fca8"); a.raw(W(OWN)); a.raw("a000"); a.br(BEQ, "done")
a.raw("fca8"); a.raw(W(KIND)); a.raw("a002"); a.br(BEQ, "done")
a.call(GATE, 0x80, 8); a.raw("14 a000"); a.br(BNE, "done")
a.raw("8001 4204")                              # style 1: size from the box record
for off, v in ((8,100),(10,80),(12,120),(14,80)): a.raw(bytes([0x80, v, 0xF8, 0x93, off]))   # x y w h of 320x240
a.raw("2c011f 8501 3c 2008 9501"); a.call(BOX, 0xF0, 28)    # plane buffer 0x1F01, one box, colour 1 = white
a.raw("8002 2d011f"); a.call(SHOW, 0xE0, 16); a.br(BRA, "done")
a.L("off")
a.raw("fca8"); a.raw(W(KIND)); a.raw("a002"); a.br(BNE, "done")
a.raw("fca8"); a.raw(W(OWN)); a.raw("a000"); a.br(BEQ, "done")
a.raw("8004 04"); a.call(SHOW, 0xE0, 16)        # hide
a.L("done"); a.raw("df0010")
stub = a.done(); hook = b"\xdc"+W(T-HOOK)+b"\xcb"*4
if __name__ == "__main__":
    assert stock[HOOK-B0:HOOK-B0+9].hex() == "004208fca488094760" and set(stock[T-B0:T-B0+len(stub)+16]) == {255}
    s = json.loads((R/"builds/e-pl1-10-grain60.json").read_text())
    for o in s["ops"]:
        x = int(o["offset"], 16)
        if o["block"] == 0 and x == 0x2156F8: o["new"], o["note"] = "2c3800", "FIRMWARE screen: minor digit 8"
        assert o["block"] or x+len(o["new"])//2 <= T-B0 or x >= T-B0+len(stub)
    for at, new, note in ((T, stub, "tools/peaking.py: white box in MF live view"), (HOOK, hook, "live view loop, wait step: run the box code first")):
        s["ops"].append({"block":0, "offset":hex(at-B0), "expect":stock[at-B0:at-B0+len(new)].hex(), "new":new.hex(), "note":note})
    s["name"] = "e-pl1-11-box"; s["description"] = "Build 10 plus a white test box in MF live view. BODY 2.8. UNTESTED."
    (R/"builds/e-pl1-11-box.json").write_text(json.dumps(s, indent=1)+"\n"); print("stub", len(stub), "bytes")
