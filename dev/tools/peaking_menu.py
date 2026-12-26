"""Build 13: Custom Menu A gets a row PEAKING (OFF / R:RED / Ye:YELLOW / W:WHITE) and peaking follows it. BODY 3.0.
Port of the E-P1 menu row in pen-ep-mods (MIT, camera-tested there; menu.md, stubs/stageB_menu_row.py, stage5_peaking_menu.py). Addresses found for the E-PL1.
- Row: the dormant setting 270 (tag 0x9A21, one byte, default 0), the same one as on the E-P1. Stock keeps it but has no menu row and no reader for it.
- Screens 5 to 8 are the four versions of the Custom Menu; each gets the row at the end of group A.
- Texts: three help texts that repeat another one (630 = 629, 577 = 410, 578 = 409) are freed by pointing their only user at the twin, then
  rewritten in all 34 languages. In Japanese and Korean the twin shows the other button's icon.
- Peaking code: build 12 plus reading the setting, hiding once when it changes, and the colour.
Build 14 (argument "thin", BODY 3.1): the same with lines one overlay pixel wide. A marked cell of 2 x 2 pixels gets only its left column when the
change is stronger sideways, else only its top row. Same threshold, same cells, no extra memory reads.
Build 16 (argument "grain", BODY 3.3): build 15 (thin lines, no stabilizer) plus a row FILM GRAIN at the end of Custom Menu G, see tools/grain_menu.py.
Build 17 (argument "art", BODY 3.4): 16 with both new rows usable in ART mode. A row's lock rule is a record {setting, list of condition numbers, count} in the
table at 0x6F41C4A0 (walked by 0x6F385A6E); the first true condition greys the row and blocks the change. Condition 10 (0x6F385EFF) means dial on ART.
Run:  python3 -I tools/peaking_menu.py [thin | grain | art]  then  python3 -I tools/make.py builds/e-pl1-13-peaking-menu.json"""
import hashlib, json, struct, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R/"tools")); import oe
from peaking import Asm, W, B0, HOOK, T, TIMER, OWN, KIND, GETTER, GATE, SHOW, BEQ, BNE, BRA
import grain_menu
from peaking_red import SIZE, ADDR, INDEX, TABLE, RED, LAST, TH, BCS, BCC
blk = oe.unpack((R/"firmware/OLY_E_074_1302_0000_0000.BIN").read_bytes())[0]; c, L = blk[0].code, blk[1].code
TAG, SETTING, LASTV = 0x9A21, 270, LAST+1; ART = "art" in sys.argv[1:]; GRAIN = ART or "grain" in sys.argv[1:]; THIN = GRAIN or "thin" in sys.argv[1:]        # LASTV: menu value peaking was last drawn with (0xFF at start)
u32 = lambda a: struct.unpack_from("<I", c, a-B0)[0]; u16 = lambda a: struct.unpack_from("<H", c, a-B0)[0]; rd = lambda a, n: c[a-B0:a-B0+n]
P = lambda *v: struct.pack(f"<{len(v)}I", *v); H = lambda *v: struct.pack(f"<{len(v)}H", *v)
G_GRAIN = 574; G_LABEL, G_WHITE, G_W, G_OFF, G_RED, G_YEL, G_R, G_YE = 630, 577, 578, 148, 420, 418, 786, 784   # GUI text ids (text index + 57)

