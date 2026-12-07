# -*- coding: utf-8 -*-
"""Deck: the one object a deck file talks to.

    from kit import Deck, charts
    d = Deck(__file__)                       # loads evidence.json next to the deck file
    d.header(...); d.executive_summary(...); ...; d.build()

Each method is one section of the house structure. You pass content - sentences, rows,
fact ids - and the kit writes the HTML. Any figure in any string is written as [[fact_id]]
or [[m:<measurement id>:<field>]]; typing the number itself fails bin/check_evidence.py.

build() refuses to write a deck whose structure is wrong (missing section, wrong order,
five takeaways instead of six, no "What Is Notably Not a Problem", a link in the body).
"""
import json, os, pathlib, hashlib, datetime, re, html as _html
from . import shell, charts as _charts
from .evidence import Evidence, EvidenceError, FIELDS

KIT_VERSION = "1.0.0"
HERE = pathlib.Path(__file__).resolve().parent
BRAND_NAME = _html.escape(shell.BRAND["name"])
CONST = json.loads((HERE / "constants.json").read_text(encoding="utf-8"))

FULL_ORDER = ["executive-summary", "intro-strip", "narrative-spine", "market", "estate",
              "performance", "benchmark", "opportunity", "takeaways", "validation", "sources"]
SNAP_ORDER = ["summary", "intro-strip", "findings", "measured", "next"]
HORIZONS = ["Days", "Weeks", "1–2 quarters", "2–4 quarters"]
LABELS = {"Leads": "ok", "Strong": "ok", "Unique": "ok", "Gap": "gap", "Open": ""}
DEFAULT_COLUMNS = [("Layout shift<br>(mobile)", "cls", "mobile"),
                   ("Page weight<br>(mobile)", "weight", "mobile"),
                   ("Page weight<br>(desktop)", "weight", "desktop"),
                   ("Server response<br>(desktop)", "ttfb", "desktop"),
                   ("Accessibility failures<br>(mobile / desktop)", "axe", "both")]


class DeckError(Exception):
    pass


def _date(iso):
    d = datetime.date.fromisoformat(iso[:10])
    return f"{d.day} {d.strftime('%B %Y')}"


def _cls(field, value):
    t = CONST["thresholds"].get(field)
    if not t or value is None:
        return ""
    if value <= t["good_max"]:
        return "ps-good"
    if value >= t["bad_min"]:
        return "ps-bad"
    return "ps-mid"


