import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from dbpf import read_package
from fix_final_sigma import split_font, iter_tags
from gfx_fonts import swf_body

orig, fixed = sys.argv[1], sys.argv[2]
_, eo = read_package(orig)
_, ef = read_package(fixed)
assert [(e["type"], e["group"], e["inst_hi"], e["inst_lo"]) for e in eo] == \
       [(e["type"], e["group"], e["inst_hi"], e["inst_lo"]) for e in ef], "resource keys differ"
print("resource keys identical:", [hex(e["type"]) for e in ef])
so = next(e for e in eo if e["type"] == 0x220557DA)["body"]
sf = next(e for e in ef if e["type"] == 0x220557DA)["body"]
print("string table identical:", so == sf)


def fonts(body):
    b = swf_body(body)
    nbits = b[8] >> 3
    p0 = 8 + (5 + 4 * nbits + 7) // 8 + 4
    return {f["name"]: f for f in (split_font(t) for c, t, _ in iter_tags(b, p0) if c == 1005)}, b


fo, bo = fonts(next(e for e in eo if e["type"] == 0x62ECC59A)["body"])
ff, bf = fonts(next(e for e in ef if e["type"] == 0x62ECC59A)["body"])
print("GFX header length field ok:", int.from_bytes(bf[4:8], "little") == len(bf))
for name in fo:
    a, b = fo[name], ff[name]
    assert a["glyphs"] == b["glyphs"], name + ": glyph shapes changed!"
    assert a["tail"] == b["tail"] and a["metrics"] == b["metrics"]
    ia = {c: (adv, off) for c, adv, off in a["info"]}
    ib = {c: (adv, off) for c, adv, off in b["info"]}
    changed = {hex(c): (ia.get(c), ib[c]) for c in ib if ia.get(c) != ib[c]}
    ok = ib.get(0x3C2) == ib.get(0x3C3) if 0x3C2 in ib else None
    print(f"{name:28} shapes unchanged; changed entries: {changed or 'none'}; ς→σ glyph: {ok}")
