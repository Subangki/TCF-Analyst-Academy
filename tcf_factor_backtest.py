#!/usr/bin/env python3
"""
TCF FACTOR SCREEN BACKTEST  -  empirical appendix to the TCF Analyst Academy (ADM 4357 final project)
=====================================================================================================
Question: would simple academic factor screens (value, size, profitability, investment, 12-2 momentum,
low volatility, and a combined multi-factor rank), applied ONLY with information available on the decision
date, have helped the Telfer Capital Fund pick Canadian stocks - after trading costs and with a fossil-fuel exclusion?

The script uses exactly the same data and code as the game (TCF_Time_machine.py), so every number in the
report can be reproduced and checked inside the game's Factor Lab and Stock Detective.

HOW TO REPRODUCE
  1. Put this file next to TCF_Time_machine.py.
  2. Run the game once (python3 TCF_Time_machine.py) so it downloads Yahoo Finance data into
     tcf_yahoo_cache.json.  (Without the file the script falls back to the game's built-in data and says so.)
  3. python3 tcf_factor_backtest.py
     -> writes tables (CSV) and figures (PNG) to analysis_output/ and prints a summary.

DATA
  Prices, total returns (dividends reinvested), splits, S&P/TSX Composite (^GSPTSE): Yahoo Finance via yfinance,
  frozen in tcf_yahoo_cache.json.  12-2 momentum and trailing 1-year volatility are computed from those prices up
  to the decision date.  Fundamentals (market cap, P/B, operating profitability, asset growth) are approximate
  values from the last annual report published before each decision date, built into the game.

METHOD (base case)
  Decision dates: eight periods in different regimes - 30-Jun-2008, 30-Jun-2011, 30-Jun-2014, 31-Dec-2015,
  31-Dec-2017, 31-Dec-2019, 31-Dec-2021, 31-Dec-2022.  Plus a price-only test at every 31 December, 2007-2024.
  Universe: the large Canadian companies with point-in-time fundamentals in each period.
  Formation: rank the universe on one factor (or the average percentile rank of all six for COMBINED);
             buy the top 5 in equal weights.
  Holding period: 12 months.  Rebalancing: back to equal weights every quarter (base case) or buy-and-hold.
  Costs: 10 bp per dollar traded (initial purchase and every rebalance).
  Benchmarks: S&P/TSX Composite and an equal-weighted portfolio of the whole universe (the simple alternative).
  Metrics: 12-month return, volatility, Sharpe ratio (vs the BoC overnight rate on the decision date),
           maximum drawdown, active return vs S&P/TSX, turnover, costs, and the rank information coefficient (IC).
"""
import csv
import importlib.util
import math
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "analysis_output")


