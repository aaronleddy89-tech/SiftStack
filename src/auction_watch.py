"""Daily Auction Watch — foreclosure records with a set auction date in the
near-term window, bundled with their deep-prospecting PDF links, emailed daily
to Aaron + Mike so Mike can action them.

Set 2026-07-21: counties Franklin / Union / Delaware, ~35-day window, email.
Runs inside the Apify daily push (main.py) after DP PDFs are generated. Sends
via SMTP (stdlib) — no new dependency; gated on email creds being set so it
never breaks the daily run when unconfigured.
"""

from __future__ import annotations

import logging
import os
import smtplib
import ssl
from datetime import date, datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

logger = logging.getLogger(__name__)

DEFAULT_COUNTIES = ["Franklin", "Union", "Delaware"]
DEFAULT_WINDOW_DAYS = 35
# notice types that carry a sheriff-sale/auction date
AUCTION_NOTICE_TYPES = {"foreclosure"}


def _parse_date(s: str):
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m-%d-%Y"):
        try:
            return datetime.strptime(str(s).strip(), fmt).date()
        except (ValueError, AttributeError):
            continue
    return None


def collect_auction_watch(notices, counties=None, window_days=DEFAULT_WINDOW_DAYS, today=None):
    """Return [(notice, auction_date, days_out)] for foreclosure records whose
    auction_date falls within [today, today+window_days] in the target counties,
    sorted soonest-first."""
    want = {c.lower() for c in (counties or DEFAULT_COUNTIES)}
    today = today or date.today()
    horizon = today + timedelta(days=window_days)
    rows = []
    for n in notices:
        nt = (getattr(n, "notice_type", "") or "").lower()
        if AUCTION_NOTICE_TYPES and nt and nt not in AUCTION_NOTICE_TYPES:
            # still allow anything that actually has an auction_date set
            if not (getattr(n, "auction_date", "") or ""):
                continue
        ad = _parse_date(getattr(n, "auction_date", "") or "")
        if not ad:
            continue
        if (getattr(n, "county", "") or "").lower() not in want:
            continue
        if today <= ad <= horizon:
            rows.append((n, ad, (ad - today).days))
    rows.sort(key=lambda t: t[1])
    return rows


def build_auction_email(rows, pdf_by_address=None, today=None):
    """Return (subject, html) for the auction-watch digest."""
    pdf_by_address = pdf_by_address or {}
    today = today or date.today()
    subject = f"Auction Watch — {len(rows)} upcoming sheriff sales ({today:%b %d})"
    trs = []
    for n, ad, days_out in rows:
        addr = getattr(n, "address", "") or ""
        county = getattr(n, "county", "") or ""
        owner = getattr(n, "owner_name", "") or ""
        url = pdf_by_address.get(addr)
        pdf = f'<a href="{url}">DP PDF</a>' if url else "<i>no DP data</i>"
        urgency = "#c0392b" if days_out <= 14 else ("#e67e22" if days_out <= 25 else "#333")
        trs.append(
            f'<tr><td style="color:{urgency};font-weight:bold">{ad:%Y-%m-%d}</td>'
            f'<td style="color:{urgency}">{days_out}d</td><td>{county}</td>'
            f'<td>{addr}</td><td>{owner}</td><td>{pdf}</td></tr>'
        )
    html = (
        "<html><body style='font-family:Arial,sans-serif'>"
        f"<h2>Auction Watch — {len(rows)} upcoming sheriff sales</h2>"
        f"<p>Franklin / Union / Delaware foreclosures with a sale date in the next "
        f"{DEFAULT_WINDOW_DAYS} days, soonest first. Red = ≤14 days.</p>"
        "<table border='1' cellpadding='6' cellspacing='0' style='border-collapse:collapse'>"
        "<tr style='background:#f0f0f0'><th>Auction Date</th><th>Out</th><th>County</th>"
        "<th>Address</th><th>Owner</th><th>Deep Prospect</th></tr>"
        + "".join(trs) + "</table>"
        "<p style='color:#888;font-size:12px'>SiftStack daily Auction Watch.</p>"
        "</body></html>"
    )
    return subject, html


def send_email(subject, html, recipients=None, attachments=None):
    """Send an HTML email via SMTP, optional file attachments. Skips (no-op)
    if creds/recipients unset."""
    host = os.getenv("EMAIL_SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("EMAIL_SMTP_PORT", "587"))
    user = os.getenv("EMAIL_SMTP_USER", "")
    pwd = os.getenv("EMAIL_SMTP_PASSWORD", "")
    recips = recipients or [
        r.strip() for r in os.getenv("AUCTION_WATCH_RECIPIENTS", "").split(",") if r.strip()
    ]
    if not (user and pwd and recips):
        logger.warning("Daily email skipped — EMAIL_SMTP_USER / EMAIL_SMTP_PASSWORD "
                       "/ AUCTION_WATCH_RECIPIENTS not all set")
        return {"sent": False, "reason": "email not configured"}
    msg = MIMEMultipart("mixed")
    msg["Subject"], msg["From"], msg["To"] = subject, user, ", ".join(recips)
    msg.attach(MIMEText(html, "html"))
    for path in (attachments or []):
        try:
            from email.mime.application import MIMEApplication
            with open(path, "rb") as fh:
                part = MIMEApplication(fh.read(), Name=os.path.basename(path))
            part["Content-Disposition"] = f'attachment; filename="{os.path.basename(path)}"'
            msg.attach(part)
        except OSError as e:
            logger.warning("Email attachment failed for %s: %s", path, e)
    try:
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            ctx = ssl.create_default_context()
        with smtplib.SMTP(host, port, timeout=30) as s:
            s.starttls(context=ctx)
            s.login(user, pwd)
            s.sendmail(user, recips, msg.as_string())
        logger.info("Auction Watch emailed to %s", recips)
        return {"sent": True, "recipients": recips}
    except Exception as e:
        logger.error("Auction Watch email failed: %s", e)
        return {"sent": False, "reason": str(e)}


def run_auction_watch(notices, pdf_urls=None, counties=None, window_days=DEFAULT_WINDOW_DAYS):
    """Assemble + email the daily Auction Watch. Returns a summary dict.
    Call from the daily run after DP PDFs are generated (pass pdf_urls =
    [{"address":..., "url":...}])."""
    rows = collect_auction_watch(notices, counties, window_days)
    if not rows:
        logger.info("Auction Watch: no auction dates in the %d-day window", window_days)
        return {"count": 0, "sent": False}
    pdf_by_address = {p["address"]: p["url"] for p in (pdf_urls or []) if p.get("url")}
    subject, html = build_auction_email(rows, pdf_by_address)
    res = send_email(subject, html)
    res["count"] = len(rows)
    logger.info("Auction Watch: %d records in window, email sent=%s", len(rows), res.get("sent"))
    return res
