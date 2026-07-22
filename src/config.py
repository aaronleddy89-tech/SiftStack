"""Configuration for SiftStack — full-stack REI operations platform."""

import json
import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Paths ──────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output"
LOG_DIR = PROJECT_ROOT / "logs"
STATE_FILE = PROJECT_ROOT / "last_run.json"
SEEN_IDS_FILE = PROJECT_ROOT / "seen_ids.json"
SEEN_IDS_PRUNE_DAYS = 90
# Notices that exhausted all CAPTCHA retries during scraping.
# Persisted so the next run's summary can surface them instead of
# silently dropping — and a future retry pass can prioritize them.
CAPTCHA_FAILED_IDS_FILE = PROJECT_ROOT / "captcha_failed_ids.json"
CAPTCHA_FAILED_PRUNE_DAYS = 14
COOKIES_FILE = PROJECT_ROOT / "cookies.json"
DROPBOX_STATE_FILE = PROJECT_ROOT / "dropbox_state.json"
PHOTO_STATE_FILE = PROJECT_ROOT / "photo_state.json"

# ── Dropbox Watcher ────────────────────────────────────────────────────
DROPBOX_POLL_INTERVAL = int(os.getenv("DROPBOX_POLL_INTERVAL", "900"))  # seconds (default 15 min)
DROPBOX_ROOT_FOLDER = os.getenv("DROPBOX_ROOT_FOLDER", "")  # root folder path in Dropbox, e.g. "/TN Public Notice"
DROPBOX_STORAGE_WARN_PERCENT = 80  # warn when storage usage exceeds this %

OUTPUT_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

# ── Credentials ────────────────────────────────────────────────────────
# RealAuction — accounts are per-county subdomain. Shared defaults below
# work for any county where the same username/password was registered;
# counties with their own account override via
# REALAUCTION_<COUNTY>_USERNAME / REALAUCTION_<COUNTY>_PASSWORD env vars.
# Resolved via realauction_credentials(county) below.
REALAUCTION_EMAIL = os.getenv("REALAUCTION_EMAIL", "")
REALAUCTION_PASSWORD = os.getenv("REALAUCTION_PASSWORD", "")


