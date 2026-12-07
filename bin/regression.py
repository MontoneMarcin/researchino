#!/usr/bin/env python3
"""Compare regression runs against the decks we already trust.

  bin/regression.py list                          the companies in the set
  bin/regression.py compare <run-folder>          e.g. tests/regression/runs/2026-12-07

A run folder holds one deck folder per company (same layout as decks/<slug>), produced by
running the agent on each company in tests/regression/companies.json with
`bin/new_deck.py "<Company>" <url> --dir tests/regression/runs/<date>`.

For each company it reports: whether the build, render and evidence gates passed; size and shape
against the baseline; how many of the baseline's figures reappear; and each must-find finding as
FOUND or CHECK BY HAND. It does not decide whether the new deck is good. A person reads the
CHECK BY HAND lines and the two decks side by side. Exit 1 if any gate failed or a must-find
needs checking, so a run cannot be waved through unread.
"""
import sys, json, re, subprocess, html as _html
from _common import ROOT

SETFILE = ROOT / "tests" / "regression" / "companies.json"


def text_of(path):
    raw = path.read_text(encoding="utf-8")
    raw = re.sub(r"<(script|style)\b.*?</\1>", " ", raw, flags=re.S)
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", raw)))


def figures(t):
    return {x for x in re.findall(r"\d+(?:[.,]\d+)+|\d{3,}", t) if not re.fullmatch(r"(19|20)\d{2}", x)}


def main():
    cos = json.loads(SETFILE.read_text())["companies"]
    if not cos:
        print("The regression set is empty. Add companies you trust the result for - see tests/regression/README.md.")
        return
    if len(sys.argv) < 2 or sys.argv[1] == "list":
        for c in cos:
            print(f"{c['name']:<14} {c['kind']:<9} {c['url']:<34} {len(c['must_find'])} must-find")
        return
    run = (ROOT / sys.argv[2]) if not sys.argv[2].startswith("/") else __import__("pathlib").Path(sys.argv[2])
    attention = False
    for c in cos:
        slug = re.sub(r"[^a-z0-9]+", "-", c["name"].lower()).strip("-")
        d = run / slug
        print(f"\n=== {c['name']}")
        htmls = sorted((d / "out").glob("*.html")) if d.exists() else []
        if not htmls:
            print("  no deck built in", d); attention = True; continue
        for gate, cmd in (("render", ["verify.py", str(htmls[0])]), ("evidence", ["check_evidence.py", str(d)])):
            ok = subprocess.run([sys.executable, str(ROOT / "bin" / cmd[0])] + cmd[1:], capture_output=True).returncode == 0
            print(f"  {gate + ' gate':<15} {'PASS' if ok else 'FAIL'}"); attention |= not ok
        new = text_of(htmls[0]); base = text_of(ROOT / c["baseline"])
        nf, bf = figures(new), figures(base)
        man = json.loads(sorted((d / "out").glob("*.manifest.json"))[0].read_text())
        print(f"  words           {len(new.split())}  (baseline {len(base.split())})")
        print(f"  figures         {len(nf)}  (baseline {len(bf)}; {len(nf & bf)} of the baseline's reappear)")
        print(f"  headline facts  {len(man['headline_facts'])}   evidence references {len(man['facts_used'])}")
        for m in c["must_find"]:
            found = re.search(m["pattern"], new, re.I)
            print(f"  {'FOUND        ' if found else 'CHECK BY HAND'}  {m['finding']}")
            attention |= not found
        if c.get("notes"):
            print("  note:", c["notes"])
    print("\n" + ("Needs a person: read the FAIL and CHECK BY HAND lines, and compare each deck with its baseline."
                  if attention else "All gates passed and every must-find was located. Still read one deck against its baseline."))
    sys.exit(1 if attention else 0)


if __name__ == "__main__":
    main()
