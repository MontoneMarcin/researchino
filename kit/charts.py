# -*- coding: utf-8 -*-
"""Chart builders. Each returns a Chart: the HTML block, the Chart.js init code, and a record
for the manifest saying where the plotted numbers came from.

bar() and doughnut() plot facts - pass fact ids, never raw numbers.
bubble() and the radar are judgement: positions and 1-5 scores are the author's analysis and are
recorded as such. custom() is the escape hatch and is flagged by the evidence check.
"""
import json
from .evidence import EvidenceError
from .shell import BRAND

PALETTE = [("ACCENT", "ACCENT_T2"), ("RED", "RED_T"), ("GREEN", "GREEN_T"), ("AMBER", "AMBER_T"), ("GRAY", "GRAY_T")]
HEX = {"ACCENT": BRAND["accent"], "RED": "#DC2626", "GREEN": "#16A34A", "AMBER": "#D97706", "GRAY": "#71717A"}


class Chart:
    def __init__(self, cid, block, js, record):
        self.id, self.block, self.js, self.record = cid, block, js, record


def _block(ev, cid, eyebrow, title, subtitle, source, height, dark=False, extra="", wrap_style="", style=""):
    r = ev.resolve
    return f'''<div class="chart-block{' dark' if dark else ''}"{f' style="{style}"' if style else ''}>
  <div class="chart-header">
    <div class="chart-eyebrow">{r(eyebrow)}</div>
    <div class="chart-title">{r(title)}</div>
    <div class="chart-subtitle">{r(subtitle)}</div>
  </div>
  <div class="chart-canvas-wrap"{f' style="{wrap_style}"' if wrap_style else ''}><canvas id="{cid}" height="{height}"></canvas></div>{extra}
  <div class="chart-source"{' style="text-align:center;"' if dark else ''}>{r(source)}</div>
</div>'''


def _j(x):
    return json.dumps(x, ensure_ascii=False)


def bar(ev, cid, *, eyebrow, title, subtitle, source, items, prefix="", suffix="", decimals=2):
    """items = [(label, fact_id, highlight)] - highlight=True draws the bar in the brand accent."""
    if not source:
        raise EvidenceError(f"chart {cid}: a bar chart needs a source line")
    labels = [ev.resolve(i[0], plain=True) for i in items]
    vals = [ev.value(i[1]) for i in items]
    cols = ["ACCENT" if (len(i) > 2 and i[2]) else "'rgba(113,113,122,0.45)'" for i in items]
    top = max(vals) * 1.12 if vals else 1
    js = f'''(function(){{ new Chart(document.getElementById('{cid}'), {{
  type:'bar',
  data:{{labels:{_j(labels)}, datasets:[{{data:{_j(vals)}, backgroundColor:[{",".join(cols)}], borderRadius:2}}]}},
  options:{{responsive:true, plugins:{{legend:{{display:false}},
    tooltip:{{callbacks:{{label:ctx=>' {prefix}'+ctx.parsed.y.toFixed({decimals})+'{suffix}'}}}}}},
    scales:{{x:{{grid:{{display:false}},ticks:{{font:{{size:10}}}}}},
      y:{{grid:{{color:'rgba(0,0,0,0.06)'}},ticks:{{font:{{size:10}},callback:v=>'{prefix}'+v+'{suffix}'}},min:0,suggestedMax:{top:.4g}}}}}}}
}});}})();'''
    rec = {"id": cid, "type": "bar", "facts": [i[1] for i in items]}
    return Chart(cid, _block(ev, cid, eyebrow, title, subtitle, source, 220), js, rec)


def doughnut(ev, cid, *, eyebrow, title, subtitle, source, items):
    """items = [(label, fact_id)] - first slice is drawn in the brand accent."""
    if not source:
        raise EvidenceError(f"chart {cid}: a doughnut chart needs a source line")
    labels = [ev.resolve(i[0], plain=True) for i in items]
    vals = [ev.value(i[1]) for i in items]
    shades = ["ACCENT", "'#DC2626'", "'rgba(220,38,38,0.40)'", "'rgba(113,113,122,0.55)'",
              "'rgba(113,113,122,0.35)'", "'rgba(113,113,122,0.18)'"]
    cols = [shades[min(i, len(shades) - 1)] for i in range(len(items))]
    js = f'''(function(){{ new Chart(document.getElementById('{cid}'), {{
  type:'doughnut',
  data:{{labels:{_j(labels)}, datasets:[{{data:{_j(vals)}, backgroundColor:[{",".join(cols)}], borderColor:'#F4F4F5', borderWidth:2}}]}},
  options:{{responsive:true, aspectRatio:1.36, cutout:'58%', plugins:{{
    legend:{{position:'right',labels:{{font:{{size:10}},boxWidth:10,padding:9}}}},
    tooltip:{{callbacks:{{label:ctx=>' '+ctx.label}}}}}}}}
}});}})();'''
    rec = {"id": cid, "type": "doughnut", "facts": [i[1] for i in items]}
    return Chart(cid, _block(ev, cid, eyebrow, title, subtitle, source, 220), js, rec)


