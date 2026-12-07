#!/usr/bin/env python3
"""Fast checks of the kit's rules. No browser, no network:  python3 tests/test_kit.py

Each test builds a small snapshot deck from synthetic evidence and confirms that one rule holds:
the things that must be refused are refused.
"""
import os, sys, json, pathlib, tempfile, subprocess, copy
os.environ.setdefault("KIT_ALLOW_PLACEHOLDER_BRAND", "1")
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from kit import Deck, DeckError, EvidenceError

A, B = "https://client.example/", "https://rival.example/"


def meas(i, url, mode, **over):
    m = {"id": f"m{i}", "url": url, "mode": mode, "headed": False, "at": "2026-12-07T10:00:00+01:00",
         "status": 200, "title": "Home", "text_chars": 4000, "cls": 0.02, "lcp": 1800, "ttfb": 120,
         "transfer_bytes": 2_400_000, "requests": 60, "dom": 900, "stable": True, "challenge_suspected": False,
         "axe": {"total": 3, "serious": 2, "nodes": 14, "rules": []}}
    m.update(over)
    return m


BASE = {
    "company": "Client", "research_date": "2026-12-07", "names": [],
    "sources": {"s1": {"url": "https://client.example/report", "title": "Annual report", "publisher": "Client", "accessed": "2026-12-07"}},
    "measurements": [meas(1, A, "mobile"), meas(2, A, "desktop"), meas(3, B, "mobile"), meas(4, B, "desktop")],
    "probes": [], "fingerprints": [],
    "facts": {
        "rev": {"text": "EUR 80 million", "kind": "source", "source": "s1", "claim": "Revenue 2025", "headline": True, "rechecked": True},
        "shops": {"text": "12", "kind": "observation", "observed": {"url": A, "how": "probe", "at": "2026-12-07"}, "claim": "Country shops", "headline": False, "rechecked": False},
        "weight": {"text": "2.40 MB", "kind": "measurement", "measurement": "m2", "field": "weight", "claim": "Homepage weight", "headline": False, "rechecked": False},
    },
}


def build(ev, mutate=None, check=True):
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "evidence.json").write_text(json.dumps(ev))
    k = Deck(d / "deck.py", kind="snapshot")
    c = dict(
        header=dict(h1_lines=["Twelve Shops,"], em_line="One Catalogue", subtitle="A [[rev]] maker.", wordmark="CLIENT"),
        summary=dict(paras=["Client reported [[rev]].", "It runs [[shops]] shops, and its homepage is clean."],
                     verified=["a", "b", "c", "d"], measured=["Homepage transfers [[weight]]", "b", "c", "d"]),
        strip=[("[[rev]]", "Revenue"), ("[[shops]]", "Shops"), ("[[weight]]", "Homepage")],
        findings=[("T", "Evidence.", ["Tag"])] * 5,
        rows=[("Client &mdash; home", A), ("Rival &mdash; home", B)],
        matrix=[("Dim", "sub", 3, [3, 2], "Open")] * 6,
        questions=["q"] * 3,
    )
    if mutate:
        mutate(c)
    k.header(**c["header"]); k.summary(**c["summary"]); k.intro_strip(c["strip"]); k.findings(c["findings"])
    k.measured(h2="Measured", table=k.perf_table(c["rows"]), rivals=["Rival", "Other"], rows=c["matrix"], reading="Client leads on x.")
    k.next_steps(questions=c["questions"], next_step=["Talk."])
    k.build(offline=True)
    if check:
        r = subprocess.run([sys.executable, str(ROOT / "bin" / "check_evidence.py"), str(d)], capture_output=True, text=True)
        return r.returncode, r.stdout
    return 0, ""


def refused(fn, needle):
    try:
        fn()
    except (DeckError, EvidenceError) as e:
        assert needle in str(e), f"refused, but for another reason: {e}"
        return
    raise AssertionError(f"should have been refused ({needle})")


