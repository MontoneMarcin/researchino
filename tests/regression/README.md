# Regression set

The kit ships with no past decks. This is where your team builds its own answer key: companies
you have researched, whose released deck you trust. Re-run them whenever `METHOD.md`, an agent or
anything in `kit/` or `bin/` changes, before the change reaches other people. The question each
time: does the new version still find what we know is there, and still refuse to invent what is
not?

Until the set has entries, a change to the method is tested only by the self-test, which checks
the machinery and not the quality of the research.

## Adding a company

After a deck is released and you are confident in it:

1. Copy `decks/<slug>/release/<Deck>.html` to `tests/regression/baselines/`.
2. Add an entry to `companies.json` (the format is in the file), with three or four `must_find`
   findings: things a competent run has to surface, each with a pattern that matches how the deck
   words it.

Choose companies that each exercise a different trap: a site that blocks headless browsers, a
figure that was wrong on first reading, a company where the honest answer was "they are ahead".
Five that differ are worth more than twenty that do not. `baselines/` is ignored by git, like
`decks/`, so prospect material stays out of the tool's history; share it the same way you share
deck folders.

## Running it

    bin/regression.py list
    RUN=tests/regression/runs/$(date +%F)

Then one fresh Claude Code session per company, so runs cannot learn from each other:

> Use the researchino agent on <Company> (<url>). Create the deck with
> `bin/new_deck.py "<Company>" <url> --dir <RUN>`. Do not open anything in
> `tests/regression/baselines/`.

The last sentence matters: the baseline is the answer key.

    bin/regression.py compare $RUN

## Reading the result

- **A gate failed**: the change broke something mechanical. Fix that first.
- **CHECK BY HAND**: the pattern for a known finding did not match. Read the new deck. Either it
  says the same thing in other words (widen the pattern), the site has changed since the baseline
  (update the entry, with the date), or the run missed it (the change made the method worse).
- **Far fewer figures or headline facts than the baseline**: the research got shallower.
- **Figures the baseline does not have**: read each. New and true is good. New and unsupported is
  the failure this kit exists to prevent; the evidence gate should have caught it, so find out why
  it did not.

Then read one new deck next to its baseline, start to finish. No script judges whether the angle
is still specific or the tone still fair.
