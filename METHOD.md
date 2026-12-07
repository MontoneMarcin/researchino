# The method

The single source of truth for how we research a prospect from the outside and writes it
up. The full deck and the snapshot both follow this file; they differ only in length. If a rule
changes, change it here and nowhere else.

These documents go to prospects. A fabricated number ends the relationship. Everything in a deck
is something you verified, something you measured, or something you explicitly labelled a question.

---

## 1. The rules that do not bend

1. **Never publish a number you did not verify or measure.** No estimated revenues, no invented
   scores, no "approximately 40 percent" that came from nowhere. If a figure is not public, say it
   is not public. "Group revenue is not publicly disclosed" is stronger than a guess.
2. **Every figure lives in the evidence file.** A number reaches the deck only as `[[fact_id]]` or
   `[[m:<measurement>:<field>]]`. If you find yourself typing a digit into `deck.py`, stop and
   record the fact first. `bin/check_evidence.py` fails the deck otherwise. Never reword a sentence
   to get a figure past the check ("roughly a third" for an unverified 31 percent is still a
   fabricated number).
3. **Re-check anything surprising before it goes in.** First readings are wrong more often than
   feels plausible (section 7). Headline facts must be verified a second time, by a different route
   where one exists, and marked with `bin/evidence.py recheck`.
4. **Say what the client does well.** These are cross-sell documents, not teardowns. The full deck
   carries a "What Is Notably Not a Problem" callout; the snapshot closes its second paragraph on
   it. If you cannot fill it honestly, you have not researched enough.
5. **Separate findings from questions.** Anything you could not confirm from outside goes in "What
   We Would Want to Check With You" as a question, never in the body as a finding.
6. **Identical conditions for the client and its rivals.** Same script, same day, same browser
   mode. If one site needs a headed browser, measure all of them headed. The kit refuses to build
   a table that mixes modes.
7. **Attribute the method, not a score.** "Measured in Chromium via Playwright with axe-core
   4.10", never a "Lighthouse score" or "PageSpeed score". We do not run either.
8. **English, one HTML file.** Decks are written in English whatever the prospect's language;
   quote the prospect's own words in the original where the wording matters, with a translation.
9. **No links.** Zero `<a>` elements; URLs appear as plain text.
10. **Judgement is labelled as judgement.** Matrix scores, pressure-map positions and the radar are
   our analysis. They come from the same observations for every company in the table, and a
   score you could not observe is moderate and marked `Open`.
11. **A person signs before anything is sent.** The agent builds, checks and hands over. It never
    runs `bin/signoff.py` and never sends a deck.

---

## 2. Start from the brief

Every deck starts from `decks/<slug>/brief.md`. Anyone can write one; only the company and its
URL are required. If the request arrived in conversation, write it into the brief before doing
anything else, so the deck folder records what was asked.

| Field | If it is empty |
|---|---|
| Company, URL | Ask. Nothing else can stand in for these. |
| Format | Full deck. |
| Rivals to benchmark | Choose them from the research, and say why each was chosen. |
| Surfaces or markets to focus on | Map the whole estate and let the evidence decide. |
| Audience at the prospect | Write for a commercial leader who knows the business and not the technology. |
| What we already know | Nothing assumed. |
| Leave out | Nothing. |
| Deadline | None assumed. |