def realauction_credentials(county: str) -> tuple[str, str]:
    """Resolve RealAuction (username, password) for a given county.

    Checks REALAUCTION_<COUNTY>_USERNAME / _PASSWORD first (county name
    uppercased), falls back to the shared REALAUCTION_EMAIL/PASSWORD.
    Returns ("", "") if nothing configured — base class will skip login
    and run preview-only.
    """
    key = county.upper()
    user = os.getenv(f"REALAUCTION_{key}_USERNAME") or os.getenv(f"REALAUCTION_{key}_EMAIL")
    pwd = os.getenv(f"REALAUCTION_{key}_PASSWORD")
    if user and pwd:
        return user, pwd
    return REALAUCTION_EMAIL, REALAUCTION_PASSWORD
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")  # Claude Haiku for LLM parsing
SMARTY_AUTH_ID = os.getenv("SMARTY_AUTH_ID", "")        # Smarty address standardization
SMARTY_AUTH_TOKEN = os.getenv("SMARTY_AUTH_TOKEN", "")
OPENWEBNINJA_API_KEY = os.getenv("OPENWEBNINJA_API_KEY", "")  # Zillow property enrichment
SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")              # Serper.dev Google Search API
FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY", "")        # Firecrawl JS-rendered scraping
TRACERFY_API_KEY = os.getenv("TRACERFY_API_KEY", "")          # Tracerfy skip tracing
TRESTLE_API_KEY = os.getenv("TRESTLE_API_KEY", "")            # Trestle phone validation
DATASIFT_EMAIL = os.getenv("DATASIFT_EMAIL", "")              # DataSift.ai login (Playwright)
DATASIFT_PASSWORD = os.getenv("DATASIFT_PASSWORD", "")
# DataSift/REISift Open API key — REST alternative to Playwright automation for
# the upload → list/tag → skip-trace hot path. Plans above Professional only.
# Generated in the REISift app under integration settings. Sent as header:
#   Authorization: Api-Key <key>
# The SAME key works on both surfaces: apiv2.reisift.io (DataSift core) and
# map.reisift.io (SiftMap). Empty = fall back to Playwright.
# DATASIFT_API_KEY is the canonical name (matches the developer docs);
# REISIFT_OPEN_API_KEY is accepted as a legacy alias.
DATASIFT_API_KEY = os.getenv("DATASIFT_API_KEY", "") or os.getenv("REISIFT_OPEN_API_KEY", "")
# Delaware County eServices (JWorks public portal) — court-authorized free
# account; bypasses the anonymous image-CAPTCHA gate for case search.
DELAWARE_ESERVICES_USERNAME = os.getenv("DELAWARE_ESERVICES_USERNAME", "")
DELAWARE_ESERVICES_PASSWORD = os.getenv("DELAWARE_ESERVICES_PASSWORD", "")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")        # Slack/Discord webhook
# Daily Auction Watch email (Franklin/Union/Delaware foreclosures w/ auction
# dates in the next ~35 days → emailed to Aaron + Mike with DP PDF links).
# SMTP creds (Gmail app password recommended for wrighthomeoffer.com Workspace).
EMAIL_SMTP_HOST = os.getenv("EMAIL_SMTP_HOST", "smtp.gmail.com")
EMAIL_SMTP_PORT = os.getenv("EMAIL_SMTP_PORT", "587")
EMAIL_SMTP_USER = os.getenv("EMAIL_SMTP_USER", "")           # sending address
EMAIL_SMTP_PASSWORD = os.getenv("EMAIL_SMTP_PASSWORD", "")   # app password
AUCTION_WATCH_RECIPIENTS = os.getenv("AUCTION_WATCH_RECIPIENTS", "")  # comma-sep: aaron,mike
GSHEET_WEBHOOK_URL = os.getenv("GSHEET_WEBHOOK_URL", "")      # Apps Script web-app URL for daily summary append
ANCESTRY_EMAIL = os.getenv("ANCESTRY_EMAIL", "")              # Ancestry.com login
ANCESTRY_PASSWORD = os.getenv("ANCESTRY_PASSWORD", "")
DROPBOX_APP_KEY = os.getenv("DROPBOX_APP_KEY", "")            # Dropbox OAuth2 app key
DROPBOX_APP_SECRET = os.getenv("DROPBOX_APP_SECRET", "")
DROPBOX_REFRESH_TOKEN = os.getenv("DROPBOX_REFRESH_TOKEN", "")
# 2Captcha — reCAPTCHA v3 solver for portals that require it (e.g.
# Montgomery County PRO Lis Pendens search). Optional; scrapers that
# need it gate their dispatch on this env var being set.
CAPTCHA_API_KEY = os.getenv("CAPTCHA_API_KEY", "")

# ── LLM Backend ──────────────────────────────────────────────────────
LLM_BACKEND = os.getenv("LLM_BACKEND", "anthropic")           # "anthropic", "ollama", or "openrouter"
LLM_MODEL = os.getenv("LLM_MODEL", "claude-haiku-4-5-20251001")  # Anthropic model name
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")        # Local Ollama model
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1/")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")       # OpenRouter API key
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "qwen/qwen-2.5-72b-instruct")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

# ── Rate Limiting ──────────────────────────────────────────────────────
REQUEST_DELAY_MIN = 2.0  # seconds between requests
REQUEST_DELAY_MAX = 3.0
MAX_RETRIES = 3
RESULTS_PER_PAGE = 50  # max the site allows

# ── Image Processing ───────────────────────────────────────────────────
BLUR_THRESHOLD = int(os.getenv("BLUR_THRESHOLD", "100"))   # Laplacian variance; below = rejected as blurry
TESSERACT_PSM_PDF = 3    # fully automatic — best for PDF tax sale tables
TESSERACT_PSM_PHOTO = 4  # assume single column of variable-size text — best for terminal screen photos

