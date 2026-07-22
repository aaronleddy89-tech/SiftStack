"""Recon a new OH county's portal stack before scaffolding scrapers.

Probes the known platform families (RealAuction, Henschen CaseLook, JWorks,
ASP.NET sheriff sites) and reports what's available + estimated build cost
per notice type. Output is a markdown report and a JSON blob the scaffold
step can consume.

Usage:
    PYTHONPATH=src python scripts/recon_county.py Delaware
    PYTHONPATH=src python scripts/recon_county.py Delaware --json-out output/recon_delaware.json
    PYTHONPATH=src python scripts/recon_county.py Pickaway,Licking,Madison

Build-cost tiers reported:
    TRIVIAL   — subclass of an existing base (~25-line file, < 1h)
    MEDIUM    — known platform family but no base class yet (refactor + subclass, 2-4h)
    CUSTOM    — unknown portal, full scraper build (4-12h)
    BLOCKED   — no public-facing portal found / requires FOIA

Exit code 0 on success, 1 on probe failure.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
)
TIMEOUT = 10
RATE_LIMIT_SECONDS = 1.5


@dataclass
class ProbeResult:
    """Outcome of probing one URL."""

    url: str
    ok: bool
    status: Optional[int] = None
    error: Optional[str] = None
    signature_hits: list[str] = field(default_factory=list)
    snippet: Optional[str] = None


@dataclass
class NoticeTypeRecon:
    """Recon findings for one (county, notice_type) combination."""

    notice_type: str
    platform: str  # "RealAuction" | "Henschen CaseLook" | "JWorks" | "ASP.NET" | "Unknown"
    build_cost: str  # "TRIVIAL" | "MEDIUM" | "CUSTOM" | "BLOCKED"
    template_module: Optional[str] = None  # e.g. "scrapers.realauction_base"
    candidate_urls: list[str] = field(default_factory=list)
    probes: list[ProbeResult] = field(default_factory=list)
    notes: str = ""


@dataclass
class CountyRecon:
    """Full recon report for one county."""

    county: str
    state: str = "OH"
    notice_types: list[NoticeTypeRecon] = field(default_factory=list)


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT})
    return s


def _probe(session: requests.Session, url: str, signatures: list[str]) -> ProbeResult:
    """GET url, check for any signature substring in response body."""
    try:
        resp = session.get(url, timeout=TIMEOUT, allow_redirects=True)
    except requests.RequestException as exc:
        return ProbeResult(url=url, ok=False, error=str(exc))

    body = resp.text or ""
    body_lower = body.lower()
    hits = [sig for sig in signatures if sig.lower() in body_lower]

    snippet = None
    if hits and (soup := BeautifulSoup(body, "html.parser")):
        title_tag = soup.find("title")
        if title_tag and title_tag.string:
            snippet = title_tag.string.strip()[:120]

    return ProbeResult(
        url=url,
        ok=resp.status_code == 200,
        status=resp.status_code,
        signature_hits=hits,
        snippet=snippet,
    )


def _recon_foreclosure_realauction(
    session: requests.Session, county_lower: str
) -> NoticeTypeRecon:
    """Probe {county}.sheriffsaleauction.ohio.gov for RealAuction match."""
    url = f"https://{county_lower}.sheriffsaleauction.ohio.gov/index.cfm"
    probe = _probe(
        session,
        url,
        signatures=["RealAuction", "RealForeclose", "sheriffsaleauction", "index.cfm"],
    )

    if probe.ok and probe.signature_hits:
        return NoticeTypeRecon(
            notice_type="foreclosure",
            platform="RealAuction",
            build_cost="TRIVIAL",
            template_module="scrapers.realauction_base",
            candidate_urls=[url],
            probes=[probe],
            notes=(
                f"Subclass `RealAuctionScraper` — 4 class attributes "
                f"(realauction_subdomain='{county_lower}', county, source_name, "
                f"source_url). Requires REALAUCTION_EMAIL/PASSWORD for details "
                f"page (defendant names); preview-only mode also works."
            ),
        )

    return NoticeTypeRecon(
        notice_type="foreclosure",
        platform="Unknown",
        build_cost="CUSTOM",
        candidate_urls=[url],
        probes=[probe],
        notes=(
            "No RealAuction match. Check county sheriff's website manually "
            "for sale-listing format (ColdFusion, ASP.NET, or custom)."
        ),
    )


def _recon_probate_henschen(
    session: requests.Session, county_lower: str
) -> NoticeTypeRecon:
    """Probe Henschen CaseLook URL pattern for probate."""

    # Common Henschen URL pattern: probate.{county}countyohio.gov + recordSearch.php
    # Try without -county-, with -county-, and bare .gov variants.
    candidates = [
        f"https://probate.{county_lower}countyohio.gov/recordSearch.php",
        f"https://probate.co.{county_lower}.oh.us/recordSearch.php",
        f"https://probate.{county_lower}county.gov/recordSearch.php",
    ]
    probes: list[ProbeResult] = []

    for url in candidates:
        probe = _probe(
            session,
            url,
            signatures=["recordSearch.php", "Henschen", "CaseLook", "acceptAgreement", "searchAgency"],
        )
        probes.append(probe)
        time.sleep(RATE_LIMIT_SECONDS)
        if probe.ok and probe.signature_hits:
            return NoticeTypeRecon(
                notice_type="probate",
                platform="Henschen CaseLook",
                build_cost="MEDIUM",  # No base class exists yet — will be TRIVIAL after refactor
                template_module="scrapers.oh_clark_probate",  # Copy-modify until base class lands
                candidate_urls=[url],
                probes=probes,
                notes=(
                    "Henschen platform confirmed. Build cost is MEDIUM today "
                    "(copy/modify Clark or Miami, ~650 lines). Drops to TRIVIAL "
                    "after the planned henschen_caselook_base.py refactor. "
                    "Requires: CAPTCHA_API_KEY (2Captcha for image CAPTCHA), "
                    "agency-id discovery (probe hidden form field on the live page)."
                ),
            )

    # Fallback: probe the bare probate domain for any signs of a custom portal
    fallback = _probe(
        session,
        f"https://probate.{county_lower}countyohio.gov/",
        signatures=["probate", "case search", "record search"],
    )
    probes.append(fallback)

    return NoticeTypeRecon(
        notice_type="probate",
        platform="Unknown",
        build_cost="CUSTOM" if fallback.ok else "BLOCKED",
        candidate_urls=candidates + [f"https://probate.{county_lower}countyohio.gov/"],
        probes=probes,
        notes=(
            "No Henschen match. Investigate manually: does the probate court "
            "publish records online at all? If yes, what platform (JWorks, "
            "custom .NET, ColdFusion)? If no, this county is BLOCKED for "
            "probate until FOIA/manual workflow exists."
        ),
    )


def _recon_probate_jworks(
    session: requests.Session, county_lower: str
) -> Optional[NoticeTypeRecon]:
    """Probe JWorks/Equivant pattern for probate. Returns None if not detected.

    JWorks (Equivant) deploys under multiple URL conventions:
      * Greene: courts.greenecountyohio.gov/probatejw/
      * Delaware: court.co.delaware.oh.us/eservices/
      * Other co. -*.oh.us counties: same eservices path
    Detection signatures: Apache Wicket BrowserInfoPage markup (`wicket`,
    `BrowserInfoPage`), or explicit `jworks`/`eServices`/`licenseEnabled`.
    """
    candidates = [
        f"https://courts.{county_lower}countyohio.gov/probatejw/",
        f"https://courts.{county_lower}countyohio.gov/eservices/home.page",
        f"https://court.co.{county_lower}.oh.us/eservices/home.page",
        f"https://courts.co.{county_lower}.oh.us/eservices/home.page",
    ]
    probes: list[ProbeResult] = []

    for url in candidates:
        probe = _probe(
            session,
            url,
            signatures=[
                "jworks",
                "eservices",
                "probatejw",
                "licenseenabled",
                "wicket",                # Apache Wicket = JWorks framework
                "browserinfopage",       # JWorks browser-detection landing
            ],
        )
        probes.append(probe)
        time.sleep(RATE_LIMIT_SECONDS)
        if probe.ok and probe.signature_hits:
            return NoticeTypeRecon(
                notice_type="probate",
                platform="JWorks",
                build_cost="MEDIUM",
                template_module="scrapers.oh_greene_probate",
                candidate_urls=[url],
                probes=probes,
                notes=(
                    "JWorks platform confirmed (Apache Wicket signature). "
                    "CAVEAT: Greene's JWorks portal is currently dormant "
                    "(licenseEnabled=false). Probe THIS county's portal "
                    "config endpoint at runtime — typically "
                    "`{base}/api/portal/PUBLIC` — before building. If "
                    "enabled, copy/modify oh_greene_probate.py as starting "
                    "point (~400 lines)."
                ),
            )

    return None


def recon_county(county: str) -> CountyRecon:
    """Run the full probe suite against one OH county."""
    county_lower = county.lower().replace(" county", "").replace(" ", "")
    report = CountyRecon(county=county.title())

    session = _session()

    logger.info(f"[{county}] Probing foreclosure (RealAuction)...")
    report.notice_types.append(_recon_foreclosure_realauction(session, county_lower))
    time.sleep(RATE_LIMIT_SECONDS)

    logger.info(f"[{county}] Probing probate (Henschen CaseLook)...")
    henschen = _recon_probate_henschen(session, county_lower)

    if henschen.platform == "Henschen CaseLook":
        report.notice_types.append(henschen)
    else:
        logger.info(f"[{county}] Henschen miss — trying JWorks...")
        jworks = _recon_probate_jworks(session, county_lower)
        report.notice_types.append(jworks if jworks else henschen)

    return report


def format_markdown_report(report: CountyRecon) -> str:
    """Render a CountyRecon as a human-readable markdown report."""
    lines = [
        f"# Recon: {report.county} County, {report.state}",
        "",
        "## Summary",
        "",
        "| Notice Type | Platform | Build Cost | Template |",
        "|---|---|---|---|",
    ]
    for nt in report.notice_types:
        template = nt.template_module or "—"
        lines.append(f"| {nt.notice_type} | {nt.platform} | {nt.build_cost} | `{template}` |")

    lines.extend(["", "## Details", ""])

    for nt in report.notice_types:
        lines.extend(
            [
                f"### {nt.notice_type} — {nt.platform} ({nt.build_cost})",
                "",
                nt.notes,
                "",
                "**Probes:**",
                "",
            ]
        )
        for probe in nt.probes:
            status = f"{probe.status}" if probe.status else "ERR"
            hits = ", ".join(probe.signature_hits) if probe.signature_hits else "(no signature match)"
            error = f" — {probe.error}" if probe.error else ""
            lines.append(f"- `{probe.url}` → {status}{error} — sigs: {hits}")
            if probe.snippet:
                lines.append(f"  - title: `{probe.snippet}`")
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Recon a new OH county's portal stack")
    parser.add_argument(
        "counties",
        help="Comma-separated county names (e.g. 'Delaware' or 'Pickaway,Licking,Madison')",
    )
    parser.add_argument(
        "--json-out", help="Write JSON blob to this path (default: output/recon_<county>_<ts>.json)"
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s: %(message)s",
    )

    county_list = [c.strip() for c in args.counties.split(",") if c.strip()]
    reports: list[CountyRecon] = []

    for county in county_list:
        try:
            reports.append(recon_county(county))
        except Exception as exc:
            logger.exception(f"Recon failed for {county}: {exc}")
            return 1

    for r in reports:
        print(format_markdown_report(r))
        print()

    out_path = Path(args.json_out) if args.json_out else Path(
        f"output/recon_{'-'.join(c.lower() for c in county_list)}_{int(time.time())}.json"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump([asdict(r) for r in reports], f, indent=2)
    print(f"JSON: {out_path}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
