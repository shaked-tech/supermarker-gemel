"""Pull Kupot Gemel data from SuperMarker. Skips if current period already pulled."""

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
GEMEL_URL = f"{BASE_URL}/Gemel/CompareKupotGemel.aspx"
DATA_DIR = Path(__file__).parent / "data"

HEBREW_MONTHS = {
    "ינואר": "01", "פברואר": "02", "מרץ": "03", "אפריל": "04",
    "מאי": "05", "יוני": "06", "יולי": "07", "אוגוסט": "08",
    "ספטמבר": "09", "אוקטובר": "10", "נובמבר": "11", "דצמבר": "12",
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


def find_existing_pull(period):
    if not DATA_DIR.exists():
        return None
    for f in DATA_DIR.glob(f"gemel_{period}_*.csv"):
        return f
    return None


def parse_comparison_table(html):
    soup = BeautifulSoup(html, "lxml")
    table = soup.find("table", id="gemelTable") or soup.find("table", id="gvKupot")
    if not table:
        return []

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

        def cell_text(idx):
            return cells[idx].get_text(strip=True)

        rows.append({
            "fund_id": fund_id,
            "company": company,
            "fund_name": fund_name,
            "monthly_yield": cell_text(2),
            "yield_1y": cell_text(3),
            "yield_3y": cell_text(4),
            "yield_5y": cell_text(5),
            "sharpe": cell_text(6),
            "mgmt_fee": cell_text(7),
            "net_assets": cell_text(8),
        })

    return rows


def scrape_all_pages():
    all_rows = []
    first_html = None
    page = 1

    while True:
        url = f"{GEMEL_URL}?page={page}" if page > 1 else GEMEL_URL
        print(f"  Fetching page {page}...")
        resp = requests.get(url)
        resp.raise_for_status()

        if page == 1:
            first_html = resp.text

        rows = parse_comparison_table(resp.text)
        if not rows:
            break

        all_rows.extend(rows)
        print(f"    {len(rows)} funds (total: {len(all_rows)})")

        if len(rows) < 200:
            break
        page += 1

    return all_rows, first_html


def save_csv(rows, period, pull_date):
    DATA_DIR.mkdir(exist_ok=True)
    filename = f"gemel_{period}_{pull_date}.csv"
    filepath = DATA_DIR / filename

    fields = [
        "fund_id", "company", "fund_name", "data_period", "pull_date",
        "monthly_yield", "yield_1y", "yield_3y", "yield_5y",
        "sharpe", "mgmt_fee", "net_assets",
    ]

    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            row["data_period"] = period
            row["pull_date"] = pull_date
            writer.writerow(row)

    latest = DATA_DIR / "gemel_latest.csv"
    if latest.is_symlink() or latest.exists():
        latest.unlink()
    latest.symlink_to(filepath.name)

    return filepath


def pull():
    """Pull data. Returns (csv_path, period, was_fresh_pull)."""
    print("Checking site for current data period...")
    resp = requests.get(GEMEL_URL)
    resp.raise_for_status()

    period, month_name = extract_data_period(resp.text)
    if not period:
        print("Warning: could not detect data period")
        period = "unknown"
        month_name = "unknown"

    print(f"Site data period: {month_name} ({period})")

    existing = find_existing_pull(period)
    if existing:
        print(f"Already pulled for {period}: {existing.name}")
        return existing, period, False

    print(f"\nNew period — pulling all pages...")
    first_page_rows = parse_comparison_table(resp.text)
    all_rows = list(first_page_rows)
    print(f"  Page 1: {len(first_page_rows)} funds")

    if len(first_page_rows) >= 200:
        page = 2
        while True:
            url = f"{GEMEL_URL}?page={page}"
            print(f"  Fetching page {page}...")
            resp = requests.get(url)
            resp.raise_for_status()
            rows = parse_comparison_table(resp.text)
            if not rows:
                break
            all_rows.extend(rows)
            print(f"    {len(rows)} funds (total: {len(all_rows)})")
            if len(rows) < 200:
                break
            page += 1

    pull_date = date.today().isoformat()
    filepath = save_csv(all_rows, period, pull_date)
    print(f"\nSaved {len(all_rows)} funds to {filepath.name}")
    return filepath, period, True


def main():
    print("SuperMarker Gemel Data Pull")
    print("=" * 40)
    filepath, period, fresh = pull()
    if not fresh:
        print("No new data to pull.")
    print(f"\nLatest data: {filepath}")


if __name__ == "__main__":
    main()
