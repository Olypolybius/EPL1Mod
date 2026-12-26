"""Build 12: red focus peaking in MF live view (BODY 2.9). Takes the place of the white test box of build 11.
Port of stage4_peaking_yy.py in pen-ep-mods (MIT, camera-tested on an E-P1). Same hook and guards as the box (tools/peaking.py), plus the
screen size test. Differences from the E-P1 code, on purpose:
- Luma: only byte 0 of a 4-byte group is read. It is luma in both layouts the notes discuss (Y0 Y1 Cb Cr, measured on the E-P1, and
  Y0 Cb Y1 Cr), so the unconfirmed order on the E-PL1 does not matter. The right-hand neighbour is therefore 4 samples away, not 3.
- Colour: palette entry 4, which stock leaves black. The E-PL1 uses entries 2 and 3 (green, orange) for its own frames.
- Frame of 28 bytes: 16 for the saved registers, 4 for the return slot of nested calls, 8 spare. The E-P1 stub had 12, too small for its registers.
- Pace: one redraw every two new pictures, from the picture index, not from a count of passes (the E-PL1's loop has another time-out).
Run:  python3 -I tools/peaking_red.py  then  python3 -I tools/make.py builds/e-pl1-12-peaking.json"""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R/"tools"))
from peaking import (Asm, W, B0, HOOK, T, TIMER, OWN, KIND, GETTER, GATE, SHOW, BEQ, BNE, BRA, stock)
SIZE = 0x6F561404                   # screen size index, call [d2],16; 0 = the camera's own 960x240 screen
ADDR = 0x6F2055E2                   # buffer id -> address
INDEX, TABLE = 0x60470ED8, 0x6F5D8C0C   # picture index; three picture buffers, on screen = (index + 2) mod 3
RED = 0x60470810                    # palette source, entry 4: R G B
LAST = 0x6F345C00                   # picture index at the last redraw: own byte, 0xFF at start, used through the uncached alias 0xAF...
TH = 40                             # mark if |Y - Y right| + |Y - Y below| >= TH (1..128); higher = fewer marks
BCS, BCC = 0xC4, 0xC6
a = Asm(T)
a.call(T+7+9+5, 0xF0, 28)                               # body, saves d2 d3 a2 a3
a.raw("00 4208 fca4"); a.raw(W(TIMER)); a.jmp(HOOK+9)   # the 9 stock bytes, then the rest of the wait step
assert len(a.b) == 21
def load(x): a.raw("fca8"); a.raw(W(x))                 # movbu (x),d0
def store(x): a.raw("fc82"); a.raw(W(x))                # movbu d0,(x)
def isnt(v): a.raw(bytes([0xA0, v & 255]))              # cmp v,d0
last = 0xAF000000 | (LAST & 0xFFFFFF)
a.raw("fca4"); a.raw(W(TIMER)); a.raw("fac8e803"); a.br(BNE, "off")                             # live view running
a.raw("fccc21c00000 9000 04"); a.call(GETTER, 0xC0, 12); a.raw("14"); isnt(1); a.br(BNE, "off") # MF
a.call(SIZE, 0x80, 16); a.raw("14"); isnt(0); a.br(BNE, "off")                                  # own screen
load(OWN); isnt(0); a.br(BEQ, "done")                                                           # face detection holds the plane
load(KIND); isnt(2); a.br(BNE, "first")
a.raw("fca4"); a.raw(W(INDEX)); a.raw("fca9"); a.raw(W(last)); a.raw("f104")                    # d0 = index - last
for v in (0, 1, -2): isnt(v); a.br(BEQ, "done")                                                 # same picture, or only one newer
a.br(BRA, "draw")
a.L("off")
load(KIND); isnt(2); a.br(BNE, "done")
load(OWN); isnt(0); a.br(BEQ, "done")
a.raw("8004 04"); a.call(SHOW, 0xE0, 16)                # hide
a.L("done"); a.raw("dff01c")
a.L("first")
a.call(GATE, 0x80, 8); a.raw("14"); isnt(0); a.br(BNE, "done")
a.raw("2cff00"); store(RED); a.raw("00"); store(RED+1); store(RED+2)
a.L("draw")
a.raw("2c011f"); a.call(ADDR, 0xC0, 20); isnt(0); a.br(BEQ, "done"); a.raw("f1e1")              # a1 = plane
a.raw("fca4"); a.raw(W(INDEX)); isnt(3); a.br(BCC, "done"); store(last)
a.raw("2802"); isnt(3); a.br(BCS, "ok"); a.raw("28fd"); a.L("ok")                               # (index + 2) mod 3
a.raw("54 fcdc"); a.raw(W(TABLE)); a.raw("f380")                                                # a0 = picture on screen
a.raw("fcde"); a.raw(W(-120))                                                                   # a2: 120 rows of cells
a.L("row"); a.raw("2d60ff db")                                                                  # d1: 160 cells
a.raw("f040 f84c08 f103 8e f8ca1f f22b f10b")           # d0 = Y, d3 = |Y right - Y|
a.raw("fa48000f f102 88 f8c81f f222 f102")              # d2 = |Y below - Y|
a.raw("ee"); a.raw(bytes([0x2A, -TH & 255])); a.raw("f8ca1f f232 fae20404")                     # 0x0404 where the sum >= TH
a.raw("f079 fa794001 200c 2102 44 d9")                  # 2x2 pixels, next cell
a.raw("fad08016 fad14001 2201 ba00"); a.br(BNE, "row")
load(KIND); isnt(2); a.br(BEQ, "end")
a.raw("8002 2d011f"); a.call(SHOW, 0xE0, 16)            # first time only
a.L("end"); a.raw("dff01c")
stub = a.done(); hook = b"\xdc"+W(T-HOOK)+b"\xcb"*4
if __name__ == "__main__":
    assert stock[HOOK-B0:HOOK-B0+9].hex() == "004208fca488094760" and T+len(stub) < LAST-32 and set(stock[T-B0:LAST-B0+32]) == {255}
    s = json.loads((R/"builds/e-pl1-10-grain60.json").read_text())
    for o in s["ops"]:
        x = int(o["offset"], 16)
        if o["block"] == 0 and x == 0x2156F8: o["new"], o["note"] = "2c3900", "FIRMWARE screen: minor digit 9"
        assert o["block"] or x+len(o["new"])//2 <= T-B0 or x >= LAST-B0+32
    for at, new, note in ((T, stub, "tools/peaking_red.py: red focus peaking in MF live view"), (HOOK, hook, "live view loop, wait step: run the peaking code first")):
        s["ops"].append({"block":0, "offset":hex(at-B0), "expect":stock[at-B0:at-B0+len(new)].hex(), "new":new.hex(), "note":note})
    s["name"] = "e-pl1-12-peaking"; s["description"] = "Build 10 plus red focus peaking in MF live view. BODY 2.9. Camera-tested on one E-PL1."
    (R/"builds/e-pl1-12-peaking.json").write_text(json.dumps(s, indent=1)+"\n"); print("stub", len(stub), "bytes, ends", hex(T+len(stub)))
