# -*- coding: utf-8 -*-
"""Shared deck shell: CSS, header, footer, print rules. Colours, logo and name come from brand.json.

Do not write deck HTML against this file directly - use kit.Deck (kit/deck.py), which calls
render() for you and records where every figure came from.
"""
import pathlib, json, os, base64, html as _html
HERE = pathlib.Path(__file__).resolve().parent
PLACEHOLDER_NAME = "Your Company"


def _rgb(hexcol):
    h = hexcol.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _mix(hexcol, other, t):
    """Blend hexcol towards other (an rgb tuple) by t in 0..1."""
    return "#%02X%02X%02X" % tuple(round(c + (o - c) * t) for c, o in zip(_rgb(hexcol), other))


def load_brand():
    """Read brand.json (or the file KIT_BRAND points at) and derive the colour set."""
    path = pathlib.Path(os.environ.get("KIT_BRAND") or HERE.parent / "brand.json")
    b = json.loads(path.read_text(encoding="utf-8"))
    acc = b.get("accent") or "#1F6F5C"
    if not __import__("re").fullmatch(r"#[0-9A-Fa-f]{6}", acc):
        raise ValueError(f"{path.name}: accent must be a six-digit hex colour like #1F6F5C")
    b["accent"] = acc.upper()
    b["accent_rgb"] = ",".join(map(str, _rgb(acc)))
    dark = sum(_rgb(acc)) < 150          # near-black accent (the shadcn default): darkening it would vanish on black
    b["accent_deep"] = _mix(acc, (255, 255, 255), 0.22) if dark else _mix(acc, (0, 0, 0), 0.18)
    b["accent_on_dark"] = "#FFFFFF" if dark else b["accent"]   # the client's series on the black radar
    b["accent_tint"] = _mix(acc, (255, 255, 255), 0.92)
    b["accent_tint2"] = _mix(acc, (255, 255, 255), 0.86)
    b["accent_light"] = _mix(acc, (255, 255, 255), 0.72 if dark else 0.45)      # accent text on black
    b["logo_uri"] = None
    if b.get("logo"):
        lp = (path.parent / b["logo"])
        mime = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp"}[lp.suffix.lower()]
        b["logo_uri"] = f"data:{mime};base64," + base64.b64encode(lp.read_bytes()).decode()
    b.setdefault("full_label", "eCommerce Opportunity Analysis")
    b.setdefault("snapshot_label", "eCommerce Opportunity Snapshot")
    b.setdefault("font_family", "Roboto")
    b["is_placeholder"] = b.get("name", PLACEHOLDER_NAME) == PLACEHOLDER_NAME
    return b


BRAND = load_brand()


def brand_mark(cls):
    """The author's logo, or its name set in type when no logo is configured."""
    if BRAND["logo_uri"]:
        return f'<img class="{cls}" src="{BRAND["logo_uri"]}" alt="{_html.escape(BRAND["name"])}">'
    return f'<div class="{cls} brand-text">{_html.escape(BRAND["name"])}</div>'