class Deck:
    def __init__(self, deck_file, kind="full", evidence=None):
        if kind not in ("full", "snapshot"):
            raise DeckError("kind must be 'full' or 'snapshot'")
        self.kind = kind
        self.dir = pathlib.Path(deck_file).resolve().parent
        self.ev = Evidence(evidence or self.dir / "evidence.json")
        self.company = self.ev.d.get("company") or self.dir.name
        self.parts, self.charts, self.judgement, self.measurements_used = [], [], [], []
        self._head = None
        self._flags = {}

    # ------------------------------------------------------------------ helpers
    def r(self, s):
        return self.ev.resolve(s)

    def _ps(self, paras, style=""):
        if isinstance(paras, str):
            paras = [paras]
        st = f' style="{style}"' if style else ""
        return "\n".join(f"<p{st}>{self.r(p)}</p>" for p in paras)

    def _ul(self, items):
        return "<ul>\n" + "\n".join(f"  <li>{self.r(i)}</li>" for i in items) + "\n</ul>"

    def _add(self, sid, html):
        self.parts.append((sid, html))

    def _section(self, sid, h2, inner):
        self._add(sid, f'<section id="{sid}">\n  <div class="container">\n    <h2>{self.r(h2)}</h2>\n{inner}\n  </div>\n</section>')

    def _card(self, label, body):
        body = self._ul(body) if isinstance(body, (list, tuple)) else f'<p style="margin-bottom:0;">{self.r(body)}</p>'
        return f'<div class="stack-card">\n  <div class="stack-card-label">{self.r(label)}</div>\n  {body}\n</div>'

    def _callout(self, title, paras, style=""):
        st = f' style="{style}"' if style else ""
        return f'<div class="callout"{st}>\n  <h3>{self.r(title)}</h3>\n{self._ps(paras)}\n</div>'

    def _chart(self, c):
        self.charts.append(c)
        if c.record.get("judgement"):
            self.judgement.append(f"chart {c.id} ({c.record['type']})")
        return c.block

    # ------------------------------------------------------------------ header
    def header(self, *, h1_lines, em_line, subtitle, logo=None, wordmark=None, logo_height=24,
               label=None):
        """h1_lines: 1-2 short lines; em_line: the closing emphasised line; subtitle: one
        paragraph. logo: SVG file next to the deck (white, namespaced classes), or wordmark."""
        if not 1 <= len(h1_lines) <= 2:
            raise DeckError("h1 is 2-3 short lines in total: 1-2 h1_lines plus em_line")
        closing = "Based entirely on publicly available information and external measurement."
        if not subtitle.rstrip().endswith(closing):
            subtitle = subtitle.rstrip() + " " + closing
        if logo:
            svg = (self.dir / logo).read_text(encoding="utf-8").strip()
            svg = re.sub(r'<\?xml[^>]*\?>', '', svg)
            svg = re.sub(r'(<svg\b[^>]*?)\s(?:width|height)="[^"]*"', r'\1', svg)
            svg = re.sub(r'(<svg\b[^>]*?)\s(?:width|height)="[^"]*"', r'\1', svg)
            if re.search(r'class="(cls|st)-?\d', svg):
                raise DeckError(f"{logo} uses generic class names (cls-1, st0) - namespace them before embedding")
            client = svg.replace("<svg", f'<svg class="client-logo" style="height:{logo_height}px"', 1)
        else:
            client = f'<span class="client-wordmark">{wordmark or self.company.upper()}</span>'
        default_label = shell.BRAND["full_label" if self.kind == "full" else "snapshot_label"]
        self._head = dict(h1="<br>".join([self.r(x) for x in h1_lines] + [f"<em>{self.r(em_line)}</em>"]),
                          subtitle=self.r(subtitle), client_logo=client, label=label or default_label)

    # ------------------------------------------------------------------ full deck sections
    def executive_summary(self, *, paras, verified, measured, start, fourth):
        """paras: two framing paragraphs. verified / measured: lists of concrete observations,
        no adjectives. start: 'Where We Would Start'. fourth: (label, text), client-specific."""
        if len(paras) != 2:
            raise DeckError("executive summary takes exactly two framing paragraphs")
        cards = "\n".join([self._card("What We Verified", list(verified)),
                           self._card("What We Measured", list(measured)),
                           self._card("Where We Would Start", start),
                           self._card(fourth[0], fourth[1])])
        self._section("executive-summary", "Executive Summary",
                      self._ps(paras, "max-width:780px;") +
                      f'\n<div class="stack-grid" style="grid-template-columns:1fr 1fr;">\n{cards}\n</div>')

    def intro_strip(self, stats):
        """stats = three (number, label) pairs - the three numbers that carry the angle."""
        if len(stats) != 3:
            raise DeckError("the intro strip carries exactly three stats")
        for num, _ in stats:
            if re.search(r"\d", re.sub(r"\[\[.*?\]\]", "", num)):
                raise DeckError(f"stat '{num}' is typed by hand - use a [[fact_id]]")
        blocks = "\n".join(f'<div class="stat-block">\n  <div class="stat-num">{self.r(n)}</div>\n'
                           f'  <div class="stat-label">{self.r(l)}</div>\n</div>' for n, l in stats)
        self._add("intro-strip", f'<div class="intro-strip">\n  <div class="container">\n{blocks}\n  </div>\n</div>')

    def three_acts(self, acts):
        """acts = three (act name, title, description): the achievement, the gap, the forcing event."""
        if len(acts) != 3:
            raise DeckError("the story has three acts")
        blocks = "\n".join(
            f'<div class="act-block">\n  <div class="act-num">Act {n} &mdash; {self.r(a[0])}</div>\n'
            f'  <div class="act-title">{self.r(a[1])}</div>\n  <div class="act-desc">{self.r(a[2])}</div>\n</div>'
            for n, a in zip(("I", "II", "III"), acts))
        self._add("narrative-spine",
                  '<div class="narrative-spine">\n  <div class="container">\n    <div class="spine-inner">\n'
                  '      <div class="spine-label">The Story<br>in Three Acts</div>\n'
                  f'      <div class="spine-acts">\n{blocks}\n      </div>\n    </div>\n  </div>\n</div>')

    def market(self, *, h2, left, quote, why_now, position, chart_left, chart_right):
        """left: paragraphs on market size and growth. quote: (text, attribution) from the
        client's own material. why_now / position: paragraphs. chart_*: charts.bar(...) etc."""
        q = (f'<div class="pull-quote">\n  {self.r(quote[0])}\n  <cite>{self.r(quote[1])}</cite>\n</div>')
        inner = (f'<div class="two-col">\n  <div>\n{self._ps(left)}\n{q}\n  </div>\n  <div>\n'
                 f'    <h3 style="margin-top:0;">Why Now</h3>\n{self._ps(why_now)}\n'
                 f'    <h3>{_html.escape(self.company)}&rsquo;s Position Today</h3>\n{self._ps(position)}\n  </div>\n</div>\n'
                 f'<div class="charts-row">\n{self._chart(chart_left)}\n{self._chart(chart_right)}\n</div>')
        self._section("market", h2, inner)

    def estate(self, *, h2, tags, channels, note):
        """tags: [(text, accent?)] confirmed stack. channels: [(channel, platform, observed)].
        note: (title, paragraphs) - the single most telling detail."""
        t = "\n".join(f'<span class="tag{" accent" if a else ""}">{self.r(x)}</span>' for x, a in tags)
        rows = "\n".join(f'<tr><td class="name">{self.r(c)}</td><td>{self.r(p)}</td><td>{self.r(o)}</td></tr>'
                         for c, p, o in channels)
        inner = (f'<div class="tag-list">\n{t}\n</div>\n<h3 style="margin-top:56px;">Channel Map</h3>\n'
                 '<table class="channel-table">\n<thead><tr><th>Channel</th><th>Platform</th><th>What We Observed</th></tr></thead>\n'
                 f'<tbody>\n{rows}\n</tbody>\n</table>\n'
                 f'<div class="note-box">\n  <h3>{self.r(note[0])}</h3>\n{self._ps(note[1])}\n</div>')
        self._section("estate", h2, inner)

    # ---- measured table, shared by full deck and snapshot
    def perf_table(self, rows, columns=None, allow_missing=False, extra_note="", allow_mixed_modes=False):
        """rows = [(label, url)]. Every cell is read from the evidence file's measurements for
        that URL; nothing is typed. Colour coding follows kit/constants.json thresholds."""
        columns = columns or DEFAULT_COLUMNS
        used = []

        def cell(url, field, mode):
            try:
                if mode == "both":
                    ms = [self.ev.best(url, "mobile"), self.ev.best(url, "desktop")]
                else:
                    ms = [self.ev.best(url, mode)]
            except EvidenceError:
                if allow_missing:
                    return "<td>&mdash;</td>"
                raise
            used.extend(ms)
            spans, worst = [], ""
            for m in ms:
                ref = f"m:{m['id']}:{field}"
                spans.append(self.r(f"[[{ref}]]"))
                c = _cls(field, FIELDS[field][0](m))
                worst = max(worst, c, key=lambda x: ["", "ps-good", "ps-mid", "ps-bad"].index(x))
            return f'<td class="{worst}">{" / ".join(spans)}</td>'

        head = "<th>Surface</th>" + "".join(f"<th>{c[0]}</th>" for c in columns)
        body = "\n".join(f'<tr><td class="ps-dn">{self.r(label)}</td>' +
                         "".join(cell(url, f, mode) for _, f, mode in columns) + "</tr>"
                         for label, url in rows)
        self.measurements_used += used
        modes = {bool(m.get("headed")) for m in used}
        if len(modes) > 1 and not allow_mixed_modes:
            raise DeckError("the table mixes headed and headless measurements - the client and its rivals "
                            "must be measured under identical conditions; re-run bin/measure.py --headed on all of them")
        dates = sorted({m["at"][:10] for m in used})
        when = _date(dates[0]) if len(dates) == 1 else f"between {_date(dates[0])} and {_date(dates[-1])}"
        browser = ("Chromium via Playwright in a headed browser, because at least one site here rejects "
                   "headless browsers, so every surface was measured the same way"
                   if modes == {True} else "headless Chromium via Playwright")
        t = CONST["thresholds"]["cls"]
        note = (f"Measured on {when} in {browser}, at mobile (390 px) and desktop (1,440 px) viewports, with "
                f"accessibility rules evaluated by axe-core 4.10.2. Accessibility failures are distinct axe-core "
                f"rule violations. Page weight is the encoded bytes received over the network, recorded through the "
                f"Chrome DevTools Protocol seven seconds after the load event. Layout shift at or below "
                f"{t['good_max']:.2f} is good and {t['bad_min']:.2f} or above is poor. Server response is time to "
                f"first byte and is indicative. We checked that no measured page was a bot-challenge page.")
        return (f'<div class="ps-wrap">\n<table class="ps-tbl">\n<thead><tr>{head}</tr></thead>\n<tbody>\n{body}\n</tbody>\n</table>\n</div>\n'
                f'<p class="table-note"><span data-ev-exempt="method">{note}</span> {self.r(extra_note)}</p>')

    def performance(self, *, h2, table, says, not_a_problem):
        """table: self.perf_table(...). says: three short 'what the numbers say' paragraphs.
        not_a_problem: paragraphs on what the client does well - required, and it must be honest."""
        if len(says) != 3:
            raise DeckError("'What the numbers say' is three short paragraphs")
        self._flags["not_a_problem"] = bool(not_a_problem)
        inner = (f'{table}\n<h3>What the numbers say</h3>\n{self._ps(says)}\n'
                 + self._callout("What Is Notably Not a Problem", not_a_problem))
        self._section("performance", h2, inner)

    # ---- benchmark matrix, shared
    def _matrix(self, rivals, rows, reading, n_rows):
        if len(rows) != n_rows:
            raise DeckError(f"the benchmark matrix has {n_rows} dimensions, got {len(rows)}")
        if not 2 <= len(rivals) <= 5:
            raise DeckError("benchmark against 2-5 named rivals")
        trs = []
        for row in rows:
            dim, sub, own, rs, label = row[:5]
            if len(rs) != len(rivals) or not all(1 <= x <= 5 for x in [own] + list(rs)):
                raise DeckError(f"row '{dim}': one 1-5 score per rival")
            if label not in LABELS:
                raise DeckError(f"row '{dim}': label must be one of {list(LABELS)}")
            trs.append(shell.bench_row(self.r(dim), self.r(sub), own, rs, label, LABELS[label]))
        self.judgement.append("benchmark matrix scores (1-5, the author's analysis)")
        ths = "".join(f"<th>{_html.escape(x)}</th>" for x in rivals)
        return ('<div class="tag-list" style="margin-bottom:20px;">\n<span class="tag">5 dots = best in class</span>\n'
                '<span class="tag">1 dot = significant gap</span>\n'
                f'<span class="tag accent">Highlighted column = {_html.escape(self.company)}</span>\n</div>\n'
                '<div class="bench-wrap">\n<table class="bench-matrix">\n<thead><tr><th style="min-width:200px">Dimension</th>'
                f'<th class="accent-col">{_html.escape(self.company)}</th>{ths}</tr></thead>\n<tbody>\n'
                + "\n".join(trs) + '\n</tbody>\n</table>\n</div>\n'
                f'<div class="bench-note">\n  <strong>Reading this:</strong> {self.r(reading)}\n</div>')

    SCORE_NOTE = ("Scores reflect observed capability, measured performance and publicly visible features. "
                  f"This is {BRAND_NAME}&rsquo;s analysis, not internal data from any of these companies.")

    def benchmark(self, *, h2, pressure, rivals, rows, reading, radar_rivals=(0, 1)):
        """pressure: charts.bubble(...). rivals: column names. rows: nine of
        (dimension, sub-label, client score, [rival scores], label[, short name for the radar]).
        The radar is drawn from the same rows, so matrix and radar cannot disagree."""
        matrix = self._matrix(rivals, rows, reading, 9)
        dims = [(row[5] if len(row) > 5 else row[0]) for row in rows]
        series = [(self.company, [row[2] for row in rows])] + \
                 [(rivals[i], [row[3][i] for row in rows]) for i in radar_rivals]
        month = datetime.date.fromisoformat(self.ev.d["research_date"]).strftime("%B %Y")
        rad = _charts.radar(self.ev, "chart-radar", title=f"Capability Radar: {self.company} vs. Key Rivals",
                            subtitle=f'<span data-ev-exempt="method">Scores 1&ndash;5 across nine dimensions &mdash; {BRAND_NAME} analysis, {month}</span>',
                            dims=dims, series=series)
        inner = (f'{self._chart(pressure)}\n<h3 style="margin-top:56px;">How {_html.escape(self.company)} Stacks Up Against Key Rivals</h3>\n'
                 f'<p style="color:var(--gray-mid);margin-bottom:20px;">{self.SCORE_NOTE}</p>\n{matrix}\n{self._chart(rad)}')
        self._section("benchmark", h2, inner)

    def opportunity(self, rows, h2="Where the Opportunity Sits"):
        """rows = [(opportunity, horizon, detail)], ordered by horizon, not by size. Each
        detail says what the work is and why it is bounded."""
        last = 0
        trs = []
        for name, horizon, detail in rows:
            horizon = horizon.replace("-", "–")
            if horizon not in HORIZONS:
                raise DeckError(f"horizon must be one of {HORIZONS}")
            if HORIZONS.index(horizon) < last:
                raise DeckError("opportunities are ordered by horizon (Days first), not by size")
            last = HORIZONS.index(horizon)
            trs.append(f'<tr><td class="name">{self.r(name)}</td><td class="horizon">{horizon.replace("–", "&ndash;")}</td><td>{self.r(detail)}</td></tr>')
        self._section("opportunity", h2,
                      '<table class="gap-table">\n<thead><tr><th>Opportunity</th><th>Horizon</th><th>Detail</th></tr></thead>\n<tbody>\n'
                      + "\n".join(trs) + "\n</tbody>\n</table>")

    def _cards(self, cards, n):
        if len(cards) != n:
            raise DeckError(f"{n} findings, got {len(cards)}")
        out = []
        for i, c in enumerate(cards, 1):
            tags = "".join(f'<span class="tag">{_html.escape(t)}</span>' for t in (c[2] if len(c) > 2 else []))
            out.append(f'<div class="challenge-card">\n  <div class="challenge-num">{i:02d}</div>\n  <h3>{self.r(c[0])}</h3>\n'
                       f'  <p>{self.r(c[1])}</p>\n  <div class="challenge-tags">{tags}</div>\n</div>')
        return '<div class="challenges-grid">\n' + "\n".join(out) + "\n</div>"

    def takeaways(self, cards, h2="What This Analysis Concludes"):
        """cards = six (title, text, [tags]); the title states the finding."""
        self._section("takeaways", h2,
                      '<p style="max-width:640px;margin-top:16px;">Six findings, in the order we would discuss them.</p>\n'
                      + self._cards(cards, 6))

    def validation(self, *, questions, next_step, intro=None):
        """questions: eight things that cannot be confirmed from outside. next_step: paragraphs."""
        if len(questions) != 8:
            raise DeckError("the full deck asks eight validation questions")
        intro = intro or ("Everything above is built from public sources and external measurement. "
                          "Several of these answers would change the recommendation.")
        self._flags["questions"] = len(questions)
        lis = "\n".join(f"<li>{self.r(q)}</li>" for q in questions)
        self._section("validation", "What We Would Want<br>to Check With You",
                      f'<p style="max-width:720px;">{self.r(intro)}</p>\n<ol class="q-list">\n{lis}\n</ol>\n'
                      + self._callout("Proposed Next Step", next_step, "margin-top:48px;"))

    def _source_items(self, extra=()):
        ev = self.ev.d
        items = []
        for s in ev["sources"].values():
            pub = f"{s['publisher']}: " if s.get("publisher") else ""
            items.append(f"{_html.escape(pub + s['title'])} &mdash; <span>{_html.escape(s['url'])}</span> "
                         f"(accessed {_date(s['accessed'])})")
        if self.measurements_used:
            hosts = sorted({re.sub(r"^https?://", "", m["url"]).rstrip("/") for m in self.measurements_used})
            items.append(f"Performance and accessibility: {BRAND_NAME} measurement of " + _html.escape(", ".join(hosts)) +
                         " in Chromium via Playwright with axe-core 4.10.2, as described under the measured table.")
        if any(f.get("kind") == "observation" for f in ev["facts"].values()):
            items.append(f"Technical observations: response headers, redirect chains and rendered pages, "
                         f"observed by {BRAND_NAME} on or around {_date(ev['research_date'])}.")
        return items + [self.r(x) for x in extra]

    def sources(self, extra=()):
        """Written from the evidence file. extra: further lines if something is not captured there."""
        lis = "\n".join(f"<li>{i}</li>" for i in self._source_items(extra))
        self._section("sources", "Basis of This Analysis",
                      f'<ul class="source-list" data-ev-exempt="sources">\n{lis}\n</ul>')

    # ------------------------------------------------------------------ snapshot sections
    def summary(self, *, paras, verified, measured):
        """Snapshot. Two short paragraphs - the second closes on what the company plainly does
        well - then What We Verified / What We Measured, four or five concrete bullets each."""
        if len(paras) != 2:
            raise DeckError("the snapshot summary takes exactly two paragraphs")
        for name, lst in (("verified", verified), ("measured", measured)):
            if not 4 <= len(lst) <= 5:
                raise DeckError(f"'{name}' takes four or five bullets")
        self._flags["not_a_problem"] = True     # carried by the closing sentence of paragraph two, or by measured()
        cards = self._card("What We Verified", list(verified)) + "\n" + self._card("What We Measured", list(measured))
        self._section("summary", "Summary", self._ps(paras, "max-width:780px;") +
                      f'\n<div class="stack-grid" style="grid-template-columns:1fr 1fr;">\n{cards}\n</div>')

    def findings(self, cards, h2="What We Found"):
        """Snapshot. Five (title, two sentences of evidence, [tags])."""
        self._section("findings", h2, self._cards(cards, 5))

    def measured(self, *, h2, table, rivals, rows, reading, chart=None, not_a_problem=None):
        """Snapshot. One compact measured table (4-6 rows) and the six-dimension matrix.
        Optional: one chart under the table, and a 'What Is Notably Not a Problem' callout."""
        matrix = self._matrix(rivals, rows, reading, 6)
        extra = self._chart(chart) if chart else ""
        tail = self._callout("What Is Notably Not a Problem", not_a_problem) if not_a_problem else ""
        self._section("measured", h2,
                      f'{table}\n{extra}\n<h3 style="margin-top:56px;">How {_html.escape(self.company)} Stacks Up</h3>\n'
                      f'<p style="color:var(--gray-mid);margin-bottom:20px;">{self.SCORE_NOTE}</p>\n{matrix}\n{tail}')

    def practices(self, *, h2, intro, stats, cards, source_note):
        """Snapshot, optional, between measured() and next_steps(). Published UX research
        (Baymard and similar) tied to this deck's findings: three stats, four practices, and a
        source line. The stats are third-party figures, so each is a [[fact]] with a source."""
        if len(stats) != 3 or len(cards) != 4:
            raise DeckError("practices takes three stats and four practice cards")
        for num, _ in stats:
            if re.search(r"\d", re.sub(r"\[\[.*?\]\]", "", num)):
                raise DeckError(f"stat '{num}' is typed by hand - use a [[fact_id]]")
        blocks = "\n".join(f'<div class="stat-block">\n  <div class="stat-num">{self.r(n)}</div>\n'
                           f'  <div class="stat-label">{self.r(l)}</div>\n</div>' for n, l in stats)
        self._add("practices",
                  f'<section id="practices" style="border-bottom:none;padding-bottom:40px;">\n  <div class="container">\n    <h2>{self.r(h2)}</h2>\n'
                  f'    <p style="max-width:640px;margin-top:16px;">{self.r(intro)}</p>\n  </div>\n</section>\n'
                  f'<div class="intro-strip">\n  <div class="container">\n{blocks}\n  </div>\n</div>\n'
                  f'<section id="practices-detail">\n  <div class="container">\n{self._cards(cards, 4)}\n'
                  f'    <p class="table-note" style="margin-top:24px;">{self.r(source_note)}</p>\n  </div>\n</section>')

    def next_steps(self, *, questions, next_step):
        """Snapshot. Three questions that would change the recommendation; two-sentence next step."""
        if len(questions) != 3:
            raise DeckError("the snapshot asks three questions")
        self._flags["questions"] = 3
        lis = "\n".join(f"<li>{self.r(q)}</li>" for q in questions)
        basis = " ".join(i if i.endswith(".") else i + "." for i in self._source_items())
        self._section("next", "What We Would Want<br>to Check With You",
                      f'<ol class="q-list">\n{lis}\n</ol>\n' + self._callout("Proposed Next Step", next_step, "margin-top:48px;") +
                      f'\n<h3>Basis of This Analysis</h3>\n<p class="table-note" data-ev-exempt="sources">{basis}</p>')

    # ------------------------------------------------------------------ build
    def build(self, out_dir=None, offline=False, slug=None):
        if not self._head:
            raise DeckError("call header() first")
        offline = offline or os.environ.get("KIT_OFFLINE") == "1"
        problems = self.ev.problems()
        if shell.BRAND["is_placeholder"] and os.environ.get("KIT_ALLOW_PLACEHOLDER_BRAND") != "1":
            problems.append('brand.json still says "Your Company" - set your organisation\'s name (and logo, accent) first')
        order = FULL_ORDER if self.kind == "full" else SNAP_ORDER
        got = [sid for sid, _ in self.parts]
        if self.kind == "snapshot" and "practices" in got:
            order = SNAP_ORDER[:4] + ["practices"] + SNAP_ORDER[4:]
        if got != order:
            problems.append(f"sections must be exactly {order}; got {got}")
        if not self._flags.get("not_a_problem"):
            problems.append("no 'What Is Notably Not a Problem' content")
        body = "\n\n".join(h for _, h in self.parts)
        if re.search(r"<a[\s>]", body + self._head["subtitle"]):
            problems.append("the deck contains a link (<a ...>) - use <span>")
        left = re.findall(r"\[\[.*?\]\]", body)
        if left:
            problems.append(f"unresolved placeholders: {left[:5]}")
        if problems:
            raise DeckError("deck not written:\n  - " + "\n  - ".join(problems))

        rd = datetime.date.fromisoformat(self.ev.d["research_date"])
        kind_name = shell.BRAND["full_label" if self.kind == "full" else "snapshot_label"]
        slug = slug or (re.sub(r"[^A-Za-z0-9]+", "_", self.company).strip("_") + "_" + kind_name.replace(" ", "_"))
        html = shell.render(title=f"{_html.escape(self.company)} &mdash; {kind_name} | {BRAND_NAME}",
                            body=body, charts_js="\n\n".join(c.js for c in self.charts),
                            footer_line=f"{_html.escape(self.company)} | {rd.strftime('%B %Y')}",
                            year=rd.year, footer_label=kind_name, offline=offline, **self._head)
        out_dir = pathlib.Path(out_dir or self.dir / "out")
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"{slug}.html"
        path.write_text(html, encoding="utf-8")

        words = len(re.sub(r"<(script|style)\b.*?</\1>|<[^>]+>", " ", body, flags=re.S).split())
        lo, hi = CONST["word_range"][self.kind]
        warnings = [] if lo <= words <= hi else [f"{words} words - the {self.kind} format runs {lo}-{hi}"]
        used = list(dict.fromkeys(self.ev.used))
        unused_headlines = [k for k, f in self.ev.d["facts"].items() if f.get("headline") and k not in used]
        manifest = {
            "kit_version": KIT_VERSION, "kind": self.kind, "company": self.company,
            "built_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "html": path.name, "html_sha256": hashlib.sha256(html.encode("utf-8")).hexdigest(),
            "words": words, "facts_used": used,
            "headline_facts": [k for k in used if not k.startswith("m:") and self.ev.d["facts"][k].get("headline")],
            "charts": [c.record for c in self.charts], "judgement": self.judgement, "warnings": warnings,
        }
        (out_dir / f"{slug}.manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
        print(f"built {path}  ({len(html)//1024} KB, {words} words, {len(used)} evidence references)")
        for w in warnings:
            print("  warning:", w)
        if unused_headlines:
            print("  note: headline facts not used in the deck:", ", ".join(unused_headlines))
        print("  next: bin/verify.py and bin/check_evidence.py on this file")
        return path
