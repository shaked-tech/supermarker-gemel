# Multi Fund Type Support

Add support for 5 fund types from SuperMarker, each with its own CSV and query capability.

## Fund Types

| Key | Page | URL Path | Page Size |
|-----|------|----------|-----------|
| `gemel` | קופות גמל | `/Gemel/CompareKupotGemel.aspx` | 200 |
| `hishtalmut` | קרנות השתלמות | `/Gemel/CompareHishtalmutFunds.aspx` | 200 |
| `pension` | קרנות פנסיה | `/Pension/ComparePensionFunds.aspx` | ~150 |
| `insurance` | ביטוח מנהלים | `/MenahalimInsurance/CompareMenahalimInsurance.aspx` | 100 |
| `savings` | פוליסות חיסכון | `/MenahalimInsurance/CompareSavingsPolicies.aspx` | 100 |

## CSV Schema

All types share a superset schema. Each type fills what its page provides, leaving the rest blank.

```
fund_id, company, fund_name, fund_type, data_period, pull_date,
monthly_yield, yield_1y, yield_3y, yield_5y, sharpe,
mgmt_fee, mgmt_fee_deposits, mgmt_fee_assets, net_assets
```

Column mapping per type:

| Column | gemel | hishtalmut | pension | insurance | savings |
|--------|-------|------------|---------|-----------|---------|
| `company` | yes (separate span) | no | no | no | no |
| `mgmt_fee` | yes | yes | - | - | yes |
| `mgmt_fee_deposits` | - | - | yes | - | - |
| `mgmt_fee_assets` | - | - | yes | yes | - |
| `net_assets` | yes | yes | - | yes | yes |

## File Layout

Each type gets its own CSV files in `data/`:

```
data/gemel_2026-02_2026-04-25.csv
data/gemel_latest.csv -> gemel_2026-02_2026-04-25.csv
data/pension_2026-02_2026-04-25.csv
data/pension_latest.csv -> pension_2026-02_2026-04-25.csv
...
```

## pull_data.py Changes

### Fund Type Registry

A `FUND_TYPES` dict defines URL, page size, and column-index-to-field mapping for each type. The parser uses this mapping to extract the correct fields from each page's table.

### Pull Flow

`pull()` iterates all 5 types. For each:
1. Fetch page 1, extract data period from HTML
2. Check if `data/{type}_{period}_*.csv` exists — skip if so
3. Parse page 1, paginate with `?page=N` until a page returns fewer rows than page size
4. Save CSV with superset schema, update `{type}_latest.csv` symlink

### Pension Pagination

The Pension page may use ASP.NET PostBack instead of `?page=N`. Strategy:
1. Try `?page=2` first
2. If it returns identical data to page 1, fall back to POST-based pagination using `__VIEWSTATE` and `__EVENTVALIDATION` hidden fields from the HTML

### Table Parsing

Each fund type has a column mapping config:

```python
FUND_TYPES = {
    "gemel": {
        "url": "/Gemel/CompareKupotGemel.aspx",
        "page_size": 200,
        "table_id": ["gemelTable", "gvKupot"],
        "has_company_span": True,
        "columns": {
            2: "monthly_yield", 3: "yield_1y", 4: "yield_3y",
            5: "yield_5y", 6: "sharpe", 7: "mgmt_fee", 8: "net_assets",
        },
    },
    "pension": {
        "url": "/Pension/ComparePensionFunds.aspx",
        "page_size": 150,
        "table_id": ["gvKranotPensia"],
        "has_company_span": False,
        "columns": {
            2: "monthly_yield", 3: "yield_1y", 4: "yield_3y",
            5: "yield_5y", 6: "sharpe", 7: "mgmt_fee_deposits", 8: "mgmt_fee_assets",
        },
    },
    # ... similar for hishtalmut, insurance, savings
}
```

`parse_comparison_table()` accepts the fund type config and uses it to map cell indices to field names.

## query.py Changes

### --type Flag

`--type` is required on all commands. It determines which `{type}_latest.csv` to load.

```
python query.py --type pension top3y 10
python query.py --type gemel company הראל
```

### Adaptive Table Output

`print_table()` adapts columns based on fund type:
- **pension**: shows `Fee(dep)` and `Fee(ast)` columns, omits `Assets`
- **insurance**: shows `Fee(ast)` column, omits `Fee`
- **others**: shows `Fee` and `Assets` as today

### Skill Integration

The `/supermarker-gemel` skill passes `--type` through to query.py:

```
/supermarker-gemel --type pension top3y 10
/supermarker-gemel company הראל --type savings
```

`pull` command triggers all 5 types (no type flag needed).

## Error Handling

- If a type's page is unreachable during pull, log a warning and continue with the other types
- If `{type}_latest.csv` doesn't exist when querying, print a message to run pull first
