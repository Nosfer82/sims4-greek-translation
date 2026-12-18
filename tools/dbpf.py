"""Minimal DBPF 2.1 (Sims 4 .package) reader/writer for STBL string tables."""
import struct, zlib

STBL_TYPE = 0x220557DA


def read_package(path):
    data = open(path, "rb").read()
    assert data[:4] == b"DBPF", "not a DBPF file"
    count = struct.unpack_from("<I", data, 36)[0]
    idx_pos = struct.unpack_from("<I", data, 64)[0] or struct.unpack_from("<I", data, 40)[0]
    p = idx_pos
    flags = struct.unpack_from("<I", data, p)[0]; p += 4
    const = {}
    for i, name in enumerate(["type", "group", "inst_hi"]):
        if flags & (1 << i):
            const[name] = struct.unpack_from("<I", data, p)[0]; p += 4
    entries = []
    for _ in range(count):
        e = {}
        for name in ["type", "group", "inst_hi"]:
            if name in const:
                e[name] = const[name]
            else:
                e[name] = struct.unpack_from("<I", data, p)[0]; p += 4
        e["inst_lo"], e["offset"], fsize, e["memsize"] = struct.unpack_from("<IIII", data, p); p += 16
        e["filesize"] = fsize & 0x7FFFFFFF
        e["extended"] = bool(fsize & 0x80000000)
        if e["extended"]:
            e["comp"], e["committed"] = struct.unpack_from("<HH", data, p); p += 4
        else:
            e["comp"], e["committed"] = 0, 1
        raw = data[e["offset"]:e["offset"] + e["filesize"]]
        if e["comp"] == 0x5A42:
            body = zlib.decompress(raw)
        elif e["comp"] == 0:
            body = raw
        else:
            body = None  # refpack / deleted – not handled
        e["raw"], e["body"] = raw, body
        entries.append(e)
    return data, entries


def parse_stbl(body):
    assert body[:4] == b"STBL"
    version = struct.unpack_from("<H", body, 4)[0]
    n = struct.unpack_from("<Q", body, 7)[0]
    p = 21
    rows = []
    for _ in range(n):
        key, fl, ln = struct.unpack_from("<IBH", body, p); p += 7
        rows.append((key, fl, body[p:p + ln].decode("utf-8")))
        p += ln
    return version, rows


def build_stbl(version, rows):
    enc = [(k, f, s.encode("utf-8")) for k, f, s in rows]
    total = sum(len(b) + 1 for _, _, b in enc)
    out = bytearray(b"STBL" + struct.pack("<HBQ", version, 0, len(enc)) + b"\0\0" + struct.pack("<I", total))
    for k, f, b in enc:
        out += struct.pack("<IBH", k, f, len(b)) + b
    return bytes(out)


def write_package(src_data, entries, path):
    """Rewrite a package with each entry's 'body' (zlib-compressed), keeping header fields."""
    header = bytearray(src_data[:96])
    out = bytearray(header)
    for e in entries:
        if e["body"] is not None and e["comp"] == 0x5A42:
            raw = zlib.compress(e["body"], 9)
        elif e["body"] is not None and e["comp"] == 0:
            raw = e["body"]
        else:
            raw = e["raw"]
        e["new_offset"], e["new_raw"] = len(out), raw
        out += raw
    idx_pos = len(out)
    idx = bytearray(struct.pack("<I", 0))  # no constant fields
    for e in entries:
        fsize = len(e["new_raw"]) | (0x80000000 if e["extended"] else 0)
        memsize = len(e["body"]) if e["body"] is not None else e["memsize"]
        idx += struct.pack("<IIIIIII", e["type"], e["group"], e["inst_hi"], e["inst_lo"], e["new_offset"], fsize, memsize)
        if e["extended"]:
            idx += struct.pack("<HH", e["comp"], e["committed"])
    out += idx
    struct.pack_into("<I", out, 36, len(entries))
    struct.pack_into("<I", out, 40, 0)
    struct.pack_into("<I", out, 44, len(idx))
    struct.pack_into("<I", out, 64, idx_pos)
    open(path, "wb").write(out)