# ---------- peaking code
def code():
    a = Asm(T); last, lastv = 0xAF000000 | (LAST & 0xFFFFFF), 0xAF000000 | (LASTV & 0xFFFFFF)
    a.call(T+21, 0xF0, 28); a.raw("00 4208 fca4"); a.raw(W(TIMER)); a.jmp(HOOK+9); assert len(a.b) == 21
    def load(x): a.raw("fca8"); a.raw(W(x))
    def store(x): a.raw("fc82"); a.raw(W(x))
    def isnt(v): a.raw(bytes([0xA0, v & 255]))
    def get(tag): a.raw("fccc"); a.raw(W(tag)); a.raw("9000 04"); a.call(GETTER, 0xC0, 12); a.raw("14")
    a.raw("fca4"); a.raw(W(TIMER)); a.raw("fac8e803"); a.br(BNE, "off")
    get(0xC021); isnt(1); a.br(BNE, "off")
    a.call(SIZE, 0x80, 16); a.raw("14"); isnt(0); a.br(BNE, "off")
    get(TAG); a.raw("82"); isnt(0); a.br(BEQ, "off"); isnt(4); a.br(BCC, "off")                    # d2 = menu value, 1 to 3 = on
    load(OWN); isnt(0); a.br(BEQ, "done")
    load(KIND); isnt(2); a.br(BNE, "first")
    load(lastv); a.raw("a2"); a.br(BNE, "off")                                                      # colour changed: hide, next pass shows it
    a.raw("fca4"); a.raw(W(INDEX)); a.raw("fca9"); a.raw(W(last)); a.raw("f104")
    for v in (0, 1, -2): isnt(v); a.br(BEQ, "done")
    a.br(BRA, "draw")
    a.L("off")
    load(KIND); isnt(2); a.br(BNE, "done")
    load(OWN); isnt(0); a.br(BEQ, "done")
    a.raw("8004 04"); a.call(SHOW, 0xE0, 16)
    a.L("done"); a.raw("dff01c")
    a.L("first")
    a.call(GATE, 0x80, 8); a.raw("14"); isnt(0); a.br(BNE, "done")
    a.raw("88"); store(lastv)
    a.raw("2cff00"); store(RED); a.raw("aa02"); a.br(BCC, "g"); a.raw("00"); a.L("g"); store(RED+1)   # green for yellow and white
    a.raw("aa03"); a.br(BEQ, "b"); a.raw("00"); a.L("b"); store(RED+2)                              # blue for white
    a.L("draw")
    a.raw("2c011f"); a.call(ADDR, 0xC0, 20); isnt(0); a.br(BEQ, "done"); a.raw("f1e1")
    a.raw("fca4"); a.raw(W(INDEX)); isnt(3); a.br(BCC, "done"); store(last)
    a.raw("2802"); isnt(3); a.br(BCS, "ok"); a.raw("28fd"); a.L("ok")
    a.raw("54 fcdc"); a.raw(W(TABLE)); a.raw("f380")
    a.raw("fcde"); a.raw(W(-120))
    a.L("row"); a.raw("2d60ff db f040 f84c08 f103 8e f8ca1f f22b f10b fa48000f f102 88 f8c81f f222 f102")
    if THIN: a.raw("88 f10c f8c81f")                                                                # d0 = -1 where the sideways change is stronger
    a.raw("ee"); a.raw(bytes([0x2A, -TH & 255])); a.raw("f8ca1f f232")                              # d2 = -1 where the cell is marked
    if THIN: a.raw("f208 f8e004 fae20404 fa714001 f8c008 f222 f079")                                # lower row: left pixel or none; upper row: left or both
    else: a.raw("fae20404 f079 fa794001")
    a.raw("200c 2102 44 d9")
    a.raw("fad08016 fad14001 2201 ba00"); a.br(BNE, "row")
    load(KIND); isnt(2); a.br(BEQ, "end")
    a.raw("8002 2d011f"); a.call(SHOW, 0xE0, 16)
    a.L("end"); a.raw("dff01c")
    return a.done()

