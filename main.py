import truststore
truststore.inject_into_ssl()

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.supermarker.themarker.com"


def fetch_fund_list():
    resp = requests.post(
        f"{BASE_URL}/Gemel/GemelAutoComplete.asmx/GetKupotGemelNames",
        json={"searchKupot": ""},
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    resp.raise_for_status()
    return parse_fund_list(resp.json())


def parse_fund_list(raw_json):
    return [
        {"id": item["value"], "name": item["label"]}
        for item in raw_json["d"]
    ]


def parse_comparison_table(html):
    soup = BeautifulSoup(html, "lxml")
    table = soup.find("table", id="gvKupot")
    if not table:
        return []

    rows = []
    for tr in table.find_all("tr")[1:]:  # skip header row
        cells = tr.find_all("td")
        if len(cells) < 9:
            continue

        fund_id_input = tr.find("input", id=lambda x: x and "hfMezahe" in x)
        fund_id = fund_id_input["value"] if fund_id_input else ""

        name_link = cells[1].find("a")
        fund_name = name_link.get_text(strip=True) if name_link else cells[1].get_text(strip=True)

        def cell_text(idx):
            return cells[idx].get_text(strip=True)

        rows.append({
            "fund_id": fund_id,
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


def scrape_comparison_table():
    resp = requests.get(f"{BASE_URL}/Gemel/CompareKupotGemel.aspx")
    resp.raise_for_status()
    return parse_comparison_table(resp.text)


def main():
    print("=" * 70)
    print("SuperMarker Gemel Scraper MVP")
    print("=" * 70)

    print("\n--- Fetching fund list from API ---")
    funds = fetch_fund_list()
    print(f"Found {len(funds)} funds via autocomplete API")

    print("\n--- Scraping comparison table ---")
    rows = scrape_comparison_table()
    print(f"Scraped {len(rows)} funds from HTML table\n")

    header = f"{'Name':<40} {'Month':>7} {'1Y':>7} {'3Y':>7} {'5Y':>7} {'Sharpe':>7} {'Fee':>7} {'Assets':>10}"
    print(header)
    print("-" * len(header))
    for row in rows[:20]:
        name = row["fund_name"][:39]
        print(
            f"{name:<40} {row['monthly_yield']:>7} {row['yield_1y']:>7} "
            f"{row['yield_3y']:>7} {row['yield_5y']:>7} {row['sharpe']:>7} "
            f"{row['mgmt_fee']:>7} {row['net_assets']:>10}"
        )

    if len(rows) > 20:
        print(f"\n... and {len(rows) - 20} more funds")


if __name__ == "__main__":
    main()
