"""Write builds/e-pl1-5-color.json: Portra 400 (with the stock grain step, in colour), Superia 400, Kodachrome 64, Tri-X.
Film data: EPM2Mod fits made from spektrafilm, CC BY-SA 4.0. Uses the tone curve (mean of 3, highlights lifted so white
reaches 985/1023) and overall saturation only."""
import importlib.util, json, struct, sys, zipfile
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sp = importlib.util.spec_from_file_location("luts", R/"research/films/epm2mod_luts.py"); L = importlib.util.module_from_spec(sp); sp.loader.exec_module(L)
sys.path.insert(0, str(R/"tools")); import oe
stock = oe.unpack((R/"firmware/OLY_E_074_1302_0000_0000.BIN").read_bytes())[0][0].code
base = json.loads((R/"builds/e-pl1-3-smooth-cine.json").read_text())["ops"]
def film(f):
    with zipfile.ZipFile(R/"research/films"/f) as z: g, s = L.npy(z,"G.npy"), L.npy(z,"sat.npy")[0]
    c = L.curve(g); top = c[255]
    c = [min(1023, round(v + max(0, 985-top)*(i/255)**4)) for i, v in enumerate(c)]  # lift highlights: white reaches 985
    return struct.pack("<256H",*c), struct.pack("<6h",*[L.saturation(s,False)]*6), c, s
P, S, K = (film(f) for f in ("portra-n2.npz","superia400-n2.npz","kodachrome64-n2.npz"))
for n, x in (("portra",P),("superia",S),("kodachrome",K)): print(n, "curve", x[2][::32]+[x[2][255]], "sat", round(x[3],3), struct.unpack("<6h",x[1])[0])
zero = bytes(12)
NEW = {0x1952c4:P[0], 0x19a3c0:P[1], 0x19a3cc:zero,                      # SOFT FOCUS slot
       0x1954c4:K[0], 0x19a3d8:K[1], 0x19a3e4:zero, 0x19a16e:struct.pack("<9h",256,0,0,0,256,0,0,0,256),   # POP ART slot
       0x195ac4:S[0], 0x19a420:S[1], 0x19a42c:zero, 0x19a040:struct.pack("<2H",256,256), 0x18928c:struct.pack("<64H",*[1024]*64)}  # PIN HOLE slot
DROP = {0x3e0ef1,0x3e0ef7,0x426a45,0x426a4b}   # glow weights: the glow step is no longer used
NAMES = {0x2da0f4:("SOFT FOCUS","PORTRA 400"),0x2da10e:("PIN HOLE","SUPERIA"),0x2da124:("POP ART","KODA 64")}
ops, used = [], set()
for o in base:
    off = int(o["offset"],16)
    if o["block"] == 0 and off in DROP: continue
    if o["block"] == 0 and off == 0x2156f8: o = {**o,"new":"2c3200","note":"FIRMWARE screen: minor digit 2"}
    if o["block"] == 0 and off in NEW:
        assert len(NEW[off])*2 == len(o["new"]), hex(off); used.add(off)
        o = {k:v for k,v in o.items() if k != "note"} | {"new":NEW[off].hex(),"note":"film data (see tools/films.py)"}
        if stock[off:off+len(NEW[off])] == NEW[off]: print("same as stock", hex(off))
    if o["block"] == 1 and off in NAMES:
        a, b = NAMES[off]; enc = lambda s: bytes([len(s),0,1,0])+s.encode("utf-16-le")+b"\0\0"
        assert len(b) <= len(a); o = {**o,"new":enc(b).ljust(len(enc(a)),b"\0").hex(),"note":f"English menu text {a} -> {b}"}
    ops.append(o)
