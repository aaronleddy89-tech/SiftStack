"""Process a Results Driven (NicheData) export through SiftStack post-processing.

NicheData already enriches with property data, phone scores, emails, family
(heirs), and a deceased flag. This script:

1. Filters out cancelled sales (Sale Status in {cancelled, Cancelled}).
2. Validates mailing addresses via Smarty USPS for deliverability.
3. Applies SiftStack phone tier classification (81-100, 61-80, 41-60, 21-40, 0-20)
   to the existing NicheData score.
4. Routes deceased records: if family enrichment already present, mail to
   highest-scored family member; otherwise queue for SiftStack deep prospecting.
5. Outputs:
   - mailable.csv         (clean list, ready to mail)
   - excluded.csv         (cancelled, undeliverable, etc.)
   - deceased_to_prospect.csv (deceased w/ no family enrichment)
   - summary.txt          (counts, breakdowns)
"""

from __future__ import annotations

import csv
import os
import sys
from datetime import datetime
from pathlib import Path

import openpyxl
from dotenv import load_dotenv
from smartystreets_python_sdk import BasicAuthCredentials, Batch, ClientBuilder
from smartystreets_python_sdk.us_street import Lookup

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

SMARTY_AUTH_ID = os.getenv("SMARTY_AUTH_ID")
SMARTY_AUTH_TOKEN = os.getenv("SMARTY_AUTH_TOKEN")

INPUT_PATH = "/Users/aaron/Downloads/aaron_resultsdriven_notices_2026-06-05_v2.xlsx"
OUTPUT_DIR = Path("/Users/aaron/Desktop/SiftStack/output/results_driven_2026-06-05")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CANCELLED_VALUES = {"cancelled"}  # lowercase compare


def phone_tier(score) -> str:
    if score is None or str(score).strip() in ("", "-"):
        return ""
    try:
        s = int(score)
    except (TypeError, ValueError):
        return ""
    if s >= 81:
        return "Tier 1 (Dial First)"
    if s >= 61:
        return "Tier 2 (Dial Second)"
    if s >= 41:
        return "Tier 3 (Dial Third)"
    if s >= 21:
        return "Tier 4 (Dial Fourth)"
    return "Tier 5 (Drop)"


def load_records(path: str) -> tuple[list[str], list[dict]]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb["Sheet1"]
    rows = list(ws.iter_rows(values_only=True))
    headers = list(rows[0])
    records = [dict(zip(headers, r)) for r in rows[1:]]
    return headers, records


def is_cancelled(rec: dict) -> bool:
    return (rec.get("Sale Status") or "").strip().lower() in CANCELLED_VALUES


def is_deceased(rec: dict) -> bool:
    return (rec.get("Homeowner Deceased") or "").strip() == "+"


def family_count(rec: dict) -> int:
    return sum(
        1
        for i in range(1, 11)
        if (rec.get(f"Family {i} Name") or "").strip() not in ("", "-")
    )


def _smarty_batch(client, addr_strs: list[str]) -> list[dict]:
    """Validate a list of address strings via Smarty. Returns one dict per input."""
    BATCH_SIZE = 100
    out = [None] * len(addr_strs)
    for start in range(0, len(addr_strs), BATCH_SIZE):
        chunk = addr_strs[start : start + BATCH_SIZE]
        batch = Batch()
        for s in chunk:
            lookup = Lookup()
            parts = [p.strip() for p in (s or "").split(",")]
            if len(parts) >= 4:
                lookup.street = parts[0]
                lookup.city = parts[1]
                lookup.state = parts[2]
                lookup.zipcode = parts[3]
            else:
                lookup.street = s or ""
            lookup.max_candidates = 1
            batch.add(lookup)
        try:
            client.send_batch(batch)
        except Exception as e:
            print(f"  Smarty batch {start} failed: {e}")
            for i in range(len(chunk)):
                out[start + i] = {"valid": False}
            continue
        for i, lookup in enumerate(batch):
            c = lookup.result[0] if lookup.result else None
            if c:
                out[start + i] = {
                    "valid": True,
                    "standardized_addr": c.delivery_line_1,
                    "standardized_city": c.components.city_name,
                    "standardized_state": c.components.state_abbreviation,
                    "standardized_zip": f"{c.components.zipcode}-{c.components.plus4_code}"
                    if c.components.plus4_code
                    else c.components.zipcode,
                    "dpv_match_code": c.analysis.dpv_match_code or "",
                    "rdi": c.metadata.rdi or "",
                    "vacant": c.analysis.vacant or "",
                }
            else:
                out[start + i] = {"valid": False}
    return out