# ── Notice Types ───────────────────────────────────────────────────────
NOTICE_TYPES = ["foreclosure", "lis_pendens", "tax_foreclosure", "probate"]

# ── Ohio Counties ──────────────────────────────────────────────────────
OH_COUNTIES = ["Franklin", "Montgomery", "Greene"]


@dataclass
class ScraperSource:
    """Registry entry for an Ohio county notice source.

    Each entry maps (county, notice_type) -> the scraper module that pulls
    notices from that county's portal. Scraper modules live in src/scrapers/
    and expose an async `scrape(since_date, **kwargs) -> list[NoticeData]`.
    """
    county: str
    notice_type: str       # One of NOTICE_TYPES — the source's PRIMARY notice type
    module: str            # Python module path, e.g. "scrapers.oh_montgomery_probate"
    needs_account: bool = False
    notes: str = ""
    # Additional notice types this single module can EMIT on a record-by-record
    # basis (e.g. the Franklin Common Pleas scraper sweeps FORECLOSURES cases
    # once and classifies each into lis_pendens vs tax_foreclosure by plaintiff).
    # Used by --types filtering so `--types tax_foreclosure` still selects a
    # module whose primary notice_type is "lis_pendens". Does NOT cause the
    # module to run twice — the module emits mixed notice_types in one scrape.
    extra_notice_types: tuple[str, ...] = ()
    # When True, EXCLUDED from the default daily sweep (a run with no explicit
    # --counties/--types). Use for "run weekly" low-volume sources or scaffolds
    # that return 0 — they still burn run time / CAPTCHA budget daily for no
    # daily payoff. An explicit --counties/--types still selects them.
    skip_in_daily: bool = False