assert used == set(NEW), set(NEW)-used
ops.append({"block":0,"offset":hex(0x6F5EFFF4-0x6F181420),"expect":"ed715a6f","new":"fb715a6f","note":"photo class of art code 69 (SOFT FOCUS): glow step -> grain step 0x6F5A71FB. Colour is kept: the mono flag is set for 74/83 only"})
for c in (69,78): ops.append({"block":0,"offset":hex(0x457480+4*(c-69)),"expect":"8cea556f","new":"4fea556f","note":f"live view class of art code {c} (SOFT FOCUS) -> plain path, no blur"})
(R/"builds/e-pl1-5-color.json").write_text(json.dumps({"name":"e-pl1-5-color","description":"PORTRA 400 with grain in colour (experiment), SUPERIA, KODA 64, TRI-X: BODY 2.2. UNTESTED.","stock":"OLY_E_074_1302_0000_0000.BIN","stock_sha256":"a76e05f50a83f7ac33ca1dfd43b9b2b67d2fa2b2067bb6e1551d7175a9d5e188","ops":ops},indent=1)+"\n")

# ---- build 6: same looks, colour kept through the grain step (tools/grain_color.s) ----
B0 = 0x6F181420; STUB = 0x6F5A7D19; SITE = 0x6F5A848A; BACK = 0x6F5A8493
code = bytearray.fromhex("f8224c fa603471 98 a04a c800 a053 c800 00 4240 ca00 8001 4240 8002 f89344 cc0000")
code[0x0b] = 0x15-0x0a; code[0x0f] = 0x15-0x0e; code[0x14] = 0x1b-0x13
code[0x1f:0x21] = struct.pack("<h", BACK-(STUB+0x1e))
hook = b"\xcc" + struct.pack("<h", STUB-SITE) + b"\xcb"*6
at = lambda a, n: stock[a-B0:a-B0+n].hex()
assert at(SITE, 9) == "8001424080" + "02f89344"
ops6 = [({**o, "new":"2c3300","note":"FIRMWARE screen: minor digit 3"} if o["block"] == 0 and int(o["offset"],16) == 0x2156f8 else o) for o in ops]
ops6 += [
 {"block":0,"offset":hex(0x6F5F0018-B0),"expect":"ed715a6f","new":"fb715a6f","note":"photo class of code 78 (SOFT FOCUS twin): grain step too, so the stock glow handler 0x6F5A7D19 is unreachable"},
 {"block":0,"offset":hex(STUB-B0),"expect":at(STUB, len(code)),"new":code.hex(),"note":"tools/grain_color.s, placed in the unreachable glow handler"},
 {"block":0,"offset":hex(SITE-B0),"expect":at(SITE, 9),"new":hook.hex(),"note":"grain step, last copy: mono flag and Grainy curve only for codes 74/83"}]
(R/"builds/e-pl1-6-color-grain.json").write_text(json.dumps({"name":"e-pl1-6-color-grain","description":"Build 5 with PORTRA 400 kept in colour through the grain step: BODY 2.3. UNTESTED.","stock":"OLY_E_074_1302_0000_0000.BIN","stock_sha256":"a76e05f50a83f7ac33ca1dfd43b9b2b67d2fa2b2067bb6e1551d7175a9d5e188","ops":ops6},indent=1)+"\n")

# ---- build 7: grain on all four looks, NOISE FILTER as grain switch, single shots only with KODA 64 ----
u32 = lambda a: struct.unpack_from("<I", stock, a-B0)[0]
STUB2 = STUB + 0x30; SITE2 = 0x6F5A8445; BLEND = 0x6F5A844E; SKIP = 0x6F5A8499
g = bytearray.fromhex("2c0001 f8931e f8264c fa453c71 11 a5fe c800 a5ff c800 fa653471 00 a54a c800 a553 c800 08 cc0000 2c8000 f89320 cc0000")
for i, t in ((0x10,0x2a),(0x14,0x27),(0x1d,0x2a),(0x21,0x2a)): assert g[i] == 0xc8; g[i+1] = t-i
for i, t in ((0x24,SKIP),(0x2d,BLEND)): assert g[i] == 0xcc; g[i+1:i+3] = struct.pack("<h", t-(STUB2+i))
assert STUB2 >= STUB+len(code) and STUB2+len(g) <= 0x6F5A7E8F
ops7 = [({**o, "new":"2c3400","note":"FIRMWARE screen: minor digit 4"} if o["block"] == 0 and int(o["offset"],16) == 0x2156f8 else o) for o in ops6]
def put(a, new, note, old=None):
    if old is not None: assert at(a, len(old)) == old.hex(), hex(a)
    ops7.append({"block":0,"offset":hex(a-B0),"expect":at(a,len(new)),"new":bytes(new).hex(),"note":note})
