"""SiftStack Deal Analyzer — mobile web front-end.

A thin Flask service that lets Aaron and the team run the same deal analysis
the CLI runs (`python src/main.py analyze-deal ...`) from a phone browser.

It reuses `deal_analyzer.run_deal_analysis()` verbatim — same math, same
enrichment keys — and renders a mobile-first report plus a copy-paste summary
the team can drop straight into the group text.

Run locally:
    WEBAPP_PIN=1234 PYTHONPATH=src python webapp/server.py
    # open http://localhost:8000

Production (Render/Railway):
    gunicorn --chdir webapp server:app --timeout 120 --workers 2
"""

from __future__ import annotations

import dataclasses
import hashlib
import hmac
import os
import sys
import traceback
from pathlib import Path

from flask import Flask, make_response, render_template_string, request

# Make src/ importable exactly like `PYTHONPATH=src`.
_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT / "src"))

from deal_analyzer import run_deal_analysis  # noqa: E402

app = Flask(__name__)

# Shared team PIN. Set WEBAPP_PIN in the environment. If unset, the app runs
# open (fine for local testing, NOT for a public URL).
PIN = os.environ.get("WEBAPP_PIN", "").strip()
# Secret used to sign the "you entered the PIN" cookie so it can't be forged.
_COOKIE_SECRET = os.environ.get("WEBAPP_SECRET", PIN or "dev-secret").encode()
_COOKIE_NAME = "ss_auth"


def _cookie_token() -> str:
    return hmac.new(_COOKIE_SECRET, b"ok", hashlib.sha256).hexdigest()


def _authed(req) -> bool:
    if not PIN:
        return True  # no PIN configured → open access
    return req.cookies.get(_COOKIE_NAME) == _cookie_token()


def _money(v) -> str:
    try:
        return "${:,.0f}".format(float(v or 0))
    except (TypeError, ValueError):
        return "$0"


# ── Templates ─────────────────────────────────────────────────────────

BASE_CSS = """
:root { color-scheme: light dark; }
* { box-sizing: border-box; }
body {
  margin: 0; font: 16px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background: #f4f5f7; color: #17181c;
  padding: env(safe-area-inset-top) 0 env(safe-area-inset-bottom);
}
@media (prefers-color-scheme: dark) {
  body { background: #0f1115; color: #e7e9ee; }
  .card { background: #1a1d24 !important; box-shadow: none !important; border: 1px solid #262a33; }
  input, select { background: #12151b !important; color: #e7e9ee !important; border-color: #2c313b !important; }
  .muted { color: #99a0ad !important; }
  th { color: #99a0ad !important; }
  tr { border-color: #262a33 !important; }
}
.wrap { max-width: 640px; margin: 0 auto; padding: 20px 16px 60px; }
h1 { font-size: 22px; margin: 8px 0 4px; }
.sub { color: #6b7280; margin: 0 0 20px; font-size: 14px; }
.card { background: #fff; border-radius: 14px; padding: 18px; margin: 0 0 16px; box-shadow: 0 1px 3px rgba(0,0,0,.08); }
label { display: block; font-weight: 600; font-size: 13px; margin: 14px 0 6px; }
input, select {
  width: 100%; padding: 13px 12px; font-size: 16px; border: 1px solid #d5d8de;
  border-radius: 10px; background: #fff; color: #17181c; -webkit-appearance: none;
}
.row { display: flex; gap: 10px; }
.row > div { flex: 1; }
button {
  width: 100%; margin-top: 20px; padding: 15px; font-size: 17px; font-weight: 700;
  border: 0; border-radius: 12px; background: #2563eb; color: #fff; cursor: pointer;
}
button:active { background: #1d4ed8; }
.muted { color: #6b7280; font-size: 13px; }
.banner { border-radius: 12px; padding: 14px 16px; font-weight: 700; margin: 0 0 16px; }
.rec-strong { background: #dcfce7; color: #14532d; }
.rec-maybe  { background: #fef9c3; color: #713f12; }
.rec-pass   { background: #fee2e2; color: #7f1d1d; }
@media (prefers-color-scheme: dark) {
  .rec-strong { background: #14311f; color: #86efac; }
  .rec-maybe  { background: #322a0c; color: #fde047; }
  .rec-pass   { background: #3a1414; color: #fca5a5; }
}
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.stat { background: rgba(127,127,127,.06); border-radius: 10px; padding: 12px; }
.stat .k { font-size: 12px; color: #6b7280; }
.stat .v { font-size: 20px; font-weight: 700; margin-top: 2px; }
table { width: 100%; border-collapse: collapse; font-size: 14px; }
th, td { text-align: left; padding: 8px 6px; }
tr { border-bottom: 1px solid #eceef1; }
th { font-size: 12px; text-transform: uppercase; letter-spacing: .03em; color: #6b7280; font-weight: 600; }
td.num { text-align: right; font-variant-numeric: tabular-nums; }
.risk li { margin: 4px 0; }
.err { background: #fee2e2; color: #7f1d1d; border-radius: 12px; padding: 16px; }
pre.summary { white-space: pre-wrap; word-break: break-word; background: rgba(127,127,127,.08);
  border-radius: 10px; padding: 12px; font: 13px/1.5 ui-monospace, Menlo, monospace; }
.copybtn { background: #10b981; }
.spinner { display: none; }
.loading .spinner { display: inline-block; }
.loading .btntext { display: none; }
a.back { display: inline-block; margin-top: 8px; color: #2563eb; text-decoration: none; font-weight: 600; }
"""

