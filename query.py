"""Query fund data from SuperMarker. Requires --type flag."""

import csv
import sys
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

VALID_TYPES = ["gemel", "hishtalmut", "pension", "insurance", "savings"]

PENSION_TYPE = "pension"
INSURANCE_TYPE = "insurance"


def ensure_data(fund_type):
    """Pull if needed, return path to latest CSV."""
    latest = DATA_DIR / f"{fund_type}_latest.csv"
    if latest.exists():
        return latest
    from pull_data import pull_single
    result = pull_single(fund_type)
    if result:
        filepath, _, _ = result
        return filepath
    return None


def load_csv(filepath):
    with open(filepath, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def pct(s):
    try:
        return float(s.replace("%", "").replace(",", ""))
    except (ValueError, AttributeError):
        return float("-inf")


def top_n(rows, sort_key, n=10, reverse=True):
    sorted_rows = sorted(rows, key=lambda r: pct(r.get(sort_key, "")), reverse=reverse)
    return sorted_rows[:n]


def print_table(rows, title, sort_key, fund_type):
    print(f"\n{title}")

    if fund_type == PENSION_TYPE:
        header = (f"{'#':>3}  {'Month':>7} {'1Y':>8} {'3Y':>9} {'5Y':>9} "
                  f"{'Sharpe':>7} {'Fee(d)':>7} {'Fee(a)':>7}  Company / Fund")
        sep_len = 86
    elif fund_type == INSURANCE_TYPE:
        header = (f"{'#':>3}  {'Month':>7} {'1Y':>8} {'3Y':>9} {'5Y':>9} "
                  f"{'Sharpe':>7} {'Fee(a)':>7} {'Assets':>8}  Company / Fund")
        sep_len = 87
    else:
        header = (f"{'#':>3}  {'Month':>7} {'1Y':>8} {'3Y':>9} {'5Y':>9} "
                  f"{'Sharpe':>7} {'Fee':>6} {'Assets':>8}  Company / Fund")
        sep_len = 80

    print(header)
    print("-" * sep_len + "  " + "-" * 40)

    for i, r in enumerate(rows, 1):
        company = r.get("company", "")
        label = f"{company} / {r['fund_name']}" if company else r["fund_name"]

        if fund_type == PENSION_TYPE:
            print(
                f"{i:>3}  {r.get('monthly_yield', ''):>7} {r.get('yield_1y', ''):>8} "
                f"{r.get('yield_3y', ''):>9} {r.get('yield_5y', ''):>9} {r.get('sharpe', ''):>7} "
                f"{r.get('mgmt_fee_deposits', ''):>7} {r.get('mgmt_fee_assets', ''):>7}  {label}"
            )
        elif fund_type == INSURANCE_TYPE:
            print(
                f"{i:>3}  {r.get('monthly_yield', ''):>7} {r.get('yield_1y', ''):>8} "
                f"{r.get('yield_3y', ''):>9} {r.get('yield_5y', ''):>9} {r.get('sharpe', ''):>7} "
                f"{r.get('mgmt_fee_assets', ''):>7} {r.get('net_assets', ''):>8}  {label}"
            )
        else:
            print(
                f"{i:>3}  {r.get('monthly_yield', ''):>7} {r.get('yield_1y', ''):>8} "
                f"{r.get('yield_3y', ''):>9} {r.get('yield_5y', ''):>9} {r.get('sharpe', ''):>7} "
                f"{r.get('mgmt_fee', ''):>6} {r.get('net_assets', ''):>8}  {label}"
            )


def fee_sort_key(fund_type):
    if fund_type == PENSION_TYPE:
        return "mgmt_fee_assets"
    if fund_type == INSURANCE_TYPE:
        return "mgmt_fee_assets"
    return "mgmt_fee"


def query_top(rows, field, n, fund_type):
    labels = {
        "yield_1y": "1-Year Yield",
        "yield_3y": "3-Year Yield",
        "yield_5y": "5-Year Yield",
        "monthly_yield": "Monthly Yield",
        "sharpe": "Sharpe Ratio",
        "mgmt_fee": "Management Fee (lowest)",
        "mgmt_fee_assets": "Management Fee on Assets (lowest)",
        "mgmt_fee_deposits": "Management Fee on Deposits (lowest)",
        "net_assets": "Net Assets (largest)",
    }
    title = f"Top {n} by {labels.get(field, field)}"
    reverse = field not in ("mgmt_fee", "mgmt_fee_assets", "mgmt_fee_deposits")
    result = top_n(rows, field, n, reverse=reverse)
    print_table(result, title, field, fund_type)


def parse_args(argv):
    fund_type = None
    rest = []
    i = 0
    while i < len(argv):
        if argv[i] == "--type" and i + 1 < len(argv):
            fund_type = argv[i + 1]
            i += 2
        else:
            rest.append(argv[i])
            i += 1
    return fund_type, rest


def main():
    fund_type, args = parse_args(sys.argv[1:])

    if not fund_type:
        print("Error: --type is required\n")
        print(f"Usage: python query.py --type <{'|'.join(VALID_TYPES)}> <command> [options]")
        print("\nCommands:")
        print("  top1y  [N]       Top N by 1-year yield (default 10)")
        print("  top3y  [N]       Top N by 3-year yield")
        print("  top5y  [N]       Top N by 5-year yield")
        print("  topmonth [N]     Top N by monthly yield")
        print("  sharpe [N]       Top N by Sharpe ratio")
        print("  cheapest [N]     Lowest management fee")
        print("  biggest [N]      Largest net assets")
        print("  search <text>    Search funds or company by name")
        print("  company <name>   List all funds for a company")
        print("  all              Print all funds sorted by 5Y yield")
        return

    if fund_type not in VALID_TYPES:
        print(f"Error: unknown type '{fund_type}'")
        print(f"Available types: {', '.join(VALID_TYPES)}")
        return

    filepath = ensure_data(fund_type)
    if not filepath:
        print(f"No data available for {fund_type}. Run: python pull_data.py")
        return

    rows = load_csv(filepath)
    period = rows[0]["data_period"] if rows else "?"
    print(f"Data period: {period} | Type: {fund_type} | Total funds: {len(rows)}")

    if not args:
        print("\nUsage: python query.py --type <type> <command> [options]")
        return

    cmd = args[0]
    n = int(args[1]) if len(args) > 1 and args[1].isdigit() else 10

    if cmd == "top1y":
        query_top(rows, "yield_1y", n, fund_type)
    elif cmd == "top3y":
        query_top(rows, "yield_3y", n, fund_type)
    elif cmd == "top5y":
        query_top(rows, "yield_5y", n, fund_type)
    elif cmd == "topmonth":
        query_top(rows, "monthly_yield", n, fund_type)
    elif cmd == "sharpe":
        query_top(rows, "sharpe", n, fund_type)
    elif cmd == "cheapest":
        query_top(rows, fee_sort_key(fund_type), n, fund_type)
    elif cmd == "biggest":
        if fund_type == PENSION_TYPE:
            print("Pension funds don't have net assets data.")
            return
        query_top(rows, "net_assets", n, fund_type)
    elif cmd == "search":
        term = " ".join(args[1:])
        matches = [r for r in rows if term in r["fund_name"] or term in r.get("company", "")]
        if not matches:
            print(f'\nNo funds matching "{term}"')
        else:
            matches.sort(key=lambda r: pct(r.get("yield_3y", "")), reverse=True)
            print_table(matches, f'Search: "{term}" ({len(matches)} results)', "yield_3y", fund_type)
    elif cmd == "company":
        term = " ".join(args[1:])
        matches = [r for r in rows if term in r.get("company", "")]
        if not matches:
            print(f'\nNo company matching "{term}"')
        else:
            matches.sort(key=lambda r: pct(r.get("yield_3y", "")), reverse=True)
            print_table(matches, f'Company: "{term}" ({len(matches)} funds)', "yield_3y", fund_type)
    elif cmd == "all":
        sorted_rows = sorted(rows, key=lambda r: pct(r.get("yield_5y", "")), reverse=True)
        print_table(sorted_rows, f"All {len(sorted_rows)} funds by 5Y yield", "yield_5y", fund_type)
    else:
        print(f"Unknown command: {cmd}")


if __name__ == "__main__":
    main()