def load_game():
    """Import the game file as a module (same data, same factor code)."""
    for name in ("TCF_Time_machine.py", "tcf_time_machine.py"):
        path = os.path.join(HERE, name)
        if os.path.exists(path):
            spec = importlib.util.spec_from_file_location("tcf_game", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    sys.exit("Put this script in the same folder as TCF_Time_machine.py")


T = load_game()
T.yahoo_bootstrap([] if os.path.exists(T.YAHOO_CACHE) else ["--no-yahoo"])   # never downloads from here
SCENARIOS = [T.Scenario(raw) for raw in T.RAW_SCENARIOS]
SCENARIOS.sort(key=lambda s: T.SCN_T0[s.raw["id"]])
ORDER = [s.raw["id"] for s in SCENARIOS]
LABEL = {"gfc": "2008-09 Financial crisis", "euro2011": "2011-12 Euro crisis", "oil2014": "2014-15 Oil collapse",
         "oil2016": "2016 Commodity rebound", "selloff2018": "2018 Rate hikes & Q4 sell-off", "covid": "2020 COVID crash",
         "hikes2022": "2022 Inflation & hikes", "rates2023": "2023 Banking scare & AI rally"}
NP = len(SCENARIOS)
STRATS = T.FACTOR_KEYS + ["COMBINED"]
ALL = STRATS + ["EQUAL-WEIGHT UNIVERSE", "S&P/TSX"]


def universe(scn, ex_energy=False, full=False):
    """core = companies with point-in-time fundamentals; full = every company in the period (price factors only)."""
    u = [st for st in scn.stocks if st.core or full]
    return [st for st in u if st.sector != "Energy"] if ex_energy else u


def picks(scn, strat, n, ex_energy=False, full=False):
    u = universe(scn, ex_energy, full)
    if strat == "COMBINED":
        return T.factor_picks(u, n)["COMBINED"]
    if strat == "EQUAL-WEIGHT UNIVERSE":
        return u
    _, _, key, high, _, _ = T.FACTORS[T.FACTOR_KEYS.index(strat)]
    return T.factor_rank(u, key, high)[:n]


def run(scn, strat, n=5, rebalance=True, cost=0.001, ex_energy=False, full=False):
    if strat == "S&P/TSX":
        return T.tsx_stats(scn), []
    old = T.TCF["TXN_COST"]
    T.TCF["TXN_COST"] = cost
    try:
        p = picks(scn, strat, n, ex_energy, full)
        return T.port_stats(p, [1] * len(p), scn, rebalance), p
    finally:
        T.TCF["TXN_COST"] = old


def one_year_return(st):
    return st.path[-1] / st.path[0] - 1 if not st.rets_m else math.prod(1 + r for r in st.rets_m) - 1


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):                     # average ranks for ties
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(a, b):
    ra, rb = ranks(a), ranks(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = math.sqrt(sum((x - ma) ** 2 for x in ra))
    vb = math.sqrt(sum((y - mb) ** 2 for y in rb))
    return cov / (va * vb) if va and vb else float("nan")


def ic(scn, strat):
    """Rank IC: correlation between the factor score known at the decision date and the next 12-month return."""
    u = universe(scn)
    if strat == "COMBINED":
        pct = {st: [] for st in u}
        for name, _, key, high, _, _ in T.FACTORS:
            ranked = T.factor_rank(u, key, high)
            for i, st in enumerate(ranked):
                pct[st].append(1 - i / max(1, len(ranked) - 1))
        pool = [st for st in u if pct[st]]
        score = [sum(pct[st]) / len(pct[st]) for st in pool]
    else:
        _, _, key, high, _, _ = T.FACTORS[T.FACTOR_KEYS.index(strat)]
        pool = [st for st in u if T.fval(st, key) is not None]
        score = [T.fval(st, key) * (1 if high else -1) for st in pool]
    return spearman(score, [one_year_return(st) for st in pool]), len(pool)


def write_csv(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def pct(x):
    return round(100 * x, 2)


def main():
    os.makedirs(OUT, exist_ok=True)
    print("Data:", T.DATA_SOURCE)
    for scn in SCENARIOS:
        u = universe(scn)
        print("  {:<26} decision date {:<18} universe {} stocks, returns {}".format(
            LABEL[scn.raw["id"]], scn.raw["reveal_date"], len(u), "monthly" if run(scn, "VALUE")[0]["freq"] == "monthly" else "quarterly"))

    # ---- 1. base case: every strategy in every period
    base, rows = {}, []
    for scn in SCENARIOS:
        for s in ALL:
            m, p = run(scn, s)
            base[(scn.raw["id"], s)] = m
            rows.append([LABEL[scn.raw["id"]], s, pct(m["ret"]), pct(m["active"]), pct(m["vol"]), round(m["sharpe"], 2),
                         pct(m["mdd"]), pct(m["turnover"]), pct(m["cost"]), "; ".join(st.ticker for st in p if s != "EQUAL-WEIGHT UNIVERSE")])
    write_csv("table1_base_case.csv", ["Period", "Strategy", "Return %", "Active vs TSX pp", "Volatility %", "Sharpe",
                                       "Max drawdown %", "Turnover %", "Costs %", "Holdings"], rows)

    # ---- 2. summary across the four periods
    summ = []
    for s in ALL:
        ms = [base[(scn.raw["id"], s)] for scn in SCENARIOS]
        summ.append([s, pct(sum(m["ret"] for m in ms) / NP), pct(sum(m["active"] for m in ms) / NP),
                     sum(1 for m in ms if m["active"] > 0) if s != "S&P/TSX" else "-",
                     round(sum(m["sharpe"] for m in ms) / NP, 2), pct(min(m["mdd"] for m in ms)),
                     pct(sum(m["turnover"] for m in ms) / NP), pct(sum(m["cost"] for m in ms) / NP)])
    write_csv("table2_summary.csv", ["Strategy", "Avg return %", "Avg active pp", "Periods beating TSX (of {})".format(NP), "Avg Sharpe",
                                     "Worst drawdown %", "Avg turnover %", "Avg costs %"], summ)

    # ---- 3. rank information coefficients
    icrows = []
    for s in STRATS:
        vals = [ic(scn, s) for scn in SCENARIOS]
        icrows.append([s] + [round(v, 2) for v, _ in vals] + [round(sum(v for v, _ in vals) / NP, 2)])
    write_csv("table3_rank_ic.csv", ["Strategy"] + [LABEL[i] for i in ORDER] + ["Average"], icrows)

    # ---- 4. sensitivity: portfolio size, rebalancing, trading costs
    sens = []
    for n in (3, 5, 8):
        for reb in (False, True):
            for c in (0.001, 0.0025, 0.005):
                for s in ["COMBINED", "MOMENTUM", "LOW VOL", "PROFITABILITY", "VALUE"]:
                    ms = [run(scn, s, n, reb, c)[0] for scn in SCENARIOS]
                    sens.append([s, n, "quarterly" if reb else "buy & hold", c * 1e4,
                                 pct(sum(m["active"] for m in ms) / NP), round(sum(m["sharpe"] for m in ms) / NP, 2),
                                 pct(sum(m["turnover"] for m in ms) / NP), pct(sum(m["cost"] for m in ms) / NP)])
    write_csv("table4_sensitivity.csv", ["Strategy", "Stocks", "Rebalancing", "Cost bp", "Avg active pp", "Avg Sharpe",
                                         "Avg turnover %", "Avg costs %"], sens)

    # ---- 5. Fossil-fuel exclusion variant: no Energy producers (Energy weight 0%)
    ex_rows = []
    for s in STRATS:
        a = [base[(scn.raw["id"], s)] for scn in SCENARIOS]
        b = [run(scn, s, ex_energy=True)[0] for scn in SCENARIOS]
        ex_rows.append([s, pct(sum(m["active"] for m in a) / NP), pct(sum(m["active"] for m in b) / NP),
                    round(sum(m["sharpe"] for m in a) / NP, 2), round(sum(m["sharpe"] for m in b) / NP, 2)])
    write_csv("table5_ex_energy.csv", ["Strategy", "Avg active pp (all sectors)", "Avg active pp (no Energy)",
                                           "Avg Sharpe (all)", "Avg Sharpe (no Energy)"], ex_rows)

    # ---- 6. ex-ante vs realised volatility (is trailing volatility a usable risk forecast?)
    vrows = []
    for scn in SCENARIOS:
        for s in STRATS:
            m = base[(scn.raw["id"], s)]
            vrows.append([LABEL[scn.raw["id"]], s, pct(m["exante"]), pct(m["vol"])])
    write_csv("table6_exante_vs_realised_vol.csv", ["Period", "Strategy", "Ex-ante vol %", "Realised vol %"], vrows)

    # ---- 7. robustness: price-based factors on the FULL universe (all companies in each period, not only the 15-16
    #         with fundamentals), with portfolios of 5 and 10 stocks
    frows = []
    for s in ["MOMENTUM", "LOW VOL", "EQUAL-WEIGHT UNIVERSE"]:
        for n in ((5, 10) if s != "EQUAL-WEIGHT UNIVERSE" else (0,)):
            ms = [run(scn, s, n, full=True)[0] for scn in SCENARIOS]
            frows.append([s, n or "all", ] + [pct(m["active"]) for m in ms] + [pct(sum(m["active"] for m in ms) / NP),
                                                round(sum(m["sharpe"] for m in ms) / NP, 2)])
    write_csv("table7_full_universe.csv", ["Strategy", "Stocks"] + [LABEL[i] + " active pp" for i in ORDER] + ["Avg active pp", "Avg Sharpe"], frows)
    print("  full universe sizes:", [len(universe(scn, full=True)) for scn in SCENARIOS])

    # ---- 8. every year since 2008: price-only screens on ~75 large Canadian stocks (formed each 31 December)
    years = T.yearly_years()
    yrows, ysum = [], []
    if years:
        for y in years:
            r = {k: T.yearly_run(y, k, 5, True) for k in T.YEARLY_STRATS}
            yrows.append([y, pct(r["EQUAL WEIGHT"]["tsx"])] + [pct(r[k]["ret"]) for k in T.YEARLY_STRATS] +
                         [pct(r[k]["active"]) for k in T.YEARLY_STRATS] + [r["EQUAL WEIGHT"]["n"]] +
                         ["; ".join(x.replace(".TO", "") for x in r[k]["picks"]) for k in ("MOMENTUM", "LOW VOL")])
        write_csv("table8_yearly.csv", ["Holding year", "S&P/TSX %"] + [k.title() + " %" for k in T.YEARLY_STRATS] +
                  [k.title() + " active pp" for k in T.YEARLY_STRATS] + ["Universe", "Momentum picks", "Low-vol picks"], yrows)
        for k in T.YEARLY_STRATS:
            for n in ((5, 10, 20) if k != "EQUAL WEIGHT" else (0,)):
                for reb in (True, False):
                    for exe in (False, True):
                        rs = [T.yearly_run(y, k, n, reb, ex_energy=exe) for y in years]
                        act = [r["active"] for r in rs]
                        m, sd = sum(act) / len(act), T.stdev(act)
                        tstat = m / (sd / math.sqrt(len(act))) if sd > 0 else 0
                        ysum.append([k, n or "all", "quarterly" if reb else "buy & hold", "no Energy" if exe else "all", len(act),
                                     pct(m), round(pct(sd), 2), round(tstat, 2), sum(1 for a in act if a > 0),
                                     round(sum(r["sharpe"] for r in rs) / len(rs), 2), pct(min(r["mdd"] for r in rs)),
                                     pct(sum(r["turnover"] for r in rs) / len(rs))])
        write_csv("table9_yearly_summary.csv", ["Strategy", "Stocks", "Rebalancing", "Sectors", "Years", "Avg active pp",
                                                "Std dev pp", "t-stat", "Years beating TSX", "Avg Sharpe", "Worst drawdown %",
                                                "Avg turnover %"], ysum)
        print("  every-year test: {} years ({}-{}), {} stocks".format(len(years), years[0], years[-1], len(T.YEARLY.get("stocks", {}))))

    figures(base, icrows, sens, vrows, yrows)
    print("\nSUMMARY (base case: top 5, equal weight, quarterly rebalance, 10 bp costs)")
    print("{:<24}{:>10}{:>10}{:>8}{:>9}{:>10}".format("Strategy", "Avg ret", "Active", "Beat", "Sharpe", "Turnover"))
    for r in summ:
        print("{:<24}{:>9.1f}%{:>9.1f}pp{:>6}{:>9.2f}{:>9.0f}%".format(r[0], r[1], r[2], str(r[3]), r[4], r[6]))
    if ysum:
        print("\nEVERY YEAR (price-only, quarterly rebalance, all sectors)")
        for r in ysum:
            if r[2] == "quarterly" and r[3] == "all":
                print("  {:<13}{:>4} stocks  avg {:+6.1f} pp  t={:5.2f}  beat {}/{}".format(r[0], str(r[1]), r[5], r[7], r[8], r[4]))
    print("\nRank IC by period:")
    for r in icrows:
        print("  {:<16}".format(r[0]) + "".join("{:>8.2f}".format(v) for v in r[1:]))
    print("\nTables and figures written to", OUT)


def figures(base, icrows, sens, vrows, yrows=None):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed - tables only (pip install matplotlib for the figures)")
        return
    ink, accent, grey = "#2b1d3f", "#8e3fb4", "#b9adc9"
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#888", "axes.titleweight": "bold", "axes.titlesize": 11})

    # Fig 1: average active return by strategy
    strat = STRATS + ["EQUAL-WEIGHT UNIVERSE"]
    act = [100 * sum(base[(s.raw["id"], k)]["active"] for s in SCENARIOS) / NP for k in strat]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ax.barh(strat[::-1], act[::-1], color=[accent if v > 0 else grey for v in act[::-1]])
    ax.axvline(0, color=ink, lw=0.8)
    for i, v in enumerate(act[::-1]):
        ax.text(v + 0.4 if v >= 0 else v + 0.4, i, "{:+.1f}".format(v), va="center", ha="left", fontsize=9,
                color=ink if v >= 0 else "white")
    ax.set_xlabel("Average 12-month return minus S&P/TSX, percentage points (4 periods)")
    ax.set_title("Average active return after costs - top 5, quarterly rebalance")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig1_active_return.png"), dpi=200)
    plt.close(fig)

    # Fig 2: Sharpe heatmap strategy x period
    data = [[base[(s.raw["id"], k)]["sharpe"] for s in SCENARIOS] for k in STRATS + ["EQUAL-WEIGHT UNIVERSE", "S&P/TSX"]]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    im = ax.imshow(data, cmap="PuOr", vmin=-3, vmax=3, aspect="auto")
    ax.set_xticks(range(NP), [LABEL[i].replace(" ", "\n", 1) for i in ORDER], fontsize=7)
    ax.set_yticks(range(len(data)), STRATS + ["EQUAL-WEIGHT UNIV.", "S&P/TSX"], fontsize=8)
    for i, row in enumerate(data):
        for j, v in enumerate(row):
            ax.text(j, i, "{:.2f}".format(v), ha="center", va="center", fontsize=8, color="white" if abs(v) > 1.8 else ink)
    ax.set_title("Sharpe ratio by strategy and period (no factor wins every regime)")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig2_sharpe_heatmap.png"), dpi=200)
    plt.close(fig)

    # Fig 3: rank IC per factor and period (heatmap)
    fig, ax = plt.subplots(figsize=(9, 3.8))
    vals = [r[1:1 + NP] for r in icrows]
    im = ax.imshow(vals, cmap="PuOr", vmin=-0.8, vmax=0.8, aspect="auto")
    ax.set_xticks(range(NP), [LABEL[i].replace(" ", "\n", 1) for i in ORDER], fontsize=7)
    ax.set_yticks(range(len(icrows)), [r[0] for r in icrows], fontsize=8)
    for i, row in enumerate(vals):
        for j, v in enumerate(row):
            ax.text(j, i, "{:.2f}".format(v), ha="center", va="center", fontsize=8, color="white" if abs(v) > 0.5 else ink)
    ax.set_title("Rank IC: does the factor score order next year's returns? (|IC| > 0.5 stands out from noise)")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig3_rank_ic.png"), dpi=200)
    plt.close(fig)

    # Fig 4: cost sensitivity for the combined screen
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    for n, mk in ((3, "o"), (5, "s"), (8, "^")):
        for reb, ls in (("buy & hold", "--"), ("quarterly", "-")):
            pts = [(r[3], r[4]) for r in sens if r[0] == "COMBINED" and r[1] == n and r[2] == reb]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], ls, marker=mk, color=accent if reb == "quarterly" else grey,
                    label="{} stocks, {}".format(n, reb))
    ax.set_xlabel("Trading cost, basis points per dollar traded")
    ax.set_ylabel("Avg active return, pp")
    ax.set_title("Combined screen: size, rebalancing and cost sensitivity")
    ax.legend(fontsize=7, ncol=3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig4_sensitivity.png"), dpi=200)
    plt.close(fig)

    # Fig 5: ex-ante vs realised volatility
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    palette = ["#2b1240", "#4b2a7a", "#6c3fa8", "#8e3fb4", "#b45fc9", "#d17cc4", "#e2a3d8", "#9a8fb0"]
    cols = {LABEL[i]: c for i, c in zip(ORDER, palette)}
    for per in cols:
        pts = [(r[2], r[3]) for r in vrows if r[0] == per and r[2] is not None]
        ax.scatter([p[0] for p in pts], [p[1] for p in pts], color=cols[per], label=per, s=24)
    lim = max(max(r[2] or 0, r[3]) for r in vrows) * 1.08
    ax.plot([0, lim], [0, lim], color=grey, lw=1)
    ax.set_xlim(0, lim)
    ax.set_ylim(0, lim)
    ax.set_xlabel("Ex-ante volatility at decision date, %")
    ax.set_ylabel("Realised volatility next year, %")
    ax.set_title("Risk forecast vs outcome (each dot = one screen)")
    ax.legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig5_exante_vs_realised.png"), dpi=200)
    plt.close(fig)

    # Fig 6: every-year active return of the price-only screens
    if yrows:
        fig, ax = plt.subplots(figsize=(9, 3.6))
        yrs = [r[0] for r in yrows]
        wbar = 0.38
        for j, (lab, idx, col) in enumerate((("Momentum (top 5)", 5, accent), ("Low volatility (top 5)", 6, grey))):
            ax.bar([i + (j - 0.5) * wbar for i in range(len(yrs))], [r[idx] for r in yrows], wbar, label=lab, color=col)
        ax.axhline(0, color=ink, lw=0.8)
        ax.set_xticks(range(len(yrs)), [str(y) for y in yrs], fontsize=7)
        ax.set_ylabel("Return minus S&P/TSX, pp")
        ax.set_title("Every year since {}: price-only screens vs the S&P/TSX".format(yrs[0]))
        ax.legend(fontsize=8, frameon=False)
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "fig6_yearly_active.png"), dpi=200)
        plt.close(fig)


if __name__ == "__main__":
    main()
