"""Build a DataSift-ready CSV from the mailable.csv output.

Takes the 279 mailable records and formats them in DataSift's 41-column
schema so Mike can drop the file straight into the upload wizard. Column
headers match DataSift's built-in field names exactly for auto-mapping.

For deceased records: contact = top family heir, owner name still shows
deceased so Mike can see the context.
For LLC records: owner name kept as entity (DataSift will flag incomplete
but the mailing address is still good).
"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

# Match DataSift's exact column names for auto-map during upload.
DATASIFT_COLUMNS = [
    "Property Street Address",
    "Property City",
    "Property State",
    "Property ZIP Code",
    "Owner First Name",
    "Owner Last Name",
    "Mailing Street Address",
    "Mailing City",
    "Mailing State",
    "Mailing ZIP Code",
    "Phone 1",
    "Phone 2",
    "Phone 3",
    "Phone 4",
    "Phone 5",
    "Email 1",
    "Email 2",
    "Email 3",
    "Tags",
    "Lists",
    "Notes",
    "Estimated Value",
    "MSL Status",
    "Last Sale Date",
    "Last Sale Price",
    "Equity Percentage",
    "Foreclosure Date",
    "Year Built",
    "Living SqFt",
    "Bedrooms",
    "Bathrooms",
    "Lot (Acres)",
    # Custom (SiftStack group)
    "Notice Type",
    "County",
    "Date Added",
    "Owner Deceased",
    "Decision Maker",
    "DM Relationship",
    "DM 2 Name",
    "DM 2 Relationship",
    "Source URL",
]

INPUT_XLSX = "/Users/aaron/Downloads/aaron_resultsdriven_notices_2026-06-05_v2.xlsx"
INPUT_MAILABLE = Path(
    "/Users/aaron/Desktop/SiftStack/output/results_driven_2026-06-05/mailable.csv"
)
OUTPUT_PATH = Path(
    "/Users/aaron/Desktop/SiftStack/output/results_driven_2026-06-05/"
    "datasift_upload_2026-06-05.csv"
)


def parse_addr(addr: str) -> dict:
    """Parse 'street, city, state, zip' into components. Handles formatted variants."""
    if not addr or addr == "-":
        return {"street": "", "city": "", "state": "", "zip": ""}
    parts = [p.strip() for p in addr.split(",")]
    if len(parts) >= 4:
        return {
            "street": parts[0],
            "city": parts[1],
            "state": parts[2],
            "zip": parts[3],
        }
    if len(parts) == 3:
        # "street, city, state zip"
        last = parts[2].rsplit(" ", 1)
        return {
            "street": parts[0],
            "city": parts[1],
            "state": last[0] if len(last) == 2 else parts[2],
            "zip": last[1] if len(last) == 2 else "",
        }
    return {"street": addr, "city": "", "state": "", "zip": ""}


def parse_std_addr(std: str) -> dict:
    """Parse 'street, city, state zip-plus4' — Smarty standardized format."""
    if not std:
        return {"street": "", "city": "", "state": "", "zip": ""}
    parts = [p.strip() for p in std.split(",")]
    if len(parts) >= 3:
        last = parts[2].rsplit(" ", 1)
        return {
            "street": parts[0],
            "city": parts[1],
            "state": last[0] if len(last) == 2 else parts[2],
            "zip": last[1] if len(last) == 2 else "",
        }
    return parse_addr(std)


def is_entity(name: str) -> bool:
    if not name:
        return False
    n = name.upper()
    for s in (" LLC", " L.L.C", " CORP", " INC", " TRUST", " LP", " LTD", "ESTATE", "ET AL"):
        if s in n:
            return True
    return False


def build_tags(rec: dict) -> str:
    tags = ["Courthouse Data", "foreclosure", rec["county"].lower() if rec["county"] else ""]
    tags.append(f"{datetime.now():%Y-%m}")
    if rec["is_deceased"] == "Y":
        tags.append("deceased")
    else:
        tags.append("living")
    if rec["is_llc"] == "Y":
        tags.append("llc_owned")
    if rec["absentee"] == "+":
        tags.append("absentee")
    if rec.get("mail_to_source") == "property":
        tags.append("mail_to_property")  # mailing addr failed, using property addr
    p1 = rec.get("phone_1_tier", "")
    if "Tier 1" in p1:
        tags.append("phone_tier_1")
    elif "Tier 2" in p1:
        tags.append("phone_tier_2")
    elif "Tier 3" in p1:
        tags.append("phone_tier_3")
    elif "Tier 4" in p1:
        tags.append("phone_tier_4")
    return ",".join(t for t in tags if t)


def build_notes(rec: dict) -> str:
    parts = []
    if rec["is_deceased"] == "Y":
        parts.append(f"Deceased owner: {rec['owner_name']}")
        parts.append(f"Decision maker: {rec['decision_maker']} ({rec['dm_relationship']})")
    if rec["is_llc"] == "Y":
        parts.append(f"LLC owner: {rec['owner_name']}")
    if rec["absentee"] == "+":
        parts.append("Absentee owner (mailing address differs from property)")
    if rec["sale_date"] and rec["sale_date"] != "-":
        parts.append(f"Sheriff sale: {rec['sale_date']}")
    if rec["zestimate"]:
        parts.append(f"Zestimate: ${rec['zestimate']}")
    if rec["equity_pct"]:
        parts.append(f"Equity: {rec['equity_pct']}")
    if rec["length_of_ownership"]:
        parts.append(f"Owned: {rec['length_of_ownership']}")
    return " | ".join(parts)


def load_xlsx_lookup() -> dict:
    """Build record_id -> raw NicheData row for fields not in mailable.csv."""
    import openpyxl

    wb = openpyxl.load_workbook(INPUT_XLSX, read_only=True, data_only=True)
    ws = wb["Sheet1"]
    rows = list(ws.iter_rows(values_only=True))
    headers = list(rows[0])
    out = {}
    for r in rows[1:]:
        d = dict(zip(headers, r))
        rid = str(d.get("Notice Internal ID") or "")
        out[rid] = d
    return out


def split_name(name: str) -> tuple[str, str]:
    """Split 'first last' or 'first middle last' into (first, last)."""
    if not name or name == "-":
        return ("", "")
    parts = name.strip().split()
    if len(parts) == 1:
        return (parts[0], "")
    return (" ".join(parts[:-1]), parts[-1])


def main():
    nichedata = load_xlsx_lookup()

    with open(INPUT_MAILABLE) as f:
        mailable = list(csv.DictReader(f))

    print(f"Converting {len(mailable)} mailable records to DataSift format...")

    out_rows = []
    today = f"{datetime.now().month}/{datetime.now().day}/{datetime.now().year}"

    for rec in mailable:
        rid = rec["record_id"]
        nd = nichedata.get(rid, {})

        prop = parse_addr(rec["property_address"])
        mail = parse_std_addr(rec["mail_to_standardized"]) if rec.get(
            "mail_to_standardized"
        ) else parse_addr(rec["mailing_address"])

        # For deceased: contact = top family member (already in rec.decision_maker)
        # For living/LLC: contact = owner; for LLC, leave first/last empty
        if rec["is_deceased"] == "Y" and rec["decision_maker"] and rec["decision_maker"] != "-":
            dm_first, dm_last = split_name(rec["decision_maker"])
            owner_first, owner_last = dm_first, dm_last
        elif rec["is_llc"] == "Y":
            owner_first, owner_last = "", ""
        else:
            owner_first = rec["first_name"] if rec["first_name"] != "-" else ""
            owner_last = rec["last_name"] if rec["last_name"] != "-" else ""

        # Second DM (heir / co-owner)
        dm2_name = ""
        dm2_rel = ""
        if rec["is_deceased"] == "Y" and nd:
            for i in range(1, 11):
                name = (nd.get(f"Family {i} Name") or "").strip()
                if name in ("", "-"):
                    continue
                if name.upper() == (rec["decision_maker"] or "").upper():
                    continue
                dm2_name = name
                dm2_rel = (nd.get(f"Family {i} Relation") or "").strip()
                break

        # MSL status: NicheData has Residential Property flag, not MLS. Leave blank.
        # Bathrooms: NicheData has "Total Baths" as integer.
        out_rows.append(
            {
                "Property Street Address": prop["street"],
                "Property City": prop["city"],
                "Property State": prop["state"],
                "Property ZIP Code": prop["zip"],
                "Owner First Name": owner_first,
                "Owner Last Name": owner_last,
                "Mailing Street Address": mail["street"],
                "Mailing City": mail["city"],
                "Mailing State": mail["state"],
                "Mailing ZIP Code": mail["zip"],
                "Phone 1": rec["phone_1"] if rec["phone_1"] != "-" else "",
                "Phone 2": rec["phone_2"] if rec["phone_2"] != "-" else "",
                "Phone 3": rec["phone_3"] if rec["phone_3"] != "-" else "",
                "Phone 4": (nd.get("Phone 4") or "") if (nd.get("Phone 4") or "-") != "-" else "",
                "Phone 5": (nd.get("Phone 5") or "") if (nd.get("Phone 5") or "-") != "-" else "",
                "Email 1": rec["email_1"] if rec["email_1"] not in ("", "-") else "",
                "Email 2": rec["email_2"] if rec["email_2"] not in ("", "-") else "",
                "Email 3": (nd.get("Email 3") or "") if (nd.get("Email 3") or "-") != "-" else "",
                "Tags": build_tags(rec),
                "Lists": "Foreclosure",
                "Notes": build_notes(rec),
                "Estimated Value": rec["zestimate"] if rec["zestimate"] != "-" else "",
                "MSL Status": "",  # NicheData doesn't expose MLS
                "Last Sale Date": (nd.get("Last Sale Date") or "")
                if (nd.get("Last Sale Date") or "-") != "-"
                else "",
                "Last Sale Price": (nd.get("Last Sale Price") or "")
                if (nd.get("Last Sale Price") or "-") != "-"
                else "",
                "Equity Percentage": rec["equity_pct"].rstrip("%") if rec["equity_pct"] else "",
                "Foreclosure Date": rec["sale_date"] if rec["sale_date"] != "-" else "",
                "Year Built": rec["year_built"] if rec["year_built"] != "-" else "",
                "Living SqFt": (nd.get("Building Size") or "")
                if (nd.get("Building Size") or "-") != "-"
                else "",
                "Bedrooms": (nd.get("Total Beds") or "")
                if (nd.get("Total Beds") or "-") != "-"
                else "",
                "Bathrooms": (nd.get("Total Baths") or "")
                if (nd.get("Total Baths") or "-") != "-"
                else "",
                "Lot (Acres)": (nd.get("Land Size") or "")
                if (nd.get("Land Size") or "-") != "-"
                else "",
                "Notice Type": "foreclosure",
                "County": rec["county"],
                "Date Added": today,
                "Owner Deceased": "Yes" if rec["is_deceased"] == "Y" else "No",
                "Decision Maker": rec["decision_maker"] if rec["decision_maker"] != "-" else "",
                "DM Relationship": rec["dm_relationship"]
                if rec["dm_relationship"] != "Owner"
                else "",
                "DM 2 Name": dm2_name,
                "DM 2 Relationship": dm2_rel,
                "Source URL": rec["record_url"],
            }
        )

    with open(OUTPUT_PATH, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=DATASIFT_COLUMNS)
        w.writeheader()
        w.writerows(out_rows)

    print(f"\nWrote {len(out_rows)} rows to:\n  {OUTPUT_PATH}\n")
    print("Sample row (first record):")
    for k, v in out_rows[0].items():
        if v:
            print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
