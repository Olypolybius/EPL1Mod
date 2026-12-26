"""Write builds/e-pl1-20-buttons.json = build 19 + four more choices for the Fn button and the movie button. BODY 3.7.
    python3 -I tools/buttons.py          (then tools/make.py)
New choices in both FUNCTION menus: PEAKING (press: off, press: last colour), ISO, WB and METERING (press: the camera's own direct setting strip).
How the buttons work in 1.3:
- Settings 71 (Fn) and 72 (movie button) hold a function number, nearly always the number of the setting it works on. Allowed values: records 0x6F4E72B4 and
  0x6F4E72C8. The menu picks what it shows by value -> element lists: current value 0x6F42AF50 / 0x6F43B184, help text 0x6F463674 / 0x6F4642C8.
- 0x6F41DDC0: 56 records {function, event, second event}. A press sends 0x2000000 | event. ISO 0x1A0, WB 0x106 and METERING 0x107 are already there and have
  their handlers, as they do for the arrow keys; their direct strip (record 0x6F4AC1C0[]) is of the same kind as DRIVE's on the down arrow, and the code that closes a strip
  already asks whether a function button opened it (0x6F3A430C). The record of function 10040 (no button can hold it) becomes 270 PEAKING, event 0x153 (unused).
- 0x6F3E86D9 picks one of 14 {event, 1, handler, 0} tables by camera state. Copies in free flash get the events they lack.
- 0x60458298 = function held. A press that opens no strip has to clear it, else the camera thinks the button is still down (0x6F3E4385 clears it on release only for
  functions without a strip): wrapper KEEP.
- Rules at 0x6F4CF430 (setting 71) and 0x6F4CF444 (72): in some states a button does something else (100 = as while filming, 2000 = nothing), by value tables of 14 pairs.
  PEAKING goes as MF does there, ISO / WB / METERING as one-touch WB does.
- PEAKING's colour while it is off: the RAM byte with the last drawn value, and for after power off setting 392 (tag 0x92A1, one byte, default 0xFE), which no code
  reads by number; it lies among the print settings.
- Element table 0x6F4A0468 (5429 pointers, count next to its only pointer at 0x6F421AFC): copied to free flash with 11 more."""
import hashlib, json, struct, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R/"tools")); import make, oe
from peaking import Asm, W, BEQ, BNE, BRA
from peaking_red import LAST
B0 = 0x6F181420; stockf = (R/"firmware/OLY_E_074_1302_0000_0000.BIN").read_bytes()
base = json.loads((R/"builds/e-pl1-19-ten-films.json").read_text()); ops = base["ops"]
stock = oe.unpack(stockf)[0][0].code; cur = bytearray(oe.unpack(make.apply(stockf, ops)[0])[0][0].code)
P = lambda *v: struct.pack(f"<{len(v)}I", *v); H = lambda *v: struct.pack(f"<{len(v)}H", *v)
at = lambda a, n: bytes(cur[a-B0:a-B0+n]); u32 = lambda a: struct.unpack("<I", at(a, 4))[0]; u16 = lambda a: struct.unpack("<H", at(a, 2))[0]
span = bytearray(len(stock))
for o in ops:
    if o["block"] == 0: x = int(o["offset"], 16); n = len(o["new"])//2; span[x:x+n] = b"\1"*n
