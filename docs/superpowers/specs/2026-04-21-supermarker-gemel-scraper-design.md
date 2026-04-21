# SuperMarker Gemel Scraper MVP — Design Spec

## Goal

Prove we can programmatically access fund yield data from the SuperMarker Kupot Gemel comparison site at `https://www.supermarker.themarker.com/Gemel/CompareKupotGemel.aspx`. Start small — get data flowing, then expand to cover filters and sorting in later phases.

## Site Analysis

The site is an ASP.NET WebForms 4.0 app. There is no REST API for the main comparison data. Two data access paths exist:

### 1. Autocomplete ASMX endpoint (JSON)

- **URL:** `POST https://www.supermarker.themarker.com/Gemel/GemelAutoComplete.asmx/GetKupotGemelNames`
- **Content-Type:** `application/json; charset=utf-8`
- **Body:** `{"searchKupot": ""}`
- **Returns:** JSON array of ~866 funds, each with `label` (fund name) and `value` (fund ID)

### 2. Server-rendered HTML comparison table

- **URL:** `GET https://www.supermarker.themarker.com/Gemel/CompareKupotGemel.aspx`
- **Table ID:** `gvKupot`
- **Shows:** 200 funds per page (out of ~866 total)
- **Columns:** Fund name, monthly yield, 1yr/3yr/5yr cumulative yields, Sharpe ratio, management fee, net assets
- **Hidden fields per row:** `hfMezahe` (fund ID), `hfUrl` (company logo)

Filtering and sorting use ASP.NET postback (`__doPostBack`) with `__VIEWSTATE` and `__EVENTVALIDATION` tokens — out of scope for MVP.

## MVP Scope

A single Python script that:

1. Calls the autocomplete API to get all fund names + IDs
2. Scrapes the comparison page HTML table to extract yield data for the first 200 funds
3. Prints both results to console

## Project Structure

```
supermarker-gemel/
  main.py             # Single script — API call + HTML scrape
  requirements.txt    # requests, beautifulsoup4, lxml
```

## Dependencies

- `requests` — HTTP client
- `beautifulsoup4` + `lxml` — HTML parsing

## Data Fields (from HTML table)

| Field | Sort Key | Description |
|-------|----------|-------------|
| Fund Name | `SHM_KUPA` | Name, links to detail page |
| Monthly Yield | `TsuaHodshit` | Current month yield % |
| 1-Year Yield | `TSUA_MITZTABERET_LETKUFA` | Cumulative, last year |
| 3-Year Yield | `TSUA_MITZTABERET_36_HODASHIM` | Cumulative, 3 years |
| 5-Year Yield | `TSUA_MITZTABERET_60_HODASHIM` | Cumulative, 5 years |
| Sharpe Ratio | `SHARP_RIBIT_HASRAT_SIKUN` | Risk-adjusted return |
| Management Fee | `Nrhasim` | Average annual % |
| Net Assets | `YITRAT_NCHASIM_LSOF_TKUFA` | Balance in millions NIS |

## Output

Console output:
- Line 1: Count of funds from API (sanity check, expect ~866)
- Formatted table of scraped funds with all yield columns

## Future Phases (out of scope)

- Postback simulation for filters (fund type, company, investment track)
- Pagination to get all 866 funds from the HTML table
- Individual fund detail scraping (`/Gemel/KupatGemel.aspx?ID={id}`)
- Data export (CSV, JSON)
- Scheduled data collection
