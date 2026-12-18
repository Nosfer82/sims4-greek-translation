"""Inspect fonts inside a Scaleform GFX (SWF-like) file: which fonts contain ς / ρ and whether their glyphs match."""
import struct, sys, zlib, hashlib


def swf_body(b):
    sig = b[:3]
    if sig in (b"CWS", b"CFX"):
        return b[:8] + zlib.decompress(b[8:])
    return b


def tags(b):
    # skip header: 8 bytes + RECT + frame rate (2) + frame count (2)
    nbits = b[8] >> 3
    rect_bytes = (5 + 4 * nbits + 7) // 8
    p = 8 + rect_bytes + 4
    while p < len(b):
        code_len = struct.unpack_from("<H", b, p)[0]; p += 2
        code, ln = code_len >> 6, code_len & 0x3F
        if ln == 0x3F:
            ln = struct.unpack_from("<I", b, p)[0]; p += 4
        yield code, p, b[p:p + ln]
        p += ln
        if code == 0:
            break


def parse_font(t, code):
    p = 0
    fid, flags, lang, nlen = struct.unpack_from("<HBBB", t, p); p += 5
    name = t[p:p + nlen].rstrip(b"\0").decode("utf-8", "replace"); p += nlen
    n = struct.unpack_from("<H", t, p)[0]; p += 2
    wide_off, wide_codes = bool(flags & 0x08), bool(flags & 0x04)
    base = p
    fmt, sz = ("<I", 4) if wide_off else ("<H", 2)
    offs = [struct.unpack_from(fmt, t, base + i * sz)[0] for i in range(n)]
    code_off = struct.unpack_from(fmt, t, base + n * sz)[0] if n else 0
    shapes = []
    for i in range(n):
        end = offs[i + 1] if i + 1 < n else code_off
        shapes.append(t[base + offs[i]: base + end])
    cp = base + code_off
    if wide_codes:
        codes = list(struct.unpack_from(f"<{n}H", t, cp)); cp += 2 * n
    else:
        codes = list(t[cp:cp + n]); cp += n
    adv = None
    if flags & 0x80 and n:
        cp += 6
        adv = list(struct.unpack_from(f"<{n}h", t, cp))
    return dict(id=fid, name=name, flags=flags, n=n, codes=codes, shapes=shapes, adv=adv, tag=code)


def main(path):
    raw = open(path, "rb").read()
    b = swf_body(raw)
    print("sig", b[:3], "version", b[3], "len", len(b))
    counts = {}
    fonts = []
    for code, p, t in tags(b):
        counts[code] = counts.get(code, 0) + 1
        if code in (48, 75):
            fonts.append(parse_font(t, code))
    print("tag counts:", dict(sorted(counts.items())))
    for f in fonts:
        cs = f["codes"]
        has = {c: (c in cs) for c in (0x3C1, 0x3C2, 0x3C3)}
        line = f"font id={f['id']:<4} {f['name']!r:40} glyphs={f['n']:<5} ρ={has[0x3C1]} ς={has[0x3C2]} σ={has[0x3C3]}"
        if has[0x3C1] and has[0x3C2]:
            r, s = cs.index(0x3C1), cs.index(0x3C2)
            same = f["shapes"][r] == f["shapes"][s]
            line += f"  ς-shape==ρ-shape: {same}"
            if f["adv"]:
                line += f"  adv ρ={f['adv'][r]} ς={f['adv'][s]}"
        if any(c > 0x36F and c < 0x400 for c in cs) and not has[0x3C2]:
            line += "  <-- has Greek but NO ς"
        print(line)
        # sorted-order check (Scaleform binary-searches the code table)
        if cs != sorted(cs):
            print("     code table NOT sorted")
        if len(set(cs)) != len(cs):
            print("     duplicate codes")
    return fonts


if __name__ == "__main__":
    main(sys.argv[1])
