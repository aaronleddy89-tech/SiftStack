"""Reverse Prospector — wholesale-first deal analysis + buyer targeting.

Feed an address → get the whole underwrite Danielle needs to craft a wholesale
offer, on any deal in the ICP pipeline:

  1. Subject truth               (comp_analyzer.fetch_subject_property)
  2. Comps → DUAL-TRACK ARV      (zillow_market_api /search + comp_package)
                                  base = same-bed wholesale underwrite; upside = verified reconfig
  3. Repairs TWO WAYS            flipper (retail finishes) vs landlord (rental-grade, lower)
  4. Buyer ACQUISITION BAND      = the DISTRESSED sold-comp band = where buyers actually buy
                                  (plus the retail exit band)
  5. Cash-buyer DEMAND           active cash buyers in the zip/band (SiftMap preset_cash_buyer)
  6. Wholesale OFFER BRACKETS    MAO = 75% ARV - repairs - fee, shown as
                                  Green $30K / Yellow $20K / Red $10K assignment (target >= $25K)

Wholesale-first (~90% of deals). Output is a decision sheet — never a fired
action. Danielle reads ARV + repairs + where buyers buy + the offer brackets and
crafts the deal (offer low for a bigger fee on a motivated seller; offer high in
the Red bracket to win a competitive one).
"""

from __future__ import annotations

import logging
import os
import statistics

import config

logger = logging.getLogger(__name__)

MAO_PCT = 0.75
# (label, assignment fee). Green = offer low / keep the most; Red = offer high to win / min fee.
FEE_BRACKETS = [("Green", 30000), ("Yellow", 20000), ("Red", 10000)]
TARGET_FEE = 25000
DEFAULT_REGION = "columbus"

# Operating counties (from the account's AI counties; Aaron 2026-07-22).
OPERATING_COUNTIES = ["Franklin", "Montgomery", "Greene", "Delaware",
                      "Union", "Miami", "Madison", "Clark"]


def offer_brackets(arv_base: float, repairs: float) -> list[dict]:
    """MAO = 75%*ARV - repairs - fee. `max_offer` = the most you can pay to the
    seller and still net that assignment fee."""
    out = []
    for label, fee in FEE_BRACKETS:
        offer = MAO_PCT * arv_base - repairs - fee
        out.append({"bracket": label, "assignment_fee": fee,
                    "max_offer": max(0, round(offer / 500) * 500)})
    return out


def _band(rows):
    p = sorted(x.price for x in rows if getattr(x, "price", 0))
    if not p:
        return None
    return {"low": p[0], "median": round(statistics.median(p)), "high": p[-1], "n": len(p)}


def _bucket_comps(sold):
    """Split sold comps into condition buckets; the DISTRESSED band is where
    investors acquire, the RETAIL band is the flip exit."""
    from comp_package import classify
    buckets: dict[str, list] = {}
    for l in sold:
        buckets.setdefault(classify(l), []).append(l)
    return {
        "acquisition_band": _band(buckets.get("DISTRESSED", [])),      # where buyers buy
        "retail_band": _band(buckets.get("RENOVATED/RETAIL", [])),     # flip exit
        "average_band": _band(buckets.get("AVERAGE", [])),
        "bucket_counts": {k: len(v) for k, v in buckets.items()},
    }


