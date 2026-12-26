"""Write builds/e-pl1-19-ten-films.json = build 18 + four more art filters (6 -> 10) and new artwork on all ten filter pages. BODY 3.6.

    python3 -I tools/ten_films.py        (needs Pillow and numpy for the pictures; then tools/make.py)

The firmware has ten art filters, four of them left out of the menu: codes 71, 72, 85, 92 (live view / movie twins 80, 81, 87, 94). They become
  71 EKTACHROME (fit ektachrome-n2)   72 GOLD 200 (gold200-n2)   85 PROVIA 100 (provia100f-n2)   92 PORTRA 800 (portra800push1-n2: the plain
  Portra 800 fit is nearly the same as Portra 400, so the fit for one stop push is used)
Curves: mean of the fit's three, white lifted to 985; colour: the fit's overall saturation. Small red / blue gains for EKTACHROME (cool) and GOLD 200 (warm)
are an estimate.

- List: setting 416's allowed values (6 bytes at 0x6F4E1A20, record 0x6F4E7674) -> ten bytes in free flash. The menu list itself takes any length.
- Pictures: code -> picture number at 0x6F508D14, {length, address} table at the start of block 3. All ten new JPEGs lie where the nine stock
  ones (numbers 70 to 78) were; the new number 102 belongs to code 92.
- Icons ART7 to ART10 exist in one size (1500, 1501, 1502, 1494). The smaller ones of the menu are drawn from them into four icons that no
  element uses (1396, 1397, 1399, 1401). Icon coding: 3 bytes (w-1) << 12 | (h-1), 01, then nibbles colour << 2 | run-1, low nibble first.
- Names: help texts 575, 576, 579, 580 repeat 407, 405, 406, 403 (another button's icon); their only users move to the twin.
- Per code: photo step, class, thumbnails, live view, edge tables as the other film looks (as builds 7 and 18). Extra for these codes: own base curves of
  71 and 72 (0x6F2003FC), five special cases of 85 / 87, red / blue gains (SUPERIA's unused pair now belongs to 72 / 81), and colour slot 14 for
  92 / 94, which shared slot 23 with CINE 800. Drive rules: single shots only, as for the others.
"""
import hashlib, importlib.util, json, struct, sys, zipfile
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sp = importlib.util.spec_from_file_location("luts", R/"research/films/epm2mod_luts.py"); L = importlib.util.module_from_spec(sp); sp.loader.exec_module(L)
sys.path.insert(0, str(R/"tools")); import artwork, make, oe
import peaking_menu as M
B0 = 0x6F181420; stockf = (R/"firmware/OLY_E_074_1302_0000_0000.BIN").read_bytes()
base = json.loads((R/"builds/e-pl1-18-six-films.json").read_text()); ops = base["ops"]
stock = [b.code for b in oe.unpack(stockf)[0]]; cur = [bytearray(b.code) for b in oe.unpack(make.apply(stockf, ops)[0])[0]]
P = lambda *v: struct.pack(f"<{len(v)}I", *v); H = lambda *v: struct.pack(f"<{len(v)}H", *v)
at = lambda a, n: bytes(cur[0][a-B0:a-B0+n]); u32 = lambda a: struct.unpack("<I", at(a, 4))[0]; u16 = lambda a: struct.unpack("<H", at(a, 2))[0]
spans = {k: bytearray(len(b)) for k, b in enumerate(stock)}                            # which bytes earlier ops already cover
for k, o in enumerate(ops):
    n = len(o["new"])//2; x = int(o["offset"], 16); spans[o["block"]][x:x+n] = b"\1"*n

def put(a, new, note, old=None, block=0):
    """one op; a = address in block 0, offset in the others. Changes an op of build 18 in place when the bytes lie inside it."""
    x = a-B0 if block == 0 else a; new = bytes(new); n = len(new); assert old is None or bytes(cur[block][x:x+n]) == bytes(old), (hex(a), note, bytes(cur[block][x:x+n]).hex())
    if any(spans[block][x:x+n]):
        for o in ops:
            y = int(o["offset"], 16)
            if o["block"] == block and y <= x and x+n <= y+len(o["new"])//2:
                b = bytearray.fromhex(o["new"]); b[x-y:x-y+n] = new; o["new"] = b.hex(); o["note"] += "; 3.6: "+note; break
        else: raise SystemExit(f"{a:#x} {note}: crosses an older op")
    else:
        e = stock[block][x:x+n]; spans[block][x:x+n] = b"\1"*n
        ops.append({"block": block, "offset": hex(x), **({"expect": e.hex()} if n <= 16 else {"expect_sha256": hashlib.sha256(e).hexdigest()}), "new": new.hex(), "note": note})
    cur[block][x:x+n] = new
