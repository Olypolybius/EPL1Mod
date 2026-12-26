"""FILM GRAIN row for build 16 (BODY 3.3), used by tools/peaking_menu.py grain.
- Setting 271 (tag 0x9A31, one byte, default 0) has a finished but unlisted menu row, like PEAKING's setting 270. Stock reads it in three places as a
  hidden switch (0 = do nothing). Those three tests now always take the "0" way, so the stock camera behaves as before whatever the row says.
- 0 OFF, 1 LOW (30 %), 2 STANDARD (60 %, as in builds 10 to 15), 3 HIGH (100 %, as in build 8). NOISE REDUCT. is an ordinary setting again.
- The two pieces of code replace tools/grain_switch_nr.s and tools/grain_curve.s and live in the free area; each strength has its own pair of curves
  that take out the light the grain adds (the curves of build 10, scaled)."""
import json, math, struct
from pathlib import Path
from peaking import Asm, W, B0, GETTER, BEQ, BNE, BRA
R = Path(__file__).resolve().parent.parent; BCC = 0xC6
TAG, SETTING, VALUES, OP52, ELEM = 0x9A31, 271, 0x6F4E7C8C, 0x6F4A7584, 0x6F4A0468
CODE, CURVES = 0x6F34D000, 0x6F34D200            # curves: colour LOW, STANDARD, HIGH, then TRI-X LOW, STANDARD, HIGH, 512 bytes each
WEIGHT = (77, 154, 256)                          # of 256
SITE2, BLEND, SKIP = 0x6F5A8445, 0x6F5A844E, 0x6F5A8499; SITE3, BACK3, TRI_CLEAN = 0x6F1FF49F, 0x6F1FF4AD, 0x6F3170E4
STUB2, STUB3 = 0x6F5A7D49, 0x6F5A7D89            # the old pieces of code: these bytes stay stock now
READERS = (0x6F21910F, 0x6F3B0BA1, 0x6F3B0DEA)   # bne +5 after "setting 271 == 0?"
P = lambda *v: struct.pack(f"<{len(v)}I", *v); H = lambda *v: struct.pack(f"<{len(v)}H", *v)

def curves():
    ops = json.loads((R/"builds/e-pl1-10-grain60.json").read_text())["ops"]; old = {int(o["offset"], 16)+B0: bytes.fromhex(o["new"]) for o in ops if o["block"] == 0}
    trix = struct.unpack("<256H", old[B0+0x195CC4]); look = lambda x: trix[min(int(x), 254)]+(trix[min(int(x), 254)+1]-trix[min(int(x), 254)])*(x-min(int(x), 254)); col, tri = [], []
    for w in WEIGHT:
        S = 24*w/256
        def unlift(y):
            s = S if y <= 235 else S*(255-y)/20
            return 4*math.log1p(math.exp((y-s)/4)) if y < 80 else y-s
        lift = [min(255.0, unlift(i)) for i in range(256)]
        for out, f in ((col, lambda v: v*1023/255), (tri, look)):
            v = [min(1023, round(f(x))) for x in lift]; assert v[0] >= 0 and all(a <= b for a, b in zip(v, v[1:])); out.append(struct.pack("<256H", *v))
    assert col[1] == old[0x6F345400] and tri[1] == old[0x6F345600]
    return b"".join(col+tri)

def get(a): a.raw("fccc"); a.raw(W(TAG)); a.raw("9000 04"); a.call(GETTER, 0xC0, 12); a.raw("14")     # d0 = setting; keeps d2, d3, a2, a3
def blend():
    """in place of the stock blend weights (both 256): image weight 256, grain weight from the menu. a2 = shot object, d2 = its second pointer"""
    a = Asm(CODE); a.raw("2c0001 f8931e"); get(a); a.raw("f1e8 a000"); a.br(BEQ, "none"); a.raw("a004"); a.br(BCC, "none")
    a.raw("2d4d00 a001"); a.br(BEQ, "set"); a.raw("2d9a00 a002"); a.br(BEQ, "set"); a.raw("2d0001")
    a.L("set"); a.raw("f89720"); a.jmp(BLEND)
    a.L("none"); a.raw("f8264c fa653471 a54a"); a.br(BEQ, "zero"); a.raw("a553"); a.br(BEQ, "zero"); a.raw("08"); a.jmp(SKIP)   # no grain: skip the step,
    a.L("zero"); a.raw("04"); a.br(BRA, "set"); return a.done()                                                                 # but TRI-X needs it for black and white
