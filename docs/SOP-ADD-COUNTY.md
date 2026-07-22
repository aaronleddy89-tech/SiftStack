# SOP — Add a New OH County to SiftStack

Operator playbook for expanding the OH foreclosure + probate scraper coverage
beyond the active 3-county scope (Franklin/Montgomery/Greene + Clark/Miami probate +
Delaware). Use this whenever an operator asks "can we add X county?"

**Total time per county**: 30 min (trivial) → 8 hrs (full custom build).
**Most counties land in the 1-3 hr range** because OH portals cluster on a handful
of platform families.

---

## Step 1 — Recon (5 min, always required)

Run the recon script against the candidate county. It probes the known
platform families and reports a build cost per notice type.

```bash
PYTHONPATH=src python3 scripts/recon_county.py Delaware
# Multiple counties at once:
PYTHONPATH=src python3 scripts/recon_county.py "Pickaway,Licking,Madison"
```

The script writes a JSON blob to `output/recon_<county>_<ts>.json` and prints a
markdown report. Read the **Build Cost** column in the summary table first.

### Build-cost tiers

| Tier | Meaning | Effort | Action |
|---|---|---|---|
| `TRIVIAL` | Subclass of an existing base class | < 1 hr | Go to Step 2a |
| `MEDIUM` | Known platform family, no base class yet | 2-4 hrs | Go to Step 2b |
| `CUSTOM` | Unknown portal — full scraper build | 4-12 hrs | Go to Step 2c |
| `BLOCKED` | No public portal — FOIA/manual only | N/A | Skip the notice type, document why |

### Known platform families (as of 2026-06-09)

| Platform | URL pattern | Base class | Counties using it |
|---|---|---|---|
| **RealAuction** (foreclosure) | `{county}.sheriffsaleauction.ohio.gov` | `scrapers.realauction_base` | Franklin, Montgomery, Greene, Delaware (+ 16 more confirmed) |
| **Henschen CaseLook** (probate) | `probate.{county}countyohio.gov/recordSearch.php` | _none yet_ — copy/modify Clark or Miami | Clark, Miami |
| **JWorks / Equivant eServices** (probate) | `court.co.{county}.oh.us/eservices/` or `courts.{county}countyohio.gov/probatejw/` | _none_ — copy/modify Greene scaffold | Greene (dormant), Delaware (scaffold) |
| **Custom** (probate) | bespoke per county | _none possible_ | Franklin, Montgomery (each is unique) |

The recon script's signature probes are encoded in `scripts/recon_county.py`.
If a new platform family shows up across 2+ counties, add a probe function for it.

---

## Step 2 — Scaffold

### 2a — TRIVIAL (RealAuction foreclosure)

A new RealAuction county is 4 class attributes. Copy
`src/scrapers/oh_delaware_foreclosure.py` as the template.

```python
class Scraper(RealAuctionScraper):
    realauction_subdomain = "delaware"     # the only thing that really varies
    county = "Delaware"
    source_name = "Delaware County Sheriff Sale Auction (RealAuction)"
    source_url = "https://delaware.sheriffsaleauction.ohio.gov"
```

