# SuperMarker Gemel Scraper MVP — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a single Python script that proves we can access fund yield data from the SuperMarker Kupot Gemel site via both the JSON autocomplete API and HTML table scraping.

**Architecture:** One script (`main.py`) with two functions — one calls the ASMX autocomplete endpoint for fund names/IDs, the other scrapes the HTML comparison table for yield data. A `main()` function calls both and prints results.

**Tech Stack:** Python 3, requests, beautifulsoup4, lxml

---

## File Structure

```
supermarker-gemel/
  main.py             # Single script: fetch_fund_list(), scrape_comparison_table(), main()
  requirements.txt    # requests, beautifulsoup4, lxml
  tests/
    test_main.py      # Tests for parsing logic (using saved HTML fixtures)
    fixtures/
      autocomplete_response.json   # Saved API response for testing
      comparison_page.html         # Saved HTML snippet for testing
```

---

### Task 1: Project setup — requirements and virtual environment

**Files:**
- Create: `requirements.txt`

- [ ] **Step 1: Create requirements.txt**

```
requests>=2.31
beautifulsoup4>=4.12
lxml>=5.0
```

- [ ] **Step 2: Create virtual environment and install dependencies**

Run:
```bash
cd /Users/shakeddotan/supermarker-gemel
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Expected: All packages install successfully, no errors.

- [ ] **Step 3: Add .gitignore**

Create `.gitignore`:
```
.venv/
__pycache__/
*.pyc
.pytest_cache/
```

- [ ] **Step 4: Commit**

```bash
git add requirements.txt .gitignore
git commit -m "chore: add requirements and gitignore"
```

---

### Task 2: Test fixtures — save real API and HTML responses

**Files:**
- Create: `tests/__init__.py`
- Create: `tests/fixtures/autocomplete_response.json`
- Create: `tests/fixtures/comparison_page.html`

We need real response data to write tests against. This task fetches and saves them as fixtures.

- [ ] **Step 1: Create test directories**

Run:
```bash
mkdir -p tests/fixtures
touch tests/__init__.py
```

- [ ] **Step 2: Save autocomplete API response as fixture**

Create `tests/save_fixtures.py` (temporary helper script):

```python
import requests
import json

BASE_URL = "https://www.supermarker.themarker.com"

# Fetch autocomplete response
resp = requests.post(
    f"{BASE_URL}/Gemel/GemelAutoComplete.asmx/GetKupotGemelNames",
    json={"searchKupot": ""},
    headers={"Content-Type": "application/json; charset=utf-8"},
)
resp.raise_for_status()
with open("tests/fixtures/autocomplete_response.json", "w", encoding="utf-8") as f:
    json.dump(resp.json(), f, ensure_ascii=False, indent=2)
print(f"Saved autocomplete response: {len(resp.json()['d'])} funds")

# Fetch comparison page HTML
resp = requests.get(f"{BASE_URL}/Gemel/CompareKupotGemel.aspx")
resp.raise_for_status()
with open("tests/fixtures/comparison_page.html", "w", encoding="utf-8") as f:
    f.write(resp.text)
print(f"Saved comparison page: {len(resp.text)} chars")
```

Run:
```bash
source .venv/bin/activate
python tests/save_fixtures.py
```

Expected: Two files created with real data. Autocomplete should report ~866 funds.

- [ ] **Step 3: Verify fixtures look correct**

Run:
```bash
python -c "import json; d=json.load(open('tests/fixtures/autocomplete_response.json')); print(f'Funds: {len(d[\"d\"])}')"
python -c "from bs4 import BeautifulSoup; soup=BeautifulSoup(open('tests/fixtures/comparison_page.html'), 'lxml'); print(f'Table rows: {len(soup.select(\"#gvKupot tr\"))}')"
```

Expected: Fund count ~866, table rows ~201 (1 header + 200 data rows).

- [ ] **Step 4: Clean up and commit**

```bash
rm tests/save_fixtures.py
git add tests/
git commit -m "test: add API and HTML fixtures from live site"
```

---

### Task 3: Write and implement `parse_fund_list()` — parse autocomplete JSON

**Files:**
- Create: `tests/test_main.py`
- Create: `main.py`

This function takes the raw JSON response dict and returns a list of `(id, name)` tuples.

- [ ] **Step 1: Write the failing test**

Create `tests/test_main.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
source .venv/bin/activate
python -m pytest tests/test_main.py::test_parse_fund_list -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'main'` or `ImportError`.

- [ ] **Step 3: Write minimal implementation**

Create `main.py`:

```python
BASE_URL = "https://www.supermarker.themarker.com"


def parse_fund_list(raw_json):
    return [
        {"id": item["value"], "name": item["label"]}
        for item in raw_json["d"]
    ]
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
source .venv/bin/activate
python -m pytest tests/test_main.py::test_parse_fund_list -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add main.py tests/test_main.py
git commit -m "feat: add parse_fund_list with test"
```

---

### Task 4: Write and implement `fetch_fund_list()` — call autocomplete API

**Files:**
- Modify: `main.py`
- Modify: `tests/test_main.py`

This function makes the HTTP call and returns parsed results.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_main.py`:

```python
import json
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
        f"https://www.supermarker.themarker.com/Gemel/GemelAutoComplete.asmx/GetKupotGemelNames",
        json={"searchKupot": ""},
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    assert len(funds) > 800
    assert funds[0]["id"]
    assert funds[0]["name"]
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
python -m pytest tests/test_main.py::test_fetch_fund_list -v
```

Expected: FAIL — `ImportError: cannot import name 'fetch_fund_list'`.

- [ ] **Step 3: Write minimal implementation**

Add to `main.py` (after `BASE_URL`, before `parse_fund_list`):

```python
import requests


def fetch_fund_list():
    resp = requests.post(
        f"{BASE_URL}/Gemel/GemelAutoComplete.asmx/GetKupotGemelNames",
        json={"searchKupot": ""},
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    resp.raise_for_status()
    return parse_fund_list(resp.json())
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
python -m pytest tests/test_main.py::test_fetch_fund_list -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add main.py tests/test_main.py
git commit -m "feat: add fetch_fund_list to call autocomplete API"
```

---

### Task 5: Write and implement `parse_comparison_table()` — parse HTML table

**Files:**
- Modify: `main.py`
- Modify: `tests/test_main.py`

This function takes raw HTML string and returns a list of dicts with yield data.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_main.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
python -m pytest tests/test_main.py::test_parse_comparison_table -v
```

Expected: FAIL — `ImportError: cannot import name 'parse_comparison_table'`.

- [ ] **Step 3: Write minimal implementation**

Add to `main.py`:

```python
from bs4 import BeautifulSoup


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
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
python -m pytest tests/test_main.py::test_parse_comparison_table -v
```

Expected: PASS

**Note:** If the test fails because the column indices don't match the real HTML, inspect the fixture:
```bash
python -c "
from bs4 import BeautifulSoup
html = open('tests/fixtures/comparison_page.html').read()
soup = BeautifulSoup(html, 'lxml')
table = soup.find('table', id='gvKupot')
header = table.find('tr')
for i, th in enumerate(header.find_all(['th','td'])):
    print(f'{i}: {th.get_text(strip=True)[:40]}')
"
```

Adjust column indices in `parse_comparison_table()` accordingly, then re-run.

- [ ] **Step 5: Commit**

```bash
git add main.py tests/test_main.py
git commit -m "feat: add parse_comparison_table to extract yield data from HTML"
```

---

### Task 6: Write and implement `scrape_comparison_table()` — fetch + parse HTML

**Files:**
- Modify: `main.py`
- Modify: `tests/test_main.py`

This function makes the HTTP GET and returns parsed results.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_main.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
python -m pytest tests/test_main.py::test_scrape_comparison_table -v
```

Expected: FAIL — `ImportError: cannot import name 'scrape_comparison_table'`.

- [ ] **Step 3: Write minimal implementation**

Add to `main.py`:

```python
def scrape_comparison_table():
    resp = requests.get(f"{BASE_URL}/Gemel/CompareKupotGemel.aspx")
    resp.raise_for_status()
    return parse_comparison_table(resp.text)
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
python -m pytest tests/test_main.py::test_scrape_comparison_table -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add main.py tests/test_main.py
git commit -m "feat: add scrape_comparison_table to fetch and parse HTML"
```

---

### Task 7: Write and implement `main()` — tie it all together

**Files:**
- Modify: `main.py`
- Modify: `tests/test_main.py`

- [ ] **Step 1: Write the failing test**

Append to `tests/test_main.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
python -m pytest tests/test_main.py::test_main_prints_output -v
```

Expected: FAIL — `ImportError: cannot import name 'main'`.

- [ ] **Step 3: Write minimal implementation**

Add to `main.py`:

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
python -m pytest tests/test_main.py::test_main_prints_output -v
```

Expected: PASS

- [ ] **Step 5: Run ALL tests**

Run:
```bash
python -m pytest tests/ -v
```

Expected: All 5 tests pass.

- [ ] **Step 6: Commit**

```bash
git add main.py tests/test_main.py
git commit -m "feat: add main() entry point with formatted output"
```

---

### Task 8: End-to-end smoke test — run against live site

**Files:** None modified — this is a manual verification step.

- [ ] **Step 1: Run the script against the live site**

Run:
```bash
source .venv/bin/activate
cd /Users/shakeddotan/supermarker-gemel
python main.py
```

Expected output (approximate):
```
======================================================================
SuperMarker Gemel Scraper MVP
======================================================================

--- Fetching fund list from API ---
Found 866 funds via autocomplete API

--- Scraping comparison table ---
Scraped 200 funds from HTML table

Name                                      Month      1Y      3Y      5Y  Sharpe     Fee    Assets
---------------------------------------------------------------------------------------------------------
[fund name]                                 X.XX%  X.XX%  X.XX%  X.XX%   X.XX   X.XX%      XXXX
...
```

Verify:
- Fund count from API is ~866
- Scraped row count is ~200
- Table shows fund names and numeric yield values
- No errors or exceptions

- [ ] **Step 2: If anything is wrong, fix and re-run**

Common issues:
- Column indices off → inspect HTML fixture headers (see Task 5 Step 4 note)
- Encoding issues → ensure `resp.encoding = 'utf-8'` before `.text`
- Connection errors → check URL is accessible

- [ ] **Step 3: Final commit if any fixes were needed**

```bash
git add -A
git commit -m "fix: adjust scraper for live site response"
```
