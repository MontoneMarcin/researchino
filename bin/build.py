#!/usr/bin/env python3
"""Build a deck:  bin/build.py decks/<slug> [--offline]

Runs the folder's deck.py. --offline inlines Chart.js so the file renders with no network."""
import sys, runpy, os
from _common import ROOT, deck_dir
d = deck_dir(sys.argv[1])
os.environ["KIT_ROOT"] = str(ROOT)
if "--offline" in sys.argv:
    os.environ["KIT_OFFLINE"] = "1"
sys.argv = [str(d / "deck.py")]
try:
    runpy.run_path(str(d / "deck.py"), run_name="__main__")
except Exception as e:                           # noqa: BLE001
    if type(e).__name__ in ("DeckError", "EvidenceError"):
        sys.exit(f"{type(e).__name__}: {e}")
    raise
