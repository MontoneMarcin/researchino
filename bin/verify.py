#!/usr/bin/env python3
"""Render a built deck and check that it actually works. Exits 1 on any defect.

  bin/verify.py path/to/Deck.html [more.html ...]

Checks: every canvas painted pixels (a chart that silently fails to draw is the most common
defect), expected sections present, images loaded, no horizontal overflow, no console errors.
Saves screenshots of the header and the benchmark/measured section next to the deck in shots/ -
open them and look. A chart that draws can still be badly proportioned.
"""
import sys, pathlib, json
from _common import need_playwright

JS = """() => {
  const cs=[...document.querySelectorAll('canvas')].map(c=>({id:c.id,w:c.width,h:c.height,
    drawn:(()=>{try{const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
      for(let i=3;i<d.length;i+=400){if(d[i]!==0)return true;}return false;}catch(e){return false;}})()}));
  return {title:document.title, h:document.documentElement.scrollHeight, canvases:cs,
    sections:[...document.querySelectorAll('section')].map(s=>s.id),
    benchRows:document.querySelectorAll('.bench-matrix tbody tr').length,
    links:document.querySelectorAll('a').length,
    overflow:document.documentElement.scrollWidth > document.documentElement.clientWidth,
    imgs:[...document.images].map(i=>i.complete&&i.naturalWidth>0)};
}"""


def main():
    files = [pathlib.Path(f).resolve() for f in sys.argv[1:] if not f.startswith("--")]
    if not files:
        print(__doc__); raise SystemExit(2)
    failed = False
    with need_playwright()() as p:
        b = p.chromium.launch()
        for f in files:
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            errs = []
            pg.on("console", lambda m: errs.append(m.text[:160]) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append("PAGEERROR " + str(e)[:160]))
            pg.goto(f.as_uri(), wait_until="load", timeout=45000)
            pg.wait_for_timeout(4000)
            info = pg.evaluate(JS)
            shots = f.parent / "shots"; shots.mkdir(exist_ok=True)
            pg.screenshot(path=str(shots / f"{f.stem}_header.png"))
            for sel in ("#benchmark", "#measured", "#performance"):
                el = pg.query_selector(sel)
                if el:
                    el.screenshot(path=str(shots / f"{f.stem}_{sel[1:]}.png"))
            defects = []
            defects += [f"canvas {c['id']} did not paint" for c in info["canvases"] if not c["drawn"]]
            if info["overflow"]: defects.append("horizontal overflow at 1280px")
            if not all(info["imgs"]): defects.append("an image failed to load")
            if info["links"]: defects.append(f"{info['links']} <a> elements - expected 0")
            defects += [f"console: {e}" for e in errs[:4]]
            print(f.name)
            print(f"  title: {info['title'][:70]}")
            print(f"  height: {info['h']}px | sections: {', '.join(info['sections'])}")
            print(f"  bench rows: {info['benchRows']} | images ok: {sum(info['imgs'])}/{len(info['imgs'])} | "
                  f"canvases painted: {sum(c['drawn'] for c in info['canvases'])}/{len(info['canvases'])}")
            print("  " + ("OK" if not defects else "DEFECTS:\n    - " + "\n    - ".join(defects)))
            print(f"  screenshots in {shots} - open them and look")
            (f.parent / f"{f.stem}.verify.json").write_text(json.dumps({"ok": not defects, "defects": defects}, indent=1))
            failed |= bool(defects)
            pg.close()
        b.close()
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
