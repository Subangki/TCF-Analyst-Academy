# TCF Analyst Academy

A training game for new analysts at the Telfer Capital Fund (ADM 4357 final project). It has 12 mini-games
in three tracks (stock selection, portfolio management and risk), built on a factor-screen backtest of Canadian stocks: eight full market periods (2008-2023) plus a price-only test of every year since 2008.

This is the public version. Two games built on the fund's confidential Investment Policy Statement are not included, and
Risk Manager uses a made-up sample policy (10% stock cap, 25% sector cap, 2-8% cash, 20-40% USD, at least 6 sectors).

**Play in your browser:** open this repository's GitHub Pages address (Settings → Pages). Nothing to install.
The first visit takes 10–30 seconds to load. Click the game before typing.

## What is in this repository

| Path | What it is |
| --- | --- |
| `index.html`, `TCF_Time_machine.py.txt`, `pyodide/` | The website: the Python game running in the browser (Pyodide + pygame-ce) |
| `tcf_yahoo_cache.json` | Frozen Yahoo Finance data (prices, total returns, splits, S&P/TSX), downloaded 4 December 2026 |
| `desktop/TCF_Time_machine.py` | The same game for a computer: `python3 TCF_Time_machine.py` |
| `analysis/` | Factor backtest notebook and script that produce the report's tables and figures |

## Data

Prices, total returns, dividends, splits and the S&P/TSX come from a frozen Yahoo Finance snapshot taken on
4 December 2026. Fundamentals (market cap, P/B, operating profitability, asset growth) are approximate values
from annual reports, entered by hand. Delisted companies use approximate built-in returns.

## Run it yourself

- Website locally: in this folder run `python3 -m http.server 8000`, then open http://localhost:8000
- Desktop: `cd desktop && python3 TCF_Time_machine.py` (add `--refresh-data` to download fresh Yahoo data)
- Analysis: copy `analysis/*` next to `desktop/TCF_Time_machine.py`, `pip install pandas matplotlib`, run `python3 tcf_factor_backtest.py`

Group: Abigail, Doga, Prionty, Subangki Velmahiban.

## Font

The game uses Atkinson Hyperlegible (Braille Institute), embedded in the code and used under the SIL Open Font License 1.1 - see `fonts/OFL-AtkinsonHyperlegible.txt`.
