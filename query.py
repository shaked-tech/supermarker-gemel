"""Query pulled Kupot Gemel data. Auto-pulls if current period not yet fetched."""

import csv
import sys
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"


def ensure_data():
    """Pull if needed, return path to latest CSV."""
    from pull_data import pull
    filepath, period, fresh = pull()
    if fresh:
        print()
    return filepath


def load_csv(filepath):
    with open(filepath, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def pct(s):
    try:
        return float(s.replace("%", "").replace(",", ""))
    except (ValueError, AttributeError):
        return float("-inf")


def top_n(rows, sort_key, n=10, reverse=True):
    sorted_rows = sorted(rows, key=lambda r: pct(r[sort_key]), reverse=reverse)
    return sorted_rows[:n]


def print_table(rows, title, sort_key):
    print(f"\n{title}")
    print(f"{'#':>3}  {'Month':>7} {'1Y':>8} {'3Y':>9} {'5Y':>9} {'Sharpe':>7} {'Fee':>6} {'Assets':>8}  Company / Fund")
    print("-" * 80 + "  " + "-" * 40)
    for i, r in enumerate(rows, 1):
        company = r.get("company", "")
        label = f"{company} / {r['fund_name']}" if company else r["fund_name"]
        print(
            f"{i:>3}  {r['monthly_yield']:>7} {r['yield_1y']:>8} "
            f"{r['yield_3y']:>9} {r['yield_5y']:>9} {r['sharpe']:>7} "
            f"{r['mgmt_fee']:>6} {r['net_assets']:>8}  {label}"
        )


def query_top(rows, field, n=10):
    labels = {
        "yield_1y": "1-Year Yield",
        "yield_3y": "3-Year Yield",
        "yield_5y": "5-Year Yield",
        "monthly_yield": "Monthly Yield",
        "sharpe": "Sharpe Ratio",
        "mgmt_fee": "Management Fee (lowest)",
        "net_assets": "Net Assets (largest)",
    }
    title = f"Top {n} by {labels.get(field, field)}"
    reverse = field != "mgmt_fee"
    result = top_n(rows, field, n, reverse=reverse)
    print_table(result, title, field)


def main():
    filepath = ensure_data()
    rows = load_csv(filepath)
    period = rows[0]["data_period"] if rows else "?"

    print(f"Data period: {period} | Total funds: {len(rows)}")

    args = sys.argv[1:]

    if not args:
        print("\nUsage: python query.py <command> [options]")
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

    cmd = args[0]
    n = int(args[1]) if len(args) > 1 and args[1].isdigit() else 10

    if cmd == "top1y":
        query_top(rows, "yield_1y", n)
    elif cmd == "top3y":
        query_top(rows, "yield_3y", n)
    elif cmd == "top5y":
        query_top(rows, "yield_5y", n)
    elif cmd == "topmonth":
        query_top(rows, "monthly_yield", n)
    elif cmd == "sharpe":
        query_top(rows, "sharpe", n)
    elif cmd == "cheapest":
        query_top(rows, "mgmt_fee", n)
    elif cmd == "biggest":
        query_top(rows, "net_assets", n)
    elif cmd == "search":
        term = " ".join(args[1:])
        matches = [r for r in rows if term in r["fund_name"] or term in r.get("company", "")]
        if not matches:
            print(f'\nNo funds matching "{term}"')
        else:
            matches.sort(key=lambda r: pct(r["yield_3y"]), reverse=True)
            print_table(matches, f'Search: "{term}" ({len(matches)} results)', "yield_3y")
    elif cmd == "company":
        term = " ".join(args[1:])
        matches = [r for r in rows if term in r.get("company", "")]
        if not matches:
            print(f'\nNo company matching "{term}"')
        else:
            matches.sort(key=lambda r: pct(r["yield_3y"]), reverse=True)
            print_table(matches, f'Company: "{term}" ({len(matches)} funds)', "yield_3y")
    elif cmd == "all":
        sorted_rows = sorted(rows, key=lambda r: pct(r["yield_5y"]), reverse=True)
        print_table(sorted_rows, f"All {len(sorted_rows)} funds by 5Y yield", "yield_5y")
    else:
        print(f"Unknown command: {cmd}")


if __name__ == "__main__":
    main()
