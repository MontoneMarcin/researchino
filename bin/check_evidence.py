#!/usr/bin/env python3
"""Fail a deck that contains a figure with no evidence behind it. Exits 1 on any error.

  bin/check_evidence.py decks/<slug>            (checks the deck built in decks/<slug>/out/)
  bin/check_evidence.py decks/<slug> --strict   (also flags bare integers of 10 and under)

What it checks, reading the built HTML independently of the build:
  1. The evidence file is consistent: every fact has a source, measurement, observation or
     derivation; measured facts agree with the measurement; headline facts were re-checked.
  2. Every figure wrapped by the kit (<span data-ev="...">) points at a real entry and still
     shows that entry's text. Unusable measurements (bot-challenge page, unstable runs) fail.
  3. Every other number in the visible text is flagged as UNTRACED, unless it is a date, a year,
     a house constant (kit/constants.json), a registered name (bin/evidence.py name), inside
     <code>, or inside a block the kit wrote itself (method note, source list).
  4. No links, no "Lighthouse score" / "PageSpeed score", no leftover [[placeholders]].
It also lists what is judgement rather than data (matrix scores, pressure map, radar) and any
hand-written chart code, so the reviewer knows where to look.
"""
import sys, json, re, hashlib, html as _html
from html.parser import HTMLParser
from _common import ROOT, deck_dir
from kit.evidence import Evidence, EvidenceError

CONST = json.loads((ROOT / "kit" / "constants.json").read_text(encoding="utf-8"))
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
VOID = {"br", "img", "hr", "meta", "link", "input", "col", "wbr", "source"}
SKIP_TAGS = {"script", "style", "code", "title", "head"}
SKIP_CLASSES = {"challenge-num"}


class Scan(HTMLParser):
    """Collects (data-ev id, text) pairs and the visible text that sits outside any of them."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # (tag, mode) where mode is None | 'skip' | 'ev:<id>' | 'exempt'
        self.ev_spans, self.free, self.links, self.exempt_blocks = [], [], 0, 0
        self._cur = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a":
            self.links += 1
        if tag in VOID:
            if tag == "br":
                self.free.append(" ")
            return
        mode = None
        if tag in SKIP_TAGS or SKIP_CLASSES & set((a.get("class") or "").split()):
            mode = "skip"
        elif "data-ev" in a:
            mode = "ev:" + a["data-ev"]
            self._cur = [a["data-ev"], ""]
        elif "data-ev-exempt" in a:
            mode = "exempt"
            self.exempt_blocks += 1
        self.stack.append((tag, mode))

    def handle_endtag(self, tag):
        while self.stack:
            t, mode = self.stack.pop()
            if mode and mode.startswith("ev:") and self._cur:
                self.ev_spans.append(tuple(self._cur)); self._cur = None
            if t == tag:
                break
        self.free.append(" ")

    def handle_data(self, data):
        modes = [m for _, m in self.stack if m]
        if any(m.startswith("ev:") for m in modes):
            if self._cur:
                self._cur[1] += data
        elif not modes:
            self.free.append(data)


def norm(x):
    """Compare as a reader sees it: tags dropped, entities decoded, whitespace collapsed."""
    return re.sub(r"[\s\u00a0]+", " ", _html.unescape(re.sub(r"<[^>]+>", "", x))).strip()


def untraced(text, names, strict):
    text = text.replace("\u00a0", " ")
    for phrase in sorted(list(names) + CONST["allowed_phrases"], key=len, reverse=True):
        text = text.replace(phrase, " ")
    text = re.sub(rf"\b\d{{1,2}} (?:{MONTHS}) \d{{4}}\b", " ", text)
    text = re.sub(rf"\b(?:{MONTHS}) \d{{4}}\b", " ", text)
    text = re.sub(r"(?<![\w.,])(?:19|20)\d{2}(?![\w.,]*\d)", " ", text)
    out = []
    for mo in re.finditer(r"\d+(?:[.,]\d+)*", text):
        s, e = mo.span()
        before, after = text[s - 1:s], text[e:e + 1]
        if before.isalpha() or after.isalpha() or before in "-_/" and text[s - 2:s - 1].isalpha():
            continue                              # B2B, H1, sap-b2b-4: part of a word, not a figure
        tok = mo.group(0)
        if not strict and re.fullmatch(r"\d+", tok) and int(tok) <= 10:
            continue
        ctx = re.sub(r"\s+", " ", text[max(0, s - 45):e + 30]).strip()
        out.append((tok, ctx))
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__); raise SystemExit(2)
    strict = "--strict" in sys.argv
    d = deck_dir(args[0])
    ev = Evidence(d / "evidence.json")
    manifests = sorted((d / "out").glob("*.manifest.json"))
    if not manifests:
        sys.exit(f"no built deck in {d}/out - run bin/build.py first")
    errors, warnings = [], []
    for mf in manifests:
        man = json.loads(mf.read_text())
        raw = (mf.parent / man["html"]).read_text(encoding="utf-8")
        if hashlib.sha256(raw.encode("utf-8")).hexdigest() != man["html_sha256"]:
            errors.append(f"{man['html']} was edited after the build - rebuild from deck.py instead of editing HTML")
        errors += ev.problems()

        sc = Scan(); sc.feed(raw)
        for ref, shown in sc.ev_spans:
            try:
                want = ev.text(ref)
            except EvidenceError as e:
                errors.append(f"[[{ref}]]: {e}"); continue
            if norm(shown) != norm(want):
                errors.append(f"[[{ref}]] shows '{shown.strip()}' but the evidence file says '{want}'")

        for tok, ctx in untraced("".join(sc.free), ev.d["names"], strict):
            errors.append(f"UNTRACED figure '{tok}'  …{ctx}…")
        if sc.links:
            errors.append(f"{sc.links} <a> elements - expected 0")
        low = raw.lower()
        errors += [f"forbidden phrase: '{p}' - attribute the method, not a score"
                   for p in CONST["forbidden_phrases"] if p.lower() in low]
        if re.search(r"\[\[[A-Za-z0-9_:.\-]+\]\]", re.sub(r"<script\b.*?</script>", "", raw, flags=re.S)):
            errors.append("leftover [[placeholder]] in the output")
        for c in man["charts"]:
            if c.get("custom_js"):
                warnings.append(f"chart {c['id']} is hand-written - check its numbers against the evidence file by eye")
        warnings += man.get("warnings", [])

        print(f"{man['html']}")
        print(f"  evidence references: {len(sc.ev_spans)}  ({len(set(r for r, _ in sc.ev_spans))} distinct) | "
              f"kit-written blocks exempt: {sc.exempt_blocks} | headline facts: {len(man['headline_facts'])}")
        print("  judgement, not data: " + ("; ".join(man["judgement"]) or "none"))
    for w in dict.fromkeys(warnings):
        print("  warning:", w)
    errors = list(dict.fromkeys(errors))
    if errors:
        print(f"\nFAILED - {len(errors)} problem(s):")
        for e in errors:
            print("  -", e)
        print("\nFix by adding the figure to the evidence file (bin/evidence.py fact ...) and writing [[id]] "
              "in deck.py,\nor by registering an identifier (bin/evidence.py name ...). Never by rewording to hide it.")
    else:
        print("\nPASSED - every figure in the deck traces to the evidence file")
    (d / "out" / "evidence_check.json").write_text(json.dumps(
        {"ok": not errors, "errors": errors, "html_sha256": man["html_sha256"]}, indent=1))
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
