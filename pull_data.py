"""Pull fund data from SuperMarker for all fund types."""

import truststore
truststore.inject_into_ssl()

import csv
import re
import sys
from datetime import date
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.supermarker.themarker.com"
DATA_DIR = Path(__file__).parent / "data"

HEBREW_MONTHS = {
    "ינואר": "01", "פברואר": "02", "מרץ": "03", "אפריל": "04",
    "מאי": "05", "יוני": "06", "יולי": "07", "אוגוסט": "08",
    "ספטמבר": "09", "אוקטובר": "10", "נובמבר": "11", "דצמבר": "12",
}

CSV_FIELDS = [
    "fund_id", "company", "fund_name", "fund_type", "data_period", "pull_date",
    "monthly_yield", "yield_1y", "yield_3y", "yield_5y",
    "sharpe", "mgmt_fee", "mgmt_fee_deposits", "mgmt_fee_assets", "net_assets",
]

FUND_TYPES = {
    "gemel": {
        "url": f"{BASE_URL}/Gemel/CompareKupotGemel.aspx",
        "label": "קופות גמל",
        "table_ids": ["gemelTable", "gvKupot"],
        "parser": "lxml",
        "page_size": 200,
        "columns": {
            2: "monthly_yield", 3: "yield_1y", 4: "yield_3y",
            5: "yield_5y", 6: "sharpe", 7: "mgmt_fee", 8: "net_assets",
        },
    },
    "hishtalmut": {
        "url": f"{BASE_URL}/Gemel/CompareHishtalmutFunds.aspx",
        "label": "קרנות השתלמות",
        "table_ids": ["gemelTable", "gvKupot"],
        "parser": "lxml",
        "page_size": 200,
        "columns": {
            2: "monthly_yield", 3: "yield_1y", 4: "yield_3y",
            5: "yield_5y", 6: "sharpe", 7: "mgmt_fee", 8: "net_assets",
        },
    },
    "pension": {
        "url": f"{BASE_URL}/Pension/ComparePensionFunds.aspx",
        "label": "קרנות פנסיה",
        "table_ids": ["gvKranotPensia"],
        "parser": "lxml",
        "page_size": 150,
        "columns": {
            2: "monthly_yield", 3: "yield_1y", 4: "yield_3y",
            5: "yield_5y", 6: "sharpe", 7: "mgmt_fee_deposits", 8: "mgmt_fee_assets",
        },
    },
    "insurance": {
        "url": f"{BASE_URL}/MenahalimInsurance/CompareMenahalimInsurance.aspx",
        "label": "ביטוח מנהלים",
        "table_ids": ["gvKupot"],
        "parser": "lxml",
        "page_size": 100,
        "columns": {
            2: "monthly_yield", 3: "yield_1y", 4: "yield_3y",
            5: "yield_5y", 6: "sharpe", 7: "mgmt_fee_assets", 8: "net_assets",
        },
    },
    "savings": {
        "url": f"{BASE_URL}/MenahalimInsurance/CompareSavingsPolicies.aspx",
        "label": "פוליסות חיסכון",
        "table_ids": ["gvKupot"],
        "parser": "html.parser",
        "page_size": 100,
        "columns": {
            2: "monthly_yield", 3: "yield_1y", 4: "yield_3y",
            5: "yield_5y", 6: "sharpe", 7: "mgmt_fee", 8: "net_assets",
        },
    },
}


def extract_data_period(html):
    soup = BeautifulSoup(html, "lxml")
    el = soup.find(string=re.compile(r"נכון לחודש"))
    if not el:
        return None, None
    text = el.strip()
    for heb, num in HEBREW_MONTHS.items():
        if heb in text:
            year_match = re.search(r"(\d{4})", text)
            year = year_match.group(1) if year_match else str(date.today().year)
            return f"{year}-{num}", heb
    return None, None


def find_existing_pull(fund_type, period):
    if not DATA_DIR.exists():
        return None
    for f in DATA_DIR.glob(f"{fund_type}_{period}_*.csv"):
        return f
    return None


def parse_table(html, type_config):
    parser = type_config["parser"]
    soup = BeautifulSoup(html, parser)

    table = None
    for tid in type_config["table_ids"]:
        table = soup.find("table", id=tid)
        if table:
            break
    if not table:
        return []

    col_map = type_config["columns"]
    rows = []
    for tr in table.find_all("tr")[1:]:
        cells = tr.find_all("td")
        if len(cells) < 9:
            continue

        fund_id = ""
        for inp in tr.find_all("input"):
            val = inp.get("value", "")
            if val.isdigit() and len(val) >= 3:
                fund_id = val
                break

        company_span = cells[0].find("span", id=lambda x: x and x.startswith("companyName"))
        company = company_span.get_text(strip=True) if company_span else ""

        fund_name = cells[1].get_text(strip=True)

        row = {"fund_id": fund_id, "company": company, "fund_name": fund_name}
        for idx, field in col_map.items():
            row[field] = cells[idx].get_text(strip=True)

        rows.append(row)

    return rows


