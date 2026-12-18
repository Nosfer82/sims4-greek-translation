"""Export the Greek string table from a .package to CSV (key, flags, greek).

usage: python export_csv.py <in.package> <out.csv>
Only the Greek text is exported - no original game text.
"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from dbpf import read_package, parse_stbl, STBL_TYPE


def main(src, dst):
    _, entries = read_package(src)
    stbl = [e for e in entries if e["type"] == STBL_TYPE]
    assert len(stbl) == 1, "expected exactly one string table"
    version, rows = parse_stbl(stbl[0]["body"])
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["key", "flags", "greek"])
        for k, fl, s in rows:
            w.writerow([f"0x{k:08X}", fl, s])
    print(f"exported {len(rows)} strings (STBL v{version}) to {dst}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
