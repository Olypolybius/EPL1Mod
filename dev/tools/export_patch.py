"""Turn a finished build spec into a patch that can be published: no Olympus code, tables or pictures in it.

    python3 -I tools/export_patch.py builds/e-pl1-22-public-pictures.json <out.json> <pages folder>

- Runs of bytes that also occur in the stock firmware (moved or extended tables) become {"copy": offset, "length": n}: the installer takes
  them from the firmware file that the user downloads. Shorter runs than MIN are kept as they are.
- Original bytes are quoted only up to 16 at a time ("expect"); longer runs are checked by their sha256.
- The page pictures become {"file": name}.
Then it rebuilds the firmware from the exported patch and stops unless the result is identical. Needs numpy."""
import hashlib, json, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R/"tools")); import make, oe
MIN = 12
def sources(code, news):
    """8-byte strings of `news` that occur in `code` -> offsets (up to 64 each)"""
    want = {n[i:i+8] for n in news for i in range(len(n)-7)}; want = {w for w in want if len(set(w)) > 1}
    keys = np.unique(np.frombuffer(b"".join(want), dtype="<u8")); at = {}
    for a in range(8):
        v = np.frombuffer(code, dtype="<u8", offset=a, count=(len(code)-a)//8); lo = np.searchsorted(keys, v); lo[lo == len(keys)] = 0
        for j in np.flatnonzero(keys[lo] == v): at.setdefault(v[j].tobytes(), []).append(int(j)*8+a)
    return at
def split(new, code, at):
    parts, lit, i = [], bytearray(), 0
    while i < len(new):
        best = (0, 0)
        for o in at.get(new[i:i+8], ())[:64]:
            n = 8
            while i+n < len(new) and o+n < len(code) and code[o+n] == new[i+n]: n += 1
            best = max(best, (n, o))
        n, o = best
        if n >= MIN and len(set(new[i:i+n])) > 2:
            if lit: parts.append({"hex": lit.hex()}); lit = bytearray()
            parts.append({"copy": hex(o), "length": n}); i += n
        else: lit.append(new[i]); i += 1
    if lit: parts.append({"hex": lit.hex()})
    return parts
def main(src, out, pages):
    s = json.loads(Path(src).read_text()); stock = (R/"firmware"/s["stock"]).read_bytes(); blocks = [b.code for b in oe.unpack(stock)[0]]
    target, _ = make.apply(stock, s["ops"]); files = {f.read_bytes(): f.name for f in sorted(Path(pages).glob("*.jpg"))}
    big = {k: [bytes.fromhex(o["new"]) for o in s["ops"] if o["block"] == k and len(o["new"]) > 2*MIN and o["block"] != 3] for k in range(len(blocks))}
    at = {k: sources(blocks[k], v) if v else {} for k, v in big.items()}; copied = own = 0; ops = []
    for o in s["ops"]:
        new, k, off = bytes.fromhex(o["new"]), o["block"], int(o["offset"], 16); r = {"block": k, "offset": o["offset"]}; old = blocks[k][off:off+len(new)]
        r |= {"expect": old.hex()} if len(new) <= 16 else {"expect_sha256": hashlib.sha256(old).hexdigest()}
        if k == 3 and len(new) > 1000:
            p, i = [], 0
            while i < len(new): j, = [d for d in files if new.startswith(d, i)]; p.append({"file": files[j]}); i += len(j)
            r["parts"] = p
        else:
            p = split(new, blocks[k], at[k]) if len(new) > MIN else [{"hex": new.hex()}]; copied += sum(x.get("length", 0) for x in p); own += sum(len(x.get("hex", ""))//2 for x in p)
            r |= {"new": new.hex()} if len(p) == 1 and "hex" in p[0] else {"parts": p}
        ops.append(r | {"note": o["note"]})
    d = {"name": s["name"], "description": s["description"], "stock": s["stock"], "stock_sha256": s["stock_sha256"], "sha256": hashlib.sha256(target).hexdigest(), "ops": ops}
    Path(out).write_text("{\n"+",\n".join(f' "{k}": {json.dumps(v)}' for k, v in d.items() if k != "ops")+',\n "ops": [\n  '+",\n  ".join(map(json.dumps, ops))+"\n ]\n}\n")
    back = []
    for o in json.loads(Path(out).read_text())["ops"]:
        c = blocks[o["block"]]; new = bytes.fromhex(o["new"]) if "new" in o else b"".join((Path(pages)/p["file"]).read_bytes() if "file" in p else make.part(c, p) for p in o["parts"]); back.append({k: v for k, v in o.items() if k != "parts"} | {"new": new.hex()})
    assert make.apply(stock, back)[0] == target; print(Path(out).name, len(ops), "changes;", copied, "bytes taken from the user's own firmware file,", own, "bytes in the patch; rebuilds", d["sha256"][:12])
main(*sys.argv[1:4])