def put(a, new, note, old=None):
    x, n = a-B0, len(new); assert old is None or at(a, n) == old, (hex(a), note, at(a, n).hex())
    if any(span[x:x+n]):
        o = [o for o in ops if o["block"] == 0 and int(o["offset"], 16) <= x and x+n <= int(o["offset"], 16)+len(o["new"])//2]; assert o, f"{a:#x} {note}: crosses an older op"
        o = o[0]; y = int(o["offset"], 16); b = bytearray.fromhex(o["new"]); b[x-y:x-y+n] = new; o["new"] = b.hex(); o["note"] += "; 3.7: "+note
    else:
        e = stock[x:x+n]; span[x:x+n] = b"\1"*n
        ops.append({"block": 0, "offset": hex(x), **({"expect": e.hex()} if n <= 16 else {"expect_sha256": hashlib.sha256(e).hexdigest()}), "new": bytes(new).hex(), "note": note})
    cur[x:x+n] = new
FREE, FEND = 0x6F34E7DC, 0x6F368F00; free = FREE
def new(data, note):
    global free
    a = free; assert set(at(a, len(data)+16)) == {255} and a+len(data) <= FEND, note; put(a, data, "new data: "+note); free = (a+len(data)+3) & ~3; return a
put(B0+0x2156f8, b"\x2c\x37\0", "FIRMWARE screen: minor digit 7", b"\x2c\x36\0")
PEAK, ISO, WB, MET = 270, 9, 12, 2; FN = [PEAK, ISO, WB, MET]; OFF, MF, OTWB, LCD, RAW = 2000, 130, 122, 424, 33; EV = {PEAK: 0x153, ISO: 0x1A0, WB: 0x106, MET: 0x107}; COLOUR = 392
GET, SET, CLEAR, STRIP = 0x6F373C02, 0x6F373C49, 0x6F3E55CA, 0x6F3A43C6
# ---- function -> event
MAP = 0x6F41DDC0; fmap = {u16(MAP+12*k): (MAP+12*k, u32(MAP+12*k+4), u32(MAP+12*k+8)) for k in range(56)}; assert len(fmap) == 55 and PEAK not in fmap   # 100 is there twice
for f in (ISO, WB, MET): assert fmap[f][1] == EV[f]
assert not any(v[1] == 0x153 or v[2] == 0x153 for v in fmap.values()); put(fmap[10040][0], P(PEAK, 0x153, 0), "function table: 10040 (on no button) -> PEAKING, event 0x153", P(10040, 0x134, 0))
# ---- handlers
def stub(f, note): s = Asm(free); f(s); return new(s.done(), note)
def toggle(s):                                       # event handler: d0 = 0 done
    lastv = 0xAF000000 | (LAST+1 & 0xFFFFFF)          # menu value peaking was last drawn with, 0xFF at start (peaking_menu.py)
    get = lambda n: (s.raw(b"\x2c"+H(n)), s.call(GET, 0xC0, 12)); is_ = lambda v: s.raw(bytes([0xA0, v]))
    def colour(no):                                   # d0 = 1 to 3? else go on at no
        is_(0); s.br(BEQ, no); is_(3); s.br(0xC5, no)                              # bhi
    s.raw("cf80 f8fefc"); get(PEAK); is_(0); s.br(BEQ, "on")
    s.raw("82 fc82"); s.raw(W(lastv)); s.raw(b"\x2c"+H(COLOUR)); s.raw("89"); s.call(SET, 0xE0, 16); s.raw("04"); s.br(BRA, "set")        # off: keep the colour
    s.L("on"); s.raw("fca8"); s.raw(W(lastv)); colour("stored"); s.br(BRA, "have")
    s.L("stored"); get(COLOUR); s.raw("14"); colour("red"); s.br(BRA, "have")
    s.L("red"); s.raw("8001"); s.L("have"); s.raw("81")
    s.L("set"); s.raw(b"\x2c"+H(PEAK)); s.call(SET, 0xE0, 16); s.call(CLEAR, 0, 4); s.raw("00 df8008")
TOGGLE = stub(toggle, "PEAKING press: on / off")
def keep(s):                                         # a1 = stock handler; afterwards: no strip open -> function held = none
    s.raw("cf80 f8fefc f0f1 82"); s.call(STRIP, 0, 0); s.raw(b"\xfa\xc8"+H(OFF)); s.br(BNE, "x"); s.call(CLEAR, 0, 4); s.L("x"); s.raw("88 df8008")
KEEP = stub(keep, "ISO / WB / METERING press: stock handler, then clear the held function if no strip is open")
def wrap(h):
    def f(s): s.raw("fcdd"); s.raw(P(h)); s.jmp(KEEP)
    return stub(f, f"handler {h:#x} by way of KEEP")
def none(s): s.raw("f8fefc"); s.call(CLEAR, 0, 4); s.raw("00 df0004")
NONE = stub(none, "ISO / WB / METERING press where the camera has no strip: nothing")
LEAVE = 0x6F3FA59E; WR = {h: wrap(h) for h in (0x6F3F4AA6, 0x6F3F4D59, 0x6F3F656F, LEAVE)}
# ---- event tables by camera state: {table: the places in the code that name it}
TABS = {0x6F4F4DE8: (0x6F3E86E4, 0x6F3E87BE), 0x6F4F52E8: (0x6F3E875D,), 0x6F4F56D8: (0x6F3E878C,), 0x6F4F5A88: (0x6F3E8798,), 0x6F4F5D38: (0x6F3E87AB,), 0x6F4F6038: (0x6F3E8753,), 0x6F4F6448: (0x6F3E8771,),
        0x6F4F6818: (0x6F3E877D,), 0x6F4F6AE8: (0x6F3E87A1,), 0x6F4F6DF8: (0x6F3E871E,), 0x6F4F7128: (0x6F3E8713,), 0x6F4F7498: (0x6F3E86F5,), 0x6F4F7548: (0x6F3E87B4,), 0x6F4F76B8: (0x6F3E87D4,)}
for t, refs in TABS.items():
    r = []
    while u32(t+16*len(r)): r.append(list(struct.unpack("<4I", at(t+16*len(r), 16))))
    have = {x[0]: x for x in r}; assert 0x2000153 not in have and all([x[0] for x in r].count(0x2000000 | e) < 2 for e in EV.values())
    for f in (ISO, WB, MET):
        e = 0x2000000 | EV[f]
        if e in have: have[e][2] = WR[have[e][2]]
        else: r.append([e, 1, WR[LEAVE] if have.get(0x2000000 | fmap[RAW][1], [0]*3)[2] == LEAVE else NONE, 0])
    r.append([0x2000153, 1, TOGGLE, 0]); a = new(b"".join(P(*x) for x in r)+bytes(16), f"event table {t:#x} with the new choices")
    for x in refs: put(x, P(a), f"event table {t:#x} -> its copy", P(t))
# ---- the two settings: allowed values, and what a button does in special states
for rec, s in ((0x6F4E72B4, 71), (0x6F4E72C8, 72)):
    v = list(struct.unpack("<13H", at(u32(rec+4), 26))); assert u16(rec) == s and (u16(rec+12), u16(rec+14)) == (26, 2) and v[-1] == OFF
    put(rec+4, P(new(H(*v[:-1], *FN, OFF), f"setting {s}: 17 functions")), f"setting {s}: list"); put(rec+12, H(34), f"setting {s}: length", H(26))
done = {}
for own, s in ((0x6F4CF42C, 71), (0x6F4CF440, 72)):
    assert u16(own) == s and u32(own+8) == 8; r = u32(own+4)
    for k in range(8):
        _, _, t, n = struct.unpack("<4I", at(r+16*k, 16)); assert n == 14
        if t not in done:
            m = [struct.unpack("<2H", at(t+4*j, 4)) for j in range(14)]; d = dict(m); like = lambda f, g: f if d[g] == g else d[g]
            done[t] = new(b"".join(H(*x) for x in m+[(f, like(f, MF if f == PEAK else OTWB)) for f in FN]), f"button rule table {t:#x} with the new choices")
        put(r+16*k+8, P(done[t], 18), f"setting {s} rule {k+1}: table", P(t, 14))
# ---- menu
EREF, OLD, N = 0x6F421AFC, 0x6F4A0468, 5429; assert (u32(EREF), u32(EREF+4)) == (OLD, N); extra = []
def element(like, off, g, note):
    b = bytearray(at(u32(OLD+4*like), 48)); assert b[24:26] == b"\0\0"; b[off:off+2] = H(g); extra.append(new(b, note)); return N+len(extra)-1
SHOW = {PEAK: 630, ISO: 143, WB: 164, MET: 1254}; TITLE = {PEAK: 630, ISO: 143, WB: 164}
cur71 = [(f, element(353, 8, g, f"Fn value {g}")) for f, g in SHOW.items()]; cur72 = [(f, element(895, 8, g, f"movie button value {g}")) for f, g in SHOW.items()]
title = [(f, element(1632, 2, g, f"help title {g}")) for f, g in TITLE.items()]+[(MET, 2958)]; icon = [(MET, 2957)]
def extend(x, vals, note):
    r = struct.unpack("<8HII", at(x, 24)); assert r[:2] == (8, 88); n = r[5]; a = new(at(r[9], 4*n)+b"".join(H(*v) for v in vals), note)
    put(x+10, H(n+len(vals)), note+": count", H(n)); put(x+20, P(a), note+": list", P(r[9]))
el = lambda e, k: u32(OLD+4*e)+24*k
extend(el(315, 2), cur71, "Fn value -> element"); extend(el(894, 2), cur72, "movie button value -> element")
for e, s in ((1622, "Fn"), (1670, "movie button")): extend(el(e, 1), icon, s+" help icon"); extend(el(e, 2), title, s+" help title")
put(EREF, P(new(at(OLD, 4*N)+P(*extra), "element table with 11 more"), N+len(extra)), "element table: its copy", P(OLD, N))
base.update(name="e-pl1-20-buttons", description="Build 19 with PEAKING, ISO, WB and METERING as functions of the Fn button and the movie button. BODY 3.7. UNTESTED.")
(R/"builds/e-pl1-20-buttons.json").write_text(json.dumps(base, indent=1)+"\n"); print("free flash used to", hex(free), ";", len(ops), "ops; toggle", hex(TOGGLE), "keep", hex(KEEP), "none", hex(NONE), "wrappers", {hex(k): hex(v) for k, v in WR.items()})
