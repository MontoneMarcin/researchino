# -*- coding: utf-8 -*-
"""The evidence file: one JSON per deck holding every source, measurement and fact.

A figure reaches a deck only through this file. Authors write [[fact_id]] or
[[m:<measurement id>:<field>]] in deck text; the kit swaps in the stored text and wraps it in
<span data-ev="...">. bin/check_evidence.py then fails the deck if a figure appears outside
such a span, or if the span points at nothing.

Fact kinds
  source       taken from a published source      -> needs "source": <source id>
  measurement  read from a measure.py run         -> needs "measurement": <id>, "field": <field>
  observation  seen in a rendered page / header   -> needs "observed": {"url", "how", "at"}
  derived      calculated from other facts        -> needs "from": [fact ids], "calc": "how"
"""
import json, pathlib, datetime, re

KINDS = ("source", "measurement", "observation", "derived")
PLACEHOLDER = re.compile(r"\[\[([A-Za-z0-9_:.\-]+)\]\]")

# field -> (how to read the raw value, how to print it)
FIELDS = {
    "cls":         (lambda m: m.get("cls"),                       lambda v: f"{v:.3f}"),
    "weight":      (lambda m: _div(m.get("transfer_bytes"), 1e6), lambda v: f"{v:.2f} MB" if v >= 0.1 else f"{v * 1000:.0f} KB"),
    "ttfb":        (lambda m: m.get("ttfb"),                      lambda v: f"{v:,.0f} ms"),
    "lcp":         (lambda m: _div(m.get("lcp"), 1000),           lambda v: f"{v:.1f} s"),
    "requests":    (lambda m: m.get("requests"),                  lambda v: f"{v:,.0f}"),
    "dom":         (lambda m: m.get("dom"),                       lambda v: f"{v:,.0f}"),
    "axe":         (lambda m: (m.get("axe") or {}).get("total"),  lambda v: f"{v:.0f}"),
    "axe_serious": (lambda m: (m.get("axe") or {}).get("serious"), lambda v: f"{v:.0f}"),
    "axe_nodes":   (lambda m: (m.get("axe") or {}).get("nodes"),  lambda v: f"{v:,.0f}"),
}


def _div(v, d):
    return None if v is None else v / d


def today():
    return datetime.date.today().isoformat()


class EvidenceError(Exception):
    pass