# ---------- menu
SCREENS, ELEM, VALUES, OP52 = 0x6F4C2690, 0x6F4A0468, 0x6F4E7C78, 0x6F4A7574
FREE, FEND = 0x6F346000, 0x6F34D000              # all FF in stock, no reference found, copied to RAM at reset
# one entry per new row: group (0 = A), setting, an ordinary row of that group whose states are the pattern
ROWS = [(0, 270, 423)] + ([(6, 271, 51)] if GRAIN else [])       # MF ASSIST, NOISE REDUCT.
def menu():
    new, edit, at, seen = [], [], FREE, {}
    def put(data, note):
        nonlocal at
        if data in seen: return seen[data]
        at = (at+3) & ~3; new.append((at, data, note)); seen[data] = at; at += len(data); return at-len(data)
    def change(a, old, val, note): assert rd(a, len(old)) == old and len(old) == len(val), (hex(a), note); edit.append((a, val, note))
    def until2000(a):
        r = []
        while u32(a) != 2000: r.append(u32(a)); a += 4
        return r
    for s in (5, 6, 7, 8):
        d = SCREENS+24*s; n, tm, st, p3, p4, _ = (u32(d+4*i) for i in range(6)); assert u32(tm+40) == 10; sm = u32(tm+44)
        mp = [u32(sm+4*i) for i in range(n)]; t = [list(struct.unpack_from("<13I", c, st-B0+52*i)) for i in range(n)]; l3, l4 = until2000(p3), until2000(p4); w = f"Custom Menu version {s}: "; late = []
        for gi, new_id, sample in ROWS:
            g = u32(tm+4*gi); items, cnt, flags = u32(g+4), u32(g+8), u32(g+12); G = gi+1; name = "ABCDEFGHIJ"[gi]
            last = mp.index(G << 16 | cnt << 8); it = [u16(items+2*i) for i in range(cnt)]; assert new_id not in it
            row = mp.index(G << 16 | (it.index(sample)+1) << 8); lst = mp.index(mp[row] | 1); nr, nl = len(t), len(t)+1; pat = t[lst]
            assert t[last][2] == last+1 and t[last+1][0] == last and mp[last+1] == G+1 << 16 | 1 << 8 and pat[0] == pat[2] == 0x200000 | lst and pat[4] == pat[8] == pat[10] == row and t[row][6] == t[row][8] == lst
            r = list(t[row]); r[0], r[2], r[6], r[8] = last, last+1, nl, nl
            v = list(pat); v[0] = v[2] = 0x200000 | nl; v[4] = v[8] = v[10] = nr
            t[last][2] = nr; t[last+1][0] = nr; t += [r, v]; mp += [G << 16 | (cnt+1) << 8, G << 16 | (cnt+1) << 8 | 1]; l3.append(nr << 16 | new_id); l4.append(nl << 16 | new_id)
            late.append((g, items, cnt, flags, it, new_id, w+f"group {name} "))
        change(d, P(n), P(len(t)), w+"number of states")
        change(d+8, P(st), P(put(b"".join(P(*x) for x in t), w+"states")), w+"states")
        change(d+12, P(p3), P(put(P(*l3, 2000), w+"row list")), w+"row list")
        change(d+16, P(p4), P(put(P(*l4, 2000), w+"value-list list")), w+"value-list list")
        change(tm+44, P(sm), P(put(P(*mp), w+"state map")), w+"state map")
        for g, items, cnt, flags, it, new_id, w in late:
            change(g+4, P(items), P(put(H(*it, new_id), w+"rows")), w+"rows")
            change(g+8, P(cnt), P(cnt+1), w+"row count")
            change(g+12, P(flags), P(put(rd(flags, 2*cnt)+H(1), w+"flags")), w+"flags")
    # setting 270: values 0 to 3
    assert u16(VALUES) == SETTING and u16(VALUES+12) == 2 and rd(u32(VALUES+4), 2) == b"\0\1"
    change(VALUES+4, P(u32(VALUES+4)), P(put(bytes([0, 1, 2, 3]), "values of the setting")), "values of the setting"); change(VALUES+12, H(2), H(4), "number of values")
    # current value in the row: elements 597 OFF (stock), 598 (stock ON), 549 and 550 (empty in stock)
    assert u16(OP52) == SETTING and u32(OP52+8) == 2 and u32(ELEM+4*549) == u32(ELEM+4*550) == 0x6F4243F0
    change(OP52+4, P(u32(OP52+4)), P(put(b"".join(P(1, v, e) for v, e in enumerate((597, 598, 549, 550))), "value -> element")), "value -> element"); change(OP52+8, P(2), P(4), "value -> element count")
    e = u32(ELEM+4*598); assert u16(u32(ELEM+4*597)+8) == G_OFF and rd(e+24, 24) == bytes(24)
    change(e+8, H(146), H(G_R), "element 598: ON -> R")
    for k, g in ((549, G_YE), (550, G_W)): b = bytearray(rd(e, 48)); b[8:10] = H(g); change(ELEM+4*k, P(0x6F4243F0), P(put(bytes(b), f"element {k}")), f"element {k}")
    # row label, and the pop-up: a copy of NOISE FILTER's (element 503, four entries) with other texts
    e = u32(ELEM+4*594); assert struct.unpack_from("<7H", c, e+24-B0) == (8, 45, 6, 16, 807, 65280, SETTING); change(e+32, H(807), H(G_LABEL), "row label: blank -> PEAKING")
    e = u32(ELEM+4*503); b = bytearray(rd(e, 24*15)); assert b[24*14:] == bytes(24) and struct.unpack_from("<2H", b, 24) == (3, 367)
    b[26:28] = H(G_LABEL)
    for k, g in enumerate((G_OFF, G_RED, G_YEL, G_WHITE)): o = 24*(10+k); assert struct.unpack_from("<7H", b, o)[:4] == (8, 45, 216, 54+32*k) and b[o+12] == k; b[o+8:o+10] = H(g)
    change(ELEM+4*595, P(u32(ELEM+4*595)), P(put(bytes(b), "pop-up")), "element 595: pop-up with four entries")
    # the only users of the three texts move to the twin text
    for a, old, twin in ((0x6F4639D2, 630, 629), (0x6F463912, 577, 410), (0x6F463972, 578, 409)): assert u16(a-2) == 3; change(a, H(old), H(twin), f"help text {old} -> its twin {twin}")
    if GRAIN: grain_menu.elements(put, change, u32, u16, rd)
    if ART:
        free = put(bytes([4, 11, 14, 15]), "lock conditions without ART")
        for a, i in ((0x6F41CA58, 270), (0x6F41CA64, 271)):
            assert u32(a) == i and rd(u32(a+4), u32(a+8)) == bytes([4, 10, 11, 14, 15]); change(a+4, P(u32(a+4), 5), P(free, 4), f"lock rule of setting {i}: no longer locked in ART")
    assert at <= FEND and set(rd(FREE-32, FEND-FREE+32)) == {255}
    return new, edit

