"""Build the single-file dashboard from the exported tables.

No external CSS, no CDN, no fonts: every chart is inline SVG so the page works
offline, inside a sandboxed preview, and as a GitHub Pages file.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent        # works flat or in folders
OUT = ROOT / "exports" if (ROOT / "exports").is_dir() else ROOT
SITE = ROOT                   # repo root: the dashboard sits beside README.md

BG, PANEL, PANEL2 = "#0c0f0d", "#141a16", "#1a221c"
LINE, TEXT, MUTED = "rgba(255,255,255,.10)", "#eef4e9", "#9aa89c"
LIME, ORANGE, BLUE, VIOLET = "#c3f53c", "#ff9a5a", "#7cc0ff", "#c9a7ff"

MONTHS = ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06",
          "2025-07", "2025-08", "2025-09", "2025-10", "2025-11"]
SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]


def read(name):
    with open(OUT / name, newline="") as f:
        return list(csv.DictReader(f))


cash = [{k: (float(v) if k.endswith("_byn") else v) for k, v in r.items()} for r in read("monthly_cashflow.csv")]
chg = [{k: (float(v) if v not in ("", "nan", "None") and k != "month" and k != "higher_than_previous_yn" else v)
        for k, v in r.items()} for r in read("monthly_change.csv")]
grid = [{k: (float(v) if k in ("spent_byn", "difference_byn", "percent_of_typical", "typical_month_byn") else v)
         for k, v in r.items()} for r in read("monthly_vs_typical_full.csv")]
def _num(key, v):
    if key in ("category", "recurring_yn"):
        return v
    return None if v in ("", "nan", "None") else float(v)


rec = [{k: _num(k, v) for k, v in r.items()} for r in read("recurring_candidates.csv")]

TOT_CONS = sum(r["consumption_byn"] for r in cash)
TOT_TR = sum(r["transfer_byn"] for r in cash)
TOT_UN = sum(r["unclassified_byn"] for r in cash)
TOT_ALL = sum(r["all_outflow_byn"] for r in cash)
NONCONS = 100 * (TOT_TR + TOT_UN) / TOT_ALL
TYPICAL = round(TOT_CONS / 11, 2)
REG7 = round(sum(r["typical_month_byn"] for r in rec if r["recurring_yn"] == "Y"), 2)
SHARE7 = round(100 * REG7 / TYPICAL, 1)
ROWS = sum(int(r["transaction_rows"]) for r in cash)
ZERO = sum(1 for r in grid if r["spent_byn"] == 0)


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def fmt(v):
    return f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.2f}"


# ---------------------------------------------------------------- chart 1: stacked outflow
def stacked_outflow():
    W, H = 760, 340
    pad_l, pad_r, pad_t, pad_b = 52, 12, 26, 44
    plot_w, plot_h = W - pad_l - pad_r, H - pad_t - pad_b
    ymax = 3500
    bw = plot_w / len(cash) * 0.62
    step = plot_w / len(cash)
    parts = []
    for gv in range(0, ymax + 1, 500):
        y = pad_t + plot_h - gv / ymax * plot_h
        parts.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{W-pad_r}" y2="{y:.1f}" stroke="{LINE}"/>')
        parts.append(f'<text x="{pad_l-8}" y="{y+4:.1f}" text-anchor="end" font-size="10" fill="{MUTED}">{gv:,}</text>')
    for i, r in enumerate(cash):
        cx = pad_l + step * i + step / 2
        x = cx - bw / 2
        base = pad_t + plot_h
        for key, colour, label in (("consumption_byn", LIME, "Consumption"),
                                   ("transfer_byn", BLUE, "Loan given"),
                                   ("unclassified_byn", ORANGE, "Other")):
            v = r[key]
            if v <= 0:
                continue
            h = v / ymax * plot_h
            base -= h
            parts.append(
                f'<rect x="{x:.1f}" y="{base:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{colour}" rx="2">'
                f'<title>{label} · {r["month"]} · {v:,.0f} BYN</title></rect>')
        parts.append(f'<text x="{cx:.1f}" y="{H-pad_b+18}" text-anchor="middle" font-size="11" fill="{MUTED}">{SHORT[i]}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{pad_t+plot_h - r["all_outflow_byn"]/ymax*plot_h - 6:.1f}" '
                     f'text-anchor="middle" font-size="9.5" fill="{MUTED}">{r["all_outflow_byn"]:,.0f}</text>')
    legend = "".join(
        f'<g transform="translate({pad_l + k*140},12)"><rect width="10" height="10" rx="2" fill="{c}"/>'
        f'<text x="16" y="9" font-size="11" fill="{MUTED}">{n}</text></g>'
        for k, (c, n) in enumerate([(LIME, "Consumption"), (BLUE, "Loan given"), (ORANGE, "Other")]))
    return (f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Monthly outflow stacked by class">'
            f'{legend}{"".join(parts)}</svg>')


# ---------------------------------------------------------------- chart 2: consumption trend
def consumption_trend():
    W, H = 760, 280
    pad_l, pad_r, pad_t, pad_b = 52, 96, 22, 40
    plot_w, plot_h = W - pad_l - pad_r, H - pad_t - pad_b
    ymax = 2700
    vals = [r["consumption_byn"] for r in cash]
    xs = [pad_l + plot_w * i / (len(vals) - 1) for i in range(len(vals))]
    ys = [pad_t + plot_h - v / ymax * plot_h for v in vals]
    path = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(zip(xs, ys)))
    area = path + f" L{xs[-1]:.1f},{pad_t+plot_h} L{xs[0]:.1f},{pad_t+plot_h} Z"
    mean_y = pad_t + plot_h - TYPICAL / ymax * plot_h
    parts = []
    for gv in range(0, ymax + 1, 500):
        y = pad_t + plot_h - gv / ymax * plot_h
        parts.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{W-pad_r}" y2="{y:.1f}" stroke="{LINE}"/>')
        parts.append(f'<text x="{pad_l-8}" y="{y+4:.1f}" text-anchor="end" font-size="10" fill="{MUTED}">{gv:,}</text>')
    parts.append(f'<path d="{area}" fill="{LIME}" opacity=".08"/>')
    parts.append(f'<path d="{path}" fill="none" stroke="{LIME}" stroke-width="2.2"/>')
    parts.append(f'<line x1="{pad_l}" y1="{mean_y:.1f}" x2="{W-pad_r}" y2="{mean_y:.1f}" stroke="{VIOLET}" '
                 f'stroke-width="1.4" stroke-dasharray="5 4"/>')
    parts.append(f'<text x="{W-pad_r+8}" y="{mean_y+4:.1f}" font-size="10" fill="{VIOLET}">typical {TYPICAL:,.2f}</text>')
    for i, (x, y, v) in enumerate(zip(xs, ys, vals)):
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="{BG}" stroke="{LIME}" stroke-width="2">'
                     f'<title>{MONTHS[i]} · consumption {v:,.0f} BYN</title></circle>')
        if i in (0, 8, 9, 10):
            parts.append(f'<text x="{x:.1f}" y="{y-10:.1f}" text-anchor="middle" font-size="10.5" fill="{TEXT}">{v:,.0f}</text>')
        parts.append(f'<text x="{x:.1f}" y="{H-pad_b+18}" text-anchor="middle" font-size="10.5" fill="{MUTED}">{SHORT[i]}</text>')
    for i in (8, 9):
        d = chg[i]["change_byn"]
        parts.append(f'<text x="{xs[i]:.1f}" y="{ys[i]+21:.1f}" text-anchor="middle" '
                     f'font-size="10" fill="{ORANGE if d > 0 else MUTED}">{("+" if d > 0 else "")}{d:,.0f} BYN vs previous month</text>')
    return f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Consumption by month">{"".join(parts)}</svg>'


# ---------------------------------------------------------------- chart 3: heatmap
def heatmap():
    cats = sorted({r["category"] for r in grid}, key=lambda c: -sum(
        r["spent_byn"] for r in grid if r["category"] == c))
    lookup = {(r["month"], r["category"]): r for r in grid}
    cw, ch = 46, 26
    pad_l, pad_t = 132, 34
    W = pad_l + cw * len(MONTHS) + 16
    H = pad_t + ch * len(cats) + 30
    vmax = max(abs(r["difference_byn"]) for r in grid)
    parts = []
    for j, m in enumerate(MONTHS):
        parts.append(f'<text x="{pad_l + cw*j + cw/2:.1f}" y="{pad_t-10}" text-anchor="middle" '
                     f'font-size="10.5" fill="{MUTED}">{SHORT[j]}</text>')
    for i, c in enumerate(cats):
        y = pad_t + ch * i
        parts.append(f'<text x="{pad_l-10}" y="{y+ch/2+4:.1f}" text-anchor="end" font-size="11" fill="{TEXT}">{esc(c)}</text>')
        for j, m in enumerate(MONTHS):
            r = lookup[(m, c)]
            d = r["difference_byn"]
            if r["spent_byn"] == 0:
                fill, tip = PANEL2, f"no spending in {m}"
            else:
                alpha = min(abs(d) / vmax, 1) ** 0.62
                grad = f"rgba(195,245,60,{0.12 + 0.78*alpha:.2f})" if d > 0 else f"rgba(255,154,90,{0.10 + 0.60*alpha:.2f})"
                fill = grad if abs(d) >= 1 else PANEL2
                tip = f"{c} · {m} · spent {r['spent_byn']:,.0f} vs typical {r['typical_month_byn']:,.2f} ({d:+,.0f} BYN)"
            parts.append(f'<rect x="{pad_l + cw*j + 1.5:.1f}" y="{y+1.5}" width="{cw-3}" height="{ch-3}" rx="3" '
                         f'fill="{fill}"><title>{esc(tip)}</title></rect>')
    parts.append(f'<text x="{pad_l}" y="{H-8}" font-size="10" fill="{MUTED}">green = above the category&#39;s own typical month · '
                 f'orange = below · flat = no spending</text>')
    return f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Category by month heatmap">{"".join(parts)}</svg>'


# ---------------------------------------------------------------- chart 4: recurring candidates
def recurring_bars():
    y_items = [r for r in rec if r["recurring_yn"] == "Y"]
    n_items = [r for r in rec if r["recurring_yn"] != "Y"]
    rows = y_items + n_items
    W = 760
    pad_l, pad_r, pad_t = 132, 92, 26
    row_h = 24
    H = pad_t + row_h * len(rows) + 34
    plot_w = W - pad_l - pad_r
    vmax = max(r["typical_month_byn"] for r in rows)
    parts = [f'<text x="{pad_l}" y="14" font-size="10.5" fill="{MUTED}">typical month, BYN</text>']
    for i, r in enumerate(rows):
        y = pad_t + row_h * i
        v = r["typical_month_byn"]
        w = max(v / vmax * plot_w, 1.5)
        colour = LIME if r["recurring_yn"] == "Y" else ORANGE
        parts.append(f'<text x="{pad_l-10}" y="{y+15:.1f}" text-anchor="end" font-size="11.5" '
                     f'fill="{TEXT if r["recurring_yn"]=="Y" else MUTED}">{esc(r["category"])}</text>')
        parts.append(f'<rect x="{pad_l}" y="{y+4:.1f}" width="{w:.1f}" height="{row_h-11}" rx="3" fill="{colour}" '
                     f'opacity="{0.95 if r["recurring_yn"]=="Y" else 0.45}">'
                     f'<title>{esc(r["category"])} · typical {v:,.2f} BYN · present {int(r["months_present"])}/11 months</title></rect>')
        parts.append(f'<text x="{pad_l + w + 8:.1f}" y="{y+15:.1f}" font-size="10.5" fill="{MUTED}">'
                     f'{v:,.2f} · {int(r["months_present"])}/11</text>')
    parts.append(f'<text x="{pad_l}" y="{H-8}" font-size="10" fill="{MUTED}">'
                 f'solid = present in 9+ of 11 months (candidate) · faded = present in 3 months or fewer · '
                 f'value shows typical month and months present</text>')
    return f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Recurring candidates">{"".join(parts)}</svg>'


def composition():
    W, H = 760, 70
    pad = 0
    segs = [(LIME, "Consumption", TOT_CONS), (BLUE, "Loan given", TOT_TR), (ORANGE, "Other", TOT_UN)]
    x = 0
    parts = []
    for colour, name, v in segs:
        w = v / TOT_ALL * W
        parts.append(f'<rect x="{x:.1f}" y="0" width="{w:.1f}" height="34" fill="{colour}">'
                     f'<title>{name} · {v:,.0f} BYN · {100*v/TOT_ALL:.1f}%</title></rect>')
        parts.append(f'<text x="{x + w/2:.1f}" y="22" text-anchor="middle" font-size="11" fill="#10140d" '
                     f'font-weight="700">{100*v/TOT_ALL:.1f}%</text>')
        parts.append(f'<text x="{x:.1f}" y="54" font-size="11" fill="{MUTED}">{name} {v:,.0f} BYN</text>')
        x += w
    parts.append(f'<text x="0" y="68" font-size="10.5" fill="{MUTED}">'
                 f'{100*(TOT_TR+TOT_UN)/TOT_ALL:.1f}% of everything that left the account is not consumption</text>')
    return f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Composition of outflow">{"".join(parts)}</svg>'


CARDS = [
    (f"{TOT_ALL:,.0f} BYN", "left the account", "Jan–Nov 2025, all classes, 938 rows"),
    (f"{NONCONS:.1f}%", "is not consumption", f"{TOT_TR+TOT_UN:,.0f} BYN in lending (2,809) and Other (2,699)"),
    (f"{REG7:,.2f} BYN", "is what 7 regular categories cost per typical month", f"{SHARE7}% of the {TYPICAL:,.2f} BYN typical consumption month — a cost, not a saving"),
    ("7 of 12", "categories appear in 9+ of 11 months", "no category sits between 4 and 8 months, so the cut-off is not doing hidden work"),
]

HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Project 4 · Where the money actually went — dashboard</title>
<style>
  *{{box-sizing:border-box}}
  :root{{--bg:{BG};--panel:{PANEL};--panel-2:{PANEL2};--line:{LINE};--text:{TEXT};--muted:{MUTED};
        --lime:{LIME};--orange:{ORANGE};--blue:{BLUE};--radius:18px}}
  body{{margin:0;background:var(--bg);color:var(--text);
       font-family:ui-sans-serif,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
       line-height:1.6;-webkit-font-smoothing:antialiased}}
  .wrap{{max-width:980px;margin:0 auto;padding:40px 22px 70px}}
  .eyebrow{{color:var(--lime);font-size:11px;letter-spacing:.22em;text-transform:uppercase;font-weight:700}}
  h1{{font-size:clamp(26px,4.6vw,40px);line-height:1.1;letter-spacing:-.03em;margin:12px 0 10px}}
  h2{{font-size:19px;letter-spacing:-.01em;margin:0 0 4px}}
  p{{margin:0}}
  .lede{{color:var(--muted);font-size:15px;max-width:70ch}}
  .meta{{display:flex;gap:8px;flex-wrap:wrap;margin-top:20px}}
  .chip{{font-size:11.5px;padding:5px 11px;border-radius:999px;border:1px solid var(--line);
        background:var(--panel);color:#dbe6d7}}
  .chip.lime{{border-color:rgba(195,245,60,.35);color:var(--lime);background:rgba(195,245,60,.06)}}
  .kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin:30px 0 34px}}
  .kpi{{background:linear-gradient(160deg,var(--panel),var(--panel-2));border:1px solid var(--line);
       border-radius:14px;padding:18px}}
  .kpi .big{{font-size:24px;font-weight:800;letter-spacing:-.02em}}
  .kpi .what{{font-size:12.5px;color:var(--text);margin-top:2px}}
  .kpi .sub{{font-size:11.5px;color:var(--muted);margin-top:8px}}
  .panel{{background:linear-gradient(160deg,var(--panel),var(--panel-2));border:1px solid var(--line);
         border-radius:var(--radius);padding:22px;margin-bottom:18px}}
  .panel .cap{{font-size:12.5px;color:var(--muted);margin-top:12px}}
  .panel .cap strong{{color:var(--text)}}
  .warn{{border-color:rgba(255,154,90,.35);background:linear-gradient(160deg,rgba(255,154,90,.07),rgba(255,154,90,.02))}}
  ul{{margin:10px 0 0;padding-left:18px;color:var(--muted);font-size:13.5px}}
  li{{margin-bottom:7px}}
  footer{{border-top:1px solid var(--line);margin-top:26px;padding-top:18px;font-size:12px;color:var(--muted);
         display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}}
  a{{color:var(--lime);text-decoration:none}}
  a:hover{{text-decoration:underline}}
</style>
</head>
<body>
<div class="wrap">
  <div class="eyebrow">Project 4 · dashboard</div>
  <h1>Where the money actually went</h1>
  <p class="lede">A personal budget and subscription audit on 938 anonymised app transactions, January–November 2025.
  The question was where a monthly budget leaks and which recurring charges can be cut without losing value.
  This page shows what the data can support — and, at the bottom, what it cannot.</p>
  <div class="meta">
    <span class="chip lime">938 transactions</span>
    <span class="chip">Jan–Nov 2025</span>
    <span class="chip">BYN</span>
    <span class="chip">CC0 public dataset</span>
    <span class="chip">SQLite · pandas · SQL views</span>
  </div>

  <div class="kpis">
    {''.join(f'<div class="kpi"><div class="big">{b}</div><div class="what">{w}</div><div class="sub">{s}</div></div>'
             for b, w, s in CARDS)}
  </div>

  <div class="panel">
    <h2>Every month of outflow, split by what kind of money it was</h2>
    <p class="cap">March's 3,291 BYN is mostly <strong>lending plus unclassified</strong>, not living costs. September's peak is one purchase.</p>
    {stacked_outflow()}
    <p class="cap">{TOT_CONS:,.0f} BYN consumption · {TOT_TR:,.0f} BYN lent · {TOT_UN:,.0f} BYN unclassified over 11 months.</p>
  </div>

  <div class="panel">
    <h2>Consumption month by month — a spike, not a climb</h2>
    <p class="cap">Only <strong>5 of 10</strong> comparable months were higher than the month before. September jumps
    <strong>+1,695 BYN (+218.4%)</strong> and October falls <strong>−1,514 BYN (−61.3%)</strong>. That is a single 1,129 BYN purchase, not a growing bill.</p>
    {consumption_trend()}
  </div>

  <div class="panel">
    <h2>Where spending rose above its own normal level</h2>
    <p class="cap">Each cell is one category in one month, compared with that category's typical month
    (<strong>total ÷ 11</strong>). The 45 flat cells are months with no spending at all — real zeros, not missing rows.
    Because the baseline is built from the same 11 months, these differences <strong>cancel to zero and must never be totalled as "overspend"</strong>.</p>
    {heatmap()}
  </div>

  <div class="panel">
    <h2>Recurring candidates: presence, not a subscription list</h2>
    <p class="cap">With no merchant column and ±20% noise on amounts, the only defensible test is <strong>presence</strong>:
    how many of 11 months a category appears in. Seven pass (≥9 months). Four of them are many small everyday
    transactions — public transport, cafés, food, taxis — not fixed monthly bills.</p>
    {recurring_bars()}
  </div>

  <div class="panel">
    <h2>What the account is made of</h2>
    {composition()}
  </div>

  <div class="panel warn">
    <h2>What this page does not claim</h2>
    <ul>
      <li>No subscription is named and no cancellation is recommended — the export has <strong>no merchant or service column</strong>, so "cut without losing value" cannot be evaluated.</li>
      <li><strong>{REG7:,.2f} BYN is a cost, not a saving.</strong> It is what seven regular categories cost in a typical month. Nothing is saved until a decision is made on real service names.</li>
      <li>There is no budget column, so "overspend" has no plan to measure against; the baseline is a typical month defined by the analysis.</li>
      <li><code>Other</code> (2,699 BYN) is an uninterpretable catch-all, and 2,809 BYN of "Loan given" is reversible — the income file shows 2,759 BYN of debt returns.</li>
      <li>Amounts carry ±20% anonymising noise: read shape and direction, not decimals.</li>
    </ul>
  </div>

  <footer>
    <span>Source: <em>Financial Transactions Dataset (Expenses &amp; Income)</em>, CC0, single anonymised app export.</span>
    <span>Notebook: Personal_Budget_Subscription_Audit.ipynb · tables: <code>exports/</code></span>
  </footer>
</div>
</body>
</html>
"""

target = SITE / "project4-dashboard.html"
target.write_text(HTML, encoding="utf-8")
print("wrote", target, len(HTML), "chars")