class Evidence:
    def __init__(self, path):
        self.path = pathlib.Path(path)
        if self.path.exists():
            self.d = json.loads(self.path.read_text(encoding="utf-8"))
        else:
            self.d = {}
        for k, v in (("company", ""), ("research_date", today()), ("researcher", ""),
                     ("names", []), ("sources", {}), ("measurements", []), ("probes", []),
                     ("fingerprints", []), ("facts", {})):
            self.d.setdefault(k, v)
        self.used = []          # ids resolved during a build, in order

    # ---------- storage
    def save(self):
        self.path.write_text(json.dumps(self.d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def _next_id(self, prefix, existing):
        n = 1
        while f"{prefix}{n}" in existing:
            n += 1
        return f"{prefix}{n}"

    def add_source(self, url, title, publisher="", accessed=None, note="", sid=None):
        sid = sid or self._next_id("s", self.d["sources"])
        self.d["sources"][sid] = {"url": url, "title": title, "publisher": publisher,
                                  "accessed": accessed or today(), "note": note}
        return sid

    def add_measurement(self, m):
        ids = {x["id"] for x in self.d["measurements"]}
        m = dict(m, id=self._next_id("m", ids))
        self.d["measurements"].append(m)
        return m["id"]

    def add_fact(self, fid, text, kind, claim, value=None, headline=False, rechecked=False, **ref):
        if kind not in KINDS:
            raise EvidenceError(f"kind must be one of {KINDS}")
        f = {"text": text, "kind": kind, "claim": claim, "headline": bool(headline),
             "rechecked": bool(rechecked)}
        if value is not None:
            f["value"] = value
        f.update({k: v for k, v in ref.items() if v not in (None, "")})
        self.d["facts"][fid] = f
        return fid

    # ---------- lookups
    def measurement(self, mid):
        for m in self.d["measurements"]:
            if m["id"] == mid:
                return m
        raise EvidenceError(f"no measurement '{mid}' in {self.path.name}")

    def best(self, url, mode):
        """Latest usable measurement for url+mode (not an error, not a bot-challenge page)."""
        hits = [m for m in self.d["measurements"]
                if m.get("url") == url and m.get("mode") == mode and measurement_problem(m) is None]
        if not hits:
            why = [measurement_problem(m) for m in self.d["measurements"]
                   if m.get("url") == url and m.get("mode") == mode]
            if why:
                raise EvidenceError(f"no usable {mode} measurement for {url}: {why[-1]}")
            raise EvidenceError(f"no {mode} measurement for {url} - run bin/measure.py")
        return hits[-1]

    def measure_text(self, mid, field):
        if field not in FIELDS:
            raise EvidenceError(f"unknown measurement field '{field}' (have: {', '.join(FIELDS)})")
        m = self.measurement(mid)
        prob = measurement_problem(m)
        if prob:
            raise EvidenceError(f"measurement {mid} cannot be published: {prob}")
        v = FIELDS[field][0](m)
        if v is None:
            raise EvidenceError(f"measurement {mid} has no value for '{field}'")
        return FIELDS[field][1](v)

    def fact(self, fid):
        try:
            return self.d["facts"][fid]
        except KeyError:
            raise EvidenceError(
                f"no fact '{fid}' in {self.path.name}. Add it with bin/evidence.py fact ... "
                f"- a figure with no evidence entry cannot go in a deck.") from None

    def value(self, fid):
        f = self.fact(fid)
        if "value" not in f:
            raise EvidenceError(f"fact '{fid}' has no numeric \"value\" - charts need one")
        self.used.append(fid)
        return f["value"]

    def text(self, ref):
        """Display text for [[ref]] - a fact id, or m:<measurement id>:<field>."""
        if ref.startswith("m:"):
            try:
                _, mid, field = ref.split(":")
            except ValueError:
                raise EvidenceError(f"bad measurement reference [[{ref}]] - use [[m:m3:weight]]") from None
            return self.measure_text(mid, field)
        return self.fact(ref)["text"]

    # ---------- substitution
    def resolve(self, s, plain=False):
        """Replace every [[ref]] in s. plain=True for places that cannot hold a span (<title>)."""
        if s is None:
            return ""

        def sub(mo):
            ref = mo.group(1)
            t = self.text(ref)
            self.used.append(ref)
            return t if plain else f'<span data-ev="{ref}">{t}</span>'
        return PLACEHOLDER.sub(sub, str(s))

    # ---------- validation (shared by the build and by bin/check_evidence.py)
    def problems(self):
        out = []
        for sid, s in self.d["sources"].items():
            if not s.get("url") or not s.get("accessed"):
                out.append(f"source {sid}: needs a url and an accessed date")
        for fid, f in self.d["facts"].items():
            out += [f"fact {fid}: {p}" for p in self._fact_problems(f)]
        return out

    def _fact_problems(self, f):
        out = []
        kind = f.get("kind")
        if not f.get("text"):
            out.append("no text")
        if not f.get("claim"):
            out.append("no claim (one sentence saying what the figure means)")
        if kind not in KINDS:
            return out + [f"kind must be one of {KINDS}"]
        if kind == "source":
            if f.get("source") not in self.d["sources"]:
                out.append(f"source '{f.get('source')}' is not in sources")
        elif kind == "measurement":
            try:
                shown = self.measure_text(f.get("measurement"), f.get("field"))
            except EvidenceError as e:
                out.append(str(e))
            else:
                a, b = first_number(f.get("text", "")), first_number(shown)
                if a is None or b is None or abs(a - b) > max(0.051, abs(b) * 0.005) \
                        or f.get("text", "").split()[-1:] != shown.split()[-1:] and len(shown.split()) > 1:
                    out.append(f"text '{f.get('text')}' does not match the measurement ({shown})")
        elif kind == "observation":
            o = f.get("observed") or {}
            if not (o.get("url") and o.get("how") and o.get("at")):
                out.append('observation needs "observed": {"url", "how", "at"}')
        elif kind == "derived":
            src = f.get("from") or []
            if not src or not f.get("calc"):
                out.append('derived needs "from": [fact ids] and "calc"')
            out += [f"derived from unknown fact '{x}'" for x in src if x not in self.d["facts"]]
        if f.get("headline") and not f.get("rechecked"):
            out.append("headline fact not re-checked - verify it a second time, then set rechecked")
        return out


def measurement_problem(m):
    """Why a measurement must not be published, or None."""
    if m.get("error"):
        return f"run failed: {m['error']}"
    if m.get("challenge_suspected") and not m.get("confirmed"):
        return ("looks like a bot-challenge or error page "
                f"(status {m.get('status')}, title {m.get('title')!r}) - re-measure with --headed")
    if m.get("stable") is False and not m.get("confirmed"):
        return ("repeat runs disagreed on page weight - re-measure, find out why, then "
                "bin/evidence.py confirm <id> --note '...'")
    return None


def first_number(s):
    mo = re.search(r"-?\d[\d,]*(?:\.\d+)?", s or "")
    return float(mo.group(0).replace(",", "")) if mo else None