def smarty_validate(records: list[dict]) -> dict[int, dict]:
    """Validate mailing addresses via Smarty. Fall back to property address if
    mailing fails — common for absentee owners with bad/stale mailing addresses.

    Returns map of record index -> {valid, standardized_*, dpv_match_code, rdi,
    source} where source = "mailing" or "property" depending on what verified.
    """
    if not (SMARTY_AUTH_ID and SMARTY_AUTH_TOKEN):
        print("WARN: Smarty creds not set -- skipping address validation")
        return {}

    creds = BasicAuthCredentials(SMARTY_AUTH_ID, SMARTY_AUTH_TOKEN)
    client = ClientBuilder(creds).build_us_street_api_client()

    # Pass 1: validate all mailing addresses
    mailings = [(rec.get("Mailing Address") or "").strip() for rec in records]
    print(f"Pass 1: validating {len(mailings)} mailing addresses via Smarty...")
    mres = _smarty_batch(client, mailings)

    results: dict[int, dict] = {}
    fallback_indices: list[int] = []
    for idx, (rec, r) in enumerate(zip(records, mres)):
        if r and r.get("valid") and r.get("dpv_match_code") in ("Y", "S", "D"):
            r["source"] = "mailing"
            results[idx] = r
        else:
            fallback_indices.append(idx)

    print(f"  Mailing verified: {len(results)} | Need property fallback: {len(fallback_indices)}")

    # Pass 2: for failures, try the property address
    if fallback_indices:
        props = [(records[i].get("Address") or "").strip() for i in fallback_indices]
        print(f"Pass 2: validating {len(props)} property addresses as fallback...")
        pres = _smarty_batch(client, props)
        recovered = 0
        for fi, r in zip(fallback_indices, pres):
            if r and r.get("valid") and r.get("dpv_match_code") in ("Y", "S", "D"):
                r["source"] = "property"
                results[fi] = r
                recovered += 1
            else:
                # Keep the mailing result so we can categorize the failure
                mailing_result = mres[fi] or {"valid": False}
                mailing_result["source"] = "neither"
                results[fi] = mailing_result
        print(f"  Recovered via property address: {recovered}")

    return results