FREE, FEND = 0x6F34E000, 0x6F368F00; free = FREE
def new(data, note):
    global free
    a = free; assert set(at(a, len(data)+16)) == {255} and a+len(data) <= FEND, note; put(a, data, "new data: "+note); free = (a+len(data)+3) & ~3; return a
put(B0+0x2156f8, b"\x2c\x36\0", "FIRMWARE screen: minor digit 6", b"\x2c\x35\0")

# (code, live view / movie code, name, short name for languages with little room, picture element, name elements, small icon idx, large icon id, text id, its twin, user)
NEW = [(71, 80, "EKTACHROME", "EKTA", 1396, 1500, 575, 407, 0x6F463852, 72), (72, 81, "GOLD 200", "G200", 1397, 1501, 576, 405, 0x6F463702, 74),
       (85, 87, "PROVIA 100", "PROV", 1399, 1502, 579, 406, 0x6F463792, 77), (92, 94, "PORTRA 800", "P800", 1401, 1494, 580, 403, 0x6F4637F2, 102)]
CODES = [n[0] for n in NEW]; TWINS = [n[1] for n in NEW]; NAME = {71: "EKTACHROME", 72: "GOLD 200", 85: "PROVIA 100", 92: "PORTRA 800", 80: "EKTACHROME live", 81: "GOLD 200 live", 87: "PROVIA 100 live", 94: "PORTRA 800 live"}

# ---- photo step, class, thumbnail and live view: as the other film looks (code 94 is outside the first, third, fourth and last table)
for c in sorted(CODES+TWINS):
    i = 4*(c-69); n = f"code {c} ({NAME[c]}): "
    if c != 94:
        put(0x6F5EFFF4+i, P(0x6F5A71FB), n+"photo step none -> grain", P(0x6F5A720E))
        put(0x6F5F0058+i, P(0x6F5A7A05), n+"photo class direct -> buffered", P(0x6F5A79FD))
        put(0x6F5DB068+i, P(0x6F56CAC3), n+"thumbnail group: as the buffered filters", P(0x6F56CADF))
        put(0x6F5DB004+i, P(0x6F56CD0D), n+"thumbnail group: as the buffered filters", P(0x6F56CD17))
    if c in (85, 87):
        put(0x6F5D88A0+i, P(0x6F55EA4F), n+"live view class -> plain path", P(0x6F55EA6A)); put(0x6F5D8968+i, P(0x6F55EB78), n+"no extra live view delay", P(0x6F55EB6D))
    put(0x6F5EF844+i, P(0x6F5A1C84), n+"shot settings: as KODA 64 (code 70)", P(0x6F5A1C00+{71: 0x86, 80: 0x86, 72: 0x8C, 81: 0x8C, 85: 0xB3, 87: 0xB3, 92: 0xE4, 94: 0xE4}[c]))
    put(0x6F31BD0C+i, P(0x6F1FD889), n+"edge tables of a normal picture (index 8)", P(0x6F1FD800+{71: 0x93, 80: 0x93, 72: 0x98, 81: 0x98, 85: 0xA7, 87: 0xA7, 92: 0xB1, 94: 0xB1}[c]))
# ---- special cases of these codes, taken out
nop, bra = b"\xcb\xcb", b"\xca"
for a, n in ((0x6F200424, 71), (0x6F200478, 72)): put(a, nop, f"base curve: no own set for code {n}", b"\xc8\x06")
for a, n in ((0x6F200428, 80), (0x6F20047C, 81)): put(a, bra, f"base curve: no own set for code {n}", b"\xc9")
put(0x6F1F5959, nop, "special case of code 85 off", b"\xc8\x0e"); put(0x6F1F5962, nop, "special case of code 87 off", b"\xc8\x05")
for a in (0x6F1FDABF, 0x6F1FF005, 0x6F1FF2E3, 0x6F2001C8): put(a, nop, "special case of code 85 off", b"\xc8\x06"); put(a+4, bra, "special case of code 87 off", b"\xc9")
for a, o in ((0x6F561F16, 0x37), (0x6F561F1C, 0x31), (0x6F5AC813, 0x2A), (0x6F5AC817, 0x26)): put(a, nop, "special case of codes 85 / 87 off", bytes([0xC8, o]))
# ---- film data
def film(f):
    with zipfile.ZipFile(R/f"research/films/{f}.npz") as z: g, s = L.npy(z, "G.npy"), L.npy(z, "sat.npy")[0]
    v = L.curve(g); top = v[255]; v = [min(1023, round(x+max(0, 985-top)*(i/255)**4)) for i, x in enumerate(v)]; assert all(a <= b for a, b in zip(v, v[1:])); return v, L.saturation(s, False)