**The brief is direction, not evidence.** A figure or a claim that appears in the brief ("they
are replatforming next year", "revenue is about 200 million") is something a colleague believes.
It goes in the deck only if you verify it from outside like any other fact. If you cannot, it
becomes a validation question or stays out. The same holds for anything you remember about the
company: memory is where to look, never what to cite.

**Do not start with the answer.** If the brief suggests an angle, treat it as a hypothesis to
test. Report back plainly if the evidence does not support it.

No earlier deck is needed and none is supplied. Each company is researched from nothing.

---

## 3. Research the estate from the outside

The angle comes out of this phase. Do not decide the story first and go looking for support.

**Corporate facts.** Revenue, employees, ownership, acquisitions, segment mix, geographic split.
Prefer the company's own results reporting. Note the fiscal year; several of these companies do
not report on a calendar year. Record each source as you read it:

    bin/evidence.py source decks/<slug> --url ... --title "..." --publisher "..."
    bin/evidence.py fact   decks/<slug> revenue --text "<as it will appear>" --value <number> \
        --claim "<what the figure is, and for which year>" --source s1 --headline

**Map every customer-facing surface.** This is where the real findings live.

    bin/fingerprint.sh https://www.client.com/ decks/<slug>

It prints headers and platform hints, then probes the hosts that are not linked from the homepage
(shop, parts, my, portal, service, b2b, partner and others). That last step is consistently the
highest-yield one. What to look for, with what it told us in practice:

| Signal | Where | What it can reveal |
|---|---|---|
| Session and tenant cookies | response headers | Several brands or regions running as tenants of one shared platform |
| `x-powered-by`, `server` | response headers | The framework or commerce platform, sometimes a surprising one for the company's size |
| Auth vendor | redirect chain | One identity provider on the portal and another on the shop: two customer identities |
| API paths the page calls | `bin/probe_site.py` output (`apiPaths`) | The commerce platform, when headers only name the CDN |
| Locale coverage | request each locale path | Countries served without a language version, or shop locales that lag the marketing site |
| Untranslated strings | render each language | Navigation or checkout text left in the source language |
| Payment methods | the checkout page | Payment rails that do not fit who the buyer is |
| Same product on two surfaces | compare by article number | Different prices or availability for one item |

**Render, do not infer.** Many findings exist only after JavaScript runs.

    bin/probe_site.py decks/<slug> https://shop.client.com/ --shots

Anything you claim about what a visitor sees, you must have seen: prices before login, the real
navigation, whether a signup route exists. Record it as an observation:

    bin/evidence.py fact decks/<slug> shop_count --text "<count>" --claim "<what was counted>" \
        --observed-url https://... --how "<header, API path or rendered page, and which probe>" --headline

**Do the same to three to five named rivals** (two or three for a snapshot). The benchmark is only
defensible if rival scores come from the same observations.

**Product names and versions that contain digits** (a model number, a software version) are
identifiers, not figures. Register them so the check lets them through, or put them in `<code>`:

    bin/evidence.py name decks/<slug> "<Model 500>" "<Product 365>"

---

## 4. Measure

    bin/measure.py decks/<slug> https://www.client.com/ https://shop.client.com/ https://rival.com/

Per URL, at mobile and desktop: layout shift, LCP, time to first byte, bytes transferred, request
count, DOM size, axe-core violations. Results go into the evidence file as `m1`, `m2`, ….

Measure the client's marketing site, its commerce surface, and the rivals. The contrast between a
company's own two surfaces is often the sharpest finding available: a clean, light corporate site
next to a heavy shop that fails accessibility rules says more than any comparison with a rival.

What the script handles so you do not have to:

- **Page weight** is counted over the DevTools Protocol seven seconds after load. Short windows
  under-report heavy pages badly.
- **axe-core** is injected from a bundled copy with CSP bypassed. Strict-CSP sites block the CDN
  copy and the run would fail silently.
- **Every URL is measured twice.** If the runs disagree on weight by more than 30 percent, both are
  marked unstable and cannot be published. Find the cause (look at `largest_asset`, re-measure
  alone on a quiet machine, download the asset directly and count its bytes), then
  `bin/evidence.py confirm <id> --note "..."` on the reading you can defend.
- **Bot-challenge and error pages** are detected and cannot be published. Re-run with `--headed`.
  Akamai, Cloudflare and others reject headless Chromium; a challenge page measures beautifully
  and means nothing.

Do not publish load timing (LCP) from a machine that was doing other work at the time, and treat
server response as indicative. Thresholds live in `kit/constants.json`: layout shift at or below
0.10 is good and 0.25 or above is poor.

Mention the European Accessibility Act (Directive (EU) 2019/882, applying since 28 June 2025) only
where the client is consumer-facing and the axe results show the enforceable categories: missing
alt text, unnamed buttons and links, unlabelled inputs, contrast. For a B2B shop, whether the Act
applies is a question for the validation section, not a finding.

PageSpeed Insights rate-limits unauthenticated use. We do not depend on it.

---

## 5. Find the angle

The angle is the one sentence a reader repeats afterwards. It must be defensible from the evidence
and specific enough that it could not be written about another company.

The shape is always a specific gap between two things that are both true:

- the hard part is built and the entry point is missing
- the capability exists and a customer cannot find it
- the way of selling does not match who the buyer is
- the standard the company holds in one place has not reached another
- the part of the business named as the growth area runs on the weaker system

A headline in that shape is short and concrete, for example "A Parts Catalogue Without a Front
Door" for an invented company. Write your own from this company's evidence; do not borrow a
headline, and do not start from one. "Company X should do more digital" is not an angle. If yours
would fit another company in the same industry, keep looking.

**Be fair.** Many prospects are ahead of their competitors. Say so first, in specifics, then be
equally specific about the few things that are fixable. That framing gets read; a teardown does not.

---

## 6. Build, check, hand over

    bin/new_deck.py "Client" https://www.client.com/ [--snapshot]     # once, at the start
    bin/build.py decks/<slug>                                         # after writing deck.py
    bin/verify.py decks/<slug>/out/*.html                             # charts painted, no errors
    bin/check_evidence.py decks/<slug>                                # every figure traces

`deck.py` holds content only. Each `Deck` method is one section; its docstring says what it takes.
The kit writes the HTML, the method note under the measured table, the radar (from the matrix
rows) and the source list (from the evidence file). It refuses to build if a section is missing or
out of order.

| | Full deck | Snapshot |
|---|---|---|
| Words | about 3,650 | about 1,200; past 1,500 you are writing the long version |
| Sections | 9 | 5, plus an optional UX-practices block |
| Findings | 6 | 5 |
| Charts | 4 | 0–1 |
| Benchmark | pressure map, 9-row matrix, radar | 6-row matrix only |
| Validation questions | 8 | 3 |
| Research time | a few hours | under an hour |

If snapshot research turns up an angle that needs the pressure map and radar to land, run the full
deck instead.

**Logo.** Fetch the client's SVG logo from their site, recolour to white for the dark header
keeping one brand accent if it survives, namespace any internal CSS classes (`cls-1` breaks other
SVGs on the page; the kit rejects it), and save it next to `deck.py`. No fetchable logo: use
`wordmark=`.

**Look at it.** `verify.py` saves screenshots of the header and the benchmark. Open them. A chart
that draws can still be badly proportioned.

**Then the two gates you do not run on yourself:**

1. The `researchino-fact-checker` agent re-verifies every headline fact from scratch, without your notes, and
   writes `out/factcheck.json`.
2. A named person reads the deck and runs `bin/signoff.py`. `bin/release.py` copies the deck to
   `release/` only when all four gates passed on that exact file.

**Output is one HTML file, in English.** The kit produces nothing else. If someone needs paper
or a PDF, they print the released file from a browser; that copy is theirs, not a release.

**Report what you verified, with the numbers** — gate results, counts, what is still open — never
just "done".

---

## 7. First readings that turn out wrong

Each of these is a false claim in front of a client if it gets through. Assume your research has
at least one.

| First reading | What is true | How it is caught |
|---|---|---|
| Prices looked visible to anonymous visitors | They were login-gated | Rendering the page instead of reading the HTML |
| Homepage measures light | Many times heavier once the hero video finishes | A longer settle window |
| No dealer locator | It existed and was not linked | Probing unlinked paths |
| One run records an enormous page | A second load is ordinary, with no single large asset | Re-measuring request by request; the outlier is never published |
| Site measured light and clean | It was the CDN's bot-challenge page | Checking the title and text of the measured page; re-measuring headed |
| Platform read from response headers | Headers named the CDN; API paths named the platform | Watching the requests the page makes |
| A vendor's case study says the shop runs on platform A | The live shops run on platform B | Checking the live estate; the mismatch goes in as a question, not a finding |

When a published source and your own observation disagree, publish neither as fact. Put the
disagreement in the validation section.

---

## 8. Voice

Plain, specific, unhedged. Real numbers, real product names, real URLs. Short declarative
sentences carrying one fact each. No consulting filler ("leverage synergies", "digital
transformation journey"), no exclamation marks, no rhetorical questions.

The tone that works, shown on an invented company: *"Nordwerk is not a company that neglects
digital. Its marketing site is fast, stable and accessible. The problem is not capability or
investment. It is that the parts shop was built separately, and it is the one surface that did
not inherit the standard the rest of the estate is held to."*

State the uncomfortable finding plainly, then be equally plain about what is good. That balance is
what makes a prospect forward the document internally rather than file it.

What a paragraph does: one claim, the evidence for it with its figure, what it means for the
business. What a heading does: says the finding, not the topic ("The Shop Has Not Inherited the
House Standard", not "Performance"). `examples/nordwerk/deck.py` shows the mechanics on an
invented company and is far shorter than a real deck; take the structure from it, not the length
or the content.
