"""Fix known typos in the Greek string table. usage: fix_typos.py <in.package> <out.package>"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from dbpf import read_package, write_package, parse_stbl, build_stbl, STBL_TYPE

# key: (wrong fragment, correct fragment)
FIXES = {
    0x978122D5: ("μιαςκοσμικής", "μιας κοσμικής"),
    0xBE53F998: ("καλύτεροςσυγκάτοικος", "καλύτερος συγκάτοικος"),
    0x6E414328: ("μαςμφεστιβαλική", "μας φεστιβαλική"),
    0xFA6E711B: ("Χαρούμενοςς διάθεσης", "Χαρούμενης διάθεσης"),
}


def main(src, dst):
    data, entries = read_package(src)
    for e in entries:
        if e["type"] != STBL_TYPE:
            continue
        ver, rows = parse_stbl(e["body"])
        assert build_stbl(ver, rows) == e["body"], "STBL no-op rebuild differs"
        done = set()
        new = []
        for k, f, s in rows:
            if k in FIXES:
                wrong, right = FIXES[k]
                assert s.count(wrong) == 1, f"{k:#x}: expected text not found"
                s = s.replace(wrong, right)
                done.add(k)
                print(f"{k:#010x}: {s}")
            new.append((k, f, s))
        assert done == set(FIXES), f"missing keys: {set(FIXES) - done}"
        e["body"] = build_stbl(ver, new)
    write_package(data, entries, dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