def _estimate_arv(subject, sold) -> dict:
    """Size-filtered ppsf ARV — calibrated against pinned Dayton 45414 ARVs
    (lands within ~$10-15K). Renovated-retail comps within ±size of the subject;
    median ppsf × subject sqft, capped at the 75th percentile of comparable
    prices. This replaces comp_package.dual_track_arv's clamp-to-band-median for
    the base, which was dragging normal-sized subjects ~15% low. Property
    specifics (garage, condition, corner lot) remain the analyst's manual layer.
    """
    from comp_package import classify
    if not subject.sqft:
        return {"arv": 0, "band": None, "ppsf": 0, "n": 0}
    retail = [l for l in sold if classify(l) == "RENOVATED/RETAIL" and l.sqft and l.price]

    def comps(dbeds, ssize):
        return [l for l in retail if abs(l.beds - subject.bedrooms) <= dbeds
                and (1 - ssize) <= l.sqft / subject.sqft <= (1 + ssize)]
    c = comps(0, 0.35) or comps(1, 0.40) or comps(1, 0.55) or retail
    if not c:
        return {"arv": 0, "band": None, "ppsf": 0, "n": 0}
    ppsf = statistics.median(l.ppsf for l in c)
    prices = sorted(l.price for l in c)
    p25 = prices[max(0, len(prices) // 4)]
    p75 = prices[min(len(prices) - 1, (3 * len(prices)) // 4)]
    est = min(ppsf * subject.sqft, p75)
    return {"arv": round(est / 5000) * 5000, "band": (round(p25), round(p75)),
            "ppsf": round(ppsf), "n": len(c)}


def repairs_two_ways(subject, region: str = DEFAULT_REGION) -> dict:
    """Flipper repairs (retail finishes) vs landlord repairs (rental-grade,
    lower — they finish to rent, not to sell retail)."""
    from rehab_estimator import estimate_rehab

    def total(tier, scope):
        try:
            est = estimate_rehab(subject.address, subject.sqft, subject.bedrooms,
                                 subject.bathrooms, subject.year_built,
                                 tier=tier, scope=scope, region=region)
            return round(getattr(est, "total_cost", 0) or 0)
        except Exception as e:
            logger.warning("rehab estimate failed: %s", e)
            return 0
    # Flipper: builder-grade retail finishes, full scope. Landlord: base
    # rental-grade finishes, mid scope (systems + turn, not a retail remodel).
    return {"flipper": total(2, "full"), "landlord": total(1, "mid")}


def cash_buyer_demand(zip_code: str, value_min: int, value_max: int) -> dict | None:
    """SiftMap preset_cash_buyer demand signal for the zip/band — how many cash
    buyers are active, how corporate, and their avg investor score. (Names come
    from a detail/portfolio pass; this is the demand read.)"""
    from datasift_api import DataSiftAPI, SIFTMAP_BASE
    key = getattr(config, "DATASIFT_API_KEY", "") or os.getenv("DATASIFT_API_KEY", "")
    if not key or not zip_code:
        return None
    smap = DataSiftAPI(key, base_url=SIFTMAP_BASE)
    try:
        res = smap._request("POST", "/properties/search/", json={
            "filters": {"preset_cash_buyer": True, "value_min": value_min, "value_max": value_max},
            "addresses": [{"search": zip_code, "type": "zip", "value": zip_code, "title": zip_code}]})
    except Exception as e:
        logger.warning("cash-buyer search failed: %s", e)
        return None
    data = res.get("data") or []
    corp = sum(1 for d in data if d.get("corporateOwned"))
    scores = [d.get("investor_off_market_score") for d in data if d.get("investor_off_market_score")]
    return {
        "active_cash_buyers": res.get("total_results", len(data)),
        "corporate_pct": round(corp / len(data) * 100) if data else 0,
        "avg_investor_score": round(statistics.mean(scores)) if scores else None,
        "sampled": len(data),
    }


def analyze(address: str, city: str = "", state: str = "OH", zip_code: str = "",
            beds: int = 0, sqft: int = 0) -> dict:
    """Full reverse-prospect underwrite for one deal. Returns a structured dict;
    pass to format_summary() for a readable decision sheet. Robust when the
    address API can't find the subject — falls back to a zip-median ARV and
    flags it (pass beds/sqft for an exact ARV)."""
    from comp_analyzer import fetch_subject_property, SubjectProperty
    from zillow_market_api import ZillowMarketAPI
    from comp_package import dual_track_arv, classify

    subject = fetch_subject_property(address, city, state)
    subject_found = subject is not None
    if not subject_found:
        subject = SubjectProperty(address=address, city=city, state=state, zip_code=zip_code)
    if beds:
        subject.bedrooms = beds
    if sqft:
        subject.sqft = sqft
    zc = zip_code or getattr(subject, "zip_code", "") or ""

    # FAST comp pull: targeted OH deal band + capped recursion + 9 months
    # (~10-25s), vs the full 8-band 2-3yr sweep used for the Excel package.
    sold = (ZillowMarketAPI().pull_sold(zc, months_back=9,
            bands=[(30_000, 250_000), (250_001, 500_000)], max_depth=2)
            if zc else [])

    if subject.bedrooms and subject.sqft:
        est = _estimate_arv(subject, sold)   # calibrated size-filtered ppsf
        base, base_band, arv_flag = est["arv"], est["band"], ""
        # Upside = the higher-bed reconfig band from dual_track (only if truly
        # higher than base — sparse/cheaper higher-bed comps otherwise misfire).
        dt = dual_track_arv(subject.bedrooms, subject.sqft, sold)
        upside = (dt.get("upside") or {}).get("arv", 0)
        if not upside or upside <= base:
            upside = 0
    else:
        # No subject size → approximate ARV from the zip's renovated-retail median.
        retail = [l for l in sold if classify(l) == "RENOVATED/RETAIL" and l.price]
        base = round(statistics.median([l.price for l in retail]) / 5000) * 5000 if retail else 0
        upside, base_band = 0, None
        arv_flag = "APPROX (zip retail median — subject beds/sqft unknown; pass --beds/--sqft for exact)"

    market = _bucket_comps(sold)
    repairs = (repairs_two_ways(subject) if (subject.sqft and subject.bedrooms)
               else {"flipper": 0, "landlord": 0})
    vmin = int(base * 0.4) if base else 60000
    vmax = int(base * 1.1) if base else 350000
    demand = cash_buyer_demand(zc, vmin, vmax)

    return {
        "subject": {"address": subject.address or address, "city": subject.city or city,
                    "state": subject.state or state, "zip": zc, "found": subject_found,
                    "beds": subject.bedrooms, "baths": subject.bathrooms, "sqft": subject.sqft,
                    "year_built": subject.year_built, "zestimate": subject.zestimate},
        "arv": {"base": base, "base_flag": arv_flag, "upside": upside,
                "base_band": base_band, "comps_used": len(sold)},
        "repairs": repairs,
        "market": market,
        "cash_buyer_demand": demand,
        "offers_flipper": offer_brackets(base, repairs["flipper"]),
        "offers_landlord": offer_brackets(base, repairs["landlord"]),
    }


def format_summary(r: dict) -> str:
    s = r["subject"]; a = r["arv"]; rep = r["repairs"]; m = r["market"]; d = r.get("cash_buyer_demand")
    L = []
    L.append(f"REVERSE PROSPECT — {s['address']}, {s['city']} {s['state']} {s['zip']}")
    if s.get("found"):
        L.append(f"  {s['beds']}bd/{s['baths']}ba  {s['sqft']:,}sf  built {s['year_built']}  Zest ${s['zestimate']:,.0f}")
    else:
        extra = f"  ({s['beds']}bd {s['sqft']:,}sf provided)" if s['sqft'] else ""
        L.append(f"  ⚠ subject not found in address API — ARV is a zip approximation{extra}. "
                 f"Pass --beds/--sqft for exact.")
    L.append("")
    L.append(f"ARV (base, underwrite here): ${a['base']:,.0f}"
             + (f"   |  upside (verified reconfig): ${a['upside']:,.0f}" if a['upside'] else "")
             + (f"   [{a['base_flag']}]" if a['base_flag'] else "")
             + f"   ({a['comps_used']} sold comps)")
    if m.get("acquisition_band"):
        b = m["acquisition_band"]
        L.append(f"WHERE BUYERS BUY (distressed comp band): ${b['low']:,.0f}–${b['high']:,.0f} "
                 f"(median ${b['median']:,.0f}, n={b['n']})")
    if m.get("retail_band"):
        b = m["retail_band"]
        L.append(f"Retail exit (renovated band): ${b['low']:,.0f}–${b['high']:,.0f} (median ${b['median']:,.0f})")
    if d:
        L.append(f"Cash-buyer demand here: {d['active_cash_buyers']:,} active "
                 f"({d['corporate_pct']}% corporate"
                 + (f", avg investor score {d['avg_investor_score']}" if d['avg_investor_score'] else "") + ")")
    L.append("")
    L.append(f"REPAIRS — flipper (retail): ${rep['flipper']:,.0f}   |   landlord (rental-grade): ${rep['landlord']:,.0f}")
    L.append("")
    for label, offers in (("FLIPPER exit", r["offers_flipper"]), ("LANDLORD exit", r["offers_landlord"])):
        L.append(f"OFFER BRACKETS — {label} (MAO = 75% ARV − repairs − fee):")
        for o in offers:
            tag = "  ⟵ target" if o["assignment_fee"] >= TARGET_FEE else ""
            L.append(f"    {o['bracket']:6s} (${o['assignment_fee']:,} fee): offer up to ${o['max_offer']:,.0f}{tag}")
    L.append("")
    L.append("Green = offer low, keep the biggest fee (motivated seller). "
             "Red = offer high to win, min fee. Target ≥ $25K.")
    return "\n".join(L)


if __name__ == "__main__":
    import argparse
    logging.basicConfig(level=logging.WARNING)
    ap = argparse.ArgumentParser(description="Reverse-prospect a deal (wholesale underwrite + buyers)")
    ap.add_argument("--address", required=True)
    ap.add_argument("--city", default="")
    ap.add_argument("--state", default="OH")
    ap.add_argument("--zip", default="", dest="zip_code")
    ap.add_argument("--beds", type=int, default=0)
    ap.add_argument("--sqft", type=int, default=0)
    args = ap.parse_args()
    print(format_summary(analyze(args.address, args.city, args.state, args.zip_code,
                                 beds=args.beds, sqft=args.sqft)))