# ── Ohio Scraper Registry ──────────────────────────────────────────────
# Populated during Phase 2+ as each scraper comes online.
SCRAPER_SOURCES: list[ScraperSource] = [
    # Phase 3
    ScraperSource("Montgomery", "probate", "scrapers.oh_montgomery_probate"),
    # Phase 4
    ScraperSource("Montgomery", "foreclosure", "scrapers.oh_montgomery_foreclosure"),
    ScraperSource("Montgomery", "lis_pendens", "scrapers.oh_montgomery_lis_pendens",
                  needs_account=True,
                  extra_notice_types=("tax_foreclosure",),
                  notes="PRO Common Pleas — requires CAPTCHA_API_KEY (2Captcha) for "
                        "reCAPTCHA v3 bypass. Sweeps MORTGAGE FORECLOSURE (MF) action "
                        "type + legacy LP; classifies each by plaintiff (Treasurer / "
                        "tax-cert holder → tax_foreclosure; lenders → lis_pendens). "
                        "Earliest signal in the foreclosure lifecycle (4-12 weeks "
                        "before sheriff sale). Note: Montgomery Land Bank does many "
                        "BOR administrative tax foreclosures that don't hit the court."),
    ScraperSource("Greene", "probate", "scrapers.oh_greene_probate",
                  notes="JWorks — public Case Search is currently disabled "
                        "(portal licenseEnabled=false). Scraper probes the "
                        "license flag and returns [] until court re-enables."),
    ScraperSource("Greene", "foreclosure", "scrapers.oh_greene_foreclosure"),
    ScraperSource("Greene", "lis_pendens", "scrapers.oh_greene_lis_pendens",
                  notes="JWorks eServices — public Case Search disabled "
                        "(portal licenseEnabled=false, same gating as Greene "
                        "probate). Sentinel scraper probes the flag and "
                        "returns [] until court re-enables."),
    ScraperSource("Franklin", "probate", "scrapers.oh_franklin_probate"),
    ScraperSource("Franklin", "foreclosure", "scrapers.oh_franklin_foreclosure", needs_account=True,
                  notes="RealAuction — requires REALAUCTION_EMAIL/PASSWORD"),
    ScraperSource("Franklin", "lis_pendens", "scrapers.oh_franklin_lis_pendens",
                  extra_notice_types=("tax_foreclosure",),
                  notes="Common Pleas CIO — CV-FORECLOSURES filings (4-12 weeks pre-sheriff-sale). "
                        "Classifies each case by plaintiff: County Treasurer / tax-certificate "
                        "holders → notice_type=tax_foreclosure; lenders → lis_pendens. One sweep "
                        "emits both types (no double-run). Note: BOR administrative tax foreclosures "
                        "(ORC 323.65-79, vacant/abandoned) do NOT appear in CIO — court-filed only."),
    # RealAuction expansion (additive — runs alongside CF/ASP scrapers above;
    # data dedups downstream on parcel_id + case_number).
    ScraperSource("Montgomery", "foreclosure", "scrapers.oh_montgomery_realauction",
                  needs_account=True,
                  notes="RealAuction (montgomery.sheriffsaleauction.ohio.gov) — "
                        "alternate auction-stage source; runs alongside ColdFusion go.mcohio.org. "
                        "Requires REALAUCTION_EMAIL/PASSWORD."),
    ScraperSource("Greene", "foreclosure", "scrapers.oh_greene_realauction",
                  needs_account=True,
                  notes="RealAuction (greene.sheriffsaleauction.ohio.gov) — "
                        "alternate auction-stage source; runs alongside ASP.NET apps.greenecountyohio.gov. "
                        "Requires REALAUCTION_EMAIL/PASSWORD."),
    # Columbus + west probate expansion (2026-06-03). Henschen CaseLook
    # platform — Clark is the first build; Miami + Madison will follow as
    # thin subclasses once a shared base class is refactored out.
    ScraperSource("Clark", "probate", "scrapers.oh_clark_probate",
                  needs_account=True,
                  notes="Clark County Probate Court (Henschen CaseLook PHP). "
                        "Image CAPTCHA — requires CAPTCHA_API_KEY (2Captcha). "
                        "Day-loop search strategy; expects ~83 estate filings/month."),
    ScraperSource("Miami", "probate", "scrapers.oh_miami_probate",
                  needs_account=True,
                  notes="Miami County Probate Court (Henschen CaseLook PHP, agency 5503; "
                        "court markets it as 'RCAS'). Image CAPTCHA — requires "
                        "CAPTCHA_API_KEY. ~60 estate filings/month estimate. Note: "
                        "Miami publishes filings BEFORE fiduciary appointment, so many "
                        "fresh records have no fiduciary yet — they need a re-scrape "
                        "1-2 weeks later for the executor info."),
    # Delaware County (added 2026-06-09 via SOP-ADD-COUNTY recon workflow).
    # Foreclosure: RealAuction subclass (TRIVIAL — confirmed via recon).
    # Probate: JWorks eServices SCAFFOLD ONLY — returns 0 until Wicket-driven
    #          search is implemented. See oh_delaware_probate.py docstring for plan.
    ScraperSource("Delaware", "foreclosure", "scrapers.oh_delaware_foreclosure",
                  needs_account=True,
                  notes="RealAuction (delaware.sheriffsaleauction.ohio.gov) — "
                        "thin subclass of RealAuctionScraper. Requires "
                        "REALAUCTION_EMAIL/PASSWORD for defendant names on "
                        "details page; preview-only mode works without."),
    ScraperSource("Delaware", "probate", "scrapers.oh_delaware_probate",
                  skip_in_daily=True,
                  notes="JWorks eServices (court.co.delaware.oh.us/eservices/) — "
                        "SCAFFOLD ONLY, returns 0. Logs WARNING every run. "
                        "Activate by reusing the JWorks search engine now built in "
                        "scrapers.oh_delaware_tax_foreclosure (same portal, swap the "
                        "case-type filter to ESTATE). Est. remaining build cost: 2-3h."),
    ScraperSource("Delaware", "tax_foreclosure", "scrapers.oh_delaware_tax_foreclosure",
                  needs_account=True,
                  skip_in_daily=True,
                  notes="JWorks eServices (court.co.delaware.oh.us/eservices/) — "
                        "Playwright + court-authorized PUBLIC account "
                        "(DELAWARE_ESERVICES_USERNAME/PASSWORD; anonymous CAPTCHA is "
                        "unsolvable). Searches tax-authority/cert-holder PLAINTIFFS "
                        "(Tax Ease et al). LOW VOLUME (~10/yr, ~all Tax Ease — the "
                        "Treasurer doesn't foreclose directly here). RUN WEEKLY, not "
                        "daily."),
    # Madison + Union foreclosure (added 2026-06-09). Both on RealAuction.
    # Madison probate is in the locked west-axis roadmap (Phase D); Union
    # probate is BLOCKED (no public portal). Foreclosure-only for both for now.
    ScraperSource("Madison", "foreclosure", "scrapers.oh_madison_foreclosure",
                  needs_account=True,
                  notes="RealAuction (madison.sheriffsaleauction.ohio.gov) — "
                        "thin subclass. Uses shared REALAUCTION_EMAIL/PASSWORD."),
    ScraperSource("Union", "foreclosure", "scrapers.oh_union_foreclosure",
                  needs_account=True,
                  notes="RealAuction (union.sheriffsaleauction.ohio.gov) — "
                        "thin subclass. Uses shared REALAUCTION_EMAIL/PASSWORD. "
                        "Note: Union probate is BLOCKED (no public portal) "
                        "but foreclosure is fully accessible."),
]

