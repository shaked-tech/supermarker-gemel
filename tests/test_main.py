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