E_, G_, V_, O_ = (film(f) for f in ("ektachrome-n2", "gold200-n2", "provia100f-n2", "portra800push1-n2"))
GE, GG = (249, 265), (266, 235)                                                        # red, blue of 256
for (v, s), off, n in ((E_, 0x1956C4, "EKTACHROME"), (G_, 0x1958C4, "GOLD 200"), (V_, 0x1960C4, "PROVIA 100"), (O_, 0x1964C4, "PORTRA 800")): put(B0+off, struct.pack("<256H", *v), n+" tone curve"); print(n, v[::32]+[v[255]], "saturation", s, "of 128")
for s, h, x, n in ((0x6F31B810, 0x6F31B81C, E_, "EKTACHROME"), (0x6F31B828, 0x6F31B834, G_, "GOLD 200"), (0x6F31B870, 0x6F31B87C, V_, "PROVIA 100")):
    put(s, struct.pack("<6h", *[x[1]]*6), n+" saturation"); put(h, bytes(12), n+" hue: none")
sat, hue = new(struct.pack("<6h", *[O_[1]]*6), "PORTRA 800 saturation"), new(bytes(12), "PORTRA 800 hue: none")
for t, r in ((0x6F36A660, sat), (0x6F36A748, hue)):
    for row in (0, 96): put(t+row+4*14, P(r), "colour slot 14 (empty in stock): PORTRA 800", P(0))
stub = new(b"\x80\x0e\xdc"+struct.pack("<i", 0x6F1FD844-(free+2)), "colour slot 14 for codes 92 / 94: mov 14,d0; jmp 0x6F1FD844")
for slot, c in ((8, 92), (10, 94)): put(0x6F31BC0C+8*slot, P(c-20, stub), f"code {c}: colour slot 14 instead of CINE 800's 23", P(c-20, 0x6F1FD83F))
put(0x6F31B45C, H(*GE), "EKTACHROME red / blue gains"); put(0x6F31B460, H(*GG), "GOLD 200 red / blue gains (SUPERIA had 256, 256 = none)", H(256, 256))
put(0x6F207DCB, b"\xa0\x48", "red / blue gains: code 73 -> 72", b"\xa0\x49"); put(0x6F207DCF, b"\xa0\x51", "red / blue gains: code 82 -> 81", b"\xa0\x52")
# ---- drive rules: the two rules of code 69 again for each new code
RUL, OWN = u32(0x6F4CF41C), 0x6F4CF41C; n = u32(OWN+4); assert n == 54; rules = [struct.unpack("<4I", at(RUL+16*k, 16)) for k in range(n)]; conds = b""; extra = []
for r in rules:
    c = at(r[0], 8*r[1])
    if c[8:12] == H(35, 69): extra += [(c[:8]+H(35, k)+c[12:], r) for k in CODES]
assert len(extra) == 8; ca = new(b"".join(c for c, _ in extra), "drive rules: conditions for the new codes"); k = 0
for c, r in extra: rules.append((ca+k,)+r[1:]); k += len(c)
put(OWN, P(new(b"".join(P(*r) for r in rules), "drive rules, 62"), len(rules)), "drive setting -> rule list with 62 rules")
# ---- menu
ten = [70, 69, 74, 73, 86, 91]+CODES
assert at(0x6F4E1A20, 6) == bytes(ten[:6]) and u32(0x6F4E7678) == 0x6F4E1A20 and u16(0x6F4E7680) == 6
put(0x6F4E7678, P(new(bytes(ten), "art filters in the menu")), "setting 416: list of ten"); put(0x6F4E7680, H(10), "setting 416: ten values", H(6))
def extend(recs, vals, note):
    """value -> element list of the drawing records recs: a longer copy"""
    r = struct.unpack("<8HII", at(recs[0], 24)); f = 5 if r[1] == 88 else 7; n = r[f]; a = new(at(r[9], 4*n)+b"".join(H(*v) for v in vals), note)
    for x in recs: q = struct.unpack("<8HII", at(x, 24)); assert q[f] == n and q[9] == r[9]; put(x+2*f, H(n+len(vals)), note+": count"); put(x+20, P(a), note+": list")