put(STUB2, g, "tools/grain_switch.s, in the unreachable glow handler")
put(SITE2, b"\xcc"+struct.pack("<h", STUB2-SITE2)+b"\xcb"*6, "grain step, blend weights: grain amount from NOISE FILTER", bytes.fromhex("2c0001f8931ef89320"))
w = lambda v: struct.pack("<I", v)
for tab, codes, old, new, note in (
  (0x6F5EFFF4, (73,82), 0x6F5A71F4, 0x6F5A71FB, "photo step: vignette -> grain"),
  (0x6F5EFFF4, (70,),   0x6F5A720E, 0x6F5A71FB, "photo step: none -> grain"),
  (0x6F5F0058, (73,82), 0x6F5A7A01, 0x6F5A7A05, "photo class 2 -> 3: work at full 4032x3024 like the grain step"),
  (0x6F5F0058, (70,),   0x6F5A79FD, 0x6F5A7A05, "photo class 1 (direct) -> 3 (buffered)"),
  (0x6F5DB068, (70,),   0x6F56CADF, 0x6F56CAC3, "thumbnail group: as the buffered filters"),
  (0x6F5DB004, (70,),   0x6F56CD17, 0x6F56CD0D, "thumbnail group: as the buffered filters")):
    for c_ in codes: put(tab+4*(c_-69), w(new), f"code {c_}: {note}", w(old))
# Drive rules (sequential -> single): stock list has 52 rules, none for code 70. New list in free space = stock + copies of the two code-69 rules for 70.
RULES, OWNER, NEWR = 0x6F4C96E8, 0x6F4CF41C, 0x6F345000
rules = [struct.unpack_from("<4I", stock, RULES-B0+16*k) for k in range(52)]; assert u32(OWNER) == RULES and u32(OWNER+4) == 52
nr, conds = [], b""
for r in rules:
    nr.append(r); cond = bytes.fromhex(at(r[0], 8*r[1]))
    if cond[8:12] == struct.pack("<2H", 35, 69):
        nr.append((NEWR+54*16+len(conds),)+r[1:]); conds += cond[:8]+struct.pack("<2H", 35, 70)+cond[12:]
assert len(nr) == 54 and len(conds) == 64
blob = b"".join(struct.pack("<4I", *r) for r in nr)+conds
assert set(stock[NEWR-B0-64:NEWR-B0+len(blob)+64]) == {255}
put(NEWR, blob, "drive rules: stock list + sequential blocked for code 70 (POP ART slot)")
put(OWNER, struct.pack("<2I", NEWR, 54), "drive setting -> new rule list, 54 rules")
(R/"builds/e-pl1-7-grain-switch.json").write_text(json.dumps({"name":"e-pl1-7-grain-switch","description":"PORTRA 400, SUPERIA, KODA 64 and TRI-X with grain; NOISE FILTER OFF = full grain, LOW = half, STANDARD/HIGH = none. BODY 2.4. UNTESTED.","stock":"OLY_E_074_1302_0000_0000.BIN","stock_sha256":"a76e05f50a83f7ac33ca1dfd43b9b2b67d2fa2b2067bb6e1551d7175a9d5e188","ops":ops7},indent=1)+"\n")

