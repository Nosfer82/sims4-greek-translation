"""Fix the gap after small delta in The Sims Sans SC: advance 213 -> 150.
Usage: fix_delta.py in.package out.package"""
import struct, sys
import dbpf

FONT, CP, OLD, NEW = "The Sims Sans SC", 0x03B4, 213, 150

def patch(gfx):
    b = bytearray(gfx)
    p = 8 + (5 + 4 * (b[8] >> 3) + 7) // 8 + 4
    while p < len(b):
        h = struct.unpack_from("<H", b, p)[0]; p += 2
        code, n = h >> 6, h & 63
        if n == 63:
            n = struct.unpack_from("<I", b, p)[0]; p += 4
        if code == 1005:
            e = b.index(0, p + 2)
            if b[p + 2:e].decode("utf8") == FONT:
                ng, gb = struct.unpack_from("<II", b, e + 11)
                t = e + 19 + gb
                for i in range(ng):
                    cp, adv = struct.unpack_from("<Hh", b, t + i * 8)
                    if cp == CP:
                        assert adv == OLD, adv
                        struct.pack_into("<h", b, t + i * 8 + 2, NEW)
                        return bytes(b)
        if code == 0:
            break
        p += n
    raise SystemExit("glyph not found")

if __name__ == "__main__":
    src, dst = sys.argv[1:3]
    data, entries = dbpf.read_package(src)
    for e in entries:
        if e["type"] == 0x62ECC59A:
            e["body"] = patch(e["body"])
    dbpf.write_package(data, entries, dst)