def scrape_all_pages(type_name, type_config):
    url = type_config["url"]
    page_size = type_config["page_size"]

    print(f"  Fetching page 1...")
    resp = requests.get(url)
    resp.raise_for_status()
    first_html = resp.text

    all_rows = parse_table(first_html, type_config)
    print(f"    {len(all_rows)} funds")

    if len(all_rows) >= page_size:
        page = 2
        while True:
            print(f"  Fetching page {page}...")
            resp = requests.get(f"{url}?page={page}")
            resp.raise_for_status()
            rows = parse_table(resp.text, type_config)
            if not rows:
                break
            all_rows.extend(rows)
            print(f"    {len(rows)} funds (total: {len(all_rows)})")
            if len(rows) < page_size:
                break
            page += 1

    return all_rows, first_html


def save_csv(rows, type_name, period, pull_date):
    DATA_DIR.mkdir(exist_ok=True)
    filename = f"{type_name}_{period}_{pull_date}.csv"
    filepath = DATA_DIR / filename

    for row in rows:
        row["fund_type"] = type_name
        row["data_period"] = period
        row["pull_date"] = pull_date

    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    latest = DATA_DIR / f"{type_name}_latest.csv"
    if latest.is_symlink() or latest.exists():
        latest.unlink()
    latest.symlink_to(filepath.name)

    return filepath


def pull_type(type_name, type_config):
    """Pull one fund type. Returns (csv_path, period, was_fresh) or None on error."""
    url = type_config["url"]
    label = type_config["label"]

    print(f"\n--- {label} ({type_name}) ---")
    try:
        resp = requests.get(url)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"  Warning: could not fetch {type_name}: {e}")
        return None

    period, month_name = extract_data_period(resp.text)
    if not period:
        print("  Warning: could not detect data period")
        period = "unknown"
        month_name = "unknown"

    print(f"  Data period: {month_name} ({period})")

    existing = find_existing_pull(type_name, period)
    if existing:
        print(f"  Already pulled: {existing.name}")
        return existing, period, False

    print(f"  Pulling all pages...")
    first_page_rows = parse_table(resp.text, type_config)
    all_rows = list(first_page_rows)
    print(f"    Page 1: {len(first_page_rows)} funds")

    page_size = type_config["page_size"]
    if len(first_page_rows) >= page_size:
        page = 2
        while True:
            page_url = f"{url}?page={page}"
            print(f"    Fetching page {page}...")
            try:
                resp = requests.get(page_url)
                resp.raise_for_status()
            except requests.RequestException as e:
                print(f"    Warning: page {page} failed: {e}")
                break
            rows = parse_table(resp.text, type_config)
            if not rows:
                break
            all_rows.extend(rows)
            print(f"      {len(rows)} funds (total: {len(all_rows)})")
            if len(rows) < page_size:
                break
            page += 1

    pull_date = date.today().isoformat()
    filepath = save_csv(all_rows, type_name, period, pull_date)
    print(f"  Saved {len(all_rows)} funds to {filepath.name}")
    return filepath, period, True


def pull():
    """Pull all fund types. Returns list of (type_name, csv_path, period, was_fresh)."""
    print("Pulling all fund types from SuperMarker...")
    results = []
    for type_name, type_config in FUND_TYPES.items():
        result = pull_type(type_name, type_config)
        if result:
            filepath, period, fresh = result
            results.append((type_name, filepath, period, fresh))
    return results


def pull_single(type_name):
    """Pull a single fund type. Returns (csv_path, period, was_fresh)."""
    if type_name not in FUND_TYPES:
        print(f"Unknown fund type: {type_name}")
        print(f"Available types: {', '.join(FUND_TYPES)}")
        return None
    return pull_type(type_name, FUND_TYPES[type_name])


def main():
    print("SuperMarker Fund Data Pull")
    print("=" * 40)
    results = pull()
    fresh_count = sum(1 for _, _, _, fresh in results if fresh)
    print(f"\nDone. {len(results)} types processed, {fresh_count} freshly pulled.")


if __name__ == "__main__":
    main()
