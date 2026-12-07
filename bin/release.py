#!/usr/bin/env python3
"""Release a deck. Copies it to decks/<slug>/release/ only if every gate has passed on this
exact file. Exits 1 and says which gate is missing otherwise.

  bin/release.py decks/<slug>

Gates, in order:
  1. render check        bin/verify.py            charts painted, no console errors
  2. evidence check      bin/check_evidence.py    every figure traces to the evidence file
  3. fact-check          researchino-fact-checker agent       every headline fact independently confirmed
  4. human sign-off      bin/signoff.py           a named person read it
Only what is in release/ goes to a prospect.
"""
import sys, json, shutil, subprocess, datetime
from _common import ROOT, deck_dir

args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    print(__doc__); raise SystemExit(2)
d = deck_dir(args[0]); out = d / "out"
mans = sorted(out.glob("*.manifest.json"))
if not mans:
    sys.exit("nothing built yet - run bin/build.py")
man = json.loads(mans[0].read_text()); sha = man["html_sha256"]; html = out / man["html"]
py = sys.executable
gates = []


def load(name):
    p = out / name
    return json.loads(p.read_text()) if p.exists() else None


r = subprocess.run([py, str(ROOT / "bin" / "verify.py"), str(html)], capture_output=True, text=True)
gates.append(("render check", r.returncode == 0, "" if r.returncode == 0 else r.stdout.strip().splitlines()[-2:]))
r = subprocess.run([py, str(ROOT / "bin" / "check_evidence.py"), str(d)], capture_output=True, text=True)
gates.append(("evidence check", r.returncode == 0, "" if r.returncode == 0 else "run bin/check_evidence.py for the list"))

fc = load("factcheck.json")
if not fc:
    gates.append(("fact-check", False, "no factcheck.json - run the researchino-fact-checker agent on this deck"))
elif fc.get("html_sha256") != sha:
    gates.append(("fact-check", False, "the deck was rebuilt after the fact-check - run it again"))
else:
    bad = [k for k in man["headline_facts"] if fc.get("facts", {}).get(k, {}).get("status") != "confirmed"]
    ok = not bad and fc.get("verdict") == "pass"
    gates.append(("fact-check", ok, "" if ok else f"verdict {fc.get('verdict')}; headline facts not confirmed: {bad or 'none'}"))

so = load("signoff.json")
if not so:
    gates.append(("human sign-off", False, "not signed - a person runs bin/signoff.py"))
elif so.get("html_sha256") != sha:
    gates.append(("human sign-off", False, "the deck was rebuilt after sign-off - sign again"))
else:
    gates.append(("human sign-off", True, f"{so['name']}, {so['signed_at'][:10]}"))

print(f"{man['company']} - {man['html']}")
for name, ok, why in gates:
    print(f"  {'PASS' if ok else 'FAIL'}  {name:<16} {why if why else ''}")
if not all(ok for _, ok, _ in gates):
    sys.exit("\nnot released")

rel = d / "release"; rel.mkdir(exist_ok=True)
shutil.copy(html, rel / html.name)
record = {"released_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
          "html": html.name, "html_sha256": sha, "signed_by": so["name"], "kit_version": man["kit_version"],
          "fact_check": {"checked_at": fc.get("checked_at"), "facts": len(fc.get("facts", {}))}}
(rel / "release.json").write_text(json.dumps(record, indent=1))
print(f"\nreleased to {rel}/")
