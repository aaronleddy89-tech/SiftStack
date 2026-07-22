# 📱 Deal Analyzer — phone web app

Run the same deal analysis the CLI runs (`analyze-deal`) from any phone. Enter
an address + purchase price, get back ARV, rehab, MAO, flip/wholesale/hold
projections, risk factors, and a **copy-for-the-group-text** summary.

It reuses `deal_analyzer.run_deal_analysis()` verbatim — same math, same keys.
The whole team hits one URL, unlocks once with a shared PIN, and adds it to
their phone home screen like an app.

---

## Try it locally (30 seconds)

```bash
pip install -r webapp/requirements.txt
WEBAPP_PIN=1234 OPENWEBNINJA_API_KEY=your_key PYTHONPATH=src python webapp/server.py
# open http://localhost:8000  → PIN 1234
```

(Reads your existing `.env` too, so if `OPENWEBNINJA_API_KEY` is already there
you can skip setting it inline.)

---

## Deploy so the team can use it (Render, free tier)

1. Push this repo to GitHub (if it isn't already).
2. Go to **render.com → New + → Blueprint**, pick this repo. It reads
   [`render.yaml`](../render.yaml) and provisions the service.
3. In the Render dashboard, set the env vars it asks for:
   - `WEBAPP_PIN` — the shared PIN you give the team (e.g. `4821`).
   - `WEBAPP_SECRET` — any long random string (signs the login cookie).
   - `OPENWEBNINJA_API_KEY` — your Zillow/property enrichment key (required).
   - `SMARTY_AUTH_ID` / `SMARTY_AUTH_TOKEN` — optional, better geocoding.
4. Render gives you a URL like `https://siftstack-deal-analyzer.onrender.com`.
   Text it to the team.

> **Railway / Fly.io / a VPS** work too — just run the `startCommand` from
> `render.yaml`. Any host that runs a Python web process is fine.

> **Free-tier note:** Render's free service sleeps after ~15 min idle, so the
> first request of the day takes ~30s to wake. Upgrade to the $7 plan to keep
> it always-on if the team uses it daily.

---

## How the team uses it

1. Open the URL, enter the PIN once (remembered 30 days per device).
2. **Add to Home Screen** (Share → Add to Home Screen) — now it's an app icon.
3. Type the address + purchase price → **Analyze deal**.
4. Tap **Copy summary** and paste into the group text.

Leave purchase price blank to auto-calculate the max allowable offer (75% rule).

---

## Security notes

- The PIN gates access; the URL is otherwise public, so **keep the URL + PIN
  within the team**. It's a shared secret, not per-user accounts.
- Your API keys live only in the host's env vars — never in the page or git.
- No data is stored; each analysis is computed on the fly and rendered.
