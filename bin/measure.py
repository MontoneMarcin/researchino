#!/usr/bin/env python3
"""Measure pages for performance and accessibility and write the results into a deck's evidence file.

  bin/measure.py decks/<slug> URL [URL ...] [--headed] [--runs N]

Per URL and viewport (mobile 390 px, desktop 1,440 px): layout shift (CLS), LCP, time to first
byte, bytes transferred, request count, DOM size, axe-core violations. Results are appended to
evidence.json as measurements m1, m2, ... and the ids are printed.

Rules this script enforces so nobody has to remember them:
  * Page weight is counted through the Chrome DevTools Protocol (encoded bytes, cross-origin
    assets included) seven seconds after the load event. Short windows under-report heavy pages:
    one homepage read 1.5 MB on a first pass and 37 MB once its video finished.
  * axe-core is injected from the bundled copy with CSP bypassed. Strict-CSP sites block the CDN
    copy and the run would otherwise fail silently.
  * Every URL is measured --runs times (default 2). If the runs disagree on page weight by more
    than 30 percent, both are marked unstable and cannot be published until you find out why and
    confirm one with bin/evidence.py confirm.
  * A page that looks like a bot challenge or an error page (403/429/503, "Access Denied",
    "Just a moment", almost no text) is marked challenge_suspected and cannot be published.
    Re-run with --headed. If one site needs --headed, measure every site in the table --headed:
    the client and its rivals must be measured under identical conditions.

Describe results as "measured in Chromium via Playwright with axe-core", never as a Lighthouse
or PageSpeed score.
"""
import json, datetime, re
from _common import ROOT, evidence_path, need_playwright
from kit.evidence import Evidence

AXE_SRC = (ROOT / "kit" / "assets" / "axe.min.js").read_text(encoding="utf-8")
SETTLE_MS = 7000
MOBILE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
CHALLENGE = re.compile(r"access denied|just a moment|attention required|are you a robot|captcha|"
                       r"pardon our interruption|request blocked|unusual traffic|verify you are human|"
                       r"forbidden|bot detection|incident id", re.I)

VITALS_JS = """() => new Promise(res => {
  let lcp=0, cls=0;
  try{ new PerformanceObserver(l=>{for(const e of l.getEntries()) lcp=Math.max(lcp,e.startTime);}).observe({type:'largest-contentful-paint',buffered:true}); }catch(e){}
  try{ new PerformanceObserver(l=>{for(const e of l.getEntries()) if(!e.hadRecentInput) cls+=e.value;}).observe({type:'layout-shift',buffered:true}); }catch(e){}
  setTimeout(()=>{
    const nav=performance.getEntriesByType('navigation')[0]||{};
    const t=(document.body?document.body.innerText:'').replace(/\\s+/g,' ').trim();
    res({lcp:Math.round(lcp), cls:+cls.toFixed(3), ttfb:Math.round(nav.responseStart||0),
         dom:document.getElementsByTagName('*').length, title:document.title,
         text_chars:t.length, text_head:t.slice(0,300)});
  },1500);
})"""
AXE_JS = """() => axe.run(document,{resultTypes:['violations']}).then(r=>({
  total:r.violations.length,
  serious:r.violations.filter(v=>['serious','critical'].includes(v.impact)).length,
  nodes:r.violations.reduce((a,v)=>a+v.nodes.length,0),
  rules:r.violations.sort((a,b)=>b.nodes.length-a.nodes.length).map(v=>({id:v.id,impact:v.impact,n:v.nodes.length}))
}))"""


def measure(pw, url, mobile, headed):
    vp = {"width": 390, "height": 844} if mobile else {"width": 1440, "height": 900}
    browser = pw.chromium.launch(headless=not headed)
    ctx = browser.new_context(viewport=vp, bypass_csp=True, user_agent=MOBILE_UA if mobile else None)
    page = ctx.new_page()
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")
    total = {"bytes": 0, "requests": 0, "largest": (0, "")}
    urls = {}
    cdp.on("Network.requestWillBeSent", lambda e: urls.__setitem__(e["requestId"], e["request"]["url"]))

    def finished(e):
        n = int(e.get("encodedDataLength") or 0)
        total["bytes"] += n
        total["requests"] += 1
        if n > total["largest"][0]:
            total["largest"] = (n, urls.get(e["requestId"], "")[:200])
    cdp.on("Network.loadingFinished", finished)

    out = {"url": url, "mode": "mobile" if mobile else "desktop", "headed": bool(headed),
           "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
           "settle_ms": SETTLE_MS, "axe_version": "4.10.2"}
    try:
        resp = page.goto(url, wait_until="load", timeout=60000)
        page.wait_for_timeout(SETTLE_MS)
        out["status"] = resp.status if resp else None
        out["final_url"] = page.url
        out.update(page.evaluate(VITALS_JS))
        out["transfer_bytes"] = total["bytes"]
        out["requests"] = total["requests"]
        out["largest_asset"] = {"bytes": total["largest"][0], "url": total["largest"][1]}
        page.add_script_tag(content=AXE_SRC)
        page.wait_for_timeout(800)
        out["axe"] = page.evaluate(AXE_JS)
        out["challenge_suspected"] = bool(
            (out["status"] or 0) in (401, 403, 429, 503)
            or CHALLENGE.search(out.get("title") or "")
            or (out["text_chars"] < 600 and CHALLENGE.search(out.get("text_head") or ""))
            or out["text_chars"] < 80)
    except Exception as e:                      # noqa: BLE001 - record and carry on with the next URL
        out["error"] = str(e).splitlines()[0][:200]
    browser.close()
    return out


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck"); ap.add_argument("urls", nargs="+")
    ap.add_argument("--headed", action="store_true"); ap.add_argument("--runs", type=int, default=2)
    a = ap.parse_args()
    args, headed, runs = [a.deck] + a.urls, a.headed, a.runs
    ev = Evidence(evidence_path(args[0]))
    sync_playwright = need_playwright()
    with sync_playwright() as pw:
        for url in args[1:]:
            for mobile in (True, False):
                results = [measure(pw, url, mobile, headed) for _ in range(runs)]
                ok = [r for r in results if not r.get("error")]
                if len(ok) >= 2:
                    w = [r["transfer_bytes"] for r in ok]
                    stable = max(w) <= 1.3 * max(min(w), 1)
                    for r in ok:
                        r["stable"] = stable
                for i, r in enumerate(results, 1):
                    r["run"] = i
                    mid = ev.add_measurement(r)
                    if r.get("error"):
                        line = f"ERROR {r['error']}"
                    else:
                        line = (f"cls {r['cls']:.3f}  weight {r['transfer_bytes']/1e6:.2f} MB  ttfb {r['ttfb']} ms  "
                                f"axe {r['axe']['total']} rules/{r['axe']['nodes']} elements  status {r['status']}")
                        if r.get("challenge_suspected"):
                            line += "   !! LOOKS LIKE A BOT-CHALLENGE OR ERROR PAGE - re-run with --headed"
                        if r.get("stable") is False:
                            line += "   !! RUNS DISAGREE ON WEIGHT - investigate before publishing"
                    print(f"{mid:>4}  {r['mode']:<7} {url}\n      {line}", flush=True)
                ev.save()
    print(f"\nsaved to {ev.path}")


if __name__ == "__main__":
    main()