CSS = r'''
  :root {
    --accent: @ACCENT@; --accent-tint: @TINT@; --accent-deep: @DEEP@;
    /* neutrals: shadcn/ui zinc scale */
    --black: #09090B; --ink: #09090B; --gray-dark: #3F3F46; --gray-mid: #71717A;
    --gray-light: #A1A1AA; --cream: #F4F4F5; --cream-dark: #E4E4E7;
    --white: #FFFFFF; --rule: #E4E4E7;
  }
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  html { scroll-behavior: smooth; }
  body { background: var(--white); color: var(--ink); font-family: '@FONT@', sans-serif; font-size: 15px; line-height: 1.75; overflow-x: hidden; }

  header { background: var(--black); padding: 0; position: relative; overflow: hidden; }
  .header-inner { max-width: 1100px; margin: 0 auto; padding: 72px 48px 64px; position: relative; z-index: 2; }
  .header-logo { margin-bottom: 20px; display: flex; flex-direction: column; align-items: flex-start; gap: 14px; }
  .brand-logo { height: 68px; width: auto; display: block; flex-shrink: 0; }
  .brand-text { height: auto; font-weight: 900; font-size: 2rem; letter-spacing: -0.01em; color: var(--white); line-height: 1.1; }
  .client-row { display: flex; align-items: center; gap: 12px; }
  .client-logo { width: auto; flex-shrink: 0; }
  .client-wordmark { font-weight: 800; font-size: 19px; letter-spacing: 0.02em; color: var(--white); white-space: nowrap; }
  .client-row .label { font-weight: 500; font-size: 10px; letter-spacing: 0.14em; text-transform: uppercase; color: var(--white); opacity: 0.8; border-left: 1px solid rgba(255,255,255,0.3); padding-left: 12px; }
  h1 { font-weight: 900; font-size: clamp(2.2rem, 4.2vw, 3.6rem); line-height: 1.05; color: var(--white); max-width: 700px; margin-bottom: 16px; }
  h1 em { font-style: normal; color: var(--white); }
  .header-subtitle { font-size: 0.85rem; color: var(--white); opacity: 0.85; max-width: 620px; margin-top: 16px; }

  .container { max-width: 1100px; margin: 0 auto; padding: 0 48px; }

  .intro-strip { background: var(--accent); padding: 24px 0; }
  .intro-strip .container { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 0; }
  .stat-block { padding: 8px 32px 8px 0; border-right: 1px solid rgba(255,255,255,0.3); }
  .stat-block:last-child { border-right: none; padding-left: 32px; }
  .stat-block:nth-child(2) { padding-left: 32px; }
  .stat-num { font-weight: 800; font-size: 1.6rem; color: var(--white); line-height: 1; }
  .stat-label { font-size: 11px; color: rgba(255,255,255,0.75); letter-spacing: 0.1em; text-transform: uppercase; margin-top: 4px; }

  section { padding: 80px 0; border-bottom: 1px solid var(--rule); }
  section:last-child { border-bottom: none; }
  h2 { font-weight: 700; font-size: clamp(1.35rem, 2.6vw, 2rem); color: var(--black); line-height: 1.15; margin-bottom: 32px; }
  h3 { font-weight: 600; font-size: 0.95rem; line-height: 1.3; color: var(--black); margin-bottom: 12px; margin-top: 36px; }
  p { color: var(--gray-dark); font-size: 0.875rem; line-height: 1.6; margin-bottom: 20px; max-width: 700px; }

  .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 64px; align-items: start; }
  .two-col p { max-width: none; }

  .pull-quote { border-left: 4px solid var(--accent); padding: 24px 28px; background: var(--cream); margin: 32px 0; font-style: italic; font-size: 0.875rem; color: var(--ink); line-height: 1.6; }
  .pull-quote cite { display: block; font-style: normal; font-size: 11px; letter-spacing: 0.1em; text-transform: uppercase; color: var(--gray-mid); margin-top: 12px; }

  .comp-table, .channel-table, .gap-table { width: 100%; border-collapse: collapse; margin-top: 32px; font-size: 0.875rem; }
  .comp-table thead tr, .channel-table thead tr, .gap-table thead tr { background: var(--black); }
  .comp-table th, .channel-table th, .gap-table th { font-size: 10px; letter-spacing: 0.15em; text-transform: uppercase; color: var(--gray-light); padding: 14px 20px; text-align: left; font-weight: 500; }
  .comp-table td, .channel-table td, .gap-table td { padding: 16px 20px; border-bottom: 1px solid var(--rule); color: var(--gray-dark); vertical-align: top; line-height: 1.6; }
  .comp-table tr:nth-child(even) td, .channel-table tr:nth-child(even) td, .gap-table tr:nth-child(even) td { background: var(--cream); }
  .comp-table .name, .channel-table .name, .gap-table .name { font-weight: 600; color: var(--black); }
  .gap-table .horizon { white-space: nowrap; font-weight: 600; color: var(--accent-deep); font-size: 0.8125rem; }

  .callout { background: var(--black); color: var(--white); padding: 48px; margin: 40px 0; border-radius: 8px; position: relative; overflow: hidden; }
  .callout::before { content: '\2192'; position: absolute; right: 40px; top: 40px; font-size: 60px; color: var(--accent); line-height: 1; opacity: 0.7; }
  .callout h3 { font-size: 0.95rem; color: @LIGHT@; margin-bottom: 16px; margin-top: 0; }
  .callout p { color: rgba(255,255,255,0.8); font-size: 0.875rem; line-height: 1.6; max-width: 620px; margin: 0 0 14px; }
  .callout p:last-child { margin-bottom: 0; }

  .note-box { background: var(--accent-tint); border-left: 5px solid var(--accent); border-radius: 0 8px 8px 0; padding: 28px 32px; margin: 40px 0; }
  .note-box h3 { margin-top: 0; margin-bottom: 12px; color: var(--accent-deep); font-size: 0.95rem; }
  .note-box p { color: var(--gray-dark); font-size: 0.85rem; max-width: none; margin-bottom: 12px; }
  .note-box p:last-child { margin-bottom: 0; }

  .tag-list { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 24px; }
  .tag { font-size: 11px; letter-spacing: 0.06em; padding: 7px 14px; border: 1px solid var(--rule); color: var(--gray-mid); background: var(--cream); border-radius: 6px; }
  .tag.accent { border-color: var(--accent); color: var(--accent-deep); background: var(--accent-tint); }

  .narrative-spine { background: var(--cream-dark); border-bottom: 1px solid var(--rule); padding: 40px 0; }
  .spine-inner { display: grid; grid-template-columns: 200px 1fr; gap: 40px; align-items: start; }
  .spine-label { font-size: 10px; letter-spacing: 0.18em; text-transform: uppercase; color: var(--gray-mid); padding-top: 4px; }
  .spine-acts { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 1px; background: var(--rule); border: 1px solid var(--rule); border-radius: 6px; overflow: hidden; }
  .act-block { background: var(--white); padding: 24px; }
  .act-num { font-size: 10px; letter-spacing: 0.15em; text-transform: uppercase; color: var(--accent-deep); margin-bottom: 8px; }
  .act-title { font-weight: 700; font-size: 0.85rem; color: var(--black); margin-bottom: 8px; }
  .act-desc { font-size: 11px; color: var(--gray-mid); line-height: 1.6; }

  .chart-block { margin: 48px 0 0; padding: 36px 40px; background: var(--cream); border: 1px solid var(--rule); border-radius: 6px; }
  .chart-block.dark { background: var(--black); border-color: var(--black); }
  .chart-block.dark .chart-title { color: var(--white); }
  .chart-block.dark .chart-eyebrow { color: @LIGHT@; }
  .chart-block.dark .chart-subtitle, .chart-block.dark .chart-source { color: rgba(255,255,255,0.55); }
  .chart-header { margin-bottom: 28px; }
  .chart-eyebrow { font-size: 10px; letter-spacing: 0.18em; text-transform: uppercase; color: var(--accent-deep); margin-bottom: 6px; }
  .chart-title { font-weight: 700; font-size: 0.95rem; color: var(--black); line-height: 1.2; }
  .chart-subtitle { font-size: 11px; color: var(--gray-mid); margin-top: 4px; }
  .chart-canvas-wrap { position: relative; }
  .chart-source { font-size: 10px; color: var(--gray-light); margin-top: 16px; letter-spacing: 0.04em; }
  .chart-legend { display: flex; flex-wrap: wrap; gap: 18px; margin-top: 18px; }
  .legend-item { display: flex; align-items: center; gap: 7px; font-size: 11px; color: var(--gray-mid); }
  .legend-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
  .charts-row { display: grid; grid-template-columns: 1fr 1fr; gap: 2px; background: var(--rule); border: 1px solid var(--rule); margin: 48px 0 0; border-radius: 6px; overflow: hidden; }
  .charts-row .chart-block { margin: 0; border: none; border-radius: 0; }

  .stack-grid { display: grid; gap: 24px; margin-top: 32px; }
  .stack-card { background: var(--cream); padding: 32px; border-top: 3px solid var(--accent); border-radius: 6px; }
  .stack-card-label { font-size: 10px; letter-spacing: 0.15em; text-transform: uppercase; color: var(--gray-mid); margin-bottom: 12px; }
  .stack-card h3 { margin-top: 0; font-size: 1rem; }
  .stack-card p { font-size: 0.85rem; max-width: none; }
  .stack-card ul { margin: 0; padding-left: 18px; font-size: 0.8125rem; color: var(--gray-dark); line-height: 1.8; }

  .challenges-grid { display: grid; grid-template-columns: 1fr; gap: 0; margin-top: 48px; border-top: 1px solid var(--rule); }
  .challenge-card { background: var(--white); border-bottom: 1px solid var(--rule); padding: 36px 0; display: grid; grid-template-columns: 48px 1fr 2fr auto; gap: 0 40px; align-items: start; }
  .challenge-num { font-size: 11px; letter-spacing: 0.15em; color: var(--gray-light); padding-top: 3px; }
  .challenge-card h3 { font-size: 0.95rem; font-weight: 700; color: var(--black); margin: 0; line-height: 1.3; }
  .challenge-card p { font-size: 0.875rem; line-height: 1.6; color: var(--gray-mid); margin: 0; }
  .challenge-tags { display: flex; flex-wrap: wrap; gap: 6px; justify-content: flex-end; }

  /* measured performance table */
  .ps-wrap { overflow-x: auto; margin-top: 32px; }
  .ps-tbl { width: 100%; border-collapse: collapse; font-size: 0.8125rem; min-width: 620px; }
  .ps-tbl th { background: var(--black); color: var(--gray-light); font-size: 10px; letter-spacing: 0.12em; text-transform: uppercase; padding: 14px 18px; text-align: left; font-weight: 500; }
  .ps-tbl td { padding: 14px 18px; border-bottom: 1px solid var(--rule); vertical-align: middle; color: var(--gray-dark); }
  .ps-tbl tr:nth-child(even) td { background: var(--cream); }
  .ps-tbl .ps-dn { font-weight: 600; color: var(--black); white-space: nowrap; }
  /* Scoped with .ps-tbl (0,2,0) so it outranks ".ps-tbl td" (0,1,1), which would
     otherwise win over a bare ".ps-bad" (0,1,0) and silently kill the colour coding.
     Deliberately NOT "td.ps-bad": older decks put the class on a <span> inside the
     cell, and this selector has to match both markup styles. */
  .ps-tbl .ps-bad  { color: #DC2626; font-weight: 800; }
  .ps-tbl .ps-mid  { color: #D97706; font-weight: 800; }
  .ps-tbl .ps-good { color: #16A34A; font-weight: 800; }
  .table-note { font-size: 0.75rem; color: var(--gray-mid); margin-top: 14px; max-width: none; line-height: 1.7; }

  /* benchmark matrix */
  .bench-wrap { overflow-x: auto; margin-top: 24px; }
  .bench-matrix { width: 100%; border-collapse: collapse; font-size: 0.875rem; min-width: 760px; }
  .bench-matrix thead tr { background: var(--black); }
  .bench-matrix th { font-size: 10px; letter-spacing: 0.12em; text-transform: uppercase; color: var(--gray-light); padding: 14px 16px; text-align: left; font-weight: 500; white-space: nowrap; }
  .bench-matrix thead th.accent-col { color: var(--white); background: var(--accent-deep); }
  .bench-matrix td { padding: 14px 16px; border-bottom: 1px solid var(--rule); vertical-align: middle; }
  .bench-matrix tr:nth-child(even) td { background: var(--cream); }
  .bench-matrix td.accent-col { background: var(--accent-tint); }
  .bench-matrix tr:nth-child(even) td.accent-col { background: @TINT2@; }
  .bench-matrix td.row-label { font-weight: 600; font-size: 0.8125rem; color: var(--black); min-width: 190px; }
  .row-sub { font-size: 10px; color: var(--gray-light); display: block; font-weight: 400; margin-top: 2px; line-height: 1.4; }
  .score-wrap { display: flex; align-items: center; gap: 10px; }
  .score-dots { display: flex; gap: 4px; }
  .dot { width: 10px; height: 10px; border-radius: 50%; border: 1.5px solid var(--rule); background: transparent; flex-shrink: 0; }
  .dot.filled { background: var(--gray-mid); border-color: var(--gray-mid); }
  .dot.filled.accent { background: var(--accent); border-color: var(--accent); }
  .score-label { font-size: 10px; color: var(--gray-mid); white-space: nowrap; }
  .score-label.gap { color: #DC2626; font-weight: 500; }
  .score-label.ok  { color: #16A34A; font-weight: 500; }
  .bench-note { margin-top: 28px; padding: 20px 24px; background: var(--cream); border-left: 3px solid var(--accent); font-size: 0.85rem; color: var(--gray-dark); line-height: 1.65; border-radius: 0 8px 8px 0; }
  .bench-note strong { color: var(--black); }

  .q-list { list-style: none; padding: 0; margin: 24px 0 0; counter-reset: qc; }
  .q-list li { counter-increment: qc; display: flex; gap: 18px; padding: 18px 0; border-bottom: 1px solid var(--rule); font-size: 0.875rem; color: var(--gray-dark); line-height: 1.65; }
  .q-list li:last-child { border-bottom: none; }
  .q-list li::before { content: counter(qc, decimal-leading-zero); font-weight: 800; font-size: 0.7rem; color: var(--accent); min-width: 28px; padding-top: 4px; flex-shrink: 0; }

  .source-list { margin: 24px 0 0; padding-left: 20px; }
  .source-list li { font-size: 0.8125rem; color: var(--gray-mid); line-height: 1.8; margin-bottom: 6px; }

  footer { background: var(--accent); padding: 56px 48px 32px; }
  .footer-inner { max-width: 1100px; margin: 0 auto; padding-bottom: 32px; border-bottom: 1px solid rgba(255,255,255,0.25); display: flex; justify-content: space-between; align-items: flex-start; gap: 40px; flex-wrap: wrap; }
  .footer-logo { height: 44px; width: auto; display: block; margin-bottom: 18px; }
  .footer-tag { font-size: 0.8125rem; color: rgba(255,255,255,0.75); line-height: 1.6; max-width: 340px; margin: 0; }
  .footer-bottom { max-width: 1100px; margin: 24px auto 0; text-align: center; }
  .footer-bottom p { font-size: 11px; color: rgba(255,255,255,0.75); letter-spacing: 0.06em; text-transform: uppercase; max-width: none; margin: 0; }

  .chart-block, .callout, .note-box, .stack-card, .act-block, .pull-quote, .bench-note,
  .challenge-card, .comp-table tr, .channel-table tr, .gap-table tr, .ps-tbl tr, .bench-matrix tr,
  .charts-row, .spine-acts, .stack-grid, .intro-strip, h2, h3 { break-inside: avoid; page-break-inside: avoid; }

  @media (max-width: 900px) {
    .header-inner { padding: 48px 24px 40px; }
    .brand-logo { height: 46px; }
    .brand-text { height: auto; font-size: 1.5rem; }
    .footer-logo { height: 34px; }
    .footer-logo.brand-text { height: auto; }
    .container { padding: 0 24px; }
    .intro-strip .container { grid-template-columns: 1fr; gap: 20px; padding: 24px; }
    .stat-block { border-right: none; border-bottom: 1px solid rgba(255,255,255,0.3); padding: 0 0 20px; }
    .stat-block:last-child { border-bottom: none; padding-bottom: 0; padding-left: 0; }
    .stat-block:nth-child(2) { padding-left: 0; }
    .two-col { grid-template-columns: 1fr; gap: 32px; }
    .challenge-card { grid-template-columns: 1fr; gap: 12px; }
    .challenge-tags { justify-content: flex-start; }
    .callout { padding: 32px 24px; }
    .callout::before { display: none; }
    .note-box { padding: 24px 22px; }
    section { padding: 56px 0; }
    .spine-inner { grid-template-columns: 1fr; gap: 20px; }
    .spine-acts { grid-template-columns: 1fr; }
    .charts-row { grid-template-columns: 1fr; }
    .chart-block { padding: 24px 20px; }
    .stack-grid { grid-template-columns: 1fr !important; }
  }

  @media (prefers-reduced-motion: no-preference) {
    @keyframes fadeUp { from { opacity: 0; transform: translateY(24px); } to { opacity: 1; transform: translateY(0); } }
    .header-inner > * { animation: fadeUp 0.6s ease both; }
    .header-inner > *:nth-child(1) { animation-delay: 0.1s; }
    .header-inner > *:nth-child(2) { animation-delay: 0.2s; }
    .header-inner > *:nth-child(3) { animation-delay: 0.35s; }
  }

  /* ---- printing from a browser ---- */
  @page { size: A4 landscape; margin: 0; }
  @media print {
    html, body { background: var(--white); }
    body { -webkit-print-color-adjust: exact; print-color-adjust: exact; font-size: 15px; }
    .container { max-width: none; }
    header { min-height: 210mm; display: flex; align-items: center; page-break-after: always; }
    .header-inner { width: 100%; padding-top: 0; padding-bottom: 0; }
    .header-inner > * { animation: none !important; }
    section { padding: 40px 0; }
    section#executive-summary { padding-top: 56px; }
    h2 { margin-bottom: 24px; }
    .callout, .note-box { margin: 32px 0; }
    .charts-row { margin-top: 36px; }
    .challenge-card { padding: 28px 0; }
    footer { page-break-inside: avoid; }
    a { text-decoration: none; color: inherit; }
    .intro-strip, .narrative-spine, .ps-wrap, .bench-wrap, .q-list li, .stack-card,
    .note-box, .callout, .chart-block, .act-block, .challenge-card, .bench-note,
    .comp-table tr, .channel-table tr, .gap-table tr, .ps-tbl tr, .bench-matrix tr,
    .source-list li, h2, h3 { page-break-inside: avoid; }
    h2, h3 { page-break-after: avoid; }
    .ps-wrap, .bench-wrap { overflow-x: visible; }
    .stack-grid, .charts-row, .challenges-grid, .spine-acts,
    .comp-table, .channel-table, .gap-table, .ps-tbl, .bench-matrix { page-break-inside: auto; break-inside: auto; }
    thead { display: table-header-group; }
    .challenge-card, .stack-card, .act-block, .note-box, .callout { page-break-inside: avoid !important; break-inside: avoid !important; }
    #benchmark, #opportunity, #takeaways, #validation, #sources { page-break-before: always; }
    .challenges-grid { display: block; }
  }
'''

