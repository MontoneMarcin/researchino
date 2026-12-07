"""Shared by the bin/ scripts: find the kit, find a deck's evidence file."""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def deck_dir(arg):
    """Accept decks/<slug>, a path to deck.py, or a path to evidence.json."""
    p = pathlib.Path(arg).resolve()
    return p if (p.is_dir() or not p.suffix) else p.parent


def evidence_path(arg):
    p = pathlib.Path(arg).resolve()
    if p.suffix == ".json":
        return p
    deck_dir(arg).mkdir(parents=True, exist_ok=True)
    return deck_dir(arg) / "evidence.json"


def need_playwright():
    try:
        from playwright.sync_api import sync_playwright
        return sync_playwright
    except ImportError:
        sys.exit("Playwright is not installed. Run ./setup.sh from the kit root, then use .venv/bin/python.")
