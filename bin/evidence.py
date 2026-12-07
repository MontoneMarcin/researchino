#!/usr/bin/env python3
"""Record sources and facts in a deck's evidence file, and inspect it.

  bin/evidence.py source  decks/<slug> --url URL --title "..." [--publisher "..."] [--note "..."]
  bin/evidence.py fact    decks/<slug> ID --text "EUR 5.16 billion" --claim "Group turnover, business year 2025"
                          --source s1                                   (published source)
                        | --measurement m7 --field weight               (measured; text is checked against it)
                        | --observed-url URL --how "response header x-powered-by"   (seen in a page or header)
                        | --from a,b --calc "a minus b"                 (calculated)
                          [--value 5.16] [--headline] [--rechecked] [--quote "exact words from the source"]
  bin/evidence.py recheck decks/<slug> ID --note "how it was verified the second time"
  bin/evidence.py confirm decks/<slug> m7 --note "why this measurement is right despite the warning"
  bin/evidence.py name    decks/<slug> "Model 500" ["Product 365" ...]   (identifiers that contain digits)
  bin/evidence.py list    decks/<slug>
  bin/evidence.py check   decks/<slug>

A fact's --text is exactly what appears in the deck. --headline marks the figures the story
rests on: they must be re-checked before the deck builds, and the fact-checker verifies each.
"""
import argparse, sys
from _common import evidence_path
from kit.evidence import Evidence, measurement_problem, today


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("source"); s.add_argument("deck")
    s.add_argument("--url", required=True); s.add_argument("--title", required=True)
    s.add_argument("--publisher", default=""); s.add_argument("--note", default=""); s.add_argument("--accessed")
    f = sub.add_parser("fact"); f.add_argument("deck"); f.add_argument("id")
    f.add_argument("--text", required=True); f.add_argument("--claim", required=True)
    f.add_argument("--source"); f.add_argument("--measurement"); f.add_argument("--field")
    f.add_argument("--observed-url"); f.add_argument("--how"); f.add_argument("--from", dest="frm"); f.add_argument("--calc")
    f.add_argument("--value", type=float); f.add_argument("--quote", default="")
    f.add_argument("--headline", action="store_true"); f.add_argument("--rechecked", action="store_true")
    for name in ("recheck", "confirm"):
        x = sub.add_parser(name); x.add_argument("deck"); x.add_argument("id"); x.add_argument("--note", required=True)
    n = sub.add_parser("name"); n.add_argument("deck"); n.add_argument("names", nargs="+")
    for name in ("list", "check"):
        sub.add_parser(name).add_argument("deck")
    a = ap.parse_args()
    ev = Evidence(evidence_path(a.deck))

    if a.cmd == "source":
        sid = ev.add_source(a.url, a.title, a.publisher, a.accessed, a.note)
        ev.save(); print(f"added source {sid}")
    elif a.cmd == "fact":
        if a.source:
            kind, ref = "source", {"source": a.source}
        elif a.measurement:
            kind, ref = "measurement", {"measurement": a.measurement, "field": a.field}
        elif a.observed_url:
            kind, ref = "observation", {"observed": {"url": a.observed_url, "how": a.how, "at": today()}}
        elif a.frm:
            kind, ref = "derived", {"from": a.frm.split(","), "calc": a.calc}
        else:
            sys.exit("a fact needs --source, --measurement, --observed-url or --from")
        ev.add_fact(a.id, a.text, kind, a.claim, value=a.value, headline=a.headline,
                    rechecked=a.rechecked, quote=a.quote, **ref)
        probs = ev._fact_problems(ev.d["facts"][a.id])
        hard = [p for p in probs if "re-checked" not in p]
        if hard:
            sys.exit("not saved: " + "; ".join(hard))
        ev.save(); print(f"added fact {a.id}: [[{a.id}]] -> {a.text}" + ("   (headline: re-check before build)" if probs else ""))
    elif a.cmd == "recheck":
        fct = ev.fact(a.id); fct["rechecked"] = True; fct["recheck_note"] = a.note
        ev.save(); print(f"{a.id} marked re-checked")
    elif a.cmd == "confirm":
        m = ev.measurement(a.id); m["confirmed"] = True; m["confirm_note"] = a.note
        ev.save(); print(f"{a.id} confirmed")
    elif a.cmd == "name":
        ev.d["names"] = sorted(set(ev.d["names"]) | set(a.names)); ev.save(); print("names:", ", ".join(ev.d["names"]))
    elif a.cmd == "list":
        print(f"{ev.d['company']}  (research date {ev.d['research_date']})\n\nsources")
        for k, s_ in ev.d["sources"].items():
            print(f"  {k:<5} {s_['title'][:60]:<60} {s_['url'][:60]}")
        print("\nmeasurements")
        for m in ev.d["measurements"]:
            st = measurement_problem(m)
            print(f"  {m['id']:<5} {m['mode']:<7} {m['url'][:50]:<50} " +
                  (f"UNUSABLE: {st[:60]}" if st else f"{m['transfer_bytes']/1e6:.2f} MB  cls {m['cls']:.3f}  axe {m['axe']['total']}"))
        print("\nfacts")
        for k, f_ in ev.d["facts"].items():
            flag = ("H" if f_.get("headline") else " ") + ("R" if f_.get("rechecked") else " ")
            print(f"  [{flag}] {k:<28} {f_['text'][:28]:<28} {f_['kind']:<12} {f_.get('claim','')[:50]}")
    elif a.cmd == "check":
        probs = ev.problems()
        print("\n".join(probs) if probs else "evidence file is consistent")
        sys.exit(1 if probs else 0)


if __name__ == "__main__":
    main()
