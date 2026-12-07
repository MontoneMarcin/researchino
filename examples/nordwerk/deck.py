# -*- coding: utf-8 -*-
"""Nordwerk - FICTIONAL example deck shipped with the kit.

Shows what a deck file looks like: content and fact ids, no HTML scaffolding and no typed
figures. tests/selftest.sh measures the three pages in site/ and builds this file, which
proves an installation works end to end. It is deliberately much shorter than a real deck.
"""
import os, sys, pathlib
sys.path.insert(0, os.environ.get("KIT_ROOT") or str(pathlib.Path(__file__).resolve().parents[2]))
from kit import Deck, charts

d = Deck(__file__)
ev = d.ev
HOME, SHOP, RIVAL = (f"http://127.0.0.1:8765/{p}.html" for p in ("index", "shop", "rival"))

d.header(
    h1_lines=["Service in [[countries]] Countries,"],
    em_line="One Shop Nobody Is Sent To",
    subtitle=("Fictional example shipped with the research kit. Nordwerk, a [[rev_2025]] maker of water "
              "technology, runs a parts shop that shows prices openly and is not linked from its own homepage."),
    wordmark="NORDWERK",
)

d.executive_summary(
    paras=[
        "Nordwerk closed 2025 with revenue of [[rev_2025]], up [[rev_growth]], with [[employees]] employees and "
        "service organisations in [[countries]] countries. Service and parts earn [[service_share]] of that revenue.",
        "The parts shop exists and shows list prices to anyone. The homepage does not mention it. The shop page is "
        "also the heaviest and least accessible surface we measured.",
    ],
    verified=[
        "The parts shop shows a list price of [[list_price]] to an anonymous visitor",
        "The homepage navigation offers Products, Service and Parts, and none of the three leads to the shop",
    ],
    measured=[
        "The shop page transfers [[shop_weight]] on desktop; the homepage transfers [[m:m4:weight]]",
        f"The shop page fails [[m:m8:axe]] accessibility rules across [[m:m8:axe_nodes]] elements; the homepage fails [[m:m4:axe]]",
    ],
    start="We would start by linking the shop from the homepage and fixing the shop template's unnamed controls. "
          "Both are bounded and measurable the same week.",
    fourth=("The Question Behind It",
            "Whether the shop is unlinked by decision, for example to protect a dealer channel, or by omission. "
            "The answer changes everything that follows."),
)

d.intro_strip([
    ("[[countries]]", "Countries with a Nordwerk service organisation"),
    ("[[service_share]]", "Of revenue earned from service and parts"),
    ("[[shop_weight]]", "Transferred by the parts shop page on desktop"),
])

d.three_acts([
    ("The Reach", "A service business in [[countries]] countries", "Nordwerk has built the hard part: local service teams and a parts catalogue."),
    ("The Gap", "A shop without a front door", "The parts shop is live and priced, and the homepage does not link to it."),
    ("The Decision", "Channel protection or omission", "Which of the two it is decides the next step."),
])

d.market(
    h2="A Service Business<br>Inside an Equipment Maker",
    left=["The European water technology market is put at [[market_size]]. Nordwerk's revenue grew [[rev_growth]] in 2025, "
          "and service and parts now earn [[service_share]] of it."],
    quote=("Service is where our customers meet us most often.", "Nordwerk Annual Report 2025 (fictional)"),
    why_now=["<strong>Parts are the repeat purchase.</strong> A utility buys a pump once and its parts for decades."],
    position=["Nordwerk is smaller than Aquatec, which reported [[aquatec_rev]], and closer to its customers."],
    chart_left=charts.bar(ev, "chart-market", eyebrow="Scale", title="Nordwerk Against One Named Rival",
                          subtitle="Reported revenue, EUR million", source="Company reports (fictional example)",
                          items=[("Nordwerk 2024", "rev_2024", False), ("Nordwerk 2025", "rev_2025", True), ("Aquatec 2025", "aquatec_rev", False)],
                          prefix="EUR ", suffix="m", decimals=0),
    chart_right=charts.doughnut(ev, "chart-mix", eyebrow="Revenue Mix", title="Where Nordwerk's Revenue Comes From",
                                subtitle="Share of 2025 revenue, percent", source="Nordwerk Annual Report 2025 (fictional)",
                                items=[("New equipment", "equipment_share"), ("Service and parts", "service_share")]),
)

d.estate(
    h2="Two Surfaces,<br>No Path Between Them",
    tags=[("Static marketing site", True), ("Parts shop, prices public", True), ("No sign-in observed", False)],
    channels=[
        ("Marketing site", "Static pages", "Navigation offers Products, Service and Parts. No link to the shop."),
        ("Parts shop", "Static page with a search form", "Shows [[list_price]] per unit to an anonymous visitor."),
    ],
    note=("The detail that says the most", ["The shop answers at its own address and is priced. A customer has to know the address."]),
)