def bubble(ev, cid, *, title, subtitle, source, x_label, y_label, players,
           eyebrow="Competitive Pressure Map"):
    """players = [(legend label, x, y, radius)] on 0-10 axes; the first one is the client.

    Positions are judgement, not data. The subtitle must say what bubble size stands for.
    """
    if "size" not in subtitle.lower():
        raise EvidenceError(f"chart {cid}: the subtitle must say what bubble size indicates")
    ds = []
    for i, (label, x, y, r) in enumerate(players):
        line, fill = PALETTE[min(i, len(PALETTE) - 1)]
        ds.append(f"{{label:{_j(ev.resolve(label, plain=True))}, data:[{{x:{x},y:{y},r:{r}}}], "
                  f"backgroundColor:{fill}, borderColor:{line}, borderWidth:{2.5 if i == 0 else 1.5}}}")
    js = f'''(function(){{ new Chart(document.getElementById('{cid}'), {{
  type:'bubble',
  data:{{datasets:[
    {(","+chr(10)+"    ").join(ds)}
  ]}},
  options:{{responsive:true, aspectRatio:2.3, plugins:{{legend:{{position:'bottom',labels:{{font:{{size:10}},boxWidth:10,padding:12}}}},
    tooltip:{{callbacks:{{label:ctx=>' '+ctx.dataset.label}}}}}},
    scales:{{x:{{title:{{display:true,text:{_j(x_label + " →")},font:{{size:10}}}},grid:{{color:'rgba(0,0,0,0.06)'}},min:0,max:11,ticks:{{display:false}}}},
      y:{{title:{{display:true,text:{_j(y_label + " →")},font:{{size:10}}}},grid:{{color:'rgba(0,0,0,0.06)'}},min:0,max:10,ticks:{{display:false}}}}}}}}
}});}})();'''
    rec = {"id": cid, "type": "bubble", "judgement": True, "players": [p[0] for p in players]}
    return Chart(cid, _block(ev, cid, eyebrow, title, subtitle, source, 260), js, rec)


def radar(ev, cid, *, title, subtitle, dims, series, source=None):
    source = source or BRAND["name"] + " analysis"
    """series = [(name, [scores])] - built by Deck.benchmark() from the matrix rows."""
    ds, legend = [], []
    for i, (name, scores) in enumerate(series):
        line, _ = PALETTE[min(i, len(PALETTE) - 1)]
        rgb = {"ACCENT": BRAND["accent_rgb"], "RED": "220,38,38", "GREEN": "22,163,74",
               "AMBER": "217,119,6", "GRAY": "113,113,122"}[line]
        col, dot = line, HEX[line]
        if i == 0:                              # the radar sits on black: a dark accent must flip to white
            dot = BRAND["accent_on_dark"]
            col = _j(dot)
            rgb = ",".join(str(int(dot[k:k + 2], 16)) for k in (1, 3, 5))
        ds.append(f"{{label:{_j(name)}, data:{_j(scores)}, backgroundColor:'rgba({rgb},{0.22 if i == 0 else 0.14})', "
                  f"borderColor:{col}, borderWidth:{2 if i == 0 else 1.5}, pointBackgroundColor:{col}, pointRadius:{4 if i == 0 else 3}}}")
        legend.append(f'<div class="legend-item" style="color:#FFF"><div class="legend-dot" style="background:{dot}"></div>{name}</div>')
    js = f'''(function(){{ new Chart(document.getElementById('{cid}'), {{
  type:'radar',
  data:{{labels:{_j(dims)}, datasets:[
    {(","+chr(10)+"    ").join(ds)}
  ]}},
  options:{{responsive:true, aspectRatio:1.15, plugins:{{legend:{{display:false}},
    tooltip:{{callbacks:{{label:ctx=>' '+ctx.dataset.label+': '+ctx.parsed.r+'/5'}}}}}},
    scales:{{r:{{min:0,max:5,ticks:{{stepSize:1,font:{{size:9}},color:'rgba(255,255,255,0.35)',backdropColor:'transparent'}},
      grid:{{color:'rgba(255,255,255,0.12)'}},angleLines:{{color:'rgba(255,255,255,0.14)'}},
      pointLabels:{{font:{{size:10}},color:'rgba(255,255,255,0.78)'}}}}}}}}
}});}})();'''
    extra = f'\n  <div class="chart-legend" style="justify-content:center;">{"".join(legend)}</div>'
    block = _block(ev, cid, "Visual Benchmark", title, subtitle, source, 330, dark=True, extra=extra,
                   wrap_style="max-width:620px;margin:0 auto;", style="margin-top:32px;")
    rec = {"id": cid, "type": "radar", "judgement": True, "from": "benchmark matrix rows"}
    return Chart(cid, block, js, rec)


def custom(ev, cid, *, eyebrow, title, subtitle, source, js, facts=(), height=220):
    """Hand-written Chart.js. The evidence check reports it so a reviewer looks at the numbers."""
    for f in facts:
        ev.fact(f)
    rec = {"id": cid, "type": "custom", "custom_js": True, "facts": list(facts)}
    return Chart(cid, _block(ev, cid, eyebrow, title, subtitle, source, height), js, rec)
