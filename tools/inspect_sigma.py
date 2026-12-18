import sys, re, collections
sys.path.insert(0, __import__("os").path.dirname(__file__))
from dbpf import read_package, parse_stbl, STBL_TYPE

path = sys.argv[1]
data, entries = read_package(path)
types = collections.Counter(hex(e["type"]) for e in entries)
print("resources:", len(entries), dict(types))
print("compression:", collections.Counter(hex(e["comp"]) for e in entries))

GREEK = "\u0370-\u03ff\u1f00-\u1fff"
final_rho = re.compile(rf"[{GREEK}]ρ(?![{GREEK}])")
final_sigma = re.compile(rf"[{GREEK}]ς(?![{GREEK}])")
medial_final_sigma = re.compile(rf"ς(?=[{GREEK}])")
wrong_end_sigma = re.compile(rf"[{GREEK}]σ(?![{GREEK}])")

tot = collections.Counter()
rho_words = collections.Counter()
examples = collections.defaultdict(list)
odd_chars = collections.Counter()
for e in entries:
    if e["type"] != STBL_TYPE or e["body"] is None:
        continue
    ver, rows = parse_stbl(e["body"])
    tot["tables"] += 1
    tot["strings"] += len(rows)
    lang = (e["inst_hi"] >> 24) & 0xFF
    tot[f"lang_{lang:02x}"] += 1
    for k, f, s in rows:
        tot["ς"] += s.count("ς"); tot["σ"] += s.count("σ"); tot["ρ"] += s.count("ρ")
        for m in final_rho.finditer(s):
            w = re.findall(rf"[{GREEK}]+ρ(?![{GREEK}])", s[max(0, m.start()-20):m.end()])
            if w: rho_words[w[-1]] += 1
            tot["word_final_ρ"] += 1
        tot["word_final_ς"] += len(final_sigma.findall(s))
        if medial_final_sigma.search(s):
            tot["ς_inside_word"] += 1
            if len(examples["ς_inside"]) < 5: examples["ς_inside"].append((hex(k), s[:120]))
        if wrong_end_sigma.search(s):
            tot["σ_at_word_end"] += 1
            if len(examples["σ_end"]) < 5: examples["σ_end"].append((hex(k), s[:120]))
        for ch in s:
            if ord(ch) > 0x7F and not ("\u0370" <= ch <= "\u03ff"):
                odd_chars[ch] += 1

for k, v in sorted(tot.items()): print(f"{k}: {v}")
print("most common word-final-ρ words:", rho_words.most_common(40))
for k, v in examples.items():
    print(k)
    for x in v: print("   ", x)
print("non-ASCII non-Greek chars:", [(c, hex(ord(c)), n) for c, n in odd_chars.most_common(25)])