CSS = (CSS.replace("@ACCENT@", BRAND["accent"]).replace("@TINT@", BRAND["accent_tint"])
       .replace("@DEEP@", BRAND["accent_deep"]).replace("@TINT2@", BRAND["accent_tint2"])
       .replace("@LIGHT@", BRAND["accent_light"]).replace("@FONT@", BRAND["font_family"]))


def dots(score, accent=False, label=None, label_cls=""):
    """5-dot score cell."""
    d = "".join(
        f'<div class="dot filled{" accent" if accent else ""}"></div>' if i < score else '<div class="dot"></div>'
        for i in range(5)
    )
    lab = f'<span class="score-label {label_cls}">{label}</span>' if label else ""
    return f'<div class="score-wrap"><div class="score-dots">{d}</div>{lab}</div>'


def bench_row(dim, sub, own, rivals, label=None, label_cls=""):
    """own = int; rivals = list of ints"""
    cells = f'<td class="accent-col">{dots(own, True, label, label_cls)}</td>'
    cells += "".join(f"<td>{dots(r)}</td>" for r in rivals)
    return f'<tr><td class="row-label">{dim}<span class="row-sub">{sub}</span></td>{cells}</tr>'




CHARTJS_CDN = '<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>'


def render(*, title, h1, subtitle, client_logo, label, body, charts_js,
           footer_line, year, footer_label="eCommerce Opportunity Analysis", offline=False):
    """Return the complete HTML document as a string.

    offline=True inlines the bundled Chart.js instead of loading it from the CDN, so the deck
    renders with no network at all (adds about 200 KB).
    """
    font_link = f'<link href="{BRAND["font_url"]}" rel="stylesheet">' if BRAND.get("font_url") else ""
    tagline = f'<p class="footer-tag">{_html.escape(BRAND["footer_tagline"])}</p>' if BRAND.get("footer_tagline") else ""
    brand_name = _html.escape(BRAND["name"])
    rgb = BRAND["accent_rgb"]
    chartjs = ("<script>" + (HERE / "assets" / "chart.umd.min.js").read_text(encoding="utf-8") + "</script>"
               if offline else CHARTJS_CDN)
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
{font_link}
{chartjs}
<style>{CSS}</style>
</head>
<body>

