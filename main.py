BASE_URL = "https://www.supermarker.themarker.com"


def parse_fund_list(raw_json):
    return [
        {"id": item["value"], "name": item["label"]}
        for item in raw_json["d"]
    ]
