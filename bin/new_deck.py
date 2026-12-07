#!/usr/bin/env python3
"""Start a deck: creates decks/<slug>/ with an evidence file and a deck.py to fill in.

  bin/new_deck.py "Company Name" https://www.company.com/ [--snapshot] [--requested-by "Your Name"]

The folder gets brief.md (what was asked - fill it in, or let the agent write it from your
request), evidence.json (sources, measurements, facts) and deck.py (content).
"""
import argparse, re, sys, shutil
from _common import ROOT
from kit.evidence import Evidence

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("company"); ap.add_argument("url")
ap.add_argument("--snapshot", action="store_true"); ap.add_argument("--requested-by", "--researcher", dest="researcher", default="")
ap.add_argument("--dir", default=str(ROOT / "decks"))
a = ap.parse_args()

slug = re.sub(r"[^a-z0-9]+", "-", a.company.lower()).strip("-")
d = __import__("pathlib").Path(a.dir) / slug
if (d / "deck.py").exists():
    sys.exit(f"{d} already has a deck.py - not overwriting")
d.mkdir(parents=True, exist_ok=True)
ev = Evidence(d / "evidence.json")
ev.d.update(company=a.company, url=a.url, researcher=a.researcher, kind="snapshot" if a.snapshot else "full")
ev.save()
tpl = ROOT / "kit" / "templates" / ("snapshot_deck.py" if a.snapshot else "full_deck.py")
shutil.copy(tpl, d / "deck.py")
if not (d / "brief.md").exists():
    brief = (ROOT / "kit" / "templates" / "brief.md").read_text(encoding="utf-8")
    (d / "brief.md").write_text(brief.format(company=a.company, url=a.url, requested_by=a.researcher,
                                             kind="snapshot" if a.snapshot else "full deck",
                                             date=ev.d["research_date"]), encoding="utf-8")
print(f"created {d}/\n  brief.md        what was asked\n  evidence.json   sources, measurements, facts\n  deck.py         content - fill in after research\n"
      f"next: bin/fingerprint.sh {a.url} {d}")
