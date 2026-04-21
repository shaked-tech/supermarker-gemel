import json
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_parse_fund_list():
    from main import parse_fund_list

    raw = json.loads(load_fixture("autocomplete_response.json"))
    funds = parse_fund_list(raw)

    assert isinstance(funds, list)
    assert len(funds) > 800
    first = funds[0]
    assert "id" in first
    assert "name" in first
    assert isinstance(first["id"], str)
    assert isinstance(first["name"], str)
    assert len(first["name"]) > 0


from unittest.mock import patch, Mock


def test_fetch_fund_list():
    from main import fetch_fund_list

    fixture = json.loads(load_fixture("autocomplete_response.json"))
    mock_response = Mock()
    mock_response.json.return_value = fixture
    mock_response.raise_for_status = Mock()

    with patch("main.requests.post", return_value=mock_response) as mock_post:
        funds = fetch_fund_list()

    mock_post.assert_called_once_with(
        "https://www.supermarker.themarker.com/Gemel/GemelAutoComplete.asmx/GetKupotGemelNames",
        json={"searchKupot": ""},
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    assert len(funds) > 800
    assert funds[0]["id"]
    assert funds[0]["name"]


def test_parse_comparison_table():
    from main import parse_comparison_table

    html = load_fixture("comparison_page.html")
    rows = parse_comparison_table(html)

    assert isinstance(rows, list)
    assert len(rows) > 100

    first = rows[0]
    expected_keys = {
        "fund_id",
        "fund_name",
        "monthly_yield",
        "yield_1y",
        "yield_3y",
        "yield_5y",
        "sharpe",
        "mgmt_fee",
        "net_assets",
    }
    assert set(first.keys()) == expected_keys
    assert isinstance(first["fund_name"], str)
    assert len(first["fund_name"]) > 0
    assert isinstance(first["fund_id"], str)


def test_scrape_comparison_table():
    from main import scrape_comparison_table

    fixture_html = load_fixture("comparison_page.html")
    mock_response = Mock()
    mock_response.text = fixture_html
    mock_response.raise_for_status = Mock()

    with patch("main.requests.get", return_value=mock_response) as mock_get:
        rows = scrape_comparison_table()

    mock_get.assert_called_once_with(
        "https://www.supermarker.themarker.com/Gemel/CompareKupotGemel.aspx"
    )
    assert len(rows) > 100
    assert rows[0]["fund_name"]


def test_main_prints_output(capsys):
    from main import main

    fund_list = [{"id": "1", "name": "Fund A"}, {"id": "2", "name": "Fund B"}]
    table_rows = [
        {
            "fund_id": "1",
            "fund_name": "Fund A",
            "monthly_yield": "0.5%",
            "yield_1y": "5.2%",
            "yield_3y": "15.1%",
            "yield_5y": "28.3%",
            "sharpe": "0.8",
            "mgmt_fee": "1.2%",
            "net_assets": "500",
        }
    ]

    with patch("main.fetch_fund_list", return_value=fund_list):
        with patch("main.scrape_comparison_table", return_value=table_rows):
            main()

    output = capsys.readouterr().out
    assert "2 funds" in output
    assert "Fund A" in output
    assert "5.2%" in output