FORM_HTML = """
<!doctype html><html><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Deal Analyzer</title>
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Deal Analyzer">
<style>{{ css }}</style>
</head><body><div class="wrap">
  <h1>🏠 Deal Analyzer</h1>
  <p class="sub">Wright Home Offer — comps, rehab, MAO & ROI in one tap.</p>
  {% if pin_required and not authed %}
  <form class="card" method="post" action="/unlock">
    <label>Team PIN</label>
    <input name="pin" type="password" inputmode="numeric" autofocus required>
    {% if bad_pin %}<p class="muted" style="color:#dc2626">Wrong PIN, try again.</p>{% endif %}
    <button type="submit">Unlock</button>
  </form>
  {% else %}
  <form class="card" method="post" action="/analyze" onsubmit="this.querySelector('button').classList.add('loading')">
    <label>Property address</label>
    <input name="address" placeholder="123 Main St" autofocus required value="{{ f.address }}">
    <div class="row">
      <div><label>City</label><input name="city" placeholder="Columbus" value="{{ f.city }}"></div>
      <div><label>State</label><input name="state" value="{{ f.state or 'OH' }}"></div>
    </div>
    <div class="row">
      <div><label>ZIP</label><input name="zip" inputmode="numeric" placeholder="43201" value="{{ f.zip }}"></div>
      <div><label>Purchase price</label><input name="purchase_price" inputmode="numeric" placeholder="auto (MAO)" value="{{ f.purchase_price }}"></div>
    </div>
    <div class="row">
      <div><label>Exit strategy</label>
        <select name="exit_strategy">
          <option value="flip">Flip</option>
          <option value="wholesale">Wholesale</option>
          <option value="hold">Buy &amp; Hold</option>
        </select></div>
      <div><label>Rehab tier</label>
        <select name="rehab_tier">
          <option value="1">1 — Light</option>
          <option value="2" selected>2 — Standard</option>
          <option value="3">3 — Full</option>
          <option value="4">4 — Down to studs</option>
        </select></div>
    </div>
    <button type="submit"><span class="btntext">Analyze deal</span><span class="spinner">Analyzing… (up to a minute)</span></button>
  </form>
  <p class="muted">Leave purchase price blank to auto-calculate the max allowable offer (75% rule).</p>
  {% endif %}
</div></body></html>
"""