# Legacy aliases — keep older imports working until all call sites migrate to ScraperSource.
SavedSearch = ScraperSource
SAVED_SEARCHES: list = []

# ── Entity Detection ──────────────────────────────────────────────────
# Business entity patterns — shared across obituary_enricher and
# enrichment_pipeline for entity filtering.
BUSINESS_RE = re.compile(
    r"\b(?:LLC|L\.L\.C|INC|CORP|CORPORATION|COMPANY|CO\b|LTD|LP|L\.P|"
    r"PARTNERSHIP|ASSOCIATION|ASSOC|BANK|CREDIT UNION|CHURCH|MINISTRIES|"
    r"HOUSING|AUTHORITY|DEVELOPMENT|ENTERPRISES|PROPERTIES|INVESTMENTS|"
    r"GROUP|HOLDINGS|MANAGEMENT|SERVICES|FOUNDATION|ORGANIZATION)\b",
    re.IGNORECASE,
)

# Trust/estate patterns — personal trusts are NOT business entities
TRUST_NAME_RE = re.compile(
    r"^(?:THE\s+)?([\w]+(?:\s+[\w.]+)+?)\s+(?:REVOCABLE\s+)?(?:LIVING\s+)?TRUST\b",
    re.IGNORECASE,
)
ESTATE_OF_RE = re.compile(
    r"^(?:THE\s+)?ESTATE\s+OF\s+([\w]+(?:\s+[\w.]+)+?)(?:\s*,|\s*$)",
    re.IGNORECASE,
)

_config_logger = logging.getLogger(__name__)


# ── State File Utilities ─────────────────────────────────────────────


def save_state(path: Path, data: dict) -> None:
    """Write JSON state to disk atomically (write tmp → rename).

    Creates a .bak copy of the previous file before overwriting.
    """
    # Back up current file
    if path.exists():
        try:
            bak = path.with_suffix(path.suffix + ".bak")
            bak.write_bytes(path.read_bytes())
        except OSError:
            pass  # Best-effort backup

    # Atomic write: tmp → rename
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(path)


def load_state(path: Path) -> dict:
    """Load JSON state from disk, falling back to .bak if corrupt."""
    for candidate in [path, path.with_suffix(path.suffix + ".bak")]:
        if candidate.exists():
            try:
                return json.loads(candidate.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError) as e:
                _config_logger.warning("Failed to read %s: %s", candidate, e)
    return {}
