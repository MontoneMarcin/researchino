#!/usr/bin/env python3
"""The fact-checker's worksheet. Used by the researchino-fact-checker agent, not by the deck's author.

  bin/factcheck.py start  decks/<slug>      list the claims to verify (no author notes shown)
  bin/factcheck.py record decks/<slug> FACT confirmed|failed|unverifiable --how "what I fetched and saw" [--url URL]
  bin/factcheck.py claim  decks/<slug> "sentence from the deck" confirmed|failed|unverifiable --how "..."
  bin/factcheck.py finish decks/<slug>      compute the verdict and tie it to the built file

Verdict is pass only if every headline fact is confirmed and nothing checked has failed.
"unverifiable" on a headline fact fails the deck: it belongs in the questions, not the body.
"""
import sys, json, argparse, datetime
from _common import deck_dir

STATUSES = ("confirmed", "failed", "unverifiable")
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = ap.add_subparsers(dest="cmd", required=True)
sub.add_parser("start").add_argument("deck")
r = sub.add_parser("record"); r.add_argument("deck"); r.add_argument("fact"); r.add_argument("status", choices=STATUSES)
r.add_argument("--how", required=True); r.add_argument("--url", default="")
c = sub.add_parser("claim"); c.add_argument("deck"); c.add_argument("text"); c.add_argument("status", choices=STATUSES)
c.add_argument("--how", required=True)
sub.add_parser("finish").add_argument("deck")
a = ap.parse_args()

d = deck_dir(a.deck); out = d / "out"
mans = sorted(out.glob("*.manifest.json"))
if not mans:
    sys.exit("nothing built yet")
man = json.loads(mans[0].read_text())
ev = json.loads((d / "evidence.json").read_text())
path = out / "factcheck.json"
fc = json.loads(path.read_text()) if path.exists() else {}
if fc.get("html_sha256") != man["html_sha256"]:
    fc = {"html_sha256": man["html_sha256"], "html": man["html"], "facts": {}, "claims": [], "verdict": "incomplete"}


def save():
    path.write_text(json.dumps(fc, ensure_ascii=False, indent=1))


if a.cmd == "start":
    save()
    print(f"{man['company']} - {man['html']}\nHeadline facts to verify independently ({len(man['headline_facts'])}):\n")
    for k in man["headline_facts"]:
        f = ev["facts"][k]
        where = {"source": lambda: ev["sources"][f["source"]]["url"],
                 "observation": lambda: f["observed"]["url"],
                 "measurement": lambda: next(m["url"] + f" ({m['mode']}, field {f['field']})" for m in ev["measurements"] if m["id"] == f["measurement"]),
                 "derived": lambda: "derived from " + ", ".join(f["from"])}[f["kind"]]()
        print(f"  {k}\n     deck says: {f['text']}\n     meaning:   {f['claim']}\n     kind:      {f['kind']}  ->  {where}\n")
    other = [k for k in man["facts_used"] if not k.startswith("m:") and k not in man["headline_facts"]]
    print(f"Other facts used ({len(other)}) - spot-check at least a third: {', '.join(other)}")
    print("\nAlso read the deck itself and check the non-numeric claims: platform attributions, "
          "'no X exists', what a visitor sees, quotes and their attribution.")
elif a.cmd == "record":
    if a.fact not in ev["facts"]:
        sys.exit(f"no fact {a.fact}")
    fc["facts"][a.fact] = {"status": a.status, "how": a.how, "url": a.url}
    save(); print(f"{a.fact}: {a.status}")
elif a.cmd == "claim":
    fc["claims"].append({"text": a.text, "status": a.status, "how": a.how})
    save(); print(f"claim recorded: {a.status}")
elif a.cmd == "finish":
    missing = [k for k in man["headline_facts"] if fc["facts"].get(k, {}).get("status") != "confirmed"]
    failed = [k for k, v in fc["facts"].items() if v["status"] == "failed"] + \
             [x["text"][:60] for x in fc["claims"] if x["status"] == "failed"]
    fc["verdict"] = "pass" if not missing and not failed else "fail"
    fc["checked_at"] = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    fc["checker"] = "researchino-fact-checker agent"
    save()
    print(f"verdict: {fc['verdict'].upper()}   ({len(fc['facts'])} facts and {len(fc['claims'])} claims checked)")
    if missing: print("  headline facts not confirmed:", ", ".join(missing))
    if failed:  print("  failed:", "; ".join(failed))
    sys.exit(0 if fc["verdict"] == "pass" else 1)