REPORT_HTML = """
<!doctype html><html><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{{ s.address }} — Deal</title>
<style>{{ css }}</style>
</head><body><div class="wrap">
  <h1>{{ s.address or 'Deal' }}</h1>
  <p class="sub">{{ s.city }}{% if s.city %}, {% endif %}{{ s.state }} {{ s.zip_code }}
    {% if s.bedrooms %}· {{ s.bedrooms }}bd/{{ s.bathrooms }}ba{% endif %}
    {% if s.sqft %}· {{ '{:,}'.format(s.sqft) }} sqft{% endif %}
    {% if s.year_built %}· built {{ s.year_built }}{% endif %}</p>

  <div class="banner {{ rec_class }}">{{ pkg.recommendation }}</div>

  <div class="card">
    <div class="grid">
      <div class="stat"><div class="k">ARV (mid)</div><div class="v">{{ money(arv.arv_mid) }}</div></div>
      <div class="stat"><div class="k">Confidence</div><div class="v">{{ arv.confidence|capitalize }}</div></div>
      <div class="stat"><div class="k">Rehab (full)</div><div class="v">{{ money(pkg.rehab_full.grand_total) }}</div></div>
      <div class="stat"><div class="k">Flip MAO (75%)</div><div class="v">{{ money(pkg.mao.flip_mao) }}</div></div>
    </div>
    <p class="muted" style="margin-top:12px">ARV band {{ money(arv.arv_low) }}–{{ money(arv.arv_high) }} ·
      {{ arv.comp_count }} comps · {{ arv.confidence_reason }}</p>
  </div>

  <div class="card">
    <table>
      <tr><th>Strategy</th><th class="num">Profit</th><th class="num">Return</th></tr>
      <tr><td>Flip</td><td class="num">{{ money(pkg.flip.net_profit) }}</td><td class="num">{{ '%.0f'|format(pkg.flip.roi_pct) }}% ROI</td></tr>
      <tr><td>Wholesale</td><td class="num">{{ money(pkg.wholesale.assignment_fee) }}</td><td class="num">fee</td></tr>
      <tr><td>Hold (annual)</td><td class="num">{{ money(pkg.hold.cash_flow_annual) }}</td><td class="num">{{ '%.1f'|format(pkg.hold.cash_on_cash*100) }}% CoC</td></tr>
    </table>
    <p class="muted" style="margin-top:10px">Flip assumes purchase {{ money(pkg.flip.purchase_price) }},
      rehab {{ money(pkg.flip.rehab_cost) }}, {{ '%.1f'|format(pkg.flip.months_to_complete) }} mo,
      holding {{ money(pkg.flip.holding_costs) }}, selling {{ money(pkg.flip.selling_costs) }}.</p>
  </div>

  {% if pkg.risk_factors %}
  <div class="card">
    <label style="margin-top:0">⚠️ Risk factors</label>
    <ul class="risk">{% for r in pkg.risk_factors %}<li>{{ r }}</li>{% endfor %}</ul>
  </div>
  {% endif %}

  <div class="card">
    <label style="margin-top:0">📋 Copy for the group text</label>
    <pre class="summary" id="sum">{{ text_summary }}</pre>
    <button class="copybtn" type="button"
      onclick="navigator.clipboard.writeText(document.getElementById('sum').innerText);this.innerText='Copied ✓'">
      Copy summary</button>
  </div>

  <a class="back" href="/">← Analyze another</a>
</div></body></html>
"""

ERROR_HTML = """
<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Error</title><style>{{ css }}</style></head><body><div class="wrap">
  <h1>Couldn't analyze</h1>
  <div class="err">{{ msg }}</div>
  <a class="back" href="/">← Back</a>
</div></body></html>
"""


