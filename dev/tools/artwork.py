"""Ten new pictures for the pages of the art filters (block 3, 640 x 480 JPEG), used by tools/ten_films.py.
Each page shows two or three prints in its own film look (tone curve, colour and gains of the build) on a plain card with a strip of film.
Scenes: the camera's own sample pictures, taken from the stock firmware file at build time, and coffee / cat / rocket from scikit-image's test
pictures (research/artwork/src; coffee and cat CC0, rocket NASA). No brand artwork. Needs Pillow and numpy."""
import io, struct
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
R = Path(__file__).resolve().parent.parent
W, H = 640, 480
BASE = 0x40580020                                # table of {length, address} at the start of block 3; address of block byte 0

def stock_picture(b3, i):
    n, p = struct.unpack_from("<2I", b3, 8*i); return Image.open(io.BytesIO(b3[p-BASE:p-BASE+n])).convert("RGB")
def scenes(b3):
    s = lambda i, box=None: stock_picture(b3, i).crop(box) if box else stock_picture(b3, i)
    x = lambda n: Image.open(R/f"research/artwork/src/{n}.png").convert("RGB")
    return {"lake": s(0), "city": s(2), "fireworks": s(5), "sunset": s(6), "daisies": s(10), "butterfly": s(49), "paris": s(22, (150, 142, 480, 336)),
            "rose": s(83, (12, 176, 240, 354)), "lavender": s(83, (282, 176, 510, 354)), "kitten": s(82, (12, 176, 240, 354)), "rabbit": s(82, (282, 176, 510, 354)),
            "cake": s(84, (44, 116, 224, 354)),
            "coffee": x("coffee").crop((40, 0, 560, 400)), "cat": x("chelsea").crop((40, 0, 440, 300)), "rocket": x("rocket").crop((150, 0, 520, 427))}
# picture number: card colour, strip colour, prints (scene, centre x, centre y, width, height, degrees), last one on top
PAGES = {
 "KODA 64":    ((122, 34, 30), (236, 190, 60),  [("butterfly", 190, 190, 300, 224, 7), ("lake", 440, 300, 316, 236, -5)]),
 "PORTRA 400": ((196, 176, 158), (120, 92, 118), [("rose", 165, 155, 236, 184, 8), ("coffee", 455, 170, 270, 206, -6), ("daisies", 330, 335, 270, 202, 3)]),
 "TRI-X 400":  ((52, 52, 54), (150, 150, 152),  [("paris", 205, 165, 312, 190, 6), ("cat", 430, 305, 300, 226, -5)]),
 "SUPERIA":    ((36, 92, 74), (214, 224, 214),  [("lavender", 170, 160, 250, 194, 7), ("paris", 465, 165, 262, 176, -6), ("rabbit", 325, 335, 260, 202, 2)]),
 "VELVIA":     ((24, 74, 48), (224, 96, 40),    [("sunset", 190, 180, 290, 218, 6), ("lake", 430, 305, 320, 240, -5)]),
 "CINE 800":   ((18, 40, 52), (206, 92, 44),    [("fireworks", 465, 165, 240, 180, -7), ("city", 260, 275, 390, 268, 3)]),
 "EKTACHROME": ((28, 60, 112), (226, 230, 236), [("paris", 205, 155, 300, 184, 6), ("rocket", 480, 230, 224, 258, -6), ("butterfly", 240, 335, 246, 184, -3)]),
 "GOLD 200":   ((206, 150, 38), (124, 50, 34),  [("daisies", 180, 175, 280, 210, 7), ("cake", 500, 210, 190, 250, -6), ("lavender", 330, 335, 250, 194, 2)]),
 "PROVIA 100": ((58, 78, 88), (110, 178, 128),  [("rocket", 145, 215, 216, 264, 6), ("lake", 440, 170, 304, 228, -5), ("lavender", 370, 345, 240, 184, 3)]),
 "PORTRA 800": ((96, 66, 92), (232, 176, 128),  [("coffee", 190, 170, 286, 218, 7), ("city", 455, 180, 274, 206, -5), ("kitten", 330, 335, 260, 202, 2)]),
}
def film(img, look, rng):
    """look = (tone curve 256 x 0..1023, colour factor, red gain, blue gain, mono)"""
    v, s, r, b, mono = look; a = np.asarray(img, dtype=np.float32)
    a = a*np.array([r, 1, b], dtype=np.float32); a = np.interp(a, np.arange(256), np.asarray(v)*255/1023)
    y = a@np.array([.299, .587, .114]); a = np.repeat(y[..., None], 3, 2) if mono else y[..., None]+(a-y[..., None])*s
    n = rng.normal(0, 1, a.shape[:2]); a = a+(n*(5 if mono else 3))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
def page(name, look, sc, seed):
    rng = np.random.default_rng(seed); card, strip, prints = PAGES[name]
    y = np.linspace(1.12, .72, H)[:, None, None]; bg = Image.fromarray(np.clip(np.ones((H, W, 3))*np.array(card)*y, 0, 255).astype(np.uint8))
    st = Image.new("RGBA", (900, 74), strip+(255,)); d = ImageDraw.Draw(st)      # a strip of film across the card
    for x in range(8, 900, 26): d.rounded_rectangle((x, 7, x+13, 17), 3, fill=(0, 0, 0, 0)); d.rounded_rectangle((x, 57, x+13, 67), 3, fill=(0, 0, 0, 0))
    st = st.rotate(24, expand=True, resample=Image.BICUBIC); bg.paste(st, (W//2-st.width//2, H//2-st.height//2), st)
    for n, cx, cy, w, h, deg in prints:
        im = sc[n]; k = max(w/im.width, h/im.height); im = im.resize((round(im.width*k), round(im.height*k)), Image.LANCZOS)
        im = im.crop(((im.width-w)//2, (im.height-h)//2, (im.width-w)//2+w, (im.height-h)//2+h)); im = film(im, look, rng)
        p = Image.new("RGBA", (w+18, h+18), (246, 245, 240, 255)); p.paste(im, (9, 9)); p = p.rotate(deg, expand=True, resample=Image.BICUBIC)
        sh = Image.new("RGBA", (p.width+40, p.height+40), (0, 0, 0, 0)); sh.paste((0, 0, 0, 150), (20, 20), p.getchannel("A")); sh = sh.filter(ImageFilter.GaussianBlur(7))
        bg.paste(sh, (cx-sh.width//2+7, cy-sh.height//2+9), sh); bg.paste(p, (cx-p.width//2, cy-p.height//2), p)
    return bg
def segments(b):
    r, i = [], 2
    while True:
        m, n = b[i+1], struct.unpack_from(">H", b, i+2)[0]; r.append((m, b[i+4:i+2+n])); i += 2+n
        if m == 0xDA: return r, b[i:]
def jpeg(img, limit):
    """baseline 4:2:2 with the segments in the order of the stock pictures: one DQT, SOF0, one DHT, SOS"""
    for q in range(90, 50, -2):
        f = io.BytesIO(); img.save(f, "JPEG", quality=q, subsampling=1, optimize=False, progressive=False); s, data = segments(f.getvalue())
        out = b"\xff\xd8"
        for m in (0xDB, 0xC0, 0xC4, 0xDA): body = b"".join(b for k, b in s if k == m); out += bytes([0xFF, m])+struct.pack(">H", len(body)+2)+body
        out += data
        if len(out) <= limit: return out, q
    raise SystemExit("picture too large")
def make(b3, looks, limit):
    sc = scenes(b3); return {n: jpeg(page(n, looks[n], sc, i), limit) for i, n in enumerate(PAGES)}
