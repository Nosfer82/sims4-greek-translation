"""Build the mod .package from the translation CSV.

usage: python build_package.py <template.package> <strings.csv> <out.package>

The template is a previous release of the mod: its font library and resource keys are
kept, and its string table is replaced by the text in the CSV (same keys, same order).
Afterwards run fix_final_sigma.py on the result if the template's fonts were not fixed yet.
"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from dbpf import read_package, write_package, parse_stbl, build_stbl, STBL_TYPE


def main(template, csv_path, dst):
    data, entries = read_package(template)
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = [(int(r["key"], 16), int(r["flags"]), r["greek"]) for r in csv.DictReader(f)]
    keys = [k for k, _, _ in rows]
    assert len(keys) == len(set(keys)), "duplicate keys in CSV"
    for e in entries:
        if e["type"] == STBL_TYPE:
            version, old = parse_stbl(e["body"])
            missing = {k for k, _, _ in old} - set(keys)
            if missing:
                print(f"warning: {len(missing)} keys from the template are not in the CSV")
            e["body"] = build_stbl(version, rows)
    write_package(data, entries, dst)
    print(f"built {dst} with {len(rows)} strings")


if __name__ == "__main__":
    main(*sys.argv[1:4])