# ---- build 8: grain switch moved to NOISE REDUCT. (tools/grain_switch_nr.s); ART mode locks NOISE FILTER ----
g8 = bytearray.fromhex("2c0001 f8931e fccc41840000 9000 04 dd00000000c00c f1e8 a000 c800 f8264c fa653471 00 a54a c800 a553 c800 08 cc0000 2c0001 f89320 cc0000")
for i, t in ((0x1a,0x30),(0x26,0x33),(0x2a,0x33)): assert g8[i] == 0xc8; g8[i+1] = t-i
for i, t in ((0x2d,SKIP),(0x36,BLEND)): assert g8[i] == 0xcc; g8[i+1:i+3] = struct.pack("<h", t-(STUB2+i))
assert g8[0x0f] == 0xdd; g8[0x10:0x14] = struct.pack("<i", 0x6F1C0C89-(STUB2+0x0f))
assert len(g8) == 0x39 and STUB2+len(g8) <= 0x6F5A7E8F
ops8 = []
for o in ops7:
    a = int(o["offset"],16)+B0
    if o["block"] == 0 and a == 0x2156f8+B0: o = {**o, "new":"2c3500","note":"FIRMWARE screen: minor digit 5"}
    if o["block"] == 0 and a == STUB2: o = {"block":0,"offset":o["offset"],"expect":at(STUB2,len(g8)),"new":bytes(g8).hex(),"note":"tools/grain_switch_nr.s, in the unreachable glow handler"}
    if o["block"] == 0 and a == SITE2: o = {**o, "note":"grain step, blend weights: grain on/off from NOISE REDUCT."}
    ops8.append(o)
(R/"builds/e-pl1-8-grain-nr.json").write_text(json.dumps({"name":"e-pl1-8-grain-nr","description":"Build 7 with the grain switch on NOISE REDUCT.: OFF = grain, ON / AUTO = none. BODY 2.5. UNTESTED.","stock":"OLY_E_074_1302_0000_0000.BIN","stock_sha256":"a76e05f50a83f7ac33ca1dfd43b9b2b67d2fa2b2067bb6e1551d7175a9d5e188","ops":ops8},indent=1)+"\n")

# ---- build 9: same brightness with and without grain (tools/grain_curve.s), KODA 64 colour x 0.8 ----
import math
def unlift(y, s=24):   # measured on 4 photo pairs: the stock grain texture adds about 24 of 255
    s = s if y <= 215 else s*(255-y)/40
    return 4*math.log1p(math.exp((y-s)/4)) if y < 80 else y-s   # soft toe instead of a hard clip to black
lift = [min(255.0, unlift(i)) for i in range(256)]
trix = struct.unpack("<256H", bytes.fromhex(next(o["new"] for o in ops8 if o["block"] == 0 and int(o["offset"],16) == 0x195cc4)))
def look(t, x): i = min(int(x), 254); return t[i]+(t[i+1]-t[i])*(x-i)
C_COL = [min(1023, round(v*1023/255)) for v in lift]; C_TRI = [min(1023, round(look(trix, v))) for v in lift]
for c_ in (C_COL, C_TRI): assert all(a <= b for a, b in zip(c_, c_[1:])) and 0 <= c_[0] and c_[-1] <= 1023
CUR = 0x6F345400; assert NEWR+len(blob) <= CUR and set(stock[CUR-B0:CUR-B0+1024+64]) == {255}
STUB3 = STUB2+0x40; SITE3 = 0x6F1FF49F; BACK3 = 0x6F1FF4AD
h = bytearray.fromhex("f005 fa613471 a04a c800 a053 c800 fccc0054346f dc00000000 fccc41840000 9000 04 dd00000000c00c a000 c800 fccce470316f dc00000000 fccc0056346f dc00000000")
for i, t in ((0x08,0x19),(0x0c,0x19),(0x2b,0x38)): assert h[i] == 0xc8; h[i+1] = t-i
for i, op, t in ((0x14,0xdc,BACK3),(0x33,0xdc,BACK3),(0x3e,0xdc,BACK3),(0x22,0xdd,0x6F1C0C89)): assert h[i] == op; h[i+1:i+5] = struct.pack("<i", t-(STUB3+i))
assert len(h) == 0x43 and STUB2+len(g8) <= STUB3 and STUB3+len(h) <= 0x6F5A7E8F
code9 = bytearray(code); assert code9[0x13] == 0xca and code9[0x19:0x1b] == b"\x80\x02"; code9[0x14] = 0x19-0x13   # colour looks: mono 0, but curve option 2 as well
k = 0.8; lum = (0.299, 0.587, 0.114); M = [[round(256*((1-k)*lum[j]+(k if i == j else 0))) for j in range(3)] for i in range(3)]
for i in range(3): M[i][i] += 256-sum(M[i])   # greys stay grey
print("koda matrix", M)
ops7 = []   # put() appends here
for o in ops8:
    a = int(o["offset"],16)
    if o["block"] == 0 and a == 0x2156f8: o = {**o, "new":"2c3600","note":"FIRMWARE screen: minor digit 6"}
    if o["block"] == 0 and a == 0x19a16e: o = {**o, "new":struct.pack("<9h", *sum(M, [])).hex(),"note":"KODA 64: colour x 0.8 (this slot measured about 1.35 x PORTRA)"}
    if o["block"] == 0 and a+B0 == STUB: o = {**o, "new":bytes(code9).hex(),"note":"tools/grain_color.s, colour looks now also ask for the final curve"}
    ops7.append(o)