def pick(at):
    """in the job builder, in place of mov <Grainy curve>,d0: the curve that belongs to the strength. a1 = job options"""
    a = Asm(at); a.raw("f005 fa613471 a04a"); a.br(BEQ, "tri"); a.raw("a053"); a.br(BEQ, "tri")
    get(a); a.raw("a000"); a.br(BEQ, "two"); a.raw("a004"); a.br(BCC, "two"); a.L("col"); a.raw("f8c009 fcc0"); a.raw(W(CURVES-512)); a.jmp(BACK3)
    a.L("two"); a.raw("8002"); a.br(BRA, "col")
    a.L("tri"); get(a); a.raw("a000"); a.br(BEQ, "clean"); a.raw("a004"); a.br(BCC, "clean"); a.raw("f8c009 fcc0"); a.raw(W(CURVES+1536-512)); a.jmp(BACK3)
    a.L("clean"); a.raw("fccc"); a.raw(W(TRI_CLEAN)); a.jmp(BACK3); return a.done()
def pick_at(): return CODE+(len(blend())+15 & ~15)

def code(rd):
    b, k = blend(), pick(pick_at()); cv = curves(); assert pick_at()+len(k) <= CURVES and set(rd(CODE, CURVES-CODE+len(cv)+64)) == {255}
    return [(CODE, b, "grain weight from FILM GRAIN"), (pick_at(), k, "final curve for that weight"), (CURVES, cv, "final curves, colour and TRI-X, for LOW, STANDARD, HIGH")]
def replace(ops):
    """the ops of build 10 with its two pieces of grain code and two curves taken out and their two entry jumps pointed at the new code"""
    out, gone = [], 0
    for o in ops:
        a = int(o["offset"], 16)+B0 if o["block"] == 0 else None
        if a in (STUB2, STUB3, 0x6F345400, 0x6F345600): gone += 1; continue
        if a == SITE2: o = {**o, "new":(b"\xdc"+W(CODE-SITE2)+b"\xcb"*4).hex(), "note":"grain step, blend weights: grain strength from FILM GRAIN"}; gone += 1
        if a == SITE3: o = {**o, "new":(b"\xdc"+W(pick_at()-SITE3)+b"\xcb").hex(), "note":"job builder: pick the final curve"}; gone += 1
        out.append(o)
    assert gone == 6; return out

def elements(put, change, u32, u16, rd):
    assert u16(VALUES) == SETTING and u16(VALUES+12) == 2 and rd(u32(VALUES+4), 2) == b"\0\1"
    change(VALUES+4, P(u32(VALUES+4)), P(put(bytes([0, 1, 2, 3]), "values of the setting")), "FILM GRAIN values"); change(VALUES+12, H(2), H(4), "FILM GRAIN number of values")
    assert u16(OP52) == SETTING and u32(OP52+8) == 2 and u32(ELEM+4*1291) == u32(ELEM+4*1292) == 0x6F4243F0
    change(OP52+4, P(u32(OP52+4)), P(put(b"".join(P(1, v, e) for v, e in enumerate((602, 603, 1291, 1292))), "FILM GRAIN value -> element")), "FILM GRAIN value -> element"); change(OP52+8, P(2), P(4), "FILM GRAIN value count")
    e = u32(ELEM+4*603); assert u16(u32(ELEM+4*602)+8) == 148 and rd(e+24, 24) == bytes(24) and u16(e+12) == SETTING
    change(e+8, H(146), H(369), "element 603: ON -> LOW")
    for k, g in ((1291, 218), (1292, 368)): b = bytearray(rd(e, 48)); b[8:10] = H(g); change(ELEM+4*k, P(0x6F4243F0), P(put(bytes(b), f"element {k}")), f"element {k}")
    e = u32(ELEM+4*599); assert struct.unpack("<7H", rd(e+24, 14)) == (8, 45, 6, 16, 807, 65280, SETTING); change(e+32, H(807), H(574), "row label: blank -> FILM GRAIN")
    b = bytearray(rd(u32(ELEM+4*503), 24*15)); assert struct.unpack_from("<2H", b, 24) == (3, 367) and [struct.unpack_from("<H", b, 24*(10+k)+8)[0] for k in range(4)] == [148, 369, 217, 368]
    b[26:28] = H(574); change(ELEM+4*600, P(u32(ELEM+4*600)), P(put(bytes(b), "FILM GRAIN pop-up (NOISE FILTER's with another title)")), "element 600: pop-up with four entries")
    assert u16(0x6F463AF2-2) == 3; change(0x6F463AF2, H(574), H(413), "help text 574 -> its twin 413")
    for a in READERS: assert rd(a-2, 2) == b"\xa0\0"; change(a, b"\xc9\x05", b"\xcb\xcb", "stock reader of setting 271: always as if 0")
