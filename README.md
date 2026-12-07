# researchino

Researches a prospect's commerce estate from the outside and produces a single-file
HTML report under your organisation's name: the full **eCommerce Opportunity Analysis** or the short
**Opportunity Snapshot**. It carries no past decks and needs none: anyone can hand it a brief, and
no figure reaches a prospect without a trail behind it.

**What it is, in four pages: [docs/researchino-overview.pdf](docs/researchino-overview.pdf).**

**New here? Follow [GETTING_STARTED.md](GETTING_STARTED.md): install, test, and build a first deck,
step by step.**

## Setup (once per machine)

    git clone https://github.com/MontoneMarcin/researchino.git && cd researchino
    ./setup.sh

Needs Python 3.9+ and Claude Code. `setup.sh` creates `.venv/`, installs Playwright with Chromium
copies the agents into `.claude/agents/`, and runs a three-minute self-test that measures three local pages, builds a
fictional deck and proves the evidence gate rejects a hand-typed figure.

## Branding

Decks go out under the name **researchino**, in the shadcn/ui zinc palette with Inter. That is
set in `brand.json` and nowhere else; change the name, accent colour or add a logo there
(`brand/`, SVG or PNG, white or light) if you ever need to. No setup step is required.

## Making a deck

Open this folder in Claude Code and ask:

> Research <Company> (<https://www.company.com/>) and build the full opportunity analysis.
> Benchmark against <Rival A> and <Rival B>. Focus on the parts business.

or "…build a snapshot". Only the company and URL are required. The agent writes your request into
`decks/<slug>/brief.md` and works from it; you can also create the folder yourself with
`bin/new_deck.py` and fill the brief in by hand. What you write in a brief steers the research and
is never treated as evidence. Then:

> Run researchino-fact-checker on decks/<slug>.

in a **new session**, so the checker has not seen the work being done. Then you:

    open decks/<slug>/out/*.html                 # read it, start to finish
    bin/signoff.py decks/<slug> --name "Your Name"
    bin/release.py decks/<slug>

Only what lands in `decks/<slug>/release/` goes to a prospect.

## The four gates

| Gate | Who | What it stops |
|---|---|---|
| Render check, `bin/verify.py` | script | Charts that silently failed to draw, broken images, console errors |
| Evidence check, `bin/check_evidence.py` | script | Any figure in the deck that does not trace to the evidence file |
| Fact-check, `researchino-fact-checker` agent | a separate agent | Figures that trace to a source but are wrong, misread or stale; unsupported non-numeric claims |
| Sign-off, `bin/signoff.py` | a named person | Everything a script cannot judge: is the angle fair, would you send this |

`bin/release.py` refuses unless all four passed on the exact file being released. Rebuild the
deck and the fact-check and sign-off lapse.

## How a figure gets into a deck

    source / measurement / observation
            │   bin/evidence.py, bin/measure.py, bin/probe_site.py
            ▼
    decks/<slug>/evidence.json          every source, measurement and fact, with dates
            │   [[fact_id]]  or  [[m:m7:weight]]  in deck.py
            ▼
    decks/<slug>/out/<Deck>.html        each figure wrapped in <span data-ev="...">

`deck.py` holds content, not HTML and not numbers. The kit writes the layout, the method note
under the measured table, the radar and the source list. See `examples/nordwerk/deck.py`.

What the evidence check lets through without a trail: dates and years, integers up to ten, house
constants in `kit/constants.json`, identifiers registered with `bin/evidence.py name`, and
anything in `<code>`. Matrix scores, pressure-map positions and the radar are judgement, are
listed as such in the check's output, and are what the person signing stands behind.

## What is where

    brand.json, brand/     who the decks come from: name, accent colour, logo, footer line
    METHOD.md              the method: rules, research steps, traps, voice. One copy.
    agents/                researchino, researchino-snapshot, researchino-fact-checker (edit here, then bin/install_agents.sh)
    kit/                   deck.py (sections), charts.py, evidence.py, shell.py (look), constants.json
    bin/                   new_deck, fingerprint, probe_site, measure, evidence, build, verify,
                           check_evidence, factcheck, signoff, release, regression
    examples/nordwerk/     an invented company showing the mechanics; used by the self-test
    decks/                 your work, one folder per company
    tests/                 selftest.sh, rule checks, and a regression set you fill with your own trusted decks

## Where client work lives

`decks/` is ignored by git, so the tool's history carries no prospect material. Keep deck folders
on a shared drive, or in a separate private repository checked out at `decks/`. Each deck folder
is self-contained: `brief.md`, `evidence.json`, `deck.py`, logo, `out/`, `release/`.

The repository itself contains no prospect material: no past decks, no client names.

## Changing the kit

Thresholds and allowed phrases: `kit/constants.json`. A rule of the method: `METHOD.md`, and only
there. A section's layout: `kit/deck.py`. An agent: `agents/`, then
`bin/install_agents.sh`. After any change:

    tests/selftest.sh
    # then your regression set, once it has entries - see tests/regression/README.md

## Known limits

- **English decks, HTML output.** One self-contained HTML file per deck. No other language and no
  PDF export.

- **It needs a real browser and open network access.** It works on a laptop. It does not work in
  a sandbox that restricts outbound traffic.
- **`--headed` needs a display.** Sites behind Akamai or Cloudflare bot protection reject headless
  Chromium; those runs need a desktop session.
- **Measurements are one machine, one moment.** Server response is indicative. Do not publish
  load timing from a machine that was busy.
- **The evidence check is a guard against mistakes, not against intent.** It catches a typed
  figure. It cannot catch a wrong figure recorded with a real-looking source; that is what the
  fact-checker and the person signing are for.