SMALL, LARGE, TEXT = [(n[0], n[4]) for n in NEW], [(n[0], n[5]) for n in NEW], [(n[0], n[6]) for n in NEW]; BACK = [(c, 1026) for c in CODES]
for x in (0x6F445994, 0x6F445A88, 0x6F445B34): extend([x], LARGE, "mode icon")
extend([0x6F445E94], [(c, 3562) for c in CODES], "mode line"); extend([0x6F4484CC], [(c, 3562) for c in TWINS], "mode line, live")
extend([0x6F48571C, 0x6F485764], BACK, "live control icons, back"); extend([0x6F485734, 0x6F48577C], SMALL, "live control icons"); extend([0x6F48BE5C], TEXT, "live control names")
extend([0x6F49D0E8], BACK, "mode icon on the page, back"); extend([0x6F49D100], SMALL, "mode icon on the page"); extend([0x6F49E3E4], SMALL, "mode icon")
for t in (0x6F450960, 0x6F4509F4):
    v = [struct.unpack("<2H", at(t+4*k, 4)) for k in range(37)]
    for c, i in LARGE:
        k = [x[0] for x in v].index(c)
        if v[k][1] != i: put(t+4*k+2, H(i), f"mode icon of code {c}", H(v[k][1]))
ELEM = 0x6F4A0468; el = lambda e: u32(ELEM+4*e)
for e, i in ((5151, 1500), (5152, 1501), (5156, 1502)): put(el(e)+12, H(i), f"element {e}: icon ART{i-1493}", H(i-4 if e != 5156 else 1501))
QUAD = 0x6F4A7C22; quads = {q[0]: q for q in (struct.unpack("<4H", at(QUAD+8*k, 8)) for k in range(56))}
for c, t, nm, sh, small, large, tx, twin, user, pic in NEW:
    for q in (quads[c], quads.get(t)):
        if not q: continue
        a = el(q[1])+24; r = struct.unpack("<8H", at(a, 16)); assert r[:2] == (8, 93) and r[6] in (807, 1442, 1443); put(a+12, H(small), f"menu icon of code {q[0]} ({nm})")
        a = el(q[3])
        if u16(a) == 3: put(a+2, H(tx), f"menu name of code {q[0]}: blank -> {nm}", H(807))
    e = {71: 4922, 72: 4923, 85: 4927, 92: 4929}[c]; assert (c, e) in [struct.unpack("<2H", at(0x6F497024+4*k, 4)) for k in range(12)]
    put(el(e)+2, H(tx), f"live view name of code {c}: blank -> {nm}", H(807)); assert u16(user-2) == 3; put(user, H(twin), f"help text {tx} -> its twin {twin}", H(tx))
C1 = cur[1]
for h, lo, hi in M.languages():
    lang = stock[1][h+4:h+7].decode(); en = M.entry(h, 113); font = bytes(C1[en+4:en+16])
    for c, t, nm, sh, small, large, tx, twin, user, pic in NEW:
        s, e = M.record(h, tx); enc = lambda t: H(len(t), 1)+t.encode("utf-16-le")+H(0); b = enc(nm) if len(enc(nm)) <= e-s else enc(sh); assert lo < s and e <= hi and len(b) <= e-s, (lang, tx)
        put(s, b, f"{lang} text {tx} -> {nm}", block=1)
        if bytes(C1[M.entry(h, tx)+4:M.entry(h, tx)+16]) != font: put(M.entry(h, tx)+4, font, f"{lang} text {tx}: font as the other names", block=1)
        if lang == "ENU": assert b == enc(nm)
# ---- small icons ART7 to ART10: letters and digits of the large ones on the plate of the small ones
K, TAB = 0xAFC84320, 0x2A2E8; b32 = lambda o: struct.unpack_from("<I", C1, o)[0]
def icon(i):
    r = b32(TAB+4*i)-K; w, h = struct.unpack_from("<2H", C1, r); p = b32(r+4)-K; assert b32(r+8) == 0 and C1[p+3] == 1; px, q = [], p+4
    while len(px) < w*h:
        for v in (C1[q] & 15, C1[q] >> 4): px += [v >> 2]*((v & 3)+1)
        q += 1
    return w, h, [px[y*w:y*w+w] for y in range(h)], p, q-p, r
def pack(rows):
    w, h, n = len(rows[0]), len(rows), []
    for r in rows:
        i = 0
        while i < w:
            k = 1
            while k < 4 and i+k < w and r[i+k] == r[i]: k += 1
            n.append(r[i] << 2 | k-1); i += k
    n += [0]*(len(n) & 1); return ((w-1) << 12 | h-1).to_bytes(3, "little")+b"\1"+bytes(n[i] | n[i+1] << 4 for i in range(0, len(n), 2))
