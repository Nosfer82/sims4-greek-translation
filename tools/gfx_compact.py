"""Read Scaleform DefineCompactedFont (tag 1005) fonts from a GFX file and check ς vs ρ."""
import struct, sys, hashlib
sys.path.insert(0, __import__("os").path.dirname(__file__))
from gfx_fonts import swf_body, tags


class R:
    def __init__(s, b, p=0): s.b, s.p = b, p
    def u8(s): v = s.b[s.p]; s.p += 1; return v
    def u16(s): v = struct.unpack_from("<H", s.b, s.p)[0]; s.p += 2; return v
    def s16(s): v = struct.unpack_from("<h", s.b, s.p)[0]; s.p += 2; return v
    def u32(s): v = struct.unpack_from("<I", s.b, s.p)[0]; s.p += 4; return v
    def raw(s, n): v = s.b[s.p:s.p + n]; s.p += n; return v


def parse_compacted(t, tag_pos=0):
    r = R(t)
    font_id = r.u16()
    fonts = []
    while r.p < len(t):
        f = {"font_id": font_id}
        end = t.index(b"\0", r.p)
        f["name"] = t[r.p:end].decode("utf-8", "replace"); r.p = end + 1
        f["flags"] = r.u16(); f["nominal"] = r.u16()
        f["ascent"], f["descent"], f["leading"] = r.s16(), r.s16(), r.s16()
        n = r.u32(); gl = r.u32()
        f["glyph_bytes_pos"] = tag_pos + r.p
        f["glyph_bytes"] = r.raw(gl)
        f["glyph_info_pos"] = tag_pos + r.p
        info = []
        for _ in range(n):
            info.append((r.u16(), r.u16(), r.u32()))
        f["info"] = info
        f["tail"] = t[r.p:]  # kerning / trailer, kept as-is
        r.p = len(t)
        fonts.append(f)
    return fonts


def glyph_slice(f, i):
    offs = sorted(set(o for _, _, o in f["info"])) + [len(f["glyph_bytes"])]
    o = f["info"][i][2]
    nxt = offs[offs.index(o) + 1]
    return f["glyph_bytes"][o:nxt]


def main(path):
    b = swf_body(open(path, "rb").read())
    allfonts = []
    for code, p, t in tags(b):
        if code == 1005:
            allfonts += parse_compacted(t, p)
    for f in allfonts:
        codes = [c for c, _, _ in f["info"]]
        idx = {c: i for i, c in enumerate(codes)}
        greek = sum(1 for c in codes if 0x370 <= c < 0x400)
        line = f"{f['name']!r:34} flags={f['flags']:#06x} glyphs={len(codes):<5} greek={greek:<3}"
        for ch in "ρςσ":
            line += f" {ch}={'Y' if ord(ch) in idx else '-'}"
        if 0x3C1 in idx and 0x3C2 in idx:
            ir, is_ = idx[0x3C1], idx[0x3C2]
            same_off = f["info"][ir][2] == f["info"][is_][2]
            same_shape = glyph_slice(f, ir) == glyph_slice(f, is_)
            line += f" | ς offset==ρ offset: {same_off}  shape equal: {same_shape}  adv ρ={f['info'][ir][1]} ς={f['info'][is_][1]}"
        if codes != sorted(codes):
            line += " | CODES NOT SORTED"
        print(line)
    return allfonts


if __name__ == "__main__":
    main(sys.argv[1])
