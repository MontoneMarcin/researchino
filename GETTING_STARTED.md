# Getting started: install, test, first deck

Everything here can be done by typing requests into Claude Code. You only type terminal commands
yourself for the two steps marked **you**, which are deliberately kept for a person.

You need: a laptop with open internet access, Python 3.9 or newer, and Claude Code.

## 1. Install (about 5 minutes)

Get the folder onto your machine: clone the repository (GitHub Desktop: File → Clone Repository),
or download it as a ZIP from GitHub and unpack it.

Open the folder in Claude Code and type:

> Run ./setup.sh and tell me whether the self-test passed.

It should end with `SELF-TEST PASSED`. That proves the browser, the measuring, the build and the
evidence check all work on your machine. If it fails, keep the output: it says which step broke.

## 2. Build a first deck on a company you know (a few hours of agent time)

Pick a company you already know well, so you can judge the result. In Claude Code:

> Use the researchino agent to research [Company] ([URL]) and build the full opportunity analysis.

Only the company and URL are required. You can add direction in the same message: rivals to
benchmark, a market or business unit to focus on, who will read it, what to leave out. For the
short format, ask for a snapshot instead:

> Use the researchino-snapshot agent to research [Company] ([URL]).

The agent writes your request into `decks/<company>/brief.md`, researches, measures, builds the
deck and runs the render and evidence checks.

## 3. Fact-check it in a fresh session

Open a **new** Claude Code session in the same folder, so the checker has not seen the deck
being made, and type:

> Run researchino-fact-checker on decks/[company].

It re-verifies the headline facts from scratch and reports a verdict. If it fails, go back to the
first session with what it found, have the deck corrected and rebuilt, and check again.

## 4. Read it

Open the HTML file in `decks/<company>/out/` and read it start to finish. Check:

- **Is every figure true?** Spot-check five against their sources (listed at the end of the deck).
- **Did it find what you know is there?**
- **Is the angle specific?** It should not fit any other company in the same industry.
- **Is "What Is Notably Not a Problem" honest and specific?**
- **Would you send this under your name?**

## 5. Sign off and release (**you**, in a terminal)

An agent is not allowed to do this step. In the Claude Code terminal panel, or any terminal
opened in the folder:

    bin/signoff.py decks/<company> --name "Your Name"
    bin/release.py decks/<company>

`release.py` copies the deck to `decks/<company>/release/` only if the render check, the
evidence check, the fact-check and your sign-off all passed on that exact file. Only what is in
`release/` goes to a prospect.

## If something goes wrong

| What you see | What it means | What to do |
|---|---|---|
| `LOOKS LIKE A BOT-CHALLENGE OR ERROR PAGE` during measuring | The site rejects automated browsers | Ask the agent to re-measure every site in the table with `--headed`. A browser window will open on your screen; leave it alone. |
| `RUNS DISAGREE ON WEIGHT` | Two measurements of the same page differ a lot | Ask the agent to find out why and re-measure before using the figure. |
| `UNTRACED figure` from the evidence check | A number in the deck has no evidence entry | Ask the agent to record the fact with its source, or remove the claim. Never reword to hide it. |
| `not released` | A gate has not passed on the current file | The output names the gate. A rebuilt deck needs a new fact-check and a new sign-off. |
| The deck is thin, generic or off in tone | The method needs tightening | Note the passage and report it (below). |

## Reporting problems

Open an issue on the repository with: what you asked for, what went wrong, and either the error
output or the passage from the deck. Problems with the research quality are as useful as errors;
they are how `METHOD.md` improves.

## After your first released deck

Add it to the regression set, so later changes to the method can be checked against a result you
trust. See `tests/regression/README.md`.