<!-- HEADER -->
<header>
  <div class="header-inner">
    <div class="header-logo">
      {brand_mark("brand-logo")}
      <div class="client-row">
        {client_logo}
        <span class="label">{label}</span>
      </div>
    </div>
    <h1>{h1}</h1>
    <div class="header-subtitle">{subtitle}</div>
  </div>
</header>

{body}

<footer>
  <div class="footer-inner">
    <div>
      {brand_mark("footer-logo")}
      {tagline}
    </div>
  </div>
  <div class="footer-bottom">
    <p>&copy; {year} {brand_name} | {footer_label} prepared for {footer_line}</p>
  </div>
</footer>

<script>
Chart.defaults.font.family = "'@FONT@', sans-serif";
Chart.defaults.color = '#71717A';
const ACCENT = '@ACCENT@';
const ACCENT_T = 'rgba({rgb},0.16)';
const ACCENT_T2 = 'rgba({rgb},0.45)';
const RED = '#DC2626', RED_T = 'rgba(220,38,38,0.18)';
const GREEN = '#16A34A', GREEN_T = 'rgba(22,163,74,0.18)';
const AMBER = '#D97706', AMBER_T = 'rgba(217,119,6,0.18)';
const GRAY = '#71717A', GRAY_T = 'rgba(113,113,122,0.25)';
{charts_js}
</script>
</body>
</html>
'''
    return html
