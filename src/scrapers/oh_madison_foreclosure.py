"""Madison County, Ohio foreclosure scraper — RealAuction source.

Pulls sheriff-sale foreclosures from `madison.sheriffsaleauction.ohio.gov`
via the shared RealAuction base class. Built 2026-06-09 from a recon-pass
that confirmed the standard RealForeclose stack at that subdomain. Madison
County is west of Franklin (London, OH; ~44K pop) and is on the locked
west-axis expansion list (see expansion_scope_columbus_west memory).

Same lifecycle and domain rules as Franklin/Montgomery/Greene foreclosure
(see `oh_franklin_foreclosure.py`).
"""

from __future__ import annotations

from scrapers.realauction_base import RealAuctionScraper


class Scraper(RealAuctionScraper):
    """Madison County Foreclosure — RealAuction sheriff-sale scraper."""

    realauction_subdomain = "madison"
    county = "Madison"
    source_name = "Madison County Sheriff Sale Auction (RealAuction)"
    source_url = "https://madison.sheriffsaleauction.ohio.gov"


if __name__ == "__main__":
    import argparse
    import asyncio
    import csv
    import logging
    import sys
    from dataclasses import asdict
    from datetime import date, timedelta
    from pathlib import Path

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    parser = argparse.ArgumentParser(description="Test Madison RealAuction scraper")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--output", default="output/test_oh_madison_foreclosure.csv")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    since = date.today() - timedelta(days=args.days)
    records = asyncio.run(Scraper().scrape(since_date=since))
    print(f"Scraped {len(records)} Madison RealAuction records since {since}")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        if records:
            writer = csv.DictWriter(f, fieldnames=list(asdict(records[0]).keys()))
            writer.writeheader()
            for r in records:
                writer.writerow(asdict(r))
        else:
            f.write("")
    print(f"Wrote {out_path}")
    sys.exit(0)
