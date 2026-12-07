#!/usr/bin/env python3
"""Render a page and record what a visitor actually sees.

  bin/probe_site.py decks/<slug> URL [URL ...] [--shots] [--headed]

Many findings are only visible after JavaScript runs: whether prices appear to an anonymous
visitor, what the navigation really offers, whether a domain resolves into a marketing site or
straight into a login-gated shop. Never assert what a user sees without having rendered it.

Appends to the evidence file's "probes": title, visible text extract, nav items, form inputs,
price and login hits, declared vs. detected language, outbound hosts, and the API paths the page
called (platforms often show there and nowhere else: /occ/ for SAP Commerce, /INTERSHOP/web/WFS/,
/rest/V1/ for Magento, /store-api/ for Shopware). An observation fact can then cite the probe.
"""
import sys, json, re, datetime
from _common import evidence_path, deck_dir, need_playwright
from kit.evidence import Evidence

LANG_HINTS = {
    "pl": r"\b(nie|jest|dla|oraz|się|który|Twoje|Twój|jak|aby|wszystk\w*)\b",
    "de": r"\b(und|oder|nicht|mit|für|Sie|Ihre|werden|kann)\b",
    "en": r"\b(the|and|with|your|for|from|that|this|our)\b",
}
API_HINT = re.compile(r"/occ/|/INTERSHOP/|/rest/V1/|/store-api/|/graphql|/api/|/wp-json/|/_next/|/_nuxt/", re.I)


def detect_lang(text):
    scores = {k: len(re.findall(p, text, re.I)) for k, p in LANG_HINTS.items()}
    top = max(scores, key=scores.get)
    return (top if scores[top] else "?"), scores


def probe(browser, url, shots_dir=None):
    pg = browser.new_page(viewport={"width": 1440, "height": 900})
    api = set()
    pg.on("request", lambda r: api.add(re.sub(r"\?.*", "", r.url)[:140]) if API_HINT.search(r.url) else None)
    out = {"url": url, "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}
    try:
        resp = pg.goto(url, wait_until="domcontentloaded", timeout=45000)
        pg.wait_for_timeout(4500)
        out["status"] = resp.status if resp else None
        out["final_url"] = pg.url
        info = pg.evaluate("""() => {
          const t = document.body.innerText.replace(/\\s+/g,' ').trim();
          return {
            title: document.title, declaredLang: document.documentElement.lang || null,
            chars: t.length, text: t.slice(0, 1000),
            nav: [...document.querySelectorAll('nav a, header a')].map(a=>a.innerText.trim()).filter(Boolean).slice(0,30),
            inputs: [...document.querySelectorAll('input,select')].map(i=>(i.type||i.tagName)+':'+(i.name||i.id||i.placeholder||'')).slice(0,15),
            priceHits: (t.match(/(?:€|zł|PLN|EUR|USD|CHF|\\$)\\s?\\d/g)||[]).length,
            loginHits: (t.match(/\\b(log ?in|sign ?in|zaloguj|anmelden|login)\\b/gi)||[]).length,
            hosts: [...new Set([...document.querySelectorAll('a[href^="http"]')]
                     .map(a=>{try{return new URL(a.href).host}catch(e){return null}}).filter(Boolean))].slice(0,15)
          };
        }""")
        out.update(info)
        lang, scores = detect_lang(info["text"])
        out["detectedLang"], out["langScores"] = lang, scores
        out["langMismatch"] = bool(info["declaredLang"] and lang != "?"
                                   and not info["declaredLang"].lower().startswith(lang))
        out["apiPaths"] = sorted(api)[:25]
        if shots_dir:
            shots_dir.mkdir(parents=True, exist_ok=True)
            name = re.sub(r"[^A-Za-z0-9]+", "_", url).strip("_")[:60]
            pg.screenshot(path=str(shots_dir / f"{name}.png"), full_page=False)
            out["shot"] = f"shots/{name}.png"
    except Exception as e:                      # noqa: BLE001
        out["error"] = str(e).splitlines()[0][:200]
    pg.close()
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__); raise SystemExit(2)
    ev = Evidence(evidence_path(args[0]))
    shots = deck_dir(args[0]) / "shots" if "--shots" in sys.argv else None
    with need_playwright()() as p:
        b = p.chromium.launch(headless="--headed" not in sys.argv)
        for u in args[1:]:
            r = probe(b, u, shots)
            r["id"] = f"p{len(ev.d['probes']) + 1}"
            ev.d["probes"].append(r)
            ev.save()
            print(json.dumps(r, ensure_ascii=False, indent=1))
            print("-" * 70)
        b.close()
    print(f"saved to {ev.path}")
