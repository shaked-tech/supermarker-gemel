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
