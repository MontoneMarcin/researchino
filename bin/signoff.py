#!/usr/bin/env python3
"""Human sign-off. A named person confirms they have read the deck and accept it going out.

  bin/signoff.py decks/<slug> --name "Anna Nowak"

This is the one step an agent must never run. It needs an interactive terminal and asks you to
type the company name. The sign-off is tied to the exact file: rebuild the deck and it lapses.
"""
import sys, json, argparse, datetime, getpass
from _common import deck_dir

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("deck"); ap.add_argument("--name", required=True); ap.add_argument("--note", default="")
a = ap.parse_args()
out = deck_dir(a.deck) / "out"
mans = sorted(out.glob("*.manifest.json"))
if not mans:
    sys.exit("nothing built yet")
man = json.loads(mans[0].read_text())
fc = json.loads((out / "factcheck.json").read_text()) if (out / "factcheck.json").exists() else None

print(f"\n{man['company']} - {man['html']}  ({man['words']} words)\n")
print("Headline facts the story rests on:")
ev = json.loads((deck_dir(a.deck) / "evidence.json").read_text())
for k in man["headline_facts"]:
    st = (fc or {}).get("facts", {}).get(k, {}).get("status", "not fact-checked")
    print(f"  {ev['facts'][k]['text']:<24} {ev['facts'][k]['claim'][:60]:<60} [{st}]")
print("\nJudgement, not data - yours to stand behind:")
for j in man["judgement"]:
    print("  " + j)
print("\nFact-check:", "none on file" if not fc else
      f"{fc.get('verdict')} ({'current' if fc.get('html_sha256') == man['html_sha256'] else 'STALE - deck rebuilt since'})")
if not sys.stdin.isatty():
    sys.exit("\nsign-off needs a person at an interactive terminal")
print("\nBy signing you confirm you opened the deck, read it end to end, and would send it under your name.")
if input(f"Type the company name ({man['company']}) to sign: ").strip().lower() != man["company"].lower():
    sys.exit("not signed")
(out / "signoff.json").write_text(json.dumps({
    "name": a.name, "os_user": getpass.getuser(), "note": a.note,
    "signed_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    "html": man["html"], "html_sha256": man["html_sha256"]}, indent=1))
print(f"signed by {a.name}. Next: bin/release.py {a.deck}")
