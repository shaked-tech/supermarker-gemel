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
