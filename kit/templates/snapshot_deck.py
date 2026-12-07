# -*- coding: utf-8 -*-
"""<Company> - eCommerce Opportunity Snapshot (about 1,200 words; past 1,500 it is the long version).

Content only. Every figure is [[fact_id]] or [[m:<measurement id>:<field>]] from evidence.json.
Same evidence standard as the full deck: shorter, not looser. The method is METHOD.md.
"""
import os, sys, pathlib
sys.path.insert(0, os.environ.get("KIT_ROOT") or str(pathlib.Path(__file__).resolve().parents[2]))
from kit import Deck, charts

d = Deck(__file__, kind="snapshot")

d.header(
    h1_lines=["<first line of the angle>"],
    em_line="<closing line of the angle>",
    subtitle="<one paragraph>",
    logo=None, wordmark=None,
)

d.summary(
    paras=["<the company and its market in verified figures>",
           "<the gap; close with one sentence on what the company plainly does well>"],
    verified=["<concrete observation>", "<...>", "<...>", "<...>"],        # four or five
    measured=["<concrete measurement>", "<...>", "<...>", "<...>"],        # four or five
)

d.intro_strip([("[[fact_a]]", "<label>"), ("[[fact_b]]", "<label>"), ("[[fact_c]]", "<label>")])

d.findings([("<Title That States the Finding>", "<two sentences carrying the evidence>", ["Tag"])])   # five

d.measured(
    h2="<headline>",
    table=d.perf_table([("<client &mdash; surface>", "https://..."), ("<rival>", "https://...")]),   # four to six rows
    rivals=["<Rival A>", "<Rival B>"],
    rows=[("<Dimension>", "<sub-label>", 3, [3, 3], "Open")],                                         # six rows
    reading="<where they lead as well as where they trail>",
)

# Optional - published UX research tied to the findings (three stats, four practices):
# d.practices(h2="UX Good Practice", intro="<what the research says about the areas above>",
#             stats=[("[[baymard_abandon]]", "<label>"), ("[[...]]", "<label>"), ("[[...]]", "<label>")],
#             cards=[("<Practice>", "<what the research recommends, tied to a finding>", ["Baymard"])],   # four
#             source_note="Source: <institute, study, year>")

d.next_steps(questions=["<would change the recommendation, cannot be answered from outside>"],       # three
             next_step=["<two sentences>"])

if __name__ == "__main__":
    d.build()