put(CUR, struct.pack("<256H", *C_COL), "final curve, colour looks with grain: removes the light the grain adds")
put(CUR+512, struct.pack("<256H", *C_TRI), "final curve, TRI-X with grain: the same, then the TRI-X curve")
put(STUB3, h, "tools/grain_curve.s, in the unreachable glow handler")
put(SITE3, b"\xdc"+struct.pack("<i", STUB3-SITE3)+b"\xcb", "job builder: pick the final curve", bytes.fromhex("fccce470316f"))
(R/"builds/e-pl1-9-balanced.json").write_text(json.dumps({"name":"e-pl1-9-balanced","description":"Build 8 with the brightness added by the grain removed, and calmer KODA 64 colour. BODY 2.6. UNTESTED.","stock":"OLY_E_074_1302_0000_0000.BIN","stock_sha256":"a76e05f50a83f7ac33ca1dfd43b9b2b67d2fa2b2067bb6e1551d7175a9d5e188","ops":ops7},indent=1)+"\n")

# ---- build 10: grain at 60 %, brightness correction scaled with it ----
GW = 154; S10 = 24*GW/256
def unlift10(y):   # full correction up to 235 (was 215): build 9 left bright areas a little too light
    s = S10 if y <= 235 else S10*(255-y)/20
    return 4*math.log1p(math.exp((y-s)/4)) if y < 80 else y-s
lift10 = [min(255.0, unlift10(i)) for i in range(256)]
D_COL = [min(1023, round(v*1023/255)) for v in lift10]; D_TRI = [min(1023, round(look(trix, v))) for v in lift10]
for c_ in (D_COL, D_TRI): assert all(a <= b for a, b in zip(c_, c_[1:])) and 0 <= c_[0] and c_[-1] <= 1023
g10 = bytearray(g8); hit = [i for i in range(len(g10)-2) if g10[i:i+3] == b"\x2c\x00\x01"]; assert len(hit) == 2, hit   # image weight, grain weight
g10[hit[1]+1:hit[1]+3] = struct.pack("<H", GW)
new10 = {0x2156f8:"2c3700", STUB2-B0:bytes(g10).hex(), CUR-B0:struct.pack("<256H", *D_COL).hex(), CUR+512-B0:struct.pack("<256H", *D_TRI).hex()}
ops10 = [({**o, "new":new10.pop(int(o["offset"],16))} if o["block"] == 0 and int(o["offset"],16) in new10 else o) for o in ops7]; assert not new10
for o in ops10:
    if int(o["offset"],16) == 0x2156f8 and o["block"] == 0: o["note"] = "FIRMWARE screen: minor digit 7"
(R/"builds/e-pl1-10-grain60.json").write_text(json.dumps({"name":"e-pl1-10-grain60","description":"Build 9 with grain at 60 % and the brightness correction scaled to match. BODY 2.7. UNTESTED.","stock":"OLY_E_074_1302_0000_0000.BIN","stock_sha256":"a76e05f50a83f7ac33ca1dfd43b9b2b67d2fa2b2067bb6e1551d7175a9d5e188","ops":ops10},indent=1)+"\n")