# ---------- texts, block 1
RB = 0xAFE8FE40                                  # RAM address of the language header (0x3E0 into each language)
def languages():
    r = []; i = 32
    while 0x40000000 < struct.unpack_from("<I", L, i)[0] < 0x43000000:
        o, n = struct.unpack_from("<2I", L, i); o -= 0x40960400; r.append((o+0x3E0, o, o+n)); i += 16
    assert len(r) == 34 and all(struct.unpack_from("<I", L, h+20)[0] == RB+0x24 for h, _, _ in r); return r
def entry(h, g): return struct.unpack_from("<I", L, h+16)[0]-RB+h+16*(g-57)
def record(h, g):
    s = q = struct.unpack_from("<I", L, entry(h, g))[0]-RB+h
    while struct.unpack_from("<H", L, q)[0]: q += 4+2*struct.unpack_from("<H", L, q)[0]
    return s, q+2
def texts():
    ops = []
    for h, lo, hi in languages():
        name = L[h+4:h+7].decode(); font = L[entry(h, G_RED)+4:entry(h, G_RED)+16]
        for g, t in ((G_LABEL, "PEAKING"), (G_WHITE, "W:WHITE"), (G_W, "W"), *([(G_GRAIN, "FILM GRAIN")] if GRAIN else [])):
            s, e = record(h, g); new = H(len(t), 1)+t.encode("utf-16-le")+H(0); assert lo < s and e <= hi and len(new) <= e-s, (name, g)
            ops += [(s, new, f"{name} text {g} -> {t}"), (entry(h, g)+4, font, f"{name} text {g}: font as R:RED")]
    return ops

if __name__ == "__main__":
    stub = code(); hook = b"\xdc"+W(T-HOOK)+b"\xcb"*4; new, edit = menu()
    assert T+len(stub) < LAST-32 and set(rd(T, FREE-T)) == {255} and rd(HOOK, 9).hex() == "004208fca488094760"
    s = json.loads((R/"builds/e-pl1-10-grain60.json").read_text()); ops = s["ops"]
    for o in ops:
        x = int(o["offset"], 16)
        if (o["block"], x) == (0, 0x2156EC): o["new"], o["note"] = "2c3300", "FIRMWARE screen: major digit 3"
        if (o["block"], x) == (0, 0x2156F8): o["new"], o["note"] = ("2c3100", "FIRMWARE screen: minor digit 1") if THIN else ("2c3000", "FIRMWARE screen: minor digit 0")
        if GRAIN and (o["block"], x) == (0, 0x2156F8): o["new"], o["note"] = ("2c3400", "FIRMWARE screen: minor digit 4") if ART else ("2c3300", "FIRMWARE screen: minor digit 3")
    if GRAIN: s["ops"] = ops = grain_menu.replace(ops); new += grain_menu.code(rd)
    def op(b, off, data, note):
        old = blk[b].code[off:off+len(data)]
        if old != data: ops.append({"block":b, "offset":hex(off), **({"expect":old.hex()} if len(old) <= 16 else {"expect_sha256":hashlib.sha256(old).hexdigest()}), "new":data.hex(), "note":note})
    op(0, T-B0, stub, "tools/peaking_menu.py: focus peaking, colour from the menu"); op(0, HOOK-B0, hook, "live view loop, wait step: run the peaking code first")
    for a, d, w in new: op(0, a-B0, d, "new data: "+w if GRAIN else "new menu data: "+w)
    for a, d, w in edit: op(0, a-B0, d, w)
    for a, d, w in texts(): op(1, a, d, w)
    if GRAIN: op(0, 0x3B9CC, b"\0", "stabilizer type setter 0x6F1BCDEB: mov 1,d0 -> mov 0,d0, no stabilizer fitted (tools/no_ibis.py)")
    s["name"] = "e-pl1-17-art-rows" if ART else "e-pl1-16-grain-menu" if GRAIN else "e-pl1-14-thin-peaking" if THIN else "e-pl1-13-peaking-menu"
    s["description"] = "Build 10 plus focus peaking with a PEAKING row in Custom Menu A (off, red, yellow, white). "+("Thin lines, stabilizer never started, FILM GRAIN row in Custom Menu G"+(", both rows usable in ART. BODY 3.4. UNTESTED." if ART else ". BODY 3.3. Works, but the rows are locked in ART.") if GRAIN else "Thin lines. BODY 3.1. UNTESTED." if THIN else "BODY 3.0. Works on the camera.")
    (R/f"builds/{s['name']}.json").write_text(json.dumps(s, indent=1)+"\n")
    print("peaking code", len(stub), "bytes; menu data", sum(len(d) for _, d, _ in new), "bytes to", hex(max(a+len(d) for a, d, _ in new if a < FEND)), ";", len(edit), "menu edits;", len(texts()), "text ops")
