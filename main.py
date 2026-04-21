import requests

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
