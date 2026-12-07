"""Attribute SPY returns to the regular session and the close-to-open interval."""
import argparse
import json
import math
import urllib.request
from pathlib import Path

import pandas as pd

SOURCE = (
    "https://query1.finance.yahoo.com/v8/finance/chart/SPY"
    "?period1=728000000&period2=1796601600&interval=1d&events=div%2Csplits"
)


def session_dates(timestamps):
    return (
        pd.to_datetime(timestamps, unit="s", utc=True)
        .tz_convert("America/New_York")
        .tz_localize(None)
        .normalize()
    )


def read_prices(payload):
    result = payload["chart"]["result"][0]
    prices = pd.DataFrame(
        result["indicators"]["quote"][0], index=session_dates(result["timestamp"])
    )[["open", "close"]].sort_index()
    if not prices.index.is_unique or prices.isna().any().any() or (prices <= 0).any().any():
        raise ValueError("Expected one positive open and close per completed session.")
    events = result.get("events", {})
    if events.get("splits"):
        raise ValueError("This study expects a sample without splits.")
    dividends = events.get("dividends", {}).values()
    cash = pd.Series(
        [event["amount"] for event in dividends],
        index=session_dates([event["date"] for event in dividends]),
        dtype=float,
    ).groupby(level=0).sum()
    if not cash.index.isin(prices.index).all():
        raise ValueError("A distribution date has no matching trading session.")
    prices["distribution"] = cash.reindex(prices.index, fill_value=0)
    return prices


def calculate(prices):
    prior_close = prices.close.shift()
    overnight = (prices.open / prior_close).map(math.log, na_action="ignore")
    intraday = (prices.close / prices.open).map(math.log)
    buy_hold = (prices.close / prior_close).map(math.log, na_action="ignore")
    overnight_total = ((prices.open + prices.distribution) / prior_close).map(
        math.log, na_action="ignore"
    )
    returns = pd.DataFrame({
        "overnight": overnight,
        "intraday": intraday,
        "buy_hold": buy_hold,
        "overnight_total": overnight_total,
        "buy_hold_total": overnight_total + intraday,
    }).iloc[1:]
    if (returns.overnight + returns.intraday - returns.buy_hold).abs().max() > 1e-12:
        raise ValueError("Close-to-close returns did not reconcile.")
    return returns


def report(prices, returns):
    print(f"{prices.index[0].date()} through {prices.index[-1].date()}")
    print(f"{len(prices):,} completed sessions, {len(returns):,} return intervals")
    years = (prices.index[-1] - prices.index[0]).days / 365.2425
    totals = returns.sum()
    summary = pd.DataFrame({
        "cumulative": totals.map(math.expm1),
        "annualized": (totals / years).map(math.expm1),
    })
    print(summary.to_string(float_format=lambda value: f"{value:.2%}"))
    print(f"Overnight share of log price gains: {totals.overnight / totals.buy_hold:.2%}")

    print("\nPrice returns by period")
    for label, span in [
        ("1993–1999", returns.loc[:"1999"]),
        ("2000–2009", returns.loc["2000":"2009"]),
        ("2010–2019", returns.loc["2010":"2019"]),
        ("2020–2026", returns.loc["2020":]),
        ("Since 2010", returns.loc["2010":]),
    ]:
        sums = span.sum()
        print(f"{label}: overnight {math.expm1(sums.overnight):+.2%}, "
              f"intraday {math.expm1(sums.intraday):+.2%}, "
              f"overnight log share {sums.overnight / sums.buy_hold:.2%}")

    gaps = prices.index.to_series().diff().dt.days.reindex(returns.index)
    ordinary_share = returns.loc[gaps.eq(1), "overnight"].sum() / totals.overnight
    rolling = (returns.overnight - returns.intraday).rolling(1260).sum().dropna()
    print(f"One-calendar-day share of overnight log gains: {ordinary_share:.2%}")
    print(f"Overnight leads in {rolling.gt(0).mean():.2%} of rolling 1,260-session windows")

    year = returns.index[-1].year
    year_returns = returns.loc[str(year), ["overnight", "intraday", "buy_hold"]]
    year_summary = pd.DataFrame({
        "compounded": year_returns.sum().map(math.expm1),
        "sum of daily simple returns": year_returns.apply(lambda column: column.map(math.expm1)).sum(),
    })
    print(f"\n{year} price returns through {year_returns.index[-1].date()}")
    print(year_summary.to_string(float_format=lambda value: f"{value:+.4%}"))


def compare_workbook(prices, workbook):
    closes = pd.read_excel(workbook, usecols=["Date", "Last Price"]).set_index("Date")
    closes = closes["Last Price"].dropna().sort_index()
    if not closes.index.equals(prices.index):
        raise ValueError("Workbook and public price feed must cover the same completed sessions.")
    differences = (closes - prices.close).abs()
    mixed = calculate(prices.assign(close=closes))
    print("\nWorkbook sensitivity check")
    print(f"Paired dates: {len(closes):,}")
    print(f"Closes differing by more than one cent: {differences.gt(0.010001).sum():,}")
    print(f"Largest absolute close difference: ${differences.max():.3f}")
    print(f"Overnight: {math.expm1(mixed.overnight.sum()):+.2%}")
    print(f"Intraday: {math.expm1(mixed.intraday.sum()):+.2%}")
    print(f"Overnight log share: {mixed.overnight.sum() / mixed.buy_hold.sum():.2%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prices-json", type=Path, help="Use a saved Yahoo chart response.")
    parser.add_argument("--workbook", type=Path, help="Optionally compare the original close series.")
    args = parser.parse_args()
    if args.prices_json:
        payload = json.loads(args.prices_json.read_text(encoding="utf-8"))
    else:
        request = urllib.request.Request(SOURCE, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.load(response)
    prices = read_prices(payload)
    report(prices, calculate(prices))
    if args.workbook:
        compare_workbook(prices, args.workbook)


if __name__ == "__main__":
    main()