def _text_summary(pkg_d: dict, s: dict, arv: dict) -> str:
    m = _money
    flip = pkg_d["flip"]
    return (
        f"{s.get('address','')} {s.get('city','')} {s.get('state','')} {s.get('zip_code','')}\n"
        f"ARV {m(arv['arv_mid'])} ({arv.get('confidence','')}, {arv.get('comp_count',0)} comps)\n"
        f"Rehab {m(pkg_d['rehab_full']['grand_total'])} | Flip MAO {m(pkg_d['mao']['flip_mao'])}\n"
        f"Flip profit {m(flip['net_profit'])} ({flip['roi_pct']:.0f}% ROI) "
        f"at purchase {m(flip['purchase_price'])}\n"
        f"{pkg_d.get('recommendation','')}"
    )


# ── Routes ────────────────────────────────────────────────────────────

@app.get("/")
def index():
    return render_template_string(
        FORM_HTML, css=BASE_CSS, pin_required=bool(PIN), authed=_authed(request),
        bad_pin=False, f={},
    )


@app.post("/unlock")
def unlock():
    if PIN and request.form.get("pin", "").strip() == PIN:
        resp = make_response(render_template_string(
            FORM_HTML, css=BASE_CSS, pin_required=True, authed=True, bad_pin=False, f={}))
        # 30-day signed cookie so the team unlocks once per device.
        resp.set_cookie(_COOKIE_NAME, _cookie_token(), max_age=60 * 60 * 24 * 30,
                        httponly=True, samesite="Lax", secure=request.is_secure)
        return resp
    return render_template_string(
        FORM_HTML, css=BASE_CSS, pin_required=True, authed=False, bad_pin=True, f={})


@app.post("/analyze")
def analyze():
    if not _authed(request):
        return render_template_string(
            FORM_HTML, css=BASE_CSS, pin_required=True, authed=False, bad_pin=False, f={})

    f = request.form
    address = (f.get("address") or "").strip()
    if not address:
        return render_template_string(ERROR_HTML, css=BASE_CSS, msg="Address is required.")

    try:
        price_raw = (f.get("purchase_price") or "").replace(",", "").replace("$", "").strip()
        purchase_price = float(price_raw) if price_raw else 0.0
        tier = int(f.get("rehab_tier") or 2)
    except ValueError:
        return render_template_string(ERROR_HTML, css=BASE_CSS,
                                      msg="Purchase price and tier must be numbers.")

    try:
        result = run_deal_analysis(
            address=address,
            city=(f.get("city") or "").strip(),
            state=(f.get("state") or "OH").strip(),
            zip_code=(f.get("zip") or "").strip(),
            purchase_price=purchase_price,
            rehab_tier=tier,
            exit_strategy=(f.get("exit_strategy") or "flip").strip(),
        )
    except Exception:  # noqa: BLE001 — surface any enrichment failure to the phone
        return render_template_string(
            ERROR_HTML, css=BASE_CSS,
            msg="Analysis failed: " + traceback.format_exc().splitlines()[-1])

    if not result or result.get("error"):
        return render_template_string(
            ERROR_HTML, css=BASE_CSS,
            msg=(result or {}).get("error", "No data returned. Check the address/ZIP."))

    pkg = result["package"]
    pkg_d = dataclasses.asdict(pkg)
    s = pkg_d["subject"]
    arv = pkg_d["arv"]

    rec = (pkg_d.get("recommendation") or "").upper()
    rec_class = ("rec-strong" if ("STRONG" in rec or "PROCEED" in rec or "GOOD" in rec)
                 else "rec-pass" if ("PASS" in rec or "AVOID" in rec or "NO " in rec)
                 else "rec-maybe")

    return render_template_string(
        REPORT_HTML, css=BASE_CSS, money=_money, pkg=pkg, pkg_d=pkg_d,
        s=s, arv=pkg.arv, rec_class=rec_class,
        text_summary=_text_summary(pkg_d, s, arv),
    )


@app.get("/health")
def health():
    return {"ok": True}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port, debug=bool(os.environ.get("WEBAPP_DEBUG")))