for c, t, nm, sh, small, large, *_ in NEW:
    for hd, (dy, dx, m) in enumerate(((2, 2, 1), (5, 2, 2))):
        w, h, plate, *_ = icon(1264+hd); big = icon(2*(large-808)+hd)[2]; g = [list(r) for r in plate]
        for y in range(m, h-m):
            for x in range(m, w-m): g[y][x] = big[y+dy][x+dx] if x < w-m-1 else 3
        for y in range(m): g[h-1-y] = list(g[y])
        W, H_, _, p, size, r = icon(2*(small-808)+hd); d = pack(g); assert len(d) <= size, (small, hd, len(d), size)
        put(r, H(w, h), f"icon {small}{' HD' if hd else ''}: size", block=1); put(p, d, f"icon {small}{' HD' if hd else ''}: small ART{ten.index(c)+1}", block=1); assert icon(2*(small-808)+hd)[2] == g
# ---- pictures, block 3
o18 = lambda off: struct.unpack("<256H", at(B0+off, 512)); s = lambda x: 1+x/128
looks = {"KODA 64": (o18(0x1954C4), 1.08, 1, 1, 0), "PORTRA 400": (o18(0x1952C4), 1.23, 1, 1, 0), "TRI-X 400": (o18(0x195CC4), 0, 1, 1, 1), "SUPERIA": (o18(0x195AC4), 1.13, 1, 1, 0),
         "VELVIA": (o18(0x195EC4), 1.375, 1, 1, 0), "CINE 800": (o18(0x1962C4), 1.3, 232/256, 284/256, 0), "EKTACHROME": (E_[0], s(E_[1]), GE[0]/256, GE[1]/256, 0),
         "GOLD 200": (G_[0], s(G_[1]), GG[0]/256, GG[1]/256, 0), "PROVIA 100": (V_[0], s(V_[1]), 1, 1, 0), "PORTRA 800": (O_[0], s(O_[1]), 1, 1, 0)}   # KODA 64 to CINE 800: as seen on the camera, rounded
(R/"research/artwork/looks.json").write_text(json.dumps({k: [list(v[0]), *map(float, v[1:4]), v[4]] for k, v in looks.items()})+"\n")      # for tools/public_pictures.py
PIC = {"KODA 64": 73, "PORTRA 400": 70, "TRI-X 400": 75, "SUPERIA": 71, "VELVIA": 76, "CINE 800": 78, **{n[2]: n[9] for n in NEW}}
T3 = lambda i: struct.unpack_from("<2I", stock[3], 8*i); lo = T3(70)[1]; end = sum(T3(78)); assert all(sum(T3(i)) == T3(i+1)[1] for i in range(70, 78)) and T3(102) == (0, 0)
OUT = R/"research/artwork"
if "draw" in sys.argv[1:] or not all((OUT/f"{n}.jpg").exists() for n in PIC):
    for n, (j, q) in artwork.make(stock[3], looks, (end-lo)//10).items(): (OUT/f"{n}.jpg").write_bytes(j); print("drawn", n, len(j), "bytes, quality", q)
a = lo; blob = b""
for n, i in PIC.items(): j = (OUT/f"{n}.jpg").read_bytes(); put(8*i, P(len(j), a), f"picture {i}: {n}", block=3); blob += j; a += len(j)
assert a <= end; put(lo-artwork.BASE, blob, "ten new pictures in the place of the nine stock ones (tools/artwork.py)", block=3)
m = [struct.unpack("<2I", at(0x6F508D14+8*k, 8)) for k in range(20)]; assert m[18] == (92, 0); put(0x6F508D14+8*18+4, P(102), "picture of code 92: number 102", P(0))
have = dict(m) | {92: 102}; name = dict(zip(ten, ("KODA 64", "PORTRA 400", "TRI-X 400", "SUPERIA", "VELVIA", "CINE 800", "EKTACHROME", "GOLD 200", "PROVIA 100", "PORTRA 800"))); assert all(have[c] == PIC[name[c]] for c in ten)

base.update(name="e-pl1-19-ten-films", description="Build 18 with ten art filters instead of six (new: EKTACHROME, GOLD 200, PROVIA 100, PORTRA 800) and new artwork on the filter pages. BODY 3.6. UNTESTED.")
(R/"builds/e-pl1-19-ten-films.json").write_text(json.dumps(base, indent=1)+"\n"); print("free flash used to", hex(free), ";", len(ops), "ops")