Set `needs_account=True` in the registry entry — defendant names require login.
Preview-only mode (case#, parcel, address, status) works without login if no
account is available.

### 2b — MEDIUM (Henschen or JWorks)

**Henschen** (probate): copy `src/scrapers/oh_clark_probate.py`, then:
1. Update the 4 wiring constants near the top: `COUNTY`, `AGENCY_ID`, `BASE_URL`
2. Find the AGENCY_ID by viewing the live page source — it's the value in the
   hidden `searchAgency[]` form field. URL on the form page:
   `{BASE_URL}/recordSearch.php?k=searchForm{AGENCY_ID}`
3. Update docstring + all "Clark"/"clark" strings → new county
4. Update file/class header docs

⚠️ **Refactor trigger**: when you add the *third* Henschen county, hoist the
shared logic into `src/scrapers/henschen_caselook_base.py` before scaffolding
it. Clark + Miami are currently 1311 lines of duplicated code that should
become a ~650-line base + 3 × ~50-line subclasses. The base-class refactor
will only take ~2 hrs once you have 3 known examples to factor against.

**JWorks** (probate): copy `src/scrapers/oh_delaware_probate.py` as the
*scaffold* (returns 0, health-probes the landing). To activate (4-8 hrs):
1. Implement the Wicket BrowserInfoPage handshake (POST navigator info → get
   session cookies → land on real search page)
2. Submit the Case Search form with Estate case-type filter + date window
3. Page through results, follow detail links, parse fields
4. Test against Greene's portal config to detect the `licenseEnabled=false`
   gating pattern — return [] gracefully if the county turns out to be dormant

### 2c — CUSTOM (unknown portal)

Build from scratch. Reference the hard-won OH lessons in `CLAUDE.md`:
1. Check for date-range filter first
2. Use `requests.Session()` for cookie persistence
3. Rate-limit 2-3s between calls
4. Realistic User-Agent (not Python-requests default)
5. Handle cp1252/windows-1252 encoding (common in ColdFusion)
6. Status date ≠ filing date — verify which is which
7. Detail URLs often use obfuscated session-scoped hex tokens — always follow
   links from list pages, never construct URLs

Closest existing analogs:
- ColdFusion → `oh_montgomery_foreclosure.py`, `oh_montgomery_probate.py`
- ASP.NET ViewState → `oh_greene_foreclosure.py`
- Custom .NET → `oh_franklin_probate.py`

---

## Step 3 — Register in SCRAPER_SOURCES

Add the entry to `src/config.py` in the existing list. Follow the pattern:

```python
ScraperSource("Delaware", "foreclosure", "scrapers.oh_delaware_foreclosure",
              needs_account=True,
              notes="RealAuction (delaware.sheriffsaleauction.ohio.gov) — ..."),
```

Notes field MUST capture: platform name, URL, required env vars, any caveats
(volume estimates, fiduciary-appointment timing, license gating).

---

## Step 4 — Smoke test

Run the scraper standalone before adding to daily:

```bash
PYTHONPATH=src python3 -m scrapers.oh_delaware_foreclosure --days 7 -v
# Expect: 5-50 records depending on county size + auction frequency
# Writes: output/test_oh_delaware_<type>.csv
```

Eyeball the output CSV for:
- ✅ Real-looking addresses + names
- ✅ `notice_type`, `county`, `state` all set correctly
- ✅ `date_added` is the filing/auction date, not today
- ❌ No "Status Date" leaking in as filing date
- ❌ No vacant-parcel pollution (no house numbers)
- ❌ No commercial-only addresses

If anything is off, fix in the scraper before activating in the daily run.

---

## Step 5 — Wire to daily run

Once smoke test passes, the scraper is already wired — `main.py daily`
iterates `config.SCRAPER_SOURCES` automatically. No code change needed.

Test the full pipeline locally:

```bash
PYTHONPATH=src python3 src/main.py daily --counties Delaware
# Expect: scrape → enrich → write CSV. Don't upload to DataSift yet.
```

Verify enrichment downstream worked (Smarty standardization, Zillow lookup,
obituary search). If counts are reasonable, add `--upload-datasift` and run
again to push to DataSift.

---

## Step 6 — Update CLAUDE.md OH Scraper Registry

Append the new county/notice-type rows to the registry table in CLAUDE.md so
future Claude sessions see the current coverage.

Also update `src/score_oh_counties.py` `PORTAL_REUSE` dict if the county wasn't
already there — set `foreclosure: 1.0` (RealAuction confirmed), `probate: 0.5`
(Henschen built) or `0.7` (full custom built).

---

## Worked example — Delaware (2026-06-09)

```bash
$ PYTHONPATH=src python3 scripts/recon_county.py Delaware
# Output:
# | foreclosure | RealAuction | TRIVIAL | scrapers.realauction_base   |
# | probate     | JWorks      | MEDIUM  | scrapers.oh_greene_probate  |
```

- **Foreclosure**: TRIVIAL → 25-line subclass at `oh_delaware_foreclosure.py` (5 min)
- **Probate**: MEDIUM → JWorks confirmed via Apache Wicket signature; scaffolded as health-probe at `oh_delaware_probate.py` (returns 0 + WARNING) since the full Wicket implementation is deferred (4-8 hrs)
- Both registered in `SCRAPER_SOURCES` with notes documenting state
- Smoke test pending operator decision

Total time spent on the trivial half: 30 min including recon, scaffold, register, verify-load. Probate scaffold (deferred implementation): 30 min for the slot reservation. Full Delaware probate implementation: 4-8 hrs when prioritized.

---

## Anti-patterns (don't do these)

1. **Don't skip recon** — even for counties you "know" are on RealAuction.
   The Greene-style `licenseEnabled=false` dormant-portal trap costs hours
   if you build assuming it works.
2. **Don't copy-paste another scraper module without updating the docstring**.
   The docstring is the next agent's onboarding doc — keep it accurate to
   the new county.
3. **Don't activate a scraper in the daily run before smoke-testing standalone**.
   The daily run is a 3-4 hr job (see `daily_run_baseline` memory); a broken
   scraper in the middle of it wastes a full cycle.
4. **Don't build the Henschen base class refactor for just 2 counties**. Wait
   for the 3rd Henschen county to land — then refactor with all three as
   reference implementations.
5. **Don't register a scaffold-only scraper in `OH_COUNTIES` (config.py:87)**
   without a clear comment that it returns 0. The county list is consumed by
   downstream market-analyzer + buyer-prospector code that assumes data
   exists.
