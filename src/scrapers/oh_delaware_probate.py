"""Delaware County, Ohio probate case scraper.

Delaware County Probate Court runs the same Equivant/JWorks "eServices"
SPA family that Greene uses, but under a different URL convention:
`court.co.delaware.oh.us/eservices/` (vs Greene's
`courts.greenecountyohio.gov/probatejw/`). Recon (2026-06-09) confirmed
the Apache Wicket BrowserInfoPage signature at the eServices landing.

Status: HEALTH-PROBE SCAFFOLD ONLY (no records yet).

Why: Delaware's JWorks `/api/portal/PUBLIC` endpoint returns 404 — the
config-API mount differs from Greene's, so we can't yet probe
`licenseEnabled` cheaply. Implementing the full Wicket-driven Case
Search flow (browser-info handshake → session cookies → search.page form
submission → result paging → detail-page parse) is a 4-8h Playwright
build, deferred until the operator decides Delaware probate volume is
worth that engineering cost.

This file:
  1. Reserves the registry slot so Delaware probate shows up in daily
     run summaries (status = "needs Wicket implementation").
  2. Health-probes the eServices landing on each run so we'd notice if
     the portal goes down or changes platforms entirely.
  3. Documents the recon findings + next-step plan so the next agent
     doesn't redo the discovery.

To activate: implement Wicket-driven search per the pattern in
`oh_montgomery_probate.py` (session-based requests with form submission
and result paging), adapted for the JWorks Wicket two-step handshake
(see https://wicket.apache.org/learn/ for BrowserInfoPage docs).
"""

from __future__ import annotations

import asyncio
import logging
from datetime import date, timedelta

import requests

import config
from models import NoticeData
from scrapers.base import NoticeScraper

logger = logging.getLogger(__name__)

PORTAL_LANDING_URL = "https://court.co.delaware.oh.us/eservices/home.page"

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
)


class Scraper(NoticeScraper):
    """Delaware County Probate — JWorks scaffold, returns [] until implemented.

    Logs a sentinel WARNING on every run so this slot doesn't fade into
    background noise. When the operator is ready to invest the build
    time, replace `_scrape_sync` with a Wicket-driven session+form flow.
    """

    county = "Delaware"
    notice_type = "probate"
    source_name = "Delaware County Probate Court (JWorks eServices)"
    source_url = PORTAL_LANDING_URL

    async def scrape(self, since_date: date | None = None) -> list[NoticeData]:
        if since_date is None:
            since_date = date.today() - timedelta(days=7)
        return await asyncio.to_thread(self._scrape_sync, since_date)

    def _scrape_sync(self, since_date: date) -> list[NoticeData]:
        logger.warning(
            "Delaware probate scaffold — JWorks Wicket implementation pending. "
            "Returning 0 records. Recon confirmed portal at %s; see file "
            "docstring for activation plan. (since=%s)",
            PORTAL_LANDING_URL,
            since_date.isoformat(),
        )

        # Liveness check: did the portal disappear or change platforms?
        if not self._portal_alive():
            logger.error(
                "Delaware probate portal not reachable at %s — investigate "
                "whether the court migrated platforms.",
                PORTAL_LANDING_URL,
            )

        return []

    def _portal_alive(self) -> bool:
        """Quick HEAD probe; returns True if eServices still serves the Wicket landing."""
        for attempt in range(config.MAX_RETRIES):
            try:
                resp = requests.get(
                    PORTAL_LANDING_URL,
                    timeout=10,
                    headers={"User-Agent": USER_AGENT},
                    allow_redirects=True,
                )
                # JWorks landing is small (~5KB) and contains the Wicket marker
                if resp.status_code == 200 and "wicket" in resp.text.lower():
                    return True
                logger.debug(
                    "GET %s → %d (attempt %d) — Wicket marker missing",
                    PORTAL_LANDING_URL, resp.status_code, attempt + 1,
                )
            except requests.RequestException as e:
                logger.debug(
                    "Portal liveness probe failed (attempt %d): %s",
                    attempt + 1, e,
                )
        return False


if __name__ == "__main__":
    import argparse
    import asyncio

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    parser = argparse.ArgumentParser(description="Test Delaware probate scaffold")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    since = date.today() - timedelta(days=args.days)
    records = asyncio.run(Scraper().scrape(since_date=since))
    print(f"Scraped {len(records)} Delaware probate records since {since}")