d.performance(
    h2="The Homepage Is Light.<br>The Shop Is Not.",
    table=d.perf_table([("Nordwerk &mdash; homepage", HOME), ("Nordwerk &mdash; parts shop", SHOP), ("Aquatec &mdash; rival", RIVAL)]),
    says=[
        "<strong>The homepage is as light as a page gets.</strong> It transfers [[m:m4:weight]] and fails [[m:m4:axe]] accessibility rules.",
        "<strong>The shop carries one large asset.</strong> [[shop_weight]] on desktop, almost all of it a single file.",
        "<strong>The rival sits between the two.</strong> Its page transfers [[m:m12:weight]].",
    ],
    not_a_problem=["Nordwerk's marketing site is fast, stable and accessible. Layout shift is [[m:m3:cls]] on mobile. "
                   "The standard exists in the house. The shop has not inherited it."],
)

d.benchmark(
    h2="Where the Pressure<br>Is Actually Coming From",
    pressure=charts.bubble(ev, "chart-threat", title="Nordwerk's Landscape by Axis",
                           subtitle="Scale of the business against maturity of the direct digital channel. Bubble size is indicative of revenue.",
                           source="Our analysis from public data and technical observation (fictional example)",
                           x_label="Scale of the business", y_label="Maturity of the direct digital channel",
                           players=[("Nordwerk - priced shop, not linked", 3.5, 4.5, 14), ("Aquatec - larger, lighter shop", 8, 6.5, 24),
                                    ("Hydroline - no shop observed", 5, 2.5, 16)]),
    rivals=["Aquatec", "Hydroline"],
    rows=[
        ("Public pricing", "Prices visible without sign-in", 5, [3, 1], "Leads", "Pricing"),
        ("Shop discoverability", "Reachable from the homepage", 1, [4, 1], "Gap", "Discoverability"),
        ("Parts catalogue", "Parts findable by model", 3, [4, 2], "Open", "Parts"),
        ("Service self-service", "Booking and registration online", 3, [3, 2], "Open", "Self-service"),
        ("Homepage accessibility", "Measured axe-core failures", 5, [4, 3], "Leads", "Accessibility"),
        ("Shop accessibility", "Measured axe-core failures", 2, [4, 1], "Gap", "Shop a11y"),
        ("Page weight", "Measured transfer", 2, [4, 3], "Gap", "Weight"),
        ("Language coverage", "Languages against countries served", 3, [4, 3], "Open", "Languages"),
        ("Dealer enablement", "Portal or ordering for partners", 3, [3, 3], "Open", "Dealers"),
    ],
    reading="Nordwerk leads on public pricing and on the quality of its marketing site. It trails on everything "
            "that depends on the shop being found and being usable. The rows marked Open could not be scored with "
            "confidence from outside and are moderate on purpose.",
)

d.opportunity([
    ("Link the shop from the homepage", "Days", "One navigation entry. Bounded because the shop already exists and is priced."),
    ("Name the shop's controls", "Days", "The search field and button have no accessible name. A template change."),
    ("Serve the large asset at a sensible size", "Weeks", "One file carries almost all of the shop page's weight."),
    ("Parts by model number", "1-2 quarters", "Let an operator go from a pump model to its parts list."),
    ("One account across service and parts", "2-4 quarters", "A single sign-in for operators, if the answer to the channel question allows it."),
])

d.takeaways([
    ("The Shop Exists and Is Priced", "A list price of [[list_price]] is visible without signing in.", ["Strength"]),
    ("The Homepage Does Not Lead to It", "None of the three navigation entries reaches the shop.", ["Discoverability"]),
    ("The Shop Is the Heaviest Surface", "[[shop_weight]] on desktop against [[m:m4:weight]] for the homepage.", ["Performance"]),
    ("The Shop Fails Accessibility Rules the Homepage Passes", "[[m:m8:axe]] rules on the shop, [[m:m4:axe]] on the homepage.", ["Accessibility"]),
    ("Service Is a Third of the Business", "[[service_share]] of revenue comes from service and parts.", ["Commercial"]),
    ("The Next Step Depends on One Answer", "Whether the shop is unlinked on purpose.", ["Channel"]),
])

d.validation(
    questions=[
        "Is the parts shop unlinked from the homepage by decision or by omission?",
        "Do dealers order through the same shop, or through a channel we cannot see?",
        "Which share of parts revenue is ordered online today?",
        "Who owns the shop template: marketing, service or IT?",
        "Is there a customer account behind a sign-in we did not find?",
        "Are list prices the same in every country?",
        "Is the large asset on the shop page delivered by a media system that can resize it?",
        "Which of the countries served are meant to have their own language version?",
    ],
    next_step=["A one-hour conversation with whoever owns the parts business, starting with the first question."],
)

d.sources()

if __name__ == "__main__":
    d.build()
