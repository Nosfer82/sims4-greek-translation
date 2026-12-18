"""Fix ς (U+03C2) rendering as ρ in the mod's Scaleform font library.

- Fonts whose ς glyph is a copy of ρ (The Sims Sans SC / SC Bold): point ς at the σ glyph
  (in small caps both sigmas are drawn as a small capital Σ).
- Fonts with Greek but no ς at all (the CJK fallback fonts): add a ς entry pointing at σ,
  so lookups never land on the neighbouring ρ.
Glyph shapes are not changed; only the glyph info tables (code, advance, offset).

usage: fix_final_sigma.py <in.package> <out.package>
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from dbpf import read_package, write_package
from gfx_fonts import swf_body, tags

GFX_TYPE = 0x62ECC59A
RHO, FSIGMA, SIGMA = 0x3C1, 0x3C2, 0x3C3
SC_FONTS = {"The Sims Sans SC", "The Sims Sans SC Bold"}


def split_font(t):
    font_id = t[:2]
    end = t.index(b"\0", 2)
    name = t[2:end].decode("utf-8")
    p = end + 1
    metrics = t[p:p + 10]; p += 10
    n, gl = struct.unpack_from("<II", t, p); p += 8
    glyphs = t[p:p + gl]; p += gl
    info = [struct.unpack_from("<HHI", t, p + 8 * i) for i in range(n)]; p += 8 * n
    tail = t[p:]
    return dict(font_id=font_id, name=name, nameraw=t[2:end + 1], metrics=metrics, glyphs=glyphs, info=info, tail=tail)


def join_font(f):
    out = bytearray(f["font_id"] + f["nameraw"] + f["metrics"])
    out += struct.pack("<II", len(f["info"]), len(f["glyphs"])) + f["glyphs"]
    for c, a, o in f["info"]:
        out += struct.pack("<HHI", c, a, o)
    return bytes(out + f["tail"])


def tag_bytes(code, body, long_form):
    if not long_form and len(body) < 0x3F:
        return struct.pack("<H", (code << 6) | len(body)) + body
    return struct.pack("<HI", (code << 6) | 0x3F, len(body)) + body


def iter_tags(b, p):
    while p < len(b):
        cl = struct.unpack_from("<H", b, p)[0]
        code, ln, long_form = cl >> 6, cl & 0x3F, False
        hp = p + 2
        if ln == 0x3F:
            ln = struct.unpack_from("<I", b, hp)[0]; hp += 4; long_form = True
        yield code, b[hp:hp + ln], long_form
        p = hp + ln
        if code == 0:
            break


def patch_gfx(gfx, log, apply=True):
    b = swf_body(gfx)
    assert b[:3] == b"GFX", "unexpected compressed/unknown GFX"
    nbits = b[8] >> 3
    p0 = 8 + (5 + 4 * nbits + 7) // 8 + 4
    out = bytearray(b[:p0])
    for code, t, long_form in iter_tags(b, p0):
        if code == 1005 and apply:
            f = split_font(t)
            assert join_font(f) == t, f"round-trip mismatch in {f['name']}"
            codes = [c for c, _, _ in f["info"]]
            if SIGMA in codes:
                si = codes.index(SIGMA)
                _, s_adv, s_off = f["info"][si]
                if f["name"] in SC_FONTS and FSIGMA in codes:
                    fi = codes.index(FSIGMA)
                    f["info"][fi] = (FSIGMA, s_adv, s_off)
                    log.append(f"{f['name']}: ς now uses the σ glyph (was a ρ copy)")
                elif FSIGMA not in codes and any(0x3B1 <= c <= 0x3C9 for c in codes):
                    f["info"].insert(si, (FSIGMA, s_adv, s_off))
                    log.append(f"{f['name']}: added missing ς (points to σ glyph)")
            t = join_font(f)
            assert [c for c, _, _ in f["info"]] == sorted(c for c, _, _ in f["info"])
        out += tag_bytes(code, t, long_form)
    struct.pack_into("<I", out, 4, len(out))
    return bytes(out)


def main(src, dst):
    data, entries = read_package(src)
    log = []
    for e in entries:
        if e["type"] == GFX_TYPE:
            assert patch_gfx(e["body"], [], apply=False) == e["body"], "GFX no-op rebuild differs"
            e["body"] = patch_gfx(e["body"], log)
    write_package(data, entries, dst)
    print("\n".join(log))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