def ev(**changes):
    e = copy.deepcopy(BASE)
    for path, v in changes.items():
        node = e
        keys = path.split("/")
        for k in keys[:-1]:
            node = node[int(k)] if k.isdigit() else node[k]
        node[int(keys[-1]) if keys[-1].isdigit() else keys[-1]] = v
    return e


def t_clean_snapshot_passes():
    code, out = build(BASE)
    assert code == 0, out


def t_typed_figure_is_caught():
    code, out = build(BASE, lambda c: c["summary"]["paras"].__setitem__(0, "Client reported [[rev]] and 37 percent growth."))
    assert code == 1 and "UNTRACED figure '37'" in out, out


def t_typed_stat_is_refused():
    refused(lambda: build(BASE, lambda c: c.__setitem__("strip", [("EUR 80m", "x"), ("[[shops]]", "y"), ("[[weight]]", "z")]), check=False),
            "typed by hand")


def t_unknown_fact_is_refused():
    refused(lambda: build(BASE, lambda c: c["summary"]["paras"].__setitem__(0, "Client has [[employees]] staff."), check=False),
            "no fact 'employees'")


def t_challenge_page_cannot_be_published():
    refused(lambda: build(ev(**{"measurements/1/challenge_suspected": True, "measurements/1/title": "Access Denied"}), check=False),
            "bot-challenge")


def t_unstable_measurement_cannot_be_published():
    refused(lambda: build(ev(**{"measurements/3/stable": False}), check=False), "disagreed on page weight")


def t_confirmed_unstable_measurement_is_allowed():
    code, out = build(ev(**{"measurements/3/stable": False, "measurements/3/confirmed": True}))
    assert code == 0, out


def t_mixed_headed_and_headless_is_refused():
    refused(lambda: build(ev(**{"measurements/2/headed": True, "measurements/3/headed": True}), check=False), "identical conditions")


def t_measured_fact_must_match_measurement():
    refused(lambda: build(ev(**{"facts/weight/text": "1.90 MB"}), check=False), "does not match the measurement")


def t_headline_fact_must_be_rechecked():
    refused(lambda: build(ev(**{"facts/rev/rechecked": False}), check=False), "not re-checked")


def t_fact_needs_a_real_source():
    refused(lambda: build(ev(**{"facts/rev/source": "s9"}), check=False), "is not in sources")


def t_link_is_refused():
    refused(lambda: build(BASE, lambda c: c["summary"]["paras"].__setitem__(0, 'See <a href="https://x">this</a>. [[rev]]'), check=False),
            "contains a link")


def t_wrong_counts_are_refused():
    refused(lambda: build(BASE, lambda c: c.__setitem__("questions", ["q"] * 4), check=False), "three questions")
    refused(lambda: build(BASE, lambda c: c.__setitem__("findings", [("T", "E", [])] * 4), check=False), "5 findings")


def t_forbidden_phrase_is_caught():
    code, out = build(BASE, lambda c: c["summary"]["paras"].__setitem__(0, "Client reported [[rev]]. Its Lighthouse score is poor."))
    assert code == 1 and "forbidden phrase" in out, out


def t_registered_name_passes():
    e = ev(names=["Model 500"])
    code, out = build(e, lambda c: c["summary"]["paras"].__setitem__(0, "Client reported [[rev]] and sells the Model 500."))
    assert code == 0, out


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("t_")]
    bad = 0
    for n, f in tests:
        try:
            import io, contextlib
            with contextlib.redirect_stdout(io.StringIO()):
                f()
            print(f"  ok    {n[2:].replace('_', ' ')}")
        except AssertionError as e:
            bad += 1
            print(f"  FAIL  {n[2:].replace('_', ' ')}\n        {str(e)[:400]}")
    print(f"\n{len(tests) - bad}/{len(tests)} passed")
    sys.exit(1 if bad else 0)