def main():
    print(f"Loading {INPUT_PATH}")
    headers, records = load_records(INPUT_PATH)
    print(f"Loaded {len(records)} records\n")

    # Bucketize
    cancelled = [r for r in records if is_cancelled(r)]
    remaining = [r for r in records if not is_cancelled(r)]

    print(f"== Filter: Cancelled ==")
    print(f"  Cancelled (excluded): {len(cancelled)}")
    print(f"  Remaining: {len(remaining)}\n")

    # Smarty validate the remaining
    smarty = smarty_validate(remaining)

    # Bucketize remaining
    deceased_with_family = []
    deceased_no_family = []
    living = []
    review = []  # candidate found but DPV not confirmed -- usually still mailable
    undeliverable = []

    for idx, rec in enumerate(remaining):
        s = smarty.get(idx, {})
        source = s.get("source") or "neither"
        dpv = s.get("dpv_match_code") or ""
        if source == "neither":
            undeliverable.append((rec, s))
            continue
        rec["_smarty"] = s
        rec["_addr_source"] = source  # "mailing" or "property"
        if is_deceased(rec):
            if family_count(rec) >= 1:
                deceased_with_family.append(rec)
            else:
                deceased_no_family.append(rec)
        else:
            living.append(rec)

    # Count where the verified address came from
    from collections import Counter
    sources = Counter(rec.get("_addr_source") for rec in living + deceased_with_family)
    print(f"\n== Post-validation buckets ==")
    print(f"  Living, deliverable:                 {len(living)}")
    print(f"  Deceased w/ family (mail to heir):   {len(deceased_with_family)}")
    print(f"  Deceased no family (queue DP):       {len(deceased_no_family)}")
    print(f"  Undeliverable (both addrs failed):   {len(undeliverable)}")
    print(
        f"  Total mailable:                      "
        f"{len(living) + len(deceased_with_family)}"
    )
    print(f"  Source: mailing={sources.get('mailing', 0)} property={sources.get('property', 0)}")

    # ----- Output: mailable.csv -----
    # SiftStack-style output: a clean row Mike can act on
    out_cols = [
        "record_id",
        "notice_type",
        "county",
        "owner_name",
        "first_name",
        "last_name",
        "is_deceased",
        "is_llc",
        "decision_maker",
        "dm_relationship",
        "property_address",
        "mailing_address",
        "mail_to_standardized",
        "mail_to_zip4",
        "mail_to_source",  # "mailing" or "property"
        "rdi",
        "phone_1",
        "phone_1_tier",
        "phone_2",
        "phone_2_tier",
        "phone_3",
        "phone_3_tier",
        "email_1",
        "email_2",
        "sale_date",
        "sale_status",
        "absentee",
        "zestimate",
        "equity_pct",
        "length_of_ownership",
        "year_built",
        "record_url",
    ]

    def to_out(rec, dm_override=None, dm_rel_override=None):
        s = rec.get("_smarty") or {}
        std_addr = s.get("standardized_addr", "")
        std_city = s.get("standardized_city", "")
        std_state = s.get("standardized_state", "")
        std_zip = s.get("standardized_zip", "")
        std_full = (
            f"{std_addr}, {std_city}, {std_state} {std_zip}" if std_addr else ""
        )
        equity = ""
        try:
            ltv = float(rec.get("LTV Ratio") or 0)
            if ltv:
                equity = f"{100 - ltv:.1f}%"
        except (TypeError, ValueError):
            pass
        return {
            "record_id": rec.get("Notice Internal ID"),
            "notice_type": "foreclosure",
            "county": rec.get("County"),
            "owner_name": rec.get("Name"),
            "first_name": rec.get("First Name"),
            "last_name": rec.get("Last Name"),
            "is_deceased": "Y" if is_deceased(rec) else "N",
            "is_llc": "Y" if (rec.get("LLC Owned Property") or "").strip() == "+" else "N",
            "decision_maker": dm_override or rec.get("Homeowner Name") or rec.get("Name"),
            "dm_relationship": dm_rel_override or ("Owner" if not is_deceased(rec) else "Self (deceased)"),
            "property_address": rec.get("Address"),
            "mailing_address": rec.get("Mailing Address"),
            "mail_to_standardized": std_full,
            "mail_to_zip4": std_zip,
            "mail_to_source": rec.get("_addr_source", ""),
            "rdi": s.get("rdi", ""),
            "phone_1": rec.get("Phone 1"),
            "phone_1_tier": phone_tier(rec.get("Phone 1 Score")),
            "phone_2": rec.get("Phone 2"),
            "phone_2_tier": phone_tier(rec.get("Phone 2 Score")),
            "phone_3": rec.get("Phone 3"),
            "phone_3_tier": phone_tier(rec.get("Phone 3 Score")),
            "email_1": rec.get("Email 1"),
            "email_2": rec.get("Email 2"),
            "sale_date": rec.get("Date of Sale"),
            "sale_status": rec.get("Sale Status"),
            "absentee": rec.get("Absentee Status"),
            "zestimate": rec.get("Zestimate"),
            "equity_pct": equity,
            "length_of_ownership": rec.get("Length of Ownership"),
            "year_built": rec.get("Year Built"),
            "record_url": rec.get("Record URL"),
        }

    mailable_rows = [to_out(rec) for rec in living]

    # For deceased w/ family, pick highest-scored family member as DM
    for rec in deceased_with_family:
        best_idx = None
        best_score = -1
        for i in range(1, 11):
            name = (rec.get(f"Family {i} Name") or "").strip()
            if name in ("", "-"):
                continue
            try:
                score = int(rec.get(f"Family {i} Phone Score") or 0)
            except (TypeError, ValueError):
                score = 0
            if score > best_score:
                best_score = score
                best_idx = i
        if best_idx:
            dm_name = rec.get(f"Family {best_idx} Name")
            dm_rel = rec.get(f"Family {best_idx} Relation")
        else:
            # No scored phone -- just use family 1
            dm_name = rec.get("Family 1 Name")
            dm_rel = rec.get("Family 1 Relation")
        mailable_rows.append(to_out(rec, dm_override=dm_name, dm_rel_override=dm_rel))

    mailable_path = OUTPUT_DIR / "mailable.csv"
    with open(mailable_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=out_cols)
        w.writeheader()
        for row in mailable_rows:
            w.writerow(row)
    print(f"\nWrote {len(mailable_rows)} rows to {mailable_path}")


    # ----- Output: excluded.csv -----
    excluded_cols = ["record_id", "owner_name", "county", "address", "reason", "detail"]
    excluded_rows = []
    for r in cancelled:
        excluded_rows.append(
            {
                "record_id": r.get("Notice Internal ID"),
                "owner_name": r.get("Name"),
                "county": r.get("County"),
                "address": r.get("Address"),
                "reason": "cancelled_sale",
                "detail": r.get("Sale Status"),
            }
        )
    for rec, s in undeliverable:
        excluded_rows.append(
            {
                "record_id": rec.get("Notice Internal ID"),
                "owner_name": rec.get("Name"),
                "county": rec.get("County"),
                "address": rec.get("Address"),
                "reason": "undeliverable",
                "detail": f"dpv={s.get('dpv_match_code', 'none')} valid={s.get('valid', False)}",
            }
        )
    excluded_path = OUTPUT_DIR / "excluded.csv"
    with open(excluded_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=excluded_cols)
        w.writeheader()
        for row in excluded_rows:
            w.writerow(row)
    print(f"Wrote {len(excluded_rows)} rows to {excluded_path}")

    # ----- Output: deceased_to_prospect.csv -----
    dp_path = OUTPUT_DIR / "deceased_to_prospect.csv"
    with open(dp_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=out_cols)
        w.writeheader()
        for rec in deceased_no_family:
            w.writerow(to_out(rec))
    print(f"Wrote {len(deceased_no_family)} rows to {dp_path}")

    # ----- summary.txt -----
    from collections import Counter
    summary_path = OUTPUT_DIR / "summary.txt"
    with open(summary_path, "w") as f:
        f.write(f"Results Driven export processing — {datetime.now():%Y-%m-%d %H:%M}\n")
        f.write(f"Source: {INPUT_PATH}\n")
        f.write("=" * 70 + "\n\n")
        f.write(f"Total records:                       {len(records)}\n\n")
        f.write(f"== Excluded ==\n")
        f.write(f"  Cancelled sales:                   {len(cancelled)}\n")
        f.write(f"  Undeliverable (USPS DPV failed):   {len(undeliverable)}\n\n")
        f.write(f"== Mailable (USPS DPV confirmed) ==\n")
        f.write(f"  Living owners:                     {len(living)}\n")
        f.write(f"  Deceased w/ family (mail to heir): {len(deceased_with_family)}\n")
        f.write(
            f"  Total mailable:                    "
            f"{len(living) + len(deceased_with_family)}\n"
        )
        f.write(f"  By address source: mailing={sources.get('mailing', 0)}  ")
        f.write(f"property={sources.get('property', 0)}\n\n")
        f.write(f"== Queued for deep prospecting ==\n")
        f.write(f"  Deceased w/ no family enrichment:  {len(deceased_no_family)}\n\n")
        f.write(f"== County (mailable) ==\n")
        cm = Counter(r["county"] for r in mailable_rows)
        for k, v in cm.most_common():
            f.write(f"  {k:<15} {v}\n")
        f.write(f"\n== Phone tier (mailable, Phone 1) ==\n")
        tm = Counter(r["phone_1_tier"] or "(no phone)" for r in mailable_rows)
        for k, v in sorted(tm.items()):
            f.write(f"  {k:<35} {v}\n")
        f.write(f"\n== RDI (residential vs commercial, mailable) ==\n")
        rm = Counter(r["rdi"] or "(unknown)" for r in mailable_rows)
        for k, v in rm.most_common():
            f.write(f"  {k:<20} {v}\n")
        f.write(f"\n== LLC owned (mailable) ==\n")
        llc = Counter(r["is_llc"] for r in mailable_rows)
        for k, v in llc.most_common():
            f.write(f"  is_llc={k}: {v}\n")

    print(f"Wrote summary to {summary_path}")
    print(f"\nAll outputs in: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
