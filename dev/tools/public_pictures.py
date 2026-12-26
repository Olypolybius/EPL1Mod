"""Builds 22 and 23: builds 20 and 21 with public domain photos on the ten filter pages, instead of the camera's own sample pictures. BODY 3.8 and 4.8.
Only the pictures in block 3 and the last version digit change. Photos: research/artwork/public (SOURCES.txt there says where each one comes from and its license).
The page style (card, strip of film, prints) and the film looks are those of tools/artwork.py; looks.json is written by tools/ten_films.py.
Run:  python3 -I tools/public_pictures.py  then make.py on both builds  then  python3 -I tools/public_pictures.py check"""
import hashlib, json, struct, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R/"tools")); import oe
SRC, OUT, BASE = R/"research/artwork/public", R/"research/artwork/public-pages", 0x40580020
PIC = {"KODA 64": 73, "PORTRA 400": 70, "TRI-X 400": 75, "SUPERIA": 71, "VELVIA": 76, "CINE 800": 78}      # picture numbers as in tools/ten_films.py; the four new ones are read from build 19
# scene, centre x, centre y, width, height, degrees; the last print is on top. Card and strip colours as in tools/artwork.py
PRINTS = {
 "KODA 64":    [("parrot", 180, 180, 288, 214, 7), ("truck", 440, 300, 316, 236, -5)],
 "PORTRA 400": [("flowers", 160, 185, 216, 270, 6), ("pancakes", 475, 170, 250, 200, -6), ("cactus", 325, 340, 270, 196, 3)],
 "TRI-X 400":  [("bridge", 205, 165, 312, 204, 6), ("cat", 430, 305, 300, 226, -5)],
 "SUPERIA":    [("waterfall", 175, 170, 276, 208, 7), ("horses", 460, 180, 276, 204, -6), ("cabbage", 325, 342, 252, 190, 2)],
 "VELVIA":     [("canyon", 195, 175, 300, 214, 6), ("canoe", 430, 305, 320, 240, -5)],
 "CINE 800":   [("candles", 470, 165, 256, 186, -7), ("night", 250, 280, 380, 264, 3)],
 "EKTACHROME": [("fjord", 200, 160, 296, 208, 6), ("blossom", 470, 190, 262, 200, -6), ("turtle", 320, 340, 262, 194, -2)],
 "GOLD 200":   [("maple", 180, 170, 284, 206, 7), ("balloon", 465, 175, 262, 202, -6), ("pumpkin", 320, 340, 262, 194, 2)],
 "PROVIA 100": [("mountains", 200, 170, 308, 220, 6), ("pier", 450, 185, 282, 206, -5), ("leaves", 325, 345, 270, 188, 2)],
 "PORTRA 800": [("campfire", 185, 170, 286, 212, 7), ("ornament", 465, 180, 258, 200, -5), ("sleeper", 325, 338, 276, 200, 2)],
}
CROP = {"flowers": (.36, 0, 1, 1), "pancakes": (0, .42, 1, 1), "night": (0, 0, 1, .82)}      # part of the photo to use: left, top, right, bottom
load = lambda p: oe.unpack((R/p).read_bytes()); card = lambda n: load(f"card/{n}/DCOLYMP/E0749999.BIN")
def main():
    import artwork
    from PIL import Image
    cut = lambda n, im: im.crop(tuple(round(v*im.size[i%2]) for i, v in enumerate(CROP[n]))) if n in CROP else im
    looks = json.loads((R/"research/artwork/looks.json").read_text()); looks = {k: (v[0], v[1], v[2], v[3], v[4]) for k, v in looks.items()}
    artwork.PAGES = {k: artwork.PAGES[k][:2]+(PRINTS[k],) for k in artwork.PAGES}; artwork.scenes = lambda b3: {f.stem: cut(f.stem, Image.open(f).convert("RGB")) for f in SRC.glob("*.jpg")}
    stock = load("firmware/OLY_E_074_1302_0000_0000.BIN")[0][3].code; T = lambda i: struct.unpack_from("<2I", stock, 8*i); lo, end = T(70)[1], sum(T(78))
    pages = artwork.make(None, looks, (end-lo)//10); OUT.mkdir(exist_ok=True)
    for n, (j, q) in pages.items(): (OUT/f"{n}.jpg").write_bytes(j); print(n, len(j), "bytes, quality", q)
    for src, dst, major in (("e-pl1-20-buttons", "e-pl1-22-public-pictures", 3), ("e-pl1-21-buttons-ibis", "e-pl1-23-public-pictures-ibis", 4)):
        s = json.loads((R/f"builds/{src}.json").read_text()); a, blob, seen = lo, b"", 0
        num = {o["note"].split(": ")[1]: int(o["note"].split()[1][:-1]) for o in s["ops"] if o["block"] == 3 and o["note"].startswith("picture ")}; assert num.keys() == pages.keys() and all(num[k] == v for k, v in PIC.items())
        new = {}
        for n, i in num.items(): j = pages[n][0]; new[8*i] = struct.pack("<2I", len(j), a); blob += j; a += len(j)
        assert a <= end
        for o in s["ops"]:
            off = int(o["offset"], 16)
            if o["block"] == 3 and off in new: o["new"] = new[off].hex(); seen += 1
            elif o["block"] == 3: assert off == lo-BASE and "expect_sha256" in o; o.update(new=blob.hex(), expect_sha256=hashlib.sha256(stock[off:off+len(blob)]).hexdigest(), note="ten pages made from public domain photos (tools/public_pictures.py)"); seen += 1
            elif (o["block"], off) == (0, 0x2156F8): assert o["new"] == "2c3700"; o["new"], o["note"] = "2c3800", "FIRMWARE screen: minor digit 8"; seen += 1
        assert seen == 12; s["name"] = dst; s["description"] = f"{src} with public domain photos on the ten filter pages. BODY {major}.8. UNTESTED."
        (R/f"builds/{dst}.json").write_text(json.dumps(s, indent=1)+"\n")
def check():
    st = load("firmware/OLY_E_074_1302_0000_0000.BIN")[0][3].code; T = lambda b, i: struct.unpack_from("<2I", b, 8*i); byte = lambda b, i: b[T(b, i)[1]-BASE:sum(T(b, i))-BASE]
    lo, end = T(st, 70)[1]-BASE, sum(T(st, 78))-BASE; good = True
    for a, b in (("20-buttons", "22-public-pictures"), ("21-buttons-ibis", "23-public-pictures-ibis")):
        (o, to), (n, tn) = card(a), card(b); good &= to == tn and len(o) == len(n) and all(x.code == y.code for i, (x, y) in enumerate(zip(o, n)) if i not in (0, 3))
        good &= [(i, x, y) for i, (x, y) in enumerate(zip(o[0].code, n[0].code)) if x != y] == [(0x2156F9, 0x37, 0x38)] and len(o[0].code) == len(n[0].code)
        p, q = o[3].code, n[3].code; ids = [*range(70, 79), 102]; pages = {f.read_bytes() for f in OUT.glob("*.jpg")}
        good &= len(p) == len(q) and all(T(p, i) == T(q, i) for i in range(332) if i not in ids) and p[332*8:lo] == q[332*8:lo] and p[end:] == q[end:]      # outside the page pictures nothing changes
        good &= {byte(q, i) for i in ids if T(q, i) != T(st, i)} == pages and len(pages) == 10                                                             # the ten pages are the ones drawn from the public photos
        shown = [byte(q, i) for i in ids if T(q, i) != T(st, i)]; good &= sum(map(len, shown)) <= end-lo
        print(b, "ok" if good else "WRONG")
    print("PASS" if good else "FAIL"); sys.exit(not good)
check() if sys.argv[1:] == ["check"] else main()
