# researchino

Outside-in research decks on prospects. **`METHOD.md` is the method; read it before any research
or writing.** `README.md` covers setup and the workflow.

- Agents (source in `agents/`, installed by `bin/install_agents.sh`): `researchino` (full deck), `researchino-snapshot` (short), `researchino-fact-checker` (independent check).
- Decks are published under the organisation in `brand.json`. Never write an organisation's name into the kit, the method or an agent.
- Output is one English HTML file per deck. No PDF, no other language.
- Every deck starts from `decks/<slug>/brief.md`. The brief steers; it is never evidence. No past decks are supplied or needed.
- A figure reaches a deck only through `decks/<slug>/evidence.json` (`bin/evidence.py`). Never type a number into `deck.py`.
- Never edit built HTML. Change `deck.py` or the evidence file and rebuild.
- Never run `bin/signoff.py`. That step belongs to a person.
- Use `.venv/bin/python` if it exists. After changing anything in `kit/`, `bin/`, `METHOD.md` or the agents, run `tests/selftest.sh`, and the regression set in `tests/regression/` before the change is shared.
