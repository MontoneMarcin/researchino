# -*- coding: utf-8 -*-
"""<Company> - eCommerce Opportunity Analysis.

Content only. Every figure is [[fact_id]] or [[m:<measurement id>:<field>]] from evidence.json
(bin/evidence.py list decks/<slug> shows what is there). Typing a number here fails the check.
Section rules are in each method's docstring (kit/deck.py); the method is METHOD.md.
A worked example is examples/nordwerk/deck.py.
"""
import os, sys, pathlib
sys.path.insert(0, os.environ.get("KIT_ROOT") or str(pathlib.Path(__file__).resolve().parents[2]))
from kit import Deck, charts

d = Deck(__file__)
ev = d.ev

d.header(
    h1_lines=["<first line of the angle>"],
    em_line="<closing line of the angle>",
    subtitle="<one paragraph: who they are, the two true things the angle sits between>",
    logo=None,                 # "logo_white.svg" next to this file, or leave None and set wordmark
    wordmark=None,
)

d.executive_summary(
    paras=["<framing paragraph one: the company in verified figures>",
           "<framing paragraph two: what the estate is, and the gap>"],
    verified=["<concrete observation, no adjectives>"],
    measured=["<concrete measurement>"],
    start="<where we would start, and why it is bounded>",
    fourth=("The Question Behind It", "<the question the whole deck turns on>"),
)

d.intro_strip([("[[fact_a]]", "<label>"), ("[[fact_b]]", "<label>"), ("[[fact_c]]", "<label>")])

d.three_acts([("<act name>", "<the achievement>", "<one or two sentences>"),
              ("<act name>", "<the gap>", "<one or two sentences>"),
              ("<act name>", "<the forcing event>", "<one or two sentences>")])

d.market(
    h2="<headline>",
    left=["<market size and growth, sourced>"],
    quote=("<the client's own words>", "<who said it, where, when>"),
    why_now=["<strong>Reason.</strong> Evidence."],
    position=["<where the client stands today>"],
    chart_left=charts.bar(ev, "chart-market", eyebrow="<eyebrow>", title="<title>", subtitle="<what is plotted, unit>",
                          source="<sources>", items=[("<label>", "fact_id", True)]),
    chart_right=charts.doughnut(ev, "chart-client", eyebrow="<eyebrow>", title="<title>", subtitle="<what is plotted>",
                                source="<source>", items=[("<label>", "fact_id")]),
)

d.estate(
    h2="<headline>",
    tags=[("<confirmed platform or system>", True)],
    channels=[("<channel>", "<platform>", "<what we observed>")],
    note=("The detail that says the most", ["<the single most telling detail>"]),
)

d.performance(
    h2="<headline>",
    table=d.perf_table([("<client &mdash; surface>", "https://..."), ("<rival>", "https://...")]),
    says=["<strong>Point.</strong> Evidence.", "<strong>Point.</strong> Evidence.", "<strong>Point.</strong> Evidence."],
    not_a_problem=["<what the client plainly does well - honest, specific>"],
)

d.benchmark(
    h2="Where the Pressure<br>Is Actually Coming From",
    pressure=charts.bubble(ev, "chart-threat", title="<Client>'s Landscape by Axis",
                           subtitle="<x> against <y>. Bubble size is indicative of <what>.",
                           source="<Your organisation> analysis from public data and technical observation",
                           x_label="<scale axis>", y_label="<capability axis>",
                           players=[("<Client> - one-phrase characterisation", 5, 5, 16)]),
    rivals=["<Rival A>", "<Rival B>", "<Rival C>"],
    rows=[("<Dimension>", "<sub-label>", 3, [3, 3, 3], "Open", "<short name>")],      # nine rows
    reading="<interpret the table honestly, including where the client leads>",
)

d.opportunity([("<what the work is>", "Days", "<why it is bounded>")])               # Days, Weeks, 1-2 quarters, 2-4 quarters

d.takeaways([("<Title That States the Finding>", "<evidence>", ["Tag"])])           # six

d.validation(questions=["<cannot be answered from outside, would change the recommendation>"],   # eight
             next_step=["<proposed next step>"])

d.sources()

if __name__ == "__main__":
    d.build()
