# SPY overnight and intraday returns

## Findings

From SPY's first close on January 29, 1993 through December 4, 2026, overnight returns accounted for **94.68% of cumulative log price gains**. Intraday SPY gained **16.12% cumulatively** in the main calculation and **12.13%** with the workbook's closing prices. The data support the broad overnight claim. Neither calculation reproduces the exact 9–10% figure.

| Exposure | Cumulative price return | Annualized price return | Cumulative with distributions |
|---|---:|---:|---:|
| Close to next open | +1,327.06% | +8.17% | +2,504.20% |
| Open to close | +16.12% | +0.44% | +16.12% |
| Buy and hold | +1,557.08% | +8.65% | +2,923.96% |

| Period | Overnight price return | Intraday price return |
|---|---:|---:|
| 1993–1999 | +247.18% | −3.72% |
| 2000–2009 | +28.69% | −41.04% |
| 2010–2019 | +86.62% | +54.76% |
| 2020–December 4, 2026 | +71.15% | +32.17% |

Since 2010, SPY gained **219.40% overnight** and **104.55% intraday**. Overnight accounted for **61.87%** of the post-2009 log price gain. Across the full sample, one-calendar-day gaps contributed **77.44%** of overnight log gains, and overnight beat intraday in **80.42%** of rolling 1,260-session windows. Those windows overlap.

## Method

The sample contains 8,521 completed sessions and 8,520 paired return intervals. Each pair starts at the previous close. Overnight gross return is today's open divided by the previous close. Intraday gross return is today's close divided by today's open. Their product equals the close-to-close gross return. The script compounds log returns and calculates the overnight share as overnight log return divided by buy-and-hold log return.

The distribution-inclusive series credits cash to the overnight position on the ex-dividend date and assumes reinvestment at the open. Cash earns zero while out of SPY. Returns exclude trading costs, spreads, slippage, and taxes. The study concerns SPY, with broader-market comparisons left for future work.

The workbook supplies closes and volume. Its December 7 row has no closing price and is excluded. The primary calculation pairs opens and closes from [Yahoo Finance](https://query1.finance.yahoo.com/v8/finance/chart/SPY?period1=728000000&period2=1796601600&interval=1d&events=div%2Csplits). All completed dates match the workbook. Thirty closes differ by more than one cent, with a maximum absolute difference of $4.375. The optional sensitivity check pairs the workbook closes with Yahoo opens and gives an overnight log share of 95.92%. The original workbook and downloaded market data are local inputs.

## Reproduce

Requires Python 3.10 or later.

    python -m pip install -r requirements.txt
    python analyze.py

The script downloads the historical sample through December 4, 2026. Use a saved chart response for an offline run, or pass the original workbook to reproduce the close-price sensitivity check.

    python analyze.py --prices-json spy-events.json
    python analyze.py --workbook TheTruthaboutOvernights_data1.xlsx
