#!/usr/bin/env python3
"""
=====================================================================
  TCF ANALYST ACADEMY  -  Telfer Capital Fund analyst training
  ADM 4357 Final Project  |  Abigail, Doga, Prionty, Subangki
=====================================================================
Fourteen mini-games in three tracks plus a career corner. Each has ONE distinct learning objective.

STOCK SELECTION
  STOCK DETECTIVE     - pick 3 anonymous stocks from their numbers; race seven factor screens.
  FACTOR LAB          - Fama-French factors (size, value, profitability, investment) + 12-2
                        momentum + low vol: choose a strategy, backtest it across 4 regimes.
  THESIS LAB          - write a full investment thesis on a real company (Dec 31, 2021).
  MULTIPLE MATCH      - which valuation multiple fits which business (15 rounds).
  RED FLAG DETECTIVE  - spot accounting warning signs in financial statements.
  TERM QUIZ           - sector vocabulary.
PORTFOLIO MANAGEMENT
  TIME MACHINE        - top-down sector rotation from the macro picture at a mystery date.
  PORTFOLIO ARCHITECT - weights at one point in time; what happened next; Brinson attribution.
  PORTFOLIO MANAGER   - "hold or fold" over four quarters, vs buy-and-hold; behaviour coach.
RISK
  RISK DESK           - measure the REAL TCF book: VaR, stress tests, attribution, IPS pitches.
  RISK MANAGER        - repair a broken inherited portfolio with minimal trading.
  IPS CHALLENGE       - apply the TCF Investment Policy Statement (March 2026) under time pressure.
CAREER CORNER: CAREER QUEST, INTERVIEW PREP.
Every game starts with a HOW TO PLAY screen.

RUN:   python3 TCF_Time_machine.py
       Step 1 (automatic, first run only): installs pygame/yfinance if missing and downloads
       prices, dividends, splits and the S&P/TSX from Yahoo Finance into tcf_yahoo_cache.json.
       Step 2: the game opens. Later runs reuse the frozen data (same data for every player).
       Options:  --refresh-data  (download again)   --no-yahoo  (use built-in data only)

DATA SOURCES
  Yahoo Finance (via yfinance): historical prices, total returns (dividends reinvested),
    dividends, stock splits, S&P/TSX Composite (^GSPTSE, price index), trailing 12-2 momentum,
    volatility and beta. Delisted/merged companies (e.g. Nortel, Potash Corp) are not on Yahoo
    and keep built-in approximate data - see tcf_yahoo_log.txt (survivorship bias warning).
  Built-in: macro snapshots (Bank of Canada, Statistics Canada, US Fed/EIA latest releases),
    sector returns, headlines, and point-in-time fundamentals (approximate - verify with
    Capital IQ). yfinance is unofficial and for personal/educational use.

NO LOOK-AHEAD: every screen only shows what investors could know on that date. Macro figures
are the latest RELEASED numbers, prices are as quoted on that date (split-adjusted back to
the quoted price), and news only covers events that had already happened.
Optional: put "PressStart2P-Regular.ttf" next to this file for an
arcade font.  F2 = mute.
"""

import array
import base64
import io
import asyncio
import time
import datetime
import json
import math
import os
import random
import re
import sys

try:
    import pygame
except ImportError:
    if sys.platform == "emscripten":
        raise
    import subprocess
    print("Installing pygame (one time)...")
    for _extra in ([], ["--user"], ["--break-system-packages"]):
        if subprocess.call([sys.executable, "-m", "pip", "install", "-q", "pygame"] + _extra) == 0:
            break
    try:
        import importlib
        importlib.invalidate_caches()
        import pygame
    except ImportError:
        print("This game needs pygame.  Install it with:  python3 -m pip install pygame")
        sys.exit(1)

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = sys.platform == "emscripten"      # running inside a browser (Pyodide)
W, H = 1024, 704
FPS = 60

# ------------------------------------------------------------------
#  TCF INVESTMENT LIMITS  (placeholders - edit to match the real IPS)
# ------------------------------------------------------------------
TCF = dict(
    START_CAPITAL=100_000,
    MIN_POSITIONS=5,          # training portfolio of 5-8 names (scaled down from the IPS's 15-40 securities)
    MAX_POSITIONS=8,
    MIN_POSITION=0.03,
    MAX_POSITION=0.20,
    MAX_SECTOR=0.40,
    MIN_CASH=0.01,            # TCF IPS (Mar 2026): cash between 1% and 10%
    MAX_CASH=0.10,
    ADD_STEP=0.05,
    TXN_COST=0.001,
)

# ------------------------------------------------------------------
#  THEME: purple & magenta arcade
# ------------------------------------------------------------------
BLACK = (22, 8, 34)
PANEL = (40, 14, 60)
BLUE = (176, 80, 236)       # purple frame
BLUE2 = (220, 150, 255)     # light purple
WHITE = (250, 248, 255)
GREY = (196, 166, 210)
DGREY = (96, 64, 112)
YELLOW = (240, 232, 255)    # light lavender highlight (titles)
GOLD = (255, 214, 120)
ORANGE = (204, 60, 150)     # magenta (buttons)
PINK = (238, 110, 184)
CYAN = (206, 172, 255)      # lavender labels
GREEN = (96, 228, 146)
RED = (255, 84, 104)
OUTLINE = (62, 16, 62)
CREAM = (240, 236, 248)

SECTORS = ["Energy", "Materials", "Financials", "Industrials", "Info Tech",
           "Utilities", "Cons. Staples", "Cons. Discr.", "Telecom", "Real Estate"]
SECTOR_CODE = {"Energy": "EN", "Materials": "MT", "Financials": "FN", "Industrials": "IN", "Info Tech": "IT",
               "Utilities": "UT", "Cons. Staples": "CS", "Cons. Discr.": "CD", "Telecom": "TC", "Real Estate": "RE"}
SECTOR_COLOR = {"Energy": (255, 140, 90), "Materials": (240, 190, 110), "Financials": (120, 170, 255),
                "Industrials": (190, 180, 220), "Info Tech": (190, 120, 255), "Utilities": (110, 220, 220),
                "Cons. Staples": (130, 220, 140), "Cons. Discr.": (255, 120, 190), "Telecom": (250, 220, 120),
                "Real Estate": (230, 140, 120)}
SECTOR_PRIMER = {
    "Energy": "Oil & gas producers, oil sands, pipelines. Driven by crude & gas prices, the loonie and capex discipline.",
    "Materials": "Miners (gold, copper, coal), fertilizer, chemicals. Commodity & China sensitive; gold often rallies in a crisis.",
    "Financials": "Banks, insurers, asset managers. Like a steep yield curve and low credit losses; hurt by recessions.",
    "Industrials": "Railways, airlines, engineering. Track GDP and trade volumes; airlines are very fuel & demand sensitive.",
    "Info Tech": "Software & hardware. Long-duration growth stories: very sensitive to interest rates and growth expectations.",
    "Utilities": "Regulated power & gas. Steady dividends; trade like bonds - fall when rates rise, hold up in recessions.",
    "Cons. Staples": "Grocers, pharmacies, convenience stores. Defensive: people buy groceries in any economy.",
    "Cons. Discr.": "Restaurants, retailers, entertainment. Cyclical: depends on jobs, wages and consumer confidence.",
    "Telecom": "Wireless, internet & media carriers. High dividends, high debt, steady cash flow; rate sensitive.",
    "Real Estate": "REITs (office, retail, residential). Income vehicles; hurt by rising rates and falling occupancy.",
}

MACRO_FIELDS = [
    ("rate", "BoC OVERNIGHT RATE", "{:.2f}%", "BoC policy rate. Higher rates help bank margins but hurt REITs, utilities and growth stocks."),
    ("y10", "10-YEAR GOC YIELD", "{:.2f}%", "Ottawa's 10-year borrowing cost - the base discount rate. When it rises, valuations fall."),
    ("cpi", "CPI INFLATION (y/y)", "{:.1f}%", "Price growth. The BoC targets 2%: far above means hikes are likely, far below means cuts."),
    ("oil", "WTI CRUDE OIL", "US${:.0f}", "Crude price. Energy is a big slice of the TSX, and oil also moves the Canadian dollar."),
    ("gas", "NATURAL GAS (Henry Hub)", "US${:.2f}", "Gas price per MMBtu. Drives gas producers, and is the main cost for fertilizer makers."),
    ("gold", "GOLD (per oz)", "US${:,.0f}", "Drives gold miners and streamers. Gold often rises when real rates fall or fear rises."),
    ("copper", "COPPER (per lb)", "US${:.2f}", "A global growth signal ('Dr. Copper') that drives base-metal miners."),
    ("cad", "CAD IN US$", "{:.2f}", "The loonie. A weak CAD helps exporters and hurts importers like discount retailers."),
    ("fed", "US FED FUNDS RATE", "{:.2f}%", "US policy rate (upper bound). Moves the US$, global bond yields and US-heavy companies."),
    ("unemp", "UNEMPLOYMENT", "{:.1f}%", "Share of workers without a job. Rising means weaker spending and more loan losses."),
    ("gdp", "REAL GDP (last qtr, ann.)", "{:+.1f}%", "Last quarter's growth, annualized. Two negative quarters = 'technical recession'."),
    ("tsx12", "TSX - LAST 12 MONTHS", "{:+.0f}%", "TSX return over the past year. Momentum can continue... or signal complacency."),
]
MACRO_LABEL = {k: lbl for k, lbl, _, _ in MACRO_FIELDS}
MACRO_FMT = {k: f for k, _, f, _ in MACRO_FIELDS}

# ------------------------------------------------------------------
#  TIME MACHINE / PORTFOLIO MANAGER SCENARIOS
#  Macro rows = latest data RELEASED as of each date (no look-ahead).
#  stock tuple: (ticker, name, sector, price as quoted on start date,
#                [q1..q4 % price returns], P/E or None, div yield %,
#                beta, 12m momentum %, debt/equity or None, description)
# ------------------------------------------------------------------
RAW_SCENARIOS = [
    {
        "id": "gfc",
        "reveal_date": "June 30, 2008",
        "reveal_title": "THE GLOBAL FINANCIAL CRISIS",
        "reveal_text": "Oil had just peaked near US$140. Over the next year Lehman Brothers failed, credit markets froze, "
                       "the TSX fell over 40% peak-to-trough and the Bank of Canada cut rates to a record-low 0.25%. "
                       "Defensives and gold held up; leverage and commodity cyclicals were crushed - then rebounded hard from March 2009.",
        "quarters": ["Q3 2008", "Q4 2008", "Q1 2009", "Q2 2009"],
        "macro": [
            dict(rate=3.00, y10=3.70, cpi=2.2, oil=140, cad=0.98, unemp=6.1, gdp=-0.3, tsx12=4),
            dict(rate=3.00, y10=3.60, cpi=3.5, oil=100, cad=0.94, unemp=6.1, gdp=0.3),
            dict(rate=1.50, y10=2.70, cpi=2.0, oil=44, cad=0.82, unemp=6.3, gdp=1.3),
            dict(rate=0.50, y10=2.80, cpi=1.4, oil=49, cad=0.79, unemp=7.7, gdp=-3.4),
            dict(rate=0.25, y10=3.40, cpi=0.1, oil=70, cad=0.86, unemp=8.4, gdp=-5.4),
        ],
        "news": [
            ["Oil hits an all-time record high",
             "Canadian dollar trading near parity with the US$",
             "US inflation above 4%; central banks on alert",
             "US home prices falling for a second straight year",
             "A major US investment bank was rescued in an emergency sale"],
            ["A major US investment bank files for bankruptcy",
             "US government takes control of two mortgage giants",
             "Credit markets freeze; interbank lending rates spike",
             "Commodities tumble from summer highs"],
            ["Central banks make coordinated emergency rate cuts",
             "Ottawa launches program to buy insured mortgages",
             "A large Canadian telecom leveraged buyout collapses",
             "Bank of Canada cuts to 1.50%"],
            ["A Canadian telecom-equipment giant files for creditor protection",
             "Bank of Canada cuts to a record-low 0.50%",
             "Stock markets hit multi-year lows, then rally",
             "Federal stimulus budget passes"],
            ["BoC cuts to 0.25% and pledges to hold until mid-2010",
             "Signs of stabilisation in credit markets",
             "Commodity prices rebound on China stimulus",
             "Bank stocks rally sharply off the lows"],
        ],
        "bench_w": {"Financials": 26, "Energy": 30, "Materials": 22, "Industrials": 6, "Info Tech": 4,
                    "Telecom": 4, "Utilities": 2, "Cons. Staples": 2.5, "Cons. Discr.": 4, "Real Estate": 1.5},
        "sector_r": {"Energy": [-30, -25, -2, 15], "Materials": [-33, -20, 10, 18], "Financials": [-5, -25, -12, 35],
                     "Industrials": [-10, -20, -10, 15], "Info Tech": [-25, -30, 20, 5], "Utilities": [-5, -8, -3, 6],
                     "Cons. Staples": [0, -5, -2, 7], "Cons. Discr.": [-8, -20, -8, 15], "Telecom": [2, -10, -5, 5],
                     "Real Estate": [-8, -20, -15, 15]},
        "stocks": [
            ("RIM", "Research In Motion", "Info Tech", 119.0, [-40, -30, 40, 18], 45, 0.0, 1.8, 60, 0.0, "Smartphone & secure mobile email maker"),
            ("NT", "Nortel Networks", "Info Tech", 8.40, [-70, -85, -50, -30], None, 0.0, 2.2, -60, 2.5, "Telecom network equipment maker"),
            ("MFC", "Manulife Financial", "Financials", 36.0, [5, -45, -33, 43], 11, 2.8, 1.1, -10, 0.3, "Life insurer & wealth manager"),
            ("RY", "Royal Bank of Canada", "Financials", 46.0, [9, -28, -2, 30], 11, 4.3, 0.8, -15, None, "Largest Canadian bank"),
            ("TD", "TD Bank", "Financials", 64.0, [-2, -32, 0, 37], 11, 3.8, 0.8, -10, None, "Big-5 bank with large US retail arm"),
            ("POT", "Potash Corp", "Materials", 232.0, [-40, -36, 15, 6], 30, 0.3, 1.5, 120, 0.6, "Fertilizer (potash) producer"),
            ("TCK", "Teck Cominco", "Materials", 48.0, [-35, -80, 17, 150], 7, 2.0, 1.7, 5, 0.2, "Diversified miner: coal, copper, zinc"),
            ("ABX", "Barrick Gold", "Materials", 46.0, [-15, 15, -9, -5], 25, 1.0, 0.6, 40, 0.3, "Gold miner"),
            ("ECA", "EnCana", "Energy", 92.0, [-25, -17, -10, 12], 12, 1.9, 1.0, 45, 0.5, "Natural gas producer"),
            ("SU", "Suncor Energy", "Energy", 59.0, [-25, -45, 15, 25], 14, 0.3, 1.4, 25, 0.4, "Integrated oil sands producer"),
            ("THI", "Tim Hortons", "Cons. Discr.", 29.0, [7, 13, -9, -12], 20, 1.2, 0.6, -10, 0.4, "Coffee & donut restaurant chain"),
            ("BCE", "BCE Inc.", "Telecom", 35.0, [3, -31, 1, -3], 13, 4.2, 0.4, 5, 1.0, "Telecom carrier; pending leveraged buyout"),
            ("FTS", "Fortis", "Utilities", 27.0, [-4, -4, -8, 13], 20, 3.6, 0.3, -5, 1.5, "Regulated electric & gas utility"),
            ("CNR", "CN Rail", "Industrials", 51.0, [0, -12, 0, 11], 15, 1.8, 0.8, 5, 0.5, "Transcontinental freight railway"),
            ("SC", "Shoppers Drug Mart", "Cons. Staples", 55.0, [-2, -11, -10, 16], 19, 1.8, 0.5, 5, 0.4, "Drugstore chain"),
        ],
    },
    {
        "id": "covid",
        "reveal_date": "December 31, 2019",
        "reveal_title": "THE COVID-19 CRASH & RECOVERY",
        "reveal_text": "That same day, health authorities reported an unknown pneumonia cluster in Wuhan. Within 3 months the TSX fell "
                       "over 35% peak-to-trough and the BoC cut to 0.25%. Massive stimulus then fuelled a rally led by e-commerce, "
                       "software and gold, while airlines, theatres, REITs and energy lagged.",
        "quarters": ["Q1 2020", "Q2 2020", "Q3 2020", "Q4 2020"],
        "macro": [
            dict(rate=1.75, y10=1.70, cpi=2.2, oil=61, cad=0.77, unemp=5.9, gdp=1.3, tsx12=19),
            dict(rate=0.25, y10=0.70, cpi=2.2, oil=20, cad=0.71, unemp=5.6, gdp=0.3),
            dict(rate=0.25, y10=0.53, cpi=-0.4, oil=39, cad=0.74, unemp=13.7, gdp=-8.2),
            dict(rate=0.25, y10=0.56, cpi=0.1, oil=40, cad=0.75, unemp=10.2, gdp=-38.7),
            dict(rate=0.25, y10=0.68, cpi=1.0, oil=48, cad=0.79, unemp=8.5, gdp=40.5),
        ],
        "news": [
            ["The US and a major trading partner sign a partial trade deal",
             "Bank of Canada held rates steady all year",
             "TSX ends the year near a record high",
             "Canadian housing market re-accelerating",
             "Seasonal flu cases running higher than usual in parts of Asia"],
            ["A global health emergency is declared",
             "Price war breaks out between major oil producers",
             "BoC slashes rates three times to 0.25%",
             "Provinces close non-essential businesses"],
            ["Federal emergency income benefit launched",
             "BoC begins large-scale bond buying (QE)",
             "Online shopping demand surges; airlines ground most flights",
             "A pending cinema-chain takeover is cancelled by the buyer"],
            ["Gold hits an all-time high",
             "Economies begin phased reopening",
             "Big tech & software stocks hit new highs",
             "Office towers remain mostly empty"],
            ["Medical trial results beat expectations, lifting reopening hopes",
             "Investors rotate into cyclical & 'reopening' stocks",
             "Oil recovers toward US$50",
             "Second wave forces new local lockdowns"],
        ],
        "bench_w": {"Financials": 32, "Energy": 17, "Industrials": 11, "Materials": 11, "Info Tech": 6,
                    "Utilities": 5, "Telecom": 5, "Cons. Discr.": 4, "Cons. Staples": 4, "Real Estate": 3},
        "sector_r": {"Energy": [-38, 15, -14, 17], "Materials": [-15, 30, 5, -3], "Financials": [-23, 8, 2, 14],
                     "Industrials": [-20, 17, 10, 8], "Info Tech": [-12, 60, 15, 4], "Utilities": [-12, 10, 5, 6],
                     "Cons. Staples": [-5, 5, 5, 3], "Cons. Discr.": [-25, 25, 8, 10], "Telecom": [-12, 5, -1, 3],
                     "Real Estate": [-32, 12, 3, 10]},
        "stocks": [
            ("SHOP", "Shopify", "Info Tech", 516.0, [14, 119, 5, 6], None, 0.0, 1.4, 170, 0.0, "E-commerce software platform for merchants"),
            ("LSPD", "Lightspeed POS", "Info Tech", 37.0, [-22, 14, 27, 114], None, 0.0, 1.6, 130, 0.0, "Point-of-sale software; recent IPO"),
            ("AC", "Air Canada", "Industrials", 48.5, [-67, 6, -7, 46], 9, 0.0, 1.5, 90, 2.5, "Airline"),
            ("CNR", "CN Rail", "Industrials", 117.0, [-6, 9, 18, -1], 21, 1.8, 0.8, 20, 0.6, "Transcontinental freight railway"),
            ("SU", "Suncor Energy", "Energy", 42.6, [-48, 5, -30, 31], 13, 4.0, 1.1, -2, 0.4, "Integrated oil sands producer"),
            ("ENB", "Enbridge", "Energy", 51.6, [-21, 0, -5, 5], 18, 6.3, 0.7, 10, 1.2, "Oil & gas pipelines plus gas utility"),
            ("RY", "Royal Bank of Canada", "Financials", 103.0, [-16, 6, 3, 10], 12, 4.0, 0.8, 12, None, "Largest Canadian bank"),
            ("MFC", "Manulife Financial", "Financials", 26.4, [-33, 5, 0, 22], 9, 3.8, 1.3, 25, 0.3, "Life insurer & wealth manager"),
            ("ABX", "Barrick Gold", "Materials", 24.0, [8, 40, 2, -23], 25, 0.5, 0.3, 40, 0.2, "Gold & copper miner"),
            ("NTR", "Nutrien", "Materials", 62.0, [-24, -6, 18, 17], 18, 3.8, 0.9, -5, 0.5, "Fertilizer producer & farm retailer"),
            ("DOL", "Dollarama", "Cons. Discr.", 44.6, [-13, 15, 13, 2], 28, 0.4, 0.6, 25, None, "Discount variety retailer"),
            ("CTC.A", "Canadian Tire", "Cons. Discr.", 140.0, [-45, 55, 13, 25], 13, 3.0, 1.0, 3, 1.2, "Retailer: auto, hardware, sports + credit cards"),
            ("CGX", "Cineplex", "Cons. Discr.", 33.0, [-74, -14, -25, 60], 17, 5.4, 0.8, 30, 0.9, "Movie theatres; agreed takeover at $34/sh pending"),
            ("FTS", "Fortis", "Utilities", 54.0, [0, -4, 4, -4], 21, 3.5, 0.2, 25, 1.3, "Regulated electric & gas utility"),
            ("L", "Loblaw", "Cons. Staples", 67.0, [9, -10, 6, -10], 20, 1.9, 0.3, 12, 0.9, "Grocery & pharmacy retailer"),
            ("REI.UN", "RioCan REIT", "Real Estate", 26.8, [-40, -4, -1, 10], 14, 5.4, 0.8, 8, 0.9, "Shopping-centre REIT"),
        ],
    },
    {
        "id": "hikes2022",
        "reveal_date": "December 31, 2021",
        "reveal_title": "THE 2022 INFLATION SHOCK",
        "reveal_text": "Inflation hit a 40-year high of 8.1%, Russia invaded Ukraine, and the Bank of Canada raised rates from 0.25% "
                       "to 4.25% in under a year - the fastest hiking cycle in its history. Energy soared while long-duration "
                       "tech collapsed, and rate-sensitive REITs and utilities slumped.",
        "quarters": ["Q1 2022", "Q2 2022", "Q3 2022", "Q4 2022"],
        "macro": [
            dict(rate=0.25, y10=1.43, cpi=4.7, oil=75, cad=0.79, unemp=6.0, gdp=5.4, tsx12=22),
            dict(rate=0.50, y10=2.40, cpi=5.7, oil=100, cad=0.80, unemp=5.5, gdp=6.7),
            dict(rate=1.50, y10=3.22, cpi=7.7, oil=106, cad=0.78, unemp=5.1, gdp=3.1),
            dict(rate=3.25, y10=3.17, cpi=7.0, oil=79, cad=0.73, unemp=5.4, gdp=3.3),
            dict(rate=4.25, y10=3.30, cpi=6.8, oil=80, cad=0.74, unemp=5.1, gdp=2.9),
        ],
        "news": [
            ["Inflation at an 18-year high",
             "BoC signals rate hikes are likely next year",
             "A winter wave of illness strains hospitals",
             "High-growth tech stocks well off their highs",
             "Military tensions rising in Eastern Europe"],
            ["War breaks out in Eastern Europe; commodity prices spike",
             "BoC begins hiking rates",
             "High-growth tech sells off hard",
             "Oil tops US$100"],
            ["US Fed hikes 75 bps - its largest move in decades",
             "Crypto market crashes",
             "Recession fears grow",
             "BoC hikes 50 bps twice"],
            ["BoC surprises with a 100 bp hike",
             "US dollar surges; loonie weakens",
             "Canadian home prices falling",
             "Bond yields hit 15-year highs"],
            ["Central banks signal slower pace of hikes",
             "Stocks rally from October lows",
             "Office vacancy rates climb",
             "Energy companies post record profits"],
        ],
        "bench_w": {"Financials": 32, "Energy": 13, "Industrials": 12, "Materials": 12, "Info Tech": 11,
                    "Utilities": 4, "Telecom": 5, "Cons. Discr.": 4, "Cons. Staples": 4, "Real Estate": 3},
        "sector_r": {"Energy": [28, -3, -1, 10], "Materials": [18, -24, -3, 14], "Financials": [-2, -14, -3, 6],
                     "Industrials": [-3, -8, 2, 10], "Info Tech": [-27, -28, -3, 2], "Utilities": [3, -6, -8, 2],
                     "Cons. Staples": [5, -3, 1, 5], "Cons. Discr.": [-8, -14, 3, 5], "Telecom": [5, -5, -8, 2],
                     "Real Estate": [-4, -16, -10, 4]},
        "stocks": [
            ("SHOP", "Shopify", "Info Tech", 1741.0, [-51, -47, -17, 27], 70, 0.0, 1.6, 21, 0.05, "E-commerce software platform for merchants"),
            ("LSPD", "Lightspeed Commerce", "Info Tech", 49.0, [-43, -5, -10, -19], None, 0.0, 2.0, -45, 0.0, "Point-of-sale software for restaurants & retail"),
            ("CSU", "Constellation Software", "Info Tech", 2347.0, [-9, -11, 1, 10], 95, 0.2, 0.8, 46, 0.6, "Serial acquirer of niche software businesses"),
            ("CNQ", "Canadian Natural Resources", "Energy", 53.4, [45, -10, -7, 17], 11, 3.5, 1.4, 80, 0.5, "Oil sands & conventional oil producer"),
            ("CVE", "Cenovus Energy", "Energy", 15.5, [34, 18, -13, 23], 15, 0.7, 2.0, 105, 0.6, "Integrated oil sands & refining"),
            ("TOU", "Tourmaline Oil", "Energy", 40.8, [41, 16, 7, -5], 10, 2.0, 1.3, 140, 0.1, "Natural gas producer"),
            ("RY", "Royal Bank of Canada", "Financials", 134.0, [3, -10, -1, 3], 13, 3.2, 0.8, 36, None, "Largest Canadian bank"),
            ("TD", "TD Bank", "Financials", 97.0, [2, -15, 0, 4], 12, 3.6, 0.8, 34, None, "Big-5 bank with large US retail arm"),
            ("NTR", "Nutrien", "Materials", 95.0, [36, -21, 13, -14], 22, 2.4, 0.9, 56, 0.5, "Fertilizer producer & farm retailer"),
            ("TECK.B", "Teck Resources", "Materials", 36.4, [39, -22, 7, 21], 9, 0.5, 1.4, 53, 0.4, "Miner: steelmaking coal, copper, zinc"),
            ("CP", "Canadian Pacific", "Industrials", 91.0, [13, -13, 2, 10], 30, 0.8, 0.8, 5, 0.6, "Railway; US railway merger pending approval"),
            ("DOL", "Dollarama", "Cons. Discr.", 63.0, [12, 4, 7, 0], 30, 0.3, 0.6, 22, None, "Discount variety retailer"),
            ("L", "Loblaw", "Cons. Staples", 103.6, [10, 2, -6, 10], 20, 1.5, 0.3, 68, 1.0, "Grocery & pharmacy retailer"),
            ("FTS", "Fortis", "Utilities", 61.0, [1, -2, -14, 3], 20, 3.5, 0.2, 17, 1.3, "Regulated electric & gas utility"),
            ("BCE", "BCE Inc.", "Telecom", 65.8, [5, -9, -8, 3], 21, 5.3, 0.3, 21, 1.3, "Telecom carrier: wireless, internet, media"),
            ("AP.UN", "Allied Properties REIT", "Real Estate", 44.0, [5, -24, -26, -1], 14, 3.9, 0.9, 16, 0.6, "Urban office REIT"),
        ],
    },
    {
        "id": "oil2014",
        "reveal_date": "June 30, 2014",
        "reveal_title": "THE 2014-15 OIL PRICE COLLAPSE",
        "reveal_text": "Oil was above US$100. Booming US shale and OPEC's November 2014 decision not to cut output sent crude "
                       "below US$50. Leveraged oil producers slashed dividends, the BoC surprised with a cut, and the loonie fell "
                       "- helping exporters, railways, software and consumer names that did not depend on oil.",
        "quarters": ["Q3 2014", "Q4 2014", "Q1 2015", "Q2 2015"],
        "macro": [
            dict(rate=1.00, y10=2.24, cpi=2.3, oil=105, cad=0.94, unemp=7.0, gdp=1.2, tsx12=25),
            dict(rate=1.00, y10=2.15, cpi=2.1, oil=91, cad=0.89, unemp=7.0, gdp=3.1),
            dict(rate=1.00, y10=1.79, cpi=2.0, oil=53, cad=0.86, unemp=6.6, gdp=2.8),
            dict(rate=0.75, y10=1.36, cpi=1.0, oil=48, cad=0.79, unemp=6.8, gdp=2.4),
            dict(rate=0.75, y10=1.68, cpi=0.9, oil=59, cad=0.80, unemp=6.8, gdp=-0.6),
        ],
        "news": [
            ["Oil above US$100 on Middle East turmoil",
             "US shale oil output booming",
             "US Fed tapering its bond purchases",
             "TSX at a record high",
             "Canadian household debt at record levels"],
            ["Oil slides from summer highs on oversupply",
             "US dollar strengthens broadly",
             "Global growth forecasts trimmed",
             "Railways report record grain & intermodal volumes"],
            ["OPEC declines to cut production",
             "Oil plunges ~40% in the quarter",
             "Energy producers slash capital budgets",
             "Lower gasoline prices boost consumers"],
            ["BoC surprises with a rate cut, citing the oil shock",
             "Several oil producers cut dividends",
             "Weak loonie boosts exporters",
             "Alberta job losses mount"],
            ["Canadian economy contracted in Q1",
             "European sovereign-debt worries rattle markets",
             "Oil rebounds modestly toward US$60",
             "Railway volumes soften"],
        ],
        "bench_w": {"Financials": 34, "Energy": 26, "Materials": 11, "Industrials": 7, "Telecom": 5,
                    "Cons. Discr.": 6, "Cons. Staples": 3, "Utilities": 2, "Info Tech": 3, "Real Estate": 2},
        "sector_r": {"Energy": [-9, -16, -2, -5], "Materials": [-6, -8, 3, -9], "Financials": [2, 1, 1, -1],
                     "Industrials": [4, 4, 4, -3], "Info Tech": [5, 4, 10, -3], "Utilities": [-2, -1, -1, -6],
                     "Cons. Staples": [5, 10, 8, -1], "Cons. Discr.": [5, 6, 6, -2], "Telecom": [3, 2, 5, -3],
                     "Real Estate": [0, 2, 2, -5]},
        "stocks": [
            ("CPG", "Crescent Point Energy", "Energy", 47.0, [-13, -34, -4, -1], 20, 5.9, 1.0, 25, 0.4, "Light-oil producer, high monthly dividend"),
            ("SU", "Suncor Energy", "Energy", 45.5, [-11, -9, 0, -7], 14, 2.0, 1.1, 30, 0.3, "Integrated oil sands producer"),
            ("CNQ", "Canadian Natural Resources", "Energy", 49.0, [-11, -17, 8, -13], 18, 1.8, 1.2, 55, 0.4, "Oil sands & conventional oil producer"),
            ("BTE", "Baytex Energy", "Energy", 49.0, [-14, -54, 4, 7], 25, 6.0, 1.2, 22, 0.9, "Oil producer; just closed a debt-funded deal"),
            ("ECA", "Encana", "Energy", 25.0, [-5, -32, -14, -1], 20, 1.2, 1.1, 30, 0.6, "Natural gas & liquids producer"),
            ("RY", "Royal Bank of Canada", "Financials", 76.0, [5, 0, -5, 0], 13, 3.6, 0.8, 20, None, "Largest Canadian bank"),
            ("CNR", "CN Rail", "Industrials", 69.0, [15, 1, 6, -15], 21, 1.4, 0.8, 40, 0.5, "Transcontinental freight railway"),
            ("CP", "Canadian Pacific", "Industrials", 193.0, [20, -3, 3, -13], 30, 0.7, 1.0, 60, 0.9, "Freight railway in a turnaround"),
            ("TCK.B", "Teck Resources", "Materials", 24.0, [-12, -24, 9, -29], 15, 3.8, 1.5, 0, 0.4, "Miner: steelmaking coal, copper, zinc"),
            ("ABX", "Barrick Gold", "Materials", 19.5, [-16, -24, 11, -4], None, 1.0, 0.5, 15, 0.8, "Gold miner"),
            ("CSU", "Constellation Software", "Info Tech", 270.0, [4, 23, 38, 2], 30, 1.4, 0.6, 70, 0.4, "Serial acquirer of niche software businesses"),
            ("DOL", "Dollarama", "Cons. Discr.", 88.0, [7, 12, 16, 9], 24, 0.7, 0.5, 30, 0.8, "Discount variety retailer"),
            ("ATD.B", "Alimentation Couche-Tard", "Cons. Staples", 29.0, [12, 22, 10, 3], 22, 0.5, 0.6, 65, 0.6, "Convenience stores & fuel stations"),
            ("FTS", "Fortis", "Utilities", 33.0, [-3, 22, -1, -9], 22, 3.8, 0.2, 5, 1.4, "Regulated electric & gas utility"),
            ("BCE", "BCE Inc.", "Telecom", 48.4, [-1, 11, 1, -1], 17, 5.1, 0.3, 12, 1.0, "Telecom carrier: wireless, internet, media"),
        ],
    },
]

# ------------------------------------------------------------------
#  EXTRA MACRO INDICATORS (approximate; values as of each date)
#  gas = Henry Hub US$/MMBtu, gold = US$/oz, copper = US$/lb, fed = US Fed funds target (upper bound, %)
# ------------------------------------------------------------------
MACRO_EXTRA = {
    "gfc": [dict(gas=13.3, gold=930, copper=3.90, fed=2.00), dict(gas=7.4, gold=880, copper=2.90, fed=2.00),
            dict(gas=5.6, gold=870, copper=1.40, fed=0.25), dict(gas=3.8, gold=920, copper=1.83, fed=0.25),
            dict(gas=3.8, gold=930, copper=2.30, fed=0.25)],
    "covid": [dict(gas=2.19, gold=1520, copper=2.80, fed=1.75), dict(gas=1.64, gold=1580, copper=2.20, fed=0.25),
              dict(gas=1.75, gold=1780, copper=2.71, fed=0.25), dict(gas=2.53, gold=1890, copper=3.03, fed=0.25),
              dict(gas=2.54, gold=1895, copper=3.52, fed=0.25)],
    "hikes2022": [dict(gas=3.73, gold=1830, copper=4.46, fed=0.25), dict(gas=5.64, gold=1940, copper=4.74, fed=0.50),
                  dict(gas=5.42, gold=1810, copper=3.72, fed=1.75), dict(gas=6.77, gold=1670, copper=3.41, fed=3.25),
                  dict(gas=4.48, gold=1825, copper=3.81, fed=4.50)],
    "oil2014": [dict(gas=4.46, gold=1320, copper=3.20, fed=0.25), dict(gas=4.12, gold=1215, copper=3.02, fed=0.25),
                dict(gas=2.89, gold=1200, copper=2.83, fed=0.25), dict(gas=2.64, gold=1185, copper=2.75, fed=0.25),
                dict(gas=2.83, gold=1170, copper=2.61, fed=0.25)],
}

# ------------------------------------------------------------------
#  EXTRA STOCKS (approximate). Format:
#  (ticker, name, sector, start price as quoted, ONE-YEAR % return, P/E or None, div %, beta, 12m %, D/E or None, description)
#  The one-year return is spread across the 4 quarters following the stock's sector path.
# ------------------------------------------------------------------
EXTRA_STOCKS = {
    "gfc": [
        ("BNS", "Scotiabank", "Financials", 46.0, -13, 11, 4.3, 0.8, -12, None, "Big-5 bank with a large Latin American arm"),
        ("BMO", "Bank of Montreal", "Financials", 42.0, 15, 10, 6.6, 0.9, -25, None, "Big-5 bank with US Midwest operations"),
        ("CM", "CIBC", "Financials", 70.0, -17, None, 5.0, 1.0, -30, None, "Big-5 bank; large US credit-market writedowns"),
        ("SLF", "Sun Life Financial", "Financials", 42.0, -26, 11, 3.4, 1.2, -20, 0.3, "Life insurer & asset manager"),
        ("GWO", "Great-West Lifeco", "Financials", 28.0, -25, 11, 4.4, 0.9, -10, 0.3, "Life insurer (Canada, US, Europe)"),
        ("POW", "Power Corporation", "Financials", 33.0, -18, 12, 3.5, 0.9, -15, 0.4, "Holding company: insurance & asset management"),
        ("BAM", "Brookfield Asset Management", "Financials", 33.0, -40, 16, 1.6, 1.4, -15, 1.5, "Alternative asset manager & property owner"),
        ("CNQ", "Canadian Natural Resources", "Energy", 96.0, -36, 14, 0.4, 1.4, 40, 0.6, "Oil sands & conventional oil producer"),
        ("IMO", "Imperial Oil", "Energy", 56.0, -21, 13, 0.7, 1.1, 15, 0.1, "Integrated oil company"),
        ("TRP", "TransCanada", "Energy", 39.0, -20, 17, 3.7, 0.6, 5, 1.3, "Gas pipelines & power generation"),
        ("ENB", "Enbridge", "Energy", 44.0, -9, 18, 3.3, 0.6, 10, 1.4, "Oil & gas pipelines plus gas utility"),
        ("HSE", "Husky Energy", "Energy", 49.0, -35, 10, 2.4, 1.0, 20, 0.3, "Integrated oil producer & refiner"),
        ("TLM", "Talisman Energy", "Energy", 22.5, -29, 12, 0.9, 1.3, 20, 0.6, "International oil & gas producer"),
        ("PWT.UN", "Penn West Energy Trust", "Energy", 35.0, -57, 15, 11.0, 1.1, 10, 0.6, "High-payout oil & gas income trust"),
        ("CCO", "Cameco", "Energy", 44.0, -34, 30, 0.6, 1.4, -10, 0.3, "Uranium miner & nuclear fuel supplier"),
        ("G", "Goldcorp", "Materials", 47.0, -15, 35, 0.4, 0.7, 25, 0.1, "Gold miner"),
        ("K", "Kinross Gold", "Materials", 24.0, -12, 30, 0.3, 0.8, 60, 0.2, "Gold miner"),
        ("AEM", "Agnico-Eagle Mines", "Materials", 75.0, -19, 60, 0.3, 0.8, 35, 0.2, "Gold miner building new mines"),
        ("AGU", "Agrium", "Materials", 109.0, -58, 15, 0.1, 1.4, 130, 0.5, "Fertilizer producer & farm retailer"),
        ("FM", "First Quantum Minerals", "Materials", 70.0, -36, 9, 0.3, 1.8, 25, 0.3, "Copper miner"),
        ("LUN", "Lundin Mining", "Materials", 6.1, -46, 8, 0.0, 1.9, -40, 0.1, "Base-metal miner (copper, zinc, nickel)"),
        ("CP", "Canadian Pacific", "Industrials", 67.0, -31, 13, 1.4, 1.0, 0, 0.8, "Freight railway"),
        ("BBD.B", "Bombardier", "Industrials", 7.4, -54, 15, 0.0, 1.5, 30, 2.0, "Business jets, regional planes & trains"),
        ("SNC", "SNC-Lavalin", "Industrials", 55.0, -24, 24, 0.9, 1.0, 30, 0.1, "Engineering & construction"),
        ("FTT", "Finning International", "Industrials", 30.0, -47, 13, 1.5, 1.4, 5, 0.8, "Heavy-equipment dealer"),
        ("CAE", "CAE Inc.", "Industrials", 11.6, -41, 17, 0.3, 1.1, -10, 0.4, "Flight simulators & pilot training"),
        ("TRI", "Thomson Reuters", "Industrials", 33.0, 0, 20, 3.3, 0.7, -20, 0.5, "News, legal & financial information"),
        ("OTEX", "Open Text", "Info Tech", 32.0, 31, 25, 0.0, 1.0, 15, 0.4, "Enterprise information-management software"),
        ("GIB.A", "CGI Group", "Info Tech", 10.0, 3, 15, 0.0, 0.9, -5, 0.3, "IT services & consulting"),
        ("T", "Telus", "Telecom", 41.0, -27, 11, 4.4, 0.6, -25, 0.8, "Telecom carrier: wireless & wireline"),
        ("RCI.B", "Rogers Communications", "Telecom", 39.0, -23, 25, 2.6, 0.8, -5, 1.8, "Wireless, cable & media"),
        ("TA", "TransAlta", "Utilities", 37.0, -41, 18, 3.1, 0.8, 20, 1.0, "Power generator (coal, gas, hydro, wind)"),
        ("EMA", "Emera", "Utilities", 24.0, -12, 16, 4.0, 0.4, 5, 1.4, "Regulated utility in Nova Scotia & beyond"),
        ("L", "Loblaw", "Cons. Staples", 29.0, 17, 25, 2.9, 0.5, -30, 0.8, "Canada's largest grocer"),
        ("WN", "George Weston", "Cons. Staples", 50.0, 16, 20, 2.9, 0.5, -30, 0.8, "Holding company for Loblaw & bakeries"),
        ("MG", "Magna International", "Cons. Discr.", 60.0, -38, 10, 2.0, 1.4, -35, 0.1, "Auto parts maker"),
        ("GIL", "Gildan Activewear", "Cons. Discr.", 27.0, -41, 15, 0.0, 1.2, -30, 0.1, "Basic apparel manufacturer"),
        ("REI.UN", "RioCan REIT", "Real Estate", 20.0, -25, 13, 6.8, 0.8, -10, 1.0, "Shopping-centre REIT"),
        ("BPO", "Brookfield Properties", "Real Estate", 18.0, -50, 12, 3.1, 1.3, -30, 1.8, "Office tower owner (Toronto, New York)"),
    ],
    "covid": [
        ("TD", "TD Bank", "Financials", 72.9, -1, 12, 4.1, 0.8, 4, None, "Big-5 bank with large US retail arm"),
        ("BNS", "Scotiabank", "Financials", 73.3, -6, 11, 4.9, 0.9, 0, None, "Big-5 bank with a Latin American arm"),
        ("CM", "CIBC", "Financials", 108.0, 10, 10, 5.4, 0.9, 0, None, "Big-5 bank focused on Canadian consumers"),
        ("SLF", "Sun Life Financial", "Financials", 59.2, -4, 12, 3.6, 1.1, 30, 0.3, "Life insurer & asset manager"),
        ("IFC", "Intact Financial", "Financials", 140.0, 8, 22, 2.1, 0.4, 35, 0.3, "Largest Canadian property & casualty insurer"),
        ("CNQ", "Canadian Natural Resources", "Energy", 42.0, -27, 12, 3.6, 1.3, 20, 0.5, "Oil sands & conventional oil producer"),
        ("CVE", "Cenovus Energy", "Energy", 13.2, -42, 12, 1.7, 1.6, 15, 0.6, "Oil sands producer & refiner"),
        ("TRP", "TC Energy", "Energy", 69.2, -25, 17, 4.7, 0.7, 25, 1.4, "Gas pipelines & power"),
        ("PPL", "Pembina Pipeline", "Energy", 48.1, -37, 18, 5.2, 0.9, 8, 0.7, "Pipelines & gas processing"),
        ("TOU", "Tourmaline Oil", "Energy", 15.2, 12, 11, 3.2, 1.2, -15, 0.2, "Natural gas producer"),
        ("CCO", "Cameco", "Energy", 11.6, 47, None, 0.7, 0.9, -25, 0.3, "Uranium miner"),
        ("K", "Kinross Gold", "Materials", 6.15, 52, 20, 0.0, 0.6, 45, 0.3, "Gold miner"),
        ("AEM", "Agnico Eagle Mines", "Materials", 80.0, 12, 50, 0.9, 0.4, 55, 0.2, "Gold miner"),
        ("WPM", "Wheaton Precious Metals", "Materials", 38.6, 37, 60, 1.2, 0.5, 55, 0.0, "Precious-metals streaming company"),
        ("FM", "First Quantum Minerals", "Materials", 13.2, 74, None, 0.1, 1.9, 10, 1.0, "Copper miner"),
        ("TECK.B", "Teck Resources", "Materials", 22.5, 3, 8, 0.9, 1.5, -20, 0.4, "Miner: steelmaking coal, copper, zinc"),
        ("CP", "Canadian Pacific", "Industrials", 331.0, 33, 20, 1.0, 0.8, 45, 1.0, "Freight railway"),
        ("WCN", "Waste Connections", "Industrials", 118.0, 10, 45, 0.8, 0.6, 25, 0.6, "Solid waste collection & landfills"),
        ("TFII", "TFI International", "Industrials", 43.8, 50, 13, 2.2, 1.1, 50, 1.0, "Trucking & logistics consolidator"),
        ("WSP", "WSP Global", "Industrials", 88.6, 36, 40, 1.7, 0.8, 40, 0.5, "Engineering & design consulting"),
        ("BBD.B", "Bombardier", "Industrials", 1.93, -73, None, 0.0, 1.6, -10, None, "Business jets & trains; heavy debt"),
        ("CSU", "Constellation Software", "Info Tech", 1259.0, 31, 85, 0.4, 0.6, 40, 0.3, "Serial acquirer of niche software businesses"),
        ("OTEX", "Open Text", "Info Tech", 57.2, 1, 30, 1.6, 0.9, 30, 0.6, "Enterprise information-management software"),
        ("DSG", "Descartes Systems", "Info Tech", 55.6, 34, 100, 0.0, 0.8, 40, 0.0, "Logistics & supply-chain software"),
        ("KXS", "Kinaxis", "Info Tech", 100.0, 80, 150, 0.0, 0.9, 25, 0.0, "Supply-chain planning software"),
        ("T", "Telus", "Telecom", 25.1, 0, 18, 4.6, 0.5, 7, 1.4, "Telecom carrier: wireless, internet, health tech"),
        ("RCI.B", "Rogers Communications", "Telecom", 64.5, -8, 16, 3.1, 0.6, -7, 1.6, "Wireless, cable & media"),
        ("H", "Hydro One", "Utilities", 25.1, 14, 18, 3.9, 0.2, 30, 1.2, "Ontario electricity transmission & distribution"),
        ("AQN", "Algonquin Power", "Utilities", 18.4, 14, 25, 4.0, 0.4, 30, 1.0, "Utilities & renewable power"),
        ("ATD.B", "Alimentation Couche-Tard", "Cons. Staples", 41.2, 5, 17, 0.7, 0.6, 25, 0.8, "Convenience stores & fuel stations"),
        ("MRU", "Metro Inc.", "Cons. Staples", 53.6, 6, 20, 1.7, 0.3, 20, 0.5, "Grocery & pharmacy (Quebec, Ontario)"),
        ("MG", "Magna International", "Cons. Discr.", 71.2, 26, 10, 2.6, 1.3, 5, 0.3, "Auto parts maker"),
        ("QSR", "Restaurant Brands International", "Cons. Discr.", 83.0, -8, 28, 3.4, 0.8, 20, 4.0, "Quick-service restaurant brands"),
        ("CAR.UN", "Canadian Apartment REIT", "Real Estate", 59.7, -16, 20, 2.3, 0.6, 25, 0.7, "Apartment REIT"),
        ("GRT.UN", "Granite REIT", "Real Estate", 66.4, 17, 15, 4.2, 0.6, 30, 0.4, "Industrial & warehouse REIT"),
        ("FCR.UN", "First Capital REIT", "Real Estate", 20.7, -27, 18, 4.2, 0.8, -2, 0.8, "Grocery-anchored urban retail REIT"),
    ],
    "hikes2022": [
        ("BNS", "Scotiabank", "Financials", 89.5, -26, 10, 4.5, 0.9, 23, None, "Big-5 bank with a Latin American arm"),
        ("BMO", "Bank of Montreal", "Financials", 136.2, -10, 11, 3.9, 0.9, 40, None, "Big-5 bank; US bank acquisition pending"),
        ("CM", "CIBC", "Financials", 147.4, -26, 11, 4.4, 0.9, 40, None, "Big-5 bank focused on Canadian consumers"),
        ("SLF", "Sun Life Financial", "Financials", 70.4, -11, 13, 3.7, 1.0, 25, 0.3, "Life insurer & asset manager"),
        ("MFC", "Manulife Financial", "Financials", 24.1, 0, 8, 5.5, 1.1, 4, 0.3, "Life insurer & wealth manager"),
        ("IFC", "Intact Financial", "Financials", 164.4, 19, 20, 2.2, 0.4, 25, 0.3, "Largest Canadian property & casualty insurer"),
        ("SU", "Suncor Energy", "Energy", 31.6, 33, 14, 4.6, 1.4, 10, 0.5, "Integrated oil sands producer"),
        ("IMO", "Imperial Oil", "Energy", 45.6, 45, 15, 2.4, 1.4, 75, 0.2, "Integrated oil company"),
        ("ENB", "Enbridge", "Energy", 49.4, 7, 18, 6.8, 0.7, 12, 1.2, "Oil & gas pipelines plus gas utility"),
        ("ARX", "ARC Resources", "Energy", 11.5, 59, 9, 2.1, 1.5, 95, 0.2, "Natural gas & liquids producer"),
        ("CCO", "Cameco", "Energy", 27.6, 11, None, 0.3, 1.0, 70, 0.2, "Uranium miner"),
        ("ABX", "Barrick Gold", "Materials", 24.0, -3, 18, 1.6, 0.5, -15, 0.2, "Gold & copper miner"),
        ("K", "Kinross Gold", "Materials", 7.35, -25, 10, 2.1, 0.7, -25, 0.3, "Gold miner with Russian operations"),
        ("AEM", "Agnico Eagle Mines", "Materials", 67.2, 5, 25, 2.7, 0.5, -25, 0.1, "Gold miner; merger with Kirkland Lake pending"),
        ("WPM", "Wheaton Precious Metals", "Materials", 54.3, -3, 30, 1.3, 0.5, 5, 0.0, "Precious-metals streaming company"),
        ("FM", "First Quantum Minerals", "Materials", 30.4, -7, 25, 0.0, 1.7, 25, 0.6, "Copper miner"),
        ("CNR", "CN Rail", "Industrials", 155.4, 4, 24, 1.6, 0.7, 10, 0.6, "Transcontinental freight railway"),
        ("WCN", "Waste Connections", "Industrials", 172.0, 4, 50, 0.7, 0.6, 30, 0.6, "Solid waste collection & landfills"),
        ("TFII", "TFI International", "Industrials", 141.7, -4, 16, 0.8, 1.2, 110, 0.7, "Trucking & logistics consolidator"),
        ("AC", "Air Canada", "Industrials", 21.1, -10, None, 0.0, 1.6, -7, 3.0, "Airline recovering from the pandemic"),
        ("OTEX", "Open Text", "Info Tech", 60.0, -33, 30, 1.8, 0.9, 5, 0.8, "Enterprise information-management software"),
        ("GIB.A", "CGI Inc.", "Info Tech", 111.9, 4, 20, 0.0, 0.7, 10, 0.4, "IT services & consulting"),
        ("DSG", "Descartes Systems", "Info Tech", 104.6, -10, 120, 0.0, 0.9, 40, 0.0, "Logistics & supply-chain software"),
        ("NVEI", "Nuvei", "Info Tech", 82.0, -58, 60, 0.0, 2.0, 15, 0.2, "Payments technology"),
        ("T", "Telus", "Telecom", 29.8, -12, 24, 4.3, 0.5, 18, 1.4, "Telecom carrier: wireless, internet, health tech"),
        ("RCI.B", "Rogers Communications", "Telecom", 60.2, 5, 20, 3.3, 0.6, 0, 1.5, "Wireless & cable; Shaw deal pending"),
        ("H", "Hydro One", "Utilities", 32.9, 10, 21, 3.4, 0.2, 13, 1.3, "Ontario electricity transmission & distribution"),
        ("AQN", "Algonquin Power", "Utilities", 18.2, -51, 25, 4.8, 0.4, -13, 1.1, "Utilities & renewable power"),
        ("ATD.B", "Alimentation Couche-Tard", "Cons. Staples", 53.0, 12, 17, 0.8, 0.6, 22, 0.8, "Convenience stores & fuel stations"),
        ("MRU", "Metro Inc.", "Cons. Staples", 67.4, 11, 20, 1.5, 0.3, 18, 0.6, "Grocery & pharmacy (Quebec, Ontario)"),
        ("MG", "Magna International", "Cons. Discr.", 102.4, -26, 13, 2.2, 1.4, 15, 0.3, "Auto parts maker"),
        ("QSR", "Restaurant Brands International", "Cons. Discr.", 76.8, 14, 22, 3.5, 0.8, -1, 3.5, "Quick-service restaurant brands"),
        ("ATZ", "Aritzia", "Cons. Discr.", 52.3, -8, 35, 0.0, 1.3, 90, 0.6, "Women's fashion retailer"),
        ("CTC.A", "Canadian Tire", "Cons. Discr.", 181.5, -22, 11, 2.9, 1.0, 10, 1.2, "Retailer: auto, hardware, sports + credit cards"),
        ("CAR.UN", "Canadian Apartment REIT", "Real Estate", 59.2, -28, 20, 2.5, 0.6, 9, 0.7, "Apartment REIT"),
        ("GRT.UN", "Granite REIT", "Real Estate", 105.0, -34, 15, 3.0, 0.7, 35, 0.4, "Industrial & warehouse REIT"),
        ("REI.UN", "RioCan REIT", "Real Estate", 22.9, -7, 14, 4.5, 0.9, 17, 0.9, "Shopping-centre REIT"),
    ],
    "oil2014": [
        ("TD", "TD Bank", "Financials", 54.8, -3, 14, 3.4, 0.8, 15, None, "Big-5 bank with large US retail arm"),
        ("BNS", "Scotiabank", "Financials", 71.1, -9, 13, 3.6, 0.9, 25, None, "Big-5 bank with a Latin American arm"),
        ("BMO", "Bank of Montreal", "Financials", 78.5, -6, 13, 4.0, 0.8, 20, None, "Big-5 bank with US Midwest operations"),
        ("CM", "CIBC", "Financials", 97.0, -5, 12, 4.1, 0.8, 20, None, "Big-5 bank focused on Canadian consumers"),
        ("MFC", "Manulife Financial", "Financials", 21.2, 9, 13, 2.6, 1.4, 30, 0.3, "Life insurer & wealth manager"),
        ("SLF", "Sun Life Financial", "Financials", 40.9, 2, 15, 3.5, 1.2, 35, 0.3, "Life insurer & asset manager"),
        ("IFC", "Intact Financial", "Financials", 73.6, 21, 15, 2.6, 0.5, 15, 0.3, "Largest Canadian property & casualty insurer"),
        ("IMO", "Imperial Oil", "Energy", 56.2, -15, 15, 0.9, 1.0, 30, 0.2, "Integrated oil company"),
        ("CVE", "Cenovus Energy", "Energy", 34.5, -42, 20, 3.1, 1.1, 5, 0.4, "Oil sands producer & refiner"),
        ("ENB", "Enbridge", "Energy", 50.6, 15, 30, 2.8, 0.6, 15, 1.6, "Oil & gas pipelines plus gas utility"),
        ("TRP", "TransCanada", "Energy", 51.1, 0, 22, 3.6, 0.6, 10, 1.4, "Gas pipelines; proposing a major oil pipeline"),
        ("PWT", "Penn West Petroleum", "Energy", 10.4, -75, None, 5.4, 1.2, 0, 0.6, "High-dividend oil producer in a turnaround"),
        ("TOU", "Tourmaline Oil", "Energy", 56.0, -33, 30, 0.0, 1.1, 40, 0.3, "Natural gas producer"),
        ("CCO", "Cameco", "Energy", 20.9, -15, 25, 1.9, 1.0, -5, 0.4, "Uranium miner"),
        ("G", "Goldcorp", "Materials", 29.8, -32, None, 2.0, 0.6, 0, 0.1, "Gold miner"),
        ("K", "Kinross Gold", "Materials", 4.46, -35, None, 0.0, 0.8, -15, 0.3, "Gold miner"),
        ("AEM", "Agnico Eagle Mines", "Materials", 41.0, -14, 40, 0.8, 0.6, 30, 0.2, "Gold miner"),
        ("FM", "First Quantum Minerals", "Materials", 25.6, -36, 15, 0.4, 1.7, 20, 0.6, "Copper miner building a huge new mine"),
        ("AGU", "Agrium", "Materials", 98.0, 32, 15, 3.3, 0.9, 5, 0.5, "Fertilizer producer & farm retailer"),
        ("BBD.B", "Bombardier", "Industrials", 3.8, -42, 15, 2.6, 1.3, -20, 2.5, "Business jets, regional planes & trains"),
        ("CAE", "CAE Inc.", "Industrials", 14.0, 4, 18, 1.7, 0.8, 35, 0.6, "Flight simulators & pilot training"),
        ("SNC", "SNC-Lavalin", "Industrials", 55.7, -26, 25, 1.7, 0.9, 30, 0.3, "Engineering & construction"),
        ("AC", "Air Canada", "Industrials", 9.5, 41, 6, 0.0, 1.6, 400, 3.0, "Airline in a cost-cutting turnaround"),
        ("OTEX", "Open Text", "Info Tech", 51.0, 0, 25, 1.0, 1.0, 40, 0.5, "Enterprise information-management software"),
        ("GIB.A", "CGI Group", "Info Tech", 37.8, 29, 18, 0.0, 0.8, 25, 0.6, "IT services & consulting"),
        ("DSG", "Descartes Systems", "Info Tech", 15.4, 47, 60, 0.0, 0.8, 35, 0.0, "Logistics & supply-chain software"),
        ("T", "Telus", "Telecom", 39.8, 8, 18, 3.9, 0.5, 10, 1.1, "Telecom carrier: wireless & wireline"),
        ("RCI.B", "Rogers Communications", "Telecom", 43.0, 3, 17, 4.3, 0.6, -5, 2.5, "Wireless, cable & media"),
        ("EMA", "Emera", "Utilities", 33.5, 21, 18, 4.4, 0.3, 5, 1.5, "Regulated utility in Nova Scotia & beyond"),
        ("TA", "TransAlta", "Utilities", 13.1, -37, None, 5.5, 0.7, -5, 1.2, "Power generator (coal, gas, hydro, wind)"),
        ("L", "Loblaw", "Cons. Staples", 49.0, 29, 25, 2.0, 0.5, 25, 1.0, "Grocer; recently bought a national drugstore chain"),
        ("MG", "Magna International", "Cons. Discr.", 115.0, 23, 13, 1.2, 1.3, 50, 0.1, "Auto parts maker"),
        ("CTC.A", "Canadian Tire", "Cons. Discr.", 102.0, 31, 16, 1.9, 0.8, 30, 1.2, "Retailer: auto, hardware, sports + credit cards"),
        ("REI.UN", "RioCan REIT", "Real Estate", 27.3, -6, 15, 5.2, 0.7, 0, 0.9, "Shopping-centre REIT"),
        ("CAR.UN", "Canadian Apartment REIT", "Real Estate", 22.4, 19, 18, 4.9, 0.6, 0, 0.9, "Apartment REIT"),
    ],
}


# ------------------------------------------------------------------
#  THESIS LAB: 20 companies, information as of DECEMBER 31, 2021 ONLY
# ------------------------------------------------------------------
THESIS_DATE = "December 31, 2021"
THESIS_MACRO = dict(rate=0.25, y10=1.43, cpi=4.7, oil=75, gas=3.73, gold=1830, copper=4.46, cad=0.79, fed=0.25, unemp=6.0, gdp=5.4, tsx12=22)
TSX_2022 = -8.7

MACRO_KW = {
    "rate": ["interest rate", "rates", "rate hike", "hikes", "hiking", "bank of canada", "boc", "monetary", "borrowing cost"],
    "y10": ["yield", "bond", "discount rate", "10-year", "10y", "cost of capital"],
    "cpi": ["inflation", "cpi", "pricing power", "input cost", "price increases", "rising prices"],
    "oil": ["oil", "crude", "wti", "fuel", "energy price"],
    "gas": ["natural gas", "gas price", "henry hub", "aeco"],
    "gold": ["gold", "bullion"],
    "copper": ["copper"],
    "fed": ["federal reserve", "the fed", "us rates", "u.s. rates", "fed funds"],
    "cad": ["cad", "loonie", "canadian dollar", "currency", "exchange rate", "fx", "us dollar", "usd"],
    "unemp": ["unemployment", "jobs", "employment", "labour", "labor", "consumer", "wages"],
    "gdp": ["gdp", "growth", "economy", "recession", "reopening", "recovery", "cycle", "slowdown"],
}

COMPANIES = [
    dict(ticker="CNQ", name="Canadian Natural Resources", sector="Energy", price=53.40, pe=11, dy=3.5,
         overview="One of Canada's largest oil & gas producers. Owns long-life, low-decline oil sands mines plus conventional oil and natural gas. Known for cost control.",
         dev=["Record free cash flow in 2021 as oil recovered to ~US$75",
              "Raised its dividend twice in 2021 and is buying back shares",
              "Paying down debt from 2019 acquisitions; more cash to owners once debt targets are hit",
              "Founding member of an oil sands net-zero alliance (Pathways, 2021)"],
         risks=["Oil price swings - profits are highly leveraged to crude",
                "Federal plan to cap oil & gas emissions; rising carbon tax",
                "Limited pipeline capacity can widen the Canadian heavy-oil discount",
                "ESG-driven investors avoiding oil sands"],
         macro=[("oil", "Every US$1 move in oil changes CNQ's cash flow by hundreds of millions."),
                ("cad", "Oil is sold in US$, costs paid in C$ - a weaker loonie lifts margins."),
                ("cpi", "Commodity producers often benefit when inflation is driven by energy prices.")],
         kw=["free cash flow", "buyback", "dividend", "oil sands", "low-decline", "debt", "cost", "long-life", "netback"],
         risk_kw=["oil price", "carbon", "emissions", "pipeline", "differential", "esg"],
         end_price=75.0, outcome="Russia's invasion of Ukraine sent oil above US$100. CNQ posted record profits, big buybacks and dividend hikes."),
    dict(ticker="ENB", name="Enbridge", sector="Energy", price=49.40, pe=18, dy=6.8,
         overview="North America's largest pipeline company: its Mainline carries most Canadian crude exports to the US. Also owns gas pipelines, a large gas utility and renewables.",
         dev=["Line 3 Replacement entered service in October 2021, adding export capacity",
              "Raised its dividend for the 27th straight year (announced Dec 2021)",
              "Bought a US Gulf Coast crude export terminal (2021)",
              "Ongoing legal dispute with Michigan over the Line 5 pipeline"],
         risks=["High debt load - sensitive to interest rates",
                "Regulatory and political risk (Line 5 shutdown attempts)",
                "Long-term energy transition could reduce oil volumes",
                "Big capital projects can run over budget"],
         macro=[("rate", "A high-yield 'bond proxy': rising rates make its dividend less attractive and raise debt costs."),
                ("y10", "Valuation moves inversely with long bond yields."),
                ("cpi", "Many tolls have inflation escalators, giving partial protection.")],
         kw=["dividend", "line 3", "mainline", "toll", "contract", "utility", "export", "terminal", "volumes", "cash flow"],
         risk_kw=["debt", "line 5", "regulat", "transition", "interest rate"],
         end_price=52.9, outcome="Steady year: toll-based cash flow held up and the dividend grew again, though rising rates capped the share price."),
    dict(ticker="NTR", name="Nutrien", sector="Materials", price=95.10, pe=22, dy=2.4,
         overview="World's largest potash producer and a major nitrogen & phosphate producer. Also runs the largest farm-supply retail network in the Americas.",
         dev=["Fertilizer prices hit multi-year highs in 2021 on strong crop prices",
              "Record earnings guidance and large share buybacks",
              "Western sanctions on Belarus's potash exporter (2021) tighten global supply",
              "Expanding its digital agriculture retail platform"],
         risks=["Fertilizer prices are cyclical and can fall fast",
                "Natural gas is the main cost of nitrogen production",
                "Farmers may cut application if fertilizer becomes unaffordable",
                "Political / trade risks in key export markets"],
         macro=[("cpi", "Food & commodity inflation tends to lift crop and fertilizer prices."),
                ("gas", "Natural gas is the main cost of making nitrogen fertilizer."),
                ("cad", "Sells in US$, mines in Canada - a weaker loonie helps.")],
         kw=["potash", "nitrogen", "fertilizer", "crop", "retail", "buyback", "belarus", "sanction", "supply"],
         risk_kw=["cyclical", "natural gas", "afford", "demand", "price"],
         end_price=98.9, outcome="Shares spiked over 50% after the war disrupted Russian & Belarusian supply, then gave most of it back as prices cooled."),
    dict(ticker="ABX", name="Barrick Gold", sector="Materials", price=24.00, pe=18, dy=1.6,
         overview="One of the world's largest gold miners, with growing copper exposure. Mines in North & South America, Africa and Asia.",
         dev=["2021 gold output came in at the low end of guidance",
              "Introduced a 'performance dividend' and returned capital to shareholders",
              "Negotiating to restart a large copper-gold project in Pakistan",
              "Net cash balance sheet after years of debt reduction"],
         risks=["Gold tends to fall when real interest rates rise",
                "Operating in politically risky jurisdictions",
                "Cost inflation (fuel, labour) squeezes margins",
                "Production misses hurt credibility"],
         macro=[("rate", "Higher real rates raise the opportunity cost of holding gold."),
                ("cpi", "Gold is seen as an inflation hedge - but only if real rates stay low."),
                ("gold", "Revenue moves almost one-for-one with the gold price while costs don't - big operating leverage.")],
         kw=["gold", "copper", "net cash", "dividend", "production", "guidance", "hedge", "mine"],
         risk_kw=["real rate", "jurisdiction", "political", "cost", "miss"],
         end_price=23.3, outcome="Gold ended 2022 roughly flat in US$ while costs rose; the stock drifted slightly lower."),
    dict(ticker="RY", name="Royal Bank of Canada", sector="Financials", price=134.20, pe=13, dy=3.2,
         overview="Canada's largest bank: retail & commercial banking, wealth management (incl. US-based City National), capital markets and insurance.",
         dev=["Record 2021 profit of about $16B as loan-loss reserves were released",
              "Regulator lifted the pandemic freeze on dividend hikes & buybacks (Nov 2021)",
              "Raised its dividend 11% and launched a share buyback",
              "BoC has signalled rate hikes in 2022"],
         risks=["Housing correction could hit mortgages and consumer loans",
                "Credit losses rise in a recession",
                "Capital-markets revenue can fall in volatile markets",
                "Higher taxes on bank profits proposed by Ottawa"],
         macro=[("rate", "Rate hikes typically widen net interest margins - good for bank earnings."),
                ("unemp", "Job losses drive loan defaults and provisions."),
                ("gdp", "Banks are a leveraged bet on the economy.")],
         kw=["net interest margin", "nim", "dividend", "buyback", "capital", "wealth", "reserve", "cet1", "excess capital"],
         risk_kw=["housing", "credit loss", "recession", "mortgage", "tax"],
         end_price=127.3, outcome="Margins rose with rates, but recession fears and higher provisions kept bank stocks down for the year."),
    dict(ticker="MFC", name="Manulife Financial", sector="Financials", price=24.10, pe=8, dy=5.5,
         overview="Global life insurer and wealth/asset manager. Fast-growing Asia business plus John Hancock in the US.",
         dev=["Record core earnings in 2021",
              "Raised its dividend 18% after the regulator lifted restrictions (Nov 2021)",
              "Launched a share buyback",
              "Asia sales recovering as COVID restrictions ease"],
         risks=["Low long-term rates hurt insurers' investment income",
                "Legacy long-term care insurance liabilities",
                "Stock market declines reduce wealth-management fees",
                "COVID disruptions in Asian markets"],
         macro=[("y10", "Higher long-term yields help insurers earn more on their bond portfolios."),
                ("gdp", "Asian middle-class growth drives insurance demand."),
                ("rate", "Rising rates ease pressure on long-dated liabilities.")],
         kw=["asia", "core earnings", "dividend", "buyback", "wealth", "insurance", "john hancock", "cheap", "valuation"],
         risk_kw=["long-term care", "low rate", "market", "covid", "liabilit"],
         end_price=24.2, outcome="Higher bond yields helped, but weak markets cut wealth fees; the stock finished flat."),
    dict(ticker="CP", name="Canadian Pacific", sector="Industrials", price=91.00, pe=30, dy=0.8,
         overview="Transcontinental freight railway. Hauls grain, energy, chemicals and containers; known for industry-leading efficiency.",
         dev=["Agreed in Sept 2021 to buy Kansas City Southern for about US$31B",
              "KCS shares placed in a voting trust pending US regulator (STB) approval",
              "Combined network would be the only railway linking Canada, the US and Mexico",
              "2021 grain volumes hurt by a drought on the Prairies"],
         risks=["Regulator could block or add tough conditions to the merger",
                "Integration risk and more debt after the deal",
                "Freight volumes fall in a recession",
                "Labour disruptions and severe weather"],
         macro=[("gdp", "Rail volumes track industrial production and trade."),
                ("oil", "Fuel is a major cost (partly passed on through surcharges)."),
                ("cad", "Large US-dollar revenue base.")],
         kw=["kansas city", "kcs", "merger", "mexico", "operating ratio", "efficien", "grain", "network", "synerg"],
         risk_kw=["regulat", "stb", "approval", "integration", "debt", "labour", "recession"],
         end_price=101.0, outcome="Investors bet on the merger's approval (granted in 2023). The stock rose about 11% despite a brief strike in March."),
    dict(ticker="AC", name="Air Canada", sector="Industrials", price=21.10, pe=None, dy=0.0,
         overview="Canada's largest airline and flag carrier, with domestic, transborder and international routes plus Aeroplan loyalty and cargo.",
         dev=["Received a ~$5.9B federal support package in April 2021",
              "Travel recovered in late 2021, but the Omicron wave hit December bookings",
              "Ended its planned takeover of Air Transat (April 2021)",
              "Cargo business growing strongly"],
         risks=["New COVID variants and travel restrictions",
                "Jet fuel price spikes",
                "Heavy debt taken on during the pandemic",
                "Staff shortages and airport congestion"],
         macro=[("oil", "Jet fuel is one of the biggest costs."),
                ("gdp", "Travel demand is highly cyclical."),
                ("unemp", "Leisure and business travel follow jobs and confidence.")],
         kw=["recovery", "reopening", "pent-up", "cargo", "aeroplan", "demand", "liquidity", "capacity"],
         risk_kw=["variant", "fuel", "debt", "restriction", "staff", "covid"],
         end_price=19.1, outcome="Demand came roaring back, but fuel prices spiked and summer airport chaos hurt. The stock fell about 10%."),
    dict(ticker="SHOP", name="Shopify", sector="Info Tech", price=1741.00, pe=70, dy=0.0,
         overview="Commerce platform powering millions of online merchants: storefronts, payments (Shop Pay), shipping and point-of-sale. Canada's most valuable company in 2021.",
         dev=["Revenue grew ~57% in 2021 after doubling in 2020",
              "Investing heavily to build the Shopify Fulfillment Network",
              "Partnerships with major platforms for social & search commerce",
              "Shares are down from their November 2021 peak"],
         risks=["E-commerce growth may slow as stores fully reopen",
                "Very high valuation (roughly 40x sales)",
                "Rising interest rates hit long-duration growth stocks",
                "Competition from Amazon and others"],
         macro=[("rate", "Much of its value lies in distant future profits - very sensitive to rate hikes."),
                ("y10", "A higher discount rate shrinks the value of far-off cash flows."),
                ("unemp", "Merchant sales depend on consumer spending.")],
         kw=["gmv", "merchant", "platform", "fulfillment", "shop pay", "take rate", "growth", "subscription", "market share"],
         risk_kw=["valuation", "multiple", "slow", "reopen", "competition", "interest rate"],
         end_price=470.0, outcome="Growth slowed as shoppers returned to stores and rate hikes crushed growth stocks: down about 73% (prices shown before its 2022 10-for-1 split)."),
    dict(ticker="CSU", name="Constellation Software", sector="Info Tech", price=2347.00, pe=95, dy=0.2,
         overview="Buys and holds hundreds of small 'vertical market' software businesses (software for niche industries) and runs them in a decentralized way.",
         dev=["Record amount of capital deployed on acquisitions in 2021",
              "Spun out its European unit Topicus.com in early 2021",
              "Long track record of high returns on invested capital",
              "Starting to look at larger acquisitions"],
         risks=["Harder to find enough good deals as it grows",
                "Premium valuation",
                "Key-person and succession risk",
                "Bigger deals may earn lower returns"],
         macro=[("rate", "Higher rates raise financing costs and can lower acquisition prices."),
                ("gdp", "Mission-critical niche software is fairly recession-resistant."),
                ("cad", "Much revenue is earned in US$ and euros.")],
         kw=["acquisition", "vertical market", "recurring", "roic", "return on capital", "decentraliz", "compound", "mission-critical"],
         risk_kw=["valuation", "deal", "succession", "key person", "larger"],
         end_price=2114.0, outcome="Held up far better than other tech: down about 10% while the TSX tech sector fell over 50%."),
    dict(ticker="FTS", name="Fortis", sector="Utilities", price=61.00, pe=20, dy=3.5,
         overview="Regulated electric & gas utility with operations in Canada, the US (incl. ITC transmission) and the Caribbean. About 99% regulated assets.",
         dev=["5-year capital plan of roughly $20B grows the regulated asset base",
              "48 consecutive years of dividend increases",
              "Guides ~6% annual dividend growth through 2025",
              "Investing in cleaner energy and transmission"],
         risks=["Rising interest rates raise borrowing costs and hurt valuation",
                "Regulators can approve lower allowed returns",
                "High debt",
                "Wildfire & storm liabilities"],
         macro=[("rate", "Classic bond proxy - utilities usually fall when rates rise."),
                ("y10", "Valuation tracks long-term bond yields."),
                ("cpi", "Regulated rates adjust to inflation only with a lag.")],
         kw=["rate base", "regulated", "dividend", "capital plan", "defensive", "allowed roe", "transmission", "stable"],
         risk_kw=["interest rate", "regulat", "debt", "allowed return", "wildfire", "storm"],
         end_price=54.2, outcome="Rising rates weighed on all utilities. The dividend grew again, but the shares fell about 11%."),
    dict(ticker="H", name="Hydro One", sector="Utilities", price=32.90, pe=21, dy=3.4,
         overview="Ontario's largest electricity transmission and distribution company. The Ontario government owns about 47%.",
         dev=["Almost entirely regulated, pure 'wires' business",
              "Preparing major multi-year rate applications for 2023-2027",
              "Investing in grid upgrades and electrification",
              "History of political interference (2018 CEO exit, blocked US acquisition)"],
         risks=["Political risk from its government shareholder",
                "Regulatory decisions on allowed returns",
                "Rising interest rates",
                "Limited growth outside Ontario"],
         macro=[("rate", "Rate-sensitive like all utilities."),
                ("y10", "Valuation tracks bond yields."),
                ("gdp", "Electrification and population growth support long-term demand.")],
         kw=["rate base", "regulated", "transmission", "dividend", "electrification", "ontario", "stable", "rate application"],
         risk_kw=["political", "government", "regulat", "interest rate"],
         end_price=36.3, outcome="A surprise winner: its stable Ontario wires business and lower volatility pushed shares up about 10%."),
    dict(ticker="L", name="Loblaw Companies", sector="Cons. Staples", price=103.60, pe=20, dy=1.5,
         overview="Canada's largest food and pharmacy retailer: Loblaws, No Frills, Real Canadian Superstore, Shoppers Drug Mart and the PC Optimum loyalty program.",
         dev=["Pharmacy business boosted by COVID testing & vaccinations",
              "Growing e-commerce (PC Express) and loyalty data businesses",
              "Large ongoing share buybacks",
              "Discount banners gaining share as prices rise"],
         risks=["Political scrutiny of grocery prices",
                "Thin margins - small cost changes matter",
                "Competition from Walmart, Costco and others",
                "Supply-chain disruptions"],
         macro=[("cpi", "Food inflation can lift sales, but also invites political backlash."),
                ("unemp", "Defensive - grocery demand barely changes with the economy."),
                ("gdp", "Shoppers trade down to discount banners in slowdowns.")],
         kw=["defensive", "pharmacy", "optimum", "loyalty", "buyback", "discount", "market share", "e-commerce", "shoppers"],
         risk_kw=["margin", "competition", "political", "scrutiny", "supply"],
         end_price=119.6, outcome="A classic defensive winner: shoppers traded down to its discount stores. Up about 15%."),
    dict(ticker="ATD", name="Alimentation Couche-Tard", sector="Cons. Staples", price=53.00, pe=17, dy=0.8,
         overview="One of the world's largest convenience-store and fuel retailers (Circle K, Couche-Tard), with about 14,000 stores in 25+ countries.",
         dev=["Fuel margins have been strong through the pandemic",
              "Its bid for French grocer Carrefour was blocked by France (Jan 2021)",
              "Rolling out EV fast-chargers at stations",
              "Active share buybacks; history of successful acquisitions"],
         risks=["Long-term shift to electric vehicles reduces fuel sales",
                "Fuel margins can swing with oil prices",
                "Declining tobacco sales",
                "Risk of overpaying for a big acquisition"],
         macro=[("oil", "Fuel volumes and margins depend on oil price moves."),
                ("cad", "Most profit is earned in US$."),
                ("unemp", "Driving and impulse spending follow employment.")],
         kw=["fuel margin", "acquisition", "circle k", "buyback", "convenience", "ev", "consolidat", "free cash flow"],
         risk_kw=["electric", "ev", "fuel", "tobacco", "acquisition", "overpay"],
         end_price=59.5, outcome="Fuel margins stayed unusually high amid oil volatility. The stock rose about 12%."),
    dict(ticker="DOL", name="Dollarama", sector="Cons. Discr.", price=63.30, pe=30, dy=0.3,
         overview="Canada's largest dollar-store chain (~1,400 stores) selling items at fixed prices up to $4. Owns a stake in Dollarcity in Latin America.",
         dev=["Steady new store openings toward a long-term target of ~2,000 Canadian stores",
              "Dollarcity (Latin America) expanding quickly",
              "Ocean freight costs surged in 2021",
              "Consistent buybacks"],
         risks=["Shipping and freight costs",
                "A weaker loonie raises import costs",
                "Fixed price points limit how much cost it can pass on",
                "Premium valuation"],
         macro=[("cpi", "In inflationary times, shoppers 'trade down' to dollar stores."),
                ("cad", "Imports are paid in US$ - a weak loonie raises costs."),
                ("unemp", "Value retailers often gain share in weaker economies.")],
         kw=["trade down", "store", "dollarcity", "value", "buyback", "same-store", "price point", "growth"],
         risk_kw=["freight", "shipping", "currency", "loonie", "valuation", "cost"],
         end_price=79.2, outcome="Inflation drove shoppers to value stores. Up about 25% - one of the TSX's best large caps."),
    dict(ticker="CTC.A", name="Canadian Tire", sector="Cons. Discr.", price=181.50, pe=11, dy=2.9,
         overview="Retailer of auto, hardware, home and sports goods (Canadian Tire, Sport Chek, Mark's) with the Triangle loyalty program and a credit-card bank.",
         dev=["Record 2021 sales as Canadians spent on home & outdoor products",
              "Triangle Rewards loyalty program growing",
              "Strong e-commerce growth",
              "Raised its dividend and bought back shares"],
         risks=["Pandemic spending boom on home goods could fade",
                "Supply-chain delays and freight costs",
                "Credit-card losses if unemployment rises",
                "Higher rates hit big-ticket purchases"],
         macro=[("unemp", "Discretionary spending is sensitive to jobs."),
                ("rate", "Higher rates hurt housing-related spending and its credit card book."),
                ("cpi", "Inflation squeezes consumers' discretionary budgets.")],
         kw=["loyalty", "triangle", "e-commerce", "dividend", "buyback", "cheap", "valuation", "brand"],
         risk_kw=["normaliz", "fade", "credit", "supply", "consumer", "recession"],
         end_price=141.0, outcome="The pandemic spending boom faded and inflation squeezed budgets. Down about 22%."),
    dict(ticker="BCE", name="BCE Inc.", sector="Telecom", price=65.80, pe=21, dy=5.3,
         overview="Canada's largest telecom company: Bell wireless, fibre internet, TV and Bell Media (CTV, Crave).",
         dev=["Accelerated spending on fibre-to-the-home and 5G networks",
              "Raised its dividend 5% in early 2021 (13th straight year of 5%+ increases)",
              "Wireless subscriber growth recovering",
              "Media advertising rebounding"],
         risks=["High capital spending and debt",
                "Regulatory pressure on prices (wholesale internet)",
                "Rising rates hurt high-dividend stocks",
                "Cord-cutting in TV"],
         macro=[("rate", "Bond-proxy stock - sensitive to interest rates."),
                ("y10", "Valuation tied to long-term yields."),
                ("cpi", "Some pricing power to raise plan prices with inflation.")],
         kw=["dividend", "fibre", "5g", "wireless", "subscriber", "defensive", "arpu", "free cash flow"],
         risk_kw=["debt", "capex", "regulat", "interest rate", "cord"],
         end_price=59.5, outcome="Rising rates hurt dividend stocks. The dividend grew again, but the shares fell about 10%."),
    dict(ticker="RCI.B", name="Rogers Communications", sector="Telecom", price=60.20, pe=20, dy=3.3,
         overview="Canada's largest wireless carrier, plus cable and media (Sportsnet, Toronto Blue Jays).",
         dev=["Agreed in March 2021 to buy Shaw Communications for ~$26B (incl. debt)",
              "Deal under review by Competition Bureau, CRTC and ISED",
              "Boardroom fight within the controlling family in late 2021, resolved in court",
              "Wireless roaming revenue recovering as travel resumes"],
         risks=["Regulators could block the Shaw deal or demand big concessions",
                "Governance concerns from the family dispute",
                "Debt would rise sharply after the deal",
                "Rising rates"],
         macro=[("rate", "Highly levered - rate hikes raise financing costs for the Shaw deal."),
                ("cpi", "Ability to raise prices with inflation."),
                ("unemp", "Wireless is mostly a must-have, so demand is steady.")],
         kw=["shaw", "merger", "synerg", "wireless", "5g", "cable", "subscriber", "scale"],
         risk_kw=["competition bureau", "regulat", "governance", "family", "debt", "block"],
         end_price=63.3, outcome="Despite a nationwide network outage in July, the stock edged up about 5% as the Shaw deal moved toward approval."),
    dict(ticker="REI.UN", name="RioCan REIT", sector="Real Estate", price=22.90, pe=14, dy=4.5,
         overview="One of Canada's largest REITs: grocery-anchored shopping centres in major cities, increasingly adding apartments ('RioCan Living') on its sites.",
         dev=["Occupancy and rent collection recovering after COVID",
              "Building mixed-use residential towers on retail land",
              "Cut its distribution by a third in late 2020, now rebuilding",
              "Units trade below estimated net asset value"],
         risks=["Rising rates raise borrowing costs and cap rates",
                "E-commerce pressure on retail tenants",
                "Tenant bankruptcies in a slowdown",
                "Construction cost inflation on developments"],
         macro=[("rate", "REITs are hurt by higher rates: costlier debt and lower property values."),
                ("y10", "Distribution yields compete with bond yields."),
                ("unemp", "Retail tenants depend on consumer spending.")],
         kw=["nav", "net asset value", "occupancy", "residential", "development", "grocery", "distribution", "ffo", "discount"],
         risk_kw=["interest rate", "cap rate", "e-commerce", "tenant", "construction"],
         end_price=21.2, outcome="Operations improved, but higher rates pushed down REIT valuations. Down about 7%."),
    dict(ticker="AP.UN", name="Allied Properties REIT", sector="Real Estate", price=44.00, pe=16, dy=3.9,
         overview="Owner of urban 'workspace' offices in Toronto, Montreal, Vancouver and other Canadian cities, much of it in converted heritage buildings.",
         dev=["Agreed to sell its urban data centre portfolio for ~$1.35B (Dec 2021)",
              "Large development pipeline of new urban offices",
              "Offices still mostly empty as work-from-home continues",
              "Strong balance sheet with low leverage"],
         risks=["Remote/hybrid work may permanently reduce office demand",
                "Rising interest rates",
                "Development cost overruns",
                "Tenants shrinking their space at lease renewal"],
         macro=[("rate", "Rate increases hit REIT valuations and refinancing costs."),
                ("unemp", "Office demand follows white-collar employment."),
                ("y10", "Distribution yield competes with bond yields.")],
         kw=["data centre", "sale", "nav", "development", "occupancy", "balance sheet", "discount", "heritage"],
         risk_kw=["work from home", "remote", "hybrid", "interest rate", "office demand", "vacanc"],
         end_price=25.8, outcome="Hybrid work and rising rates crushed office REITs. Down about 41%."),
]

# ------------------------------------------------------------------
#  QUIZ BANK: (question, options, correct index, explanation)
# ------------------------------------------------------------------
QUIZ = {
    "Energy": [
        ("What does 'WTI' stand for?", ["West Texas Intermediate", "Western Trade Index", "World Tanker Indicator", "Weighted Total Inventory"], 0,
         "WTI is a light, sweet crude delivered in Cushing, Oklahoma - the main North American oil benchmark. 'Oil is $80' usually means WTI. Canadian heavy oil is priced at a discount to it."),
        ("An 'upstream' energy company mainly...", ["Explores for and produces oil & gas", "Refines crude into gasoline", "Operates gas stations", "Builds wind farms"], 0,
         "Upstream finds and pumps oil & gas, midstream moves it (pipelines), downstream refines and sells it. Upstream profits swing the most with commodity prices."),
        ("The WCS-WTI 'differential' is...", ["The discount on Canadian heavy crude vs WTI", "The gap between gas and oil prices", "A tax on oil exports", "The spread between two oil ETFs"], 0,
         "Western Canadian Select is heavier and must travel far by pipeline, so it sells below WTI. When pipelines are full the discount widens, cutting Canadian producers' revenue."),
        ("An oil producer's 'netback' is...", ["Price received minus royalties, operating & transport costs", "Total barrels produced per day", "Cash returned to shareholders", "The oil price minus the CAD"], 0,
         "Netback is the profit per barrel after field-level costs. A producer with a higher netback earns more on every barrel at the same oil price."),
        ("A 'barrel of oil equivalent' (BOE) is...", ["A unit converting gas into oil-energy terms (about 6,000 cubic feet = 1 barrel)", "A barrel holding 100 litres", "The oil price in euros", "A futures contract for 1,000 barrels"], 0,
         "BOE lets producers with both oil and gas report total output on one basis. Roughly 6 thousand cubic feet (mcf) of gas holds the energy of one barrel of oil."),
        ("Pipeline (midstream) companies mostly earn...", ["Fee-based tolls for moving and storing energy", "Profits that move one-for-one with oil prices", "Royalties from governments", "Retail gasoline margins"], 0,
         "Pipelines charge tolls under long-term contracts, so their cash flow depends on volumes more than prices - that's why they behave more like utilities than oil producers."),
        ("The 'crack spread' measures...", ["The margin between crude oil and the refined products made from it", "Damage to pipelines", "The cost gap between two oil sands mines", "The spread between Brent and WTI"], 0,
         "Refiners buy crude and sell gasoline and diesel. When product prices rise faster than crude, the crack spread widens and refiners earn more."),
        ("In Canada, an oil & gas 'royalty' is usually...", ["A share of production revenue paid to the resource owner, often the province", "A dividend paid to preferred shareholders", "A fee charged by pipelines", "A tax on retail gasoline"], 0,
         "Provinces own most subsurface resources, so producers pay royalties (e.g., Alberta crown royalties). Royalty rates often rise as prices rise."),
        ("Oil sands 'SAGD' production uses...", ["Steam injected underground to make bitumen flow to a well", "Open-pit trucks and shovels", "Offshore drilling platforms", "Hydraulic fracturing of shale"], 0,
         "Steam-Assisted Gravity Drainage is used for deeper oil sands deposits; shallow deposits are mined. Natural gas to make steam is a key cost."),
        ("A field's 'decline rate' is...", ["How fast production falls each year without new investment", "The fall in oil prices", "A share-price drop after earnings", "A drop in reserves from accounting changes"], 0,
         "Shale wells decline fast, so producers must keep drilling just to stay flat. Oil sands decline slowly, needing less sustaining capital."),
        ("'Proved reserves' (1P) are quantities...", ["Reasonably certain (90%+) to be recovered economically", "Of all oil in the ground", "Already sold forward", "Held by the government"], 0,
         "2P adds 'probable' reserves (50% likely). In Canada, NI 51-101 requires reserves to be evaluated by qualified independent evaluators."),
        ("Why do producers 'hedge' future production?", ["To lock in prices and protect cash flow from price drops", "To avoid paying royalties", "To increase production", "To raise their beta"], 0,
         "Hedging (e.g., selling futures) provides cash-flow certainty for budgets and debt payments - but gives up the upside if prices rise."),
        ("Brent crude is...", ["The international oil benchmark from the North Sea", "A Canadian heavy oil blend", "A US natural gas hub", "An OPEC production quota"], 0,
         "Brent prices most of the world's seaborne oil; WTI is the North American benchmark. They usually trade within a few dollars of each other."),
        ("Henry Hub and AECO are benchmark prices for...", ["Natural gas (US and Alberta)", "Crude oil", "Uranium", "Electricity"], 0,
         "Henry Hub (Louisiana) is the US gas benchmark; AECO is Alberta's. AECO often trades at a discount because of pipeline constraints."),
        ("A producer's free cash flow equals...", ["Operating cash flow minus capital expenditures", "Revenue minus royalties", "Net income plus dividends", "Cash on the balance sheet"], 0,
         "Free cash flow is what's left after reinvesting in the business - the money available for dividends, buybacks and debt repayment."),
        ("A 'breakeven' oil price is...", ["The price needed to cover all costs (often including sustaining capital and dividends)", "The highest price ever recorded", "The price at which OPEC cuts output", "The futures price one year out"], 0,
         "A low breakeven means a producer stays profitable even in a price crash - a key resilience measure."),
        ("OPEC+ is...", ["OPEC plus allied exporters like Russia that coordinate oil output", "A Canadian pipeline regulator", "An oil price index", "A US strategic oil reserve"], 0,
         "When OPEC+ cuts production, prices tend to rise; when it opens the taps (as in 2014 and 2020), prices can collapse."),
        ("A 'takeaway capacity' problem means...", ["Not enough pipeline or rail capacity to move production to market", "Too many buyers", "Refineries running at full capacity", "A tanker shortage in Asia"], 0,
         "When Canadian production outgrows export pipelines, oil backs up and the WCS discount widens - as happened in late 2018."),
        ("Why is Canadian energy sensitive to the loonie?", ["Oil is priced in US$ while most costs are in C$", "Pipelines are paid in euros", "Royalties are set in US$", "Canadian oil can't be exported"], 0,
         "A weaker Canadian dollar means each US$ barrel converts into more C$, lifting margins for Canadian producers."),
        ("A 'reserve life index' (R/P) is...", ["Reserves divided by annual production - years of output left", "The age of the oldest well", "Years until debt matures", "Years since the last discovery"], 0,
         "A 10-year reserve life means the company can produce at today's rate for about 10 years without adding reserves. Oil sands often exceed 25 years."),
    ],
    "Materials": [
        ("In gold mining, 'AISC' stands for...", ["All-In Sustaining Cost", "Average Industry Sales Cost", "Annual Inventory Stock Count", "Asset Impairment Special Charge"], 0,
         "AISC is the full cost to produce an ounce, including the capital needed to keep mines running. Margin per ounce = gold price minus AISC."),
        ("Mineral 'reserves' differ from 'resources' because reserves are...", ["Economically mineable today", "Always larger", "Not yet discovered", "Owned by the government"], 0,
         "Resources are minerals known to exist; reserves are the subset proven economic to extract at current prices and costs."),
        ("Potash is mainly used as...", ["Fertilizer", "Battery material", "Construction aggregate", "Jet fuel additive"], 0,
         "Potash supplies potassium, one of three main crop nutrients. Canada has the world's largest reserves, mostly in Saskatchewan."),
        ("Copper is nicknamed 'Dr. Copper' because...", ["Its price is seen as a signal of global economic health", "It is used in medicine", "It is the most expensive metal", "Doctors invented copper mining"], 0,
         "Copper is used in construction, wiring and manufacturing, so rising copper prices often signal strong growth - and falling prices a slowdown."),
        ("A 'streaming' company (e.g., Wheaton Precious Metals) mainly...", ["Pays upfront for the right to buy future metal at a fixed low price", "Operates its own mines", "Streams mining videos", "Insures mines against collapse"], 0,
         "Streaming and royalty companies finance miners in exchange for a cut of production. They avoid most operating-cost risk, so investors often pay higher multiples for them."),
        ("'Grade' in mining refers to...", ["The concentration of metal in the ore (e.g., grams per tonne)", "The mine's credit rating", "The slope of the open pit", "The quality of management"], 0,
         "Higher grade means more metal per tonne of rock processed - usually lower cost per ounce or pound."),
        ("A junior 'explorer' mining stock is risky because...", ["It usually has no revenue and depends on discoveries and new financing", "It pays very high dividends", "It is government-owned", "It only mines gold"], 0,
         "Explorers burn cash and frequently issue new shares, diluting owners. Many never build a mine. The TSX Venture Exchange lists hundreds of them."),
        ("'Strip ratio' in open-pit mining is...", ["Tonnes of waste rock moved per tonne of ore", "The ratio of gold to silver", "Price to book value", "Hours of production per day"], 0,
         "A higher strip ratio means more rock to move for the same ore, which raises costs."),
        ("Steelmaking (metallurgical) coal is used to...", ["Make coke for blast furnaces that produce steel", "Generate electricity in homes", "Heat greenhouses", "Fuel cars"], 0,
         "Met coal prices follow steel demand, especially from Asia - very different drivers from thermal coal used in power plants."),
        ("Why do gold miners' shares often move more than gold itself?", ["Operating leverage: costs are mostly fixed, so margins swing with price", "They hold more gold than central banks", "They are regulated utilities", "They pay no taxes"], 0,
         "If AISC is $1,200 and gold is $1,500, margin is $300. A 10% rise in gold to $1,650 lifts margin 50% to $450."),
        ("Which country is the largest consumer of most industrial metals?", ["China", "Canada", "Brazil", "Germany"], 0,
         "China consumes roughly half of the world's copper and steel, so its construction and manufacturing cycle drives metal prices."),
        ("Uranium is primarily used for...", ["Fuel for nuclear power plants", "Fertilizer", "Steel alloys", "Battery cathodes"], 0,
         "Saskatchewan's Athabasca Basin hosts some of the world's richest uranium deposits; Cameco is one of the largest producers."),
        ("'Sustaining capex' differs from 'growth capex' because it...", ["Keeps existing operations running rather than expanding them", "Is paid by governments", "Is never disclosed", "Only applies to oil companies"], 0,
         "Sustaining capex is unavoidable; growth capex is optional. Investors subtract sustaining capex to judge true free cash flow."),
        ("Demand for lithium, nickel and cobalt is driven largely by...", ["Electric vehicle batteries", "Jewellery", "Construction concrete", "Paper making"], 0,
         "Battery metals are a bet on EV adoption - their prices boomed and crashed as supply and demand expectations shifted."),
        ("A mine's NPV (net present value) is...", ["The value today of all its future cash flows, discounted", "Its total revenue to date", "The price of its shares", "The tonnes of ore mined"], 0,
         "Analysts build mine-by-mine NPVs and add them up to get a miner's net asset value (NAV)."),
        ("'Price-to-NAV' is most commonly used to value...", ["Mining companies", "Banks", "Software firms", "Restaurants"], 0,
         "Miners' value lies in their deposits. P/NAV below 1.0x means the market values them below the estimated worth of their mines."),
        ("One tonne of ore grading 2 g/t gold contains...", ["2 grams of gold", "2 ounces of gold", "2 kilograms of gold", "20 grams of gold"], 0,
         "Grams per tonne is the standard grade unit. One troy ounce is about 31.1 grams, so 2 g/t is roughly 1/16 of an ounce per tonne."),
        ("Nitrogen fertilizer makers are exposed to natural gas because...", ["Natural gas is the main feedstock for making ammonia", "They sell gas to homes", "Potash is made from gas", "Gas is used to ship potash"], 0,
         "Ammonia is made from natural gas, so gas prices are the biggest cost for nitrogen producers. Cheap North American gas has been an advantage."),
        ("Why can a strong US dollar hurt commodity prices?", ["Commodities are priced in US$, so they get pricier for other buyers", "The US bans exports when the dollar is strong", "Miners must pay taxes in US dollars", "It doesn't - they're unrelated"], 0,
         "A rising US$ makes metals more expensive in other currencies, which can reduce demand and push US$ prices down."),
        ("Gold historically tends to do well when...", ["Real (inflation-adjusted) interest rates are low or falling", "Real interest rates are rising quickly", "Stock markets are calm", "The US dollar is soaring"], 0,
         "Gold pays no interest. When real yields are low, the opportunity cost of holding gold is low, so demand rises."),
    ],
    "Financials": [
        ("A bank's CET1 ratio measures...", ["Core equity capital vs risk-weighted assets", "Cash vs deposits", "Earnings vs share price", "Loans vs mortgages"], 0,
         "Common Equity Tier 1 is a bank's highest-quality capital - the cushion that absorbs losses. Capital above the regulatory minimum can fund dividends and buybacks."),
        ("Net interest margin (NIM) is...", ["Interest earned minus interest paid, relative to earning assets", "Fees divided by expenses", "Dividends divided by price", "Loan losses vs total loans"], 0,
         "Banks borrow short (deposits) and lend long (loans). NIM is the spread they keep; it usually widens when rates rise."),
        ("At a bank, 'PCL' stands for...", ["Provision for Credit Losses", "Primary Capital Limit", "Prime Credit Line", "Profit & Cash Ledger"], 0,
         "PCLs are money set aside today for loans expected to go bad. They jump at the start of recessions - a big swing factor in bank earnings."),
        ("An insurer's 'combined ratio' above 100% means...", ["It lost money on underwriting", "It is very profitable", "Its stock is overvalued", "It holds too much cash"], 0,
         "Combined ratio = (claims + expenses) / premiums. Above 100%, the insurer relies on investment income to make a profit."),
        ("Canada's 'Big Six' are...", ["Its six largest banks", "Its six largest pension funds", "Six provinces with stock exchanges", "Its six largest insurers"], 0,
         "RBC, TD, Scotiabank, BMO, CIBC and National Bank dominate Canadian banking and make up a large share of the TSX."),
        ("OSFI is...", ["Canada's federal regulator of banks and insurers", "The Ontario stock exchange", "A credit rating agency", "A bank lobby group"], 0,
         "The Office of the Superintendent of Financial Institutions sets capital rules - e.g., it froze bank dividend hikes in 2020 and lifted the freeze in November 2021."),
        ("A bank's 'efficiency ratio' is...", ["Non-interest expenses / revenue (lower is better)", "Loans / deposits", "Branches per city", "Profit / employees"], 0,
         "An efficiency ratio of 55% means the bank spends 55 cents to earn each dollar of revenue."),
        ("Return on equity (ROE) is...", ["Net income / shareholders' equity", "Revenue / assets", "Dividends / price", "Debt / equity"], 0,
         "ROE shows how much profit a company earns on shareholders' money. Canadian banks have long targeted mid-teens ROE."),
        ("Why do banks generally like a 'steep' yield curve?", ["They borrow short-term cheaply and lend long-term at higher rates", "It lowers their taxes", "It reduces loan demand", "It raises their beta"], 0,
         "A steep curve widens the gap between deposit costs and loan yields, boosting net interest margin."),
        ("An 'inverted' yield curve (short rates above long rates) is often seen as...", ["A warning sign of recession", "A sign of booming growth", "A sign inflation is zero", "Irrelevant for stocks"], 0,
         "Inversions have preceded many US recessions. They squeeze bank margins and signal markets expect rate cuts ahead."),
        ("CMHC mortgage insurance means...", ["The lender is protected if an insured borrower defaults", "The house is insured against fire", "The bank pays no interest", "The mortgage can't be sold"], 0,
         "In Canada, mortgages with less than 20% down must be insured. That lowers banks' risk on those loans."),
        ("Price-to-book (P/B) suits banks because...", ["Their assets and liabilities are mostly financial and carried near market value", "Banks have no earnings", "Book value is always zero", "Regulators require it"], 0,
         "A bank's book value is a decent estimate of what it's worth. Banks earning high ROE deserve P/B well above 1.0x."),
        ("A wealth management business mainly earns...", ["Fees based on client assets under management", "Interest on mortgages", "Insurance premiums", "Only trading commissions"], 0,
         "Fees are a % of assets, so revenue rises with markets and falls when markets drop."),
        ("'AUM' stands for...", ["Assets Under Management", "Average Unit Margin", "Annual Underwriting Multiple", "Asset Utilization Measure"], 0,
         "AUM is the total market value of money a firm manages for clients - the base for its fees."),
        ("The pool of premiums an insurer invests before paying claims is called...", ["The float", "The reserve ratio", "The spread", "The premium base"], 0,
         "Insurers earn investment income on the float. Well-run insurers can profit from both underwriting and the float."),
        ("Why can rising interest rates help life insurers?", ["They earn more on the bonds backing long-term policies", "Policyholders pay less", "Claims disappear", "They stop paying taxes"], 0,
         "Life insurers hold long-dated liabilities matched with bonds; higher yields improve the return on new investments."),
        ("A 'non-performing loan' is...", ["A loan where the borrower has stopped paying (typically 90+ days)", "A loan with a low rate", "A loan to the government", "A loan the bank sold"], 0,
         "Rising non-performing loans are an early warning that credit losses - and PCLs - are coming."),
        ("Bank 'leverage' means...", ["Funding far more assets than equity by using deposits and debt", "Lending only to big companies", "Holding only cash", "Paying high dividends"], 0,
         "A bank with 20x leverage loses about 5% of its equity for every 1% drop in asset values - why capital rules matter."),
        ("A 'bank run' happens when...", ["Many depositors withdraw at once, fearing the bank will fail", "A bank opens branches quickly", "Interest rates hit zero", "A bank buys back stock"], 0,
         "Banks keep only a fraction of deposits as cash. Silicon Valley Bank's 2023 collapse in the US was a modern, very fast bank run."),
        ("Capital-markets revenue (trading & underwriting) tends to be...", ["Volatile - rising with deal activity and market swings", "Perfectly stable", "Set by the provinces", "Guaranteed by the government"], 0,
         "Investors value steadier retail banking earnings more highly than volatile trading profits."),
    ],
    "Industrials": [
        ("A railway's 'operating ratio' is...", ["Operating expenses / revenue (lower is better)", "Trains on time / total trains", "Revenue / employees", "Debt / EBITDA"], 0,
         "An operating ratio of 60% means 60 cents of every revenue dollar goes to running the railway. Canada's railways are among North America's most efficient."),
        ("A company's 'backlog' is...", ["Orders received but not yet delivered", "Unpaid bills", "Cancelled shipments", "Excess inventory"], 0,
         "Backlog is future revenue already signed. A falling backlog can warn of a slowdown before it hits sales."),
        ("For an airline, 'load factor' is...", ["% of available seats that are filled", "Weight of cargo carried", "Fuel used per flight", "Planes in service"], 0,
         "A plane costs almost the same to fly full or half-empty, so small changes in load factor cause big swings in profit."),
        ("Why are railways said to have a 'moat'?", ["Building a competing rail network is nearly impossible", "They are government-owned", "They don't need fuel", "They have no unions"], 0,
         "Rights-of-way, terminals and track took over a century to build. That makes CN and CP near-duopolies with pricing power."),
        ("Intermodal shipping means...", ["Moving containers between ships, trains and trucks without unloading the cargo", "Shipping only within Canada", "Air freight", "Pipelines"], 0,
         "Intermodal volumes track imports and consumer demand - a useful real-time economic indicator for railways."),
        ("For airlines, 'CASM' measures...", ["Cost per available seat mile", "Customer satisfaction", "Cargo per aircraft", "Cash on hand"], 0,
         "Comparing revenue per seat mile (RASM) with cost per seat mile (CASM) shows whether an airline makes money on each unit of capacity."),
        ("Why are airlines very sensitive to fuel prices?", ["Fuel is one of their largest costs and hard to pass on quickly", "They are paid in fuel", "Planes run on electricity", "Fuel is tax-free"], 0,
         "Jet fuel can be a quarter or more of airline costs. Fare increases often lag fuel spikes, squeezing margins."),
        ("Industrials are 'cyclical' because...", ["Demand for equipment, transport and construction follows the economy", "They only operate in summer", "Regulators set their prices", "They pay fixed dividends"], 0,
         "When the economy slows, companies delay equipment purchases and ship less freight, so industrial earnings fall faster than GDP."),
        ("A 'book-to-bill' ratio above 1 means...", ["New orders exceed what was billed - the backlog is growing", "Too much debt", "Bills exceed revenue", "Sales are falling"], 0,
         "Book-to-bill above 1 points to future revenue growth; below 1 means the backlog is shrinking."),
        ("Waste-management companies are seen as defensive because...", ["Garbage is collected in any economy, often under long contracts", "They have no costs", "They are government-owned", "They benefit from recessions"], 0,
         "Steady, contracted demand plus landfills that are hard to replicate give waste companies utility-like stability."),
        ("Industrial companies often report EBITDA margin because...", ["It shows operating profitability before financing and depreciation choices", "It is required by law", "It includes taxes", "It equals free cash flow"], 0,
         "EBITDA lets you compare operating performance across companies with different debt and asset ages - but it ignores real capex needs."),
        ("A fixed-price construction contract is risky for the contractor because...", ["Cost overruns come out of the contractor's profit", "The client can't cancel", "Prices rise automatically", "It has no deadline"], 0,
         "Losses on lump-sum fixed-price projects led SNC-Lavalin (now AtkinsRealis) to exit that type of contract in 2019."),
        ("Operating leverage means...", ["A small change in sales causes a bigger change in profit because many costs are fixed", "Using more debt", "Hiring more workers", "Paying higher dividends"], 0,
         "High operating leverage makes profits soar in upturns and collapse in downturns - a hallmark of cyclicals."),
        ("Railway 'carloads' are...", ["Units of freight shipped - a key volume indicator", "Passenger counts", "Fuel tanks filled", "Railcars purchased"], 0,
         "Railways publish weekly carload data, giving analysts an early read on revenue and the economy."),
        ("Aircraft makers record future deliveries as...", ["Firm orders in their backlog", "Monthly subscriptions", "Passenger miles", "Same-store sales"], 0,
         "A large firm-order backlog provides years of revenue visibility - if customers don't cancel."),
        ("Why can a weak loonie help Canadian industrial exporters?", ["Their US$ revenue converts into more C$ while many costs are in C$", "It lowers interest rates", "It reduces tariffs", "It doesn't affect them"], 0,
         "Exporters such as railways and manufacturers see a margin boost when the Canadian dollar falls."),
        ("A tariff is...", ["A tax on imported goods", "A railway fee", "A loan rate", "A dividend"], 0,
         "Tariffs raise costs for importers and can reduce trade volumes - a risk for trade-dependent industrials."),
        ("'Capex intensity' is...", ["Capital spending as a % of revenue", "The number of factories", "Debt / equity", "Inventory turnover"], 0,
         "High capex intensity means more of each revenue dollar must be reinvested, leaving less free cash flow."),
        ("A Purchasing Managers' Index (PMI) above 50 signals...", ["Manufacturing activity is expanding", "Manufacturing is shrinking", "Inflation is above 5%", "Unemployment is falling"], 0,
         "PMI surveys are released monthly and are one of the earliest signals of the industrial cycle turning."),
        ("Trucking companies are hurt most when...", ["Freight volumes fall and there is excess truck capacity", "Fuel prices fall", "The economy grows", "Interest rates fall"], 0,
         "Trucking is fragmented and competitive; when freight weakens, rates drop quickly."),
    ],
    "Info Tech": [
        ("ARR stands for...", ["Annual Recurring Revenue", "Average Rate of Return", "Adjusted Revenue Run-rate", "Asset Return Ratio"], 0,
         "ARR is the yearly value of subscription contracts. Software companies are often valued on how fast ARR grows."),
        ("The 'Rule of 40' says a healthy software company's...", ["Growth % + profit margin % is at least 40", "P/E is under 40", "Churn is under 40%", "Customer count is 40+"], 0,
         "A firm growing 30% with a 10% margin passes, as does one growing 10% with a 30% margin."),
        ("Why do high-growth tech stocks often fall when rates rise?", ["Most of their value is in distant cash flows, discounted more heavily", "They hold lots of bonds", "They pay high dividends", "Higher rates raise their taxes"], 0,
         "A stock is worth its discounted future cash flows. Growth firms earn most profits far in the future, so a higher discount rate shrinks their value most."),
        ("GMV stands for...", ["Gross Merchandise Volume", "Gross Margin Value", "Global Market Valuation", "Growth Momentum Variable"], 0,
         "GMV is the total value of goods sold through a platform. Revenue = GMV x take rate."),
        ("For a SaaS company, 'churn' is...", ["The % of customers or revenue lost over a period", "New customers added", "Server downtime", "Price increases"], 0,
         "Low churn means customers stay for years, which makes every new customer more valuable."),
        ("Net revenue retention (NRR) above 100% means...", ["Existing customers spend more this year than last, even after losses", "No customers left", "Revenue fell", "The firm has 100 customers"], 0,
         "NRR of 120% means the same customer group pays 20% more than a year ago - growth even with zero new customers."),
        ("SaaS stands for...", ["Software as a Service", "Sales and Accounting Software", "Secure Application Storage System", "Systems and Analytics Services"], 0,
         "SaaS is sold by subscription and delivered over the internet, creating recurring revenue."),
        ("Why are software gross margins often 70-90%?", ["Selling another copy costs almost nothing once it's built", "They pay no salaries", "They have no competition", "Governments subsidise them"], 0,
         "Most software costs are upfront (development). Each extra customer adds little cost, so margins scale up."),
        ("Customer acquisition cost (CAC) is...", ["Sales & marketing spend needed to win one new customer", "The cost of buying a competitor", "The price customers pay", "Server costs"], 0,
         "A common rule: a customer's lifetime value (LTV) should be at least 3x CAC."),
        ("Stock-based compensation matters to tech investors because...", ["It is a real cost that dilutes shareholders, even though it isn't cash", "It is always tax-free", "It permanently boosts free cash flow", "It is illegal in Canada"], 0,
         "Many tech firms report 'adjusted' profits excluding stock comp - careful analysts add it back as a cost."),
        ("A 'vertical market software' company sells...", ["Specialized software for one industry (e.g., dental clinics)", "Software for every industry", "Only hardware", "Video games"], 0,
         "Niche, mission-critical software is sticky and hard to replace - the model behind Constellation Software."),
        ("A platform's 'take rate' is...", ["The % of transaction value it keeps as revenue", "The % of users who log in", "Its tax rate", "Its hiring rate"], 0,
         "Raising the take rate grows revenue without more transactions - but too high a rate can drive users away."),
        ("EV/Sales is often used for tech firms that...", ["Grow fast but have little or no profit yet", "Pay large dividends", "Own lots of real estate", "Are banks"], 0,
         "With no earnings, P/E is meaningless, so analysts compare value to revenue - adjusting for growth and expected margins."),
        ("Semiconductor stocks are considered cyclical because...", ["Chip demand swings with inventory cycles and electronics demand", "Chips are regulated like utilities", "Prices never change", "They sell only to governments"], 0,
         "Chipmakers alternate between shortages and gluts, so earnings can swing sharply."),
        ("'Moore's Law' observes that...", ["Transistors on a chip roughly double about every two years", "Software prices fall 50% a year", "Tech stocks double every decade", "Internet users double yearly"], 0,
         "This steady progress drove computing costs down for decades, though the pace has slowed."),
        ("Recurring revenue is valued more highly than one-time sales because...", ["It is more predictable", "It is taxed less", "It has no costs", "It can't be lost"], 0,
         "Predictable revenue lowers risk, so investors pay higher multiples for it."),
        ("Why might a cash-generating tech company still show a GAAP loss?", ["Large non-cash charges like stock comp or acquisition amortization", "It has no revenue", "Its taxes are negative", "GAAP ignores revenue"], 0,
         "Compare GAAP earnings with free cash flow to understand what's really happening."),
        ("'Cloud computing' means...", ["Renting computing power and storage over the internet", "Weather forecasting software", "Wireless phones", "Storing data on paper"], 0,
         "Cloud providers turn IT from a one-time purchase into an ongoing subscription."),
        ("A 'network effect' happens when...", ["A product becomes more valuable as more people use it", "A company's network goes down", "Employees network at events", "Costs rise with users"], 0,
         "Marketplaces and social platforms benefit: more buyers attract more sellers, and vice versa."),
        ("'TAM' stands for...", ["Total Addressable Market", "Technology Asset Multiple", "Trailing Annual Margin", "Tax-Adjusted Margin"], 0,
         "TAM is the maximum revenue opportunity if a company captured its entire market. Be sceptical of very large TAM claims."),
    ],
    "Utilities": [
        ("A utility's 'rate base' is...", ["The regulated asset value on which it earns an allowed return", "Its interest rate on debt", "Its customer count", "Its dividend payout"], 0,
         "Growing the rate base through capital spending is how regulated utilities grow earnings and dividends."),
        ("Utilities are called 'bond proxies' because...", ["Their stable dividends make them sensitive to interest rates", "They issue lots of bonds", "They are owned by governments", "They have no stock price"], 0,
         "When bond yields rise, a utility's dividend looks less attractive, so its share price tends to fall - like a bond."),
        ("A utility's 'allowed ROE' is set by...", ["The regulator", "The CEO", "The stock exchange", "Credit rating agencies"], 0,
         "Regulators such as the Ontario Energy Board decide what return on equity a utility may earn."),
        ("Why do utilities usually carry a lot of debt?", ["Stable regulated cash flows can safely support it to fund big infrastructure", "They are unprofitable", "Regulators forbid equity", "They pay no interest"], 0,
         "Predictable cash flows let utilities borrow cheaply - but that debt makes them sensitive to interest rates."),
        ("A 'rate case' is...", ["A utility's formal request to the regulator to set customer rates", "A lawsuit about interest rates", "A bond issue", "A dividend announcement"], 0,
         "Rate case outcomes determine revenue and allowed returns for years, so analysts follow them closely."),
        ("'Regulatory lag' hurts utilities because...", ["Costs rise before the regulator approves higher rates", "Regulators pay late", "Customers pay late", "Power plants age"], 0,
         "In periods of high inflation, utilities may under-earn until new rates are approved."),
        ("Power 'transmission' refers to...", ["High-voltage lines carrying electricity long distances", "Local lines to homes", "Power generation", "Billing customers"], 0,
         "Distribution covers the local network to homes and businesses. Hydro One owns most of Ontario's transmission grid."),
        ("A payout ratio of 70% means...", ["70% of earnings are paid out as dividends", "70% of customers pay on time", "70% of debt is repaid", "The dividend grew 70%"], 0,
         "Utilities typically pay out 60-80% of earnings, keeping the rest to fund growth."),
        ("Independent power producers differ from regulated utilities because they...", ["Sell power under contracts or in markets instead of earning a regulated return", "Are government-owned", "Only distribute gas", "Don't generate electricity"], 0,
         "Companies like Brookfield Renewable sign long-term contracts; their returns depend on contract prices rather than a regulator."),
        ("A 'PPA' is...", ["A Power Purchase Agreement - a long-term contract to sell electricity", "A Public Pension Account", "A price-per-ampere", "A Provincial Power Authority"], 0,
         "PPAs give power producers predictable revenue for 10-30 years."),
        ("Utilities are considered 'defensive' because...", ["People need electricity and heat in any economy", "They never borrow", "They own gold", "Their prices change daily"], 0,
         "Demand barely changes in recessions, so utility earnings are stable when cyclicals fall."),
        ("Rising bond yields usually hurt utility stocks because...", ["Income investors can get similar yields from safer bonds, and borrowing costs rise", "Customers use less power", "Regulators cut rates", "It raises taxes"], 0,
         "This is why utilities fell in 2022 even though their businesses were fine."),
        ("An allowed ROE of 9% means...", ["The regulator permits roughly a 9% return on the equity part of the rate base", "The stock must return 9%", "Customers get 9% discounts", "Dividends rise 9%"], 0,
         "A utility earning its full allowed ROE is well-run; consistently earning less suggests problems."),
        ("Why might a utility issue new shares often?", ["To fund large capital programs while keeping debt ratios in check", "To pay customers", "Because regulators require it monthly", "To lower dividends"], 0,
         "Large equity issues can dilute existing shareholders, so investors watch how growth is financed."),
        ("Rate base growth of 6% a year suggests...", ["Earnings and dividends could grow roughly in line, if returns hold", "Electricity prices will rise 6%", "Debt will fall 6%", "Customers will grow 6%"], 0,
         "Fortis has linked its dividend-growth guidance to its rate base growth."),
        ("Wildfire liability has become a major issue for...", ["Utilities whose equipment can spark fires in dry regions", "Only bank lenders", "Software firms", "Gold miners"], 0,
         "California's PG&E filed for bankruptcy in 2019 after wildfire liabilities from its equipment."),
        ("Gas utilities face 'energy transition' risk because...", ["Policies to cut emissions may reduce long-term natural gas demand", "Gas runs out next year", "They can't raise rates", "Gas is unregulated"], 0,
         "If fewer homes use gas, pipelines could become 'stranded assets' that customers no longer pay for."),
        ("Interest coverage ratio is...", ["Operating earnings (EBIT) / interest expense", "Debt / equity", "Dividends / earnings", "Cash / debt"], 0,
         "Lower coverage means less room to absorb rising interest costs or falling earnings."),
        ("Credit ratings matter to utilities because...", ["Higher ratings lower borrowing costs on their large debt", "Ratings set electricity prices", "Ratings decide dividends", "They require them to sell power"], 0,
         "A downgrade raises interest costs across billions of dollars of debt."),
        ("Hydro-electric power is valuable because...", ["Long-lived dams produce low-cost, low-emission power for decades", "It needs no water", "It's the cheapest to build", "It only works at night"], 0,
         "Quebec, BC and Manitoba rely heavily on hydro. Dams are expensive upfront but can run for a century."),
    ],
    "Cons. Staples": [
        ("Consumer staples are 'defensive' because...", ["Demand stays stable through the economic cycle", "They are government-owned", "They have no debt", "They only sell online"], 0,
         "People keep buying groceries and medicine in recessions, so staples often hold up when markets fall - but lag in strong rallies."),
        ("'Same-store sales' measures...", ["Sales growth at stores open at least a year", "Total sales across all stores", "Online sales only", "Sales of identical products"], 0,
         "It strips out growth from new store openings - the key health metric for retailers."),
        ("Gross margin is...", ["(Revenue - cost of goods sold) / revenue", "Net income / revenue", "Sales / assets", "Price / book value"], 0,
         "Grocers run thin gross margins (around 25-30%), so small cost changes have a big effect on profit."),
        ("'Private label' products are...", ["Store-owned brands (e.g., President's Choice, No Name)", "Luxury imports", "Online-only products", "Government-branded goods"], 0,
         "Private labels usually earn retailers higher margins than national brands."),
        ("Why can grocers often pass on inflation?", ["Everyone must buy food, and competitors raise prices too", "Regulators set grocery prices", "They own all the farms", "Inflation doesn't affect food"], 0,
         "Pricing power protects margins - but high food inflation in 2022-23 brought political scrutiny of grocers' profits."),
        ("'Basket size' measures...", ["The average amount spent per shopping trip", "The number of stores", "Shelf space", "Truck capacity"], 0,
         "Sales growth = traffic (number of visits) x basket size. Analysts track both."),
        ("Food and beverage brands often have strong 'moats' because...", ["Loyal customers keep buying familiar brands even when prices rise", "Brands are government monopolies", "They have no competitors", "They never advertise"], 0,
         "Brand loyalty provides pricing power - the ability to raise prices without losing many customers."),
        ("Consumer staples usually have a low beta because...", ["Their sales and profits don't swing much with the economy", "They have no shareholders", "They are bonds", "They rarely trade"], 0,
         "Beta below 1 means the stock tends to move less than the overall market."),
        ("Loyalty programs (e.g., PC Optimum, Scene+) help retailers by...", ["Encouraging repeat visits and collecting customer data", "Eliminating costs", "Raising taxes", "Replacing all advertising"], 0,
         "Data on what customers buy helps with pricing, promotions and even selling targeted ads."),
        ("Convenience stores earn much of their profit from...", ["Fuel margins plus in-store items like snacks and drinks", "Selling houses", "Interest income", "Gym memberships"], 0,
         "Fuel brings customers in; higher-margin in-store items make much of the profit. Couche-Tard (Circle K) is a global leader."),
        ("'Shrink' in retail refers to...", ["Inventory lost to theft, damage or errors", "Smaller package sizes", "Fewer stores", "Lower prices"], 0,
         "Rising shrink directly reduces margins and has become a big issue for retailers."),
        ("'Shrinkflation' is...", ["Reducing package size while keeping the price the same", "Inventory theft", "Store closures", "Falling inflation"], 0,
         "It's a hidden price increase - common when input costs rise."),
        ("Staples are sometimes called 'bond-like' because...", ["Steady cash flows and dividends make them behave like income investments", "They issue only bonds", "Governments guarantee them", "They pay fixed coupons"], 0,
         "Like utilities, staples can lag when interest rates rise sharply."),
        ("Inventory turnover for a grocer is high because...", ["Food is perishable and sells quickly", "Grocers stock few items", "They rent their inventory", "Inventory is counted yearly"], 0,
         "Fast turnover means grocers often collect cash from shoppers before paying suppliers."),
        ("When shoppers 'trade down', which banners benefit most?", ["Discount banners (e.g., No Frills, FreshCo)", "Premium organic stores", "Luxury department stores", "Restaurants"], 0,
         "In tough times, shoppers switch to cheaper stores and private labels."),
        ("In-store pharmacies are valuable to grocers because...", ["Prescriptions bring steady, frequent traffic and good margins", "Drugs are free", "They have no regulations", "They only sell cosmetics"], 0,
         "Shoppers Drug Mart gives Loblaw a large pharmacy business with recurring customer visits."),
        ("'Organic growth' means...", ["Growth from existing operations, excluding acquisitions", "Growth from selling organic food", "Growth from inflation only", "Growth from buying competitors"], 0,
         "Separating organic from acquired growth shows whether the core business is really improving."),
        ("Why might a staples company's margin shrink when commodity costs spike?", ["Its price increases often lag cost increases", "Revenue rises too fast", "Taxes fall", "Demand disappears"], 0,
         "Companies need time to negotiate higher prices with retailers, so margins dip first and recover later."),
        ("Canadian grocery is often described as concentrated because...", ["A few large chains control most of the market", "One government grocer runs it", "Thousands of tiny stores compete", "Farmers set the prices"], 0,
         "Loblaw, Sobeys (Empire) and Metro, plus Costco and Walmart, account for most grocery sales."),
        ("'Dividend aristocrats' are companies that...", ["Have raised dividends for many consecutive years", "Pay the highest yields", "Are owned by royalty", "Never cut prices"], 0,
         "A long streak of increases signals stable, growing cash flow - common among staples."),
    ],
    "Cons. Discr.": [
        ("A 'cyclical' stock is one whose earnings...", ["Rise and fall with the economy", "Are perfectly stable", "Only change seasonally", "Depend only on interest rates"], 0,
         "Discretionary purchases - travel, furniture, new clothes - are the first thing households cut, and the first they add back."),
        ("Inventory turnover measures...", ["How quickly a retailer sells its inventory", "Staff turnover", "How often prices change", "Warehouse size"], 0,
         "Cost of goods sold / average inventory. Slowing turnover can warn of weakening demand and coming markdowns."),
        ("Why might a discount retailer hold up in a recession?", ["Shoppers 'trade down' to cheaper stores", "It has no competitors", "It sells luxury goods", "Governments subsidise it"], 0,
         "Value chains like Dollarama can gain customers just as other retailers lose them."),
        ("'Comparable sales' is another name for...", ["Same-store sales", "Gross sales", "Total sales", "Net sales"], 0,
         "Comps measure growth at stores open at least a year, excluding new openings."),
        ("Why are auto sales a useful economic indicator?", ["They're big-ticket purchases people delay when worried about jobs", "They're regulated", "Car prices never change", "Only governments buy cars"], 0,
         "Falling auto sales often signal weakening consumer confidence and tighter credit."),
        ("'Markdowns' hurt retailers because...", ["Discounting unsold goods lowers gross margins", "They raise prices", "They increase inventory", "They add taxes"], 0,
         "Heavy markdowns usually mean the retailer misjudged demand or over-ordered."),
        ("'E-commerce penetration' is...", ["Online sales as a % of total retail sales", "The number of websites", "Internet speed", "Online advertising spend"], 0,
         "It jumped during the pandemic, then partly fell back as stores reopened."),
        ("Restaurant chains often franchise because...", ["Franchisees fund new locations, so growth needs less of the company's own capital", "Franchises pay no rent", "It's required by law", "It lowers brand value"], 0,
         "Franchisors earn royalties on sales - a high-margin, asset-light model."),
        ("Consumer confidence surveys matter because...", ["Confident households spend more on discretionary items", "They set interest rates", "They measure inflation", "They decide taxes"], 0,
         "Confidence often turns down before spending does."),
        ("'Seasonality' in retail means...", ["Sales vary predictably through the year (e.g., the holiday season)", "Stores close in winter", "Prices change with weather", "Rent changes monthly"], 0,
         "Compare a quarter with the same quarter last year, not the quarter before."),
        ("Why can luxury brands hold up in a mild slowdown?", ["Wealthy customers are less affected by small economic changes", "Luxury goods are cheaper", "Governments back them", "They sell food"], 0,
         "High-income shoppers have more savings cushion - though luxury isn't immune to deep recessions."),
        ("Housing-related retailers are hurt by higher rates because...", ["Fewer home sales and renovations reduce demand for furniture and hardware", "They pay more rent", "Their goods get heavier", "Taxes rise"], 0,
         "Every home purchase triggers spending on furnishings and repairs; fewer sales mean less of that spending."),
        ("Travel, gaming and entertainment stocks are...", ["Highly discretionary - sensitive to jobs and confidence", "Defensive", "Regulated utilities", "Bond proxies"], 0,
         "They were among the hardest hit in 2020 and among the strongest when economies reopened."),
        ("Store count growth plus comparable sales growth roughly equals...", ["Total revenue growth", "Profit growth", "Dividend growth", "Inventory growth"], 0,
         "This simple decomposition shows whether growth comes from new stores or better performance at existing ones."),
        ("A retailer's credit-card arm adds risk because...", ["Loan losses rise when unemployment rises", "It pays no interest", "It's unregulated", "Cards never expire"], 0,
         "Canadian Tire, for example, owns a bank; in a recession its credit losses could rise just as sales fall."),
        ("Why does a weaker loonie hurt Canadian retailers that import goods?", ["Imported goods cost more in Canadian dollars", "Customers buy more", "Rents fall", "They pay less tax"], 0,
         "Many goods are bought in US$; retailers must raise prices or accept lower margins."),
        ("'Sell-through rate' measures...", ["The % of inventory sold within a period", "The number of returns", "Online traffic", "Store visits"], 0,
         "A low sell-through rate warns that markdowns are coming."),
        ("Subscription businesses (e.g., streaming) are valued for...", ["Recurring monthly revenue", "One-time big sales", "High inventory", "Physical stores"], 0,
         "Predictable subscriptions reduce risk - as long as churn stays low."),
        ("Why are discretionary stocks often early to rebound after a recession?", ["Pent-up demand returns as jobs and confidence recover", "They have no debt", "They are defensive", "Governments buy them"], 0,
         "Markets look ahead, so discretionary stocks often rally before the economy fully recovers."),
        ("The 'wealth effect' means...", ["People spend more when their homes or investments rise in value", "Wealthy people pay more tax", "Banks get richer", "Inflation helps savers"], 0,
         "Rising house prices made Canadians feel richer for years - and falling prices can reverse that."),
    ],
    "Telecom": [
        ("ARPU stands for...", ["Average Revenue Per User", "Annual Return Per Unit", "Asset Revenue Projection", "Adjusted Rate of Profit"], 0,
         "Revenue = subscribers x ARPU, so carriers grow by adding customers or selling bigger plans."),
        ("'Churn' is...", ["The % of customers who leave in a period", "Network downtime", "The dividend growth rate", "Capex spending"], 0,
         "Monthly churn of 1% means about 12% of customers leave per year. Low churn supports high dividends."),
        ("Spectrum auctions matter to telecoms because...", ["Carriers must buy radio frequencies to offer wireless service", "They set phone prices", "They decide dividends", "They are tax refunds"], 0,
         "Auctions can cost billions, adding debt and squeezing free cash flow in auction years."),
        ("Canada's 'Big Three' wireless carriers are...", ["Rogers, Bell and Telus", "Shaw, Videotron and Freedom", "Bell, Cogeco and Eastlink", "Rogers, Telus and SaskTel"], 0,
         "Together they serve the vast majority of Canadian wireless subscribers."),
        ("The CRTC is...", ["Canada's broadcasting and telecom regulator", "A wireless carrier", "A stock exchange", "A credit agency"], 0,
         "CRTC decisions (e.g., on wholesale internet rates) can affect telecom profits."),
        ("Postpaid subscribers are worth more than prepaid because...", ["They are on plans, pay more monthly and churn less", "They pay in advance", "They use less data", "They never pay"], 0,
         "Carriers report postpaid 'net adds' as their most important growth metric."),
        ("Why do telecoms have high capex?", ["They constantly upgrade networks (5G, fibre)", "They buy stocks", "They build stores", "They lend money"], 0,
         "Capex often runs at 15-20% of revenue - a big drain on free cash flow."),
        ("Fibre-to-the-home (FTTH) matters because...", ["It offers faster internet and lower long-term maintenance than copper", "It's wireless", "It's free", "It replaces TV"], 0,
         "Bell and Telus spent heavily on fibre to compete with cable internet."),
        ("'Cord-cutting' refers to...", ["Customers cancelling traditional TV for streaming", "Phone lines cut in storms", "Removing fibre", "Ending contracts early"], 0,
         "It pressures the TV and media divisions of carriers like Bell and Rogers."),
        ("Why do telecoms pay high dividends?", ["Stable cash flows and limited growth opportunities", "Regulators require it", "They have no debt", "They grow very fast"], 0,
         "Investors buy them for income, which also makes them sensitive to interest rates."),
        ("'Net adds' measures...", ["New subscribers gained minus those lost", "Network outages", "Price increases", "Towers added"], 0,
         "Strong net adds signal market share gains; negative net adds signal losses."),
        ("Before approving the Rogers-Shaw merger (2023), regulators required...", ["Freedom Mobile to be sold to Videotron", "Rogers to sell its media assets", "Bell and Telus to merge", "Nothing - it was blocked"], 0,
         "Selling Shaw's Freedom Mobile to Quebecor's Videotron aimed to preserve a fourth wireless competitor."),
        ("EV/EBITDA is popular for telecoms because...", ["It accounts for their large debt and strips out heavy depreciation", "Telecoms have no EBITDA", "It ignores debt", "Regulators require it"], 0,
         "Enterprise value includes debt, so companies with different leverage can be compared fairly."),
        ("A tower company earns revenue by...", ["Leasing space on cell towers to several carriers", "Selling phones", "Building houses", "Selling data plans"], 0,
         "Adding a second or third tenant to the same tower is almost pure profit."),
        ("Telecom media divisions (TV networks) depend heavily on...", ["Advertising revenue", "Interest rates only", "Oil prices", "Mining royalties"], 0,
         "Ad spending is cyclical and is shifting to digital platforms."),
        ("Why is wireless spectrum a scarce asset?", ["Usable frequencies are limited and licensed by government", "It can be mined", "It expires daily", "Anyone can create it"], 0,
         "Scarcity is why spectrum auctions are so expensive."),
        ("'Bundling' (phone + internet + TV) helps telecoms by...", ["Reducing churn - customers with more services rarely switch", "Lowering prices to zero", "Raising taxes", "Removing contracts"], 0,
         "Bundles raise switching costs and household revenue."),
        ("The most common leverage ratio for telecoms is...", ["Net debt / EBITDA", "P/E", "Dividend yield", "Book value"], 0,
         "Canadian telecoms often run around 3-4x net debt/EBITDA; higher levels can pressure credit ratings."),
        ("Network outages (like Rogers' in July 2022) are costly because...", ["They hurt trust, invite regulatory scrutiny and require customer credits", "They raise dividends", "They create customers", "They lower capex"], 0,
         "The Rogers outage disrupted millions of users and led to government demands for network-resilience commitments."),
        ("5G mainly offers...", ["Faster speeds, lower latency and more connected devices", "Free calls", "Landline service", "Cable TV"], 0,
         "Carriers hope 5G creates new revenue (business services, connected devices) to justify its cost."),
    ],
    "Real Estate": [
        ("FFO, used to value REITs, stands for...", ["Funds From Operations", "Fixed Financial Obligation", "Future Free Output", "Fair Floor Occupancy"], 0,
         "FFO adds depreciation back to net income, because buildings often don't lose value the way accounting assumes."),
        ("A property's 'cap rate' is...", ["Net operating income / property value", "The maximum mortgage allowed", "A rent increase limit", "The occupancy rate"], 0,
         "A building earning $5M a year and worth $100M has a 5% cap rate. When rates rise, cap rates usually rise and values fall."),
        ("A REIT trading at a discount to NAV means...", ["Its units are priced below the estimated value of its properties", "It has negative earnings", "It pays no distribution", "It is about to be delisted"], 0,
         "The market may doubt property values (often when rates rise) - or it's a bargain."),
        ("REIT stands for...", ["Real Estate Investment Trust", "Rental Equity Income Tax", "Realty Exchange Index Trade", "Regional Estate Insurance Trust"], 0,
         "REITs let investors own a diversified portfolio of properties through units traded on an exchange."),
        ("REITs pay high distributions because...", ["They pass most of their taxable income through to unitholders", "They have no expenses", "They are government-owned", "They don't own buildings"], 0,
         "Paying out income lets REITs avoid most tax at the trust level."),
        ("AFFO differs from FFO because it...", ["Also subtracts the recurring capital spending needed to maintain properties", "Adds back interest", "Includes property sale gains", "Ignores rent"], 0,
         "AFFO is closer to true distributable cash; many analysts prefer P/AFFO."),
        ("'Occupancy rate' is...", ["The % of rentable space that is leased", "The number of buildings", "The rent increase", "The debt ratio"], 0,
         "Falling occupancy usually comes before falling rents and income."),
        ("'NOI' (net operating income) is...", ["Rental revenue minus property operating costs, before interest and taxes", "Net income after interest", "Total rent", "Property value"], 0,
         "NOI divided by the cap rate gives an estimate of a property's value."),
        ("'WALT' measures...", ["The weighted average remaining lease term", "Walking distance to transit", "Wait time for tenants", "Water usage"], 0,
         "Longer WALT means more locked-in rent, but less ability to raise rents quickly."),
        ("Why do industrial (warehouse) REITs benefit from e-commerce?", ["Online retailers need more distribution and logistics space", "They sell online", "They pay no tax", "Warehouses are free to build"], 0,
         "Industrial vacancy fell to record lows in many Canadian cities during the e-commerce boom."),
        ("Office REITs faced pressure after 2020 because...", ["Remote and hybrid work reduced demand for office space", "Offices became illegal", "Rents rose too fast", "Interest rates fell"], 0,
         "Higher vacancy plus rising interest rates hit office valuations hard."),
        ("A 'triple-net lease' means...", ["The tenant pays property taxes, insurance and maintenance", "Rent is triple", "Three tenants share the space", "The lease lasts three years"], 0,
         "Net leases protect the landlord from rising operating costs."),
        ("'Same-property NOI growth' is like...", ["Same-store sales for real estate - growth from properties owned in both periods", "Total NOI", "Development spending", "The number of acquisitions"], 0,
         "It shows whether existing buildings are earning more, excluding acquisitions."),
        ("Higher cap rates mean...", ["Lower property values for the same income", "Higher property values", "Lower rents", "Higher occupancy"], 0,
         "Value = NOI / cap rate. Raising the cap rate from 5% to 6% cuts value by about one-sixth."),
        ("A REIT paying out more than 100% of AFFO suggests...", ["The distribution may not be sustainable", "It is very safe", "Taxes are lower", "Occupancy is high"], 0,
         "If cash flow doesn't cover the payout, the REIT may be funding it with debt - a cut could follow."),
        ("Apartment REITs are seen as defensive because...", ["People always need housing and rents adjust over time", "They are government-owned", "Tenants never leave", "Rents are fixed forever"], 0,
         "Canada's housing shortage has supported rental demand."),
        ("'Debt-to-gross-book-value' measures...", ["A REIT's leverage: debt relative to property value", "Rent paid", "Units outstanding", "Tenant count"], 0,
         "High leverage makes a REIT more vulnerable when values fall or rates rise."),
        ("Development projects add risk because...", ["Construction costs, delays and leasing uncertainty can erode returns", "Profits are guaranteed", "They have no costs", "They are tax-free"], 0,
         "Developments can create value, but cost inflation can wipe out expected returns."),
        ("Grocery-anchored shopping centres are more resilient because...", ["Grocery stores drive steady foot traffic in any economy", "Grocers pay no rent", "Online grocery doesn't exist", "They are government buildings"], 0,
         "Necessity-based retail held up far better than enclosed malls."),
        ("Why do REIT prices fall when bond yields rise?", ["Their yields compete with bonds, and higher rates lift cap rates and borrowing costs", "Tenants leave", "Buildings shrink", "Rents drop to zero"], 0,
         "REITs are rate-sensitive on both the valuation side and the financing side."),
    ],
}

QOPTS = {'Energy': [('WTI', ['West Texas Intermediate', 'Western Trade Index', 'World Tanker Indicator', 'Weighted Transport Index']),
            ('Upstream company',
             ['Explores for and produces oil and natural gas',
              'Refines crude oil into gasoline and diesel fuel',
              'Runs pipelines that carry oil to refineries',
              'Operates retail gas stations across the country']),
            ('WCS-WTI differential',
             ['The discount on Canadian heavy crude versus WTI',
              'The premium paid for natural gas over crude oil',
              'A federal tax charged on all crude oil exports',
              'The price gap between oil futures and options']),
            ('Netback',
             ['Price received minus royalties, operating and transport costs',
              'Total barrels produced per day across all oil fields owned',
              'Cash returned to shareholders through dividends and buybacks',
              'The oil price after converting US dollars into Canadian dollars']),
            ('Barrel of oil equivalent (BOE)',
             ['A unit converting gas into oil terms (about 6 mcf per barrel)',
              'A standard barrel that always holds exactly 100 litres of oil',
              'The oil price expressed in euros for international comparison',
              'A futures contract covering one thousand barrels of crude oil']),
            ('Midstream tolls',
             ['Fee-based tolls for moving and storing energy products',
              'Profits that move one-for-one with daily oil prices',
              'Royalties collected from provincial governments yearly',
              'Retail margins on gasoline sold at their own stations']),
            ('Crack spread',
             ['The margin between crude oil and the products refined from it',
              'Repair costs for cracks found in aging pipeline networks',
              'The cost gap between two oil sands mines of the same size',
              'The price spread between Brent crude and WTI crude oil']),
            ('Royalty',
             ['A share of production revenue paid to the resource owner',
              'A dividend paid only to preferred shareholders each year',
              'A fee that pipelines charge per barrel they transport',
              'A sales tax added to retail gasoline at the pump']),
            ('SAGD',
             ['Steam injected underground so bitumen flows to a well',
              'Open-pit trucks and shovels digging up oil sands ore',
              'Offshore drilling platforms in deep ocean waters',
              'Hydraulic fracturing of tight shale rock formations']),
            ('Decline rate',
             ['How fast output falls each year without new investment',
              'How fast oil prices fall during a global recession',
              'How much a share price drops after weak earnings',
              'How quickly reserves shrink after accounting changes']),
            ('Proved reserves (1P)',
             ['Reasonably certain (90%+) to be recovered economically',
              'Equal to all the oil known to exist in the ground',
              'Already sold forward to buyers through futures contracts',
              'Owned and controlled directly by the federal government']),
            ('Hedging production',
             ['To lock in prices and protect cash flow from price drops',
              'To avoid paying provincial royalties on future output',
              'To increase the number of barrels they can produce',
              "To raise their stock's beta and attract more investors"]),
            ('Brent',
             ['The international oil benchmark from the North Sea',
              'A Canadian heavy oil blend priced in Alberta',
              'A US natural gas trading hub in Louisiana',
              'An OPEC production quota set every month']),
            ('Henry Hub and AECO',
             ['Natural gas in the United States and in Alberta',
              'Crude oil in the United States and in Alberta',
              'Uranium sold to nuclear plants in North America',
              'Electricity sold on wholesale power markets']),
            ('Free cash flow',
             ['Operating cash flow minus capital expenditures',
              'Revenue minus royalties and transport costs',
              'Net income plus dividends paid to shareholders',
              'Cash and equivalents held on the balance sheet']),
            ('Breakeven oil price',
             ['The oil price needed to cover all costs, often incl. dividends',
              'The highest oil price ever recorded on the futures market',
              'The oil price at which OPEC typically decides to cut output',
              'The futures price for oil delivered exactly one year from now']),
            ('OPEC+',
             ['OPEC plus allied exporters like Russia that coordinate output',
              'A Canadian regulator that approves new oil and gas pipelines',
              'A price index tracking crude oil sold in North America',
              'The emergency strategic oil reserve held by the United States']),
            ('Takeaway capacity problem',
             ['Not enough pipeline or rail capacity to move oil to market',
              'Too many buyers competing for the same cargoes of crude oil',
              'Refineries running at full capacity during the summer',
              'A shortage of oil tankers available for shipping to Asia']),
            ('Energy and the loonie',
             ['Oil is priced in US dollars while most costs are in C$',
              'Pipeline tolls are always paid in euros, not dollars',
              'Provincial royalties are set and collected in US dollars',
              'Canadian oil cannot be exported, so it is priced locally']),
            ('Reserve life index',
             ['Reserves divided by annual production: years of output left',
              'The age in years of the oldest well still producing oil',
              'The number of years until all corporate debt matures',
              "The number of years since the company's last discovery"])],
 'Materials': [('AISC', ['All-In Sustaining Cost', 'Average Industry Sales Cost', 'Annual Inventory Stock Count', 'Asset Impairment Special Charge']),
               ('Reserves vs resources',
                ["Proven economic to mine at today's prices and costs",
                 "Always larger than the company's total resources",
                 'Deposits that have not been discovered or drilled yet',
                 'Minerals owned and mined only by the government']),
               ('Potash',
                ['Fertilizer that supplies potassium to crops',
                 'A key material in electric vehicle batteries',
                 'An aggregate mixed into construction concrete',
                 'An additive that improves jet fuel efficiency']),
               ("'Dr. Copper'",
                ['Its price is seen as a signal of global economic health',
                 'It is widely used in hospitals and medical equipment',
                 'It is the most expensive industrial metal in the world',
                 'It was first mined by doctors in the nineteenth century']),
               ('Streaming company',
                ['Pays upfront for the right to buy future metal cheaply',
                 'Operates its own mines and processing plants directly',
                 'Streams live video of mining operations to investors',
                 'Insures mining companies against tunnel collapses']),
               ('Ore grade',
                ['The concentration of metal in the ore, e.g. grams per tonne',
                 "The credit rating assigned to the mining company's bonds",
                 'The angle of the walls in an open-pit mine for safety',
                 'A score analysts give to rate the quality of management']),
               ('Junior explorer risk',
                ['It usually has no revenue and needs new financing to survive',
                 'It pays very high dividends that are often cut in downturns',
                 'It is owned by the government and can be nationalized',
                 'It is only allowed to explore for gold, not other metals']),
               ('Strip ratio',
                ['Tonnes of waste rock moved per tonne of ore mined',
                 'The ratio of gold to silver found in the same deposit',
                 "The company's share price divided by its book value",
                 'The number of production hours worked per day']),
               ('Metallurgical coal',
                ['Make coke for blast furnaces that produce steel',
                 'Generate electricity in coal-fired power plants',
                 'Heat greenhouses that grow vegetables in winter',
                 'Produce synthetic fuel for cars and trucks']),
               ('Gold miner operating leverage',
                ['Costs are mostly fixed, so margins swing with the gold price',
                 'Miners hold more gold in their vaults than central banks do',
                 'Miners are regulated utilities with guaranteed returns',
                 'Miners pay no taxes, so all price gains flow to profit']),
               ('Top metals consumer', ['China', 'Canada', 'Brazil', 'Germany']),
               ('Uranium', ['Fuel for nuclear power plants', 'Fertilizer for wheat and canola', 'An alloy that strengthens steel', 'Cathodes for lithium-ion batteries']),
               ('Sustaining capex',
                ['Keeps existing operations running rather than expanding them',
                 'Is paid for by governments rather than by the mining company',
                 "Is never disclosed in the company's financial statements",
                 'Only applies to oil companies and never to mining companies']),
               ('Battery metals demand', ['Electric vehicle batteries', 'Jewellery and luxury watches', 'Concrete for construction', 'Paper and packaging mills']),
               ('Mine NPV',
                ['The value today of all its future cash flows, discounted',
                 'The total revenue the mine has generated since it opened',
                 "The current market price of the mining company's shares",
                 'The total tonnes of ore mined over the life of the mine']),
               ('Price-to-NAV', ['Mining companies', 'Commercial banks', 'Software companies', 'Restaurant chains']),
               ('Grams per tonne', ['2 grams of gold', '2 ounces of gold', '2 kilograms of gold', '20 grams of gold']),
               ('Nitrogen and natural gas',
                ['Natural gas is the main feedstock for making ammonia',
                 'They sell natural gas directly to households for heating',
                 'Potash is extracted from underground natural gas wells',
                 'Natural gas is used to ship potash by rail to the coast']),
               ('Strong US dollar effect',
                ['Commodities are priced in US$, so they cost more for other buyers',
                 'The US bans commodity exports whenever its dollar is strong',
                 'Miners must pay all of their taxes in US dollars by law',
                 'It has no effect because commodities and currencies are unrelated']),
               ('Gold and real rates',
                ['Real (inflation-adjusted) interest rates are low or falling',
                 'Real (inflation-adjusted) interest rates are rising quickly',
                 'Stock markets are calm and volatility is very low',
                 'The US dollar is strengthening against other currencies'])],
 'Financials': [('CET1 ratio',
                 ['Core equity capital versus risk-weighted assets',
                  'Cash on hand versus total customer deposits',
                  "Annual earnings versus the bank's share price",
                  'Total loans versus residential mortgages']),
                ('Net interest margin',
                 ['Interest earned minus interest paid, relative to assets',
                  'Fee income divided by total non-interest operating expenses',
                  "Dividends paid divided by the bank's average share price",
                  'Loan losses divided by the total value of loans outstanding']),
                ('PCL', ['Provision for Credit Losses', 'Primary Capital Liquidity Limit', 'Prime Credit Line Allowance', 'Profit and Cash Ledger Report']),
                ('Combined ratio above 100%',
                 ['It lost money on underwriting (claims plus costs)',
                  'It is very profitable and should raise its dividend',
                  'Its stock is overvalued compared with its peers',
                  'It holds too much cash and should invest more']),
                ("The 'Big Six'", ['Its six largest banks', 'Its six largest pension funds', 'Its six largest insurance companies', 'Its six largest asset managers']),
                ('OSFI',
                 ["Canada's federal regulator of banks and insurers",
                  'The Ontario stock exchange for smaller companies',
                  'A credit rating agency that rates Canadian banks',
                  'An industry lobby group representing the big banks']),
                ('Efficiency ratio',
                 ['Non-interest expenses / revenue (lower is better)',
                  'Total loans / total deposits (higher is better)',
                  'Number of branches per city (higher is better)',
                  'Net profit / number of employees (lower is better)']),
                ('Return on equity', ["Net income / shareholders' equity", 'Total revenue / total assets', 'Dividends per share / share price', "Total debt / shareholders' equity"]),
                ('Banks and a steep curve',
                 ['They borrow short-term cheaply and lend long-term at higher rates',
                  'A steep yield curve lowers the taxes banks pay on their profits',
                  'It reduces loan demand, so banks can hold less capital',
                  "It raises bank stocks' beta, which attracts more investors"]),
                ('Inverted yield curve',
                 ['A warning sign that a recession may be coming',
                  'A sign that economic growth is about to boom',
                  'A sign that inflation will fall to zero soon',
                  'A signal that has no meaning for stock investors']),
                ('CMHC insurance',
                 ['The lender is protected if an insured borrower defaults',
                  'The home is insured against fire and flood damage',
                  'The bank pays no interest on the mortgage deposit',
                  'The mortgage can never be sold to another lender']),
                ('P/B for banks',
                 ['Their assets are mostly financial and valued near market',
                  'Banks have no earnings, so P/E cannot be calculated',
                  "A bank's book value is always exactly equal to zero",
                  'Securities regulators require banks to report only P/B']),
                ('Wealth management revenue',
                 ['Fees based on the client assets it manages',
                  'Interest on mortgages and personal loans',
                  'Premiums on life and health insurance policies',
                  'Commissions on trades and nothing else']),
                ('AUM', ['Assets Under Management', 'Average Unit Margin', 'Annual Underwriting Multiple', 'Asset Utilization Measure']),
                ('Insurance float', ['The float', 'The reserve ratio', 'The spread', 'The premium base']),
                ('Rising rates and life insurers',
                 ['They earn more on the bonds backing long-term policies',
                  'Policyholders pay lower premiums when rates go up',
                  'Insurance claims disappear when rates rise',
                  'Insurers stop paying taxes when rates are high']),
                ('Non-performing loan',
                 ['A loan where the borrower has stopped paying (90+ days)',
                  'A loan that carries an unusually low interest rate',
                  'A loan made to a federal or provincial government',
                  'A loan that the bank has already sold to investors']),
                ('Bank leverage',
                 ['Funding far more assets than its equity with deposits and debt',
                  'Lending only to very large companies that have strong credit ratings',
                  'Holding all of its assets as cash deposits at the central bank',
                  'Paying out most of its yearly earnings as dividends to shareholders']),
                ('Bank run',
                 ['Many depositors withdraw at once, fearing the bank will fail',
                  'A bank opens many new branches very quickly in new cities',
                  'Interest rates fall to zero and stay there for several years',
                  'A bank buys back a large amount of its own stock in one year']),
                ('Capital-markets revenue',
                 ['Volatile, rising and falling with deals and market swings',
                  'Perfectly stable from year to year, like mortgage income',
                  'Set each year by provincial securities regulators',
                  'Guaranteed by the federal government in a downturn'])],
 'Industrials': [('Operating ratio',
                  ['Operating expenses / revenue (lower is better)',
                   'Trains on time / total trains (higher is better)',
                   'Revenue / number of employees (higher is better)',
                   'Total debt / EBITDA (lower is better)']),
                 ('Backlog', ['Orders received but not yet delivered', 'Bills the company has not yet paid', 'Shipments delayed and then cancelled', 'Excess inventory sitting in warehouses']),
                 ('Load factor',
                  ['The % of available seats that are filled', 'The total weight of cargo carried per flight', 'The amount of fuel used on each flight', 'The number of planes currently in service']),
                 ('Railway moat',
                  ['Building a competing rail network is nearly impossible',
                   'Railways are owned and protected by the government',
                   'Railways do not need fuel, so costs are very low',
                   'Railway workers are not allowed to join unions']),
                 ('Intermodal',
                  ['Moving containers between ships, trains and trucks',
                   'Shipping goods only between Canadian provinces',
                   'Flying high-value freight on cargo airplanes',
                   'Moving oil and gas through long-distance pipelines']),
                 ('CASM', ['Cost per available seat mile', 'Customer satisfaction score', 'Cargo carried per aircraft', 'Cash on hand per seat']),
                 ('Airlines and fuel',
                  ['Fuel is a huge cost and hard to pass on to customers quickly',
                   'Airlines are paid by customers in jet fuel instead of cash',
                   'Most modern planes run on electricity, not jet fuel',
                   'Jet fuel is tax-free, so its price swings much more']),
                 ('Cyclical industrials',
                  ['Demand for equipment, transport and building follows the economy',
                   'They only operate during the warm summer construction season',
                   'Their selling prices are set every year by government regulators',
                   'They pay fixed dividends that never change through the business cycle']),
                 ('Book-to-bill above 1',
                  ['New orders exceed what was billed, so backlog is growing',
                   'The company has too much debt compared with its revenue',
                   "Unpaid bills are larger than the company's total revenue",
                   'Sales are falling faster than the company can cut costs']),
                 ('Waste management',
                  ['Garbage is collected in any economy, often under long contracts',
                   'Waste companies have no operating costs, so profits are stable',
                   'Waste companies are all owned by municipal governments',
                   'Waste companies earn more when the economy is in recession']),
                 ('EBITDA margin',
                  ['It shows operating profit before financing and depreciation',
                   'It is required by securities law in every annual report',
                   'It includes taxes, so it shows true after-tax profitability',
                   "It is exactly equal to the company's free cash flow"]),
                 ('Fixed-price contract risk',
                  ["Cost overruns come straight out of the contractor's profit",
                   'The client is never allowed to cancel the contract',
                   'Prices rise automatically whenever material costs rise',
                   'The project has no deadline, so it can run forever']),
                 ('Operating leverage',
                  ['Small sales changes cause bigger profit changes (fixed costs)',
                   'Using more debt to buy back shares and boost earnings per share',
                   'Hiring more workers to keep up with fast-growing customer demand',
                   'Paying higher dividends to shareholders as profits rise each year']),
                 ('Carloads',
                  ['Units of freight shipped, a key volume indicator',
                   'Passengers carried on the railway each week',
                   'Fuel tanks filled by locomotives each day',
                   'New railcars purchased by the railway each year']),
                 ('Aircraft orders', ['Firm orders in their backlog', 'Monthly service subscriptions', 'Passenger miles flown per year', 'Same-store sales at airports']),
                 ('Weak loonie and exporters',
                  ['Their US$ revenue converts into more C$ while costs stay in C$',
                   'A weaker dollar automatically lowers Canadian interest rates',
                   'A weaker dollar removes tariffs on Canadian exports',
                   "A weaker dollar has no effect on exporters' profits"]),
                 ('Tariff', ['A tax on imported goods', 'A fee for using a railway', 'An interest rate on a loan', 'A dividend paid by a company']),
                 ('Capex intensity',
                  ['Capital spending as a % of revenue', 'The number of factories a company owns', "Total debt as a % of shareholders' equity", 'How many times inventory turns over per year']),
                 ('PMI above 50', ['Manufacturing activity is expanding', 'Manufacturing activity is shrinking', 'Inflation is running above 5%', 'Unemployment is falling quickly']),
                 ('Trucking downturn',
                  ['Freight volumes fall and there are too many trucks',
                   'Fuel prices fall and lower their operating costs',
                   'The economy grows and shipping demand increases',
                   'Interest rates fall and financing gets cheaper'])],
 'Info Tech': [('ARR', ['Annual Recurring Revenue', 'Average Rate of Return', 'Adjusted Revenue Run-rate', 'Asset Return Ratio']),
               ('Rule of 40',
                ['Growth % plus profit margin % is at least 40',
                 'The P/E ratio should always be under 40',
                 'Customer churn should stay under 40% a year',
                 'The company should have at least 40 customers']),
               ('Growth stocks and rates',
                ['Most of their value is in distant cash flows, discounted more',
                 'They hold large bond portfolios that lose value as rates rise',
                 'They pay high dividends that look worse when rates rise',
                 'Higher interest rates raise the taxes that tech firms pay']),
               ('GMV', ['Gross Merchandise Volume', 'Gross Margin Value', 'Global Market Valuation', 'Growth Momentum Variable']),
               ('SaaS churn',
                ['The % of customers or revenue lost over a period',
                 'The number of new customers added in a period',
                 'The amount of time the servers were down',
                 'The % increase in prices charged to customers']),
               ('NRR above 100%',
                ['Existing customers spend more than last year, even after losses',
                 'The company has lost every one of its customers from last year',
                 'Revenue fell by more than 100% compared with the previous year',
                 'The company now has exactly one hundred paying business customers']),
               ('SaaS', ['Software as a Service', 'Sales and Accounting Software', 'Secure Application Storage System', 'Systems and Analytics Services']),
               ('Software gross margins',
                ["Selling another copy costs almost nothing once it's built",
                 "Software companies don't pay salaries to their engineers",
                 'Software companies face no competition in their markets',
                 "Governments subsidise software companies' production costs"]),
               ('CAC',
                ['Sales and marketing spend needed to win one new customer',
                 'The price a company pays to buy out a direct competitor',
                 'The monthly price that each customer pays for the software',
                 'The cost of the servers needed to run the software']),
               ('Stock-based compensation',
                ["It's a real cost that dilutes owners even though it isn't cash",
                 "It's always tax-free, so it increases the company's after-tax profit",
                 "It permanently increases the company's free cash flow every year",
                 "It's illegal in Canada, so Canadian tech firms never pay employees that way"]),
               ('Vertical market software',
                ['Specialized software for one industry, e.g. dental clinics',
                 'General software designed to be used in every industry',
                 'Computer hardware such as servers, laptops and chips',
                 'Video games sold through online app stores']),
               ('Take rate',
                ['The % of transaction value a platform keeps as revenue',
                 'The % of registered users who log into the platform monthly',
                 'The income tax rate the platform pays on its yearly profits',
                 'The rate at which the platform hires new engineering staff']),
               ('EV/Sales for tech',
                ['Grow fast but have little or no profit yet', 'Pay large and stable dividends every year', 'Own large amounts of real estate and land', 'Are banks with mostly financial assets']),
               ('Semiconductor cycle',
                ['Chip demand swings with inventory cycles and electronics sales',
                 'Chip prices are regulated by governments like utility rates',
                 'Chip prices never change, so only volumes matter',
                 'Chipmakers only sell to governments under fixed contracts']),
               ("Moore's Law",
                ['Transistors on a chip roughly double about every two years',
                 'Software prices fall by about half every single year',
                 'Tech stock prices roughly double about every ten years',
                 'The number of internet users doubles every year']),
               ('Recurring revenue premium', ['It is more predictable', 'It is taxed at a lower rate', 'It has no costs attached', 'It can never be lost']),
               ('GAAP loss with cash flow',
                ['Big non-cash charges like stock comp or acquisition amortization',
                 'It has no revenue at all, only expenses and new investment spending',
                 'Its income taxes are negative, which creates an accounting loss',
                 'GAAP accounting rules ignore software subscription revenue entirely']),
               ('Cloud computing',
                ['Renting computing power and storage over the internet',
                 'Software that forecasts the weather for airlines',
                 'Wireless phone networks run by telecom carriers',
                 'Storing company data in paper files off-site']),
               ('Network effect',
                ['A product becomes more valuable as more people use it',
                 "A company's computer network goes down during an outage",
                 'Employees build their careers by networking at events',
                 "A product's costs rise every time a new user joins"]),
               ('TAM', ['Total Addressable Market', 'Technology Asset Multiple', 'Trailing Annual Margin', 'Tax-Adjusted Margin'])],
 'Utilities': [('Rate base',
                ['Regulated asset value on which it earns an allowed return',
                 'The interest rate the utility pays on its long-term debt',
                 'The total number of customers the utility serves',
                 'The share of earnings the utility pays out as dividends']),
               ('Bond proxies',
                ['Stable dividends make them sensitive to interest rates',
                 'They issue far more bonds than shares every year',
                 'They are owned and guaranteed by provincial governments',
                 'Their share prices are fixed and never move']),
               ('Who sets allowed ROE', ['The regulator', 'The CEO', 'The stock exchange', 'Credit rating agencies']),
               ('Utility debt',
                ['Stable regulated cash flows safely support debt for big projects',
                 'Utilities are unprofitable, so they must borrow to survive',
                 'Regulators forbid utilities from ever issuing new equity',
                 "Utilities don't pay interest on debt owed to the province"]),
               ('Rate case',
                ["A utility's formal request to the regulator to set rates",
                 'A lawsuit filed against the central bank over interest rates',
                 'A new bond issue sold to fund a power plant',
                 "The annual announcement of the utility's dividend"]),
               ('Regulatory lag',
                ['Costs rise before the regulator approves higher rates',
                 'Regulators pay the utility late for services provided',
                 'Customers pay their electricity bills months late',
                 'Power plants get older and less efficient each year']),
               ('Transmission',
                ['High-voltage lines carrying power long distances', 'Local low-voltage lines running to homes', 'Plants that generate electricity from fuel', 'Billing and customer-service systems']),
               ('70% payout ratio',
                ['70% of earnings are paid out as dividends', '70% of customers pay their bills on time', "70% of the company's debt has been repaid", 'The dividend has grown by 70% this year']),
               ('Independent power producer',
                ['Sell power under contracts or in markets, not regulated returns',
                 'Are owned by provincial governments and pay no income tax',
                 'Only distribute natural gas and never generate electricity',
                 'Do not generate electricity but only trade power contracts']),
               ('PPA',
                ['Power Purchase Agreement - a long-term power sales contract',
                 'Public Pension Account - a fund that owns utility shares',
                 'Provincial Power Authority - a regulator of electricity',
                 'Price Per Ampere - the unit used on electricity bills']),
               ('Defensive utilities',
                ['People need electricity and heat in any economy',
                 'Utilities never borrow money for their projects',
                 'Utilities own large reserves of physical gold',
                 'Utility prices change daily with market demand']),
               ('Rising yields and utilities',
                ['Bonds offer similar income more safely, and borrowing costs rise',
                 'Customers use much less electricity whenever bond yields go up',
                 'Regulators always cut allowed returns as soon as bond yields rise',
                 'Higher bond yields increase the income taxes that utilities must pay']),
               ('Allowed ROE of 9%',
                ['Regulator permits about 9% return on equity in the rate base',
                 "The utility's stock price must return exactly 9% every single year",
                 'Customers receive a 9% discount on their monthly electricity bills',
                 "The utility's dividend must be raised by 9% each and every year"]),
               ('Utility share issues',
                ['To fund large capital programs while keeping debt ratios in check',
                 'To pay customers refunds ordered by the provincial regulator',
                 'Because regulators require a new share issue every month',
                 'To lower the dividend paid to existing shareholders']),
               ('Rate base growth',
                ['Earnings and dividends could grow roughly in line, if returns hold',
                 'Electricity prices for all customers will rise by exactly 6% a year',
                 "The utility's total debt outstanding will fall by 6% every single year",
                 'The number of customers the utility serves will grow by 6% each year']),
               ('Wildfire liability',
                ['Utilities whose equipment can spark fires in dry regions',
                 'Banks that lend to homeowners in forested areas only',
                 'Software companies with data centres in hot climates',
                 'Gold miners operating in remote northern regions']),
               ('Gas transition risk',
                ['Emission policies may reduce long-term natural gas demand',
                 'Natural gas reserves will run out completely next year',
                 'Gas utilities are never allowed to raise their rates',
                 'Natural gas utilities are completely unregulated']),
               ('Interest coverage',
                ['Operating earnings (EBIT) / interest expense', "Total debt / total shareholders' equity", 'Dividends paid / net earnings for the year', 'Cash on hand / total debt outstanding']),
               ('Utility credit ratings',
                ['Higher ratings lower borrowing costs on their large debt',
                 'Credit ratings set the price customers pay for power',
                 'Credit ratings decide how large dividends can be',
                 'Credit ratings require utilities to sell more power']),
               ('Hydro-electric power',
                ['Long-lived dams make low-cost, low-emission power for decades',
                 'Hydro plants need no water and can be built anywhere',
                 'Hydro dams are the cheapest type of power plant to build',
                 'Hydro plants only generate electricity at night'])],
 'Cons. Staples': [('Defensive staples',
                    ['Demand stays stable through the economic cycle',
                     'They are owned and protected by the government',
                     'They have no debt on their balance sheets',
                     'They sell only online, so costs stay low']),
                   ('Same-store sales',
                    ['Sales growth at stores open at least a year',
                     'Total sales across all stores, new and old',
                     'Sales made online only, excluding stores',
                     'Sales of identical products across all chains']),
                   ('Gross margin',
                    ['(Revenue - cost of goods sold) / revenue',
                     '(Net income - taxes paid) / total revenue',
                     '(Sales - operating expenses) / total assets',
                     '(Share price - book value) / share price']),
                   ('Private label',
                    ["Store-owned brands, e.g. President's Choice", 'Luxury brands imported from Europe', 'Products sold only through online stores', 'Products branded by the federal government']),
                   ('Grocers and inflation',
                    ['Everyone must buy food, and competitors raise prices too',
                     'Regulators set grocery prices to match inflation each year',
                     'Grocers own all of the farms that grow their products',
                     'Inflation does not affect the cost of food products']),
                   ('Basket size',
                    ['The average amount spent per shopping trip',
                     'The number of stores in the grocery chain',
                     'The total shelf space available in a store',
                     "The capacity of the chain's delivery trucks"]),
                   ('Brand moat',
                    ['Loyal customers keep buying familiar brands as prices rise',
                     'Brands are monopolies protected by the federal government',
                     'Food and beverage brands face no competition at all',
                     'Food and beverage brands never need to advertise']),
                   ('Low beta staples',
                    ["Their sales and profits don't swing much with the economy",
                     'They have no shareholders, so their prices never change',
                     'They are actually bonds and not stocks at all',
                     'Their shares rarely trade, so prices barely move']),
                   ('Loyalty programs',
                    ['Encouraging repeat visits and collecting customer data',
                     "Eliminating all of the retailer's operating costs",
                     'Raising the taxes that competitors must pay',
                     'Replacing all other forms of advertising']),
                   ('Convenience store profits',
                    ['Fuel margins plus in-store items like snacks and drinks',
                     'Selling houses and condos next to their gas stations',
                     'Interest income on cash held in their bank accounts',
                     'Gym memberships sold to customers who buy fuel']),
                   ('Retail shrink',
                    ['Inventory lost to theft, damage or errors', 'Package sizes that get smaller over time', 'The number of stores a chain closes', 'Prices that fall during sales events']),
                   ('Shrinkflation', ['Smaller packages at the same price', 'Inventory lost to theft in stores', 'Store closures during a recession', 'Inflation falling below the target']),
                   ('Bond-like staples',
                    ['Steady cash flows and dividends make them act like income assets',
                     'They only issue bonds and never sell any shares to investors',
                     'Their dividends are guaranteed by the federal government',
                     'They pay a fixed coupon every year, just like a bond']),
                   ('Grocer inventory turnover',
                    ['Food is perishable and sells quickly', 'Grocers stock only a few items at once', 'Grocers rent their inventory from suppliers', 'Inventory is only counted once per year']),
                   ('Trading down',
                    ['Discount banners like No Frills or FreshCo', 'Premium organic and specialty food stores', 'Luxury department stores in big cities', 'Full-service sit-down restaurants']),
                   ('In-store pharmacy',
                    ['Prescriptions bring steady, frequent visits and good margins',
                     'Prescription drugs are free, so they attract more shoppers',
                     'Pharmacies are not subject to any government regulations',
                     'Pharmacies inside grocery stores only sell cosmetics']),
                   ('Organic growth',
                    ['Growth from existing operations, excluding acquisitions',
                     'Growth from selling more organic and natural foods',
                     'Growth that comes only from higher price inflation',
                     'Growth from buying competitors and adding their sales']),
                   ('Cost spikes and margins',
                    ['Price increases often lag behind cost increases',
                     'Revenue rises too quickly for the company to handle',
                     'Income taxes fall when commodity costs rise',
                     'Customer demand disappears when costs go up']),
                   ('Concentrated grocery market',
                    ['A few large chains control most of the market',
                     'One government-owned grocer runs every store',
                     'Thousands of tiny independent stores compete',
                     'Farmers set the prices of all groceries sold']),
                   ('Dividend aristocrats',
                    ['Have raised dividends for many consecutive years',
                     'Pay the highest dividend yields on the market',
                     'Are owned by members of royal families',
                     'Have never cut the prices of their products'])],
 'Cons. Discr.': [('Cyclical earnings', ['Rise and fall with the economy', 'Stay perfectly stable every year', 'Change only with the seasons', 'Depend only on interest rates']),
                  ('Inventory turnover',
                   ['How quickly a retailer sells its inventory', 'How often staff leave and must be replaced', 'How often store prices are changed', "How large the company's warehouses are"]),
                  ('Discount retail in recessions',
                   ["Shoppers 'trade down' to cheaper stores", 'Discount retailers have no competitors', 'Discount retailers sell luxury goods', 'Governments subsidise discount stores']),
                  ('Comparable sales', ['Same-store sales', 'Gross store sales', 'Total chain sales', 'Net online sales']),
                  ('Auto sales signal',
                   ["They're big purchases people delay when worried about jobs",
                    'Car sales are regulated by the government every year',
                    'Car prices never change, so volumes are easy to read',
                    'Only governments and businesses buy new cars']),
                  ('Markdowns',
                   ['Discounting unsold goods lowers gross margins',
                    'Markdowns raise prices for all customers',
                    'Markdowns increase the amount of inventory',
                    'Markdowns add extra sales taxes to products']),
                  ('E-commerce penetration',
                   ['Online sales as a % of total retail sales', 'The number of retail websites in Canada', 'The average internet speed of shoppers', 'Online advertising spend by retailers']),
                  ('Franchising',
                   ['Franchisees fund new stores, so growth needs less capital',
                    'Franchised restaurants never have to pay any rent',
                    'Franchising is required by law for all restaurant chains',
                    "Franchising raises the brand's value with each sale"]),
                  ('Consumer confidence',
                   ['Confident households spend more on discretionary items',
                    'Consumer confidence surveys set the interest rate',
                    'Consumer confidence surveys measure inflation directly',
                    'Consumer confidence surveys determine income taxes']),
                  ('Seasonality',
                   ['Sales vary predictably through the year, e.g. holidays',
                    'Stores close completely during the winter months',
                    'Prices change automatically with the weather',
                    'Rent payments change every single month']),
                  ('Luxury in a mild slowdown',
                   ['Wealthy customers are less affected by small economic changes',
                    'Luxury goods are cheaper than mid-market goods in a slowdown',
                    'Luxury brands are backed by governments during slowdowns',
                    'Luxury brands sell mostly food, which is always in demand']),
                  ('Housing-related retail',
                   ['Fewer home sales and renovations reduce demand',
                    'Higher rates raise the rent these retailers pay',
                    'Higher rates make furniture and tools heavier',
                    'Higher rates raise sales taxes on home goods']),
                  ('Travel and entertainment stocks',
                   ['Highly discretionary, sensitive to jobs and confidence',
                    'Defensive, with steady demand in any kind of economy',
                    'Regulated utilities that earn guaranteed allowed returns',
                    'Bond proxies whose prices move only with interest rates']),
                  ('Store growth + comps', ['Total revenue growth', 'Total profit growth', 'Dividend growth', 'Inventory growth']),
                  ('Retail credit-card arm',
                   ['Loan losses rise when unemployment rises',
                    'Credit card arms pay no interest on deposits',
                    'Credit card arms are not regulated at all',
                    'Credit cards issued by retailers never expire']),
                  ('Weak loonie and importers',
                   ['Imported goods cost more in Canadian dollars',
                    'Customers buy more imported goods when prices rise',
                    'Store rents fall when the loonie weakens',
                    'Retailers pay less income tax when the loonie falls']),
                  ('Sell-through rate',
                   ['The % of inventory sold within a period', 'The number of products customers return', 'The amount of traffic to the online store', 'The number of visits to physical stores']),
                  ('Subscription businesses', ['Recurring monthly revenue', 'One-time large sales', 'Large inventory holdings', 'Many physical stores']),
                  ('Early-cycle rebound',
                   ['Pent-up demand returns as jobs and confidence recover',
                    'Discretionary companies carry no debt during recessions',
                    'Discretionary stocks are defensive in every downturn',
                    'Governments buy discretionary goods after recessions']),
                  ('Wealth effect',
                   ['People spend more when their homes or investments rise',
                    'Wealthy people pay more taxes when markets are rising',
                    'Banks become richer when house prices go up',
                    'Inflation helps savers by raising the value of cash'])],
 'Telecom': [('ARPU', ['Average Revenue Per User', 'Annual Return Per Unit', 'Asset Revenue Projection', 'Adjusted Rate of Profit']),
             ('Telecom churn',
              ['The % of customers who leave in a period', 'The amount of time the network is down', 'The rate at which the dividend grows', 'The amount spent on new network equipment']),
             ('Spectrum auctions',
              ['Carriers must buy radio frequencies to offer wireless service',
               'Spectrum auctions set the prices carriers charge customers',
               'Spectrum auctions decide how much carriers pay in dividends',
               'Spectrum auctions give carriers an annual tax refund']),
             ('Big Three carriers', ['Rogers, Bell and Telus', 'Shaw, Videotron and Freedom', 'Bell, Cogeco and Eastlink', 'Rogers, Telus and SaskTel']),
             ('CRTC',
              ["Canada's broadcasting and telecom regulator",
               "Canada's largest wireless carrier by customers",
               'A Toronto stock exchange for telecom shares',
               'A credit rating agency for telecom bonds']),
             ('Postpaid subscribers',
              ['They are on plans, pay more monthly and churn less',
               'They pay for service in advance and churn more',
               'They use less data, so the network costs less',
               'They never pay their bills, so carriers lose money']),
             ('Telecom capex',
              ['They constantly upgrade networks such as 5G and fibre',
               "They buy large amounts of other companies' stocks",
               'They build hundreds of new retail stores each year',
               'They lend money to customers to buy new phones']),
             ('Fibre-to-the-home',
              ['Faster internet and lower long-term upkeep than copper',
               'It is a wireless service that needs no cables at all',
               'It is provided to customers completely free of charge',
               'It replaces television service with radio broadcasts']),
             ('Cord-cutting',
              ['Customers cancelling traditional TV for streaming',
               'Phone lines being cut during storms and repairs',
               'Carriers removing old fibre lines from service',
               'Customers ending their phone contracts early']),
             ('Telecom dividends',
              ['Stable cash flows and limited growth opportunities',
               'Regulators require them to pay high dividends',
               'Telecoms carry no debt on their balance sheets',
               'Telecoms grow faster than any other sector']),
             ('Net adds', ['New subscribers gained minus those lost', 'The number of network outages in a year', 'The total size of price increases', 'The number of new towers built']),
             ('Rogers-Shaw approval',
              ['Freedom Mobile had to be sold to Videotron',
               'Rogers had to sell all of its media assets',
               'Bell and Telus had to merge their networks',
               'Nothing, because the deal was fully blocked']),
             ('EV/EBITDA for telecoms',
              ['It accounts for large debt and strips out heavy depreciation',
               "Telecoms have no EBITDA, so other multiples can't be used",
               'It ignores debt, which makes telecoms look cheaper',
               'Securities regulators require telecoms to report it']),
             ('Tower company',
              ['Leasing space on cell towers to several carriers',
               'Selling smartphones and accessories in stores',
               'Building houses near new cell tower sites',
               'Selling data plans directly to consumers']),
             ('Telecom media revenue', ['Advertising revenue', 'Interest rates only', 'Oil and gas prices', 'Mining royalties']),
             ('Scarce spectrum',
              ['Usable frequencies are limited and licensed by government',
               'Spectrum is a physical resource that has to be mined from rock',
               'Spectrum licences expire at the end of every single day',
               'Any company can create new spectrum whenever it is needed']),
             ('Bundling',
              ['Reducing churn, since customers with more services rarely switch',
               'Lowering the prices of all services to zero for loyal customers',
               'Raising the taxes that competing carriers must pay',
               'Removing the need for any customer contracts at all']),
             ('Telecom leverage ratio', ['Net debt / EBITDA', 'Price / earnings', 'Dividend yield', 'Price / book value']),
             ('Cost of outages',
              ['They hurt trust, invite scrutiny and require customer credits',
               'They raise dividends because spending is temporarily lower',
               'They create new customers who want backup service',
               'They lower capital spending for the following year']),
             ('5G',
              ['Faster speeds, lower latency, more connected devices',
               'Free unlimited calls for every wireless customer',
               'Traditional landline phone service in rural areas',
               'Cable television delivered over phone networks'])],
 'Real Estate': [('FFO', ['Funds From Operations', 'Fixed Financial Obligation', 'Future Free Output', 'Fair Floor Occupancy']),
                 ('Cap rate',
                  ['Net operating income / property value', 'The maximum mortgage a lender will allow', 'The legal limit on annual rent increases', 'The % of space currently leased to tenants']),
                 ('Discount to NAV',
                  ['Units are priced below the estimated value of its properties',
                   'The REIT has negative earnings and is losing money every quarter',
                   'The REIT has stopped paying any distribution to its unitholders',
                   'The REIT is about to be delisted from the Toronto Stock Exchange']),
                 ('REIT', ['Real Estate Investment Trust', 'Rental Equity Income Tax', 'Realty Exchange Index Trade', 'Regional Estate Insurance Trust']),
                 ('REIT distributions',
                  ['They pass most taxable income through to unitholders',
                   'They have no expenses, so all rent becomes profit',
                   'They are owned and guaranteed by the government',
                   "They don't own buildings, so they have no costs"]),
                 ('AFFO',
                  ['Also subtracts recurring capex needed to maintain properties',
                   'Adds back interest expense to show unlevered cash flow',
                   'Includes one-time gains from selling properties',
                   'Ignores rental income and counts only property sales']),
                 ('Occupancy rate',
                  ['The % of rentable space that is leased', 'The number of buildings the REIT owns', 'The annual increase in rents charged', "The REIT's debt as a % of its assets"]),
                 ('NOI', ['Rent revenue minus property operating costs', 'Net income after interest and taxes', 'Total rent collected before any costs', 'The estimated market value of the property']),
                 ('WALT', ['Weighted average remaining lease term', 'Walking distance to the nearest transit', 'Waiting time to find new tenants', 'Water usage per leased square foot']),
                 ('Industrial REITs and e-commerce',
                  ['Online retailers need more distribution and logistics space',
                   'Industrial REITs sell their own consumer products online',
                   'Industrial REITs pay no taxes on the online sales of tenants',
                   'Warehouses are free to build in most large Canadian cities']),
                 ('Office REITs after 2020',
                  ['Remote and hybrid work reduced demand for office space',
                   'Office buildings became illegal in many big cities',
                   'Office rents rose too fast for tenants to afford',
                   'Interest rates fell, so tenants bought their own buildings']),
                 ('Triple-net lease',
                  ['The tenant pays property taxes, insurance and maintenance',
                   'The rent charged is three times the normal market rate',
                   'Three different tenants must share the same rented space',
                   'The lease lasts for exactly three years and then expires']),
                 ('Same-property NOI',
                  ['Growth from properties owned in both periods',
                   'Total NOI including all newly acquired properties',
                   'Spending on new development projects this year',
                   'The number of acquisitions made this year']),
                 ('Higher cap rates',
                  ['Lower property values for the same income', 'Higher property values for the same income', 'Lower rents charged to existing tenants', 'Higher occupancy across the portfolio']),
                 ('Payout above 100% of AFFO',
                  ['The distribution may not be sustainable', 'The REIT is very safe and well run', 'The REIT pays lower taxes as a result', "The REIT's occupancy must be very high"]),
                 ('Apartment REITs',
                  ['People always need housing and rents adjust over time',
                   'Apartment buildings are owned by the government',
                   'Apartment tenants never move out once they sign',
                   'Apartment rents are fixed forever by law']),
                 ('Debt-to-gross-book-value',
                  ["A REIT's debt relative to its property value",
                   'The total rent tenants paid during the year',
                   'The number of units the REIT has outstanding',
                   "The number of tenants in the REIT's buildings"]),
                 ('Development risk',
                  ['Costs, delays and leasing uncertainty can erode returns',
                   'Development profits are guaranteed by the city',
                   'Development projects have no costs until completed',
                   'Development projects are completely tax-free']),
                 ('Grocery-anchored centres',
                  ['Grocery stores drive steady foot traffic in any economy',
                   'Grocery tenants pay no rent to the shopping centre',
                   'Online grocery shopping does not exist in Canada',
                   'Shopping centres are government-owned buildings']),
                 ('REITs and bond yields',
                  ['Yields compete with bonds; higher rates lift cap rates and costs',
                   'Tenants leave their buildings whenever bond yields start to go up',
                   'Buildings physically shrink in value whenever interest rates rise',
                   'Rents automatically drop to zero as soon as bond yields increase'])]}

# merge: each question becomes (question, options[correct first], 0, explanation, term)
QUIZ = {sec: [(q, QOPTS[sec][i][1], 0, expl, QOPTS[sec][i][0]) for i, (q, _o, _a, expl) in enumerate(lst)] for sec, lst in QUIZ.items()}

# ------------------------------------------------------------------
#  PIXEL ART (original characters; each wears a bow)
# ------------------------------------------------------------------
AVATARS = [
    dict(name="BULL", quote="Bullish on long-term value.",
         pal={"K": OUTLINE, "B": (150, 90, 45), "L": (230, 180, 125), "H": (245, 232, 200), "W": WHITE, "P": (230, 120, 130), "Y": GOLD},
         rows=["HH......", "HHH.....", ".HHK....", "..HKKKKK", "..KBBBBB", ".KBBBBBB", "KBBWWBBB", "KBBWKBBB",
               "KBBBBBBB", ".KBLLLLL", "KBLLLLLL", "KLLPKLLL", "KLLLLLLY", ".KLLLLLY", "..KLLLLL", "...KKKKK"]),
    dict(name="BEAR", quote="Calm in every crash.",
         pal={"K": OUTLINE, "B": (110, 70, 40), "D": (80, 50, 28), "L": (205, 150, 100), "W": WHITE},
         rows=[".KKK....", "KDDDK...", "KDLDKKKK", "KDDBBBBB", ".KBBBBBB", "KBBBBBBB", "KBBWWBBB", "KBBWKBBB",
               "KBBBBBBB", "KBBBLLLL", "KBBLLLKK", "KBBLLLLK", ".KBBLLLL", "..KBBBBB", "...KKKKK", "........"]),
    dict(name="UNICORN", quote="Billion-dollar dreams, backed by data.",
         pal={"K": OUTLINE, "W": WHITE, "S": (215, 200, 235), "Y": GOLD, "P": PINK, "R": RED, "O": (255, 160, 90), "G": GREEN, "C": (140, 220, 255)},
         rows=[".......K", ".......Y", "......KY", "..K...KY", ".KPK..KW", ".KPWKKWW", "RKWWWWWW", "OKWWWWWW",
               "YKWWKKWW", "GKWWKCWW", "CKWWWWWW", "PKWWWWWW", ".KWWSSSS", "..KSSKSS", "...KSSSS", "....KKKK"]),
    dict(name="MONKEY", quote="Curious about every company.",
         pal={"K": OUTLINE, "B": (135, 85, 50), "L": (240, 200, 160), "W": WHITE},
         rows=["....KKKK", "..KKBBBB", ".KBBBBBB", ".KBBLLLB", ".KBLLLLL", "KKBLWWLL", "KLKLWKLL", "KLKLLLLL",
               ".KKBLLLL", "..KLLLLL", "..KLLKLL", "..KLLLLL", "..KLKKKK", "...KLLLL", "....KKKK", "........"]),
    dict(name="MOOSE", quote="Proudly Canadian, globally diversified.",
         pal={"K": OUTLINE, "B": (105, 68, 36), "L": (160, 115, 75), "H": (225, 190, 125), "D": (70, 45, 25), "W": WHITE},
         rows=["H.H.H...", "HHHHH...", ".HHH....", "..HHKKKK", "..KBBBBB", ".KBBBBBB", ".KBWKBBB", ".KBBBBBB",
               "..KBBBBB", "..KBLLLL", "..KLLLLL", "..KLKLLL", "..KLLLLL", "...KLLLL", "....KDDD", "......KK"]),
    dict(name="OWL", quote="Do the reading. Own the room.",
         pal={"K": OUTLINE, "B": (150, 110, 160), "W": WHITE, "Y": GOLD, "O": (255, 150, 90), "L": (225, 195, 235)},
         rows=[".K......", "KBK.....", "KBBKKKKK", "KBBBBBBB", "KBWWWWBB", "KWWYYWWB", "KWYKKYWB", "KWYKKYWB",
               "KWWYYWWB", "KBWWWWBO", "KBBBBBBO", "KBLLBLLB", "KBLBLLBL", ".KBLLBLL", "..KBBBBB", "...KKKKK"]),
    dict(name="CAT", quote="Nine lives, zero panic selling.",
         pal={"K": OUTLINE, "S": (240, 180, 210), "W": WHITE, "G": GREEN, "P": PINK},
         rows=["K.......", "KK......", "KPK.....", "KPSK....", "KSSSKKKK", "KSSSSSSS", "KSSSSSSS", "KSGKSSSS",
               "KSGKSSSS", "KSSSSSSP", ".KSSSSKK", ".KSWWWWK", "..KSWWWW", "...KSSSS", "....KKKK", "........"]),
    dict(name="ROBO", quote="Emotion-free, spreadsheet-powered.",
         pal={"K": OUTLINE, "S": (210, 200, 230), "C": (140, 220, 255), "R": PINK, "G": DGREY},
         rows=[".......R", ".......K", ".KKKKKKK", ".KSSSSSS", "KKSKKKKK", "SKSKCCKK", "SKSKCCKK", "KKSKKKKK",
               ".KSSSSSS", ".KSGSGSG", ".KSSSSSS", ".KKKKKKK", "...KSSSS", ".KKKKKKK", ".KCSSCSS", ".KKKKKKK"]),
]

BOW_ROWS = ["KK.....KK", "KLKK.KKLK", "KPLPKPLPK", "KPPKDKPPK", "KPPPKPPPK", "KPKK.KKPK", "KK.....KK"]
BOW_PAL = {"K": OUTLINE, "P": (255, 90, 180), "L": (214, 196, 240), "D": (190, 30, 120)}
HEART_ROWS = ["...P...", "..PPP..", ".PPPPP.", "PPPPPPP", ".PPPPP.", "..PPP..", "...P..."]   # diamond marker


def draw_pixels(surf, rows, pal, x, y, scale):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in pal:
                surf.fill(pal[ch], (x + i * scale, y + j * scale, scale, scale))


_SPRITE_CACHE = {}


def sprite(idx, scale):
    """20x18 pixel canvas with the avatar at (2,2)."""
    key = (idx, scale)
    if key not in _SPRITE_CACHE:
        av = AVATARS[idx]
        surf = pygame.Surface((20 * scale, 18 * scale), pygame.SRCALPHA)
        rows = [((h + "........")[:8]) + ((h + "........")[:8])[::-1] for h in av["rows"]]
        draw_pixels(surf, rows, av["pal"], 2 * scale, 2 * scale, scale)
        _SPRITE_CACHE[key] = surf
    return _SPRITE_CACHE[key]


def bow(surf, x, y, scale=3):
    """Decoration retired in the restyle (kept so older calls still work)."""
    return


def heart(surf, x, y, scale=3, color=PINK):
    draw_pixels(surf, HEART_ROWS, {"P": color}, x, y, scale)


# ------------------------------------------------------------------
#  FONTS & TEXT
# ------------------------------------------------------------------
_FONTS = {}
# Atkinson Hyperlegible (Braille Institute of America, SIL Open Font License 1.1) - a typeface designed for
# legibility, embedded so the game looks the same on every computer and in the browser.
_FONT_TTF = {}


def _font_bytes(weight):
    if weight not in _FONT_TTF:
        _FONT_TTF[weight] = base64.b64decode(ATKINSON_REGULAR_B64 if weight == "regular" else ATKINSON_BOLD_B64)
    return _FONT_TTF[weight]


def font(size):
    if size not in _FONTS:
        f = None
        eff = size + 3 if size <= 12 else (size + 2 if size < 18 else size + 1)   # larger text for legibility
        try:                                    # body text regular, headings and big numbers bold
            f = pygame.font.Font(io.BytesIO(_font_bytes("bold" if size >= 14 else "regular")), eff)
        except Exception:
            f = None
        if f is None:
            try:
                name = None if WEB else pygame.font.match_font("arial,helvetica,helveticaneue,segoeui,liberationsans,dejavusans,verdana", bold=True)
            except Exception:
                name = None
            f = pygame.font.Font(name, eff) if name else pygame.font.Font(None, int(eff * 1.25))
        _FONTS[size] = f
    return _FONTS[size]


def text(surf, s, x, y, size=16, color=WHITE, align="left", shadow=True):
    f = font(size)
    img = f.render(str(s), True, color)
    r = img.get_rect()
    if align == "center":
        r.midtop = (x, y)
    elif align == "right":
        r.topright = (x, y)
    else:
        r.topleft = (x, y)
    if shadow:
        surf.blit(f.render(str(s), True, (0, 0, 0)), (r.x + 2, r.y + 2))
    surf.blit(img, r)
    return r


def text_outline(surf, s, x, y, size, color, outline=OUTLINE, px=3, align="center"):
    f = font(size)
    img = f.render(s, True, color)
    o = f.render(s, True, outline)
    r = img.get_rect()
    if align == "center":
        r.midtop = (x, y)
    else:
        r.topleft = (x, y)
    for dx in range(-px, px + 1, px):
        for dy in range(-px, px + 1, px):
            if dx or dy:
                surf.blit(o, (r.x + dx, r.y + dy))
    surf.blit(o, (r.x + px, r.y + px + 2))
    surf.blit(img, r)
    return r


def wrap(s, size, width):
    f = font(size)
    lines = []
    for para in str(s).split("\n"):
        cur = ""
        for w_ in para.split(" "):
            trial = (cur + " " + w_) if cur else w_
            if f.size(trial)[0] <= width:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                while f.size(w_)[0] > width and len(w_) > 1:
                    cut = len(w_)
                    while cut > 1 and f.size(w_[:cut])[0] > width:
                        cut -= 1
                    lines.append(w_[:cut])
                    w_ = w_[cut:]
                cur = w_
        lines.append(cur)
    return lines


def text_wrap(surf, s, x, y, width, size=15, color=WHITE, line_h=None, max_lines=99):
    lh = line_h or int(size * 1.35)
    lines = wrap(s, size, width)
    for i, ln in enumerate(lines[:max_lines]):
        text(surf, ln, x, y + i * lh, size, color, shadow=False)
    return y + min(len(lines), max_lines) * lh


def fit(s, size, width):
    while font(size).size(s)[0] > width and len(s) > 4:
        s = s[:-4] + "..."
    return s


def fmt_pct(x, d=1, sign=True):
    return ("{:+.%df}%%" % d if sign else "{:.%df}%%" % d).format(x * 100)


def fmt_money(x):
    return "${:,.0f}".format(x)


def fmt_price(p):
    return "{:,.2f}".format(p) if p < 1000 else "{:,.0f}".format(p)


# ------------------------------------------------------------------
#  DRAWING PRIMITIVES
# ------------------------------------------------------------------
def frame(surf, rect, color=BLUE, fill=PANEL, title=None, title_color=YELLOW):
    r = pygame.Rect(rect)
    pygame.draw.rect(surf, fill, r, border_radius=10)
    pygame.draw.rect(surf, color, r, 3, border_radius=10)
    pygame.draw.rect(surf, color, r.inflate(-10, -10), 1, border_radius=8)
    if title:
        f = font(13)
        tw = f.size(title)[0] + 16
        tr = pygame.Rect(r.x + 16, r.y - 9, tw, 19)
        pygame.draw.rect(surf, BLACK, tr, border_radius=4)
        text(surf, title, tr.x + 8, tr.y + 1, 13, title_color, shadow=False)
    return r


def button(surf, rect, label, hover=False, color=ORANGE, size=16, enabled=True, selected=False, text_color=WHITE):
    r = pygame.Rect(rect)
    base = color if enabled else DGREY
    if selected:
        base = YELLOW
    pygame.draw.rect(surf, OUTLINE, r.move(0, 4), border_radius=8)
    top = r.move(0, 2) if (hover and enabled) else r
    pygame.draw.rect(surf, WHITE if enabled else GREY, top, border_radius=8)
    inner = top.inflate(-6, -6)
    pygame.draw.rect(surf, base, inner, border_radius=6)
    pygame.draw.rect(surf, tuple(min(255, c + 50) for c in base), (inner.x + 4, inner.y + 2, inner.w - 8, 3))
    dark = selected or base in (YELLOW, CYAN, GREEN, GOLD, CREAM)
    text(surf, label, top.centerx, top.centery - font(size).get_height() // 2, size, OUTLINE if dark else text_color,
         align="center", shadow=not dark)
    return r


def pellet(surf, x, y, r=3, color=PINK):
    pygame.draw.rect(surf, color, (x - r, y - r, 2 * r, 2 * r))


def bar(surf, rect, frac, color, bg=DGREY, limit=None):
    r = pygame.Rect(rect)
    pygame.draw.rect(surf, bg, r)
    fw = int(r.w * max(0, min(1, frac)))
    pygame.draw.rect(surf, color, (r.x, r.y, fw, r.h))
    for i in range(r.x, r.x + fw, 6):
        pygame.draw.line(surf, PANEL, (i, r.y), (i, r.bottom - 1))
    if limit is not None:
        lx = r.x + int(r.w * limit)
        pygame.draw.line(surf, RED, (lx, r.y - 3), (lx, r.bottom + 2), 2)


def line_chart(surf, rect, series, labels=None):
    r = pygame.Rect(rect)
    allv = [v for s in series for v in s[0]]
    lo, hi = min(allv), max(allv)
    if hi - lo < 1e-6:
        hi += 0.05
        lo -= 0.05
    pad = (hi - lo) * 0.12
    lo, hi = lo - pad, hi + pad
    n = max(len(s[0]) for s in series)

    def pt(i, v):
        return (int(r.x + 40 + (r.w - 60) * (i / max(1, n - 1))), int(r.bottom - 22 - (r.h - 34) * (v - lo) / (hi - lo)))
    for k in range(5):
        v = lo + (hi - lo) * k / 4
        y = pt(0, v)[1]
        for xx in range(r.x + 40, r.right - 18, 8):
            surf.fill(DGREY, (xx, y, 3, 1))
        text(surf, "{:+.0f}%".format((v - 1) * 100), r.x + 36, y - 7, 11, GREY, align="right", shadow=False)
    if lo < 1 < hi:
        y = pt(0, 1)[1]
        pygame.draw.line(surf, GREY, (r.x + 40, y), (r.right - 18, y), 1)
    if labels:
        for i, lb in enumerate(labels):
            text(surf, lb, pt(i, lo)[0], r.bottom - 18, 11, GREY, align="center", shadow=False)
    for vals, color, name in series:
        pts = [pt(i, v) for i, v in enumerate(vals)]
        if len(pts) > 1:
            pygame.draw.lines(surf, color, False, pts, 3)
        for p in pts:
            pygame.draw.rect(surf, color, (p[0] - 4, p[1] - 4, 8, 8))
            pygame.draw.rect(surf, OUTLINE, (p[0] - 4, p[1] - 4, 8, 8), 1)
    lx = r.x + 46
    for vals, color, name in series:
        pygame.draw.rect(surf, color, (lx, r.y + 6, 10, 10))
        lx = text(surf, name, lx + 14, r.y + 3, 12, color, shadow=False).right + 16


def sparkline(surf, rect, vals):
    r = pygame.Rect(rect)
    if len(vals) < 2:
        pygame.draw.line(surf, GREY, (r.x, r.centery), (r.right, r.centery), 1)
        return
    lo, hi = min(vals), max(vals)
    if hi - lo < 1e-9:
        hi = lo + 1
    pts = [(r.x + int(r.w * i / (len(vals) - 1)), r.bottom - int(r.h * (v - lo) / (hi - lo))) for i, v in enumerate(vals)]
    pygame.draw.lines(surf, GREEN if vals[-1] >= vals[0] else RED, False, pts, 2)


# ------------------------------------------------------------------
#  RETRO SOUND
# ------------------------------------------------------------------
class Sfx:
    def __init__(self):
        self.ok, self.muted, self.cache = False, False, {}
        try:
            pygame.mixer.init(22050, -16, 1, 512)
            self.rate, _, self.ch = pygame.mixer.get_init()
            self.ok = True
        except Exception:
            pass
        self.defs = {"blip": ([880], 0.04), "select": ([660, 990], 0.05), "good": ([523, 659, 784, 1047], 0.07),
                     "bad": ([330, 220], 0.12), "coin": ([988, 1319], 0.06), "start": ([392, 523, 659, 784, 1047], 0.06),
                     "type": ([1400], 0.012), "page": ([520, 780], 0.04), "fanfare": ([523, 659, 784, 659, 784, 1047], 0.1)}

    def _make(self, freqs, dur):
        samples = array.array("h")
        for f in freqs:
            n = int(self.rate * dur)
            for i in range(n):
                v = 1 if (i * f / self.rate) % 1 < 0.5 else -1
                amp = int(v * (1 - i / n) * 0.18 * 32767)
                for _ in range(self.ch):
                    samples.append(amp)
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def play(self, name):
        if not self.ok or self.muted:
            return
        try:
            if name not in self.cache:
                self.cache[name] = self._make(*self.defs[name])
            self.cache[name].play()
        except Exception:
            self.ok = False


# ------------------------------------------------------------------
#  BACKGROUNDS
# ------------------------------------------------------------------
class PinkSky:
    """Night city skyline in deep purple and magenta with twinkling lights."""

    def __init__(self):
        rnd = random.Random(7)
        self.t = 0
        self.bld = []
        x = 0
        while x < W * 2:
            w_ = rnd.choice([40, 48, 56, 64, 72, 88])
            lit = [rnd.random() < 0.45 for _ in range(60)]
            self.bld.append((x, w_, rnd.randint(70, 220), lit))
            x += w_ + rnd.choice([0, 6, 12])
        self.stars = [(rnd.randint(0, W), rnd.randint(0, H - 260), rnd.random() * 6) for _ in range(60)]

    def update(self, dt):
        self.t += dt

    def draw(self, s, floaters=True):
        top, bot = (40, 16, 72), (122, 46, 138)
        for i in range(16):
            k = i / 15
            s.fill(tuple(int(top[j] + (bot[j] - top[j]) * k) for j in range(3)), (0, i * H // 16, W, H // 16 + 1))
        for x, y, ph in self.stars:
            b = 0.5 + 0.5 * math.sin(self.t * 2 + ph)
            c = int(150 + 100 * b)
            s.fill((c, c - 30, c), (x, y, 2, 2))
        gy = H - 90
        off = (self.t * 14) % (W * 2)
        for x, w_, h_, lit in self.bld:
            bx = x - off
            if bx < -90:
                bx += W * 2
            if bx > W:
                continue
            s.fill((30, 12, 50), (bx, gy - h_, w_, h_))
            s.fill((60, 26, 90), (bx, gy - h_, w_, 3))
            n = 0
            for wy in range(gy - h_ + 10, gy - 8, 16):
                for wx in range(int(bx) + 6, int(bx) + w_ - 6, 12):
                    if lit[n % len(lit)]:
                        s.fill((236, 120, 200) if n % 3 else (200, 170, 255), (wx, wy, 5, 7))
                    n += 1
        tx = (W * 0.72 - off * 0.5) % (W + 100) - 50
        s.fill((24, 8, 40), (tx, gy - 300, 6, 300))
        s.fill((24, 8, 40), (tx - 10, gy - 200, 26, 18))
        s.fill((24, 8, 40), (tx - 4, gy - 100, 14, 100))
        if int(self.t * 2) % 2 == 0:
            s.fill((236, 72, 153), (tx, gy - 306, 6, 6))
        s.fill((214, 200, 232), (0, gy, W, 90))
        s.fill((200, 60, 150), (0, gy, W, 4))
        for x in range(-40, W + 40, 40):
            xx = x + int(self.t * 30) % 40
            pygame.draw.line(s, (196, 180, 220), (xx, gy + 4), (xx - 30, H), 1)
        s.fill(OUTLINE, (0, gy - 2, W, 3))

class ArcadeBG:
    """Deep purple arcade screen with a twinkling pellet grid and corner hearts."""

    def __init__(self):
        self.t = 0

    def update(self, dt):
        self.t += dt

    def draw(self, s):
        s.fill(BLACK)
        for y in range(70, H, 32):
            for x in range(16, W, 32):
                s.fill((58, 26, 80), (x, y, 3, 3))
        sc = 2 + (1 if math.sin(self.t * 5) > 0 else 0)
        for (x, y) in [(6, 66), (W - 26, 66), (6, H - 22), (W - 26, H - 22)]:
            heart(s, x, y, sc, PINK)


# ------------------------------------------------------------------
#  SCENARIO & PORTFOLIO MODEL
# ------------------------------------------------------------------
# ====================================================================================================
#  MARKET DATA: YAHOO FINANCE (prices, total returns, dividends, splits, S&P/TSX)
#  On start-up the game installs yfinance if needed, downloads every scenario's prices ONCE, and freezes
#  them in tcf_yahoo_cache.json next to this file (reproducible - every player sees the same data).
#  Run with  --refresh-data  to download again, or  --no-yahoo  to use the built-in approximations.
#  Any ticker Yahoo cannot supply (delisted or merged companies) keeps its built-in approximate data.
#  yfinance is an unofficial interface to Yahoo data for personal/educational use - check the terms.
# ====================================================================================================
YAHOO_CACHE = os.path.join(HERE, "tcf_yahoo_cache.json")
YAHOO_LOG = os.path.join(HERE, "tcf_yahoo_log.txt")
YAHOO = {}                       # scenario id -> {"tsx_q": [...], "tsx_m": [...], "stocks": {ticker: {...}}}
DATA_SOURCE = "built-in approximations (Yahoo Finance not loaded)"
SCN_T0 = {"gfc": "2008-06-30", "covid": "2019-12-31", "hikes2022": "2021-12-31", "oil2014": "2014-06-30"}
YF_BENCH = "^GSPTSE"
YF_OVERRIDE = {"SNC": "ATRL.TO", "RIM": "BB.TO", "TCK": "TECK-B.TO", "TCK.B": "TECK-B.TO", "TECK.B": "TECK-B.TO", "CPG": "VRN.TO",
               "ATD.B": "ATD.TO", "BAM": "BN.TO", "NT": None, "POT": None, "THI": None, "SC": None, "ECA": None,
               "PWT.UN": None, "HSE": None, "TLM": None, "G": None, "AGU": None, "BPO": None, "BBD.B": "BBD-B.TO",
               "GIB.A": "GIB-A.TO"}


def yf_symbol(ticker):
    if ticker in YF_OVERRIDE:
        return YF_OVERRIDE[ticker]
    return ticker.replace(".", "-") + ".TO"


def _add_months(d, m):
    y, mo = d.year + (d.month - 1 + m) // 12, (d.month - 1 + m) % 12 + 1
    last = [31, 29 if (y % 4 == 0 and (y % 100 or y % 400 == 0)) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo - 1]
    return datetime.date(y, mo, min(d.day, last))


def _asof(series, d):
    """Last value on or before date d (series: pandas Series indexed by timestamps)."""
    s = series[series.index.date <= d].dropna()
    return float(s.iloc[-1]) if len(s) else None


def yahoo_compute(close, adj, divs, splits_all, bench_close, t0):
    """Turn raw Yahoo series into the game's inputs for one stock at decision date t0 (no look-ahead)."""
    p0_adj, c0 = _asof(adj, t0), _asof(close, t0)
    p12_back, p1_back = _asof(adj, _add_months(t0, -12)), _asof(adj, _add_months(t0, -1))
    if None in (p0_adj, c0, p12_back, p1_back):
        return None
    fwd = [_asof(adj, _add_months(t0, m)) for m in range(13)]
    if None in fwd or _add_months(t0, 12) > adj.index[-1].date() + datetime.timedelta(days=7):
        return None
    rets_m = [fwd[m + 1] / fwd[m] - 1 for m in range(12)]
    rets_q = [fwd[3 * (q + 1)] / fwd[3 * q] - 1 for q in range(4)]
    later = 1.0
    for d, ratio in (splits_all or {}).items():
        if d > t0 and ratio and ratio > 0:
            later *= ratio
    hist = adj[(adj.index.date <= t0)].dropna().iloc[-253:]
    r = [math.log(hist.iloc[i + 1] / hist.iloc[i]) for i in range(len(hist) - 1)] if len(hist) > 60 else []
    vol = stdev(r) * math.sqrt(252) if len(r) > 60 else None
    beta = None
    if bench_close is not None and len(hist) > 60:
        b = bench_close.reindex(hist.index).ffill().dropna()
        idx = [i for i in hist.index if i in b.index]
        if len(idx) > 60:
            xs = [hist[idx[i + 1]] / hist[idx[i]] - 1 for i in range(len(idx) - 1)]
            ms = [b[idx[i + 1]] / b[idx[i]] - 1 for i in range(len(idx) - 1)]
            mx, mm = sum(xs) / len(xs), sum(ms) / len(ms)
            vm = sum((m - mm) ** 2 for m in ms)
            beta = sum((x - mx) * (m - mm) for x, m in zip(xs, ms)) / vm if vm > 0 else None
    dsum = 0.0
    if divs is not None and len(divs):
        lo = _add_months(t0, -12)
        dsum = float(sum(v for d_, v in divs.items() if lo < d_.date() <= t0))
    split_win = [(str(d), float(x)) for d, x in (splits_all or {}).items() if _add_months(t0, -12) < d <= _add_months(t0, 12)]
    return dict(p0=c0 * later, rets_q=rets_q, rets_m=rets_m, mom12=p0_adj / p12_back - 1, mom12_2=p1_back / p12_back - 1,
                vol=vol, beta=beta, dy=100 * dsum / c0 if c0 else 0.0, splits=split_win)


def yahoo_download(log):
    import yfinance as yf
    out = {}
    for raw in RAW_SCENARIOS:
        sid = raw["id"]
        t0 = datetime.date.fromisoformat(SCN_T0[sid])
        start, end = _add_months(t0, -14), _add_months(t0, 13)
        tick = [st[0] for st in raw["stocks"]] + [st[0] for st in EXTRA_STOCKS.get(sid, [])]
        syms = {t: yf_symbol(t) for t in tick}
        want = sorted(set(v for v in syms.values() if v)) + [YF_BENCH]
        print("  {}: downloading {} symbols ({} to {})...".format(sid, len(want), start, end))
        data = yf.download(want, start=str(start), end=str(end), auto_adjust=False, actions=True, group_by="ticker",
                           progress=False, threads=True)

        def col(sym, field):
            try:
                ser = data[sym][field] if len(want) > 1 else data[field]
                ser = ser.dropna() if field not in ("Dividends", "Stock Splits") else ser.fillna(0)
                return ser if len(ser) else None
            except Exception:
                return None
        bench = col(YF_BENCH, "Close")
        res = {"stocks": {}}
        if bench is not None:
            bq = [_asof(bench, _add_months(t0, 3 * q)) for q in range(5)]
            bm = [_asof(bench, _add_months(t0, m)) for m in range(13)]
            if None not in bq and None not in bm:
                res["tsx_q"] = [bq[q + 1] / bq[q] - 1 for q in range(4)]
                res["tsx_m"] = [bm[m + 1] / bm[m] - 1 for m in range(12)]
        for t, sym in syms.items():
            if not sym:
                log.append("{} {}: no Yahoo symbol (delisted/merged) - built-in data kept".format(sid, t))
                continue
            close, adj, divs = col(sym, "Close"), col(sym, "Adj Close"), col(sym, "Dividends")
            if close is None or adj is None:
                log.append("{} {} ({}): no prices on Yahoo - built-in data kept".format(sid, t, sym))
                continue
            try:
                sp = yf.Ticker(sym).splits
                splits_all = {d.date(): float(x) for d, x in sp.items()} if sp is not None else {}
            except Exception:
                splits_all = {}
            divs = divs[divs > 0] if divs is not None else None
            r = yahoo_compute(close, adj, divs, splits_all, bench, t0)
            if r is None:
                log.append("{} {} ({}): history does not cover the full window - built-in data kept".format(sid, t, sym))
                continue
            r["symbol"] = sym
            res["stocks"][t] = r
        log.append("{}: Yahoo data for {} of {} stocks, benchmark {}".format(sid, len(res["stocks"]), len(syms), "OK" if "tsx_q" in res else "MISSING"))
        out[sid] = res
    return out


# ---------------------------------------------------------------- EVERY-YEAR PRICE TEST (2008 onward)
#  A fixed list of large Canadian companies still listed today (so: survivors - see the report's limitations).
#  Only prices are needed, so the price-based screens (12-2 momentum, low volatility, equal weight) can be tested
#  at every year-end, not only in the eight full periods.
YEARLY_FIRST, YEARLY_LAST = 2008, 2025            # holding years; decision date = 31 December of the year before
YEARLY_UNIVERSE = {
    "RY.TO": "Financials", "TD.TO": "Financials", "BNS.TO": "Financials", "BMO.TO": "Financials", "CM.TO": "Financials",
    "NA.TO": "Financials", "MFC.TO": "Financials", "SLF.TO": "Financials", "GWO.TO": "Financials", "POW.TO": "Financials",
    "IFC.TO": "Financials", "FFH.TO": "Financials", "BN.TO": "Financials", "X.TO": "Financials", "IAG.TO": "Financials",
    "ENB.TO": "Energy", "TRP.TO": "Energy", "SU.TO": "Energy", "CNQ.TO": "Energy", "IMO.TO": "Energy", "CVE.TO": "Energy",
    "TOU.TO": "Energy", "ARX.TO": "Energy", "CCO.TO": "Energy", "PPL.TO": "Energy", "CPX.TO": "Utilities",
    "ABX.TO": "Materials", "AEM.TO": "Materials", "K.TO": "Materials", "WPM.TO": "Materials", "FNV.TO": "Materials",
    "FM.TO": "Materials", "LUN.TO": "Materials", "TECK-B.TO": "Materials", "NTR.TO": "Materials", "CCL-B.TO": "Materials",
    "CNR.TO": "Industrials", "CP.TO": "Industrials", "WCN.TO": "Industrials", "TFII.TO": "Industrials", "CAE.TO": "Industrials",
    "ATRL.TO": "Industrials", "STN.TO": "Industrials", "WSP.TO": "Industrials", "FTT.TO": "Industrials", "TIH.TO": "Industrials",
    "AC.TO": "Industrials", "CSU.TO": "Info Tech", "OTEX.TO": "Info Tech", "GIB-A.TO": "Info Tech", "DSG.TO": "Info Tech",
    "BB.TO": "Info Tech", "SHOP.TO": "Info Tech", "T.TO": "Telecom", "BCE.TO": "Telecom", "RCI-B.TO": "Telecom",
    "QBR-B.TO": "Telecom", "FTS.TO": "Utilities", "EMA.TO": "Utilities", "H.TO": "Utilities", "AQN.TO": "Utilities",
    "CU.TO": "Utilities", "L.TO": "Cons. Staples", "MRU.TO": "Cons. Staples", "ATD.TO": "Cons. Staples", "WN.TO": "Cons. Staples",
    "SAP.TO": "Cons. Staples", "DOL.TO": "Cons. Discr.", "CTC-A.TO": "Cons. Discr.", "MG.TO": "Cons. Discr.",
    "GIL.TO": "Cons. Discr.", "QSR.TO": "Cons. Discr.", "ATZ.TO": "Cons. Discr.", "REI-UN.TO": "Real Estate",
    "CAR-UN.TO": "Real Estate", "GRT-UN.TO": "Real Estate", "FCR-UN.TO": "Real Estate", "AP-UN.TO": "Real Estate",
}
YEARLY = {}                      # {"tsx": {year: [12 monthly returns]}, "stocks": {symbol: {year: {"r": [...], "m": mom12-2, "v": vol}}}}


def _month_ends(series):
    """Last value of each calendar month: {(year, month): value}."""
    out = {}
    for ts, v in series.dropna().items():
        out[(ts.year, ts.month)] = float(v)
    return out


def yearly_compute(adj, year):
    """Price-only inputs for holding year `year` (decision date 31 Dec of year-1): 12 monthly returns, 12-2 momentum,
    trailing 1-year daily volatility. None if the stock was not trading for the whole window."""
    me = _month_ends(adj)
    seq = []
    for k in range(-12, 13):                        # month-ends Dec(y-2) ... Dec(y)
        yy, mm = year - 1 + (12 + k - 1) // 12, (12 + k - 1) % 12 + 1
        seq.append(me.get((yy, mm)))
    if None in seq:
        return None
    t0 = 12                                         # index of Dec(y-1)
    rets = [seq[t0 + i + 1] / seq[t0 + i] - 1 for i in range(12)]
    mom = seq[t0 - 1] / seq[0] - 1                  # month -12 to month -1 end (skips the most recent month)
    d0 = datetime.date(year - 1, 12, 31)
    hist = adj[adj.index.date <= d0].dropna().iloc[-253:]
    r = [math.log(hist.iloc[i + 1] / hist.iloc[i]) for i in range(len(hist) - 1)] if len(hist) > 200 else []
    vol = stdev(r) * math.sqrt(252) if r else None
    if vol is None:
        return None
    return {"r": [round(x, 6) for x in rets], "m": round(mom, 6), "v": round(vol, 6)}


def yearly_download(yf, log):
    syms = sorted(YEARLY_UNIVERSE) + [YF_BENCH]
    start, end = "{}-11-01".format(YEARLY_FIRST - 2), "{}-01-20".format(YEARLY_LAST + 1)
    print("  every-year test: downloading {} symbols ({} to {})...".format(len(syms), start, end))
    data = yf.download(syms, start=start, end=end, auto_adjust=False, actions=False, group_by="ticker", progress=False, threads=True)
    out = {"tsx": {}, "stocks": {}, "sector": dict(YEARLY_UNIVERSE)}
    try:
        bench = data[YF_BENCH]["Close"].dropna()
        bme = _month_ends(bench)
        for y in range(YEARLY_FIRST, YEARLY_LAST + 1):
            seq = [bme.get((y - 1, 12))] + [bme.get((y, m)) for m in range(1, 13)]
            if None not in seq:
                out["tsx"][str(y)] = [round(seq[i + 1] / seq[i] - 1, 6) for i in range(12)]
    except Exception:
        pass
    for sym in syms[:-1]:
        try:
            adj = data[sym]["Adj Close"].dropna()
        except Exception:
            adj = None
        if adj is None or not len(adj):
            log.append("every-year {}: no prices on Yahoo".format(sym))
            continue
        per = {}
        for y in range(YEARLY_FIRST, YEARLY_LAST + 1):
            r = yearly_compute(adj, y)
            if r:
                per[str(y)] = r
        if per:
            out["stocks"][sym] = per
    n = sum(1 for y in range(YEARLY_FIRST, YEARLY_LAST + 1) if str(y) in out["tsx"])
    log.append("every-year test: {} stocks, {} years with benchmark".format(len(out["stocks"]), n))
    return out


def yahoo_bootstrap(argv):
    """Install yfinance if needed, then download & freeze Yahoo data before the game window opens."""
    global YAHOO, DATA_SOURCE, YEARLY
    if "--no-yahoo" in argv:
        return
    old = None

    def use_old(why):
        global YAHOO, DATA_SOURCE, YEARLY
        if old:
            YAHOO, DATA_SOURCE = old["scenarios"], "Yahoo Finance (frozen {})".format(old["meta"]["downloaded"])
            YEARLY = old.get("yearly", {}) or {}
            print(why + " Using the saved Yahoo data from {} instead.".format(old["meta"]["downloaded"]))
        else:
            print(why + " Using built-in approximate data.")
    if os.path.exists(YAHOO_CACHE):
        try:
            with open(YAHOO_CACHE, encoding="utf-8") as f:
                old = json.load(f)
        except Exception:
            old = None
    if old and ("--refresh-data" not in argv or WEB):
        complete = all(r["id"] in old["scenarios"] for r in RAW_SCENARIOS) and (old.get("yearly") or {}).get("stocks")
        if complete or WEB or "--keep-data" in argv:
            YAHOO, DATA_SOURCE = old["scenarios"], "Yahoo Finance (frozen {})".format(old["meta"]["downloaded"])
            YEARLY = old.get("yearly", {}) or {}
            print("Market data: " + DATA_SOURCE)
            return
        print("The saved Yahoo data is missing the newer periods - downloading again (one time).")
    if WEB:                                 # the browser cannot download: it uses the frozen file shipped with the page
        return
    print("=" * 70 + "\nSTEP 1 - Market data from Yahoo Finance\n" + "=" * 70)
    try:
        import yfinance  # noqa: F401
    except ImportError:
        print("Installing yfinance (one time)...")
        import subprocess
        import importlib
        for extra in ([], ["--user"], ["--break-system-packages"]):
            if subprocess.call([sys.executable, "-m", "pip", "install", "-q", "yfinance"] + extra) == 0:
                break
        importlib.invalidate_caches()
        try:
            import yfinance  # noqa: F401
        except ImportError:
            use_old("Could not install yfinance.")
            return
    log = []
    try:
        data = yahoo_download(log)
        try:
            import yfinance as yf
            yearly = yearly_download(yf, log)
        except Exception as e:
            yearly = {}
            log.append("every-year test: download failed ({})".format(type(e).__name__))
    except Exception as e:
        use_old("Yahoo download failed ({}).".format(type(e).__name__))
        return
    if not any(d["stocks"] for d in data.values()):
        use_old("Yahoo returned no usable data.")
        return
    stamp = datetime.date.today().isoformat()
    try:
        with open(YAHOO_CACHE, "w", encoding="utf-8") as f:
            json.dump({"meta": {"downloaded": stamp, "source": "Yahoo Finance via yfinance", "benchmark": YF_BENCH}, "scenarios": data,
                       "yearly": yearly}, f)
        with open(YAHOO_LOG, "w", encoding="utf-8") as f:
            f.write("TCF Analyst Academy - Yahoo Finance download log ({})\n\n".format(stamp) + "\n".join(log))
    except OSError:
        pass
    YAHOO, DATA_SOURCE, YEARLY = data, "Yahoo Finance (frozen {})".format(stamp), yearly
    print("\n".join(log[-5:]))
    print("Saved to {}. Starting the game...".format(os.path.basename(YAHOO_CACHE)))


def apply_yahoo(scn):
    """Overwrite a scenario's built-in prices with frozen Yahoo data where available."""
    yd = YAHOO.get(scn.raw["id"])
    if not yd:
        return
    if yd.get("tsx_q"):
        for q in range(4):
            shift = yd["tsx_q"][q] - sum(scn.bench_w[s] * scn.sector_r[s][q] for s in SECTORS)
            for s in SECTORS:
                scn.sector_r[s][q] += shift            # keeps attribution consistent with the Yahoo benchmark
        scn.tsx_r = list(yd["tsx_q"])
        scn.tsx_m = list(yd.get("tsx_m") or [])
    for st in scn.stocks:
        r = yd["stocks"].get(st.ticker)
        if not r:
            continue
        st.rets = list(r["rets_q"])
        st.rets_m = list(r["rets_m"])
        st.path = [r["p0"]]
        for x in st.rets:
            st.path.append(st.path[-1] * (1 + x))
        st.mom, st.mom122 = 100 * r["mom12"], 100 * r["mom12_2"]
        st.rvol = r["vol"]
        if r.get("beta") is not None:
            st.beta = round(r["beta"], 2)
        st.dy = r["dy"]
        st.src = "Yahoo"
        st.splits = r.get("splits", [])


# ---------------------------------------------------------------- FUNDAMENTALS (approximate, as of each decision date)
#  Per core stock: (market cap $B CAD, price/book or None, revenue growth % (last fiscal year), EBITDA margin % or None
#  for banks/insurers, operating profitability % of book equity or None, total-asset growth %).
#  APPROXIMATE training values from annual reports of the period - verify with Capital IQ before research use.
#  Yahoo Finance cannot supply point-in-time accounting history, so these stay built-in.
FUND = {
    "gfc": {"RIM": (68, 10.0, 98, 32, 40, 55), "NT": (4.2, 1.4, -3, 6, -5, -5), "MFC": (55, 2.2, 5, None, 17, 3),
            "RY": (61, 2.6, 7, None, 21, 18), "TD": (51, 2.0, 8, None, 18, 12), "POT": (73, 8.5, 45, 50, 45, 25),
            "TCK": (21, 1.6, -2, 45, 20, 10), "ABX": (40, 2.3, 10, 45, 12, 5), "ECA": (69, 3.0, 4, 55, 20, 8),
            "SU": (55, 3.3, 7, 35, 26, 30), "THI": (5.3, 4.8, 9, 28, 28, 6), "BCE": (28, 2.3, 1, 40, 12, 0),
            "FTS": (4.6, 1.9, 20, 22, 10, 30), "CNR": (25, 2.7, 2, 47, 21, 2), "SC": (12, 3.8, 9, 12, 18, 10)},
    "covid": {"SHOP": (60, 21.0, 47, 2, -3, 120), "LSPD": (3.3, 5.0, 70, -20, -15, 120), "AC": (12.6, 3.0, 5, 18, 30, 10),
              "CNR": (84, 4.5, 7, 50, 22, 8), "SU": (65, 1.5, 2, 34, 7, 0), "ENB": (105, 1.7, -7, 28, 9, 2),
              "RY": (147, 2.0, 8, None, 16, 7), "MFC": (51, 1.2, 3, None, 12, 8), "ABX": (42, 1.6, 34, 47, 10, 20),
              "NTR": (36, 1.3, 3, 22, 7, 2), "DOL": (14, None, 6, 28, None, 30), "CTC.A": (8.6, 2.0, 5, 13, 16, 6),
              "CGX": (2.1, 3.5, 7, 22, 11, 60), "FTS": (25, 1.4, 2, 45, 9, 3), "L": (24, 2.1, 3, 10, 9, 12),
              "REI.UN": (8.5, 0.95, 2, 60, 9, 1)},
    "hikes2022": {"SHOP": (218, 20.0, 57, 15, 3, 70), "LSPD": (7.3, 2.0, 150, -15, -8, 130), "CSU": (50, 18.0, 29, 25, 35, 35),
                  "CNQ": (63, 1.6, 60, 45, 20, 2), "CVE": (31, 1.3, 220, 18, 6, 60), "TOU": (14, 1.6, 120, 60, 22, 30),
                  "RY": (191, 2.0, 5, None, 18, 8), "TD": (176, 1.8, 0, None, 15, 4), "NTR": (53, 1.8, 34, 25, 14, 9),
                  "TECK.B": (19, 1.0, 45, 45, 11, 4), "CP": (85, 6.0, 0, 55, 22, 75), "DOL": (19, None, 8, 31, None, 6),
                  "L": (35, 3.1, 2, 12, 15, 2), "FTS": (29, 1.4, 4, 45, 8, 4), "BCE": (60, 2.6, 2, 42, 13, 2),
                  "AP.UN": (5.6, 0.8, 3, 62, 6, 9)},
    "oil2014": {"CPG": (19, 2.0, 30, 60, 8, 25), "SU": (67, 1.7, 1, 30, 11, 3), "CNQ": (53, 2.1, 13, 50, 13, 6),
                "BTE": (8.0, 2.0, 15, 55, 12, 70), "ECA": (18.5, 1.5, -5, 45, 2, -10), "RY": (110, 2.3, 6, None, 19, 7),
                "CNR": (58, 4.3, 7, 48, 25, 6), "CP": (34, 4.4, 8, 40, 17, 2), "TCK.B": (14, 0.6, -10, 30, 4, 3),
                "ABX": (23, 1.6, -14, 40, -30, -30), "CSU": (5.7, 12.0, 25, 22, 35, 30), "DOL": (6.0, 5.5, 11, 22, 40, 8),
                "ATD.B": (16, 4.0, 4, 5, 22, 5), "FTS": (7.1, 1.4, 26, 35, 7, 40), "BCE": (40, 2.7, 3, 41, 15, 18)},
}
#  For the other stocks only sector-typical estimates are available - shown with a "~" in the tables.
SECTOR_EBITDA = {"Energy": 40, "Materials": 30, "Financials": None, "Industrials": 18, "Info Tech": 20, "Utilities": 40,
                 "Cons. Staples": 10, "Cons. Discr.": 15, "Telecom": 38, "Real Estate": 55, "Health Care": 20}
SECTOR_REVG = {"gfc": {"Energy": 10, "Materials": 20, "Financials": 8, "Industrials": 6, "Info Tech": 10, "Utilities": 5,
                       "Cons. Staples": 6, "Cons. Discr.": 5, "Telecom": 2, "Real Estate": 5},
               "oil2014": {"Energy": 6, "Materials": -5, "Financials": 6, "Industrials": 6, "Info Tech": 12, "Utilities": 5,
                           "Cons. Staples": 5, "Cons. Discr.": 6, "Telecom": 3, "Real Estate": 4},
               "covid": {"Energy": -5, "Materials": 2, "Financials": 6, "Industrials": 5, "Info Tech": 20, "Utilities": 3,
                         "Cons. Staples": 4, "Cons. Discr.": 4, "Telecom": 2, "Real Estate": 3},
               "hikes2022": {"Energy": 60, "Materials": 30, "Financials": 5, "Industrials": 12, "Info Tech": 30, "Utilities": 4,
                             "Cons. Staples": 4, "Cons. Discr.": 15, "Telecom": 3, "Real Estate": 2}}


# ====================================================================================================
#  FOUR MORE FULL PERIODS (2011, 2016, 2018, 2023) - same structure as the first four.
#  Built-in prices/returns are approximate and are replaced by the frozen Yahoo Finance data when available.
#  Fundamentals are APPROXIMATE training values from annual reports of the period - verify with Capital IQ.
# ====================================================================================================
RAW_SCENARIOS.extend([
    {
        "id": "euro2011",
        "reveal_date": "June 30, 2011",
        "reveal_title": "THE 2011 EURO CRISIS & US DOWNGRADE",
        "reveal_text": "Greece was on the brink and US politicians were fighting over the debt ceiling. In August 2011 S&P cut the US "
                       "credit rating for the first time, European bank stocks collapsed and gold hit a record US$1,900 before falling. "
                       "Miners and energy producers slumped; telecoms, pipelines, utilities and consumer names held up as investors "
                       "hunted for safety and yield.",
        "quarters": ["Q3 2011", "Q4 2011", "Q1 2012", "Q2 2012"],
        "macro": [
            dict(rate=1.00, y10=3.10, cpi=3.7, oil=95, cad=1.03, unemp=7.4, gdp=3.6, tsx12=17),
            dict(rate=1.00, y10=2.15, cpi=3.2, oil=79, cad=0.95, unemp=7.1, gdp=-0.4),
            dict(rate=1.00, y10=1.94, cpi=2.9, oil=99, cad=0.98, unemp=7.5, gdp=3.5),
            dict(rate=1.00, y10=2.11, cpi=2.6, oil=103, cad=1.00, unemp=7.2, gdp=1.8),
            dict(rate=1.00, y10=1.74, cpi=2.0, oil=85, cad=0.98, unemp=7.2, gdp=1.9),
        ],
        "news": [
            ["Europe debates a second bailout for a member state",
             "US lawmakers deadlocked over the government's debt limit",
             "Gold trading near record highs",
             "Canadian banks report record profits",
             "A Canadian smartphone maker is losing market share fast"],
            ["A ratings agency downgrades US government debt",
             "European bank shares plunge on sovereign-debt fears",
             "Gold briefly tops US$1,900, then falls",
             "US Fed pledges to keep rates near zero for two years"],
            ["Europe agrees to enlarge its rescue fund",
             "A smartphone maker writes down unsold tablets",
             "Canadian housing market still strong",
             "Oil climbs back near US$100"],
            ["Europe's central bank floods banks with cheap 3-year loans",
             "A member state completes a record debt restructuring",
             "Stocks rally from their autumn lows",
             "North American natural gas falls to a 10-year low"],
            ["Bank of Canada hints that rate hikes may come later",
             "Europe's crisis spreads to a big southern economy's banks",
             "Gold miners hit by rising costs",
             "Oil slides below US$85"],
        ],
        "bench_w": {"Financials": 30, "Energy": 26, "Materials": 22, "Industrials": 6, "Info Tech": 2,
                    "Telecom": 5, "Utilities": 2, "Cons. Staples": 3, "Cons. Discr.": 4, "Real Estate": 2},
        "sector_r": {"Energy": [-18, 9, -3, -12], "Materials": [-15, -8, -5, -12], "Financials": [-10, 7, 7, -6],
                     "Industrials": [-8, 10, 5, -3], "Info Tech": [-15, -15, 5, -20], "Utilities": [-2, 6, -1, 2],
                     "Cons. Staples": [3, 3, 2, 3], "Cons. Discr.": [-12, 3, 12, -5], "Telecom": [0, 7, 3, 4],
                     "Real Estate": [-5, 7, 5, 2]},
        "stocks": [
            ("RIM", "Research In Motion", "Info Tech", 27.9, [-25, -30, 0, -49], 5, 0.0, 1.7, -55, 0.0, "Smartphone maker losing share to rivals"),
            ("CSU", "Constellation Software", "Info Tech", 72.0, [5, 8, 5, 10], 30, 0.0, 0.6, 45, 0.3, "Serial acquirer of niche software businesses"),
            ("RY", "Royal Bank of Canada", "Financials", 55.0, [-10, 8, 6, -7], 12, 3.9, 0.9, 5, None, "Largest Canadian bank"),
            ("TD", "TD Bank", "Financials", 81.5, [-8, 4, 7, -5], 12, 3.4, 0.8, 10, None, "Big-5 bank with large US retail arm"),
            ("MFC", "Manulife Financial", "Financials", 17.0, [-32, -5, 16, -17], 10, 3.0, 1.6, -10, 0.3, "Life insurer & wealth manager"),
            ("ABX", "Barrick Gold", "Materials", 43.7, [12, -6, -5, -12], 11, 1.0, 0.6, 5, 0.4, "Gold miner"),
            ("TCK.B", "Teck Resources", "Materials", 49.0, [-30, -9, 0, -13], 10, 1.2, 1.6, 20, 0.3, "Miner: steelmaking coal, copper, zinc"),
            ("SU", "Suncor Energy", "Energy", 37.7, [-29, 10, 11, -9], 12, 1.1, 1.4, 20, 0.3, "Integrated oil sands producer"),
            ("CNQ", "Canadian Natural Resources", "Energy", 40.4, [-24, 24, -13, -18], 16, 0.9, 1.3, 15, 0.4, "Oil sands & conventional oil producer"),
            ("ENB", "Enbridge", "Energy", 31.3, [3, 10, 5, 9], 22, 3.3, 0.5, 25, 1.5, "Oil & gas pipelines plus gas utility"),
            ("CNR", "CN Rail", "Industrials", 77.0, [-9, 14, -1, 9], 16, 1.7, 0.8, 25, 0.6, "Transcontinental freight railway"),
            ("BCE", "BCE Inc.", "Telecom", 37.9, [-2, 7, 2, 5], 13, 5.4, 0.4, 20, 0.9, "Telecom carrier: wireless, internet, media"),
            ("FTS", "Fortis", "Utilities", 32.4, [-2, 5, -2, 4], 19, 3.6, 0.3, 10, 1.5, "Regulated electric & gas utility"),
            ("DOL", "Dollarama", "Cons. Discr.", 33.0, [12, 20, 15, 15], 20, 0.0, 0.6, 35, 0.4, "Discount variety retailer"),
            ("MG", "Magna International", "Cons. Discr.", 52.0, [-33, -2, 40, -16], 8, 1.9, 1.5, 25, 0.1, "Auto parts maker"),
            ("REI.UN", "RioCan REIT", "Real Estate", 26.0, [-3, 7, 2, 3], 18, 5.3, 0.6, 15, 1.0, "Shopping-centre REIT"),
        ],
    },
    {
        "id": "oil2016",
        "reveal_date": "December 31, 2015",
        "reveal_title": "THE 2016 COMMODITY REBOUND",
        "reveal_text": "Oil had fallen below US$40 and Canada had just been through a commodity-led recession. Crude bottomed near "
                       "US$26 in February 2016 and nearly doubled by year-end. Miners such as Teck rose several-fold, banks rallied "
                       "after the US election, and the TSX gained about 18% - while 2015's safe winners lagged.",
        "quarters": ["Q1 2016", "Q2 2016", "Q3 2016", "Q4 2016"],
        "macro": [
            dict(rate=0.50, y10=1.39, cpi=1.4, oil=37, cad=0.72, unemp=7.1, gdp=2.3, tsx12=-11),
            dict(rate=0.50, y10=1.23, cpi=1.4, oil=38, cad=0.77, unemp=7.1, gdp=0.8),
            dict(rate=0.50, y10=1.06, cpi=1.5, oil=48, cad=0.77, unemp=6.8, gdp=2.4),
            dict(rate=0.50, y10=1.00, cpi=1.1, oil=48, cad=0.76, unemp=7.0, gdp=-1.6),
            dict(rate=0.50, y10=1.72, cpi=1.2, oil=54, cad=0.74, unemp=6.8, gdp=3.5),
        ],
        "news": [
            ["Oil below US$40 after an 18-month slide",
             "Canada slipped into a mild recession earlier this year",
             "US Fed raises rates for the first time in nearly a decade",
             "Loonie at its weakest in more than a decade",
             "Energy companies cut thousands of jobs"],
            ["Oil bottoms near US$26, then rebounds",
             "Canadian drugmaker's shares collapse on accounting doubts",
             "Gold posts its best quarter in decades",
             "Central banks in Europe and Japan push rates below zero"],
            ["Wildfire forces the evacuation of an oil sands city",
             "UK votes to leave the European Union",
             "Oil recovers toward US$50",
             "Bond yields hit record lows"],
            ["Ottawa unveils a national carbon-pricing plan",
             "Metal prices recover on China stimulus",
             "Steelmaking coal prices triple",
             "Bank stocks grind higher"],
            ["OPEC agrees to its first production cut in eight years",
             "A surprise US election result sparks a 'reflation' rally",
             "Bond yields jump; bank stocks surge",
             "Gold slides as the US dollar strengthens"],
        ],
        "bench_w": {"Financials": 37, "Energy": 20, "Materials": 10, "Industrials": 9, "Info Tech": 3,
                    "Telecom": 5, "Utilities": 3, "Cons. Staples": 4, "Cons. Discr.": 6, "Real Estate": 3},
        "sector_r": {"Energy": [5, 8, 3, 8], "Materials": [25, 15, -5, -5], "Financials": [-1, 3, 5, 12],
                     "Industrials": [3, -2, 8, 3], "Info Tech": [3, 3, 15, 0], "Utilities": [8, 5, -1, -3],
                     "Cons. Staples": [2, 4, -3, 2], "Cons. Discr.": [-3, 3, 4, 3], "Telecom": [5, 4, -1, 0],
                     "Real Estate": [5, 5, 2, -3]},
        "stocks": [
            ("SU", "Suncor Energy", "Energy", 35.7, [2, 5, 0, 15], 40, 3.2, 1.2, -10, 0.4, "Integrated oil sands producer"),
            ("CNQ", "Canadian Natural Resources", "Energy", 30.2, [16, 19, 0, 2], None, 3.1, 1.4, -30, 0.5, "Oil sands & conventional oil producer"),
            ("ENB", "Enbridge", "Energy", 46.0, [8, 8, 5, -2], 30, 4.6, 0.7, -20, 1.7, "Oil & gas pipelines plus gas utility"),
            ("TECK.B", "Teck Resources", "Materials", 5.5, [80, 30, 83, 14], None, 1.8, 1.9, -65, 0.6, "Miner: steelmaking coal, copper, zinc"),
            ("ABX", "Barrick Gold", "Materials", 10.2, [72, 56, -16, -7], None, 1.1, 0.9, -35, 1.0, "Gold miner cutting its debt"),
            ("RY", "Royal Bank of Canada", "Financials", 74.2, [-3, 3, 5, 15], 11, 4.3, 0.9, 0, None, "Largest Canadian bank"),
            ("TD", "TD Bank", "Financials", 54.2, [2, -1, 4, 15], 12, 3.9, 0.9, 0, None, "Big-5 bank with large US retail arm"),
            ("MFC", "Manulife Financial", "Financials", 20.7, [-10, -2, 7, 23], 12, 3.3, 1.3, 5, 0.3, "Life insurer & wealth manager"),
            ("CNR", "CN Rail", "Industrials", 77.3, [5, -5, 9, 8], 19, 1.9, 0.9, 5, 0.6, "Transcontinental freight railway"),
            ("CP", "Canadian Pacific", "Industrials", 176.5, [-3, -3, 20, -4], 16, 0.8, 1.2, -20, 1.6, "Railway that just failed to buy a US rival"),
            ("SHOP", "Shopify", "Info Tech", 35.7, [3, 8, 41, 3], None, 0.0, 1.5, 20, 0.0, "E-commerce software platform; recent IPO"),
            ("CSU", "Constellation Software", "Info Tech", 577.0, [10, 10, 15, 9], 60, 0.9, 0.6, 25, 0.5, "Serial acquirer of niche software businesses"),
            ("DOL", "Dollarama", "Cons. Discr.", 80.0, [7, 2, 10, 2], 30, 0.4, 0.6, 35, 1.0, "Discount variety retailer"),
            ("L", "Loblaw", "Cons. Staples", 65.3, [3, 5, -3, 3], 25, 1.6, 0.4, 15, 1.0, "Grocery & pharmacy retailer"),
            ("FTS", "Fortis", "Utilities", 37.4, [9, 4, -1, -2], 17, 3.9, 0.3, 5, 1.5, "Regulated utility; agreed to buy a US power-line company"),
            ("BCE", "BCE Inc.", "Telecom", 53.5, [6, 3, -1, 1], 17, 4.9, 0.4, 5, 1.1, "Telecom carrier: wireless, internet, media"),
        ],
    },
    {
        "id": "selloff2018",
        "reveal_date": "December 31, 2017",
        "reveal_title": "THE 2018 RATE HIKES & Q4 SELL-OFF",
        "reveal_text": "Rates were rising in Canada and the US, trade tensions flared over tariffs and NAFTA, and Canadian heavy oil "
                       "sold at record discounts. Cannabis was legalised in October. In the fourth quarter oil fell about 40% and "
                       "stocks had their worst quarter in years; the TSX lost about 12% for the year, with energy and cyclicals "
                       "hit hardest and gold, utilities and software holding up best.",
        "quarters": ["Q1 2018", "Q2 2018", "Q3 2018", "Q4 2018"],
        "macro": [
            dict(rate=1.00, y10=2.05, cpi=2.1, oil=60, cad=0.80, unemp=5.7, gdp=1.7, tsx12=6),
            dict(rate=1.25, y10=2.09, cpi=2.2, oil=65, cad=0.78, unemp=5.8, gdp=1.7),
            dict(rate=1.25, y10=2.17, cpi=2.2, oil=74, cad=0.76, unemp=6.0, gdp=1.3),
            dict(rate=1.50, y10=2.43, cpi=2.8, oil=73, cad=0.77, unemp=5.9, gdp=2.9),
            dict(rate=1.75, y10=1.97, cpi=1.7, oil=45, cad=0.73, unemp=5.6, gdp=2.0),
        ],
        "news": [
            ["Bank of Canada has raised rates twice since the summer",
             "US passes large corporate tax cuts",
             "Talks to renegotiate a North American trade deal drag on",
             "Canadian heavy oil selling at a steep discount",
             "Cannabis producers' shares soar ahead of legalisation"],
            ["US imposes tariffs on solar panels and washing machines",
             "Volatility spikes; a short-volatility fund collapses",
             "BoC raises rates to 1.25%",
             "A data-privacy scandal hits social-media stocks"],
            ["US tariffs Canadian steel & aluminum; Canada retaliates",
             "Ottawa agrees to buy an oil pipeline expansion",
             "Oil tops US$70",
             "US Fed hikes for the second time this year"],
            ["A new North American trade deal is reached at the wire",
             "BoC raises rates to 1.50%",
             "A currency crisis in an emerging market rattles investors",
             "US 10-year yield heads above 3%"],
            ["Recreational cannabis becomes legal",
             "Oil drops 40% in two months; record heavy-oil discount",
             "Alberta orders oil production cuts",
             "US Fed hikes again; worst December for stocks in decades"],
        ],
        "bench_w": {"Financials": 35, "Energy": 20, "Materials": 11, "Industrials": 9, "Info Tech": 4,
                    "Telecom": 5, "Utilities": 3, "Cons. Staples": 4, "Cons. Discr.": 6, "Real Estate": 3},
        "sector_r": {"Energy": [-8, 12, -3, -20], "Materials": [-5, 5, -10, 2], "Financials": [-3, 2, 1, -10],
                     "Industrials": [-2, 7, 6, -12], "Info Tech": [8, 10, 7, -15], "Utilities": [-6, 3, -2, 0],
                     "Cons. Staples": [-5, 5, 0, -6], "Cons. Discr.": [-6, 3, -5, -12], "Telecom": [-6, 3, 3, -5],
                     "Real Estate": [-2, 4, 0, -4]},
        "stocks": [
            ("SHOP", "Shopify", "Info Tech", 127.0, [20, 15, 13, -8], None, 0.0, 1.6, 140, 0.0, "E-commerce software platform for merchants"),
            ("CSU", "Constellation Software", "Info Tech", 762.0, [12, 1, -3, -8], 60, 0.7, 0.6, 40, 0.6, "Serial acquirer of niche software businesses"),
            ("RY", "Royal Bank of Canada", "Financials", 102.6, [-3, 1, 5, -12], 13, 3.6, 0.8, 15, None, "Largest Canadian bank"),
            ("TD", "TD Bank", "Financials", 73.6, [-1, 3, 3, -12], 13, 3.5, 0.8, 15, None, "Big-5 bank with large US retail arm"),
            ("MFC", "Manulife Financial", "Financials", 26.2, [-7, -5, 1, -16], 11, 3.0, 1.3, 25, 0.3, "Life insurer & wealth manager"),
            ("SU", "Suncor Energy", "Energy", 46.1, [-6, 20, -6, -22], 16, 2.8, 1.1, 15, 0.3, "Integrated oil sands producer"),
            ("CNQ", "Canadian Natural Resources", "Energy", 44.9, [-10, 21, -11, -24], 18, 2.4, 1.3, 10, 0.5, "Oil sands & conventional oil producer"),
            ("ENB", "Enbridge", "Energy", 49.2, [-18, 16, -11, 1], 20, 5.5, 0.7, -15, 1.2, "Pipelines; just merged with a US pipeline company"),
            ("CNR", "CN Rail", "Industrials", 103.7, [-9, 14, 8, -13], 18, 1.6, 0.8, 20, 0.6, "Transcontinental freight railway"),
            ("CP", "Canadian Pacific", "Industrials", 229.6, [-1, 6, 14, -12], 19, 1.0, 1.0, 15, 1.6, "Freight railway"),
            ("ABX", "Barrick Gold", "Materials", 18.2, [-12, 6, -15, 29], 15, 0.8, 0.5, -10, 0.6, "Gold miner"),
            ("NTR", "Nutrien", "Materials", 59.4, [-6, 11, 7, -6], None, 3.5, 0.9, 25, 0.5, "Fertilizer producer & farm retailer formed by a merger"),
            ("DOL", "Dollarama", "Cons. Discr.", 157.0, [-5, 2, -18, -10], 30, 0.3, 0.6, 40, 1.0, "Discount variety retailer"),
            ("L", "Loblaw", "Cons. Staples", 68.3, [-7, 0, 5, -9], 18, 1.6, 0.4, 0, 1.0, "Grocery & pharmacy retailer; bread price-fixing probe"),
            ("BCE", "BCE Inc.", "Telecom", 60.3, [-10, 3, 4, -8], 17, 4.9, 0.4, 5, 1.2, "Telecom carrier: wireless, internet, media"),
            ("FTS", "Fortis", "Utilities", 46.1, [-10, 3, 2, 5], 18, 3.6, 0.3, 10, 1.4, "Regulated electric & gas utility"),
        ],
    },
    {
        "id": "rates2023",
        "reveal_date": "December 31, 2022",
        "reveal_title": "THE 2023 BANKING SCARE & AI RALLY",
        "reveal_text": "Inflation was still near 7% and the BoC had raised rates to 4.25%. In March 2023 Silicon Valley Bank failed and "
                       "Credit Suisse was rescued; the BoC went on to 5% and bond yields hit 16-year highs in October before a "
                       "year-end rally. AI excitement lifted tech - Shopify more than doubled - while telecoms, utilities and "
                       "fertilizer stocks lagged.",
        "quarters": ["Q1 2023", "Q2 2023", "Q3 2023", "Q4 2023"],
        "macro": [
            dict(rate=4.25, y10=3.30, cpi=6.8, oil=80, cad=0.74, unemp=5.1, gdp=2.9, tsx12=-9),
            dict(rate=4.50, y10=2.90, cpi=5.2, oil=75, cad=0.74, unemp=5.0, gdp=0.0),
            dict(rate=4.75, y10=3.27, cpi=3.4, oil=70, cad=0.76, unemp=5.4, gdp=3.1),
            dict(rate=5.00, y10=4.03, cpi=4.0, oil=91, cad=0.74, unemp=5.5, gdp=-0.2),
            dict(rate=5.00, y10=3.11, cpi=3.1, oil=72, cad=0.76, unemp=5.8, gdp=-1.1),
        ],
        "news": [
            ["Inflation still near 7% after a year of rate hikes",
             "BoC raises rates to 4.25%",
             "A new AI chatbot reaches a million users in five days",
             "Canadian home prices well below their peak",
             "Big tech stocks end a bruising year"],
            ["BoC raises to 4.50% and announces a pause",
             "A large US tech-focused bank fails after a deposit run",
             "A troubled global bank is taken over in an emergency deal",
             "Chip and software stocks rally on AI excitement"],
            ["BoC surprises with another hike to 4.75%",
             "US borrowing-limit standoff resolved at the last minute",
             "A chipmaker forecasts record AI demand; its stock soars",
             "Wildfires burn a record area of Canadian forest"],
            ["BoC raises to 5.00%",
             "Bond yields climb to 16-year highs",
             "Oil rises above US$90 on producer cuts",
             "Telecom and utility stocks slump as rates rise"],
            ["Inflation eases; markets bet on rate cuts next year",
             "Bonds and stocks rally sharply in the last two months",
             "Oil slides back toward US$70",
             "Office and retail landlords remain under pressure"],
        ],
        "bench_w": {"Financials": 31, "Energy": 18, "Industrials": 13, "Materials": 11, "Info Tech": 8,
                    "Telecom": 4, "Utilities": 4, "Cons. Staples": 4, "Cons. Discr.": 4, "Real Estate": 2},
        "sector_r": {"Energy": [-3, 2, 12, -7], "Materials": [10, -5, -8, 8], "Financials": [-1, -1, -4, 11],
                     "Industrials": [5, 4, -4, 8], "Info Tech": [30, 10, -8, 20], "Utilities": [3, -2, -10, 8],
                     "Cons. Staples": [5, -2, -3, 5], "Cons. Discr.": [8, 2, -6, 5], "Telecom": [5, -3, -10, 3],
                     "Real Estate": [3, -3, -8, 10]},
        "stocks": [
            ("SHOP", "Shopify", "Info Tech", 47.0, [38, 32, -14, 40], None, 0.0, 2.0, -70, 0.1, "E-commerce software platform for merchants"),
            ("CSU", "Constellation Software", "Info Tech", 2114.0, [27, 8, 3, 9], 90, 0.3, 0.8, -5, 0.6, "Serial acquirer of niche software businesses"),
            ("RY", "Royal Bank of Canada", "Financials", 127.3, [-4, -5, -3, 19], 12, 4.2, 0.8, -5, None, "Largest Canadian bank; buying a foreign bank's Canadian unit"),
            ("TD", "TD Bank", "Financials", 87.7, [-6, -6, -1, 12], 11, 4.4, 0.8, -10, None, "Big-5 bank; agreed to buy a US regional bank"),
            ("MFC", "Manulife Financial", "Financials", 24.2, [8, -3, -4, 21], 9, 5.3, 1.1, -2, 0.3, "Life insurer & wealth manager"),
            ("SU", "Suncor Energy", "Energy", 42.9, [-2, -6, 18, -8], 7, 4.8, 1.3, 30, 0.4, "Integrated oil sands producer with a new CEO"),
            ("CNQ", "Canadian Natural Resources", "Energy", 75.2, [1, 2, 17, -5], 8, 4.5, 1.3, 40, 0.3, "Oil sands & conventional oil producer"),
            ("ENB", "Enbridge", "Energy", 52.9, [3, -5, -8, 3], 18, 6.7, 0.7, 5, 1.3, "Oil & gas pipelines plus gas utility"),
            ("CNR", "CN Rail", "Industrials", 161.0, [-1, -1, -8, 14], 22, 1.8, 0.8, 4, 0.7, "Transcontinental freight railway"),
            ("CP", "Canadian Pacific Kansas City", "Industrials", 103.4, [1, 3, -2, -1], 28, 0.7, 0.9, 13, 0.5, "Railway; US/Mexico railway merger approved"),
            ("ABX", "Barrick Gold", "Materials", 23.3, [6, -8, -11, 20], 20, 2.0, 0.6, -5, 0.2, "Gold & copper miner"),
            ("NTR", "Nutrien", "Materials", 98.9, [-7, -16, 6, -10], 7, 2.5, 0.9, 5, 0.4, "Fertilizer producer & farm retailer"),
            ("DOL", "Dollarama", "Cons. Discr.", 79.2, [2, 12, -2, 7], 30, 0.3, 0.6, 25, None, "Discount variety retailer"),
            ("L", "Loblaw", "Cons. Staples", 119.7, [3, -2, -1, 8], 20, 1.4, 0.3, 16, 1.0, "Grocery & pharmacy retailer"),
            ("BCE", "BCE Inc.", "Telecom", 59.5, [2, -1, -15, 1], 20, 6.2, 0.4, -10, 1.6, "Telecom carrier: wireless, internet, media"),
            ("FTS", "Fortis", "Utilities", 54.2, [3, 1, -12, 9], 19, 4.2, 0.3, -12, 1.4, "Regulated electric & gas utility"),
        ],
    },
])

MACRO_EXTRA.update({
    "euro2011": [dict(gas=4.4, gold=1505, copper=4.20, fed=0.25), dict(gas=3.7, gold=1620, copper=3.12, fed=0.25),
                 dict(gas=3.0, gold=1565, copper=3.43, fed=0.25), dict(gas=2.1, gold=1670, copper=3.83, fed=0.25),
                 dict(gas=2.8, gold=1600, copper=3.47, fed=0.25)],
    "oil2016": [dict(gas=2.28, gold=1060, copper=2.13, fed=0.50), dict(gas=1.96, gold=1235, copper=2.19, fed=0.50),
                dict(gas=2.92, gold=1320, copper=2.20, fed=0.50), dict(gas=2.90, gold=1315, copper=2.18, fed=0.50),
                dict(gas=3.72, gold=1150, copper=2.50, fed=0.75)],
    "selloff2018": [dict(gas=2.95, gold=1300, copper=3.30, fed=1.50), dict(gas=2.73, gold=1325, copper=3.03, fed=1.75),
                    dict(gas=2.92, gold=1250, copper=2.95, fed=2.00), dict(gas=3.01, gold=1190, copper=2.80, fed=2.25),
                    dict(gas=2.94, gold=1280, copper=2.63, fed=2.50)],
    "rates2023": [dict(gas=4.48, gold=1825, copper=3.81, fed=4.50), dict(gas=2.22, gold=1970, copper=4.09, fed=5.00),
                  dict(gas=2.80, gold=1920, copper=3.75, fed=5.25), dict(gas=2.93, gold=1870, copper=3.75, fed=5.50),
                  dict(gas=2.51, gold=2065, copper=3.89, fed=5.50)],
})

EXTRA_STOCKS.update({
    "euro2011": [
        ("BNS", "Scotiabank", "Financials", 58.0, -8, 12, 3.6, 0.9, 15, None, "Big-5 bank with a Latin American arm"),
        ("BMO", "Bank of Montreal", "Financials", 61.0, -5, 11, 4.6, 0.9, 10, None, "Big-5 bank; just bought a US Midwest bank"),
        ("CM", "CIBC", "Financials", 77.0, -5, 10, 4.6, 0.9, 5, None, "Big-5 bank focused on Canadian consumers"),
        ("SLF", "Sun Life Financial", "Financials", 29.0, -23, 12, 5.0, 1.4, -5, 0.3, "Life insurer & asset manager"),
        ("POW", "Power Corporation", "Financials", 27.0, -15, 11, 4.3, 1.0, -5, 0.4, "Holding company: insurance & asset management"),
        ("IMO", "Imperial Oil", "Energy", 44.0, -3, 13, 1.0, 1.1, 20, 0.1, "Integrated oil company"),
        ("TRP", "TransCanada", "Energy", 42.0, 4, 20, 4.0, 0.6, 15, 1.4, "Gas pipelines & power; a major new pipeline in review"),
        ("CVE", "Cenovus Energy", "Energy", 36.0, -6, 18, 2.2, 1.0, 25, 0.5, "Oil sands & refining"),
        ("CCO", "Cameco", "Energy", 26.0, -15, 25, 1.5, 1.4, -20, 0.3, "Uranium miner; reactors shut after a nuclear accident"),
        ("K", "Kinross Gold", "Materials", 15.3, -45, 15, 0.7, 0.9, -10, 0.2, "Gold miner"),
        ("AEM", "Agnico-Eagle Mines", "Materials", 61.0, -45, 30, 1.0, 0.8, -20, 0.2, "Gold miner with a troubled northern mine"),
        ("SLW", "Silver Wheaton", "Materials", 32.0, -15, 35, 0.4, 1.4, 60, 0.0, "Silver streaming company"),
        ("FM", "First Quantum Minerals", "Materials", 28.0, -30, 10, 0.5, 1.8, 25, 0.3, "Copper miner"),
        ("LUN", "Lundin Mining", "Materials", 7.4, -40, 10, 0.0, 1.9, 5, 0.1, "Base-metal miner"),
        ("CP", "Canadian Pacific", "Industrials", 60.0, 25, 18, 1.9, 1.0, 10, 0.7, "Railway; an activist investor pushes for change"),
        ("BBD.B", "Bombardier", "Industrials", 7.0, -45, 12, 1.4, 1.4, 30, 2.0, "Business jets, regional planes & trains"),
        ("SNC", "SNC-Lavalin", "Industrials", 59.0, -35, 20, 1.4, 0.9, 5, 0.1, "Engineering & construction"),
        ("CAE", "CAE Inc.", "Industrials", 13.0, -20, 17, 1.1, 1.0, 10, 0.5, "Flight simulators & pilot training"),
        ("OTEX", "Open Text", "Info Tech", 62.0, -20, 18, 0.0, 1.0, 40, 0.3, "Enterprise information-management software"),
        ("GIB.A", "CGI Group", "Info Tech", 23.8, 0, 16, 0.0, 0.8, 30, 0.4, "IT services & consulting"),
        ("T", "Telus", "Telecom", 51.0, 18, 15, 4.3, 0.5, 20, 1.0, "Telecom carrier: wireless & internet"),
        ("RCI.B", "Rogers Communications", "Telecom", 38.0, -4, 13, 3.8, 0.6, 10, 1.6, "Wireless & cable"),
        ("EMA", "Emera", "Utilities", 31.0, 10, 17, 4.2, 0.3, 10, 1.2, "Electric & gas utilities"),
        ("MRU", "Metro Inc.", "Cons. Staples", 44.0, 25, 13, 1.9, 0.3, 5, 0.4, "Grocery & pharmacy (Quebec, Ontario)"),
        ("ATD.B", "Alimentation Couche-Tard", "Cons. Staples", 28.0, 60, 14, 0.9, 0.6, 30, 0.6, "Convenience stores; buying a European fuel retailer"),
        ("L", "Loblaw", "Cons. Staples", 39.0, -15, 15, 2.2, 0.4, -5, 0.9, "Grocery & pharmacy retailer"),
        ("CTC.A", "Canadian Tire", "Cons. Discr.", 61.0, 15, 13, 1.8, 0.8, 10, 0.8, "Retailer: auto, hardware, sports + credit cards"),
        ("GIL", "Gildan Activewear", "Cons. Discr.", 34.0, -20, 13, 0.9, 1.2, 25, 0.1, "T-shirt & sock maker squeezed by cotton prices"),
        ("CAR.UN", "Canadian Apartment REIT", "Real Estate", 19.5, 25, 20, 5.3, 0.5, 20, 1.0, "Apartment REIT"),
        ("FCR.UN", "First Capital Realty", "Real Estate", 17.0, 8, 22, 4.9, 0.6, 15, 1.0, "Grocery-anchored urban retail landlord"),
    ],
    "oil2016": [
        ("BNS", "Scotiabank", "Financials", 56.0, 25, 11, 5.0, 1.0, -10, None, "Big-5 bank with a Latin American arm"),
        ("BMO", "Bank of Montreal", "Financials", 78.0, 21, 11, 4.3, 0.9, -5, None, "Big-5 bank with US Midwest operations"),
        ("CM", "CIBC", "Financials", 91.0, 15, 10, 5.0, 0.9, -10, None, "Big-5 bank focused on Canadian consumers"),
        ("NA", "National Bank", "Financials", 40.4, 30, 10, 5.0, 1.1, -10, None, "Quebec-based bank with energy loans"),
        ("SLF", "Sun Life Financial", "Financials", 43.2, 17, 13, 3.7, 1.2, 5, 0.3, "Life insurer & asset manager"),
        ("IFC", "Intact Financial", "Financials", 88.6, 3, 18, 2.5, 0.4, 5, 0.3, "Largest Canadian property & casualty insurer"),
        ("IMO", "Imperial Oil", "Energy", 45.0, 8, 30, 1.3, 1.0, -15, 0.2, "Integrated oil company"),
        ("TRP", "TransCanada", "Energy", 45.1, 20, 20, 5.0, 0.7, -25, 1.6, "Gas pipelines & power; buying a US pipeline company"),
        ("CVE", "Cenovus Energy", "Energy", 17.5, 18, None, 3.6, 1.3, -30, 0.4, "Oil sands & refining"),
        ("ARX", "ARC Resources", "Energy", 18.3, 15, None, 3.3, 1.2, -25, 0.3, "Natural gas & liquids producer"),
        ("CCO", "Cameco", "Energy", 17.1, -15, 25, 2.3, 1.2, -15, 0.3, "Uranium miner"),
        ("K", "Kinross Gold", "Materials", 2.5, 70, None, 0.0, 1.0, -40, 0.3, "Gold miner"),
        ("AEM", "Agnico Eagle Mines", "Materials", 36.4, 55, 50, 1.2, 0.8, -5, 0.2, "Gold miner"),
        ("SLW", "Silver Wheaton", "Materials", 17.2, 50, 40, 1.4, 1.1, -35, 0.1, "Precious-metals streaming company"),
        ("FM", "First Quantum Minerals", "Materials", 5.2, 160, None, 0.1, 2.0, -70, 0.8, "Copper miner with a big new mine under construction"),
        ("LUN", "Lundin Mining", "Materials", 3.8, 95, None, 0.0, 1.9, -30, 0.2, "Base-metal miner"),
        ("CAE", "CAE Inc.", "Industrials", 15.3, 22, 20, 1.7, 0.9, 15, 0.5, "Flight simulators & pilot training"),
        ("BBD.B", "Bombardier", "Industrials", 1.34, 60, None, 0.0, 1.8, -50, 3.0, "Planes & trains; Quebec invested in its new jet"),
        ("SNC", "SNC-Lavalin", "Industrials", 41.2, 40, 20, 2.5, 1.0, -5, 0.3, "Engineering & construction"),
        ("OTEX", "Open Text", "Info Tech", 66.3, 25, 30, 1.4, 0.8, 10, 0.6, "Enterprise information-management software"),
        ("GIB.A", "CGI Group", "Info Tech", 55.4, 16, 20, 0.0, 0.7, 25, 0.4, "IT services & consulting"),
        ("T", "Telus", "Telecom", 38.3, 12, 18, 4.6, 0.5, -5, 1.4, "Telecom carrier: wireless & internet"),
        ("RCI.B", "Rogers Communications", "Telecom", 47.7, 8, 17, 4.0, 0.6, 0, 2.2, "Wireless & cable"),
        ("EMA", "Emera", "Utilities", 43.6, 4, 20, 4.3, 0.4, 10, 1.3, "Utilities; buying a Florida utility"),
        ("H", "Hydro One", "Utilities", 22.0, 8, 18, 3.8, 0.2, 0, 1.3, "Ontario electricity grid; recent IPO"),
        ("MRU", "Metro Inc.", "Cons. Staples", 38.7, 4, 18, 1.3, 0.3, 30, 0.5, "Grocery & pharmacy (Quebec, Ontario)"),
        ("ATD.B", "Alimentation Couche-Tard", "Cons. Staples", 60.9, 0, 22, 0.4, 0.6, 35, 0.7, "Convenience stores & fuel stations"),
        ("MG", "Magna International", "Cons. Discr.", 56.1, 3, 9, 2.2, 1.4, -10, 0.2, "Auto parts maker"),
        ("CTC.A", "Canadian Tire", "Cons. Discr.", 118.0, 18, 13, 1.9, 0.9, 0, 0.9, "Retailer: auto, hardware, sports + credit cards"),
        ("QSR", "Restaurant Brands International", "Cons. Discr.", 51.6, 22, 30, 1.0, 0.9, 30, 3.0, "Quick-service restaurant brands"),
        ("GIL", "Gildan Activewear", "Cons. Discr.", 39.4, -5, 22, 0.9, 1.0, 25, 0.2, "Basic apparel maker"),
        ("REI.UN", "RioCan REIT", "Real Estate", 23.6, 12, 15, 6.0, 0.6, -10, 1.0, "Shopping-centre REIT"),
        ("CAR.UN", "Canadian Apartment REIT", "Real Estate", 29.9, 12, 18, 4.1, 0.5, 15, 0.8, "Apartment REIT"),
    ],
    "selloff2018": [
        ("BNS", "Scotiabank", "Financials", 81.1, -15, 12, 3.8, 0.9, 15, None, "Big-5 bank with a Latin American arm"),
        ("BMO", "Bank of Montreal", "Financials", 100.6, -10, 12, 3.6, 0.9, 10, None, "Big-5 bank with US Midwest operations"),
        ("CM", "CIBC", "Financials", 122.6, -12, 11, 4.3, 0.9, 10, None, "Big-5 bank; just bought a Chicago bank"),
        ("NA", "National Bank", "Financials", 62.7, -10, 11, 3.8, 1.0, 25, None, "Quebec-based bank"),
        ("SLF", "Sun Life Financial", "Financials", 51.9, -12, 13, 3.5, 1.1, 10, 0.3, "Life insurer & asset manager"),
        ("IFC", "Intact Financial", "Financials", 105.0, 5, 20, 2.5, 0.4, 5, 0.3, "Largest Canadian property & casualty insurer"),
        ("IMO", "Imperial Oil", "Energy", 39.2, -5, 22, 1.7, 0.9, -15, 0.2, "Integrated oil company"),
        ("TRP", "TransCanada", "Energy", 61.1, -10, 17, 4.4, 0.7, 0, 1.5, "Gas pipelines; a contested oil pipeline in review"),
        ("CVE", "Cenovus Energy", "Energy", 11.5, -15, None, 1.7, 1.4, -30, 0.6, "Oil sands & refining"),
        ("TOU", "Tourmaline Oil", "Energy", 22.7, -25, 15, 0.0, 1.2, -25, 0.2, "Natural gas producer"),
        ("CCO", "Cameco", "Energy", 11.6, 30, None, 0.7, 1.1, -10, 0.3, "Uranium miner"),
        ("K", "Kinross Gold", "Materials", 5.4, -18, 20, 0.0, 0.9, 5, 0.3, "Gold miner"),
        ("AEM", "Agnico Eagle Mines", "Materials", 58.0, 0, 50, 1.0, 0.7, -5, 0.2, "Gold miner"),
        ("WPM", "Wheaton Precious Metals", "Materials", 27.8, 0, 30, 1.6, 0.8, -5, 0.2, "Precious-metals streaming company"),
        ("FM", "First Quantum Minerals", "Materials", 17.6, -38, 40, 0.1, 1.9, 60, 0.9, "Copper miner"),
        ("TECK.B", "Teck Resources", "Materials", 32.9, -10, 8, 0.6, 1.5, 30, 0.3, "Miner: steelmaking coal, copper, zinc"),
        ("WCN", "Waste Connections", "Industrials", 89.2, 16, 40, 0.8, 0.6, 30, 0.6, "Solid waste collection & landfills"),
        ("CAE", "CAE Inc.", "Industrials", 23.3, 6, 25, 1.4, 0.8, 15, 0.5, "Flight simulators & pilot training"),
        ("BBD.B", "Bombardier", "Industrials", 3.04, -32, None, 0.0, 1.8, 90, 4.0, "Planes & trains; sold control of a jet program"),
        ("SNC", "SNC-Lavalin", "Industrials", 57.1, -37, 20, 2.0, 1.0, 5, 0.5, "Engineering & construction; facing a bribery trial"),
        ("OTEX", "Open Text", "Info Tech", 44.8, -1, 40, 1.5, 0.8, 5, 0.6, "Enterprise information-management software"),
        ("GIB.A", "CGI Group", "Info Tech", 68.3, 22, 22, 0.0, 0.7, 10, 0.3, "IT services & consulting"),
        ("T", "Telus", "Telecom", 47.6, 0, 20, 4.4, 0.5, 5, 1.4, "Telecom carrier: wireless & internet"),
        ("RCI.B", "Rogers Communications", "Telecom", 64.0, 9, 19, 3.0, 0.6, 15, 1.9, "Wireless & cable"),
        ("EMA", "Emera", "Utilities", 46.9, -7, 17, 4.8, 0.4, -5, 1.6, "Utilities with a large Florida utility"),
        ("H", "Hydro One", "Utilities", 22.4, -10, 18, 4.0, 0.2, -5, 1.4, "Ontario electricity grid; a US takeover was blocked"),
        ("AQN", "Algonquin Power", "Utilities", 13.2, 4, 20, 4.3, 0.4, 10, 1.1, "Utilities & renewable power"),
        ("MRU", "Metro Inc.", "Cons. Staples", 40.2, 18, 19, 1.7, 0.3, -5, 0.6, "Grocery & pharmacy; just bought a pharmacy chain"),
        ("ATD.B", "Alimentation Couche-Tard", "Cons. Staples", 65.5, 5, 18, 0.6, 0.6, -10, 0.8, "Convenience stores & fuel stations"),
        ("MG", "Magna International", "Cons. Discr.", 71.2, -13, 9, 2.0, 1.4, 25, 0.3, "Auto parts maker"),
        ("CTC.A", "Canadian Tire", "Cons. Discr.", 163.8, -12, 14, 2.1, 0.9, 20, 1.0, "Retailer: auto, hardware, sports + credit cards"),
        ("QSR", "Restaurant Brands International", "Cons. Discr.", 77.2, 3, 22, 2.7, 0.8, 30, 3.0, "Quick-service restaurant brands"),
        ("GIL", "Gildan Activewear", "Cons. Discr.", 40.6, 5, 20, 1.2, 0.9, 10, 0.3, "Basic apparel maker"),
        ("REI.UN", "RioCan REIT", "Real Estate", 24.4, -3, 15, 5.9, 0.6, -5, 1.0, "Shopping-centre REIT"),
        ("CAR.UN", "Canadian Apartment REIT", "Real Estate", 37.3, 27, 18, 3.4, 0.5, 30, 0.7, "Apartment REIT"),
        ("GRT.UN", "Granite REIT", "Real Estate", 49.3, 15, 15, 5.3, 0.6, 20, 0.5, "Industrial & warehouse REIT"),
    ],
    "rates2023": [
        ("BNS", "Scotiabank", "Financials", 66.3, -2, 9, 6.2, 0.9, -20, None, "Big-5 bank with a Latin American arm"),
        ("BMO", "Bank of Montreal", "Financials", 122.7, 6, 10, 4.5, 0.9, -15, None, "Big-5 bank; just bought a US bank"),
        ("CM", "CIBC", "Financials", 53.6, 8, 9, 6.2, 0.9, -25, None, "Big-5 bank focused on Canadian consumers"),
        ("NA", "National Bank", "Financials", 91.3, 10, 10, 4.3, 0.9, -5, None, "Quebec-based bank"),
        ("SLF", "Sun Life Financial", "Financials", 62.9, 8, 13, 4.5, 0.9, -10, 0.3, "Life insurer & asset manager"),
        ("IFC", "Intact Financial", "Financials", 195.0, 3, 25, 2.1, 0.4, 15, 0.3, "Largest Canadian property & casualty insurer"),
        ("IMO", "Imperial Oil", "Energy", 66.0, 15, 9, 2.7, 1.2, 45, 0.2, "Integrated oil company"),
        ("TRP", "TC Energy", "Energy", 54.0, -5, 18, 6.7, 0.7, -25, 1.8, "Gas pipelines; costly pipeline overruns"),
        ("CVE", "Cenovus Energy", "Energy", 26.3, -14, 8, 1.6, 1.4, 25, 0.4, "Oil sands & refining"),
        ("TOU", "Tourmaline Oil", "Energy", 68.4, -12, 5, 1.5, 1.1, 70, 0.1, "Natural gas producer"),
        ("ARX", "ARC Resources", "Energy", 18.3, 9, 7, 3.3, 1.2, 25, 0.2, "Natural gas & liquids producer"),
        ("CCO", "Cameco", "Energy", 30.7, 85, None, 0.3, 1.1, -5, 0.3, "Uranium miner; nuclear power back in favour"),
        ("K", "Kinross Gold", "Materials", 5.5, 45, 20, 3.0, 0.8, -25, 0.3, "Gold miner"),
        ("AEM", "Agnico Eagle Mines", "Materials", 70.4, 4, 25, 3.1, 0.6, -15, 0.1, "Gold miner"),
        ("WPM", "Wheaton Precious Metals", "Materials", 52.9, 24, 30, 1.6, 0.6, -10, 0.0, "Precious-metals streaming company"),
        ("FM", "First Quantum Minerals", "Materials", 28.3, -54, 10, 0.1, 1.7, -10, 0.6, "Copper miner; its big Panama mine faces protests"),
        ("TECK.B", "Teck Resources", "Materials", 51.2, 9, 7, 1.0, 1.4, 20, 0.3, "Miner: coal, copper, zinc; rejected a takeover bid"),
        ("WCN", "Waste Connections", "Industrials", 179.4, 10, 45, 0.8, 0.6, 5, 0.7, "Solid waste collection & landfills"),
        ("TFII", "TFI International", "Industrials", 135.7, 33, 14, 1.4, 1.2, -15, 0.7, "Trucking & logistics consolidator"),
        ("CAE", "CAE Inc.", "Industrials", 26.2, -11, 30, 0.0, 1.2, -20, 0.7, "Flight simulators & pilot training"),
        ("SNC", "SNC-Lavalin", "Industrials", 23.8, 95, 30, 0.3, 1.0, 5, 0.6, "Engineering services; selling non-core businesses"),
        ("OTEX", "Open Text", "Info Tech", 40.1, 39, 20, 3.0, 0.9, -25, 1.4, "Enterprise software; just bought a large rival"),
        ("GIB.A", "CGI Inc.", "Info Tech", 116.7, 21, 20, 0.0, 0.7, 5, 0.3, "IT services & consulting"),
        ("DSG", "Descartes Systems", "Info Tech", 94.4, 18, 60, 0.0, 0.9, -15, 0.0, "Logistics & supply-chain software"),
        ("T", "Telus", "Telecom", 26.1, -9, 25, 5.4, 0.5, -15, 1.6, "Telecom carrier: wireless, internet, health tech"),
        ("RCI.B", "Rogers Communications", "Telecom", 63.4, -2, 17, 3.2, 0.6, 5, 2.5, "Wireless & cable; closing a large cable takeover"),
        ("H", "Hydro One", "Utilities", 36.3, 9, 22, 3.1, 0.2, 10, 1.4, "Ontario electricity grid"),
        ("AQN", "Algonquin Power", "Utilities", 8.8, -5, None, 8.0, 0.6, -50, 1.5, "Utilities & renewables; dividend cut"),
        ("EMA", "Emera", "Utilities", 51.8, -13, 18, 5.3, 0.4, -10, 1.5, "Utilities with a large Florida utility"),
        ("MRU", "Metro Inc.", "Cons. Staples", 74.9, -8, 19, 1.6, 0.3, 10, 0.6, "Grocery & pharmacy (Quebec, Ontario)"),
        ("ATD.B", "Alimentation Couche-Tard", "Cons. Staples", 59.5, 30, 15, 0.8, 0.6, 15, 0.8, "Convenience stores & fuel stations"),
        ("MG", "Magna International", "Cons. Discr.", 76.0, 3, 15, 3.2, 1.3, -10, 0.4, "Auto parts maker"),
        ("CTC.A", "Canadian Tire", "Cons. Discr.", 141.5, -1, 11, 4.9, 1.0, -20, 1.2, "Retailer: auto, hardware, sports + credit cards"),
        ("QSR", "Restaurant Brands International", "Cons. Discr.", 87.5, 18, 22, 3.3, 0.8, 15, 3.0, "Quick-service restaurant brands"),
        ("ATZ", "Aritzia", "Cons. Discr.", 48.2, -43, 25, 0.0, 1.4, 0, 0.6, "Women's fashion retailer"),
        ("GIL", "Gildan Activewear", "Cons. Discr.", 37.1, 18, 12, 2.2, 1.0, -5, 0.3, "Basic apparel maker"),
        ("REI.UN", "RioCan REIT", "Real Estate", 21.1, 4, 14, 5.1, 0.9, -10, 1.0, "Shopping-centre REIT"),
        ("CAR.UN", "Canadian Apartment REIT", "Real Estate", 42.7, 12, 20, 3.4, 0.6, -15, 0.8, "Apartment REIT"),
        ("GRT.UN", "Granite REIT", "Real Estate", 69.4, 8, 15, 4.6, 0.7, -25, 0.5, "Industrial & warehouse REIT"),
        ("AP.UN", "Allied Properties REIT", "Real Estate", 25.5, -21, 14, 7.0, 0.9, -35, 0.7, "Urban office REIT"),
    ],
})

FUND.update({
    "euro2011": {"RIM": (14.5, 1.3, 33, 25, 30, 25), "CSU": (1.5, 6.0, 30, 20, 35, 25), "RY": (79, 2.3, 8, None, 18, 7),
                 "TD": (73, 1.9, 9, None, 15, 10), "MFC": (30, 1.2, -2, None, 4, 7), "ABX": (44, 2.1, 30, 55, 18, 20),
                 "TCK.B": (29, 1.6, 25, 45, 18, 8), "SU": (59, 1.6, 30, 30, 14, 3), "CNQ": (44, 2.2, 18, 50, 14, 6),
                 "ENB": (23, 3.0, 20, 15, 13, 10), "CNR": (34, 3.4, 5, 47, 22, 2), "BCE": (29, 2.2, 3, 40, 14, 5),
                 "FTS": (5.7, 1.6, 4, 30, 9, 3), "DOL": (2.4, 3.6, 13, 18, 30, 5), "MG": (12, 1.3, 25, 8, 15, 12),
                 "REI.UN": (6.4, 1.2, 8, 60, 8, 12)},
    "oil2016": {"SU": (52, 1.2, -25, 25, 3, 0), "CNQ": (33, 1.2, -30, 45, 4, 2), "ENB": (39, 2.4, 7, 14, 8, 15),
                "TECK.B": (3.1, 0.2, -5, 25, 2, -2), "ABX": (12, 1.4, -21, 40, -5, -15), "RY": (110, 2.0, 7, None, 18, 9),
                "TD": (100, 1.7, 7, None, 15, 12), "MFC": (41, 1.2, 15, None, 9, 15), "CNR": (61, 4.2, 5, 50, 26, 8),
                "CP": (27, 4.5, 2, 45, 30, 5), "SHOP": (2.9, 9.0, 95, -5, -10, 280), "CSU": (12.2, 15.0, 18, 22, 40, 20),
                "DOL": (10.3, 30.0, 14, 21, 90, 8), "L": (27, 2.4, 3, 9, 9, 0), "FTS": (10.6, 1.0, 22, 35, 7, 10),
                "BCE": (47, 3.0, 1, 40, 17, 2)},
    "selloff2018": {"SHOP": (13.5, 8.0, 73, -3, -5, 200), "CSU": (16.2, 20.0, 20, 22, 40, 15), "RY": (149, 2.3, 7, None, 18, 6),
                    "TD": (136, 1.9, 7, None, 16, 2), "MFC": (52, 1.3, 15, None, 8, 3), "SU": (76, 1.6, 16, 30, 8, 3),
                    "CNQ": (55, 1.6, 40, 50, 8, 15), "ENB": (84, 1.4, 26, 25, 6, 95), "CNR": (77, 4.8, 6, 50, 27, 3),
                    "CP": (33, 5.8, 1, 50, 35, 0), "ABX": (21, 1.6, -3, 50, 9, -2), "NTR": (36, 1.3, 2, 18, 5, 70),
                    "DOL": (17.4, 38.0, 10, 24, 120, 7), "L": (27, 2.3, 1, 10, 10, -3), "BCE": (54, 3.2, 3, 41, 17, 4),
                    "FTS": (19.6, 1.3, 26, 40, 8, 4)},
    "rates2023": {"SHOP": (60, 7.0, 21, -5, -10, -5), "CSU": (45, 25.0, 31, 24, 40, 25), "RY": (177, 1.8, 3, None, 18, 10),
                  "TD": (161, 1.5, 7, None, 17, 8), "MFC": (45, 1.0, -5, None, 10, -5), "SU": (57, 1.6, 50, 40, 25, 3),
                  "CNQ": (83, 2.5, 30, 55, 30, 3), "ENB": (107, 1.7, 17, 25, 8, 1), "CNR": (109, 5.2, 21, 50, 30, 3),
                  "CP": (96, 2.2, 9, 50, 10, 3), "ABX": (41, 1.4, -8, 45, 6, -1), "NTR": (53, 1.6, 36, 32, 25, 5),
                  "DOL": (23, None, 13, 32, None, 6), "L": (38, 3.4, 5, 12, 15, 2), "BCE": (54, 2.8, 3, 42, 14, 2),
                  "FTS": (26, 1.3, 9, 45, 8, 6)},
})

SECTOR_REVG.update({
    "euro2011": {"Energy": 20, "Materials": 25, "Financials": 6, "Industrials": 8, "Info Tech": 10, "Utilities": 4,
                 "Cons. Staples": 4, "Cons. Discr.": 8, "Telecom": 3, "Real Estate": 6},
    "oil2016": {"Energy": -30, "Materials": -15, "Financials": 6, "Industrials": 3, "Info Tech": 15, "Utilities": 5,
                "Cons. Staples": 4, "Cons. Discr.": 6, "Telecom": 2, "Real Estate": 3},
    "selloff2018": {"Energy": 20, "Materials": 8, "Financials": 6, "Industrials": 8, "Info Tech": 15, "Utilities": 6,
                    "Cons. Staples": 3, "Cons. Discr.": 6, "Telecom": 3, "Real Estate": 4},
    "rates2023": {"Energy": 40, "Materials": 15, "Financials": 5, "Industrials": 15, "Info Tech": 15, "Utilities": 8,
                  "Cons. Staples": 6, "Cons. Discr.": 8, "Telecom": 3, "Real Estate": 4},
})

SCN_T0.update({"euro2011": "2011-06-30", "oil2016": "2015-12-31", "selloff2018": "2017-12-31", "rates2023": "2022-12-31"})
YF_OVERRIDE.update({"SLW": "WPM.TO"})


def apply_fundamentals(scn):
    sid = scn.raw["id"]
    core = set(t[0] for t in scn.raw["stocks"])
    for st in scn.stocks:
        f = FUND.get(sid, {}).get(st.ticker)
        st.core = st.ticker in core
        if f:
            st.mcap, st.pb, st.revg, st.ebitda, st.opprof, st.assetg = f
            st.est = False
        else:
            st.mcap = st.pb = st.opprof = st.assetg = None
            st.revg = SECTOR_REVG.get(sid, {}).get(st.sector)
            st.ebitda = SECTOR_EBITDA.get(st.sector)
            st.est = True



class Stock:
    alias = None
    rvol = mom122 = rets_m = None
    src = "built-in"
    splits = ()
    core, est = False, True
    mcap = pb = revg = ebitda = opprof = assetg = None

    def __init__(self, tup, sector_r=None):
        (self.ticker, self.name, self.sector, p0, rets, self.pe, self.dy, self.beta, self.mom, self.de, self.desc) = tup
        self.code = self.ticker
        if isinstance(rets, (int, float)):      # one-year return spread along the sector's quarterly path
            path = sector_r[self.sector]
            k = ((1 + rets / 100) / math.prod(1 + x for x in path)) ** 0.25
            self.rets = [(1 + x) * k - 1 for x in path]
        else:
            self.rets = [r / 100 for r in rets]
        self.path = [p0]
        for r in self.rets:
            self.path.append(self.path[-1] * (1 + r))


class Scenario:
    def __init__(self, raw):
        self.raw = raw
        self.macro = raw["macro"]
        self.news = raw["news"]
        tot = sum(raw["bench_w"].values())
        self.bench_w = {s: raw["bench_w"].get(s, 0) / tot for s in SECTORS}
        self.sector_r = {s: [r / 100 for r in raw["sector_r"][s]] for s in SECTORS}
        self.tsx_r = [sum(self.bench_w[s] * self.sector_r[s][q] for s in SECTORS) for q in range(4)]
        for i, m in enumerate(self.macro):
            m.update(MACRO_EXTRA.get(raw["id"], [{}] * 5)[i])
        allst = list(raw["stocks"]) + list(EXTRA_STOCKS.get(raw["id"], []))
        self.stocks = sorted((Stock(t, self.sector_r) for t in allst), key=lambda s: s.name)
        self.by_code = {s.code: s for s in self.stocks}
        self.tsx_m = []
        apply_fundamentals(self)
        apply_yahoo(self)
        base = "ABCDEFGHJKLMNPQRSTUVWXYZ"
        letters = list(base) + [x + y for x in base for y in base]
        letters = letters[:len(self.stocks)]
        random.shuffle(letters)
        for st, L in zip(self.stocks, letters):
            st.alias = "Company " + L

    def rf_q(self, t):
        return self.macro[t]["rate"] / 100 / 4


class Portfolio:
    def __init__(self, scn, capital):
        self.scn = scn
        self.cash = capital
        self.sh, self.cost = {}, {}
        self.t = 0
        self.values = [capital]
        self.snaps = []
        self.fees = 0.0

    def price(self, code, t=None):
        return self.scn.by_code[code].path[self.t if t is None else t]

    def value(self, t=None):
        t = self.t if t is None else t
        return self.cash + sum(n * self.price(c, t) for c, n in self.sh.items())

    def pos_value(self, code):
        return self.sh.get(code, 0) * self.price(code)

    def buy(self, code, amount):
        if amount <= 0:
            return
        p = self.price(code)
        n = amount / p
        fee = amount * TCF["TXN_COST"]
        old = self.sh.get(code, 0)
        self.cost[code] = (self.cost.get(code, 0) * old + amount) / (old + n)
        self.sh[code] = old + n
        self.cash -= amount + fee
        self.fees += fee

    def sell(self, code, frac):
        n = self.sh.get(code, 0) * frac
        if n <= 0:
            return
        p = self.price(code)
        fee = n * p * TCF["TXN_COST"]
        self.cash += n * p - fee
        self.fees += fee
        self.sh[code] -= n
        if frac >= 0.999 or self.sh[code] * p < 1:
            del self.sh[code]
            del self.cost[code]

    def snapshot(self):
        self.snaps.append(({c: self.pos_value(c) for c in self.sh}, self.cash))

    def advance(self):
        self.cash *= 1 + self.scn.rf_q(self.t)
        self.t += 1
        self.values.append(self.value())


def simulate(pf, actions, amts=None):
    V = pf.value()
    vals = {c: pf.pos_value(c) for c in pf.sh}
    cash = pf.cash
    fee = TCF["TXN_COST"]
    for c, a in actions.items():
        if a == "SELL" and c in vals:
            cash += vals.pop(c) * (1 - fee)
        elif a == "TRIM" and c in vals:
            cash += vals[c] * 0.5 * (1 - fee)
            vals[c] *= 0.5
    for c, a in actions.items():
        if a == "ADD":
            amt = (amts or {}).get(c, TCF["ADD_STEP"]) * V
            vals[c] = vals.get(c, 0) + amt
            cash -= amt * (1 + fee)
    total = cash + sum(vals.values())
    hard, soft = [], []
    sect = {}
    for c, v in vals.items():
        s = pf.scn.by_code[c].sector
        sect[s] = sect.get(s, 0) + v / total
        if v / total > TCF["MAX_POSITION"] + 1e-6:
            (hard if actions.get(c) == "ADD" else soft).append("{} is {:.0f}% of the fund (limit {:.0f}%)".format(c, 100 * v / total, 100 * TCF["MAX_POSITION"]))
    for s, w_ in sect.items():
        if w_ > TCF["MAX_SECTOR"] + 1e-6:
            adding = any(a == "ADD" and pf.scn.by_code[c].sector == s for c, a in actions.items())
            (hard if adding else soft).append("{} sector at {:.0f}% (limit {:.0f}%)".format(s, 100 * w_, 100 * TCF["MAX_SECTOR"]))
    if cash / total < TCF["MIN_CASH"] - 1e-6:
        buying = any(a == "ADD" for a in actions.values())
        (hard if buying else soft).append("Cash {} {:.1f}% (minimum {:.0f}%){}".format(
            "would be" if buying else "is", 100 * cash / total, 100 * TCF["MIN_CASH"], "" if buying else " - trim to rebuild cash"))
    if cash / total > TCF["MAX_CASH"] + 1e-6:
        soft.append("Cash at {:.0f}% exceeds IPS max {:.0f}% - redeploy soon".format(100 * cash / total, 100 * TCF["MAX_CASH"]))
    if len(vals) > TCF["MAX_POSITIONS"]:
        hard.append("{} positions (max {})".format(len(vals), TCF["MAX_POSITIONS"]))
    if len(vals) < TCF["MIN_POSITIONS"]:
        soft.append("Only {} positions (IPS minimum {})".format(len(vals), TCF["MIN_POSITIONS"]))
    return vals, cash, total, hard, soft


# ------------------------------------------------------------------
#  ANALYTICS
# ------------------------------------------------------------------
def stdev(xs):
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / max(1, len(xs) - 1))


def analyse(pf, scn, decisions=None, sectors=None):
    pr = [pf.values[i + 1] / pf.values[i] - 1 for i in range(4)]
    br = scn.tsx_r
    rf = [scn.rf_q(t) for t in range(4)]
    out = {"p_path": [v / pf.values[0] for v in pf.values]}
    b = [1.0]
    for r in br:
        b.append(b[-1] * (1 + r))
    out["b_path"] = b
    out["p_ret"], out["b_ret"] = out["p_path"][-1] - 1, b[-1] - 1
    out["p_vol"], out["b_vol"] = stdev(pr) * 2, stdev(br) * 2
    out["p_sharpe"] = (sum(pr[i] - rf[i] for i in range(4)) / 4) / max(1e-9, stdev(pr)) * 2
    out["b_sharpe"] = (sum(br[i] - rf[i] for i in range(4)) / 4) / max(1e-9, stdev(br)) * 2

    def mdd(path):
        peak, worst = path[0], 0
        for v in path:
            peak = max(peak, v)
            worst = min(worst, v / peak - 1)
        return worst
    out["p_mdd"], out["b_mdd"] = mdd(out["p_path"]), mdd(b)
    mb, mp = sum(br) / 4, sum(pr) / 4
    out["beta"] = (sum((pr[i] - mp) * (br[i] - mb) for i in range(4)) / 3) / max(1e-12, stdev(br) ** 2)

    # Brinson attribution, Carino-linked so quarters add to the full-year gap
    def carino(rp, rb):
        return (math.log(1 + rp) - math.log(1 + rb)) / (rp - rb) if abs(rp - rb) > 1e-9 else 1 / (1 + rp)
    k_tot = carino(out["p_ret"], out["b_ret"])
    alloc_tot = sel_tot = selp_tot = int_tot = 0.0
    sect_contrib = {s: [0.0, 0.0] for s in SECTORS}
    sect3 = {s: [0.0, 0.0, 0.0] for s in SECTORS}          # allocation, pure selection, interaction (Carino-linked)
    wp_avg = {s: 0.0 for s in SECTORS}
    rp_link = {s: [1.0, False] for s in SECTORS}            # your stocks' compounded return in each sector, when held
    for q in range(4):
        link = carino(pr[q], br[q]) / k_tot
        holdings, cash = pf.snaps[q]
        V = cash + sum(holdings.values())
        wp = {s: 0.0 for s in SECTORS}
        rp_num = {s: 0.0 for s in SECTORS}
        for c, v in holdings.items():
            st = scn.by_code[c]
            wp[st.sector] += v / V
            rp_num[st.sector] += v / V * st.rets[q]
        for s in SECTORS:
            rb = scn.sector_r[s][q]
            wb_ = scn.bench_w[s]
            a = (wp[s] - wb_) * (rb - br[q]) * link
            sel = ((rp_num[s] - wp[s] * rb) if wp[s] > 0 else 0.0) * link
            rps = rp_num[s] / wp[s] if wp[s] > 0 else rb
            selp = wb_ * (rps - rb) * link
            inter = (wp[s] - wb_) * (rps - rb) * link
            sect_contrib[s][0] += a
            sect_contrib[s][1] += sel
            sect3[s][0] += a
            sect3[s][1] += selp
            sect3[s][2] += inter
            wp_avg[s] += wp[s] / 4
            if wp[s] > 0:
                rp_link[s][0] *= 1 + rps
                rp_link[s][1] = True
            alloc_tot += a
            sel_tot += sel
            selp_tot += selp
            int_tot += inter
        alloc_tot += (cash / V) * (rf[q] - br[q]) * link
    out["alloc"], out["sel"] = alloc_tot, sel_tot
    out["sel_pure"], out["inter"], out["sect3"], out["wp_avg"] = selp_tot, int_tot, sect3, wp_avg
    out["sect_rp"] = {s: (rp_link[s][0] - 1 if rp_link[s][1] else None) for s in SECTORS}
    out["active"] = out["p_ret"] - out["b_ret"]
    out["other"] = out["active"] - alloc_tot - sel_tot
    out["sect_contrib"] = sect_contrib
    out["sect_tot"] = {s: math.prod(1 + r for r in scn.sector_r[s]) - 1 for s in SECTORS}
    out["avg_cash"] = sum(sn[1] / (sn[1] + sum(sn[0].values())) for sn in pf.snaps) / len(pf.snaps)
    out["perf_score"] = max(0, min(100, 60 + out["active"] * 250))
    if sectors:
        out["sector_hits"] = [s for s in sectors if out["sect_tot"][s] > out["b_ret"]]

    if decisions is not None:
        mistakes, praise = [], []
        rg = pg = rl = pl = 0
        for d in decisions:
            t, c, act, price, cost, qret, nret, wt = d["t"], d["code"], d["action"], d["price"], d["cost"], d["qret"], d["nret"], d["weight"]
            if cost is None:
                if act == "ADD" and qret > 0.25 and nret < 0:
                    mistakes.append(("CHASING", "Q{}: bought {} right after a {:+.0f}% quarter; it then fell {:+.0f}%.".format(t, c, qret * 100, nret * 100)))
                continue
            gain = price >= cost
            sold = act in ("SELL", "TRIM")
            if gain:
                rg += sold
                pg += not sold
            else:
                rl += sold
                pl += not sold
            if sold and gain and nret > 0.05:
                mistakes.append(("SOLD WINNER EARLY", "Q{}: {} {} (up {:+.0f}% vs cost); it rose another {:+.0f}% next quarter.".format(t, act.lower(), c, (price / cost - 1) * 100, nret * 100)))
            if not sold and price < cost * 0.9 and nret < -0.05:
                mistakes.append(("HELD LOSER TOO LONG", "Q{}: kept {} at {:+.0f}% vs cost; it fell another {:+.0f}%.".format(t, c, (price / cost - 1) * 100, nret * 100)))
            if act == "SELL" and qret < -0.20 and nret > 0.10:
                mistakes.append(("PANIC SELL", "Q{}: sold {} after a {:+.0f}% drop; it rebounded {:+.0f}%.".format(t, c, qret * 100, nret * 100)))
            if act == "ADD" and qret > 0.25 and nret < 0:
                mistakes.append(("CHASING", "Q{}: added to {} after a {:+.0f}% quarter; it then fell {:+.0f}%.".format(t, c, qret * 100, nret * 100)))
            if wt > TCF["MAX_POSITION"] and act in ("HOLD", "ADD"):
                mistakes.append(("LIMIT DRIFT", "Q{}: {} drifted to {:.0f}% of the fund (cap {:.0f}%) and was not trimmed.".format(t, c, wt * 100, TCF["MAX_POSITION"] * 100)))
        out["pgr"] = rg / (rg + pg) if rg + pg else None
        out["plr"] = rl / (rl + pl) if rl + pl else None
        if out["pgr"] is not None and out["plr"] is not None and out["pgr"] > out["plr"] + 0.1:
            mistakes.append(("DISPOSITION EFFECT", "You realized {:.0f}% of gains but only {:.0f}% of losses - classic 'sell winners, ride losers'.".format(out["pgr"] * 100, out["plr"] * 100)))
        if out["avg_cash"] > 0.20 and out["b_ret"] > 0:
            mistakes.append(("CASH DRAG", "Averaged {:.0f}% cash while the TSX rose {:+.1f}%.".format(out["avg_cash"] * 100, out["b_ret"] * 100)))
        n_trades = sum(1 for d in decisions if d["action"] != "HOLD")
        out["n_trades"] = n_trades
        if n_trades > 12:
            mistakes.append(("OVERTRADING", "{} trades in 3 rebalances. Every trade costs money and needs a reason.".format(n_trades)))
        if out["sel"] > 0.01:
            praise.append("Positive stock selection: your picks beat their sectors.")
        if out["alloc"] > 0.01:
            praise.append("Positive allocation: your sector tilts added value.")
        if out["p_mdd"] > out["b_mdd"] + 0.03:
            praise.append("Your worst drawdown was smaller than the index's.")
        if not mistakes:
            praise.append("No behavioural red flags - textbook discipline.")
        out["mistakes"], out["praise"] = mistakes, praise
    return out


GRADE_SCALE = [(90, "A+", "EXCEPTIONAL"), (85, "A", "EXCELLENT"), (80, "A-", "EXCELLENT"), (75, "B+", "VERY GOOD"),
               (70, "B", "VERY GOOD"), (65, "C+", "GOOD"), (60, "C", "GOOD"), (55, "D+", "SATISFACTORY"),
               (50, "D", "SATISFACTORY"), (40, "E", "FAIL"), (0, "F", "FAIL")]      # University of Ottawa letter-grade scale


def grade_for(score):
    for cut, gr, title in GRADE_SCALE:
        if score >= cut:
            return gr, title
    return "F", "FAIL"


GENERIC_WORDS = set("""a an the and or but for nor so yet of to in on at by with from into over under about after before
during since while because as than then that this these those its it is are was were be been being has have had do does did
not no can could may might will would should shall must also very more most much many some such other another each every
any all both few per via across through still just only even into onto out up down off new now year years 2020 2021 2022 2023
company companies business firm share shares stock stocks price prices market markets investor investors growth grow growing
strong large larger higher high low lower rising rise rises fall falls record major plus key next long term short
canada canadian north america american global world risk risks could their there they them them which what when where who
whose than one two three four five like about make makes made""".split())


def _words(txt):
    return re.findall(r"[a-z0-9][a-z0-9/\-']*", txt.lower())


def _stems(words):
    return {w[:6] for w in words if len(w) >= 4 and w not in GENERIC_WORDS}


def company_themes(co):
    """Each development, risk and overview sentence becomes a theme with its own distinctive word stems."""
    themes = []
    for kind, items in (("dev", co["dev"]), ("risk", co["risks"]),
                        ("overview", [x.strip() for x in co["overview"].split(".") if len(x.strip()) > 10])):
        for it in items:
            themes.append(dict(kind=kind, label=it, stems=_stems(_words(it))))
    themes.append(dict(kind="terms", label="Key terms: " + ", ".join(co["kw"][:5]), stems=set(), phrases=co["kw"]))
    return themes


def _hit(theme, stems, low):
    if theme.get("phrases") and any(p in low for p in theme["phrases"]):
        return True
    return bool(theme["stems"] & stems)


def score_thesis(co, rec, thesis, catalysts, risks):
    """RELEVANCE-based score (0-100): does the thesis engage with THIS company's actual situation?"""
    full = " ".join([thesis, catalysts, risks])
    low = full.lower()
    stems_all = _stems(_words(full))
    themes = company_themes(co)
    hits = [t for t in themes if _hit(t, stems_all, low)]
    co_stems = set().union(*[t["stems"] for t in themes]) | _stems(_words(co["name"])) | {co["ticker"].lower()[:6]}
    rows = []

    # 1. Company relevance (35): breadth of the company's own themes covered
    n_hit = len(hits)
    pts1 = min(35, 7 * n_hit)
    missed = [t["label"] for t in themes if t not in hits and t["kind"] == "dev"][:2]
    tip1 = ("Covers {} of this company's themes.".format(n_hit) +
            (" Not mentioned: " + "; ".join(m.lower() for m in missed) + "." if missed and pts1 < 35 else ""))
    rows.append(("Company relevance", pts1, 35, tip1))

    # 2. Relevant macro drivers (20)
    rel = [k for k, _ in co["macro"]]
    mrel = [k for k in rel if any(w_ in low for w_ in MACRO_KW[k])]
    mother = [k for k in MACRO_KW if k not in rel and any(w_ in low for w_ in MACRO_KW[k])]
    pts2 = min(20, 10 * len(mrel))
    names = lambda ks: ", ".join(MACRO_LABEL[k].split(" (")[0].lower() for k in ks)
    tip2 = "The macro drivers that matter most here: {}.".format(names(rel))
    if mother and not mrel:
        tip2 = "You discussed {} - but for this company the key drivers are {}.".format(names(mother), names(rel))
    elif mrel:
        tip2 = "Linked to relevant drivers: {}.".format(names(mrel)) + ("" if pts2 >= 20 else " Add another: " + names([k for k in rel if k not in mrel]) + ".")
    rows.append(("Relevant macro drivers", pts2, 20, tip2))

    # 3. Stays on topic (15): share of sentences tied to the company or its drivers; penalty for other companies
    sents = [x for x in re.split(r"[.!?\n]+", full) if len(x.strip()) > 8]
    macro_words = [w_ for k in rel for w_ in MACRO_KW[k]]
    on = [x for x in sents if (_stems(_words(x)) & co_stems) or any(w_ in x.lower() for w_ in macro_words)]
    focus = len(on) / len(sents) if sents else 0
    others = [c["name"] for c in COMPANIES if c is not co and (c["name"].lower() in low or
              (len(c["ticker"]) >= 3 and re.search(r"\b" + re.escape(c["ticker"].lower()) + r"\b", low)))]
    pts3 = max(0, round(15 * focus) - 5 * len(others))
    tip3 = "{} of {} sentences are about this company or its drivers.".format(len(on), len(sents))
    if others:
        tip3 += " Off-topic: mentions " + ", ".join(others) + "."
    rows.append(("Stays on topic", pts3, 15, tip3))

    # 4. Relevant catalysts (10)
    cl = catalysts.lower()
    cat_rel = any(_hit(t, _stems(_words(catalysts)), cl) for t in themes)
    timing = bool(re.search(r"\b(q[1-4]|quarter|2022|month|year|earnings|approval|decision|results|by )", cl))
    pts4 = 5 * cat_rel + 5 * timing
    rows.append(("Relevant catalysts", pts4, 10, "Catalysts should be company-specific events WITH timing (e.g. 'regulator decision in 2022')." if pts4 < 10 else "Specific and timed."))

    # 5. Relevant risks (10)
    rl = risks.lower()
    risk_themes = [t for t in themes if t["kind"] == "risk"]
    rhits = sum(1 for t in risk_themes if _hit(t, _stems(_words(risks)), rl)) + (1 if any(k in rl for k in co["risk_kw"]) else 0)
    pts5 = min(10, 5 * rhits)
    rows.append(("Relevant risks", pts5, 10, "Name the risks that apply to THIS company: " + co["risks"][0].lower() + "..." if pts5 < 10 else "You named the real risks."))

    # 6. Clear call & reasoning (10)
    conn = [w_ for w_ in ("because", "due to", "driven by", " as ", "since", "therefore", "which means", "leading to", "thanks to", "given", " so ") if w_ in " " + thesis.lower() + " "]
    pts6 = (4 if rec else 0) + min(6, 3 * len(conn))
    rows.append(("Clear call & reasoning", pts6, 10, "Pick BUY/HOLD/SELL and connect claims with 'because...', 'driven by...'." if pts6 < 10 else "Clear and well-reasoned."))

    total = sum(r[1] for r in rows)
    if len(full.strip()) < 80:      # a couple of buzzwords isn't a thesis
        total = min(total, 25)
    assert sum(r[2] for r in rows) == 100
    theme_list = [(("[RISK] " if t["kind"] == "risk" else "") + t["label"], t in hits) for t in themes if t["kind"] != "overview"]
    return total, rows, theme_list


# ------------------------------------------------------------------
#  TEXT BOX
# ------------------------------------------------------------------
class TextBox:
    def __init__(self, rect, label, maxlen=900, placeholder=""):
        self.rect = pygame.Rect(rect)
        self.label, self.maxlen, self.placeholder = label, maxlen, placeholder
        self.value = ""

    def add(self, s):
        for ch in s:
            if len(self.value) < self.maxlen:
                self.value += ch

    def backspace(self):
        self.value = self.value[:-1]

    def draw(self, surf, focused, t, size=14):
        r = self.rect
        pygame.draw.rect(surf, (30, 10, 46), r, border_radius=6)
        pygame.draw.rect(surf, PINK if focused else BLUE2, r, 2, border_radius=6)
        if self.label:
            text(surf, self.label, r.x + 2, r.y - 18, 13, PINK if focused else CYAN, shadow=False)
        lh = int(size * 1.3)
        max_lines = max(1, (r.h - 8) // lh)
        if not self.value and not focused:
            text_wrap(surf, self.placeholder, r.x + 7, r.y + 5, r.w - 14, size, DGREY, lh, max_lines)
            return
        lines = (wrap(self.value, size, r.w - 14) if self.value else [""])[-max_lines:]
        for i, ln in enumerate(lines):
            text(surf, ln, r.x + 7, r.y + 5 + i * lh, size, WHITE, shadow=False)
        if focused and int(t * 2.5) % 2 == 0:
            cx = r.x + 7 + font(size).size(lines[-1])[0] + 1
            surf.fill(PINK, (cx, r.y + 7 + (len(lines) - 1) * lh, 8, size))
        text(surf, "{}".format(len(self.value)), r.right - 6, r.bottom - 16, 10, DGREY, "right", False)


# ------------------------------------------------------------------
#  STATE BASE
# ------------------------------------------------------------------
TM_TRACK = ["BRIEFING", "SECTORS", "STOCKS", "RESULTS"]
QZ_TRACK = ["SECTOR", "QUIZ", "SCORE"]
TL_TRACK = ["CHOOSE", "RESEARCH", "WRITE", "SCORE", "REVEAL"]
PM_TRACK = ["BRIEFING", "STOCKS", "SIZE", "Q1", "Q2", "Q3", "Q4", "RESULTS"]


class State:
    track = None
    stage = None

    def __init__(self, g):
        self.g = g
        self.t = 0.0
        self.btns = []
        self.mouse = (0, 0)

    def enter(self):
        pass

    def add_btn(self, rect, cb, sound="select"):
        self.btns.append((pygame.Rect(rect), cb, sound))

    def hot(self, rect):
        return pygame.Rect(rect).collidepoint(self.mouse)

    def event(self, e):
        if e.type == pygame.MOUSEMOTION:
            self.mouse = e.pos
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.mouse = e.pos
            for r, cb, snd in reversed(self.btns):
                if r.collidepoint(e.pos):
                    if snd:
                        self.g.sfx.play(snd)
                    cb()
                    return True
        return False

    def update(self, dt):
        self.t += dt

    def begin_draw(self):
        self.btns = []

    def home_btn(self, s):
        r = (W - 112, 64, 100, 28)
        button(s, r, "ARCADE", self.hot(r), color=BLUE, size=11)
        self.add_btn(r, self.g.to_hub)
        stats_button(self, s)

    def draw_track(self, s, game_name=""):
        s.fill(BLACK, (0, 0, W, 58))
        pygame.draw.line(s, BLUE, (0, 57), (W, 57), 3)
        text(s, game_name, 10, 22, 12, PINK, shadow=False)
        text(s, self.g.name, W - 10, 22, 12, CYAN, align="right", shadow=False)
        if not self.track:
            return
        idx = self.track.index(self.stage)
        x0, x1, y = 150, W - 130, 30
        step = (x1 - x0) / max(1, len(self.track) - 1)
        for i, nm in enumerate(self.track):
            x = int(x0 + i * step)
            if i > idx:
                if i == len(self.track) - 1:
                    heart(s, x - 10, y - 8, 3 if math.sin(self.t * 6) > 0 else 2)
                else:
                    pellet(s, x, y, 4)
            text(s, nm, x, 44, 9, PINK if i == idx else (GREY if i > idx else DGREY), align="center", shadow=False)
        ax = int(x0 + idx * step) - 20
        s.blit(sprite(self.g.avatar, 2), (ax, y - 22 + int(math.sin(self.t * 8) * 3)))


# ---------------------------------------------------------------- TITLE
class TitleState(State):
    def enter(self):
        self.g.sfx.play("start")

    def event(self, e):
        if super().event(e):
            return
        if (e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE)) or e.type == pygame.MOUSEBUTTONDOWN:
            self.g.sfx.play("coin")
            self.g.goto(AvatarState(self.g))
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.g.running = False

    def draw(self, s):
        self.begin_draw()
        self.g.sky.draw(s)
        bob = math.sin(self.t * 2) * 6
        bow(s, W // 2 - 140, 46 + int(bob), 5)
        bow(s, W // 2 + 100, 46 + int(bob), 5)
        text_outline(s, "TCF ANALYST", W // 2, 76 + bob, 64, YELLOW, px=4)
        text_outline(s, "ACADEMY", W // 2, 148 + bob, 64, ORANGE, px=4)
        text_outline(s, "TELFER CAPITAL FUND  -  ANALYST TRAINING", W // 2, 232, 22, WHITE, px=2)
        for i in range(len(AVATARS)):
            x = (i * (W // len(AVATARS)) + self.t * 70) % (W + 80) - 60
            y = H - 90 - 72 + abs(math.sin(self.t * 6 + i)) * -18
            s.blit(sprite(i, 4), (int(x), int(y)))
        if int(self.t * 2) % 2 == 0:
            text_outline(s, "PRESS ENTER OR CLICK TO START", W // 2, 372, 22, WHITE, px=2)
        frame(s, (W // 2 - 360, 416, 720, 110), color=OUTLINE, fill=CREAM)
        text(s, "{} mini-games. 3 tracks. 1 seat at the table.".format(len(GAMES)), W // 2, 432, 18, OUTLINE, "center", False)
        text(s, "Stock selection  -  Portfolio management  -  Risk  -  The TCF IPS", W // 2, 462, 16, OUTLINE, "center", False)
        text(s, "Know your numbers. Own your decisions.", W // 2, 492, 18, (120, 40, 170), "center", False)
        text(s, "ADM 4357  |  Abigail - Doga - Prionty - Subangki", W // 2, H - 30, 13, OUTLINE, "center", False)
        text(s, "Market data: " + DATA_SOURCE, W // 2, H - 52, 11, OUTLINE, "center", False)


# ---------------------------------------------------------------- AVATAR
class AvatarState(State):
    def enter(self):
        pygame.key.start_text_input()
        self.sel = self.g.avatar
        self.name = "" if self.g.name == "ANALYST" else self.g.name

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.TEXTINPUT:
            for ch in e.text.upper():
                if (ch.isalnum() or ch in " -_.") and len(self.name) < 14:
                    self.name += ch
                    self.g.sfx.play("type")
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_BACKSPACE:
                self.name = self.name[:-1]
            elif e.key == pygame.K_LEFT:
                self.pick((self.sel - 1) % len(AVATARS))
            elif e.key == pygame.K_RIGHT:
                self.pick((self.sel + 1) % len(AVATARS))
            elif e.key in (pygame.K_UP, pygame.K_DOWN):
                self.pick((self.sel + 4) % len(AVATARS))
            elif e.key == pygame.K_RETURN:
                self.done()

    def pick(self, i):
        self.sel = i
        self.g.sfx.play("blip")

    def done(self):
        if not self.name.strip():
            self.g.sfx.play("bad")
            return
        self.g.name, self.g.avatar = self.name.strip(), self.sel
        self.g.load_user()
        pygame.key.stop_text_input()
        self.g.sfx.play("coin")
        self.g.to_hub()

    def draw(self, s):
        self.begin_draw()
        self.g.sky.draw(s, floaters=False)
        text_outline(s, "CHOOSE YOUR ANALYST", W // 2, 26, 32, YELLOW, px=3)
        cw, ch = 160, 168
        gx = (W - 4 * cw - 3 * 16) // 2
        for i, av in enumerate(AVATARS):
            cx, cy = gx + (i % 4) * (cw + 16), 92 + (i // 4) * (ch + 14)
            r = pygame.Rect(cx, cy, cw, ch)
            sel = i == self.sel
            pygame.draw.rect(s, OUTLINE, r.move(0, 5), border_radius=12)
            pygame.draw.rect(s, (232, 222, 248) if sel else CREAM, r, border_radius=12)
            pygame.draw.rect(s, OUTLINE, r, 3, border_radius=12)
            if sel:
                p = 3 + int(abs(math.sin(self.t * 5)) * 3)
                pygame.draw.rect(s, ORANGE, r.inflate(p * 2, p * 2), 4, border_radius=14)
            bob = int(math.sin(self.t * 6 + i) * 4) if sel else 0
            s.blit(sprite(i, 6), (cx + (cw - 120) // 2, cy + 10 + bob))
            text(s, av["name"], r.centerx, cy + ch - 30, 15, OUTLINE, "center", False)
            self.add_btn(r, lambda i=i: self.pick(i), sound="blip")
        av = AVATARS[self.sel]
        fr = frame(s, (60, 466, W - 120, 92), color=OUTLINE, fill=CREAM)
        s.blit(sprite(self.sel, 4), (fr.x + 16, fr.y + 12 + int(math.sin(self.t * 4) * 3)))
        text(s, av["name"], fr.x + 112, fr.y + 18, 22, (120, 40, 170), shadow=False)
        text(s, '"' + av["quote"] + '"', fr.x + 112, fr.y + 52, 16, OUTLINE, shadow=False)
        nr = pygame.Rect(W // 2 - 260, 590, 330, 44)
        pygame.draw.rect(s, OUTLINE, nr, border_radius=8)
        pygame.draw.rect(s, CREAM, nr.inflate(-6, -6), border_radius=6)
        cur = "_" if int(self.t * 2) % 2 == 0 else " "
        text(s, (self.name or "TYPE YOUR NAME") + cur, nr.x + 14, nr.y + 11, 20, OUTLINE if self.name else GREY, shadow=False)
        br = (W // 2 + 90, 586, 170, 52)
        button(s, br, "LET'S GO >", self.hot(br), size=17, enabled=bool(self.name.strip()))
        self.add_btn(br, self.done, sound=None)
        text(s, "Arrows / click to choose  -  type your name  -  ENTER", W // 2, 652, 12, OUTLINE, "center", False)


# ---------------------------------------------------------------- HUB
GAMES = [
    ("TIME MACHINE", "Skill: sector rotation (macro)", "Sector rotation: travel to a mystery date, name the economic environment, pick sectors and stocks, then see how they did.", "tm"),
    ("TERM QUIZ", "Skill: sector vocabulary", "20 key-term questions per sector, with an explanation after every answer.", "qz"),
    ("THESIS LAB", "Skill: building a thesis", "Research a Canadian company, write a thesis and get scored on how relevant it is.", "tl"),
    ("PORTFOLIO MANAGER", "Skill: hold or fold (quarterly)", "Hold or fold: size positions inside TCF limits, make quarterly calls, then compare with buy-and-hold. A coach spots your biases.", "pm"),
    ("MULTIPLE MATCH", "Skill: valuation multiples", "Learn what P/E, EV/EBITDA, P/B and co. mean - and which fits which company.", "mx"),
    ("RED FLAG DETECTIVE", "Skill: reading statements", "Find the warning signs hidden in a company's financial statements before time runs out.", "rf"),
    ("CAREER QUEST", "Skill: finding your path", "Discover finance careers beyond investment banking that fit your interests and lifestyle.", "cq"),
    ("INTERVIEW PREP", "Skill: technical interviews", "Timed interview questions: accounting, DCF, deals, markets and behavioural answers.", "iv"),
    ("STOCK DETECTIVE", "Skill: stock selection & factors", "Pick 3 anonymous stocks from their metrics, then race value, momentum, quality and low-vol screens.", "sd"),
    ("FACTOR LAB", "Skill: factor investing", "Learn size, value, profitability, investment, momentum and low-vol - then backtest a factor strategy across eight market regimes.", "fl"),
    ("PORTFOLIO ARCHITECT", "Skill: portfolio construction", "Build $1M from macro data and company numbers, see what happened, then a Brinson attribution of your result.", "pa"),
    ("RISK MANAGER", "Skill: fixing portfolio risk", "Diagnose an inherited portfolio, then trim and redeploy to survive rate, oil and market shocks.", "rm"),
    ("IPS CHALLENGE", "Skill: TCF compliance", "Quick-fire cases from the real TCF IPS: exclusions, GHH scores, position and sector limits, votes and risk limits.", "ip"),
    ("RISK DESK", "Skill: risk, IPS & performance", "Run the real TCF book for a week: vet pitches, stress-test, VaR, attribution and IC calls.", "rd"),
]
SLOGANS = ["Know your numbers. Own your decisions.",
           "Confidence is a strategy - so is diversification.",
           "Process over outcome: judge the decision, not the luck.",
           "Every trade inside the IPS - no exceptions without approval.",
           "Diversification is the only free lunch."]


# (HubState lives with the category layout near the end of the file)


# ---------------------------------------------------------------- BRIEFING (TM + PM)
class BriefingState(State):
    stage = "BRIEFING"

    def __init__(self, g, mode):
        super().__init__(g)
        self.mode = mode
        self.track = TM_TRACK if mode == "tm" else PM_TRACK

    def next(self):
        self.g.goto(TMEnvState(self.g) if self.mode == "tm" else PickState(self.g, "pm"))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self.next()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "TIME MACHINE" if self.mode == "tm" else "PORTFOLIO MANAGER")
        self.home_btn(s)
        m = self.g.scn.macro[0]
        scr = "".join((random.choice("0123456789") if int(self.t * 12) % 3 else "?") if ch == "8" else ch for ch in "88 / 88 / 8888")
        text_outline(s, "TIME MACHINE ENGAGED", W // 2, 64, 24, YELLOW, px=2)
        text(s, "DATE:  " + scr + "   (secret until the end)", W // 2, 98, 14, PINK, "center")
        tw, th = 238, 130
        gx = (W - 4 * tw - 3 * 10) // 2
        for i, (k, label, f, info) in enumerate(MACRO_FIELDS):
            x = gx + (i % 4) * (tw + 10)
            y = 112 + (i // 4) * (th + 6)
            frame(s, (x, y, tw, th), color=BLUE)
            text(s, label, x + 12, y + 9, 12, CYAN, shadow=False)
            text(s, f.format(m[k]), x + 12, y + 26, 21, WHITE)
            text_wrap(s, info, x + 12, y + 54, tw - 24, 13, YELLOW, line_h=16, max_lines=4)
        text(s, "Inflation, jobs and GDP are the latest figures PUBLISHED by this date - they lag by 1-2 months.  Press S any time for the full market file.",
             W // 2, 522, 12, GREY, "center", False)
        fr = frame(s, (gx, 548, 4 * tw + 30, 84), color=BLUE, title="HEADLINES - ONLY NEWS KNOWN ON THIS DATE")
        hw = (fr.w - 40) // 2
        for i, h_ in enumerate(self.g.scn.news[0][:int(self.t * 3)]):
            cx, cy = fr.x + 16 + (i % 2) * (hw + 10), fr.y + 14 + (i // 2) * 22
            heart(s, cx, cy + 3, 1)
            text(s, fit(h_, 13, hw - 20), cx + 16, cy, 13, WHITE, shadow=False)
        br = (W // 2 - 130, 638, 260, 50)
        button(s, br, "PICK SECTORS >" if self.mode == "tm" else "PICK STOCKS >", self.hot(br), size=16)
        text(s, "Sources: macro - Bank of Canada, Statistics Canada, US Fed/EIA (latest releases); prices - " + DATA_SOURCE,
             W // 2, H - 12, 9, GREY, "center", False)
        self.add_btn(br, self.next)


# ---------------------------------------------------------------- SECTORS (TM)
class SectorState(State):
    track, stage = TM_TRACK, "SECTORS"

    def enter(self):
        self.sel = []
        self.hover = None

    def toggle(self, sec):
        if sec in self.sel:
            self.sel.remove(sec)
        elif len(self.sel) < 3:
            self.sel.append(sec)
        else:
            self.g.sfx.play("bad")

    def next(self):
        if not self.sel:
            self.g.sfx.play("bad")
            return
        self.g.sectors = list(self.sel)
        self.g.goto(PickState(self.g, "tm"))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self.next()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "TIME MACHINE")
        self.home_btn(s)
        text_outline(s, "WHICH SECTORS WILL WIN?", W // 2, 64, 26, YELLOW, px=2)
        text(s, "Pick 1-3 sectors you expect to beat the TSX over the next year", W // 2, 100, 14, WHITE, "center")
        cw, ch = 180, 150
        gx = (W - 5 * cw - 4 * 12) // 2
        self.hover = None
        for i, sec in enumerate(SECTORS):
            x, y = gx + (i % 5) * (cw + 12), 132 + (i // 5) * (ch + 14)
            r = pygame.Rect(x, y, cw, ch)
            on = sec in self.sel
            if r.collidepoint(self.mouse):
                self.hover = sec
            frame(s, r, color=PINK if on else (BLUE2 if self.hover == sec else BLUE), fill=(70, 20, 70) if on else PANEL)
            badge = pygame.Rect(x + cw // 2 - 34, y + 16 + (int(math.sin(self.t * 6) * 3) if on else 0), 68, 54)
            pygame.draw.rect(s, OUTLINE, badge.move(0, 4), border_radius=8)
            pygame.draw.rect(s, SECTOR_COLOR[sec], badge, border_radius=8)
            text(s, SECTOR_CODE[sec], badge.centerx, badge.y + 12, 26, WHITE, "center")
            if on:
                bow(s, badge.right - 8, badge.y - 10, 2)
            text(s, sec.upper(), r.centerx, y + 84, 14, WHITE, "center")
            text(s, "TSX weight {:.0f}%".format(self.g.scn.bench_w[sec] * 100), r.centerx, y + 106, 12, GREY, "center", False)
            if on:
                text(s, "YOUR PICK", r.centerx, y + 126, 12, PINK, "center", False)
            self.add_btn(r, lambda sec=sec: self.toggle(sec), sound="blip")
        fr = frame(s, (gx, 472, 5 * cw + 48, 92), color=DGREY, fill=BLACK, title="SECTOR PRIMER")
        if self.hover:
            text(s, self.hover.upper(), fr.x + 16, fr.y + 16, 15, SECTOR_COLOR[self.hover])
            text_wrap(s, SECTOR_PRIMER[self.hover], fr.x + 16, fr.y + 40, fr.w - 32, 16, WHITE)
        else:
            text_wrap(s, "Hover a sector to see what drives it. Given today's rates, inflation, oil and growth - who benefits "
                         "and who gets hurt?", fr.x + 16, fr.y + 20, fr.w - 32, 16, GREY)
        text(s, "YOUR CALLS: " + (", ".join(self.sel) if self.sel else "-"), W // 2, 582, 15, PINK, "center")
        br = (W // 2 - 140, 624, 280, 50)
        button(s, br, "PICK STOCKS >", self.hot(br), size=17, enabled=bool(self.sel))
        self.add_btn(br, self.next, sound=None)


# ---------------------------------------------------------------- STOCK PICK (TM + PM)
class PickState(State):
    stage = "STOCKS"
    COLS = [("name", "COMPANY", 200), ("sector", "SECTOR", 104), ("desc", "BUSINESS", 188), ("price", "PRICE", 72),
            ("pe", "P/E", 54), ("dy", "DIV%", 56), ("beta", "BETA", 54), ("mom", "12M%", 62), ("revg", "REV GR%", 70), ("ebitda", "EBITDA%", 72)]
    NUMERIC = ("price", "pe", "dy", "beta", "mom", "revg", "ebitda")
    ROWS = 15

    def __init__(self, g, mode):
        super().__init__(g)
        self.mode = mode
        self.track = TM_TRACK if mode == "tm" else PM_TRACK

    def enter(self):
        self.sel = []
        self.sort = ("name", False)
        self.filter = "ALL"
        self.scroll = 0

    def key(self, st, k):
        if k == "name":
            return self.g.disp(st)
        v = st.path[0] if k == "price" else getattr(st, k)
        return float("inf") if v is None else v

    def rows(self):
        f = self.filter
        st = [x for x in self.g.scn.stocks if f == "ALL" or x.sector == f or (f == "PICKED" and x.code in self.sel)]
        return sorted(st, key=lambda x: self.key(x, self.sort[0]), reverse=self.sort[1])

    def toggle(self, code):
        if code in self.sel:
            self.sel.remove(code)
        elif len(self.sel) < TCF["MAX_POSITIONS"]:
            self.sel.append(code)
        else:
            self.g.sfx.play("bad")

    def set_sort(self, k):
        self.sort = (k, not self.sort[1] if self.sort[0] == k else False)

    def set_filter(self, f):
        self.filter, self.scroll = f, 0

    def next(self):
        if len(self.sel) < TCF["MIN_POSITIONS"]:
            self.g.sfx.play("bad")
            return
        self.g.picks = list(self.sel)
        if self.mode == "tm":
            self.g.run_buy_and_hold()
            self.g.goto(TMResults(self.g))
        else:
            self.g.goto(SizingState(self.g))

    def event(self, e):
        if super().event(e):
            return
        n = len(self.rows())
        if e.type == pygame.MOUSEWHEEL:
            self.scroll = max(0, min(max(0, n - self.ROWS), self.scroll - e.y * 2))
        elif e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_DOWN, pygame.K_PAGEDOWN):
                self.scroll = min(max(0, n - self.ROWS), self.scroll + (self.ROWS if e.key == pygame.K_PAGEDOWN else 1))
            elif e.key in (pygame.K_UP, pygame.K_PAGEUP):
                self.scroll = max(0, self.scroll - (self.ROWS if e.key == pygame.K_PAGEUP else 1))
            elif e.key == pygame.K_RETURN:
                self.next()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "TIME MACHINE" if self.mode == "tm" else "PORTFOLIO MANAGER")
        self.home_btn(s)
        text_outline(s, "SCOUT THE STOCKS", W // 2, 60, 24, YELLOW, px=2)
        text(s, "{} companies. Data as of the mystery date. Pick {}-{}{}.".format(
            len(self.g.scn.stocks), TCF["MIN_POSITIONS"], TCF["MAX_POSITIONS"], " (held in equal weights for one year)" if self.mode == "tm" else ""),
            W // 2, 92, 13, WHITE, "center")
        chips = [("ALL", "ALL", PINK)] + [(sec, SECTOR_CODE[sec], SECTOR_COLOR[sec]) for sec in SECTORS] + [("PICKED", "PICKED ({})".format(len(self.sel)), GOLD)]
        widths = [56] + [48] * 10 + [100]
        x = (W - sum(widths) - 6 * len(widths)) // 2
        for (key, lbl, col), wdt in zip(chips, widths):
            r = pygame.Rect(x, 112, wdt, 24)
            on = self.filter == key
            pygame.draw.rect(s, col if on else PANEL, r, border_radius=6)
            pygame.draw.rect(s, col, r, 2, border_radius=6)
            text(s, lbl, r.centerx, r.y + 4, 12, OUTLINE if on else WHITE, "center", False)
            self.add_btn(r, lambda key=key: self.set_filter(key), sound="blip")
            x += wdt + 6
        rows = self.rows()
        self.scroll = min(self.scroll, max(0, len(rows) - self.ROWS))
        tot_w = sum(c[2] for c in self.COLS)
        x0, y0 = (W - tot_w - 30) // 2 + 30, 146
        fr = frame(s, (x0 - 34, y0 - 6, tot_w + 46, 30 + 26 * self.ROWS + 10), color=BLUE)
        x = x0
        for k, lbl, w_ in self.COLS:
            r = pygame.Rect(x, y0, w_, 22)
            arrow = ("v" if self.sort[1] else "^") if self.sort[0] == k else ""
            al = k in self.NUMERIC
            text(s, lbl + arrow, x + w_ - 6 if al else x + 2, y0 + 4, 11, PINK if r.collidepoint(self.mouse) else CYAN, "right" if al else "left", False)
            if k != "desc":
                self.add_btn(r, lambda k=k: self.set_sort(k), sound="blip")
            x += w_
        for i, st in enumerate(rows[self.scroll:self.scroll + self.ROWS]):
            y = y0 + 28 + i * 26
            r = pygame.Rect(x0 - 28, y - 2, tot_w + 22, 24)
            on = st.code in self.sel
            fav = st.sector in self.g.sectors
            if on:
                pygame.draw.rect(s, (90, 30, 90), r)
                heart(s, x0 - 24, y + 4, 2)
            else:
                if r.collidepoint(self.mouse):
                    pygame.draw.rect(s, (60, 24, 84), r)
                pellet(s, x0 - 16, y + 10, 3, DGREY)
            x = x0
            for k, lbl, w_ in self.COLS:
                col = WHITE
                if k == "name":
                    v = fit(self.g.disp(st, True), 13, w_ - 6)
                elif k == "sector":
                    v, col = st.sector, SECTOR_COLOR[st.sector] if (fav or self.mode == "pm") else GREY
                elif k == "desc":
                    v = fit(st.desc, 12, w_ - 6)
                elif k == "price":
                    v = fmt_price(st.path[0])
                elif k == "pe":
                    v = "n/m" if (st.pe is None or st.pe <= 0) else "{:.1f}".format(st.pe)
                elif k == "dy":
                    v = "{:.1f}".format(st.dy)
                elif k == "beta":
                    v = "{:.2f}".format(st.beta)
                elif k == "mom":
                    v, col = "{:+.1f}".format(st.mom), GREEN if st.mom >= 0 else RED
                elif k == "revg":
                    v = "n/m" if st.revg is None else ("~" if st.est else "") + "{:+.1f}".format(st.revg)
                    col = GREY if st.est else (GREEN if (st.revg or 0) >= 0 else RED)
                else:
                    v = "n/m" if st.ebitda is None else ("~" if st.est else "") + "{:.1f}".format(st.ebitda)
                    col = GREY if st.est else WHITE
                if k in self.NUMERIC:
                    text(s, v, x + w_ - 6, y + 3, 13, col, "right", False)
                else:
                    text(s, v, x + 2, y + 3, 12 if k == "desc" else 13, col, shadow=False)
                x += w_
            self.add_btn(r, lambda c=st.code: self.toggle(c), sound="blip")
        if len(rows) > self.ROWS:
            frac = self.scroll / max(1, len(rows) - self.ROWS)
            sb = pygame.Rect(fr.right - 10, fr.y + 32, 5, fr.h - 44)
            s.fill(DGREY, sb)
            s.fill(PINK, (sb.x - 1, sb.y + int(frac * (sb.h - 40)), 7, 40))
        by = fr.bottom + 8
        text(s, "PICKED {}/{}  (min {})   showing {}-{} of {}".format(len(self.sel), TCF["MAX_POSITIONS"], TCF["MIN_POSITIONS"],
             min(len(rows), self.scroll + 1), min(len(rows), self.scroll + self.ROWS), len(rows)), 40, by + 8, 14,
             PINK if len(self.sel) >= TCF["MIN_POSITIONS"] else ORANGE)
        text(s, fit("Scroll: wheel/arrows. Sort: click headers. ~ = sector-typical estimate. n/m = not meaningful.", 10, 420), 40, by + 32, 10, GREY, shadow=False)
        tb = (W - 500, by + 4, 220, 44)
        button(s, tb, "SHOW NAMES" if self.g.hide_names else "HIDE NAMES (HARDER)", self.hot(tb), color=BLUE, size=12)
        self.add_btn(tb, self.g.toggle_names)
        br = (W - 260, by + 2, 220, 48)
        button(s, br, "SEE RESULTS >" if self.mode == "tm" else "SIZE POSITIONS >", self.hot(br), size=15,
               enabled=len(self.sel) >= TCF["MIN_POSITIONS"])
        self.add_btn(br, self.next, sound=None)


# ---------------------------------------------------------------- QUIZ
class QuizSelectState(State):
    track, stage = QZ_TRACK, "SECTOR"

    def qid(self, s_, i, v):
        return "{}|{}|{}".format(s_, i, v)

    def next_kind(self, sec):
        n = self.g.quiz_meta.get("attempts", {}).get(sec, 0)
        return ["NEW SET", "REVERSED: definition -> term", "REVIEW: your misses first"][min(n, 2)]

    def make(self, s_, i, v):
        rng = self.g.rng
        q, opts, ans, expl, term = QUIZ[s_][i]
        if v == "f":
            order = list(range(4))
            rng.shuffle(order)
            o = [opts[k] for k in order]
            return dict(id=self.qid(s_, i, v), sector=s_, q=q, opts=o, ans=o.index(opts[0]), expl=expl)
        others = [t[4] for j, t in enumerate(QUIZ[s_]) if j != i]
        o = [term] + rng.sample(others, 3)
        rng.shuffle(o)
        return dict(id=self.qid(s_, i, v), sector=s_, q='Which term or idea matches this description?  "{}"'.format(opts[0]),
                    opts=o, ans=o.index(term), expl=term + ": " + expl)

    def start(self, sec):
        meta = self.g.quiz_meta
        seen, missed = meta.setdefault("seen", {}), meta.setdefault("missed", {})
        rng = self.g.rng

        def pick_unique(pool, n):
            out, used = [], set()
            for x in pool:
                if (x[0], x[1]) not in used:
                    out.append(x)
                    used.add((x[0], x[1]))
                if len(out) == n:
                    break
            return out
        if sec == "MIXED":
            pool = [(s_, i, v) for s_ in SECTORS for i in range(len(QUIZ[s_])) for v in "fr"]
            rng.shuffle(pool)
            pool.sort(key=lambda x: (seen.get(self.qid(*x), 0), -missed.get(self.qid(*x), 0)))
            picked = pick_unique(pool, 10)
        else:
            n = meta.get("attempts", {}).get(sec, 0)
            if n == 0:
                picked = [(sec, i, "f") for i in range(len(QUIZ[sec]))]
            elif n == 1:
                picked = [(sec, i, "r") for i in range(len(QUIZ[sec]))]
            else:
                pool = [(sec, i, v) for i in range(len(QUIZ[sec])) for v in "fr"]
                rng.shuffle(pool)
                pool.sort(key=lambda x: (-missed.get(self.qid(*x), 0), seen.get(self.qid(*x), 0)))
                picked = pick_unique(pool, len(QUIZ[sec]))
        rng.shuffle(picked)
        self.g.goto(QuizState(self.g, [self.make(*x) for x in picked], sec))

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "TERM QUIZ")
        self.home_btn(s)
        text_outline(s, "CHOOSE A SECTOR TO STUDY", W // 2, 64, 26, YELLOW, px=2)
        cw, ch = 180, 150
        gx = (W - 5 * cw - 4 * 12) // 2
        att = self.g.quiz_meta.get("attempts", {})
        for i, sec in enumerate(SECTORS):
            x, y = gx + (i % 5) * (cw + 12), 110 + (i // 5) * (ch + 12)
            r = pygame.Rect(x, y, cw, ch)
            frame(s, r, color=PINK if r.collidepoint(self.mouse) else BLUE)
            badge = pygame.Rect(x + cw // 2 - 34, y + 14, 68, 50)
            pygame.draw.rect(s, OUTLINE, badge.move(0, 4), border_radius=8)
            pygame.draw.rect(s, SECTOR_COLOR[sec], badge, border_radius=8)
            text(s, SECTOR_CODE[sec], badge.centerx, badge.y + 11, 24, WHITE, "center")
            text(s, sec.upper(), r.centerx, y + 74, 14, WHITE, "center")
            text(s, "{} questions | played {}x".format(len(QUIZ[sec]), att.get(sec, 0)), r.centerx, y + 96, 12, GREY, "center", False)
            text(s, fit("Next: " + self.next_kind(sec), 11, cw - 16), r.centerx, y + 120, 11, PINK, "center", False)
            self.add_btn(r, lambda sec=sec: self.start(sec))
        br = (W // 2 - 190, 440, 380, 56)
        button(s, br, "MIXED BAG (10 LEAST-SEEN QUESTIONS)", self.hot(br), size=13, color=(170, 70, 230))
        self.add_btn(br, lambda: self.start("MIXED"))
        fr = frame(s, (gx, 520, 5 * cw + 48, 110), color=DGREY, fill=BLACK, title="HOW IT WORKS")
        text_wrap(s, "First play of a sector: 20 'term -> definition' questions. Second play: the same ideas REVERSED (definition -> term). "
                     "After that: a review round that brings back the questions you missed. Your progress is saved under your name.",
                  fr.x + 16, fr.y + 18, fr.w - 32, 15, WHITE, line_h=20)


class QuizState(State):
    track, stage = QZ_TRACK, "QUIZ"

    def __init__(self, g, qs, label):
        super().__init__(g)
        self.qs, self.label = qs, label
        self.i, self.chosen, self.right = 0, None, 0
        self.log = []

    def answer(self, k):
        if self.chosen is not None:
            return
        self.chosen = k
        q = self.qs[self.i]
        ok = k == q["ans"]
        self.right += ok
        self.log.append((q, k))
        meta = self.g.quiz_meta
        meta.setdefault("seen", {})[q["id"]] = meta["seen"].get(q["id"], 0) + 1
        if not ok:
            meta.setdefault("missed", {})[q["id"]] = meta["missed"].get(q["id"], 0) + 1
        else:
            meta.setdefault("missed", {}).pop(q["id"], None)
        self.g.sfx.play("good" if ok else "bad")

    def next(self):
        if self.chosen is None:
            return
        self.i += 1
        self.chosen = None
        if self.i >= len(self.qs):
            if self.label != "MIXED":
                att = self.g.quiz_meta.setdefault("attempts", {})
                att[self.label] = att.get(self.label, 0) + 1
            self.g.save_quiz_meta()
            self.g.record("qz", 100 * self.right / len(self.qs), sector=self.label)
            self.g.goto(QuizEndState(self.g, self.right, len(self.qs), self.log, self.label))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN:
            if pygame.K_1 <= e.key <= pygame.K_4:
                self.answer(e.key - pygame.K_1)
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.next()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "TERM QUIZ")
        self.home_btn(s)
        if self.i >= len(self.qs):
            return
        q = self.qs[self.i]
        text(s, "QUESTION {}/{}  -  {}".format(self.i + 1, len(self.qs), q["sector"].upper()), W // 2, 66, 15, SECTOR_COLOR[q["sector"]], "center")
        text(s, "SCORE {}".format(self.right), 24, 66, 15, PINK)
        fr = frame(s, (70, 94, W - 140, 98), color=BLUE)
        text_wrap(s, q["q"], fr.x + 24, fr.y + 14, fr.w - 110, 18, WHITE, line_h=23, max_lines=3)
        s.blit(sprite(self.g.avatar, 3), (fr.right - 74, fr.y + 18 + int(math.sin(self.t * 5) * 3)))
        for k, opt in enumerate(q["opts"]):
            r = pygame.Rect(70, 204 + k * 56, W - 140, 48)
            col, fill = BLUE, PANEL
            if self.chosen is not None:
                if k == q["ans"]:
                    col, fill = GREEN, (20, 60, 40)
                elif k == self.chosen:
                    col, fill = RED, (70, 16, 30)
            elif r.collidepoint(self.mouse):
                col = PINK
            frame(s, r, color=col, fill=fill)
            text(s, str(k + 1), r.x + 24, r.y + 12, 20, PINK)
            text(s, fit(opt, 16, r.w - 80), r.x + 60, r.y + 14, 16, WHITE)
            self.add_btn(r, lambda k=k: self.answer(k), sound=None)
        if self.chosen is not None:
            ok = self.chosen == q["ans"]
            fr2 = frame(s, (70, 434, W - 140, 192), color=GREEN if ok else RED, fill=BLACK, title="EXPLANATION")
            text(s, "CORRECT!" if ok else "NOT QUITE.", fr2.x + 20, fr2.y + 16, 18, GREEN if ok else RED)
            text(s, fit("Answer: " + q["opts"][q["ans"]], 14, fr2.w - 200), fr2.x + 180, fr2.y + 18, 14, GREEN, shadow=False)
            y = fr2.y + 44
            if not ok:
                text(s, fit("You chose: " + q["opts"][self.chosen], 14, fr2.w - 40), fr2.x + 20, y, 14, RED, shadow=False)
                y += 22
            text(s, "WHY:", fr2.x + 20, y, 15, PINK, shadow=False)
            text_wrap(s, q["expl"], fr2.x + 74, y, fr2.w - 100, 15, WHITE, line_h=20, max_lines=5)
            br = (W // 2 - 100, 638, 200, 46)
            button(s, br, "NEXT >" if self.i < len(self.qs) - 1 else "FINISH >", self.hot(br), size=16)
            self.add_btn(br, self.next)
        else:
            text(s, "Press 1-4 or click an answer", W // 2, 450, 14, GREY, "center")


class QuizEndState(State):
    track, stage = QZ_TRACK, "SCORE"

    def __init__(self, g, right, n, log, label):
        super().__init__(g)
        self.right, self.n, self.log, self.label = right, n, log, label

    def enter(self):
        self.g.sfx.play("fanfare")

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "TERM QUIZ")
        pct = 100 * self.right / self.n
        text_outline(s, "{} / {}  ({:.0f}%)".format(self.right, self.n, pct), W // 2, 70, 36, YELLOW, px=3)
        msg = "Term queen!" if pct >= 80 else ("Solid - review the misses below." if pct >= 50 else "Keep studying - you've got this!")
        text(s, msg, W // 2, 120, 16, PINK, "center")
        s.blit(sprite(self.g.avatar, 4), (W - 140, 70 - int(abs(math.sin(self.t * 6)) * (12 if pct >= 50 else 0))))
        fr = frame(s, (40, 156, W - 80, 460), color=BLUE, title="REVIEW")
        misses = [(q, k) for q, k in self.log if k != q["ans"]]
        if not misses:
            text(s, "Perfect - no misses to review!", fr.x + 20, fr.y + 24, 18, GREEN)
        text(s, "Questions to review:" if misses else "", fr.x + 20, fr.y + 18, 13, PINK, shadow=False)
        for i, (q, k) in enumerate(misses[:20]):
            cx = fr.x + 16 + (i // 10) * ((fr.w - 32) // 2)
            y = fr.y + 40 + (i % 10) * 40
            text(s, "X " + fit(q["q"], 12, (fr.w - 60) // 2), cx, y, 12, RED, shadow=False)
            text(s, fit("-> " + q["opts"][q["ans"]], 12, (fr.w - 80) // 2), cx + 18, y + 16, 12, WHITE, shadow=False)
        b1 = (W // 2 - 160, 630, 320, 50)
        button(s, b1, "EMPIRICAL ANALYSIS >", self.hot(b1), size=15)
        self.add_btn(b1, lambda: self.g.goto(AnalysisState(self.g, "qz", "TERM QUIZ", *quiz_analysis(self.g, self.log, self.label))))


# ---------------------------------------------------------------- THESIS LAB
class TLChooseState(State):
    track, stage = TL_TRACK, "CHOOSE"

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "THESIS LAB")
        self.home_btn(s)
        text_outline(s, "PICK A COMPANY TO RESEARCH", W // 2, 64, 24, YELLOW, px=2)
        text(s, "It is {}. You only know what investors knew that day.".format(THESIS_DATE), W // 2, 98, 14, PINK, "center")
        cw, ch = 188, 112
        gx = (W - 5 * cw - 4 * 10) // 2
        for i, co in enumerate(COMPANIES):
            x, y = gx + (i % 5) * (cw + 10), 126 + (i // 5) * (ch + 10)
            r = pygame.Rect(x, y, cw, ch)
            hov = r.collidepoint(self.mouse)
            done = co["ticker"] in self.g.theses_done
            frame(s, r, color=PINK if hov else BLUE, fill=(60, 20, 80) if hov else PANEL)
            pygame.draw.rect(s, SECTOR_COLOR[co["sector"]], (x + 12, y + 14, 8, ch - 28))
            text(s, co["ticker"], x + 30, y + 12, 17, WHITE)
            text_wrap(s, co["name"], x + 30, y + 38, cw - 44, 12, WHITE, max_lines=2)
            text(s, co["sector"], x + 30, y + ch - 30, 11, SECTOR_COLOR[co["sector"]], shadow=False)
            if done:
                heart(s, x + cw - 30, y + 12, 2)
            self.add_btn(r, lambda co=co: self.g.goto(TLProfileState(self.g, co)))
        text(s, "Two companies from every sector. Hearts mark companies you've already pitched.", W // 2, 626, 12, GREY, "center", False)


class TLProfileState(State):
    track, stage = TL_TRACK, "RESEARCH"

    def __init__(self, g, co):
        super().__init__(g)
        self.co = co

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "THESIS LAB")
        self.home_btn(s)
        co = self.co
        text_outline(s, "{} ({})".format(co["name"], co["ticker"]), W // 2, 62, 22, YELLOW, px=2)
        text(s, "{}  |  Price ${}  |  P/E {}  |  Dividend yield {:.1f}%  |  As of {}".format(
            co["sector"], fmt_price(co["price"]), "n/m (loss)" if co["pe"] is None else co["pe"], co["dy"], THESIS_DATE),
            W // 2, 94, 12, CYAN, "center", False)
        fr = frame(s, (24, 124, 590, 104), color=BLUE, title="COMPANY OVERVIEW")
        text_wrap(s, co["overview"], fr.x + 16, fr.y + 16, fr.w - 32, 15, WHITE, line_h=19)
        fr = frame(s, (24, 244, 590, 188), color=BLUE, title="RECENT DEVELOPMENTS")
        y = fr.y + 18
        for d in co["dev"]:
            heart(s, fr.x + 14, y + 4, 1)
            y = text_wrap(s, d, fr.x + 30, y, fr.w - 46, 14, WHITE, line_h=18) + 6
        fr = frame(s, (24, 448, 590, 176), color=RED, title="KEY RISKS", title_color=RED)
        y = fr.y + 18
        for d in co["risks"]:
            pellet(s, fr.x + 18, y + 8, 3, RED)
            y = text_wrap(s, d, fr.x + 30, y, fr.w - 46, 14, WHITE, line_h=18) + 5
        fr = frame(s, (628, 124, 372, 500), color=PINK, title="MACRO FACTORS THAT MATTER", title_color=PINK)
        y = fr.y + 20
        for k, why in co["macro"]:
            text(s, MACRO_LABEL[k], fr.x + 16, y, 12, CYAN, shadow=False)
            text(s, MACRO_FMT[k].format(THESIS_MACRO[k]), fr.right - 16, y - 2, 16, WHITE, "right")
            y = text_wrap(s, why, fr.x + 16, y + 22, fr.w - 32, 14, WHITE, line_h=18) + 14
        text(s, "TODAY'S BACKDROP", fr.x + 16, y, 12, PINK, shadow=False)
        y += 20
        for k in ("rate", "cpi", "oil", "unemp", "gdp"):
            text(s, MACRO_LABEL[k].split(" (")[0], fr.x + 16, y, 11, GREY, shadow=False)
            text(s, MACRO_FMT[k].format(THESIS_MACRO[k]), fr.right - 16, y, 12, WHITE, "right", False)
            y += 18
        b1, b2 = (24, 636, 180, 48), (W - 284, 636, 260, 48)
        button(s, b1, "< OTHER COMPANY", self.hot(b1), color=BLUE, size=13)
        button(s, b2, "WRITE YOUR THESIS >", self.hot(b2), size=15)
        self.add_btn(b1, lambda: self.g.goto(TLChooseState(self.g)))
        self.add_btn(b2, lambda: self.g.goto(TLWriteState(self.g, self.co)))


class TLWriteState(State):
    track, stage = TL_TRACK, "WRITE"

    def __init__(self, g, co):
        super().__init__(g)
        self.co = co
        self.rec = None
        self.boxes = {
            "thesis": TextBox((24, 186, 600, 182), "THESIS - your view and WHY (drivers, valuation, macro link)",
                              placeholder="e.g. BUY: rate hikes in 2022 should widen margins because..."),
            "catalysts": TextBox((24, 400, 600, 96), "CATALYSTS - what events will prove you right, and WHEN?",
                                 placeholder="e.g. Q1 earnings in February; regulator decision expected by..."),
            "risks": TextBox((24, 528, 600, 96), "RISKS - what could go wrong / what would change your mind?",
                             placeholder="e.g. If oil falls below... / if the deal is blocked..."),
        }
        self.order = ["thesis", "catalysts", "risks"]
        self.focus = "thesis"
        self.msg = ""

    def enter(self):
        pygame.key.start_text_input()

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.TEXTINPUT and self.focus:
            self.boxes[self.focus].add(e.text)
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_BACKSPACE and self.focus:
                self.boxes[self.focus].backspace()
            elif e.key == pygame.K_TAB:
                self.focus = self.order[(self.order.index(self.focus) + 1) % 3]
            elif e.key == pygame.K_RETURN and self.focus:
                self.boxes[self.focus].add(" ")

    def submit(self):
        if not self.rec or len(self.boxes["thesis"].value.strip()) < 20:
            self.msg = "Choose BUY / HOLD / SELL and write at least a sentence of thesis."
            self.g.sfx.play("bad")
            return
        pygame.key.stop_text_input()
        vals = {k: b.value.strip() for k, b in self.boxes.items()}
        total, rows, themes = score_thesis(self.co, self.rec, vals["thesis"], vals["catalysts"], vals["risks"])

        self.g.theses_done.add(self.co["ticker"])
        self.g.goto(TLScoreState(self.g, self.co, self.rec, vals, total, rows, themes))

    def set_rec(self, r):
        self.rec = r

    def set_focus(self, f):
        self.focus = f

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "THESIS LAB")
        self.home_btn(s)
        co = self.co
        text_outline(s, "YOUR THESIS: " + co["name"].upper(), W // 2, 62, 20, YELLOW, px=2)
        text(s, "YOUR CALL:", 24, 112, 14, CYAN)
        for i, r_ in enumerate(("BUY", "HOLD", "SELL")):
            br = (150 + i * 110, 102, 100, 40)
            col = {"BUY": GREEN, "HOLD": BLUE2, "SELL": RED}[r_]
            button(s, br, r_, self.hot(br), color=col if self.rec == r_ else DGREY, size=15, selected=False)
            self.add_btn(br, lambda r_=r_: self.set_rec(r_), sound="blip")
        for k, b in self.boxes.items():
            b.draw(s, self.focus == k, self.t)
            self.add_btn(b.rect, lambda k=k: self.set_focus(k), sound=None)
        fr = frame(s, (640, 102, 360, 290), color=BLUE, title="YOUR RESEARCH NOTES")
        y = fr.y + 18
        text(s, "Price ${}  P/E {}  Yield {:.1f}%".format(fmt_price(co["price"]), co["pe"] or "n/m", co["dy"]), fr.x + 14, y, 12, CYAN, shadow=False)
        y += 22
        for d in co["dev"]:
            y = text_wrap(s, "+ " + d, fr.x + 14, y, fr.w - 28, 12, WHITE, line_h=15) + 3
        for d in co["risks"][:2]:
            y = text_wrap(s, "- " + d, fr.x + 14, y, fr.w - 28, 12, RED, line_h=15) + 3
        fr = frame(s, (640, 408, 360, 216), color=PINK, title="HOW YOU'LL BE SCORED", title_color=PINK)
        items = ["Company relevance (35)", "Relevant macro drivers (20)", "Stays on topic (15)",
                 "Relevant catalysts (10)", "Relevant risks (10)", "Clear call & reasoning (10)"]
        text(s, "Scored on RELEVANCE to " + co["ticker"] + ":", fr.x + 16, fr.y + 16, 13, PINK, shadow=False)
        for i, it in enumerate(items):
            text(s, it, fr.x + 16, fr.y + 42 + i * 27, 14, WHITE, shadow=False)
        if self.msg:
            text(s, self.msg, 24, 640, 13, RED)
        else:
            text(s, "Click a box to type. TAB = next box.", 24, 646, 12, GREY, shadow=False)
        br = (W - 284, 636, 260, 48)
        button(s, br, "SCORE MY THESIS >", self.hot(br), size=15)
        self.add_btn(br, self.submit, sound=None)


class TLScoreState(State):
    track, stage = TL_TRACK, "SCORE"

    def __init__(self, g, co, rec, vals, total, rows, themes):
        super().__init__(g)
        self.co, self.rec, self.vals, self.total, self.rows, self.themes = co, rec, vals, total, rows, themes

    def enter(self):
        self.g.sfx.play("fanfare" if self.total >= 60 else "page")

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "THESIS LAB")
        self.home_btn(s)
        gr, title = grade_for(self.total)
        text_outline(s, "THESIS RELEVANCE: {:.0f}/100  ({})".format(self.total, gr), W // 2, 62, 24, YELLOW, px=2)
        text(s, "{} on {}  -  rated: {}".format(self.rec, self.co["name"], title), W // 2, 98, 14, PINK, "center")
        fr = frame(s, (24, 128, 600, 488), color=BLUE, title="SCORECARD")
        for i, (lbl, pts, mx, tip) in enumerate(self.rows):
            y = fr.y + 22 + i * 78
            col = GREEN if pts >= mx * 0.7 else (GOLD if pts > 0 else RED)
            text(s, lbl, fr.x + 18, y, 15, WHITE)
            bar(s, (fr.x + 330, y + 3, 160, 14), pts / mx, col)
            text(s, "{:.0f}/{}".format(pts, mx), fr.right - 18, y, 15, col, "right")
            text_wrap(s, tip, fr.x + 18, y + 24, fr.w - 36, 13, GREY if pts < mx else GREEN, line_h=17, max_lines=3)
        fr2 = frame(s, (640, 128, 360, 488), color=PINK, title="RELEVANCE MAP", title_color=PINK)
        text(s, "Company themes your thesis covered:", fr2.x + 14, fr2.y + 16, 12, CYAN, shadow=False)
        y = fr2.y + 38
        for lbl, hit in self.themes:
            if hit:
                heart(s, fr2.x + 14, y + 3, 2)
            else:
                pellet(s, fr2.x + 21, y + 9, 3, DGREY)
            y = text_wrap(s, lbl, fr2.x + 38, y, fr2.w - 52, 12, WHITE if hit else GREY, line_h=15, max_lines=2) + 5
            if y > fr2.bottom - 24:
                break
        s.blit(sprite(self.g.avatar, 3), (24, 60 - int(abs(math.sin(self.t * 6)) * (8 if self.total >= 60 else 0))))
        b1, b2 = (24, 632, 220, 50), (W - 314, 632, 290, 50)
        button(s, b1, "< REWRITE", self.hot(b1), color=BLUE, size=14)
        button(s, b2, "WHAT HAPPENED NEXT? >", self.hot(b2), size=15)
        self.add_btn(b1, self.rewrite)
        self.add_btn(b2, lambda: self.g.goto(TLRevealState(self.g, self.co, self.rec, self.vals, self.total)))

    def rewrite(self):
        st = TLWriteState(self.g, self.co)
        st.rec = self.rec
        for k, v in self.vals.items():
            st.boxes[k].value = v
        self.g.goto(st)


class TLRevealState(State):
    track, stage = TL_TRACK, "REVEAL"

    def __init__(self, g, co, rec, vals, total):
        super().__init__(g)
        self.co, self.rec, self.vals, self.total = co, rec, vals, total

    def enter(self):
        co = self.co
        self.ret = co["end_price"] / co["price"] - 1
        rel = self.ret * 100 - TSX_2022
        self.worked = (self.rec == "BUY" and rel > 0) or (self.rec == "SELL" and rel < 0) or (self.rec == "HOLD" and abs(rel) < 10)
        self.g.sfx.play("good" if self.worked else "bad")
        lines = ["THESIS LAB REPORT - {} ({})".format(co["name"], co["ticker"]),
                 "Analyst: {}   As of: {}   Call: {}".format(self.g.name, THESIS_DATE, self.rec), "",
                 "THESIS: " + self.vals["thesis"], "CATALYSTS: " + self.vals["catalysts"], "RISKS: " + self.vals["risks"], "",
                 "Relevance score: {:.0f}/100".format(self.total),
                 "What happened in 2022: {:+.0f}% (TSX {:+.1f}%). {}".format(self.ret * 100, TSX_2022, co["outcome"]),
                 "Data note: approximate figures for training; price returns exclude dividends."]
        self.path = self.g.save_report("thesis_" + co["ticker"].replace(".", ""), lines)
        rows = score_thesis(co, self.rec, self.vals["thesis"], self.vals["catalysts"], self.vals["risks"])[1]
        self.g.theses.append(dict(name=co["name"], rec=self.rec, score=self.total, rows=rows, worked=self.worked, rel=self.ret * 100 - TSX_2022))
        self.g.record("tl", self.total, company=co["ticker"], call=self.rec, worked=self.worked)

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "THESIS LAB")
        self.home_btn(s)
        co = self.co
        text_outline(s, "ONE YEAR LATER: DECEMBER 2022", W // 2, 66, 26, YELLOW, px=2)
        fr = frame(s, (60, 116, W - 120, 200), color=GREEN if self.ret >= 0 else RED, title=co["name"].upper())
        text(s, "${}  ->  ${}".format(fmt_price(co["price"]), fmt_price(co["end_price"])), fr.x + 24, fr.y + 24, 24, WHITE)
        text(s, "{:+.0f}%".format(self.ret * 100), fr.right - 24, fr.y + 18, 40, GREEN if self.ret >= 0 else RED, "right")
        text(s, "TSX in 2022: {:+.1f}%".format(TSX_2022), fr.x + 24, fr.y + 64, 14, CYAN, shadow=False)
        text_wrap(s, co["outcome"], fr.x + 24, fr.y + 100, fr.w - 48, 15, WHITE)
        fr2 = frame(s, (60, 336, W - 120, 220), color=PINK, title="PROCESS vs OUTCOME", title_color=PINK)
        text(s, "Your call: {}   |   Thesis relevance: {:.0f}/100   |   Outcome: {}".format(
            self.rec, self.total, "worked" if self.worked else "didn't work"), fr2.x + 20, fr2.y + 22, 14, WHITE)
        if self.total >= 60 and self.worked:
            msg = "Strong thesis AND a good outcome - this is the goal. Now ask: was it for the reasons you wrote?"
        elif self.total >= 60:
            msg = "Strong thesis, bad outcome. That happens - markets were hit by events nobody knew on Dec 31, 2021 (a war, a historic inflation spike). Judge the process, then check which risk you under-weighted."
        elif self.worked:
            msg = "Lucky! The call worked, but the thesis was thin. A weak process that works once is dangerous - it won't keep working."
        else:
            msg = "Weak thesis and a bad outcome. Go back to the scorecard tips: specifics, macro link, catalysts and risks."
        text_wrap(s, msg, fr2.x + 20, fr2.y + 56, fr2.w - 40, 15, WHITE)
        text(s, "Saved to your reports folder: " + (os.path.basename(self.path) if self.path else "(could not save)"), fr2.x + 20, fr2.bottom - 34, 12, GREEN, shadow=False)
        s.blit(sprite(self.g.avatar, 5), (W // 2 - 50, 566 - int(abs(math.sin(self.t * 6)) * (12 if self.worked else 0))))
        b1, b2 = (60, 630, 260, 50), (W - 380, 630, 320, 50)
        button(s, b1, "TRY ANOTHER COMPANY", self.hot(b1), size=14, color=(170, 70, 230))
        button(s, b2, "EMPIRICAL ANALYSIS >", self.hot(b2), size=15)
        self.add_btn(b1, lambda: self.g.goto(TLChooseState(self.g)))
        self.add_btn(b2, lambda: self.g.goto(AnalysisState(self.g, "tl", "THESIS LAB", *thesis_analysis(self.g))))


# ---------------------------------------------------------------- SIZING (PM)
class SizingState(State):
    track, stage = PM_TRACK, "SIZE"

    def enter(self):
        self.equal()
        self.sel = 0

    def equal(self):
        n = len(self.g.picks)
        eq = min(TCF["MAX_POSITION"], math.floor((1 - TCF["MIN_CASH"] - 0.02) / n * 100) / 100)
        self.w = {c: eq for c in self.g.picks}

    def adj(self, c, d):
        self.w[c] = max(0.0, min(0.5, round(self.w[c] + d, 2)))
        self.g.sfx.play("blip")

    def sector_w(self):
        out = {}
        for c, w_ in self.w.items():
            sec = self.g.scn.by_code[c].sector
            out[sec] = out.get(sec, 0) + w_
        return out

    def cash(self):
        return 1 - sum(self.w.values())

    def checks(self):
        errs = []
        for c, w_ in self.w.items():
            if w_ > TCF["MAX_POSITION"] + 1e-9:
                errs.append("{} above {:.0f}% position cap".format(c, TCF["MAX_POSITION"] * 100))
            if w_ < TCF["MIN_POSITION"] - 1e-9:
                errs.append("{} below {:.0f}% minimum position".format(c, TCF["MIN_POSITION"] * 100))
        for sec, w_ in self.sector_w().items():
            if w_ > TCF["MAX_SECTOR"] + 1e-9:
                errs.append("{} above {:.0f}% sector cap".format(sec, TCF["MAX_SECTOR"] * 100))
        if self.cash() < TCF["MIN_CASH"] - 1e-9:
            errs.append("Cash below {:.0f}% minimum".format(TCF["MIN_CASH"] * 100))
        if self.cash() > TCF["MAX_CASH"] + 1e-9:
            errs.append("Cash above {:.0f}% maximum".format(TCF["MAX_CASH"] * 100))
        return errs

    def confirm(self):
        if self.checks():
            self.g.sfx.play("bad")
            return
        pf = Portfolio(self.g.scn, TCF["START_CAPITAL"])
        V = pf.value()
        for c, w_ in self.w.items():
            pf.buy(c, w_ * V / (1 + TCF["TXN_COST"]))
        pf.snapshot()
        self.g.pf = pf
        self.g.weights0 = dict(self.w)
        self.g.sfx.play("fanfare")
        self.g.goto(QuarterState(self.g, 1))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN:
            c = self.g.picks[self.sel]
            step = 0.05 if pygame.key.get_mods() & pygame.KMOD_SHIFT else 0.01
            if e.key == pygame.K_UP:
                self.sel = (self.sel - 1) % len(self.g.picks)
            elif e.key == pygame.K_DOWN:
                self.sel = (self.sel + 1) % len(self.g.picks)
            elif e.key == pygame.K_LEFT:
                self.adj(c, -step)
            elif e.key == pygame.K_RIGHT:
                self.adj(c, step)
            elif e.key == pygame.K_e:
                self.equal()
            elif e.key == pygame.K_RETURN:
                self.confirm()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "PORTFOLIO MANAGER")
        self.home_btn(s)
        text_outline(s, "SIZE YOUR POSITIONS", W // 2, 64, 26, YELLOW, px=2)
        text(s, "Fund {}  |  Position cap {:.0f}%  |  Sector cap {:.0f}%  |  Cash {:.0f}-{:.0f}%".format(
            fmt_money(TCF["START_CAPITAL"]), TCF["MAX_POSITION"] * 100, TCF["MAX_SECTOR"] * 100, TCF["MIN_CASH"] * 100, TCF["MAX_CASH"] * 100),
            W // 2, 100, 13, WHITE, "center")
        fr = frame(s, (24, 130, 610, 70 + 50 * len(self.g.picks)), color=BLUE, title="POSITIONS")
        for i, c in enumerate(self.g.picks):
            y = fr.y + 26 + i * 50
            st = self.g.scn.by_code[c]
            if i == self.sel:
                pygame.draw.rect(s, (70, 26, 90), (fr.x + 8, y - 6, fr.w - 16, 44))
            text(s, fit(self.g.disp(st), 14, 200), fr.x + 18, y, 14, PINK if i == self.sel else WHITE)
            text(s, st.sector, fr.x + 18, y + 18, 11, SECTOR_COLOR[st.sector], shadow=False)
            b1 = (fr.x + 238, y, 34, 32)
            button(s, b1, "-", self.hot(b1), color=RED, size=16)
            self.add_btn(b1, lambda c=c: self.adj(c, -0.01), sound=None)
            w_ = self.w[c]
            col = RED if (w_ > TCF["MAX_POSITION"] + 1e-9 or w_ < TCF["MIN_POSITION"] - 1e-9) else GREEN
            bar(s, (fr.x + 282, y + 8, 200, 18), w_ / 0.30, col, limit=TCF["MAX_POSITION"] / 0.30)
            b2 = (fr.x + 490, y, 34, 32)
            button(s, b2, "+", self.hot(b2), color=GREEN, size=16)
            self.add_btn(b2, lambda c=c: self.adj(c, 0.01), sound=None)
            text(s, "{:.0f}%".format(w_ * 100), fr.right - 18, y + 6, 16, col, "right")
            self.add_btn((fr.x + 8, y - 6, 220, 44), lambda i=i: setattr(self, "sel", i), sound="blip")
        cash = self.cash()
        y = fr.y + 26 + len(self.g.picks) * 50
        ccol = GREEN if TCF["MIN_CASH"] - 1e-9 <= cash <= TCF["MAX_CASH"] + 1e-9 else RED
        text(s, "CASH", fr.x + 18, y + 4, 15, CYAN)
        bar(s, (fr.x + 282, y + 6, 200, 18), max(0, cash) / 0.30, ccol, limit=TCF["MAX_CASH"] / 0.30)
        text(s, "{:.0f}%".format(cash * 100), fr.right - 18, y + 4, 16, ccol, "right")
        fr2 = frame(s, (650, 130, 350, 330), color=BLUE, title="SECTOR EXPOSURE vs TSX")
        sw = self.sector_w()
        for i, sec in enumerate(sorted(sw, key=lambda k: -sw[k])[:8]):
            y = fr2.y + 26 + i * 36
            text(s, sec, fr2.x + 14, y, 12, SECTOR_COLOR[sec], shadow=False)
            bar(s, (fr2.x + 14, y + 16, 200, 12), sw[sec] / 0.6, RED if sw[sec] > TCF["MAX_SECTOR"] + 1e-9 else SECTOR_COLOR[sec],
                limit=TCF["MAX_SECTOR"] / 0.6)
            text(s, "{:.0f}% (TSX {:.0f}%)".format(sw[sec] * 100, self.g.scn.bench_w[sec] * 100), fr2.right - 12, y + 12, 12, WHITE, "right", False)
        errs = self.checks()
        fr3 = frame(s, (650, 478, 350, 124), color=RED if errs else GREEN, fill=BLACK, title="COMPLIANCE CHECK")
        if errs:
            for i, e_ in enumerate(errs[:4]):
                text(s, "X " + e_, fr3.x + 14, fr3.y + 20 + i * 22, 12, RED, shadow=False)
        else:
            text(s, "ALL LIMITS OK", fr3.x + 14, fr3.y + 24, 18, GREEN)
            text(s, "Committee approves. Ready to trade.", fr3.x + 14, fr3.y + 54, 12, WHITE, shadow=False)
        b = (24, 600, 170, 34)
        button(s, b, "EQUAL WEIGHT", self.hot(b), color=BLUE, size=13)
        self.add_btn(b, self.equal)
        text(s, "UP/DOWN select   LEFT/RIGHT +/-1% (SHIFT 5%)   E = equal weight", 24, 650, 12, GREY, shadow=False)
        br = (W - 260, 620, 236, 52)
        button(s, br, "EXECUTE TRADES >", self.hot(br), size=15, enabled=not errs)
        self.add_btn(br, self.confirm, sound=None)


# ---------------------------------------------------------------- QUARTERS (PM)
class QuarterState(State):
    track = PM_TRACK
    ROWS = 17

    def __init__(self, g, q):
        super().__init__(g)
        self.q = q
        self.stage = "Q{}".format(q)

    def enter(self):
        pf = self.g.pf
        pf.advance()
        self.page = 0
        self.actions, self.amts = {}, {}
        self.filter, self.scroll, self.msg = "ALL", 0, ""
        scn = self.g.scn
        fresh = [st.code for st in scn.stocks if st.code not in pf.sh and st.code not in self.g.pm_offered]
        if len(fresh) < 6:
            fresh = [st.code for st in scn.stocks if st.code not in pf.sh]
        self.ideas = sorted(self.g.rng.sample(fresh, min(7, len(fresh))), key=lambda c: self.g.disp(scn.by_code[c]))
        self.g.pm_offered.update(self.ideas)
        self.p_q = pf.values[-1] / pf.values[-2] - 1
        self.tsx_q = self.g.scn.tsx_r[self.q - 1]
        self.beat = self.p_q >= self.tsx_q
        self.g.sfx.play("good" if self.beat else "bad")

    def acts(self):
        return {c: a for c, a in self.actions.items() if a != "HOLD"}

    def set_action(self, c, a):
        if a == "ADD":
            if self.actions.get(c) != "ADD":
                self.actions[c], self.amts[c] = "ADD", 0.025
            else:
                self.amts[c] = round(self.amts.get(c, 0.025) + 0.025, 4)
                if self.amts[c] > 0.15 + 1e-9:
                    self.actions[c] = "HOLD"
                    self.amts.pop(c, None)
        else:
            self.actions[c] = a
            self.amts.pop(c, None)
        self.msg = ""
        self.g.sfx.play("blip")

    def deploy(self):
        """Spread cash above the 10% minimum across your positions, inside the position & sector caps."""
        pf = self.g.pf
        targets = [c for c in pf.sh if self.actions.get(c) not in ("SELL", "TRIM")] + \
                  [c for c, a in self.actions.items() if a == "ADD" and c not in pf.sh]
        added = 0
        for _ in range(400):
            vals, cash, total, hard, _ = simulate(pf, self.acts(), self.amts)
            placed = False
            for c in sorted(targets, key=lambda c: vals.get(c, 0)):
                a2, m2 = dict(self.acts()), dict(self.amts)
                m2[c] = round((m2.get(c, 0) if a2.get(c) == "ADD" else 0) + 0.005, 4)
                a2[c] = "ADD"
                v2, c2, t2, h2, _ = simulate(pf, a2, m2)
                sec = self.g.scn.by_code[c].sector
                sec_w = sum(v for k, v in v2.items() if self.g.scn.by_code[k].sector == sec) / t2
                if (v2[c] / t2 <= TCF["MAX_POSITION"] + 1e-6 and sec_w <= TCF["MAX_SECTOR"] + 1e-6
                        and c2 / t2 >= TCF["MIN_CASH"] + 0.002):
                    self.actions[c], self.amts[c] = "ADD", m2[c]
                    added += 1
                    placed = True
                    break
            if not placed:
                break
        self.msg = "Invested {:.1f}% of the fund from spare cash.".format(added * 0.5) if added else "No spare cash above the 1% minimum (or limits reached)."
        self.g.sfx.play("coin" if added else "bad")

    def confirm(self):
        pf = self.g.pf
        acts = self.acts()
        _, _, _, hard, soft = simulate(pf, acts, self.amts)
        if hard:
            self.g.sfx.play("bad")
            return
        t, V = pf.t, pf.value()
        for c in set(list(pf.sh.keys()) + list(acts.keys())):
            st = self.g.scn.by_code[c]
            held = c in pf.sh
            a = acts.get(c, "HOLD")
            if not held and a == "HOLD":
                continue
            self.g.decisions.append(dict(t=t, code=c, action=a, price=st.path[t], cost=pf.cost.get(c) if held else None,
                                         qret=st.rets[t - 1], nret=st.rets[t], weight=pf.pos_value(c) / V))
        for c, a in acts.items():
            if a == "SELL":
                pf.sell(c, 1.0)
            elif a == "TRIM":
                pf.sell(c, 0.5)
        for c, a in acts.items():
            if a == "ADD":
                pf.buy(c, self.amts.get(c, TCF["ADD_STEP"]) * V)
        for s_ in soft:
            self.g.soft_breaches.append("Q{}: {}".format(t, s_))
        pf.snapshot()
        self.g.sfx.play("coin")
        self.g.goto(QuarterState(self.g, self.q + 1))

    def results(self):
        self.g.goto(PMResults(self.g))

    def rows(self):
        pf, scn = self.g.pf, self.g.scn
        held = sorted(pf.sh.keys(), key=lambda c: self.g.disp(scn.by_code[c]))
        others = [c for c in self.ideas if c not in pf.sh]
        f = self.filter
        if f == "HELD":
            return held, []
        if f != "ALL":
            held = [c for c in held if scn.by_code[c].sector == f]
            others = [c for c in others if scn.by_code[c].sector == f]
        return held, others

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.MOUSEWHEEL and self.page == 1:
            h, o = self.rows()
            self.scroll = max(0, min(max(0, len(h) + len(o) - self.ROWS), self.scroll - e.y * 2))
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN and self.page == 0:
            if self.q < 4:
                self.page = 1
            else:
                self.results()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "PORTFOLIO MANAGER")
        stats_button(self, s)
        (self.draw_news if self.page == 0 else self.draw_desk)(s)

    def draw_news(self, s):
        pf, scn = self.g.pf, self.g.scn
        text_outline(s, "3 MONTHS LATER...  QUARTER {} / 4".format(self.q), W // 2 - 60, 66, 24, YELLOW, px=2)
        fr = frame(s, (24, 104, 340, 316), color=BLUE, title="MACRO UPDATE (latest releases)")
        m0, m1 = scn.macro[self.q - 1], scn.macro[self.q]
        for i, (k, label, f, _) in enumerate([x for x in MACRO_FIELDS if x[0] != "tsx12"]):
            y = fr.y + 18 + i * 26
            text(s, SHORT_LABEL[k], fr.x + 14, y, 12, CYAN, shadow=False)
            text(s, f.format(m1[k]), fr.x + 208, y - 1, 14, WHITE, "right")
            d = m1[k] - m0[k]
            text(s, "^" if d > 1e-9 else ("v" if d < -1e-9 else "="), fr.x + 220, y - 1, 14, PINK if abs(d) > 1e-9 else GREY, shadow=False)
            text(s, "was " + f.format(m0[k]), fr.right - 12, y, 11, GREY, "right", False)
        fr2 = frame(s, (380, 104, 620, 316), color=BLUE, title="WHAT HAPPENED THIS QUARTER")
        text(s, fit("Source: macro - Bank of Canada / Statistics Canada releases; returns - " + DATA_SOURCE, 9, 600), 690, 410, 9, GREY, "center", False)
        for i, h_ in enumerate(scn.news[self.q][:int(self.t * 3)]):
            heart(s, fr2.x + 18, fr2.y + 32 + i * 50, 2)
            text_wrap(s, h_, fr2.x + 40, fr2.y + 28 + i * 50, fr2.w - 60, 16, WHITE)
        fr3 = frame(s, (24, 434, 976, 196), color=GREEN if self.beat else RED, title="YOUR SCOREBOARD")
        text(s, "FUND VALUE", fr3.x + 20, fr3.y + 24, 13, CYAN, shadow=False)
        text(s, fmt_money(pf.value()), fr3.x + 20, fr3.y + 42, 28, WHITE)
        text(s, "THIS QUARTER", fr3.x + 20, fr3.y + 86, 13, CYAN, shadow=False)
        text(s, "YOU " + fmt_pct(self.p_q), fr3.x + 20, fr3.y + 104, 18, GREEN if self.p_q >= 0 else RED)
        text(s, "TSX " + fmt_pct(self.tsx_q), fr3.x + 20, fr3.y + 130, 18, GREEN if self.tsx_q >= 0 else RED)
        text(s, "BEAT THE INDEX!" if self.beat else "TRAILED THE INDEX", fr3.x + 20, fr3.y + 158, 14, PINK if self.beat else ORANGE)
        bpath = [1.0]
        for r in scn.tsx_r[:self.q]:
            bpath.append(bpath[-1] * (1 + r))
        line_chart(s, (fr3.x + 250, fr3.y + 14, 520, 172), [([x / pf.values[0] for x in pf.values], PINK, "YOU"), (bpath, CYAN, "TSX")],
                   labels=["START"] + ["Q{}".format(i + 1) for i in range(self.q)])
        bob = -abs(math.sin(self.t * 7)) * 22 if self.beat else 0
        s.blit(sprite(self.g.avatar, 5), (fr3.right - 150, fr3.y + 50 + int(bob)))
        lbl = "DECISION DESK >" if self.q < 4 else "FINAL RESULTS >"
        br = (W // 2 - 130, 642, 260, 50)
        button(s, br, lbl, self.hot(br), size=16)
        self.add_btn(br, (lambda: setattr(self, "page", 1)) if self.q < 4 else self.results, sound="page")

    def set_filter(self, f):
        self.filter, self.scroll = f, 0

    def draw_desk(self, s):
        pf, scn = self.g.pf, self.g.scn
        text_outline(s, "DECISION DESK - QUARTER {}".format(self.q), 24, 62, 20, YELLOW, px=2, align="left")
        chips = [("ALL", "ALL", PINK), ("HELD", "HELD", GOLD)] + [(sec, SECTOR_CODE[sec], SECTOR_COLOR[sec]) for sec in SECTORS]
        x = 24
        for key, lbl, col in chips:
            wdt = 56 if key in ("ALL", "HELD") else 42
            r = pygame.Rect(x, 92, wdt, 22)
            on = self.filter == key
            pygame.draw.rect(s, col if on else PANEL, r, border_radius=6)
            pygame.draw.rect(s, col, r, 2, border_radius=6)
            text(s, lbl, r.centerx, r.y + 3, 11, OUTLINE if on else WHITE, "center", False)
            self.add_btn(r, lambda key=key: self.set_filter(key), sound="blip")
            x += wdt + 5
        text(s, "Below the line: {} NEW IDEAS this quarter".format(len(self.ideas)), W - 24, 96, 11, GOLD, "right", False)
        V = pf.value()
        held, others = self.rows()
        rows = held + others
        self.scroll = min(self.scroll, max(0, len(rows) - self.ROWS))
        cols = [("COMPANY", 196), ("PRICE", 66), ("QTR", 54), ("SINCE", 56), ("COST", 66), ("P/L", 54), ("WT", 44), ("TREND", 66), ("ACTION", 250)]
        x0, y0 = 22, 120
        x = x0
        for lbl, w_ in cols:
            text(s, lbl, x, y0, 11, CYAN, shadow=False)
            x += w_
        rh = 25
        for i, c in enumerate(rows[self.scroll:self.scroll + self.ROWS]):
            st = scn.by_code[c]
            y = y0 + 18 + i * rh
            isheld = c in pf.sh
            if self.scroll + i == len(held) and held:
                pygame.draw.line(s, BLUE, (x0, y - 3), (W - 22, y - 3), 2)
            p = st.path[pf.t]
            if pygame.Rect(x0 - 6, y - 2, W - 32, rh - 2).collidepoint(self.mouse):
                pygame.draw.rect(s, (60, 24, 84), (x0 - 6, y - 2, W - 32, rh - 2))
            vals = [(fit(self.g.disp(st), 12, 188), SECTOR_COLOR[st.sector] if isheld else GREY),
                    (fmt_price(p), WHITE if isheld else GREY),
                    (fmt_pct(st.rets[pf.t - 1], 0), GREEN if st.rets[pf.t - 1] >= 0 else RED),
                    (fmt_pct(p / st.path[0] - 1, 0), GREEN if p >= st.path[0] else RED)]
            if isheld:
                cst = pf.cost[c]
                wt = pf.pos_value(c) / V
                vals += [(fmt_price(cst), WHITE), (fmt_pct(p / cst - 1, 0), GREEN if p >= cst else RED),
                         ("{:.0f}%".format(100 * wt), RED if wt > TCF["MAX_POSITION"] else WHITE)]
            else:
                vals += [("-", DGREY)] * 3
            x = x0
            for (v, col), (lbl, w_) in zip(vals, cols):
                text(s, v, x, y + 3, 12, col, shadow=False)
                x += w_
            sparkline(s, (x, y + 2, 54, 16), st.path[:pf.t + 1])
            x += cols[7][1]
            cur = self.actions.get(c, "HOLD")
            for k, o in enumerate(["HOLD", "ADD", "TRIM", "SELL"] if isheld else ["BUY"]):
                br = pygame.Rect(x + k * 60, y, 56, rh - 4)
                code = "ADD" if o == "BUY" else o
                on = cur == code
                if code == "ADD" and on:
                    o = "+{:.1f}%".format(self.amts.get(c, TCF["ADD_STEP"]) * 100)
                colr = {"HOLD": BLUE2, "ADD": GREEN, "TRIM": GOLD, "SELL": RED}[code]
                pygame.draw.rect(s, colr if on else PANEL, br, border_radius=5)
                pygame.draw.rect(s, colr if (on or br.collidepoint(self.mouse)) else DGREY, br, 2, border_radius=5)
                text(s, o, br.centerx, br.y + 4, 11, OUTLINE if on else (WHITE if isheld else GREY), "center", False)
                self.add_btn(br, lambda c=c, a=code: self.set_action(c, a), sound=None)
        if len(rows) > self.ROWS:
            frac = self.scroll / max(1, len(rows) - self.ROWS)
            s.fill(DGREY, (W - 12, y0 + 18, 4, self.ROWS * rh))
            s.fill(PINK, (W - 13, y0 + 18 + int(frac * (self.ROWS * rh - 40)), 6, 40))
        acts = self.acts()
        vals, cash, total, hard, soft = simulate(pf, acts, self.amts)
        spare = max(0, cash / total - TCF["MIN_CASH"])
        by = y0 + 18 + self.ROWS * rh + 6
        fr = frame(s, (22, by, 724, H - by - 8), color=RED if hard else (GOLD if soft else GREEN), fill=BLACK, title="COMPLIANCE & CASH")
        text(s, "After trades: {} positions | cash {:.1f}% (minimum {:.0f}%) | spare cash to invest: {:.1f}%".format(
            len(vals), 100 * cash / total, TCF["MIN_CASH"] * 100, 100 * spare), fr.x + 14, fr.y + 12, 12, WHITE, shadow=False)
        msgs = [("X " + m, RED) for m in hard] + [("! " + m, GOLD) for m in soft]
        if self.msg:
            msgs = [(self.msg, CYAN)] + msgs
        if not msgs:
            msgs = [("All limits OK.  Tip: click ADD/BUY again for +2.5% more (up to 15%).", GREEN)]
        for i, (m, col) in enumerate(msgs[:3]):
            text(s, fit(m, 12, fr.w - 28), fr.x + 14, fr.y + 32 + i * 18, 12, col, shadow=False)
        b1 = (760, by + 2, 240, 40)
        button(s, b1, "INVEST SPARE CASH", self.hot(b1), size=12, color=(170, 70, 230))
        self.add_btn(b1, self.deploy, sound=None)
        b2 = (760, by + 52, 240, 46)
        button(s, b2, "CONFIRM & ADVANCE", self.hot(b2), size=13, enabled=not hard, color=GREEN)
        self.add_btn(b2, self.confirm, sound=None)


# ---------------------------------------------------------------- RESULTS (TM + PM)
class ResultsBase(State):
    stage = "RESULTS"
    PAGES = []
    GAME = ""

    def enter(self):
        self.page = 0
        self.conf = []
        self.g.sfx.play("fanfare")
        if self.a["active"] > 0:
            for _ in range(120):
                self.conf.append([W / 2, H / 2, random.uniform(-300, 300), random.uniform(-500, -100),
                                  random.choice([PINK, YELLOW, CYAN, GOLD, WHITE, ORANGE]), random.uniform(2, 4)])

    def update(self, dt):
        super().update(dt)
        for c in self.conf:
            c[0] += c[2] * dt
            c[1] += c[3] * dt
            c[3] += 500 * dt
            c[5] -= dt
        self.conf = [c for c in self.conf if c[5] > 0]

    def turn(self, d):
        self.page = (self.page + d) % len(self.PAGES)
        self.g.sfx.play("page")

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.MOUSEWHEEL:
            self.rscroll = max(0, getattr(self, "rscroll", 0) - e.y)
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_RIGHT, pygame.K_RETURN):
                self.turn(1)
            elif e.key == pygame.K_LEFT:
                self.turn(-1)
            elif e.key == pygame.K_DOWN:
                self.rscroll = getattr(self, "rscroll", 0) + 1
            elif e.key == pygame.K_UP:
                self.rscroll = max(0, getattr(self, "rscroll", 0) - 1)

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, self.GAME)
        self.home_btn(s)
        text_outline(s, self.PAGES[self.page][0], W // 2, 64, 26, YELLOW, px=2)
        self.PAGES[self.page][1](self, s)
        for i in range(len(self.PAGES)):
            pellet(s, W // 2 - 36 + i * 24, H - 22, 6 if i == self.page else 4, PINK if i == self.page else DGREY)
        b1, b2 = (24, H - 52, 120, 42), (W - 144, H - 52, 120, 42)
        button(s, b1, "< BACK", self.hot(b1), color=BLUE, size=14)
        button(s, b2, "NEXT >", self.hot(b2), size=14)
        self.add_btn(b1, lambda: self.turn(-1), sound=None)
        self.add_btn(b2, lambda: self.turn(1), sound=None)
        for x, y, vx, vy, col, life in self.conf:
            s.fill(col, (int(x), int(y), 6, 6))

    def p_reveal(self, s):
        scn = self.g.scn
        text(s, "YOU WERE TRANSPORTED TO...", W // 2, 100, 14, WHITE, "center")
        text_outline(s, scn.raw["reveal_date"][:int(self.t * 18)], W // 2, 120, 32, PINK, px=3)
        text(s, scn.raw["reveal_title"], W // 2, 166, 17, CYAN, "center")
        fr = frame(s, (40, 194, W - 80, 86), color=DGREY, fill=BLACK)
        text_wrap(s, scn.raw["reveal_text"], fr.x + 16, fr.y + 12, fr.w - 32, 13, WHITE)
        fr = frame(s, (40, 296, W - 80, 340), color=BLUE, title="ONE-YEAR RETURN OF EVERY STOCK ({}) - SCROLL WITH WHEEL OR UP/DOWN".format(
            "total return, Yahoo Finance" if YAHOO else "price return, built-in data"))
        stocks = sorted(scn.stocks, key=lambda st: -(st.path[4] / st.path[0]))
        nrows = (len(stocks) + 1) // 2
        self.rscroll = max(0, min(getattr(self, "rscroll", 0), nrows - 8))
        if nrows > 8:
            sb = pygame.Rect(fr.right - 12, fr.y + 18, 5, fr.h - 52)
            s.fill(DGREY, sb)
            s.fill(PINK, (sb.x - 1, sb.y + int(self.rscroll / (nrows - 8) * (sb.h - 40)), 7, 40))
        for i, st in enumerate(stocks):
            row = i // 2 - self.rscroll
            if not 0 <= row < 8:
                continue
            cx = fr.x + 20 + (i % 2) * ((fr.w - 40) // 2)
            y = fr.y + 20 + row * 36
            r_ = st.path[4] / st.path[0] - 1
            mine = st.code in self.g.picks
            if mine:
                heart(s, cx, y + 2, 2)
            nm = "{} ({})".format(st.name, st.ticker) + (" = " + st.alias.replace("Company ", "Co. ") if self.g.hide_names else "")
            text(s, fit(nm, 13, 380), cx + 24, y + 2, 13, PINK if mine else WHITE, shadow=False)
            text(s, fmt_pct(r_, 0), cx + 440, y + 2, 14, GREEN if r_ >= 0 else RED, "right", False)
        text(s, "Heart = your pick.  Rank {}-{} of {}".format(2 * self.rscroll + 1, min(len(stocks), 2 * self.rscroll + 16), len(stocks)),
             fr.right - 22, fr.bottom - 24, 11, GREY, "right", False)

    def p_score(self, s):
        a = self.a
        fr = frame(s, (24, 100, 600, 340), color=BLUE, title="GROWTH OF $1")
        line_chart(s, (fr.x + 8, fr.y + 14, fr.w - 16, fr.h - 22), [(a["p_path"], PINK, self.g.name), (a["b_path"], CYAN, "S&P/TSX")],
                   labels=["START"] + self.g.scn.raw["quarters"])
        fr2 = frame(s, (640, 100, 360, 340), color=BLUE, title="RISK & RETURN")
        rows = [("", "YOU", "TSX"), ("Total return", fmt_pct(a["p_ret"]), fmt_pct(a["b_ret"])),
                ("Volatility", fmt_pct(a["p_vol"], 1, False), fmt_pct(a["b_vol"], 1, False)),
                ("Sharpe ratio", "{:.2f}".format(a["p_sharpe"]), "{:.2f}".format(a["b_sharpe"])),
                ("Max drawdown", fmt_pct(a["p_mdd"]), fmt_pct(a["b_mdd"])),
                ("Beta", "{:.2f}".format(a["beta"]), "1.00")]
        for i, (l_, y_, b_) in enumerate(rows):
            y = fr2.y + 24 + i * 48
            text(s, l_, fr2.x + 14, y, 13, CYAN, shadow=False)
            text(s, y_, fr2.x + 230, y, 14, PINK if i == 0 else WHITE, "right", i == 0)
            text(s, b_, fr2.right - 16, y, 14, PINK if i == 0 else WHITE, "right", i == 0)
        act = a["active"]
        fr3 = frame(s, (24, 458, 976, 172), color=GREEN if act >= 0 else RED, fill=BLACK, title="VERDICT")
        text(s, "{} THE TSX BY {:.1f} PERCENTAGE POINTS".format("BEAT" if act >= 0 else "TRAILED", abs(act) * 100), fr3.x + 20, fr3.y + 22, 20,
             GREEN if act >= 0 else RED)
        text(s, "Final fund value: {}".format(fmt_money(self.g.pf.values[-1])), fr3.x + 20, fr3.y + 56, 13, WHITE, shadow=False)
        text_wrap(s, "Sharpe = (return - T-bill rate) / volatility, annualised from 4 quarterly returns - a tiny sample, so treat "
                     "risk stats as illustrative. Did you earn your return, or just take more risk (beta {:.2f})?".format(a["beta"]),
                  fr3.x + 20, fr3.y + 82, fr3.w - 200, 12, GREY)
        s.blit(sprite(self.g.avatar, 6), (fr3.right - 150, fr3.y + 22 - int(abs(math.sin(self.t * 6)) * (14 if act >= 0 else 0))))

    def p_attr(self, s):
        draw_brinson(s, self.attr)

    def end_buttons(self, s, y, key):
        b1 = (W // 2 - 160, y, 320, 44)
        button(s, b1, "EMPIRICAL ANALYSIS >", self.hot(b1), size=15)
        self.add_btn(b1, lambda: self.to_analysis(key))

    def to_analysis(self, key):
        st, fi, ac = portfolio_analysis(self.g, self.a, key)
        self.g.goto(AnalysisState(self.g, key, self.GAME, st, fi, ac))


def draw_brinson(s, b, top=100):
    """Brinson attribution panels: the three effects, then sector by sector, then how to read it."""
    fr = frame(s, (24, top, 400, 314), color=BLUE, title="WHERE DID THE ACTIVE RETURN COME FROM?")
    items = [("ACTIVE RETURN vs S&P/TSX", b["active"]), ("SECTOR ALLOCATION", b["alloc"]), ("STOCK SELECTION", b["sel"]),
             ("INTERACTION", b["inter"]), ("CASH, COSTS & OTHER", b["other"])]
    mx = max(0.02, max(abs(v) for _, v in items))
    cx = fr.x + 290
    for i, (lbl, v) in enumerate(items):
        y = fr.y + 24 + i * 56
        text(s, lbl, fr.x + 14, y, 12, CYAN if i else YELLOW, shadow=False)
        text(s, "{:+.2f} pts".format(100 * v), fr.x + 14, y + 18, 17, GREEN if v >= 0 else RED, shadow=False)
        wpx = int(95 * abs(v) / mx)
        rr = pygame.Rect(cx, y + 8, wpx, 22) if v >= 0 else pygame.Rect(cx - wpx, y + 8, wpx, 22)
        pygame.draw.rect(s, GREEN if v >= 0 else RED, rr)
        pygame.draw.line(s, GREY, (cx, y + 2), (cx, y + 36), 2)
    fr2 = frame(s, (436, top, 564, 314), color=BLUE, title="BY SECTOR  (percentage points)")
    hx = [(fr2.x + 14, "SECTOR", "left"), (fr2.x + 196, "YOU / TSX WT", "right"), (fr2.x + 268, "ALLOC.", "right"),
          (fr2.x + 336, "SELECT.", "right"), (fr2.x + 404, "INTER.", "right"), (fr2.x + 470, "TOTAL", "right")]
    for x, h, al in hx:
        text(s, h, x, fr2.y + 14, 10, CYAN, al, False)
    rows = sorted(b["rows"], key=lambda r: -abs(r[5] + r[6] + r[7]))
    mt = max(0.005, max(abs(r[5] + r[6] + r[7]) for r in rows))
    for i, (sec, wp, wb, rps, rbs, al, se, it) in enumerate(rows):
        y = fr2.y + 34 + i * 27
        tot = al + se + it
        text(s, fit(sec, 12, 120), fr2.x + 14, y, 12, SECTOR_COLOR.get(sec, WHITE), shadow=False)
        text(s, "{:.0f}% / {:.0f}%".format(100 * wp, 100 * wb), fr2.x + 196, y, 12, WHITE if abs(wp - wb) > 0.02 else GREY, "right", False)
        for x, v in ((268, al), (336, se), (404, it), (470, tot)):
            text(s, "{:+.2f}".format(100 * v), fr2.x + x, y, 12, (GREEN if v > 0.00005 else (RED if v < -0.00005 else GREY)), "right", False)
        wpx = int(min(70, 70 * abs(tot) / mt))
        bx = fr2.x + 482
        pygame.draw.rect(s, GREEN if tot >= 0 else RED, (bx, y + 3, wpx, 10))
    fr3 = frame(s, (24, top + 326, 976, 638 - (top + 326)), color=DGREY, fill=BLACK, title="HOW TO READ IT  -  " + b["model"].upper())
    best = max(rows, key=lambda r: r[5] + r[6] + r[7])
    worst = min(rows, key=lambda r: r[5] + r[6] + r[7])
    lead = max((("sector allocation", b["alloc"]), ("stock selection", b["sel"]), ("interaction", b["inter"])), key=lambda kv: abs(kv[1]))
    summary = ("Biggest effect: {} ({:+.2f} pts). Best sector: {} ({:+.2f} pts); worst: {} ({:+.2f} pts). ".format(
        lead[0], 100 * lead[1], best[0], 100 * (best[5] + best[6] + best[7]), worst[0], 100 * (worst[5] + worst[6] + worst[7])))
    text_wrap(s, summary + BRINSON_HELP, fr3.x + 16, fr3.y + 16, fr3.w - 32, 12, WHITE, line_h=17)


class TMResults(ResultsBase):
    track = TM_TRACK
    GAME = "TIME MACHINE"

    def __init__(self, g):
        super().__init__(g)
        self.a = analyse(g.pf, g.scn, None, g.sectors)
        hit = len(self.a["sector_hits"]) / max(1, len(g.sectors))
        self.score = 0.6 * self.a["perf_score"] + 0.4 * hit * 100
        self.attr = brinson_from_analysis(self.a, g.scn)
        g.record("tm", self.score, scenario=g.scn.raw["id"], ret=self.a["p_ret"], tsx=self.a["b_ret"], env_ok=getattr(g, "tm_env_ok", None),
                 sectors=list(g.sectors), picks=list(g.picks), attr=attr_record(self.attr))
        a = self.a
        lines = ["TIME MACHINE REPORT - {}".format(g.name), "Scenario: {} ({})".format(g.scn.raw["reveal_title"], g.scn.raw["reveal_date"]),
                 "Sector calls: " + ", ".join(g.sectors), "Picks (equal weight, buy & hold): " +
                 ", ".join("{} {:+.0f}%".format(g.scn.by_code[c].name, (g.scn.by_code[c].path[4] / g.scn.by_code[c].path[0] - 1) * 100) for c in g.picks),
                 "Return {:+.1f}% vs TSX {:+.1f}%  |  Allocation {:+.2f}%  Selection {:+.2f}%".format(a["p_ret"] * 100, a["b_ret"] * 100, a["alloc"] * 100, a["sel"] * 100),
                 "Score {:.0f}/100".format(self.score)] + attr_lines(self.attr)
        g.save_report("timemachine", lines)

    def p_sectors(self, s):
        a = self.a
        fr = frame(s, (24, 100, 620, 470), color=BLUE, title="EVERY SECTOR'S 1-YEAR RETURN vs THE TSX")
        tots = a["sect_tot"]
        mx = max(0.05, max(abs(v) for v in tots.values()), abs(a["b_ret"]))
        cx = fr.x + 400
        for i, sec in enumerate(sorted(SECTORS, key=lambda k: -tots[k])):
            y = fr.y + 22 + i * 42
            mine = sec in self.g.sectors
            if mine:
                heart(s, fr.x + 12, y + 2, 2)
            text(s, sec, fr.x + 36, y, 14, PINK if mine else WHITE)
            v = tots[sec]
            wpx = int(180 * abs(v) / mx)
            pygame.draw.rect(s, GREEN if v >= a["b_ret"] else RED, (cx, y + 2, wpx, 18) if v >= 0 else (cx - wpx, y + 2, wpx, 18))
            text(s, fmt_pct(v, 0), fr.x + 290, y, 13, GREEN if v >= a["b_ret"] else RED, "right", False)
        tx = cx + int(180 * a["b_ret"] / mx) if a["b_ret"] >= 0 else cx - int(180 * -a["b_ret"] / mx)
        pygame.draw.line(s, CYAN, (tx, fr.y + 16), (tx, fr.bottom - 30), 2)
        text(s, "TSX {:+.0f}%".format(a["b_ret"] * 100), tx, fr.bottom - 26, 11, CYAN, "center", False)
        fr2 = frame(s, (660, 100, 340, 470), color=PINK, title="FINAL SCORE", title_color=PINK)
        gr, title = grade_for(self.score)
        text_outline(s, gr, fr2.centerx, fr2.y + 24, 64, YELLOW, px=4)
        text(s, title, fr2.centerx, fr2.y + 110, 14, PINK, "center")
        text(s, "{:.0f}/100".format(self.score), fr2.centerx, fr2.y + 134, 18, WHITE, "center")
        text(s, "Sector calls that beat TSX:", fr2.x + 16, fr2.y + 176, 12, CYAN, shadow=False)
        text(s, "{} of {}".format(len(a["sector_hits"]), len(self.g.sectors)), fr2.x + 16, fr2.y + 196, 18, WHITE)
        text(s, "Active return vs TSX:", fr2.x + 16, fr2.y + 232, 12, CYAN, shadow=False)
        text(s, fmt_pct(a["active"]), fr2.x + 16, fr2.y + 252, 18, GREEN if a["active"] >= 0 else RED)
        text_wrap(s, "Score = 60% performance vs TSX + 40% sector-call hit rate.", fr2.x + 16, fr2.y + 292, fr2.w - 32, 11, GREY)
        s.blit(sprite(self.g.avatar, 5), (fr2.centerx - 50, fr2.bottom - 110 - int(abs(math.sin(self.t * 5)) * 10)))
        self.end_buttons(s, 586, "tm")

    PAGES = [("THE REVEAL", ResultsBase.p_reveal), ("SCOREBOARD", ResultsBase.p_score),
             ("ATTRIBUTION", ResultsBase.p_attr), ("YOUR SECTOR CALLS", p_sectors)]


class PMResults(ResultsBase):
    track = PM_TRACK
    GAME = "PORTFOLIO MANAGER"

    def __init__(self, g):
        super().__init__(g)
        self.a = analyse(g.pf, g.scn, g.decisions)
        self.passive = pm_passive(g)
        self.disc = max(0, 100 - 12 * len(self.a["mistakes"]))
        self.score = 0.5 * self.a["perf_score"] + 0.5 * self.disc
        self.attr = brinson_from_analysis(self.a, g.scn)
        g.record("pm", self.score, scenario=g.scn.raw["id"], ret=self.a["p_ret"], tsx=self.a["b_ret"], mistakes=len(self.a["mistakes"]),
                 attr=attr_record(self.attr),
                 buyhold=round(self.passive["BUY & HOLD"]["ret"], 4), ew_rebal=round(self.passive["EQUAL WT (REBAL.)"]["ret"], 4),
                 beat=self.passive["YOU"]["ret"] > self.passive["BUY & HOLD"]["ret"], trades=self.passive["YOU"]["trades"])
        a = self.a
        lines = ["PORTFOLIO MANAGER REPORT - {}".format(g.name), "Scenario: {} ({})".format(g.scn.raw["reveal_title"], g.scn.raw["reveal_date"]),
                 "Initial weights: " + ", ".join("{} {:.0f}%".format(c, w_ * 100) for c, w_ in g.weights0.items()), "Trades:"]
        lines += ["  Q{} {} {} at {}".format(d["t"], d["action"], d["code"], fmt_price(d["price"])) for d in g.decisions if d["action"] != "HOLD"]
        lines += ["Return {:+.1f}% vs TSX {:+.1f}% | Vol {:.1f}% | Sharpe {:.2f} | MaxDD {:.1f}%".format(
            a["p_ret"] * 100, a["b_ret"] * 100, a["p_vol"] * 100, a["p_sharpe"], a["p_mdd"] * 100),
            "Allocation {:+.2f}%  Selection {:+.2f}%  Costs {:+.2f}%".format(a["alloc"] * 100, a["sel"] * 100, a["other"] * 100), "Coach:"]
        lines += ["  [{}] {}".format(k, m) for k, m in a["mistakes"]] + ["  [GOOD] " + p for p in a["praise"]]
        lines += ["  [IPS] " + b for b in g.soft_breaches] + ["Score {:.0f}/100".format(self.score)] + attr_lines(self.attr)
        self.path = g.save_report("portfolio", lines)

    def p_coach(self, s):
        a = self.a
        fr = frame(s, (24, 100, 640, 470), color=PINK, title="BEHAVIOURAL CHECK-UP", title_color=PINK)
        y = fr.y + 20
        for k, m in a["mistakes"][:7]:
            text(s, k, fr.x + 16, y, 12, RED, shadow=False)
            y = text_wrap(s, m, fr.x + 16, y + 16, fr.w - 32, 12, WHITE, max_lines=2) + 6
            if y > fr.bottom - 140:
                break
        y = max(y + 6, fr.bottom - 130)
        pgr = "-" if a["pgr"] is None else "{:.0f}%".format(a["pgr"] * 100)
        plr = "-" if a["plr"] is None else "{:.0f}%".format(a["plr"] * 100)
        text(s, "GAINS REALISED {}   |   LOSSES REALISED {}".format(pgr, plr), fr.x + 16, y, 12, CYAN, shadow=False)
        text(s, "(Gains > losses realised = disposition effect: selling winners too soon, riding losers)", fr.x + 16, y + 18, 11, GREY, shadow=False)
        for i, p in enumerate(a["praise"][:3]):
            text(s, "+ " + p, fr.x + 16, y + 42 + i * 18, 12, GREEN, shadow=False)
        fr2 = frame(s, (680, 100, 320, 470), color=PINK, title="FINAL GRADE", title_color=PINK)
        gr, title = grade_for(self.score)
        text_outline(s, gr, fr2.centerx, fr2.y + 24, 64, YELLOW, px=4)
        text(s, title, fr2.centerx, fr2.y + 110, 14, PINK, "center")
        text(s, "SCORE {:.0f}/100".format(self.score), fr2.centerx, fr2.y + 134, 16, WHITE, "center")
        for i, (lbl, v) in enumerate([("Performance (50%)", a["perf_score"]), ("Discipline (50%)", self.disc)]):
            y = fr2.y + 176 + i * 40
            text(s, lbl, fr2.x + 16, y, 12, CYAN, shadow=False)
            bar(s, (fr2.x + 16, y + 16, 220, 10), v / 100, PINK)
            text(s, "{:.0f}".format(v), fr2.right - 16, y + 10, 13, WHITE, "right", False)
        s.blit(sprite(self.g.avatar, 5), (fr2.centerx - 50, fr2.bottom - 110 - int(abs(math.sin(self.t * 5)) * 10)))
        text(s, "Report saved: " + (os.path.basename(self.path) if self.path else "-"), 24, 578, 11, GREEN, shadow=False)
        self.end_buttons(s, 600, "pm")

    PAGES = [("THE REVEAL", ResultsBase.p_reveal), ("SCOREBOARD", ResultsBase.p_score),
             ("ATTRIBUTION", ResultsBase.p_attr), ("VS BUY & HOLD", lambda self, s: pm_p_passive(self, s)), ("COACH'S CORNER", p_coach)]


# ================================================================== MULTIPLE MATCH
MULTIPLES = [
    ("P/E", "Price / Earnings per share", "Dollars paid for $1 of annual profit.", "Profitable, stable firms: staples, mature industrials."),
    ("PEG", "P/E / Earnings growth (%)", "P/E adjusted for growth. 1.0 = P/E equals growth rate.", "Profitable companies growing fast."),
    ("P/B", "Price / Book value per share", "Price vs accounting equity (assets - liabilities).", "Banks & insurers: assets are mostly financial."),
    ("EV/EBITDA", "Enterprise value / EBITDA", "Whole-firm value (incl. debt) vs operating cash profit.", "Capital-heavy, indebted firms: telecoms, pipelines, rail."),
    ("EV/Sales", "Enterprise value / Revenue", "Value per $1 of sales - works before profits exist.", "Fast-growing, not-yet-profitable tech."),
    ("P/FFO", "Price / Funds From Operations", "Real-estate P/E: adds back depreciation.", "REITs."),
    ("P/NAV", "Price / Net Asset Value", "Price vs discounted value of mines or reserves.", "Miners, explorers, oil & gas producers."),
    ("Div. yield", "Annual dividend / Price", "Cash income per $1 invested.", "Income stocks: utilities, telecoms (cross-check)."),
]
MULT_NAMES = [m[0] for m in MULTIPLES]

# (company, description, best multiple, multiples NOT to use as wrong answers because they're also reasonable, explanation)
MULT_MATCH = [
    ("MapleCloud Software", "Subscription software. Revenue growing 45% a year, still losing money.", "EV/Sales", [],
     "No profits means P/E is meaningless. EV/Sales lets you compare it with other high-growth software firms - adjusting for growth and expected margins."),
    ("Prairie Lakes Bank", "Regional Canadian bank. Assets are mostly loans and securities.", "P/B", ["P/E", "Div. yield"],
     "A bank's balance sheet is mostly financial assets carried near market value, so book value is a solid anchor. P/E is a common cross-check."),
    ("Granite Towers REIT", "Owns apartment buildings. Accounting depreciation makes net income look tiny.", "P/FFO", ["Div. yield", "P/NAV"],
     "FFO adds back depreciation that doesn't reflect real property values. P/FFO (or P/AFFO) is the REIT version of P/E."),
    ("Aurora Gold Explorers", "One mine under construction, no revenue yet, a large gold resource.", "P/NAV", [],
     "With no earnings or cash flow, a miner is worth the discounted value of its deposits. Explorers often trade at deep discounts to NAV."),
    ("Coastal Telecom", "Stable wireless carrier. Heavy depreciation, net debt 3.5x EBITDA.", "EV/EBITDA", ["Div. yield"],
     "EV includes the large debt and EBITDA strips out heavy depreciation, so telecoms with different leverage can be compared fairly."),
    ("Harvest Foods", "Mature grocery chain. Earnings grow a steady 4% a year.", "P/E", ["PEG", "EV/EBITDA"],
     "Steady, positive earnings make P/E simple and meaningful. Compare it with peers and the company's own history."),
    ("QuickBite Restaurants", "Profitable chain growing earnings 25% a year. Its P/E looks high.", "PEG", ["P/E"],
     "A high P/E can be fine if growth is high. PEG divides P/E by growth: a P/E of 30 with 25% growth is a PEG of 1.2."),
    ("Riverbend Power", "Regulated electric utility. Investors own it mainly for income.", "Div. yield", ["P/E", "EV/EBITDA"],
     "Income investors compare a utility's dividend yield with bond yields and peers. P/E and EV/EBITDA are also used as cross-checks."),
    ("Steelway Rail", "Freight railway. Capital-intensive; peers carry very different debt levels.", "EV/EBITDA", ["P/E"],
     "EV/EBITDA neutralizes different capital structures and depreciation, making railways easier to compare."),
    ("Lakeshore Life", "Life insurer with a large bond portfolio.", "P/B", ["P/E", "Div. yield"],
     "Insurers' value lies in their investment portfolios and capital, so price-to-book is a standard anchor."),
    ("Bluewater Pipelines", "Toll-based pipeline. Big depreciation, lots of debt.", "EV/EBITDA", ["Div. yield"],
     "Pipelines are capital-heavy and leveraged; EV/EBITDA captures the debt and ignores depreciation choices."),
    ("Cobalt AI", "Pre-profit AI software. Revenue up 80% this year.", "EV/Sales", [],
     "There are no earnings to divide by, so value is compared with revenue - with growth and future margins in mind."),
    ("Summit Oil Sands", "Producer whose value lies in 30+ years of reserves.", "P/NAV", ["EV/EBITDA"],
     "Long-life reserves are valued by discounting future production - P/NAV. EV/EBITDA is a common cross-check for producers."),
    ("Maple Mall REIT", "Owns grocery-anchored shopping centres.", "P/FFO", ["Div. yield", "P/NAV"],
     "As with all REITs, FFO is a better earnings measure than net income."),
    ("Evergreen Household", "Stable consumer brands with consistent profits.", "P/E", ["PEG", "EV/EBITDA"],
     "Predictable earnings make P/E the natural first multiple for consumer staples."),
    ("Brightway Pharma Distribution", "Profitable, earnings growing 20% a year.", "PEG", ["P/E"],
     "When growth is a big part of the story, PEG helps compare companies growing at different speeds."),
]

MULT_MEANING = [
    ("A P/E of 20 means...", ["Investors pay $20 for each $1 of annual earnings", "The stock is expected to rise 20% next year", "The company's earnings grew 20% last year", "The company has 20 times more debt than equity"],
     "P/E = price / earnings per share. Its inverse, 1/20 = 5%, is the 'earnings yield'."),
    ("Enterprise value (EV) equals...", ["Market cap + debt - cash", "Market cap + cash - debt", "Total assets - total debt", "Revenue x the sector multiple"],
     "EV is the price to buy the whole business: you take on its debt but get its cash."),
    ("Why compare EV/EBITDA rather than P/E for two firms with very different debt?",
     ["EV includes debt and EBITDA is pre-interest, so leverage doesn't distort it", "P/E ignores revenue, so it can't compare firms of different sizes at all",
      "EBITDA includes taxes, which makes it more accurate than net income", "EV/EBITDA is always lower than P/E, so companies look cheaper"],
     "P/E is affected by interest costs and leverage; EV/EBITDA puts companies on an equal footing."),
    ("A PEG ratio of 1.0 means...", ["The P/E equals the expected earnings growth rate", "The stock price equals exactly one dollar a share", "The company's earnings are expected to stay flat", "The share price equals the book value per share"],
     "PEG below 1 is often seen as cheap for the growth; above 2 as expensive."),
    ("A bank trading below 1.0x book value suggests...", ["The market doubts its asset quality or its ability to earn returns", "The bank is guaranteed to rise back to book value within a year",
                                                         "The bank has no debt and holds only cash on its balance sheet", "The bank has stopped paying any dividends to its shareholders"],
     "Banks earning high ROE trade well above book; troubled banks trade below it."),
    ("Why is P/E useless for a company losing money?", ["Earnings are negative, so the ratio has no meaning", "Losses are tax-free, which distorts the share price", "P/E only works for banks and insurance companies", "The share price of a loss-making firm is always zero"],
     "That's why analysts use EV/Sales or P/NAV for companies without profits."),
    ("FFO adds back depreciation because...", ["Real estate often holds or gains value, unlike accounting assumes", "Depreciation is not allowed under the tax rules that apply to REITs",
                                               "Adding back depreciation increases the taxes REITs must pay", "Buildings never need repairs, so depreciation is meaningless"],
     "AFFO goes a step further and subtracts recurring maintenance capex."),
    ("A dividend yield of 9% when peers yield 4% could signal...", ["The market doubts the dividend is sustainable", "The stock has become completely risk-free", "Earnings are expected to double next year", "The dividend is about to be increased"],
     "A very high yield often means the price has fallen because investors expect a cut - a 'yield trap'."),
    ("A cyclical company at the peak of its cycle often shows...", ["A low P/E because its earnings are temporarily high", "A very high P/E because its earnings are depressed", "A negative enterprise value because of excess cash", "No dividend because all profits are reinvested"],
     "Buying cyclicals on low P/Es at the top is a classic trap - earnings may soon fall."),
    ("'Forward' P/E uses...", ["Expected earnings for the next 12 months", "Reported earnings for the past 12 months", "Book value per share at the latest year-end", "Revenue per share over the next 12 months"],
     "'Trailing' P/E uses the past 12 months. Forward P/E depends on forecasts that can be wrong."),
    ("EV/Sales comparisons work best among companies with...", ["Similar profit margins", "Different industries", "No revenue at all", "Very high dividends"],
     "A dollar of sales is worth more at a 40% margin than at a 5% margin."),
    ("A miner trading at 0.7x P/NAV means...", ["It's priced at 70% of the estimated value of its mines", "It has borrowed 70% of its value through debt", "It has already mined 70% of its ore reserves", "It pays a dividend yield of 7% to shareholders"],
     "Discounts can reflect jurisdiction risk, execution risk, or a bargain."),
    ("Earnings yield is...", ["Earnings / price - the inverse of P/E", "Dividends / earnings - the payout ratio", "Price / sales - the revenue multiple", "Book value / price - the inverse of P/B"],
     "Earnings yield lets you compare stocks with bond yields."),
]

MULT_MATCH += [
    ("Laurentian Hydro", "Regulated electric utility. Stable earnings, pays out 70% of profit as dividends.", "P/E", ["Div. yield", "EV/EBITDA"],
     "Steady regulated profits make P/E reliable; dividend yield and EV/EBITDA are useful cross-checks for a capital-heavy utility."),
    ("Northern Rail Freight", "Railway with billions of debt and huge depreciation on track and locomotives.", "EV/EBITDA", ["P/E"],
     "Heavy debt and depreciation distort P/E between railways. EV/EBITDA compares the whole business before financing and depreciation choices."),
    ("Granite Storage REIT", "Owns self-storage buildings; large depreciation charges hide its cash earnings.", "P/FFO", ["Div. yield"],
     "Depreciation on property understates REIT earnings. Funds From Operations adds it back - the REIT version of earnings."),
    ("Yukon Copper Explorer", "Owns a large copper deposit; production starts in four years; no revenue yet.", "P/NAV", [],
     "No revenue or earnings: value comes from the discounted future cash flows of the deposit - its net asset value."),
    ("Atlantic Life Insurance", "Life insurer whose assets are mostly bonds backing policy liabilities.", "P/B", ["P/E"],
     "Like a bank, an insurer's balance sheet is mostly financial assets marked close to market value, so book value is meaningful."),
    ("Rocky Pipeline Partners", "Long-term contracted pipeline with high debt; distributes most of its cash.", "EV/EBITDA", ["Div. yield"],
     "Contracted cash flows and heavy leverage make EV/EBITDA the standard yardstick; payout yield is a cross-check."),
    ("SwiftCart Marketplace", "E-commerce marketplace growing 60% a year; small operating losses as it expands.", "EV/Sales", [],
     "Losses make P/E and PEG meaningless; EV/Sales compares growth companies before profits arrive."),
    ("Maple Grocers", "Mature grocery chain; steady 3% growth and consistent profits.", "P/E", ["EV/EBITDA", "Div. yield"],
     "Stable, profitable and lightly cyclical: P/E is the natural first multiple."),
    ("Boreal Biotech Tools", "Profitable lab-equipment maker growing earnings 25% a year.", "PEG", ["P/E"],
     "A high P/E may be justified by fast growth. PEG divides the P/E by the growth rate so fast and slow growers can be compared."),
    ("Prairie Oil Producer", "Conventional oil producer valued on its proved and probable reserves.", "P/NAV", ["EV/EBITDA"],
     "Producers are valued on the net present value of their reserves; EV/EBITDA (or EV/DACF) is a common cross-check."),
    ("Telecom Atlantique", "Wireless and fibre carrier with large network debt.", "EV/EBITDA", ["Div. yield"],
     "Capital-intensive and leveraged - compare carriers on EV/EBITDA, with dividend yield as an income check."),
    ("Harbour Office REIT", "Downtown office towers; investors debate the buildings' true market value.", "P/NAV", ["P/FFO", "Div. yield"],
     "When property values are in question, price vs net asset value (appraised property value minus debt) is the key debate."),
    ("QuickFix Auto Parts", "Cyclical parts maker; earnings swing from big profits to small losses with the economy.", "EV/Sales", ["EV/EBITDA"],
     "At a cyclical trough P/E explodes or turns negative. Sales are steadier, so EV/Sales (or mid-cycle EV/EBITDA) gives a better read."),
    ("Prairie Dividend Bank", "Big Canadian bank paying a 4.5% dividend; income investors own it.", "P/B", ["P/E", "Div. yield"],
     "Banks are valued on P/B (and P/E); the dividend yield matters to income investors but P/B anchors the valuation."),
]
MULT_MEANING += [
    ("A stock trades at 0.8x book value. This means...", ["Its market value is below the accounting value of its equity", "It earns 80 cents per $1 of sales",
                                                          "It pays out 80% of its earnings", "Its debt is 80% of its assets"],
     "P/B below 1 means the market values the equity below book - either a bargain or a sign the assets are worth less than stated."),
    ("A PEG ratio of 2.0 suggests...", ["The P/E is high relative to the growth rate", "Earnings will double next year", "The stock pays a 2% dividend",
                                        "The company has two business segments"],
     "PEG = P/E / growth. Around 1.0 is often called fair; 2.0 means you pay a lot for each point of growth."),
    ("Why does EBITDA come before interest?", ["So the multiple isn't distorted by how the firm is financed", "Because interest is not a real cost",
                                                "Because banks don't pay interest", "To make the company look more profitable to the CRA"],
     "EBITDA is profit available to ALL capital providers - debt and equity - so it pairs with enterprise value, which includes debt."),
    ("A falling dividend yield with a stable dividend means...", ["The share price has risen", "The company cut its payout", "Interest rates fell",
                                                                 "Earnings fell"],
     "Yield = dividend / price. If the dividend is unchanged and the yield falls, the price must have gone up."),
    ("Which multiple is most distorted by different tax rates and debt levels?", ["P/E", "EV/Sales", "EV/EBITDA", "P/NAV"],
     "P/E uses net income - after interest and taxes - so leverage and tax differences flow straight into it."),
    ("Funds From Operations (FFO) adds back...", ["Depreciation of real estate", "All capital spending", "Dividends paid", "Interest expense"],
     "Buildings often hold or gain value, so FFO adds back accounting depreciation to show the REIT's recurring cash earnings."),
    ("An earnings yield of 8% corresponds to a P/E of...", ["12.5", "8", "0.08", "92"],
     "Earnings yield = 1 / P/E, so P/E = 1 / 0.08 = 12.5. Comparing it with bond yields is a quick valuation check."),
    ("Trailing vs forward P/E: the forward P/E uses...", ["Next year's expected earnings", "Last year's reported earnings", "The average of ten years",
                                                         "Earnings before taxes"],
     "Forward P/E divides today's price by analysts' estimates of next year's earnings; trailing uses the last 12 months reported."),
]


def build_mult_rounds(rng):
    rounds = []
    for name, desc, best, ok, expl in rng.sample(MULT_MATCH, 10):
        wrong = [m for m in MULT_NAMES if m != best and m not in ok]
        opts = [best] + rng.sample(wrong, 3)
        rng.shuffle(opts)
        rounds.append(dict(kind="match", title=name, body=desc, q="Which multiple suits this company BEST?",
                           opts=opts, ans=opts.index(best), expl=expl))
    for q, opts, expl in rng.sample(MULT_MEANING, 5):
        o = list(opts)
        rng.shuffle(o)
        rounds.append(dict(kind="meaning", title="WHAT DOES IT MEAN?", body="", q=q, opts=o, ans=o.index(opts[0]), expl=expl))
    rng.shuffle(rounds)
    return rounds


MX_TRACK = ["GUIDE", "MATCH", "SCORE"]


class MXGuideState(State):
    track, stage = MX_TRACK, "GUIDE"

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "MULTIPLE MATCH")
        self.home_btn(s)
        text_outline(s, "THE VALUATION MULTIPLES GUIDE", W // 2, 64, 24, YELLOW, px=2)
        text(s, "A multiple compares a company's price to something it earns or owns. Different businesses need different yardsticks.",
             W // 2, 98, 13, PINK, "center", False)
        cw, ch = 238, 236
        for i, (nm, formula, meaning, best) in enumerate(MULTIPLES):
            x, y = 24 + (i % 4) * (cw + 10), 124 + (i // 4) * (ch + 12)
            frame(s, (x, y, cw, ch), color=BLUE)
            text(s, nm, x + 14, y + 12, 22, PINK)
            text_wrap(s, formula, x + 14, y + 44, cw - 28, 13, CYAN, line_h=17)
            yy = text_wrap(s, meaning, x + 14, y + 84, cw - 28, 14, WHITE, line_h=18)
            text(s, "BEST FOR:", x + 14, yy + 8, 12, GOLD, shadow=False)
            text_wrap(s, best, x + 14, yy + 26, cw - 28, 14, WHITE, line_h=18)
        br = (W // 2 - 140, 630, 280, 50)
        button(s, br, "START 15 ROUNDS >", self.hot(br), size=16)
        self.add_btn(br, lambda: self.g.goto(MXState(self.g, build_mult_rounds(self.g.rng))))


class MXState(State):
    track, stage = MX_TRACK, "MATCH"

    def __init__(self, g, rounds):
        super().__init__(g)
        self.rounds = rounds
        self.i, self.chosen, self.right = 0, None, 0
        self.log = []

    def answer(self, k):
        if self.chosen is not None:
            return
        self.chosen = k
        r = self.rounds[self.i]
        ok = k == r["ans"]
        self.right += ok
        self.log.append((r, k))
        self.g.sfx.play("good" if ok else "bad")

    def next(self):
        if self.chosen is None:
            return
        self.i += 1
        self.chosen = None
        if self.i >= len(self.rounds):
            self.g.record("mx", 100 * self.right / len(self.rounds))
            self.g.goto(MXEndState(self.g, self.right, len(self.rounds), self.log))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN:
            if pygame.K_1 <= e.key <= pygame.K_4:
                self.answer(e.key - pygame.K_1)
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.next()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "MULTIPLE MATCH")
        self.home_btn(s)
        if self.i >= len(self.rounds):
            return
        r = self.rounds[self.i]
        text(s, "ROUND {}/{}".format(self.i + 1, len(self.rounds)), W // 2, 66, 15, PINK, "center")
        text(s, "SCORE {}".format(self.right), 24, 66, 15, PINK)
        fr = frame(s, (70, 96, W - 140, 108), color=BLUE)
        text(s, r["title"], fr.x + 24, fr.y + 14, 20, PINK if r["kind"] == "match" else CYAN)
        if r["body"]:
            text_wrap(s, r["body"], fr.x + 24, fr.y + 44, fr.w - 130, 16, WHITE)
        text(s, r["q"], fr.x + 24, fr.y + (78 if r["body"] else 50), 16, YELLOW)
        s.blit(sprite(self.g.avatar, 3), (fr.right - 74, fr.y + 22 + int(math.sin(self.t * 5) * 3)))
        for k, opt in enumerate(r["opts"]):
            rr = pygame.Rect(70, 220 + k * 56, W - 140, 46)
            col, fill = BLUE, PANEL
            if self.chosen is not None:
                if k == r["ans"]:
                    col, fill = GREEN, (20, 60, 40)
                elif k == self.chosen:
                    col, fill = RED, (70, 16, 30)
            elif rr.collidepoint(self.mouse):
                col = PINK
            frame(s, rr, color=col, fill=fill)
            text(s, str(k + 1), rr.x + 24, rr.y + 11, 20, PINK)
            text(s, opt, rr.x + 60, rr.y + 13, 16, WHITE)
            self.add_btn(rr, lambda k=k: self.answer(k), sound=None)
        if self.chosen is not None:
            ok = self.chosen == r["ans"]
            fr2 = frame(s, (70, 452, W - 140, 166), color=GREEN if ok else RED, fill=BLACK, title="EXPLANATION")
            text(s, "CORRECT!" if ok else "NOT QUITE.", fr2.x + 20, fr2.y + 16, 18, GREEN if ok else RED)
            text(s, "Answer: " + r["opts"][r["ans"]], fr2.x + 180, fr2.y + 18, 15, GREEN, shadow=False)
            text_wrap(s, r["expl"], fr2.x + 20, fr2.y + 50, fr2.w - 40, 15, WHITE)
            if r["kind"] == "match":
                m = [x for x in MULTIPLES if x[0] == r["opts"][r["ans"]]][0]
                text(s, "{} = {}".format(m[0], m[1]), fr2.x + 20, fr2.bottom - 30, 13, CYAN, shadow=False)
            br = (W // 2 - 100, 634, 200, 46)
            button(s, br, "NEXT >" if self.i < len(self.rounds) - 1 else "FINISH >", self.hot(br), size=16)
            self.add_btn(br, self.next)
        else:
            text(s, "Press 1-4 or click an answer", W // 2, 470, 15, GREY, "center")


class MXEndState(State):
    track, stage = MX_TRACK, "SCORE"

    def __init__(self, g, right, n, log):
        super().__init__(g)
        self.right, self.n, self.log = right, n, log

    def enter(self):
        self.g.sfx.play("fanfare")

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "MULTIPLE MATCH")
        pct = 100 * self.right / self.n
        text_outline(s, "{} / {}  ({:.0f}%)".format(self.right, self.n, pct), W // 2, 70, 36, YELLOW, px=3)
        text(s, "Valuation pro!" if pct >= 80 else "Review the guide and try again!", W // 2, 120, 16, PINK, "center")
        fr = frame(s, (40, 156, W - 80, 460), color=BLUE, title="REVIEW")
        y = fr.y + 18
        for r, k in self.log:
            ok = k == r["ans"]
            label = r["title"] + ": " if r["kind"] == "match" else ""
            text(s, ("OK  " if ok else "X   ") + fit(label + r["q"] if r["kind"] == "meaning" else label + r["body"], 13, fr.w - 60),
                 fr.x + 16, y, 13, GREEN if ok else RED, shadow=False)
            text(s, "-> " + r["opts"][r["ans"]], fr.x + 50, y + 17, 13, WHITE, shadow=False)
            y += 36
        b1 = (W // 2 - 160, 630, 320, 50)
        button(s, b1, "EMPIRICAL ANALYSIS >", self.hot(b1), size=15)
        self.add_btn(b1, lambda: self.g.goto(AnalysisState(self.g, "mx", "MULTIPLE MATCH", *mult_analysis(self.g, self.log))))


# ================================================================== RED FLAG DETECTIVE
RF_FLAGS = {
    "ar": dict(title="Receivables growing much faster than revenue",
               targets=["Accounts receivable"], neutral=["Revenue", "Operating cash flow", "Free cash flow", "Total assets"],
               why="Sales may be booked before cash is collected - channel stuffing or aggressive revenue recognition.",
               case="Valeant (2015): sales ran through Philidor, a specialty pharmacy it secretly controlled. Valeant later restated revenue it had booked on sales to Philidor, and its shares collapsed."),
    "ocf": dict(title="Net income rising while operating cash flow falls",
                targets=["Operating cash flow", "Net income"], neutral=["Free cash flow", "EPS ($)", "Pretax income"],
                why="Profits that never turn into cash can mean aggressive accounting estimates - or earnings that aren't real.",
                case="Sino-Forest (2011): the TSX-listed timber company reported years of profits but kept raising new money. Short seller Muddy Waters alleged its assets were overstated, and the company collapsed into bankruptcy."),
    "inv": dict(title="Inventory building up faster than sales",
                targets=["Inventory"], neutral=["Revenue", "Cost of goods sold", "Operating cash flow", "Free cash flow", "Total assets"],
                why="Unsold goods are piling up - demand may be weakening, and write-downs could follow.",
                case="BlackBerry (RIM) took large write-downs on unsold PlayBook tablets (2011) and Z10 smartphones (2013) after inventory built up faster than demand."),
    "capex": dict(title="Operating expenses drop while capex jumps",
                  targets=["Operating expenses (SG&A)", "Capital expenditures"], neutral=["Operating income", "Net income", "EPS ($)", "PP&E (net)", "Free cash flow", "Pretax income", "Income tax"],
                  why="Normal running costs may be getting capitalized as assets, which flatters profit.",
                  case="Livent (1998): the Toronto theatre producer shifted costs onto its balance sheet to inflate profits. Its founders were later convicted of fraud."),
    "payout": dict(title="Dividend payout ratio over 100%",
                   targets=["Dividends paid"], neutral=["Net income", "Free cash flow"],
                   why="Paying out more than it earns isn't sustainable - debt or asset sales may be funding the dividend.",
                   case="Several high-yield Canadian oil producers paid out more than they earned before the 2014-15 oil crash forced deep dividend cuts."),
    "gain": dict(title="One-time gain inflating EPS",
                 targets=["Gain on sale of assets"], neutral=["Net income", "EPS ($)", "Pretax income", "Income tax", "Operating cash flow"],
                 why="Earnings jumped because of a non-recurring item, not the core business - strip it out to see true earnings power.",
                 case="Nortel (2004): restated results after releases of accounting reserves - not real operating performance - had helped it report a profit and trigger executive bonuses."),
    "debt": dict(title="Large debt coming due with little cash on hand",
                 targets=["Current portion of debt", "Cash"], neutral=["Long-term debt", "Total liabilities", "Total assets"],
                 why="If it can't refinance, the company faces a cash crunch - even if it's profitable.",
                 case="Nortel filed for creditor protection in January 2009 as frozen credit markets and shrinking cash left it unable to manage its debt."),
}
RF_NAMES = ["Northwind Gadgets Inc.", "Maplecrest Foods Ltd.", "Borealis Devices Corp.", "Lakeview Apparel Inc.",
            "Cedarline Tools Ltd.", "Aurora Home Goods Inc.", "Glacier Bay Electronics Ltd.", "Fernwood Outdoor Co."]
RF_LINES = [
    ("INCOME STATEMENT", ["Revenue", "Cost of goods sold", "Gross profit", "Operating expenses (SG&A)", "Depreciation & amortization",
                          "Operating income", "Gain on sale of assets", "Interest expense", "Pretax income", "Income tax", "Net income", "EPS ($)"]),
    ("BALANCE SHEET", ["Cash", "Accounts receivable", "Inventory", "PP&E (net)", "Total assets", "Accounts payable",
                       "Current portion of debt", "Long-term debt", "Total liabilities", "Shareholders' equity"]),
    ("CASH FLOW STATEMENT", ["Operating cash flow", "Capital expenditures", "Free cash flow", "Dividends paid"]),
]
RF_TIME = 120


def make_statements(rng):
    """Healthy 3-year template, then inject 2-3 warning signs into year 3."""
    flags = rng.sample(sorted(RF_FLAGS), rng.choice([2, 3]))
    u = rng.uniform
    rev1 = u(400, 900)
    g = [u(0.06, 0.09), u(0.06, 0.09)]
    if "inv" in flags:
        g[1] = u(0.01, 0.03)
    rev = [rev1, rev1 * (1 + g[0]), rev1 * (1 + g[0]) * (1 + g[1])]
    cogs_pct = [u(0.595, 0.605) for _ in range(3)]
    if "ocf" in flags:
        cogs_pct[2] -= 0.025
    cogs = [rev[i] * cogs_pct[i] for i in range(3)]
    opex = [rev[i] * u(0.215, 0.225) for i in range(3)]
    if "capex" in flags:
        opex[2] = opex[1] * u(0.78, 0.85)
    da = [rev[i] * 0.04 for i in range(3)]
    ar = [rev[i] * u(0.125, 0.135) for i in range(3)]
    if "ar" in flags:
        ar[2] = ar[1] * u(1.45, 1.65)
    inv = [cogs[i] * u(0.17, 0.19) for i in range(3)]
    if "inv" in flags:
        inv[2] = inv[1] * u(1.45, 1.6)
    capex = [rev[i] * u(0.048, 0.052) for i in range(3)]
    ppe = [rev[i] * u(0.44, 0.46) for i in range(3)]
    if "capex" in flags:
        capex[2] = capex[1] * u(2.1, 2.5)
        ppe[2] += capex[2] - capex[1]
    cash = [rev[i] * u(0.07, 0.09) for i in range(3)]
    cur = [rev[i] * u(0.025, 0.035) for i in range(3)]
    ltd = [rev[i] * u(0.29, 0.31) for i in range(3)]
    if "debt" in flags:
        cur[2] = rev[2] * u(0.22, 0.28)
        ltd[2] = ltd[1] * u(0.25, 0.35)
        cash[2] = rev[2] * u(0.015, 0.025)
    ap = [cogs[i] * u(0.105, 0.115) for i in range(3)]
    interest = [(cur[i] + ltd[i]) * 0.05 for i in range(3)]
    gp = [rev[i] - cogs[i] for i in range(3)]
    opinc = [gp[i] - opex[i] - da[i] for i in range(3)]
    gain = [u(0, 1.5) for _ in range(3)]
    if "gain" in flags:
        gain[2] = (opinc[2] - interest[2]) * u(0.4, 0.55)
    pretax = [opinc[i] + gain[i] - interest[i] for i in range(3)]
    tax = [p * 0.25 for p in pretax]
    ni = [pretax[i] - tax[i] for i in range(3)]
    eps = [n / 100 for n in ni]
    ocf = [ni[0] - gain[0] + da[0] - rev[0] * 0.02]
    for i in (1, 2):
        ocf.append(ni[i] - gain[i] + da[i] - (ar[i] - ar[i - 1]) - (inv[i] - inv[i - 1]) + (ap[i] - ap[i - 1]))
    if "ocf" in flags:
        ocf[2] = ocf[1] * u(0.45, 0.6)
    fcf = [ocf[i] - capex[i] for i in range(3)]
    div = [ni[i] * u(0.35, 0.45) for i in range(3)]
    if "payout" in flags:
        div[1] = ni[1] * u(0.85, 0.95)
        div[2] = ni[2] * u(1.25, 1.5)
    ta = [cash[i] + ar[i] + inv[i] + ppe[i] for i in range(3)]
    tl = [ap[i] + cur[i] + ltd[i] for i in range(3)]
    eq = [ta[i] - tl[i] for i in range(3)]
    vals = {"Revenue": rev, "Cost of goods sold": cogs, "Gross profit": gp, "Operating expenses (SG&A)": opex,
            "Depreciation & amortization": da, "Operating income": opinc, "Gain on sale of assets": gain,
            "Interest expense": interest, "Pretax income": pretax, "Income tax": tax, "Net income": ni, "EPS ($)": eps,
            "Cash": cash, "Accounts receivable": ar, "Inventory": inv, "PP&E (net)": ppe, "Total assets": ta,
            "Accounts payable": ap, "Current portion of debt": cur, "Long-term debt": ltd, "Total liabilities": tl,
            "Shareholders' equity": eq, "Operating cash flow": ocf, "Capital expenditures": capex, "Free cash flow": fcf,
            "Dividends paid": div}
    return dict(name=rng.choice(RF_NAMES), flags=flags, vals=vals)


RF_TRACK = ["BRIEFING", "INVESTIGATE", "EXPLAIN", "REVEAL"]


class RFIntroState(State):
    track, stage = RF_TRACK, "BRIEFING"

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "RED FLAG DETECTIVE")
        self.home_btn(s)
        text_outline(s, "RED FLAG DETECTIVE", W // 2, 64, 30, YELLOW, px=3)
        fr = frame(s, (60, 116, W - 120, 176), color=BLUE, title="YOUR MISSION")
        text_wrap(s, "You'll get 3 years of simplified financial statements for a made-up company. 2-3 warning signs are hidden in them. "
                     "Click the line items you think are suspicious before the {}-second timer runs out, then explain each warning sign you found.".format(RF_TIME),
                  fr.x + 20, fr.y + 22, fr.w - 40, 16, WHITE, line_h=24)
        text(s, "SCORING:  +100 per warning sign found   |   -40 per healthy line flagged   |   +50 per correct explanation",
             fr.x + 20, fr.bottom - 36, 13, PINK, shadow=False)
        fr2 = frame(s, (60, 312, W - 120, 300), color=PINK, title="WHAT A DETECTIVE LOOKS FOR", title_color=PINK)
        tips = ["Compare growth rates: does one line grow much faster or slower than the lines it should move with?",
                "Profits vs cash: does net income turn into operating cash flow?",
                "Look for sudden one-year changes in costs, capex or one-off items.",
                "Check whether dividends are covered by earnings and cash.",
                "Check whether there's enough cash to repay debt coming due."]
        y = fr2.y + 24
        for tp in tips:
            heart(s, fr2.x + 18, y + 4, 2)
            y = text_wrap(s, tp, fr2.x + 44, y, fr2.w - 70, 16, WHITE, line_h=22) + 14
        br = (W // 2 - 140, 630, 280, 50)
        button(s, br, "START THE CLOCK >", self.hot(br), size=16)
        self.add_btn(br, lambda: self.g.goto(RFPlayState(self.g, make_statements(self.g.rng))))


class RFPlayState(State):
    track, stage = RF_TRACK, "INVESTIGATE"

    def __init__(self, g, st):
        super().__init__(g)
        self.st = st
        self.flagged = set()
        self.left = RF_TIME

    def toggle(self, label):
        if label in self.flagged:
            self.flagged.remove(label)
        else:
            self.flagged.add(label)
        self.g.sfx.play("blip")

    def update(self, dt):
        super().update(dt)
        self.left -= dt
        if self.left <= 0:
            self.submit()

    def submit(self):
        self.g.rf_used = min(RF_TIME, RF_TIME - self.left)
        flags = self.st["flags"]
        found = [f for f in flags if any(t in self.flagged for t in RF_FLAGS[f]["targets"])]
        ok_lines = set()
        for f in flags:
            ok_lines |= set(RF_FLAGS[f]["targets"]) | set(RF_FLAGS[f]["neutral"])
        false = sorted(l for l in self.flagged if l not in ok_lines)
        self.g.goto(RFExplainState(self.g, self.st, found, false, set(self.flagged)))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self.submit()

    def fmt(self, label, v):
        return "{:.2f}".format(v) if label == "EPS ($)" else "{:,.1f}".format(v)

    def section(self, s, x, y, w, title, lines):
        vals = self.st["vals"]
        frame(s, (x, y, w, 36 + 22 * len(lines)), color=BLUE, title=title)
        cx = [x + w - 210, x + w - 140, x + w - 70]
        for j, lab in enumerate(["YEAR 1", "YEAR 2", "YEAR 3"]):
            text(s, lab, cx[j] + 56, y + 12, 11, CYAN, "right", False)
        for i, lab in enumerate(lines):
            ry = y + 30 + i * 22
            r = pygame.Rect(x + 8, ry - 2, w - 16, 21)
            on = lab in self.flagged
            total = lab.startswith("Total") or lab in ("Gross profit", "Operating income", "Net income", "Free cash flow", "Shareholders' equity")
            if on:
                pygame.draw.rect(s, (110, 24, 60), r, border_radius=4)
            elif r.collidepoint(self.mouse):
                pygame.draw.rect(s, (60, 24, 84), r, border_radius=4)
            if on:
                draw_pixels(s, ["K.", "KR", "KR", "K.", "K."], {"K": WHITE, "R": RED}, x + 12, ry + 1, 3)
            text(s, lab, x + 28, ry + 2, 13, YELLOW if total else WHITE, shadow=False)
            for j in range(3):
                text(s, self.fmt(lab, vals[lab][j]), cx[j] + 56, ry + 2, 13, WHITE, "right", False)
            self.add_btn(r, lambda lab=lab: self.toggle(lab), sound=None)

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "RED FLAG DETECTIVE")
        text(s, self.st["name"].upper() + "   (C$ millions, except EPS)", 24, 66, 15, PINK)
        secs = max(0, int(self.left))
        col = RED if secs <= 20 and int(self.t * 4) % 2 == 0 else (GOLD if secs <= 20 else WHITE)
        text(s, "TIME {}:{:02d}".format(secs // 60, secs % 60), W - 24, 64, 20, col, "right")
        self.section(s, 24, 98, 488, RF_LINES[0][0], RF_LINES[0][1])
        self.section(s, 24, 410, 488, RF_LINES[2][0], RF_LINES[2][1])
        self.section(s, 524, 98, 476, RF_LINES[1][0], RF_LINES[1][1])
        fr = frame(s, (524, 370, 476, 148), color=PINK, title="CASE FILE", title_color=PINK)
        text(s, "Lines flagged: {}".format(len(self.flagged)), fr.x + 16, fr.y + 18, 16, WHITE)
        text_wrap(s, "Click a line to flag it (click again to unflag). 2-3 warning signs are hidden. "
                     "Flagging healthy lines costs points!", fr.x + 16, fr.y + 46, fr.w - 32, 14, GREY)
        bar(s, (fr.x + 16, fr.bottom - 26, fr.w - 32, 10), self.left / RF_TIME, PINK)
        br = (W - 300, 556, 276, 52)
        button(s, br, "SUBMIT MY FLAGS >", self.hot(br), size=16)
        self.add_btn(br, self.submit)
        s.blit(sprite(self.g.avatar, 3), (560, 548 + int(math.sin(self.t * 4) * 3)))


class RFExplainState(State):
    track, stage = RF_TRACK, "EXPLAIN"

    def __init__(self, g, st, found, false, flagged):
        super().__init__(g)
        self.st, self.found, self.false, self.flagged = st, found, false, flagged
        self.answers = {}
        self.qs = []
        for f in found:
            others = [k for k in RF_FLAGS if k != f]
            opts = [f] + g.rng.sample(others, 3)
            g.rng.shuffle(opts)
            self.qs.append((f, opts))
        self.i = 0
        self.chosen = None

    def enter(self):
        self.g.sfx.play("page")
        if not self.qs:
            self.finish()

    def answer(self, k):
        if self.chosen is not None:
            return
        f, opts = self.qs[self.i]
        self.chosen = k
        self.answers[f] = opts[k] == f
        self.g.sfx.play("good" if self.answers[f] else "bad")

    def next(self):
        if self.chosen is None:
            return
        self.i += 1
        self.chosen = None
        if self.i >= len(self.qs):
            self.finish()

    def finish(self):
        self.g.goto(RFRevealState(self.g, self.st, self.found, self.false, self.answers, self.flagged))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN:
            if pygame.K_1 <= e.key <= pygame.K_4:
                self.answer(e.key - pygame.K_1)
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.next()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "RED FLAG DETECTIVE")
        if self.i >= len(self.qs):
            return
        f, opts = self.qs[self.i]
        text_outline(s, "EXPLAIN YOUR FIND  {}/{}".format(self.i + 1, len(self.qs)), W // 2, 64, 24, YELLOW, px=2)
        mine = [t for t in RF_FLAGS[f]["targets"] if t in self.flagged]
        fr = frame(s, (60, 104, W - 120, 120), color=PINK, title="YOU FLAGGED", title_color=PINK)
        vals = self.st["vals"]
        rel = set(mine) | {n for n in RF_FLAGS[f]["neutral"] if n in ("Revenue", "Net income", "Operating cash flow")}
        y = fr.y + 18
        for lab in list(dict.fromkeys(mine + sorted(rel - set(mine))))[:4]:
            v = vals[lab]
            fmtv = (lambda x: "{:.2f}".format(x)) if lab == "EPS ($)" else (lambda x: "{:,.1f}".format(x))
            text(s, lab, fr.x + 20, y, 14, PINK if lab in mine else WHITE, shadow=False)
            text(s, "   ".join(fmtv(x) for x in v), fr.x + 330, y, 14, WHITE, shadow=False)
            if abs(v[1]) > 1e-9:
                text(s, "Y3 vs Y2: {:+.0f}%".format((v[2] / v[1] - 1) * 100), fr.right - 20, y, 13, GOLD, "right", False)
            y += 24
        text(s, "What does this warning sign most likely mean?", W // 2, 240, 17, WHITE, "center")
        for k, o in enumerate(opts):
            rr = pygame.Rect(60, 274 + k * 66, W - 120, 58)
            col, fill = BLUE, PANEL
            if self.chosen is not None:
                if o == f:
                    col, fill = GREEN, (20, 60, 40)
                elif k == self.chosen:
                    col, fill = RED, (70, 16, 30)
            elif rr.collidepoint(self.mouse):
                col = PINK
            frame(s, rr, color=col, fill=fill)
            text(s, str(k + 1), rr.x + 20, rr.y + 16, 20, PINK)
            text_wrap(s, RF_FLAGS[o]["why"], rr.x + 56, rr.y + 10, rr.w - 80, 15, WHITE, line_h=19, max_lines=2)
            self.add_btn(rr, lambda k=k: self.answer(k), sound=None)
        if self.chosen is not None:
            text(s, ("CORRECT! " if self.answers[f] else "NOT QUITE. ") + "This is: " + RF_FLAGS[f]["title"], W // 2, 548, 15,
                 GREEN if self.answers[f] else RED, "center")
            br = (W // 2 - 100, 590, 200, 48)
            button(s, br, "NEXT >", self.hot(br), size=16)
            self.add_btn(br, self.next)


class RFRevealState(State):
    track, stage = RF_TRACK, "REVEAL"

    def __init__(self, g, st, found, false, answers, flagged):
        super().__init__(g)
        self.st, self.found, self.false, self.answers, self.flagged = st, found, false, answers, flagged
        n = len(st["flags"])
        self.points = 100 * len(found) - 40 * len(false) + 50 * sum(answers.values())
        self.pct = max(0, min(100, 100 * self.points / (150 * n)))
        g.record("rf", self.pct, flags=list(st["flags"]), found=list(found), false=len(false))
        lines = ["RED FLAG DETECTIVE REPORT - {}".format(g.name), "Company: " + st["name"], ""]
        for f in st["flags"]:
            lines += ["[{}] {}".format("FOUND" if f in found else "MISSED", RF_FLAGS[f]["title"]),
                      "   Why it matters: " + RF_FLAGS[f]["why"], "   Real case: " + RF_FLAGS[f]["case"]]
        lines += ["False flags: " + (", ".join(false) or "none"), "Points: {}  ({:.0f}%)".format(self.points, self.pct)]
        g.save_report("redflag", lines)

    def enter(self):
        self.g.sfx.play("fanfare" if self.pct >= 60 else "page")

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "RED FLAG DETECTIVE")
        self.home_btn(s)
        text_outline(s, "CASE CLOSED: {} POINTS ({:.0f}%)".format(self.points, self.pct), W // 2, 62, 24, YELLOW, px=2)
        flags = self.st["flags"]
        hgt = 148 if len(flags) == 3 else 196
        y = 98
        for f in flags:
            d = RF_FLAGS[f]
            got = f in self.found
            fr = frame(s, (24, y, W - 48, hgt - 10), color=GREEN if got else RED)
            status = "FOUND (+100)" if got else "MISSED"
            if got:
                status += "  |  explanation " + ("right (+50)" if self.answers.get(f) else "wrong")
            text(s, d["title"], fr.x + 16, fr.y + 10, 16, PINK)
            text(s, status, fr.right - 16, fr.y + 12, 13, GREEN if got else RED, "right", False)
            text(s, "Where: " + " / ".join(d["targets"]) + " (year 3)", fr.x + 16, fr.y + 34, 13, CYAN, shadow=False)
            yy = text_wrap(s, d["why"], fr.x + 16, fr.y + 54, fr.w - 32, 14, WHITE, line_h=18, max_lines=2)
            text_wrap(s, "REAL CASE: " + d["case"], fr.x + 16, yy + 4, fr.w - 32, 13, GOLD, line_h=17, max_lines=3)
            y += hgt
        text(s, "Healthy lines you flagged (-40 each): " + (", ".join(self.false) or "none - nice!"), 24, y + 4, 13,
             RED if self.false else GREEN, shadow=False)
        b1 = (W // 2 - 160, 640, 320, 48)
        button(s, b1, "EMPIRICAL ANALYSIS >", self.hot(b1), size=15)
        self.add_btn(b1, lambda: self.g.goto(AnalysisState(self.g, "rf", "RED FLAG DETECTIVE", *rf_analysis(
            self.g, self.st["flags"], self.found, self.false, self.answers, len(self.flagged), self.g.rf_used))))


# ================================================================== EMPIRICAL ANALYSIS (every game)
def binom_tail(n, k, p):
    """P(X >= k) for X ~ Binomial(n, p): chance of scoring k+ by pure guessing."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def capm_stats(pf, scn, a):
    rf = math.prod(1 + scn.rf_q(t) for t in range(4)) - 1
    beta = a["beta"]
    alpha = a["p_ret"] - (rf + beta * (a["b_ret"] - rf))
    treynor = (a["p_ret"] - rf) / beta if abs(beta) > 0.05 else None
    return rf, alpha, treynor


def macro_story(scn):
    m0, m4 = scn.macro[0], scn.macro[4]
    st = math.prod
    sr = {s: st(1 + r for r in scn.sector_r[s]) - 1 for s in SECTORS}
    out = ["Oil went US${:.0f} -> US${:.0f}; Energy returned {:+.0f}% and Materials {:+.0f}%.".format(m0["oil"], m4["oil"], sr["Energy"] * 100, sr["Materials"] * 100),
           "The BoC rate went {:.2f}% -> {:.2f}%; rate-sensitive Utilities returned {:+.0f}% and Real Estate {:+.0f}%.".format(
               m0["rate"], m4["rate"], sr["Utilities"] * 100, sr["Real Estate"] * 100),
           "Gold went US${:,.0f} -> US${:,.0f} and copper US${:.2f} -> US${:.2f}: watch how miners followed their metal.".format(
               m0["gold"], m4["gold"], m0["copper"], m4["copper"])]
    return out


def portfolio_analysis(g, a, key):
    pf, scn = g.pf, g.scn
    rf, alpha, treynor = capm_stats(pf, scn, a)
    w0, cash0 = pf.snaps[0]
    V0 = cash0 + sum(w0.values())
    sw = {}
    for c, v in w0.items():
        sw[scn.by_code[c].sector] = sw.get(scn.by_code[c].sector, 0) + v / V0
    hhi = sum(x * x for x in sw.values())
    stats = [("Your return vs TSX", "{:+.1f}% vs {:+.1f}%".format(a["p_ret"] * 100, a["b_ret"] * 100), "Active return {:+.1f} pts".format(a["active"] * 100)),
             ("Beta (market risk)", "{:.2f}".format(a["beta"]), "1.00 = same risk as the TSX"),
             ("Jensen's alpha (CAPM)", "{:+.1f}%".format(alpha * 100), "Return beyond what your beta 'earned'"),
             ("Sharpe: you / TSX", "{:.2f} / {:.2f}".format(a["p_sharpe"], a["b_sharpe"]), "Excess return per unit of total risk"),
             ("Treynor ratio", "-" if treynor is None else "{:+.1f}%".format(treynor * 100), "Excess return per unit of beta"),
             ("Brinson: allocation / selection", "{:+.1f} / {:+.1f} pts".format(a["alloc"] * 100, a["sel"] * 100), "Sector bets vs stock picks"),
             ("Sector concentration (HHI)", "{:.2f}".format(hhi), "{} sectors held; >0.25 = concentrated".format(len(sw)))]
    findings = []
    findings.append("CAPM: after adjusting for the market risk you took (beta {:.2f}), your portfolio {} {:.1f}% of alpha. {}".format(
        a["beta"], "ADDED" if alpha >= 0 else "LOST", abs(alpha) * 100,
        "Positive alpha is evidence of skill - or luck, with only 4 quarters of data." if alpha >= 0 else "Market risk alone doesn't explain the shortfall."))
    src = "sector allocation" if abs(a["alloc"]) >= abs(a["sel"]) else "stock selection"
    findings.append("Brinson attribution: most of your active return came from {} ({:+.1f} pts vs {:+.1f} pts).".format(
        src, (a["alloc"] if src == "sector allocation" else a["sel"]) * 100, (a["sel"] if src == "sector allocation" else a["alloc"]) * 100))
    findings += macro_story(scn)
    actions = []
    if key == "tm":
        hits = a.get("sector_hits", [])
        base = sum(1 for s in SECTORS if a["sect_tot"][s] > a["b_ret"]) / len(SECTORS)
        rate = len(hits) / max(1, len(g.sectors))
        stats.append(("Sector-call hit rate", "{:.0f}%".format(rate * 100), "Random-pick base rate {:.0f}%".format(base * 100)))
        findings.insert(2, "Your sector calls beat the TSX {:.0f}% of the time vs a {:.0f}% base rate for random picks - {}.".format(
            rate * 100, base * 100, "better than chance" if rate > base else "no better than chance"))
        if rate <= base:
            actions.append("Before picking sectors, write one line per macro indicator: 'rates up -> hurts utilities & REITs, helps banks'. Then pick the sectors your map favours.")
    if a["alloc"] < 0:
        actions.append("Your sector tilts cost {:.1f} pts. Size sector bets relative to TSX weights (e.g. +/-10 pts) instead of all-or-nothing.".format(-a["alloc"] * 100))
    if a["sel"] < 0:
        actions.append("Your stocks lagged their own sectors by {:.1f} pts. Compare each pick with sector peers on P/E, debt/equity and momentum before buying.".format(-a["sel"] * 100))
    if a["beta"] > 1.2 and alpha < 0:
        actions.append("You took above-market risk (beta {:.2f}) without being paid for it. Aim for beta near 1.0 unless you have a strong macro view.".format(a["beta"]))
    if hhi > 0.25:
        actions.append("Your portfolio was concentrated in {} sector(s). Spread across 4+ sectors to cut unsystematic risk - the free lunch of diversification.".format(len(sw)))
    if key == "pm":
        stats.append(("Gains / losses realised (PGR / PLR)", "{} / {}".format("-" if a["pgr"] is None else "{:.0f}%".format(a["pgr"] * 100),
                                                                      "-" if a["plr"] is None else "{:.0f}%".format(a["plr"] * 100)), "PGR > PLR = disposition effect"))
        findings.append("Behavioural finance: {} mistake flag(s), {} trades, {} in trading costs. Studies of retail investors (Odean 1998; Barber & Odean 2000) find "
                        "that selling winners too early and trading too much both hurt returns.".format(len(a["mistakes"]), a["n_trades"], fmt_money(pf.fees)))
        kinds = {k for k, _ in a["mistakes"]}
        tips = {"DISPOSITION EFFECT": "Write your sell rule BEFORE you buy (e.g. 'sell if the thesis breaks', not 'sell when I'm up 10%'). Judge each holding on its future, not your purchase price.",
                "HELD LOSER TOO LONG": "For every loser, ask: 'Would I buy this today?' If not, sell - your cost price is irrelevant (sunk cost).",
                "SOLD WINNER EARLY": "Don't sell just because a stock is up. Trim only if it breaches the position limit or its valuation stretches past your target.",
                "PANIC SELL": "After a big drop, re-read your thesis before acting. Sell on new information, not on the price move alone.",
                "CHASING": "Avoid adding right after a big run-up. Wait for a pullback or new evidence, and check the valuation first.",
                "LIMIT DRIFT": "Rebalance every quarter: trim positions that drift above the game's 20% position cap.",
                "CASH DRAG": "Keep cash near the IPS minimum unless you expect a downturn - idle cash lags a rising market.",
                "OVERTRADING": "Set a rule: only trade when your thesis changes. Fewer, higher-conviction trades lower costs."}
        actions = [tips[k] for k in tips if k in kinds] + actions
    if alpha >= 0:
        actions.append("Write down the 2 decisions that added the most value (see the Brinson split) and the evidence behind them. A repeatable process beats one lucky year.")
    if a["beta"] < 0.8 and a["b_ret"] > 0:
        actions.append("Your beta was only {:.2f} in a rising market - low risk cost you return. Decide deliberately how much market exposure you want before sizing.".format(a["beta"]))
    if a["p_sharpe"] < a["b_sharpe"]:
        actions.append("Your Sharpe ratio trailed the TSX. Find the holdings that added volatility without return and ask whether they deserved their weight.")
    else:
        actions.append("You beat the TSX's Sharpe ratio. Check it wasn't one stock: would the result survive without your best performer?")
    actions.append("Replay with a different mystery date and compare: do the same macro signals lead to the same winners? Consistent results = skill.")
    return stats, findings[:5], actions[:4]


def quiz_analysis(g, log, label):
    n = len(log)
    k = sum(1 for q, c in log if c == q["ans"])
    p = binom_tail(n, k, 0.25)
    by = {}
    for q, c in log:
        by.setdefault(q["sector"], [0, 0])
        by[q["sector"]][0] += c == q["ans"]
        by[q["sector"]][1] += 1
    hist = [h["score"] for h in g.history.get("qz", [])]
    stats = [("Accuracy", "{}/{} = {:.0f}%".format(k, n, 100 * k / n), "Random guessing expects 25%"),
             ("Chance of this score by guessing", "{:.4f}".format(p) if p >= 0.0001 else "< 0.0001", "Binomial test, p = 0.25 per question"),
             ("Statistically beats guessing?", "YES" if p < 0.05 else "NO", "Significant if p < 0.05")]
    for s_, (r, t) in sorted(by.items(), key=lambda x: x[1][0] / x[1][1])[:3]:
        stats.append(("Accuracy: " + s_, "{}/{}".format(r, t), "Weakest first"))
    if len(hist) >= 2:
        stats.append(("Your quiz trend", " -> ".join("{:.0f}".format(x) for x in hist[-4:]), "Last attempts (%)"))
    findings = ["If you were guessing, the probability of {} or more correct out of {} is {}. {}".format(
        k, n, "{:.4f}".format(p) if p >= 0.0001 else "below 0.0001",
        "That is strong statistical evidence you know this material." if p < 0.05 else "We can't yet reject the 'just guessing' hypothesis - more study needed.")]
    if len(hist) >= 2:
        findings.append("Learning curve: your score moved from {:.0f}% to {:.0f}% over your last {} attempts.".format(hist[-min(4, len(hist))], hist[-1], min(4, len(hist))))
    findings.append("Course link: sector vocabulary is what lets you read MD&A, earnings calls and analyst reports - the inputs to every valuation and thesis.")
    misses = [q for q, c in log if c != q["ans"]]
    actions = []
    if misses:
        actions.append("Review these and write one sentence applying each to a real TSX company: " +
                       " | ".join(q["q"].replace("...", "").strip() for q in misses[:3]))
    weakest = sorted(by.items(), key=lambda x: x[1][0] / x[1][1])[0][0]
    actions.append("Retake the {} quiz within 2 days - spaced repetition makes terms stick.".format(weakest))
    actions.append("Open a recent annual report from one {} company and find 3 of these terms in its MD&A.".format(weakest))
    actions.append("Teach-back test: explain your 3 hardest terms to a teammate in plain English without notes.")
    if p >= 0.05:
        actions.append("Aim for at least 9/20 on a sector (p < 0.05) before moving on to the next sector.")
    return stats, findings, actions[:4]


def thesis_analysis(g):
    th = g.theses
    last = th[-1]
    stats = [("This thesis: relevance", "{:.0f}/100".format(last["score"]), last["name"])]
    for lbl, pts, mx, _ in last["rows"]:
        stats.append(("   " + lbl, "{:.0f}/{}".format(pts, mx), ""))
    base = sum(1 for c in COMPANIES if (c["end_price"] / c["price"] - 1) * 100 > TSX_2022) / len(COMPANIES)
    calls = [t for t in th if t["rec"] in ("BUY", "SELL")]
    acc = sum(t["worked"] for t in calls) / len(calls) if calls else None
    findings = []
    findings.append("Base rate: {:.0f}% of the 20 companies beat the TSX in 2022. A random BUY would have been right about {:.0f}% of the time.".format(base * 100, base * 100))
    if acc is not None:
        findings.append("Your BUY/SELL calls this session were right {:.0f}% of the time ({} calls) - {} the base rate.".format(
            acc * 100, len(calls), "above" if acc > base else "not above"))
    if len(th) >= 3:
        xs = [t["score"] for t in th]
        ys = [t["rel"] for t in th]
        mx_, my_ = sum(xs) / len(xs), sum(ys) / len(ys)
        cov = sum((x - mx_) * (y - my_) for x, y in zip(xs, ys))
        vx = math.sqrt(sum((x - mx_) ** 2 for x in xs)) or 1
        vy = math.sqrt(sum((y - my_) ** 2 for y in ys)) or 1
        r = cov / (vx * vy)
        findings.append("Correlation between your thesis scores and the stocks' returns vs the TSX: r = {:.2f} across {} theses. "
                        "A low r is normal - one-year returns are noisy (efficient markets), so judge process, not outcome.".format(r, len(th)))
    else:
        findings.append("Write 3+ theses to see the correlation between thesis quality and actual returns.")
    weakest = min(last["rows"], key=lambda r: r[1] / r[2])
    findings.append("Your weakest criterion was '{}' ({:.0f}/{}).".format(weakest[0], weakest[1], weakest[2]))
    fix = {"Company relevance": "Before writing, list the company's 3 biggest developments and 2 biggest risks - then make sure each appears in your thesis.",
           "Relevant macro drivers": "Name the 1-2 macro factors that move THIS company's earnings (e.g. oil for producers, rates for utilities) and say which way they cut.",
           "Stays on topic": "Cut generic market commentary. Every sentence should be about this company, its numbers or its drivers.",
           "Relevant catalysts": "Give each catalyst a date: 'Q2 earnings in August', 'regulator decision expected by year-end'.",
           "Relevant risks": "Name the risks specific to this company and the evidence that would make you sell.",
           "Clear call & reasoning": "Open with one sentence: 'BUY because X, Y and Z' - then support each reason."}
    actions = [fix[weakest[0]]]
    actions += [fix[r[0]] for r in sorted(last["rows"], key=lambda r: r[1] / r[2])[1:3] if r[1] < r[2]]
    actions.append("Pitch a company from a different sector next - a good thesis process should work for any business.")
    return stats[:8], findings[:4], actions[:4]


def mult_analysis(g, log):
    n = len(log)
    k = sum(1 for r, c in log if c == r["ans"])
    p = binom_tail(n, k, 0.25)
    match = [(r, c) for r, c in log if r["kind"] == "match"]
    mean = [(r, c) for r, c in log if r["kind"] == "meaning"]
    missed = {}
    confuse = {}
    for r, c in match:
        if c != r["ans"]:
            right = r["opts"][r["ans"]]
            missed[right] = missed.get(right, 0) + 1
            confuse[(r["opts"][c], right)] = confuse.get((r["opts"][c], right), 0) + 1
    stats = [("Overall accuracy", "{}/{} = {:.0f}%".format(k, n, 100 * k / n), "Guessing expects 25%"),
             ("Company matching", "{}/{}".format(sum(1 for r, c in match if c == r["ans"]), len(match)), "Right multiple for the business"),
             ("Meaning questions", "{}/{}".format(sum(1 for r, c in mean if c == r["ans"]), len(mean)), "What the multiples tell you"),
             ("Chance of this score by guessing", "{:.4f}".format(p) if p >= 0.0001 else "< 0.0001", "Binomial test, p = 0.25")]
    findings = ["Academic tests of valuation multiples (e.g. Liu, Nissim & Thomas, 2002) found forward earnings multiples usually price firms more accurately "
                "than sales-based ones - but only when earnings are positive and stable. That's why matching the multiple to the business matters."]
    if confuse:
        (wrong, right), cnt = max(confuse.items(), key=lambda x: x[1])
        findings.append("Your most common mix-up: choosing {} when {} fit better.".format(wrong, right))
    else:
        findings.append("No matching mistakes - you picked the right yardstick every time.")
    findings.append("Rule of thumb: no earnings -> EV/Sales or P/NAV; heavy debt & depreciation -> EV/EBITDA; financials -> P/B; REITs -> P/FFO.")
    actions = []
    for m in list(missed)[:2]:
        info = [x for x in MULTIPLES if x[0] == m][0]
        actions.append("Review {}: {} Best for: {}".format(m, info[2], info[3]))
    actions.append("Pick one TCF holding and calculate two multiples for it (e.g. P/E and EV/EBITDA). Compare both with 2 sector peers.")
    actions.append("Always cross-check a valuation with a second multiple - if they disagree, find out why.")
    return stats, findings, actions[:4]


def rf_analysis(g, flags, found, false, answers, nflagged, used):
    tp_lines = nflagged - len(false)
    precision = tp_lines / nflagged if nflagged else 0
    recall = len(found) / len(flags)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    hist = g.history.get("rf", [])
    agg = {}
    for h in hist:
        for f in h.get("flags", []):
            agg.setdefault(f, [0, 0])
            agg[f][1] += 1
            agg[f][0] += f in h.get("found", [])
    stats = [("Recall (signs found)", "{}/{} = {:.0f}%".format(len(found), len(flags), recall * 100), "Share of hidden warning signs you caught"),
             ("Precision (good flags)", "{:.0f}%".format(precision * 100), "{} of your {} flags were relevant".format(tp_lines, nflagged)),
             ("F1 score", "{:.2f}".format(f1), "Balance of precision and recall"),
             ("Explanations correct", "{}/{}".format(sum(answers.values()), len(answers)), "Did you know WHY it's a red flag?"),
             ("Time used", "{:.0f}s of {}s".format(used, RF_TIME), "")]
    for f, (a_, b_) in sorted(agg.items(), key=lambda x: x[1][0] / x[1][1])[:2]:
        stats.append(("Career catch rate: " + RF_FLAGS[f]["title"][:28] + "...", "{}/{}".format(a_, b_), "All your cases"))
    findings = ["Accruals anomaly (Sloan, 1996): firms whose earnings run far ahead of operating cash flow have tended to underperform later - the market "
                "is slow to see that accrual-heavy profits don't last.",
                "Earnings-manipulation models such as the Beneish M-score (1999) use ratios like receivables growth vs sales growth - the same checks you just did by eye."]
    if false:
        findings.append("You flagged {} healthy line(s). In practice, false alarms waste research time - but missing a real red flag can cost far more.".format(len(false)))
    missed = [f for f in flags if f not in found]
    actions = []
    ratio = {"ar": "Compute receivables growth vs revenue growth every quarter (days sales outstanding). A gap above ~10 pts needs an explanation.",
             "ocf": "Compare operating cash flow with net income. OCF / NI persistently below 1.0 is a warning sign.",
             "inv": "Compare inventory growth with sales growth (days inventory). Rising days = demand risk.",
             "capex": "Check whether falling opex coincides with a capex jump - read the notes on capitalized costs.",
             "payout": "Compute dividends / net income and dividends / free cash flow. Above 100% isn't sustainable.",
             "gain": "Strip 'gain on sale' and other one-offs out of EPS before calculating P/E.",
             "debt": "Compare debt due within 12 months with cash + operating cash flow. A shortfall means refinancing risk."}
    for f in missed:
        actions.append(ratio[f])
    if precision < 0.6:
        actions.append("Be choosier: before flagging, write the ratio that makes the line suspicious. If you can't, don't flag it.")
    actions.append("Build a 7-ratio red-flag checklist (AR, OCF/NI, inventory, opex vs capex, payout, one-offs, debt due) and run it on every TCF pitch.")
    actions.append("Practice on a real filing: take 3 years of statements for a TCF holding and run the checklist line by line.")
    if not false:
        actions.append("Next case: keep zero false flags while catching every sign - then try to finish in under 60 seconds.")
    return stats, findings[:4], actions[:4]


class AnalysisState(State):
    """Final screen of every mini-game: empirical analysis + actionable feedback, saved to the user's folder."""

    def __init__(self, g, key, game_name, stats, findings, actions, again_key=None):
        super().__init__(g)
        self.key, self.game_name, self.stats, self.findings, self.actions = key, game_name, stats, findings, actions
        self.again = again_key or key

    def enter(self):
        self.g.sfx.play("page")
        lines = ["EMPIRICAL ANALYSIS - {} - {}".format(self.game_name, self.g.name), datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "",
                 "THE NUMBERS"] + ["  {}: {}  ({})".format(a, b, c) for a, b, c in self.stats] + \
                ["", "WHAT THE DATA SAYS"] + ["  - " + f for f in self.findings] + \
                ["", "ACTION PLAN"] + ["  {}. {}".format(i + 1, a) for i, a in enumerate(self.actions)]
        self.path = self.g.save_report("analysis_" + self.key, lines)
        self.g.last_actions[self.key] = self.actions
        self.g.write_academy_report()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, self.game_name)
        text_outline(s, "EMPIRICAL ANALYSIS", W // 2, 62, 26, YELLOW, px=2)
        fr = frame(s, (24, 100, 480, 340), color=BLUE, title="THE NUMBERS")
        y = fr.y + 18
        for lbl, val, note in self.stats[:8]:
            lr = text(s, fit(lbl, 13, 250), fr.x + 14, y, 13, CYAN, shadow=False)
            text(s, fit(val, 15, fr.right - 24 - lr.right), fr.right - 14, y - 1, 15, WHITE, "right")
            if note:
                text(s, fit(note, 11, fr.w - 30), fr.x + 14, y + 17, 11, GREY, shadow=False)
            y += 39
        fr2 = frame(s, (516, 100, 484, 340), color=PINK, title="WHAT THE DATA SAYS", title_color=PINK)
        y = fr2.y + 18
        for f in self.findings:
            heart(s, fr2.x + 12, y + 3, 1)
            y = text_wrap(s, f, fr2.x + 28, y, fr2.w - 42, 13, WHITE, line_h=17, max_lines=5) + 8
            if y > fr2.bottom - 20:
                break
        fr3 = frame(s, (24, 456, 976, 172), color=GREEN, fill=BLACK, title="ACTION PLAN - YOUR NEXT STEPS", title_color=GREEN)
        y = fr3.y + 16
        for i, a in enumerate(self.actions):
            text(s, "{}.".format(i + 1), fr3.x + 14, y, 15, GREEN)
            y = text_wrap(s, a, fr3.x + 42, y, fr3.w - 60, 14, WHITE, line_h=18, max_lines=2) + 5
        text(s, "Saved to " + os.path.join("TCF_Reports", os.path.basename(self.g.user_dir())), 24, 616, 11, GREEN, shadow=False)
        b0 = (24, 636, 200, 48)
        button(s, b0, "MY REPORTS", self.hot(b0), size=13, color=BLUE)
        self.add_btn(b0, lambda: self.g.goto(ReportsState(self.g)))
        b1, b2 = (W - 500, 636, 230, 48), (W - 254, 636, 230, 48)
        button(s, b1, "PLAY AGAIN", self.hot(b1), size=14, color=(170, 70, 230))
        button(s, b2, "BACK TO ARCADE", self.hot(b2), size=14)
        self.add_btn(b1, lambda: self.g.launch(self.again))
        self.add_btn(b2, self.g.to_hub)


GAME_TITLES = {"tm": "TIME MACHINE", "qz": "TERM QUIZ", "tl": "THESIS LAB", "pm": "PORTFOLIO MANAGER", "mx": "MULTIPLE MATCH",
               "rf": "RED FLAG DETECTIVE", "cq": "CAREER QUEST", "iv": "INTERVIEW PREP", "rd": "RISK DESK",
               "sd": "STOCK DETECTIVE", "pa": "PORTFOLIO ARCHITECT", "rm": "RISK MANAGER", "fl": "FACTOR LAB",
               "ip": "IPS CHALLENGE"}


def nice_title(t):
    keep = {"US", "AI", "TSX", "Q4", "COVID-19", "BOC", "S&P/TSX", "2008-09", "2014-15"}
    return " ".join(w if w.upper() in keep else w.capitalize() for w in t.split())


SCENARIO_NAMES = {r["id"]: "{} ({})".format(nice_title(r["reveal_title"]), r["reveal_date"]) for r in RAW_SCENARIOS}
TRACK_OF = {}
for _name, _desc, _keys, _col in [("STOCK SELECTION", "", ["sd", "fl", "tl", "mx", "rf", "qz"], 0),
                                  ("PORTFOLIO MANAGEMENT", "", ["tm", "pa", "pm"], 0), ("RISK", "", ["rd", "rm", "ip"], 0),
                                  ("CAREER CORNER", "", ["cq", "iv"], 0)]:
    for _k in _keys:
        TRACK_OF[_k] = _name

REPORT_DETAIL = {   # which saved fields to show in the player report, and how
    "sd": [("scenario", "Period", None), ("ret", "Your 1-yr return", "pct"), ("combined", "Combined-factor screen", "pct")],
    "fl": [("scenario", "Period", None), ("factor", "Strategy", None), ("rank", "Rank of 8", None), ("n", "Stocks", None), ("rebalance", "Rebalancing", None)],
    "tm": [("scenario", "Period", None), ("ret", "Your return", "pct"), ("tsx", "S&P/TSX", "pct")],
    "pm": [("scenario", "Period", None), ("ret", "Your return", "pct"), ("tsx", "S&P/TSX", "pct"), ("mistakes", "Behaviour flags", None)],
    "pa": [("scenario", "Period", None), ("approach", "Approach", None), ("ret", "Return", "pct"), ("sharpe", "Sharpe", "num")],
    "rm": [("worst0", "Worst scenario before", "pct"), ("worst1", "Worst scenario after", "pct")],
    "ip": [("correct", "Correct", None), ("played", "Cases", None)],
    "rd": [("correct", "Correct calls", None), ("trades", "Trades", None)],
    "tl": [("company", "Company", None), ("call", "Call", None)],
    "qz": [("sector", "Sector", None)], "rf": [("false", "False alarms", None)],
}


def _html(x):
    return str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def attribution_html(g):
    """Brinson attribution of the latest Time Machine, Portfolio Manager and Portfolio Architect games."""
    pct = lambda v: "" if v is None else "{:+.2f}".format(100 * v)
    cls = lambda v: "pos" if (v or 0) > 0.00005 else ("neg" if (v or 0) < -0.00005 else "")
    blocks = []
    for key in ("tm", "pm", "pa"):
        h = [e for e in g.history.get(key, []) if e.get("attr")]
        if not h:
            continue
        e = h[-1]
        a = e["attr"]
        rows = sorted(a["rows"], key=lambda r: -abs((r[5] or 0) + (r[6] or 0) + (r[7] or 0)))
        mx = max(0.001, max(abs((r[5] or 0) + (r[6] or 0) + (r[7] or 0)) for r in rows))
        trs = []
        for sec, wp, wb, rps, rbs, al, se, it in rows:
            tot = (al or 0) + (se or 0) + (it or 0)
            bar_ = "<span class='hb' style='width:{}px;background:{}'></span>".format(int(60 * abs(tot) / mx), "#1d7a46" if tot >= 0 else "#b3261e")
            trs.append("<tr><td>{}</td><td>{:.1f}%</td><td>{:.1f}%</td><td>{}</td><td>{:+.1f}%</td><td class='{}'>{}</td><td class='{}'>{}</td>"
                       "<td class='{}'>{}</td><td class='{}'><b>{}</b></td><td style='text-align:left'>{}</td></tr>".format(
                           _html(sec), 100 * (wp or 0), 100 * (wb or 0), "-" if rps is None else "{:+.1f}%".format(100 * rps), 100 * (rbs or 0),
                           cls(al), pct(al), cls(se), pct(se), cls(it), pct(it), cls(tot), pct(tot), bar_))
        best = max(rows, key=lambda r: (r[5] or 0) + (r[6] or 0) + (r[7] or 0))
        worst = min(rows, key=lambda r: (r[5] or 0) + (r[6] or 0) + (r[7] or 0))
        lead = max((("sector allocation", a["alloc"]), ("stock selection", a["sel"]), ("interaction", a["inter"])), key=lambda kv: abs(kv[1] or 0))
        story = ("You returned {:+.1f}% against {:+.1f}% for the benchmark, an active return of {:+.2f} points. The biggest driver was {} "
                 "({:+.2f} pts). Your best sector was {} ({:+.2f} pts) and your weakest was {} ({:+.2f} pts).").format(
            100 * a["port_ret"], 100 * a["bench_ret"], 100 * a["active"], lead[0], 100 * (lead[1] or 0),
            best[0], 100 * ((best[5] or 0) + (best[6] or 0) + (best[7] or 0)), worst[0], 100 * ((worst[5] or 0) + (worst[6] or 0) + (worst[7] or 0)))
        if a["alloc"] is not None and a["sel"] is not None:
            story += (" Your sector bets helped more than your stock picks." if a["alloc"] > a["sel"] else
                      " Your stock picks helped more than your sector bets.")
        eff = "".join("<div><b>{}</b><span class='{}'>{} pts</span></div>".format(lab, cls(v), pct(v)) for lab, v in (
            ("Active return", a["active"]), ("Allocation", a["alloc"]), ("Selection", a["sel"]), ("Interaction", a["inter"]),
            ("Cash, costs & other", a["other"])))
        blocks.append("<div class='att'><h3>{}</h3><small>{} | {} | {}</small><div class='eff'>{}</div><p>{}</p>"
                      "<table><tr><th>Sector</th><th>Your weight</th><th>TSX weight</th><th>Your stocks' return</th><th>Sector return</th>"
                      "<th>Allocation</th><th>Selection</th><th>Interaction</th><th>Total</th><th></th></tr>{}</table></div>".format(
                          _html(GAME_TITLES.get(key, key).title()), _html(SCENARIO_NAMES.get(e.get("scenario"), e.get("scenario", ""))),
                          _html(e["time"]), _html(a["model"]), eff, _html(story), "".join(trs)))
    if not blocks:
        return ("<h2>Performance attribution (Brinson)</h2><p>Play Time Machine, Portfolio Manager or Portfolio Architect to see where "
                "your return came from.</p>")
    return ("<h2>Performance attribution (Brinson)</h2>"
            "<p>Attribution answers <i>why</i> a portfolio beat or trailed its benchmark. The Brinson model splits the active return "
            "(your return minus the S&amp;P/TSX's) into three effects, sector by sector, that add up exactly:</p>"
            "<div class='formula'><b>Allocation</b> = (w<sub>p</sub> &minus; w<sub>b</sub>) &times; (R<sub>b,sector</sub> &minus; R<sub>b</sub>)"
            " &nbsp;&mdash; overweighting sectors that beat the benchmark<br>"
            "<b>Selection</b> = w<sub>b</sub> &times; (R<sub>p,sector</sub> &minus; R<sub>b,sector</sub>)"
            " &nbsp;&mdash; picking stocks that beat their own sector<br>"
            "<b>Interaction</b> = (w<sub>p</sub> &minus; w<sub>b</sub>) &times; (R<sub>p,sector</sub> &minus; R<sub>b,sector</sub>)"
            " &nbsp;&mdash; putting more money where your picks were good<br>"
            "w = sector weight, R = return; p = your portfolio, b = benchmark (S&amp;P/TSX sector weights). Quarterly games are linked "
            "across quarters with the Carino method; cash, trading costs and linking differences appear as &lsquo;other&rsquo;.</div>"
            "<p>Source: Brinson, Hood and Beebower (1986); Brinson and Fachler (1985). Latest game of each type:</p>" + "".join(blocks))


def player_report_html(g):
    """One self-contained HTML page per player, refreshed after every game (printable to PDF)."""
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    rows, played, by_track = [], [], {}
    nice = {"ip": "IPS Challenge"}
    for key, title in GAME_TITLES.items():
        title = nice.get(key, title.title())
        h = g.history.get(key, [])
        if not h:
            rows.append("<tr class='np'><td>{}</td><td>{}</td><td colspan='6'>Not played yet</td></tr>".format(title, TRACK_OF.get(key, "").title()))
            continue
        sc = [x["score"] for x in h]
        if key == "cq":
            rows.append("<tr><td>{}</td><td>{}</td><td>{}</td><td colspan='5'>Top matches: {}</td></tr>".format(
                title, TRACK_OF[key].title(), len(sc), _html(", ".join(h[-1].get("top", [])[:3]))))
            continue
        best, last, avg = max(sc), sc[-1], sum(sc) / len(sc)
        gr, desc = grade_for(last)
        played.append(last)
        by_track.setdefault(TRACK_OF.get(key, "OTHER"), []).append(last)
        spark = "".join("<i style='height:{}px' title='{:.0f}'></i>".format(max(2, int(v * 0.3)), v) for v in sc[-12:])
        rows.append("<tr><td>{}</td><td>{}</td><td>{}</td><td>{:.0f}</td><td>{:.0f}</td><td>{:.0f}</td><td class='gr'>{}</td><td class='sp'>{}</td></tr>".format(
            title, TRACK_OF.get(key, "").title(), len(sc), last, best, avg, gr, spark))
    overall = sum(played) / len(played) if played else 0
    ogr, odesc = grade_for(overall)
    tracks = "".join("<div class='card'><b>{}</b><span>{:.0f}</span><em>{} - {} game(s)</em></div>".format(
        t.title(), sum(v) / len(v), grade_for(sum(v) / len(v))[0], len(v)) for t, v in by_track.items())
    detail = []
    for key, title in GAME_TITLES.items():
        title = nice.get(key, title.title())
        h = g.history.get(key, [])
        if not h or key == "cq":
            continue
        last = h[-1]
        bits = []
        for fld, lab, fmt in REPORT_DETAIL.get(key, []):
            if fld in last and last[fld] is not None:
                v = last[fld]
                if fmt == "pct":
                    v = "{:+.1f}%".format(100 * v)
                elif fmt == "num":
                    v = "{:.2f}".format(v)
                elif fld == "scenario":
                    v = SCENARIO_NAMES.get(v, v)
                elif fld == "rebalance":
                    v = "Quarterly" if v else "Buy & hold"
                bits.append("<b>{}:</b> {}".format(lab, _html(v)))
        acts = g.last_actions.get(key) or last.get("actions") or []
        li = "".join("<li>{}</li>".format(_html(a)) for a in acts[:3])
        detail.append("<div class='game'><h3>{} <small>latest: {:.0f}/100, {} - {}</small></h3><p>{}</p>{}</div>".format(
            title, last["score"], grade_for(last["score"])[0], last["time"], " &nbsp;|&nbsp; ".join(bits) or "",
            "<ul>" + li + "</ul>" if li else ""))
    attr_html = attribution_html(g)
    try:
        files = sorted(f for f in os.listdir(g.user_dir()) if f.endswith(".txt"))
    except OSError:
        files = []
    scale = ", ".join("{} {}+".format(gr, cut) for cut, gr, _ in GRADE_SCALE if cut > 0)
    css = """body{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;max-width:980px;margin:32px auto;padding:0 24px;color:#241b33}
h1{margin:0;color:#4b2a7a}h2{color:#4b2a7a;border-bottom:2px solid #e7d8f5;padding-bottom:4px;margin-top:32px}
.sub{color:#6b5b80}.hero{display:flex;gap:16px;margin:20px 0}.card{flex:1;background:#f6effc;border-radius:10px;padding:12px 14px}
.card b{display:block;font-size:13px;color:#6b5b80}.card span{font-size:28px;font-weight:700;color:#7a2f8f}.card em{display:block;font-style:normal;color:#6b5b80;font-size:12px}
table{width:100%;border-collapse:collapse;font-size:14px}th{text-align:left;background:#efe4f8;padding:7px}td{padding:7px;border-bottom:1px solid #eee}
td:nth-child(n+3){text-align:right}.gr{font-weight:700;color:#7a2f8f}.np td{color:#aaa}.sp{white-space:nowrap}
.sp i{display:inline-block;width:5px;margin-right:1px;background:#c27bd9;vertical-align:bottom}
.game{border-left:3px solid #c27bd9;padding:2px 14px;margin:14px 0}.game h3{margin:6px 0}.game small{color:#6b5b80;font-weight:400}
.foot{color:#6b5b80;font-size:12px;margin-top:30px}@media print{.sp{display:none}}
.att{border:1px solid #e7d8f5;border-radius:10px;padding:10px 16px;margin:16px 0}.att h3{margin:6px 0 2px}
.eff{display:flex;gap:10px;margin:10px 0}.eff div{flex:1;background:#f6effc;border-radius:8px;padding:8px 10px}
.eff b{display:block;font-size:12px;color:#6b5b80}.eff span{font-size:20px;font-weight:700}
.pos{color:#1d7a46}.neg{color:#b3261e}.att td{text-align:right}.att td:first-child{text-align:left}
.formula{background:#faf7fd;border-left:3px solid #c27bd9;padding:8px 14px;font-size:14px}
.hb{display:inline-block;height:9px;vertical-align:middle}"""
    return """<!DOCTYPE html><html><head><meta charset='utf-8'><title>{n} - TCF Analyst Academy report</title><style>{css}</style></head><body>
<h1>TCF Analyst Academy - Player Report</h1><div class='sub'>Analyst: <b>{n}</b> &nbsp;|&nbsp; Updated {now} &nbsp;|&nbsp; Market data: {src}</div>
<div class='hero'><div class='card'><b>Overall (latest score per game)</b><span>{ov:.0f}</span><em>{ogr} - {od} - {k} of {t} games played</em></div>{tracks}</div>
<h2>Scores by game</h2><table><tr><th>Game</th><th>Track</th><th>Plays</th><th>Latest</th><th>Best</th><th>Average</th><th>Grade</th><th>Trend</th></tr>{rows}</table>
<h2>Latest result and next steps</h2>{detail}
{attr}
<h2>Detailed game reports in this folder</h2><p>{files}</p>
<div class='foot'>Grades use the University of Ottawa letter scale: {scale}. The overall score averages the latest score of each game played (Career Quest is not scored).
This file is rewritten automatically after every game. Print it or save it as PDF from your browser.</div></body></html>""".format(
        n=_html(g.name), now=now, src=_html(DATA_SOURCE), css=css, ov=overall, ogr=ogr, od=odesc.title(), k=len(played),
        t=len(GAME_TITLES) - 1, tracks=tracks, rows="".join(rows), detail="".join(detail) or "<p>No games played yet.</p>",
        files="<br>".join(_html(f) for f in files) or "None yet.", scale=scale, attr=attr_html)


class ProfileState(State):
    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "MY ACADEMY REPORT")
        text_outline(s, "{}'S ACADEMY REPORT".format(self.g.name), W // 2, 64, 26, YELLOW, px=2)
        fr = frame(s, (24, 104, 976, 500), color=PINK, title="PROGRESS BY GAME", title_color=PINK)
        for idx, (key, title) in enumerate(GAME_TITLES.items()):
            cx = fr.x + 16 + (idx // 7) * 484
            y = fr.y + 20 + (idx % 7) * 68
            h = self.g.history.get(key, [])
            text(s, fit(title, 14, 200), cx, y, 14, PINK)
            if h:
                sc = [x["score"] for x in h]
                if key == "cq":
                    text(s, fit("plays {}  top: {}".format(len(sc), h[-1].get("top", ["-"])[0]), 12, 250), cx + 206, y + 1, 12, WHITE, shadow=False)
                else:
                    text(s, "plays {}  best {:.0f}  last {:.0f}".format(len(sc), max(sc), sc[-1]), cx + 206, y + 1, 12, WHITE, shadow=False)
                    sparkline(s, (cx + 392, y + 2, 64, 14), sc[-10:])
                acts = self.g.last_actions.get(key) or h[-1].get("actions")
                if acts:
                    text(s, fit("Next step: " + acts[0], 11, 456), cx, y + 22, 11, GREY, shadow=False)
            else:
                text(s, "not played yet", cx + 206, y + 1, 12, DGREY, shadow=False)
        text(s, "Reports are saved in: " + self.g.user_dir(), 24, 612, 11, GREEN, shadow=False)
        b1 = (24, 636, 280, 48)
        button(s, b1, "VIEW SAVED REPORTS", self.hot(b1), size=14, color=(170, 70, 230))
        self.add_btn(b1, lambda: self.g.goto(ReportsState(self.g)))
        b3 = (320, 636, 300, 48)
        button(s, b3, "DOWNLOAD MY REPORT" if WEB else "OPEN MY REPORT", self.hot(b3), size=14, color=(120, 90, 230))
        self.add_btn(b3, self.open_report)

    def open_report(self):
        self.g.write_player_report()
        path = self.g.player_report_path()
        if WEB:
            try:
                import js
                with open(path, encoding="utf-8") as f:
                    js.tcfDownload(os.path.basename(path), f.read())
            except Exception as ex:
                print("download failed", ex)
            return
        try:
            import webbrowser
            webbrowser.open("file://" + os.path.abspath(path))
        except Exception:
            pass
        br = (W - 254, 636, 230, 48)
        button(s, br, "BACK TO ARCADE", self.hot(br), size=14)
        self.add_btn(br, self.g.to_hub)


# ================================================================== CAREER QUEST
# Ratings are RELATIVE (1-5) and typical for Canadian roles; they vary a lot by firm, city and seniority.
# keys: people, hours, pay, quant, sales, writing, pressure, stability, impact, tech, entre
CAREERS = [
    dict(key="ib", name="Investment Banking", what="Advise companies on mergers and raising capital; build models and pitch books.",
         r=dict(people=3, hours=5, pay=5, quant=4, sales=3, writing=3, pressure=5, stability=2, impact=1, tech=2, entre=1),
         skills=["valuation"], cred="None required; CFA helpful later", tcf="Lead a full pitch with a DCF and comparable-company analysis."),
    dict(key="er", name="Equity Research", what="Cover a group of stocks and publish reports and buy/sell recommendations for investors.",
         r=dict(people=3, hours=4, pay=4, quant=4, sales=2, writing=5, pressure=4, stability=3, impact=1, tech=2, entre=1),
         skills=["acct", "valuation"], cred="CFA", tcf="Write a full initiation report on one TCF holding."),
    dict(key="am", name="Asset / Portfolio Management", what="Research and choose investments for mutual funds and institutional portfolios.",
         r=dict(people=2, hours=3, pay=4, quant=4, sales=1, writing=4, pressure=4, stability=3, impact=2, tech=2, entre=1),
         skills=["markets", "quant"], cred="CFA, CIM", tcf="Take on a sector-head or portfolio-manager role in TCF."),
    dict(key="pension", name="Pension Fund Investing", what="Invest for Canada's big public pension plans in stocks, private equity, infrastructure and real estate.",
         r=dict(people=2, hours=3, pay=4, quant=4, sales=1, writing=3, pressure=3, stability=4, impact=3, tech=2, entre=1),
         skills=["valuation", "markets"], cred="CFA, CAIA", tcf="Read a large pension plan's annual report and pitch an infrastructure or real-asset idea."),
    dict(key="pe", name="Private Equity", what="Buy companies, improve them and sell them, using a mix of equity and debt.",
         r=dict(people=3, hours=5, pay=5, quant=5, sales=2, writing=3, pressure=5, stability=2, impact=2, tech=2, entre=3),
         skills=["valuation", "credit"], cred="CFA or CAIA; often 2 years of IB first", tcf="Build a simple LBO model for a mid-sized Canadian company."),
    dict(key="vc", name="Venture Capital", what="Find and back early-stage startups, then help founders grow them.",
         r=dict(people=5, hours=3, pay=3, quant=2, sales=3, writing=3, pressure=3, stability=1, impact=3, tech=4, entre=5),
         skills=["valuation"], cred="None required; startup experience helps", tcf="Write an investment memo on a Canadian startup and attend campus pitch events."),
    dict(key="commercial", name="Commercial Banking", what="Look after mid-sized business clients and structure the loans they need to grow.",
         r=dict(people=5, hours=2, pay=3, quant=3, sales=4, writing=3, pressure=2, stability=5, impact=2, tech=1, entre=1),
         skills=["credit", "acct"], cred="Canadian Securities Course, bank credit training", tcf="Analyse a holding like a lender would: interest coverage, leverage and debt maturities."),
    dict(key="rating", name="Credit Rating / Credit Analysis", what="Judge whether companies and governments can repay their debt and assign credit ratings.",
         r=dict(people=2, hours=2, pay=3, quant=4, sales=1, writing=5, pressure=2, stability=4, impact=2, tech=2, entre=1),
         skills=["credit", "acct"], cred="CFA", tcf="Add a credit section (debt due, coverage, leverage) to every TCF pitch."),
    dict(key="fpa", name="Corporate Finance / FP&A", what="Budget, forecast and analyse performance from inside a company - a path toward CFO.",
         r=dict(people=3, hours=2, pay=3, quant=4, sales=1, writing=3, pressure=2, stability=4, impact=2, tech=3, entre=2),
         skills=["acct"], cred="CPA", tcf="Build a 3-statement forecast for one TCF holding."),
    dict(key="corpdev", name="Corporate Development", what="Plan and run acquisitions and strategic deals from inside a company.",
         r=dict(people=3, hours=3, pay=4, quant=4, sales=2, writing=3, pressure=3, stability=3, impact=2, tech=2, entre=3),
         skills=["valuation", "acct"], cred="CFA or CPA", tcf="Pitch an acquisition one of TCF's holdings should make, and why."),
    dict(key="treasury", name="Corporate Treasury", what="Manage a company's cash, borrowing, currency and interest-rate risk.",
         r=dict(people=2, hours=2, pay=3, quant=4, sales=1, writing=2, pressure=2, stability=5, impact=2, tech=3, entre=1),
         skills=["markets", "credit"], cred="CFA or CPA", tcf="Map how a holding funds itself: debt ladder, FX exposure, credit rating."),
    dict(key="risk", name="Risk Management", what="Measure and limit market, credit and operational risk at banks, insurers and funds.",
         r=dict(people=2, hours=2, pay=3, quant=5, sales=1, writing=3, pressure=3, stability=5, impact=3, tech=4, entre=1),
         skills=["quant", "credit"], cred="FRM", tcf="Build TCF's risk dashboard: beta, volatility, concentration, drawdown."),
    dict(key="quant", name="Quantitative Analysis", what="Use math and code to price assets, find trading signals or automate strategies.",
         r=dict(people=1, hours=3, pay=5, quant=5, sales=1, writing=2, pressure=4, stability=3, impact=1, tech=5, entre=2),
         skills=["quant", "markets"], cred="Graduate degree or CFA / CQF", tcf="Code a Python backtest of a simple strategy on TSX data."),
    dict(key="snt", name="Sales & Trading", what="Make markets and execute trades for institutional clients, in real time.",
         r=dict(people=4, hours=4, pay=5, quant=4, sales=5, writing=1, pressure=5, stability=2, impact=1, tech=3, entre=2),
         skills=["markets", "quant"], cred="Canadian Securities Course", tcf="Deliver a 2-minute morning market brief at each TCF meeting."),
    dict(key="wealth", name="Wealth Management / Planning", what="Help individuals and families invest, plan retirement and manage taxes.",
         r=dict(people=5, hours=2, pay=3, quant=2, sales=4, writing=3, pressure=2, stability=4, impact=4, tech=1, entre=4),
         skills=["markets"], cred="CSC, CIM, CFP", tcf="Explain TCF's strategy to non-finance friends - the core skill of advising."),
    dict(key="ir", name="Investor Relations", what="Be the link between a public company and its investors, analysts and the media.",
         r=dict(people=4, hours=3, pay=3, quant=3, sales=3, writing=5, pressure=3, stability=3, impact=2, tech=1, entre=1),
         skills=["acct"], cred="CFA helpful", tcf="Own TCF's newsletter and annual presentation to stakeholders."),
    dict(key="esg", name="Sustainable Finance / ESG", what="Analyse climate and social risks and steer capital toward sustainable projects.",
         r=dict(people=3, hours=2, pay=3, quant=3, sales=2, writing=4, pressure=2, stability=3, impact=5, tech=2, entre=2),
         skills=["valuation"], cred="CFA Certificate in ESG Investing", tcf="Add an ESG risk note to each TCF holding."),
    dict(key="fintech", name="Fintech", what="Build financial products - payments, investing apps, lending - at tech companies.",
         r=dict(people=3, hours=3, pay=4, quant=3, sales=2, writing=3, pressure=4, stability=2, impact=3, tech=5, entre=5),
         skills=["quant"], cred="None required; coding or product skills help", tcf="Prototype a tool for TCF (like this game!)."),
    dict(key="re", name="Real Estate Investment", what="Buy, finance and manage properties for REITs, pension funds or developers.",
         r=dict(people=4, hours=3, pay=4, quant=4, sales=3, writing=2, pressure=3, stability=3, impact=3, tech=1, entre=3),
         skills=["valuation", "credit"], cred="CFA or CAIA", tcf="Pitch a Canadian REIT using P/FFO and cap rates."),
    dict(key="public", name="Central Bank / Regulator", what="Shape financial policy and stability at places like the Bank of Canada, OSFI or a securities commission.",
         r=dict(people=3, hours=1, pay=2, quant=4, sales=1, writing=5, pressure=2, stability=5, impact=5, tech=3, entre=1),
         skills=["markets", "quant"], cred="Graduate degree in economics or finance; CFA", tcf="Write a macro note forecasting the Bank of Canada's next rate decision."),
]
CAREER_BY = {c["key"]: c for c in CAREERS}
TRAITS = ["people", "balance", "money", "quant", "sales", "writing", "pressure", "stability", "impact", "tech", "entre"]
TRAIT_LABEL = {"people": "Relationships", "balance": "Work-life balance", "money": "Salary priority", "quant": "Numbers & models",
               "sales": "Selling & persuading", "writing": "Writing & explaining", "pressure": "Thrives under pressure",
               "stability": "Job security", "impact": "Social impact", "tech": "Tech & coding", "entre": "Entrepreneurial"}

# (question, [(answer, trait deltas, career bonuses)])
CQ_PERSONALITY = [
    ("It's Friday at 6 pm. Your ideal next move?", [
        ("Log off - dinner with friends", dict(balance=2), {}),
        ("Finish the model - it's due Monday", dict(pressure=1, balance=-1, quant=1), {}),
        ("Take a client out for dinner", dict(people=2, sales=1), {}),
        ("Hack on my side-project startup", dict(entre=2, tech=1), {})]),
    ("Which part of a project energizes you most?", [
        ("Meeting people and building relationships", dict(people=2, sales=1), {}),
        ("Going deep in a spreadsheet on my own", dict(quant=2, people=-1), {}),
        ("Writing a persuasive report", dict(writing=2), {}),
        ("Building code or tools", dict(tech=2, quant=1), {})]),
    ("How important is salary to you?", [
        ("Top priority - maximum earning potential", dict(money=2, balance=-1), {}),
        ("Important, but balance matters too", dict(money=1, balance=1), {}),
        ("Good enough is fine - I want meaning", dict(impact=2, money=-1), {}),
        ("I'd trade salary for ownership upside", dict(entre=2, money=1), {})]),
    ("How do you handle pressure?", [
        ("I thrive on fast-paced, high-stakes days", dict(pressure=2), {}),
        ("Some pressure is fine, not every day", dict(balance=1), {}),
        ("I do my best work when it's predictable", dict(stability=2, pressure=-1), {}),
        ("I like pressure I create myself", dict(entre=1, pressure=1), {})]),
    ("Hours you'd accept in your first few years?", [
        ("80+ if it builds my career fast", dict(balance=-2, pressure=1, money=1), {}),
        ("50-60 is fine", dict(), {}),
        ("About 40 - I protect my evenings", dict(balance=2), {}),
        ("It varies - I want flexibility", dict(balance=1, entre=1), {})]),
    ("Which problem would you rather solve?", [
        ("Should this company buy its competitor?", dict(), dict(ib=2, pe=2, corpdev=2)),
        ("Will this borrower repay the loan?", dict(), dict(commercial=2, rating=2, risk=1)),
        ("Is this stock mispriced?", dict(), dict(er=2, am=2, pension=1)),
        ("How do we reduce this risk?", dict(), dict(risk=2, treasury=2, public=1))]),
    ("Your ideal relationship with clients?", [
        ("Trusted long-term advisor to families", dict(people=2), dict(wealth=3)),
        ("Fast-moving deal relationships", dict(people=1, pressure=1), dict(ib=2, snt=2)),
        ("Mostly colleagues inside one company", dict(stability=1), dict(fpa=1, treasury=1, corpdev=1)),
        ("Minimal - let my work speak for itself", dict(people=-1, quant=1), {})]),
    ("How do you feel about selling and persuading?", [
        ("I love it", dict(sales=2), {}),
        ("Fine, when I believe in the idea", dict(sales=1), {}),
        ("I'd rather not", dict(sales=-2), {}),
        ("I like persuading with data, not charm", dict(quant=1, writing=1), {})]),
    ("What kind of impact matters most to you?", [
        ("Sustainability and climate", dict(impact=2), dict(esg=3)),
        ("Public good - policy and financial stability", dict(impact=2, stability=1), dict(public=3)),
        ("Helping individuals reach their goals", dict(impact=1, people=1), dict(wealth=2)),
        ("Performance - beating the market", dict(money=1), dict(am=1, pension=1))]),
    ("How do you feel about technology?", [
        ("I code (Python/SQL) or want to learn", dict(tech=2), dict(quant=2, fintech=2)),
        ("Excel is my superpower - that's enough", dict(quant=1), {}),
        ("I prefer people over tools", dict(people=1, tech=-1), {}),
        ("I'm curious about building products", dict(tech=1, entre=1), dict(fintech=2))]),
    ("Your ideal workplace?", [
        ("A big, established institution", dict(stability=2), {}),
        ("A fast-moving startup", dict(entre=2, stability=-1), dict(fintech=2, vc=1)),
        ("A small, elite investing team", dict(pressure=1), dict(pe=1, pension=1, am=1)),
        ("Government or the public sector", dict(stability=2, balance=1, impact=1), dict(public=3))]),
    ("Your 15-year dream?", [
        ("Managing a fund", dict(), dict(am=2, pension=2, pe=1)),
        ("CFO of a company", dict(), dict(fpa=2, corpdev=2, treasury=1)),
        ("Starting or backing companies", dict(entre=2), dict(vc=3, fintech=1)),
        ("Running my own client book", dict(sales=1, people=1), dict(wealth=2, commercial=1))]),
    ("How do you prefer to communicate?", [
        ("Writing detailed reports", dict(writing=2), dict(er=1, rating=1)),
        ("Presenting to a room", dict(people=1, writing=1), dict(ir=2)),
        ("Quick calls and conversations", dict(people=1, sales=1), dict(snt=1, commercial=1)),
        ("Numbers and charts do the talking", dict(quant=1, writing=-1), {})]),
]

# (question, options (correct first), skill tag, explanation)
CQ_TECHNICAL = [
    ("Net income is $50M, but receivables jumped by $40M. Operating cash flow is most likely...",
     ["Much lower than net income", "Much higher than net income", "Exactly equal to net income", "Unaffected by receivables"], "acct",
     "Sales booked but not yet collected sit in receivables, so cash flow lags profit by roughly the $40M increase."),
    ("Portfolio return 10%, risk-free rate 2%, volatility 20%. What is the Sharpe ratio?",
     ["0.4", "0.5", "2.0", "8.0"], "quant", "Sharpe = (10% - 2%) / 20% = 0.4."),
    ("When deciding on a loan, what matters MOST to a lender?",
     ["The borrower's cash flow to cover interest and repay", "The stock's recent price momentum over the past year", "How well-known and respected the CEO is in the industry", "The dividend yield the borrower pays to its owners"], "credit",
     "Lenders focus on debt capacity: interest coverage, leverage and repayment from cash flow."),
    ("Market cap $800M, debt $300M, cash $100M. What is the enterprise value?",
     ["$1,000M", "$1,200M", "$800M", "$600M"], "valuation", "EV = market cap + debt - cash = 800 + 300 - 100 = $1,000M."),
    ("If interest rates rise, prices of existing bonds generally...",
     ["Fall", "Rise", "Stay the same", "Double"], "markets", "Existing bonds pay a fixed coupon; when new bonds pay more, old ones must fall in price to compete."),
]
SKILL_LABEL = {"acct": "Accounting", "quant": "Quant / statistics", "credit": "Credit", "valuation": "Valuation", "markets": "Markets & rates"}


def build_quest(rng):
    qs = [dict(kind="p", q=q, opts=list(opts)) for q, opts in CQ_PERSONALITY]
    for q, opts, tag, expl in CQ_TECHNICAL:
        o = list(opts)
        rng.shuffle(o)
        qs.append(dict(kind="t", q=q, opts=o, ans=o.index(opts[0]), tag=tag, expl=expl))
    tech = [x for x in qs if x["kind"] == "t"]
    pers = [x for x in qs if x["kind"] == "p"]
    out = []
    for i, p in enumerate(pers):   # sprinkle a technical door every ~3 stops
        out.append(p)
        if i % 3 == 2 and tech:
            out.append(tech.pop(0))
    return out + tech


def match_careers(prefs, bonus, skills):
    raw = {}
    for c in CAREERS:
        r = c["r"]
        val = dict(r)
        val["balance"] = 6 - r["hours"]
        val["money"] = r["pay"]
        sc = sum(prefs.get(t, 0) * (val[t] - 3) for t in TRAITS)
        sc += bonus.get(c["key"], 0)
        sc += 1.5 * sum(1 for sk in c["skills"] if skills.get(sk))
        raw[c["key"]] = sc
    vals = list(raw.values())
    lo, hi = min(vals), max(vals)
    pct = {k: 40 + 59 * (v - lo) / (hi - lo) if hi > lo else 70 for k, v in raw.items()}
    ranked = sorted(CAREERS, key=lambda c: -raw[c["key"]])
    return ranked, pct


CQ_TRACK = ["QUEST", "MATCHES", "ALL ROLES"]


class CQState(State):
    track, stage = CQ_TRACK, "QUEST"

    def __init__(self, g):
        super().__init__(g)
        self.qs = build_quest(g.rng)
        self.i = 0
        self.prefs = {t: 0 for t in TRAITS}
        self.bonus = {}
        self.skills = {}
        self.chosen = None
        self.toasts = []
        self.walk = 0.0
        self.answers = []

    def answer(self, k):
        if self.chosen is not None:
            return
        q = self.qs[self.i]
        self.chosen = k
        if q["kind"] == "p":
            _, deltas, cb = q["opts"][k]
            for t, d in deltas.items():
                self.prefs[t] += d
            for c, b in cb.items():
                self.bonus[c] = self.bonus.get(c, 0) + b
            for t, d in deltas.items():
                if d > 0:
                    self.toasts.append([TRAIT_LABEL[t] + " +", 1.4, len(self.toasts) * 22])
            self.answers.append((q["q"], q["opts"][k][0]))
            self.g.sfx.play("coin")
            self.next()
        else:
            ok = k == q["ans"]
            self.skills[q["tag"]] = ok
            self.answers.append((q["q"], q["opts"][k] + (" (correct)" if ok else " (incorrect)")))
            self.g.sfx.play("good" if ok else "bad")

    def next(self):
        self.i += 1
        self.chosen = None
        self.walk = 1.0
        if self.i >= len(self.qs):
            ranked, pct = match_careers(self.prefs, self.bonus, self.skills)
            self.g.goto(CQResults(self.g, ranked, pct, self.prefs, self.skills, self.answers))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN:
            if pygame.K_1 <= e.key <= pygame.K_4:
                self.answer(e.key - pygame.K_1)
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE) and self.chosen is not None:
                self.next()

    def update(self, dt):
        super().update(dt)
        self.walk = max(0, self.walk - dt * 2.5)
        for t in self.toasts:
            t[1] -= dt
        self.toasts = [t for t in self.toasts if t[1] > 0]

    def draw(self, s):
        self.begin_draw()
        self.g.sky.draw(s, floaters=False)
        self.draw_track(s, "CAREER QUEST")
        self.home_btn(s)
        n = len(self.qs)
        x0, x1, ry = 50, W - 50, 210
        s.fill((226, 214, 244), (0, ry - 4, W, 30))
        for x in range(0, W, 40):
            s.fill((210, 160, 230), (x + int(self.t * 30) % 40, ry + 8, 20, 4))
        step = (x1 - x0) / (n - 1)
        for k in range(n):
            x = int(x0 + k * step)
            kind = self.qs[k]["kind"]
            col = (170, 70, 230) if kind == "p" else GOLD
            h_ = 44 if k >= self.i else 30
            s.fill(OUTLINE, (x - 13, ry - h_ - 2, 26, h_ + 2))
            s.fill(col if k >= self.i else DGREY, (x - 11, ry - h_, 22, h_))
            s.fill(BLACK, (x - 5, ry - 18, 10, 18))
            if kind == "t":
                text(s, "?", x, ry - h_ + 2, 13, OUTLINE, "center", False)
        pos = self.i - self.walk
        ax = int(x0 + max(0, pos) * step) - 30
        hop = -int(abs(math.sin(self.walk * math.pi)) * 30)
        s.blit(sprite(self.g.avatar, 3), (ax, ry - 100 + hop))
        text_outline(s, "CAREER QUEST", W // 2, 64, 26, YELLOW, px=2)
        text(s, "Door {} of {}  -  purple doors = about you, gold doors = quick skill check".format(min(self.i + 1, n), n),
             W // 2, 98, 13, WHITE, "center", False)
        for lbl, life, off in self.toasts:
            text_outline(s, lbl, W - 250, 130 + off - int((1.4 - life) * 20), 14, GREEN, px=2, align="left")
        if self.i >= n:
            return
        q = self.qs[self.i]
        fr = frame(s, (40, 252, W - 80, 82), color=OUTLINE, fill=CREAM)
        text(s, "SKILL CHECK" if q["kind"] == "t" else "ABOUT YOU", fr.x + 20, fr.y + 10, 12, (120, 40, 170), shadow=False)
        text_wrap(s, q["q"], fr.x + 20, fr.y + 30, fr.w - 40, 18, OUTLINE, line_h=22)
        for k, opt in enumerate(q["opts"]):
            label = opt[0] if q["kind"] == "p" else opt
            r = pygame.Rect(40, 350 + k * 60, W - 80, 50)
            col, fill = BLUE, PANEL
            if q["kind"] == "t" and self.chosen is not None:
                if k == q["ans"]:
                    col, fill = GREEN, (20, 60, 40)
                elif k == self.chosen:
                    col, fill = RED, (70, 16, 30)
            elif r.collidepoint(self.mouse):
                col = PINK
            frame(s, r, color=col, fill=fill)
            text(s, str(k + 1), r.x + 22, r.y + 13, 20, PINK)
            text(s, label, r.x + 58, r.y + 15, 17, WHITE)
            self.add_btn(r, lambda k=k: self.answer(k), sound=None)
        if q["kind"] == "t" and self.chosen is not None:
            ok = self.chosen == q["ans"]
            fr2 = frame(s, (40, 594, W - 300, 92), color=GREEN if ok else RED, fill=BLACK)
            text(s, "CORRECT!" if ok else "NOT QUITE.", fr2.x + 16, fr2.y + 12, 16, GREEN if ok else RED)
            text_wrap(s, q["expl"], fr2.x + 16, fr2.y + 38, fr2.w - 32, 14, WHITE, line_h=18)
            br = (W - 244, 614, 204, 50)
            button(s, br, "NEXT DOOR >", self.hot(br), size=15)
            self.add_btn(br, self.next)


def stars(n, ch="$"):
    return ch * n + "." * (5 - n)


class CQResults(State):
    track = CQ_TRACK

    def __init__(self, g, ranked, pct, prefs, skills, answers):
        super().__init__(g)
        self.ranked, self.pct, self.prefs, self.skills, self.answers = ranked, pct, prefs, skills, answers
        self.page = 0
        self.ib_rank = [c["key"] for c in ranked].index("ib") + 1
        tech = 100 * sum(skills.values()) / max(1, len(CQ_TECHNICAL))
        g.record("cq", tech, top=[c["name"] for c in ranked[:5]], ib_rank=self.ib_rank)
        g.cq_top = ranked[0]["name"]
        L = ["CAREER QUEST REPORT - {}".format(g.name), datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "",
             "YOUR TOP CAREER MATCHES"]
        for i, c in enumerate(ranked[:5]):
            r = c["r"]
            L += ["{}. {} ({:.0f}% match)".format(i + 1, c["name"], pct[c["key"]]), "   " + c["what"],
                  "   Pay {}  |  Work-life balance {}  |  Relationships {}  |  Technical {}  |  Stress {}".format(
                      r["pay"], 6 - r["hours"], r["people"], r["quant"], r["pressure"]) + "   (relative 1-5)",
                  "   Credential: " + c["cred"], "   Start at TCF: " + c["tcf"]]
        L += ["", "Investment banking ranked #{} of {} for you.".format(self.ib_rank, len(CAREERS)), "", "FULL RANKING"]
        L += ["  {:>2}. {} ({:.0f}%)".format(i + 1, c["name"], pct[c["key"]]) for i, c in enumerate(ranked)]
        L += ["", "YOUR ANSWERS"] + ["  Q: {}\n     A: {}".format(q, a) for q, a in answers]
        L += ["", "Ratings are relative and vary by firm, city and seniority. Check current Canadian salary surveys",
              "(e.g., Robert Half or Hays salary guides) and talk to people in each role."]
        g.save_report("careerquest", L)

    @property
    def stage(self):
        return "MATCHES" if self.page == 0 else "ALL ROLES"

    def enter(self):
        self.g.sfx.play("fanfare")

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.page = 1 - self.page

    def analysis(self):
        self.g.goto(AnalysisState(self.g, "cq", "CAREER QUEST", *career_analysis(self.g, self.ranked, self.pct, self.prefs, self.skills, self.ib_rank)))

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "CAREER QUEST")
        self.home_btn(s)
        if self.page == 0:
            text_outline(s, "YOUR TOP 5 CAREER MATCHES", W // 2, 62, 24, YELLOW, px=2)
            for i, c in enumerate(self.ranked[:5]):
                y = 98 + i * 104
                fr = frame(s, (24, y, 976, 96), color=PINK if i == 0 else BLUE)
                badge = pygame.Rect(fr.x + 12, y + 14, 40, 40)
                pygame.draw.rect(s, (170, 70, 230), badge, border_radius=8)
                text(s, str(i + 1), badge.centerx, badge.y + 8, 20, WHITE, "center")
                text(s, c["name"], fr.x + 64, y + 10, 17, PINK if i == 0 else WHITE)
                text(s, "{:.0f}% match".format(self.pct[c["key"]]), fr.x + 585, y + 12, 14, GREEN, "right", False)
                if c["key"] != "ib":
                    text(s, "OUTSIDE IB", fr.x + 585, y + 70, 11, PINK, "right", False)
                text_wrap(s, c["what"], fr.x + 64, y + 34, 500, 13, WHITE, line_h=16, max_lines=2)
                text(s, fit("Credential: " + c["cred"], 11, 420), fr.x + 64, y + 70, 11, CYAN, shadow=False)
                r = c["r"]
                items = [("PAY", r["pay"]), ("BALANCE", 6 - r["hours"]), ("RELATIONSHIPS", r["people"]),
                         ("TECHNICAL", r["quant"]), ("STRESS", r["pressure"])]
                for j, (lbl, v) in enumerate(items):
                    yy = y + 10 + j * 16
                    text(s, lbl, fr.x + 600, yy, 11, GREY, shadow=False)
                    for b in range(5):
                        col = (GOLD if lbl == "PAY" else (RED if lbl == "STRESS" else PINK)) if b < v else DGREY
                        s.fill(col, (fr.x + 730 + b * 22, yy + 2, 18, 10))
            text(s, "Investment banking ranked #{} of {} for you. Ratings are relative (1-5) and vary by firm & city.".format(
                self.ib_rank, len(CAREERS)), W // 2, 620, 12, GREY, "center", False)
            b1 = (24, 640, 230, 46)
            button(s, b1, "SEE ALL 20 ROLES", self.hot(b1), color=BLUE, size=13)
            self.add_btn(b1, lambda: setattr(self, "page", 1))
        else:
            text_outline(s, "ALL 20 FINANCE CAREERS - RANKED FOR YOU", W // 2, 62, 22, YELLOW, px=2)
            for i, c in enumerate(self.ranked):
                cx = 24 + (i // 10) * 492
                y = 100 + (i % 10) * 52
                fr = frame(s, (cx, y, 484, 46), color=PINK if c["key"] != "ib" else GOLD)
                text(s, "{:>2}. {}".format(i + 1, fit(c["name"], 14, 250)), fr.x + 12, y + 7, 14, WHITE, shadow=False)
                text(s, "{:.0f}%".format(self.pct[c["key"]]), fr.x + 320, y + 7, 13, GREEN, "right", False)
                r = c["r"]
                text(s, "pay {}  balance {}".format(stars(r["pay"]), stars(6 - r["hours"], "*")), fr.x + 12, y + 26, 11, GREY, shadow=False)
                text(s, "people {}".format(stars(r["people"], "*")), fr.x + 340, y + 26, 11, GREY, shadow=False)
            b1 = (24, 640, 230, 46)
            button(s, b1, "< TOP 5", self.hot(b1), color=BLUE, size=13)
            self.add_btn(b1, lambda: setattr(self, "page", 0))
        b3 = (268, 640, 398, 46)
        button(s, b3, "MAP OF FINANCE + LIGHTNING >", self.hot(b3), color=(170, 70, 230), size=13)
        self.add_btn(b3, lambda: self.g.goto(FinanceMapState(self.g, AREA_OF.get(self.ranked[0]["key"]), self)))
        b2 = (W - 344, 640, 320, 46)
        button(s, b2, "EMPIRICAL ANALYSIS >", self.hot(b2), size=15)
        self.add_btn(b2, self.analysis)



# ---------------------------------------------------------------- MAP OF FINANCE + LIGHTNING ROUNDS
#  Opened from the Career Quest results. Groups the 20 Career Quest roles into 7 broad areas,
#  explains each area, and tests its key terms in a timed lightning round (hearts, combos, speed bonus).
AREA_ORDER = ["IB", "ST", "AM", "PE", "QR", "CF", "WM"]
AREAS = {
    "IB": dict(
        name="INVESTMENT BANKING", short="Investment Banking", color=(255, 120, 190),
        tagline="Advise companies on their biggest moves.",
        what="Bankers advise companies and governments on mergers & acquisitions (M&A) and help them raise money by selling "
             "shares (IPOs) or bonds. The work comes in projects: pitch the client, model the deal, negotiate, close.",
        day="Building valuation models and pitch books, joining client calls and turning comments around fast - often late "
            "at night when a deal is live.",
        skills="Financial modelling, valuation, accuracy under pressure, stamina, polished communication.",
        ladder="Analyst -> Associate -> Vice President -> Director -> Managing Director",
        where="Capital-markets arms of the Big 5 banks, global banks' Toronto offices and independent advisory boutiques.",
        cred="Modelling skill matters most; the CFA is a plus, not a must.",
        quiz=[
            ("An IPO is...", ["A company's first sale of shares to the public", "A merger of two private firms", "A bond sold to the government", "An internal profit forecast"], 0,
             "Initial Public Offering: a private company lists on an exchange and sells shares to the public for the first time. Banks underwrite the deal and help set the price."),
            ("A 'pitch book' is...", ["A deck bankers use to win a client's business", "A trader's log of positions", "A company's annual report", "A list of rejected deals"], 0,
             "Before being hired, banks pitch ideas, valuations and possible buyers in a polished deck. Building these is a core job for junior bankers."),
            ("In M&A, an 'accretive' deal...", ["Raises the buyer's earnings per share", "Lowers the buyer's EPS", "Is paid fully in cash", "Needs regulator approval"], 0,
             "If the buyer's EPS rises after combining with the target, the deal is accretive; if it falls, it is dilutive. It's one of the first questions a board asks."),
            ("Enterprise value (EV) equals...", ["Equity value + debt - cash", "Revenue x 10", "Share price x dividends", "Assets - liabilities"], 0,
             "EV is what it costs to buy the whole business, including taking on its debt. That's why bankers compare companies on EV/EBITDA rather than just P/E."),
            ("A 'fairness opinion' is...", ["A bank's view that a deal price is fair to shareholders", "A court ruling on a merger", "A regulator's approval", "A credit rating"], 0,
             "Boards often ask a bank to confirm that a price is fair from a financial point of view. It helps protect directors when they recommend a deal."),
        ]),
    "ST": dict(
        name="SALES & TRADING", short="Sales & Trading", color=(255, 170, 90),
        tagline="Live in the markets, minute by minute.",
        what="Traders buy and sell stocks, bonds, currencies and derivatives for clients and manage the risk that creates. "
             "Salespeople bring trade ideas to institutional clients such as pension funds and asset managers.",
        day="In before the open for the morning meeting, then hours of fast decisions as news hits the screens. The day "
            "mostly ends with the closing bell.",
        skills="Quick mental math, calm under pressure, market intuition, clear communication, discipline with losses.",
        ladder="Analyst -> Associate -> Trader / Salesperson -> Desk Head",
        where="Trading floors of the Big 5 banks' capital-markets divisions, global banks and electronic market makers.",
        cred="Industry registration is usually required; the Canadian Securities Course and CFA both help.",
        quiz=[
            ("The 'bid-ask spread' is...", ["The gap between the best buy and sell prices", "A trader's daily profit", "The difference between two stocks", "A broker's commission cap"], 0,
             "Buyers bid, sellers ask. Market makers earn the spread for standing ready to trade - a tighter spread means a more liquid market."),
            ("A 'market maker'...", ["Constantly quotes prices to buy and sell", "Sets interest rates", "Approves IPOs", "Only trades for its own pension"], 0,
             "Market makers provide liquidity by quoting both sides. They earn the spread but must manage the inventory risk they end up holding."),
            ("Going 'short' a stock means...", ["Selling borrowed shares, hoping to buy back cheaper", "Holding it for under a day", "Buying a small position", "Selling all your shares"], 0,
             "Short sellers profit when prices fall. In theory losses are unlimited, because a stock can keep rising."),
            ("A 'basis point' (bp) is...", ["0.01%", "1%", "0.1%", "$1 per share"], 0,
             "100 bps = 1%. When the Bank of Canada hikes '25 bps', the rate rises by 0.25 percentage points. Desks quote rates and spreads in bps."),
            ("On a trading desk, 'flow' means...", ["Client orders the desk executes", "Cash flow from operations", "The speed of the data feed", "Overnight interest"], 0,
             "Flow trading means handling clients' buy and sell orders, rather than taking big bets with the bank's own money."),
        ]),
    "AM": dict(
        name="ASSET MANAGEMENT & RESEARCH", short="Asset Mgmt & Research", color=(176, 120, 255),
        tagline="Find the best investments - and own them.",
        what="Analysts research companies and industries; portfolio managers decide what to buy and how much. You invest "
             "money for mutual funds, ETFs, pensions and endowments - exactly what the TCF practises.",
        day="Reading filings, listening to earnings calls, updating models, meeting management teams and defending ideas "
            "in front of the investment committee.",
        skills="Curiosity, accounting, valuation, writing a clear thesis, independent thinking, patience.",
        ladder="Research Associate -> Analyst -> Senior Analyst -> Portfolio Manager -> Chief Investment Officer",
        where="Asset managers, bank-owned fund companies, insurers, hedge funds and Canada's large pension plans (e.g. CPP "
              "Investments, OTPP); sell-side research teams at the banks.",
        cred="The CFA charter is the gold standard here.",
        quiz=[
            ("The 'buy-side'...", ["Invests money (funds, pensions)", "Sells research and trading services", "Only buys bonds", "Works for regulators"], 0,
             "Sell-side = banks that sell research, trading and advice. Buy-side = asset managers, pensions and hedge funds who invest - and whom the sell-side serves."),
            ("'Alpha' is...", ["Return above a fair benchmark, after adjusting for risk", "The fund's total return", "The first stock you buy", "The management fee"], 0,
             "If the TSX rises 8% and your fund rises 10% with the same risk, you produced about 2% of alpha. Producing it consistently is very hard."),
            ("An analyst's 'price target' is...", ["Where they think the stock should trade in ~12 months", "The price they bought at", "The all-time high", "The IPO price"], 0,
             "Targets come from a valuation such as P/E, EV/EBITDA or a DCF. A target well above today's price supports a BUY rating."),
            ("'Tracking error' measures...", ["How much a fund's returns differ from its benchmark", "Mistakes in a spreadsheet", "Trading delays", "The fee charged"], 0,
             "High tracking error means the manager takes big active bets against the index; low tracking error means the fund behaves almost like the index."),
            ("An investment 'mandate' is...", ["The rules a client sets for how money is invested", "A government bond", "A stock split", "An analyst rating"], 0,
             "A mandate sets the asset class, benchmark, risk limits and restrictions - just like the TCF's IPS limits you trade within in this arcade."),
        ]),
    "PE": dict(
        name="PRIVATE EQUITY & VENTURE CAPITAL", short="Private Equity & VC", color=(96, 210, 160),
        tagline="Buy companies, make them better, sell them.",
        what="Private equity firms buy whole companies (often with borrowed money), work with management to improve them "
             "over 3-7 years, then sell. Venture capital funds back young startups for a stake, hoping a few become huge.",
        day="Screening deals, building LBO models, doing due diligence on a target, negotiating terms and sitting on the "
            "boards of companies the fund owns.",
        skills="Modelling, business judgment, negotiation and networking. Most people start in banking or consulting.",
        ladder="Analyst / Associate -> Senior Associate -> Vice President -> Principal -> Partner",
        where="PE and VC firms, plus the direct-investment teams of Canada's big pension funds - major global dealmakers.",
        cred="Banking or consulting experience usually comes first; an MBA is common for mid-career entry.",
        quiz=[
            ("A leveraged buyout (LBO) is...", ["Buying a company using mostly borrowed money", "A loan from a central bank", "A failed IPO", "A share buyback"], 0,
             "PE funds buy companies with a lot of debt, improve them, pay the debt down from cash flow and sell. Debt magnifies equity returns - and risk."),
            ("In a fund, the 'LPs' are...", ["The investors who commit capital", "The managers who pick deals", "The lawyers on a deal", "The companies bought"], 0,
             "Limited Partners (pensions, endowments) supply the money. The General Partner (the PE firm) runs the fund and earns fees plus a share of the profits."),
            ("'Carried interest' is...", ["The GP's share of fund profits (often 20%)", "Interest on a bank loan", "A tax refund", "Dividends paid to LPs"], 0,
             "The classic deal is '2 and 20': about a 2% yearly fee plus about 20% of profits above a hurdle rate, so the GP does well only if the LPs do."),
            ("In private equity, IRR is...", ["The annual return, accounting for when cash goes in and out", "Interest rate risk", "Total capital raised", "The index return rate"], 0,
             "Cash moves in and out at different times, so funds report IRR. Doubling your money in 2 years gives a far higher IRR than doubling it in 7."),
            ("Venture capital mostly invests in...", ["Early-stage, high-growth startups", "Mature utilities", "Government bonds", "Distressed real estate only"], 0,
             "VC funds expect most bets to fail and a few to return the whole fund, so they focus on the team, the market size and the growth potential."),
        ]),
    "QR": dict(
        name="QUANT & RISK MANAGEMENT", short="Quant & Risk", color=(110, 200, 255),
        tagline="Turn data and math into decisions.",
        what="Quants build mathematical models to price securities, design trading strategies or forecast returns. Risk "
             "managers measure how much a firm could lose and set limits so that one bad day can't sink it.",
        day="Writing code (Python, SQL, R), testing models on historical data, running stress tests and explaining the "
            "numbers to traders and executives.",
        skills="Statistics, programming, probability, skepticism about your own models, explaining complex ideas simply.",
        ladder="Analyst -> Quant / Risk Associate -> Senior Quant / Risk Manager -> Head of Risk -> Chief Risk Officer",
        where="Bank risk departments, regulators, pension funds, insurers, asset managers and quantitative hedge funds.",
        cred="The FRM or CFA; a math, statistics or computer-science background is a big advantage.",
        quiz=[
            ("Value at Risk (VaR) estimates...", ["A loss that should only be exceeded with small probability", "The largest loss possible, ever", "Expected annual return", "The value of risk-free bonds"], 0,
             "A 1-day 99% VaR of $1M means losses should exceed $1M on only about 1 day in 100. It says nothing about how bad those worst days get."),
            ("A 'stress test' asks...", ["How a portfolio would do in an extreme scenario", "How fast traders work", "Whether staff are burnt out", "How much a stock moved today"], 0,
             "Risk teams and regulators replay shocks like 2008 or a sudden 300 bp rate jump to check that the firm could survive them."),
            ("'Backtesting' a strategy means...", ["Running it on past data to see how it would have done", "Reversing a trade", "Auditing last year's costs", "Testing servers at night"], 0,
             "Backtests are essential but dangerous: tune a model too closely to the past ('overfitting') and it fails on new data."),
            ("A correlation of -1 means two assets...", ["Always move in opposite directions", "Always move together", "Are unrelated", "Have no risk"], 0,
             "Diversification works best with low or negative correlation. In a crisis many correlations jump toward +1 - just when you need them low."),
            ("The standard deviation of returns measures...", ["Volatility", "Profitability", "Liquidity", "Dividend growth"], 0,
             "It shows how widely returns scatter around their average. It's the denominator of the Sharpe ratio you saw in Portfolio Manager."),
        ]),
    "CF": dict(
        name="CORPORATE FINANCE & FP&A", short="Corporate Finance", color=(240, 210, 110),
        tagline="Be the finance brain inside a company.",
        what="Instead of advising or investing, you work inside one company: building the budget, forecasting results, "
             "deciding which projects get money, managing cash and debt (treasury) and evaluating acquisitions.",
        day="Month-end reporting, explaining variances, updating the forecast, preparing material for the CFO and the board, "
            "and partnering with sales and operations teams.",
        skills="Accounting, Excel modelling, business partnering, storytelling with numbers, organization.",
        ladder="Financial Analyst -> Senior Analyst -> Finance Manager -> Director -> VP Finance -> CFO",
        where="Every large company - retailers, tech firms, energy producers, telecoms, airlines - plus the public sector.",
        cred="The CPA is common; the CFA is valued in treasury and corporate development.",
        quiz=[
            ("FP&A stands for...", ["Financial Planning & Analysis", "Fixed Price & Assets", "Federal Pension & Annuities", "Fund Portfolio Allocation"], 0,
             "FP&A teams build the company's budget and forecasts, explain the gaps between plan and reality, and help leaders decide where to invest."),
            ("A 'variance analysis' compares...", ["Actual results to the budget or forecast", "Two stocks' volatility", "Debt to equity", "Competitors' prices"], 0,
             "If marketing spent 15% over budget, FP&A explains why and what it means for the year. It's the monthly heartbeat of corporate finance."),
            ("Working capital is...", ["Current assets minus current liabilities", "Total debt", "The CEO's budget", "Long-term investments"], 0,
             "It's the cash tied up in running the business day to day: inventory and receivables minus payables. Freeing it up is a quick way to boost cash flow."),
            ("A project with NPV > 0...", ["Should create value at the company's cost of capital", "Will lose money", "Pays back within a year", "Has no risk"], 0,
             "Net Present Value discounts future cash flows at the cost of capital. Positive NPV means the project earns more than investors require."),
            ("Corporate 'treasury' manages...", ["Cash, liquidity, debt and currency risk", "Payroll only", "Office supplies", "Marketing spend"], 0,
             "Treasury makes sure the company can always pay its bills, raises debt and hedges risks like the loonie or interest rates."),
        ]),
    "WM": dict(
        name="WEALTH MANAGEMENT", short="Wealth Management", color=(255, 150, 230),
        tagline="Guide people toward their life goals.",
        what="Advisors help individuals and families invest, plan for retirement, reduce taxes and pass on wealth. Private "
             "bankers serve high-net-worth clients with investing, lending and estate planning.",
        day="Client meetings, building financial plans, rebalancing portfolios, finding new clients and keeping up with "
            "tax and retirement rules.",
        skills="Building trust, listening, communication, investing knowledge, tax & retirement planning, entrepreneurship.",
        ladder="Associate -> Associate Advisor -> Advisor -> Senior Advisor / Portfolio Manager -> Branch Manager",
        where="Bank-owned wealth arms, independent advisory firms, private banks and family offices.",
        cred="CFP (financial planning) or CIM; licensing is required to sell investments.",
        quiz=[
            ("An advisor's 'fiduciary duty' means...", ["Putting the client's interests first", "Maximizing the firm's fees", "Guaranteeing returns", "Only buying bonds"], 0,
             "A fiduciary must act in the client's best interest. In wealth management, trust is the product."),
            ("Inside a TFSA, investments grow...", ["Tax-free, and withdrawals are tax-free", "Tax-deferred until age 71", "Only as cash", "With no contribution limit"], 0,
             "Tax-Free Savings Account: contributions aren't deductible, but growth and withdrawals are tax-free. Contribution room is limited each year."),
            ("An RRSP contribution is...", ["Tax-deductible now, taxed when withdrawn", "Taxed now, tax-free later", "Never taxed", "Only allowed after 65"], 0,
             "Registered Retirement Savings Plan: deduct contributions today and pay tax on withdrawal - ideally in retirement, at a lower tax rate."),
            ("A client's 'risk tolerance' is...", ["How much loss they can handle, financially and emotionally", "Their credit score", "The advisor's bonus", "The inflation forecast"], 0,
             "Advisors must 'know your client' (KYC): goals, time horizon and risk tolerance shape the right mix of investments."),
            ("Asset allocation is...", ["Splitting money among stocks, bonds, cash and other assets", "Picking one great stock", "Assigning office space", "Splitting fees between advisors"], 0,
             "The stock/bond/cash mix drives most of a portfolio's ups and downs over time - usually more than which individual securities you pick."),
        ]),
}
AREA_ROLES = {"IB": ["ib", "commercial"], "ST": ["snt"], "AM": ["er", "am", "pension", "esg", "rating"],
              "PE": ["pe", "vc", "re"], "QR": ["risk", "quant", "fintech", "public"],
              "CF": ["fpa", "corpdev", "treasury", "ir"], "WM": ["wealth"]}
AREA_OF = {k: a for a, ks in AREA_ROLES.items() for k in ks}
AREA_TRACK = ["MAP", "LIGHTNING", "SCORE"]
AREA_SECTIONS = [("WHAT YOU'D DO", "what"), ("A TYPICAL DAY", "day"), ("SKILLS TO BUILD", "skills"),
                 ("CAREER LADDER", "ladder"), ("WHERE IN CANADA", "where"), ("CREDENTIALS", "cred")]
LR_TIME = 12.0


def area_sections(s, a, x, y, w):
    for lbl, key in AREA_SECTIONS:
        text(s, lbl, x, y, 12, CYAN, shadow=False)
        y = text_wrap(s, a[key], x, y + 15, w, 12, WHITE, line_h=15) + 8
    return y


class FinanceMapState(State):
    track, stage = AREA_TRACK, "MAP"

    def __init__(self, g, sel=None, results=None):
        super().__init__(g)
        self.sel = sel or AREA_ORDER[0]
        if results is not None:
            g.area_results = results
        self.results = getattr(g, "area_results", None)
        self.rank = {c["key"]: i + 1 for i, c in enumerate(self.results.ranked)} if self.results else {}

    def pick(self, k):
        self.sel = k

    def back(self):
        if self.results:
            self.g.goto(self.results)
        else:
            self.g.to_hub()

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN:
            i = AREA_ORDER.index(self.sel)
            if e.key in (pygame.K_UP, pygame.K_DOWN):
                self.sel = AREA_ORDER[(i + (1 if e.key == pygame.K_DOWN else -1)) % len(AREA_ORDER)]
                self.g.sfx.play("blip")
            elif e.key == pygame.K_RETURN:
                self.g.goto(LightningState(self.g, self.sel))

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "CAREER QUEST")
        self.home_btn(s)
        text_outline(s, "THE MAP OF FINANCE", W // 2, 62, 24, YELLOW, px=2)
        text(s, "Your 20 Career Quest roles, grouped into 7 areas. Explore one, then beat its lightning round.",
             W // 2, 96, 13, WHITE, "center")
        for i, k in enumerate(AREA_ORDER):
            a = AREAS[k]
            r = pygame.Rect(24, 122 + i * 70, 300, 62)
            on = k == self.sel
            frame(s, r, color=a["color"] if on else (BLUE2 if r.collidepoint(self.mouse) else BLUE), fill=(70, 22, 80) if on else PANEL)
            pygame.draw.rect(s, a["color"], (r.x + 12, r.y + 12, 8, r.h - 24))
            text(s, a["short"], r.x + 30, r.y + 12, 14, WHITE)
            text(s, fit(a["tagline"], 11, r.w - 46), r.x + 30, r.y + 36, 11, GREY, shadow=False)
            if self.rank:
                best = min(self.rank[c] for c in AREA_ROLES[k])
                text(s, "#{}".format(best), r.right - 14, r.y + 13, 12, a["color"], "right", False)
            if k in self.g.lr_cleared:
                heart(s, r.right - 30, r.y + 36, 2)
            self.add_btn(r, lambda k=k: self.pick(k), sound="blip")
        a = AREAS[self.sel]
        fr = frame(s, (340, 122, 660, 496), color=a["color"], title=a["name"])
        text(s, a["tagline"], fr.x + 16, fr.y + 18, 15, YELLOW)
        y = area_sections(s, a, fr.x + 16, fr.y + 44, fr.w - 32)
        roles = [CAREER_BY[c]["name"] + (" (#{})".format(self.rank[c]) if self.rank else "") for c in AREA_ROLES[self.sel]]
        text(s, "ROLES IN CAREER QUEST" + (" (your rank)" if self.rank else ""), fr.x + 16, y, 12, PINK, shadow=False)
        text_wrap(s, ", ".join(roles), fr.x + 16, y + 15, fr.w - 32, 12, WHITE, line_h=15, max_lines=3)
        b1, b2 = (24, 634, 220, 50), (W - 404, 634, 380, 50)
        button(s, b1, "< MY MATCHES" if self.results else "< ARCADE", self.hot(b1), color=BLUE, size=14)
        button(s, b2, "LIGHTNING: " + a["short"].upper() + " >", self.hot(b2), size=13)
        self.add_btn(b1, self.back)
        self.add_btn(b2, lambda: self.g.goto(LightningState(self.g, self.sel)))
        text(s, "#n = your best-ranked role here", 260, 642, 11, GREY, shadow=False)
        text(s, "Hearts = rounds played", 260, 660, 11, GREY, shadow=False)


class LightningState(State):
    track, stage = AREA_TRACK, "LIGHTNING"

    def __init__(self, g, code):
        super().__init__(g)
        self.code = code
        pool = list(AREAS[code]["quiz"])
        g.rng.shuffle(pool)
        self.qs = []
        for q, opts, ans, expl in pool:
            order = list(range(len(opts)))
            g.rng.shuffle(order)
            self.qs.append(dict(q=q, opts=[opts[k] for k in order], ans=order.index(ans), expl=expl))
        self.i, self.chosen, self.right = 0, None, 0
        self.hearts, self.combo, self.points = 3, 0, 0
        self.left = LR_TIME
        self.log = []
        self.pop = None

    def enter(self):
        self.g.sfx.play("start")

    def update(self, dt):
        super().update(dt)
        if self.chosen is None:
            self.left -= dt
            if self.left <= 0:
                self.left = 0
                self.answer(-1)

    def answer(self, k):
        if self.chosen is not None:
            return
        self.chosen = k
        q = self.qs[self.i]
        if k == q["ans"]:
            self.right += 1
            self.combo += 1
            mult = min(2.0, 1 + 0.5 * (self.combo - 1))
            gain = int((100 + 50 * self.left / LR_TIME) * mult)
            self.points += gain
            self.pop = ("+{}".format(gain) + ("   COMBO x{:g}".format(mult) if mult > 1 else ""), GREEN, self.t)
            self.g.sfx.play("good")
        else:
            self.combo = 0
            self.hearts -= 1
            self.pop = ("TIME'S UP!  -1 HEART" if k < 0 else "-1 HEART", RED, self.t)
            self.g.sfx.play("bad")
        self.log.append((q, k))

    def next(self):
        if self.chosen is None:
            return
        self.i += 1
        self.chosen = None
        self.left = LR_TIME
        if self.hearts <= 0 or self.i >= len(self.qs):
            max_pts = sum(150 * min(2.0, 1 + 0.5 * c) for c in range(len(self.qs)))
            score = 100 * self.points / max_pts
            self.g.record("lr", score, area=AREAS[self.code]["short"], correct=self.right)
            self.g.lr_cleared.add(self.code)
            self.g.goto(LightningEndState(self.g, self.code, self.points, score, self.right, len(self.qs), self.log, self.hearts))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN:
            if pygame.K_1 <= e.key <= pygame.K_4:
                self.answer(e.key - pygame.K_1)
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.next()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "CAREER QUEST")
        self.home_btn(s)
        if self.i >= len(self.qs):
            return
        a = AREAS[self.code]
        q = self.qs[self.i]
        for h in range(3):
            heart(s, 36 + h * 26, 66, 3, PINK if h < self.hearts else DGREY)
        if self.combo >= 2:
            text(s, "COMBO x{}".format(self.combo), 124, 66, 13, YELLOW if int(self.t * 4) % 2 else GOLD)
        text(s, "LIGHTNING ROUND - {}  ({}/{})".format(a["short"].upper(), self.i + 1, len(self.qs)), W // 2, 66, 14, a["color"], "center")
        text(s, "PTS {}".format(self.points), W - 124, 68, 14, GOLD, "right")
        fr = frame(s, (70, 96, W - 140, 74), color=a["color"])
        text_wrap(s, q["q"], fr.x + 24, fr.y + 16, fr.w - 120, 18, WHITE, max_lines=2)
        s.blit(sprite(self.g.avatar, 3), (fr.right - 74, fr.y + 10 + int(math.sin(self.t * 5) * 3)))
        frac = self.left / LR_TIME
        bar(s, (70, 180, W - 140, 12), frac, GREEN if frac > 0.5 else (GOLD if frac > 0.25 else RED))
        for k, opt in enumerate(q["opts"]):
            r = pygame.Rect(70, 204 + k * 56, W - 140, 46)
            col, fill = BLUE, PANEL
            if self.chosen is not None:
                if k == q["ans"]:
                    col, fill = GREEN, (20, 60, 40)
                elif k == self.chosen:
                    col, fill = RED, (70, 16, 30)
            elif r.collidepoint(self.mouse):
                col = PINK
            frame(s, r, color=col, fill=fill)
            text(s, str(k + 1), r.x + 24, r.y + 11, 20, PINK)
            text(s, opt, r.x + 60, r.y + 13, 16, WHITE)
            self.add_btn(r, lambda k=k: self.answer(k), sound=None)
        if self.chosen is not None:
            ok = self.chosen == q["ans"]
            fr2 = frame(s, (70, 434, W - 140, 190), color=GREEN if ok else RED, fill=BLACK, title="EXPLANATION")
            text(s, "CORRECT!" if ok else ("TIME'S UP." if self.chosen < 0 else "NOT QUITE."), fr2.x + 20, fr2.y + 16, 18, GREEN if ok else RED)
            text(s, "Answer: " + q["opts"][q["ans"]], fr2.x + 200, fr2.y + 18, 14, GREEN, shadow=False)
            text(s, "WHY:", fr2.x + 20, fr2.y + 52, 13, PINK, shadow=False)
            text_wrap(s, q["expl"], fr2.x + 70, fr2.y + 52, fr2.w - 100, 13, WHITE)
            last = self.i == len(self.qs) - 1 or self.hearts <= 0
            br = (W // 2 - 110, 636, 220, 46)
            button(s, br, "SEE SCORE >" if last else "NEXT >", self.hot(br), size=16)
            self.add_btn(br, self.next)
        else:
            text(s, "Answer fast for bonus points - streaks multiply your score!  Press 1-4 or click.", W // 2, 452, 13, GREY, "center")
        if self.pop and self.t - self.pop[2] < 1.2:
            dy = int((self.t - self.pop[2]) * 40)
            text_outline(s, self.pop[0], W // 2, 392 - dy, 22, self.pop[1], px=2)


class LightningEndState(State):
    track, stage = AREA_TRACK, "SCORE"

    def __init__(self, g, code, points, score, right, n, log, hearts):
        super().__init__(g)
        self.code, self.points, self.score, self.right, self.n, self.log, self.hearts = code, points, score, right, n, log, hearts

    def enter(self):
        self.g.sfx.play("fanfare" if self.hearts > 0 else "bad")

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "CAREER QUEST")
        a = AREAS[self.code]
        clear = self.hearts > 0
        text_outline(s, "ROUND CLEAR!" if clear else "GAME OVER", W // 2, 66, 32, YELLOW if clear else RED, px=3)
        gr, title = grade_for(self.score)
        text(s, "{}  -  {}/{} correct  -  {} points  -  grade {} ({})".format(
            a["short"], self.right, self.n, self.points, gr, title), W // 2, 112, 14, PINK, "center")
        s.blit(sprite(self.g.avatar, 4), (W - 130, 62 - int(abs(math.sin(self.t * 6)) * (12 if clear else 0))))
        fr = frame(s, (40, 146, W - 80, 470), color=a["color"], title="REVIEW - READ THE ONES YOU MISSED")
        y = fr.y + 20
        for q, k in self.log:
            ok = k == q["ans"]
            text(s, ("OK  " if ok else "X   ") + fit(q["q"], 13, fr.w - 80), fr.x + 16, y, 13, GREEN if ok else RED, shadow=False)
            text(s, "-> " + q["opts"][q["ans"]], fr.x + 50, y + 18, 12, WHITE, shadow=False)
            if ok:
                y += 46
            else:
                y = text_wrap(s, q["expl"], fr.x + 50, y + 36, fr.w - 90, 11, GREY, line_h=14, max_lines=3) + 12
        if len(self.log) < self.n:
            text(s, "Out of hearts with {} question(s) left - try again to see them all!".format(self.n - len(self.log)),
                 fr.x + 16, y + 6, 13, GOLD, shadow=False)
        b1, b2, b3 = (40, 630, 220, 50), (W // 2 - 140, 630, 280, 50), (W - 260, 630, 220, 50)
        button(s, b1, "TRY AGAIN", self.hot(b1), color=(170, 70, 230), size=14)
        button(s, b2, "MAP OF FINANCE", self.hot(b2), color=BLUE, size=14)
        button(s, b3, "BACK TO ARCADE", self.hot(b3), size=14)
        self.add_btn(b1, lambda: self.g.goto(LightningState(self.g, self.code)))
        self.add_btn(b2, lambda: self.g.goto(FinanceMapState(self.g, self.code)))
        self.add_btn(b3, self.g.to_hub)


def career_analysis(g, ranked, pct, prefs, skills, ib_rank):
    top = sorted(TRAITS, key=lambda t: -prefs[t])
    low = sorted(TRAITS, key=lambda t: prefs[t])
    n_t = sum(skills.values())
    out_ib = sum(1 for c in ranked[:5] if c["key"] != "ib")
    stats = [("Strongest preferences", ", ".join(TRAIT_LABEL[t] for t in top[:2]), "From your answers"),
             ("Least important to you", TRAIT_LABEL[low[0]], ""),
             ("Skill checks passed", "{}/{}".format(n_t, len(CQ_TECHNICAL)), ", ".join(SKILL_LABEL[k] for k, v in skills.items() if v) or "none yet"),
             ("Top match", ranked[0]["name"], "{:.0f}% match".format(pct[ranked[0]["key"]])),
             ("Top-5 matches outside IB", "{}/5".format(out_ib), "Most finance careers are NOT banking"),
             ("Investment banking rank", "#{} of {}".format(ib_rank, len(CAREERS)), "")]
    avg_pay = sum(c["r"]["pay"] for c in ranked[:5]) / 5
    avg_bal = sum(6 - c["r"]["hours"] for c in ranked[:5]) / 5
    stats.append(("Your top 5: avg pay / balance", "{:.1f} / {:.1f}".format(avg_pay, avg_bal), "Relative 1-5 scales"))
    findings = ["Your answers point most strongly to {} and {}. Your top match, {}, rates {}/5 on relationships and {}/5 on work-life balance.".format(
        TRAIT_LABEL[top[0]].lower(), TRAIT_LABEL[top[1]].lower(), ranked[0]["name"], ranked[0]["r"]["people"], 6 - ranked[0]["r"]["hours"])]
    findings.append("The trade-off is real: across all 20 roles, the highest-paying ones (IB, private equity, trading, quant) also tend to have the longest hours or "
                    "the most stress. Your top 5 average {:.1f}/5 on pay and {:.1f}/5 on balance.".format(avg_pay, avg_bal))
    findings.append("{} of your top 5 careers are outside investment banking - roles many TCF analysts never hear about in recruiting season.".format(out_ib))
    weak = [SKILL_LABEL[k] for k, v in skills.items() if not v]
    if weak:
        findings.append("Skill gaps to work on: {}. These are learnable - and several of your matches rely on them.".format(", ".join(weak)))
    actions = ["Book coffee chats with 2 people working in {} and {} (TCF alumni and LinkedIn are a great start). Ask about their hours, pay and a typical day.".format(
        ranked[0]["name"], ranked[1]["name"]),
        "At TCF, start building proof now: " + ranked[0]["tcf"],
        "Look into the credential for your top match ({}) and when you can start it.".format(ranked[0]["cred"]),
        "Check current Canadian salary surveys for your top 3 roles and compare them with the hours involved before recruiting season."]
    return stats, findings[:4], actions


# ================================================================== STATS OVERLAY (Time Machine + Portfolio Manager)
SHORT_LABEL = {"rate": "BoC rate", "y10": "10Y GoC yield", "cpi": "CPI inflation", "oil": "WTI oil", "gas": "Natural gas",
               "gold": "Gold", "copper": "Copper", "cad": "CAD in US$", "fed": "US Fed rate", "unemp": "Unemployment",
               "gdp": "Real GDP (ann.)", "tsx12": "TSX last 12m"}


def stats_seen(g):
    st = g.state
    if isinstance(st, (TMResults, PMResults)):
        return 4
    return g.pf.t if g.pf else 0


def draw_stats_overlay(g, s):
    scn = g.scn
    t = stats_seen(g)
    shade = pygame.Surface((W, H), pygame.SRCALPHA)
    shade.fill((10, 0, 20, 225))
    s.blit(shade, (0, 0))
    fr = frame(s, (16, 60, W - 32, H - 72), color=PINK, fill=BLACK, title="MARKET FILE - EVERYTHING YOU'VE SEEN SO FAR", title_color=PINK)
    g.stats_close = pygame.Rect(fr.right - 120, fr.y + 12, 104, 30)
    button(s, g.stats_close, "CLOSE (S)", g.state.hot(g.stats_close), size=12)
    # macro table
    lx, ly = fr.x + 16, fr.y + 22
    text(s, "MACRO DASHBOARD (latest data published at each date)", lx, ly, 13, CYAN, shadow=False)
    cols = ["START"] + ["Q{}".format(i) for i in range(1, t + 1)]
    cw = 66
    for j, c in enumerate(cols):
        text(s, c, lx + 170 + j * cw + cw - 6, ly + 22, 12, PINK, "right", False)
    for i, (k, _, f, _) in enumerate(MACRO_FIELDS):
        y = ly + 42 + i * 22
        if i % 2 == 0:
            s.fill((34, 12, 52), (lx - 4, y - 2, 170 + cw * len(cols) + 8, 21))
        text(s, SHORT_LABEL[k], lx, y, 12, WHITE, shadow=False)
        for j in range(len(cols)):
            v = scn.macro[j].get(k)
            if v is not None:
                text(s, f.format(v), lx + 170 + j * cw + cw - 6, y, 12, WHITE, "right", False)
    # sector returns so far
    y0 = ly + 42 + len(MACRO_FIELDS) * 22 + 12
    if t > 0:
        text(s, "SECTOR RETURNS SO FAR (TSX {:+.1f}%)".format((math.prod(1 + r for r in scn.tsx_r[:t]) - 1) * 100), lx, y0, 13, CYAN, shadow=False)
        sr = {sec: math.prod(1 + r for r in scn.sector_r[sec][:t]) - 1 for sec in SECTORS}
        for i, sec in enumerate(sorted(SECTORS, key=lambda k: -sr[k])):
            cx, cy = lx + (i % 2) * 250, y0 + 22 + (i // 2) * 20
            text(s, sec, cx, cy, 12, SECTOR_COLOR[sec], shadow=False)
            text(s, fmt_pct(sr[sec], 0), cx + 220, cy, 12, GREEN if sr[sec] >= 0 else RED, "right", False)
    else:
        text(s, "TSX SECTOR WEIGHTS (at this date)", lx, y0, 13, CYAN, shadow=False)
        for i, sec in enumerate(sorted(SECTORS, key=lambda k: -scn.bench_w[k])):
            cx, cy = lx + (i % 2) * 250, y0 + 22 + (i // 2) * 20
            text(s, sec, cx, cy, 12, SECTOR_COLOR[sec], shadow=False)
            text(s, "{:.0f}%".format(scn.bench_w[sec] * 100), cx + 220, cy, 12, WHITE, "right", False)
    # headlines
    rx, ry = fr.x + 540, fr.y + 46
    text(s, "HEADLINES", rx, fr.y + 22, 13, CYAN, shadow=False)
    y = ry
    for period in range(t, -1, -1):
        if y > fr.y + 330:
            break
        text(s, "START" if period == 0 else "DURING Q{}".format(period), rx, y, 11, PINK, shadow=False)
        y += 16
        for h_ in scn.news[period]:
            y = text_wrap(s, "- " + h_, rx, y, fr.right - rx - 20, 12, WHITE, line_h=15, max_lines=2) + 2
            if y > fr.y + 330:
                break
        y += 6
    # portfolio
    py_ = fr.y + 350
    text(s, "YOUR PORTFOLIO", rx, py_, 13, CYAN, shadow=False)
    pf = g.pf
    if pf is None:
        picks = getattr(g.state, "sel", None) or g.picks
        text_wrap(s, "Not invested yet. Picks so far: " + (", ".join(picks) if picks else "none"), rx, py_ + 22, fr.right - rx - 20, 12, GREY)
    else:
        V = pf.value()
        bret = math.prod(1 + r for r in scn.tsx_r[:pf.t]) - 1
        text(s, "Value {}   You {}   TSX {}   Cash {:.0f}%".format(fmt_money(V), fmt_pct(V / pf.values[0] - 1), fmt_pct(bret), 100 * pf.cash / V),
             rx, py_ + 20, 12, WHITE, shadow=False)
        y = py_ + 42
        for c in sorted(pf.sh, key=lambda c: -pf.pos_value(c)):
            p, cost = pf.price(c), pf.cost[c]
            text(s, fit(g.disp(scn.by_code[c]), 12, 210), rx, y, 12, SECTOR_COLOR[scn.by_code[c].sector], shadow=False)
            text(s, "{:.0f}%".format(100 * pf.pos_value(c) / V), rx + 270, y, 12, WHITE, "right", False)
            text(s, fmt_pct(p / cost - 1, 0) + " vs cost", fr.right - 24, y, 12, GREEN if p >= cost else RED, "right", False)
            y += 18
            if y > fr.bottom - 20:
                break


def stats_button(state, s):
    if state.track in (TM_TRACK, PM_TRACK):
        r = (W - 224, 64, 104, 28)
        button(s, r, "STATS (S)", state.hot(r), color=(170, 70, 230), size=11)
        state.add_btn(r, lambda: setattr(state.g, "stats_open", True))


# ================================================================== SAVED REPORTS VIEWER
class ReportsState(State):
    def enter(self):
        d = self.g.user_dir()
        try:
            self.files = sorted([f for f in os.listdir(d) if f.endswith(".txt")], key=lambda f: os.path.getmtime(os.path.join(d, f)), reverse=True)
        except OSError:
            self.files = []
        self.sel = 0
        self.scroll = 0
        self.lscroll = 0
        self.lines = []
        self.load()

    def load(self):
        self.lines = []
        self.scroll = 0
        if self.files:
            try:
                with open(os.path.join(self.g.user_dir(), self.files[self.sel]), encoding="utf-8") as f:
                    raw = f.read()
                for ln in raw.split("\n"):
                    self.lines += wrap(ln, 12, 600) or [""]
            except OSError:
                self.lines = ["(could not open this report)"]

    def pick(self, i):
        self.sel = i
        self.load()

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.MOUSEWHEEL:
            if self.mouse[0] > 330:
                self.scroll = max(0, min(max(0, len(self.lines) - 30), self.scroll - e.y * 3))
            else:
                self.lscroll = max(0, min(max(0, len(self.files) - 24), self.lscroll - e.y))
        elif e.type == pygame.KEYDOWN and e.key in (pygame.K_DOWN, pygame.K_PAGEDOWN):
            self.scroll = min(max(0, len(self.lines) - 30), self.scroll + (25 if e.key == pygame.K_PAGEDOWN else 3))
        elif e.type == pygame.KEYDOWN and e.key in (pygame.K_UP, pygame.K_PAGEUP):
            self.scroll = max(0, self.scroll - (25 if e.key == pygame.K_PAGEUP else 3))

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "MY SAVED REPORTS")
        text_outline(s, "MY SAVED REPORTS", W // 2, 62, 24, YELLOW, px=2)
        fr = frame(s, (16, 100, 300, 530), color=BLUE, title="REPORTS (newest first)")
        if not self.files:
            text_wrap(s, "No reports yet. Finish any game to save one.", fr.x + 14, fr.y + 22, fr.w - 28, 13, GREY)
        for i, fn in enumerate(self.files[self.lscroll:self.lscroll + 24]):
            k = i + self.lscroll
            r = pygame.Rect(fr.x + 8, fr.y + 16 + i * 21, fr.w - 16, 20)
            if k == self.sel:
                pygame.draw.rect(s, (90, 30, 90), r, border_radius=4)
            elif r.collidepoint(self.mouse):
                pygame.draw.rect(s, (60, 24, 84), r, border_radius=4)
            text(s, fit(fn.replace(".txt", ""), 11, r.w - 8), r.x + 4, r.y + 3, 11, WHITE, shadow=False)
            self.add_btn(r, lambda k=k: self.pick(k), sound="blip")
        fr2 = frame(s, (330, 100, 678, 530), color=PINK, fill=BLACK, title=self.files[self.sel] if self.files else "REPORT", title_color=PINK)
        for i, ln in enumerate(self.lines[self.scroll:self.scroll + 30]):
            text(s, ln, fr2.x + 14, fr2.y + 16 + i * 16.8, 12, WHITE, shadow=False)
        if len(self.lines) > 30:
            frac = self.scroll / max(1, len(self.lines) - 30)
            s.fill(DGREY, (fr2.right - 10, fr2.y + 14, 4, fr2.h - 28))
            s.fill(PINK, (fr2.right - 11, fr2.y + 14 + int(frac * (fr2.h - 60)), 6, 32))
        text(s, "Scroll with the mouse wheel or arrow keys.", 330, 640, 12, GREY, shadow=False)
        br = (W - 254, 640, 230, 46)
        button(s, br, "BACK TO ARCADE", self.hot(br), size=14)
        self.add_btn(br, self.g.to_hub)


# ================================================================== INTERVIEW PREP
# (category, question, [correct first + 3 wrong of similar length], explanation)
IV_BANK = [
    ("Accounting", "Walk me through how the three financial statements link together.",
     ["Net income flows to cash flow and retained earnings; cash flows to the balance sheet",
      "Revenue flows to the balance sheet, then to cash flow, and finally to net income",
      "The balance sheet feeds revenue, and the cash flow statement feeds income taxes",
      "Each statement is independent; they only connect through the notes to the accounts"],
     "Net income starts the cash flow statement and adds to retained earnings; the ending cash balance from the cash flow statement becomes cash on the balance sheet."),
    ("Accounting", "Depreciation rises by $10 and the tax rate is 25%. What happens?",
     ["Net income -$7.50, cash +$2.50, PP&E -$10, equity -$7.50", "Net income -$10, cash -$10, PP&E -$10, equity -$10",
      "Net income -$7.50, cash -$7.50, PP&E unchanged, debt +$2.50", "Net income +$2.50, cash +$10, PP&E +$10, equity +$2.50"],
     "Pre-tax income falls $10, so net income falls $7.50. Depreciation is non-cash, so add back $10: cash rises $2.50 (the tax saving). PP&E falls $10; assets fall $7.50 = equity falls $7.50."),
    ("Accounting", "A company buys $100 of inventory with cash and hasn't sold it yet. Effect?",
     ["Cash -$100 and inventory +$100; no effect on net income yet", "Net income -$100 and cash -$100 in the same period",
      "Cash -$100, inventory +$100 and net income -$100 as well", "No effect on any statement until the goods are sold"],
     "Inventory is an asset until it's sold. Cash turns into inventory; the cost only hits the income statement (as COGS) when the goods are sold."),
    ("Accounting", "How can a profitable company run out of cash?",
     ["Profit can be tied up in receivables, inventory or heavy capex", "Profitable companies are not allowed to borrow money from banks",
      "Net income always equals cash, so this can never actually happen", "Taxes must be paid in full before any revenue can be recognized"],
     "Accrual profit isn't cash. Fast growth can absorb cash in working capital and investment - a classic reason growing firms need financing."),
    ("Accounting", "Which item is NOT a non-cash charge added back in operating cash flow?",
     ["Dividends paid to shareholders", "Depreciation and amortization", "Stock-based compensation expense", "Impairment of goodwill"],
     "Dividends are a financing cash outflow, not an expense. The other three reduce net income without using cash, so they're added back."),
    ("Accounting", "What is working capital?",
     ["Current assets minus current liabilities", "Total assets minus total liabilities", "Cash plus long-term investments held", "Revenue minus cost of goods sold"],
     "Working capital measures short-term liquidity. Rising working capital uses cash; falling working capital releases it."),
    ("Accounting", "A company issues $100 of new debt. What is the immediate effect?",
     ["Cash +$100 and debt +$100; the income statement is unchanged", "Cash +$100 and net income +$100 for the current period",
      "Debt +$100 and shareholders' equity -$100 on the balance sheet", "Cash -$100 and debt +$100 on the balance sheet"],
     "Borrowing isn't income. Both sides of the balance sheet grow by $100; interest expense only appears later."),
    ("Accounting", "What does goodwill on a balance sheet represent?",
     ["The price paid above the fair value of net assets acquired", "The value of a brand the company built up on its own",
      "Cash set aside to pay for future acquisitions", "Customer loyalty measured by repeat purchase rates"],
     "Goodwill only arises in acquisitions. It's tested for impairment - a large write-down can signal the company overpaid."),
    ("Accounting", "Deferred revenue is...",
     ["Cash received for goods or services not yet delivered", "Revenue earned but not yet collected from customers",
      "Revenue from sales the company expects to make next year", "Income from investments the company holds long term"],
     "It's a liability: the company owes the customer the product. Subscription businesses often carry large deferred revenue."),
    ("Accounting", "Why is EBITDA so widely used?",
     ["It approximates operating cash profit before capital structure", "It is required by IFRS on the face of every income statement",
      "It includes capex, so it equals free cash flow to the firm", "It is after interest, so it reflects the company's leverage"],
     "EBITDA lets you compare operations across firms with different debt and depreciation - but it ignores capex and working capital."),
    ("Valuation", "Walk me through a DCF in one sentence.",
     ["Project free cash flows, discount them at WACC, and add a terminal value", "Multiply this year's earnings by the average P/E of comparable firms",
      "Add up book value per share and the present value of future dividends", "Multiply last year's revenue by the sector's average EV/Sales multiple"],
     "A DCF values the business on its own cash flows: forecast unlevered FCF, discount at WACC, add a discounted terminal value, then bridge EV to equity value."),
    ("Valuation", "Which discount rate do you use for unlevered free cash flow?",
     ["WACC", "Cost of equity", "Cost of debt", "Risk-free rate"],
     "Unlevered FCF belongs to all capital providers, so it's discounted at the weighted average cost of capital. Levered FCF uses the cost of equity."),
    ("Valuation", "All else equal, what increases WACC?",
     ["A higher beta, which raises the cost of equity", "A lower risk-free rate on government bonds", "A higher tax rate that shields more interest", "A lower equity risk premium in the market"],
     "Cost of equity = risk-free rate + beta x equity risk premium. A higher beta means more risk, so investors demand more return."),
    ("Valuation", "How do enterprise value and equity value relate?",
     ["EV = equity value + debt - cash: value to all capital providers", "EV = equity value - debt + cash: value to shareholders only",
      "EV = equity value x (1 + tax rate) for all capital providers", "EV and equity value are always equal for public companies"],
     "Equity value is what shareholders own; EV is the value of the whole operating business, regardless of how it's financed."),
    ("Valuation", "In a typical DCF, the terminal value is...",
     ["A large share of total value, often more than half", "A small share of total value, usually under 10%",
      "Only the value of the company's physical assets", "The book value of equity at the end of the forecast"],
     "Because it captures all cash flows beyond the forecast, terminal value usually dominates - so check your growth and multiple assumptions carefully."),
    ("Valuation", "What is the Gordon growth formula for terminal value?",
     ["Final-year FCF x (1 + g) / (WACC - g)", "Final-year FCF x (WACC - g) / (1 + g)", "Final-year FCF / (WACC + g) x (1 - g)", "Final-year FCF x WACC / (1 + WACC)"],
     "It values a cash flow growing forever at rate g. The long-term growth rate should stay below long-run nominal GDP growth."),
    ("Valuation", "Which three methods usually appear on a valuation 'football field'?",
     ["DCF, trading comparables and precedent transactions", "DCF, dividend yield and price-to-book value only",
      "Book value, liquidation value and replacement cost", "P/E, PEG and EV/Sales for every single company"],
     "Showing several methods side by side gives a valuation range instead of one false-precision number."),
    ("Valuation", "Why do precedent transactions often imply higher values than trading comps?",
     ["Buyers pay a control premium to acquire the whole company", "Precedent deals always happen at stock-market peaks",
      "Trading comparables ignore the target company's debt", "Precedent transactions exclude synergies by rule"],
     "Acquirers pay extra for control and expected synergies, so deal multiples usually sit above where the stock trades."),
    ("Valuation", "If interest rates rise, a company's DCF value usually...",
     ["Falls, because the discount rate goes up", "Rises, because cash flows grow faster", "Stays the same, since cash is unchanged", "Rises, because terminal value grows"],
     "Higher risk-free rates raise WACC, which shrinks the present value of future cash flows - especially distant ones."),
    ("Valuation", "Why use the mid-year convention in a DCF?",
     ["Cash flows arrive through the year, not all at year-end", "It makes the terminal value larger by assumption",
      "It removes the need to estimate a discount rate", "Regulators require it for every public company"],
     "Discounting by half a year less reflects cash arriving evenly through each year, slightly raising the value."),
    ("Deals", "What makes a company a good LBO candidate?",
     ["Stable cash flows, low capex needs and room to add debt", "Fast growth with negative cash flow and very heavy capex",
      "Lots of existing debt and very volatile yearly earnings", "A shrinking business with no assets to borrow against"],
     "LBOs are funded mostly with debt, so the target must reliably generate cash to pay interest and repay principal."),
    ("Deals", "What are the main drivers of LBO returns?",
     ["Debt paydown, EBITDA growth and multiple expansion", "Target dividends and lower interest rates only",
      "Higher tax rates and larger capital expenditures", "Issuing new equity and reducing debt very early"],
     "Returns come from growing EBITDA, selling at a higher multiple, and converting debt into equity value as it's repaid."),
    ("Deals", "When is an all-stock acquisition accretive to EPS?",
     ["When the target's P/E is lower than the acquirer's P/E", "When the target's P/E is higher than the acquirer's P/E",
      "When the acquirer pays a premium above 50% for the target", "When the target has more employees than the acquirer"],
     "Buying earnings 'cheaper' than your own stock is valued (lower P/E) adds more earnings than the dilution from new shares - before synergies."),
    ("Deals", "What are synergies?",
     ["Extra value from combining two companies' costs or revenues", "The legal and advisory fees paid on a merger transaction",
      "The premium paid above the target's current share price", "The new debt the acquirer takes on to fund the deal"],
     "Cost synergies (cutting overlap) are usually more reliable than revenue synergies (cross-selling)."),
    ("Deals", "Why might an acquirer pay with stock instead of cash?",
     ["Its shares are richly valued, or it lacks cash and debt capacity", "Paying in stock never dilutes the existing shareholders at all",
      "Stock deals avoid all review by competition regulators", "Paying with stock always lowers the price of the deal"],
     "Stock shares the risk with the target's owners and conserves cash, but it dilutes existing shareholders."),
    ("Deals", "Roughly what IRR do you earn by doubling your money in 5 years?",
     ["About 15%", "About 20%", "About 10%", "About 25%"],
     "2^(1/5) is about 1.149, so the IRR is about 15%. A useful rule: 2x in 3 years is about 26%, 3x in 5 years about 25%."),
    ("Deals", "Which leverage ratio is most quoted in leveraged buyouts?",
     ["Debt / EBITDA", "Price / earnings", "Debt / revenue", "Equity / assets"],
     "Lenders size LBO debt as a multiple of EBITDA because EBITDA approximates the cash available to service debt."),
    ("Deals", "A 'control premium' is...",
     ["The extra price paid above market to gain control of a company", "A fee paid to directors who approve a takeover offer",
      "A discount received for buying a minority stake in a company", "A bonus paid to employees who stay after a merger closes"],
     "Control lets the buyer change strategy, management and capital structure - so buyers typically pay 20-40% above the market price."),
    ("Markets", "If the Bank of Canada raises rates unexpectedly, the loonie usually...",
     ["Strengthens, as higher yields attract capital", "Weakens, as higher yields push capital away", "Stays flat, since rates don't move currencies", "Falls, because exports become cheaper"],
     "Higher Canadian yields relative to other countries attract foreign investment, raising demand for Canadian dollars."),
    ("Markets", "An inverted yield curve means...",
     ["Short-term yields are above long-term yields", "Long-term yields are above short-term yields", "Yields are the same at every maturity", "Yields are negative at every maturity"],
     "Inversions often reflect expected rate cuts and have preceded many recessions."),
    ("Markets", "Bond duration measures...",
     ["A bond's price sensitivity to interest-rate changes", "The number of years until the bond's next coupon", "The credit quality of the bond issuer over time", "The bond's average daily trading volume"],
     "A duration of 7 means the price moves about 7% for a 1-percentage-point change in yields."),
    ("Markets", "Why is the TSX so sensitive to commodity prices?",
     ["Energy and materials make up a large share of the index", "Commodity prices directly set the index level every day", "TSX rules say it may only list commodity companies", "Commodity prices set Canadian interest rates each month"],
     "Energy and materials together have often been roughly a quarter to a third of the TSX."),
    ("Markets", "In a 'flight to safety', which asset's price usually rises?",
     ["Government bonds", "High-yield bonds", "Small-cap stocks", "Emerging-market currencies"],
     "Investors sell risky assets and buy the safest ones, pushing government bond prices up and yields down."),
    ("Markets", "A stock with a beta of 1.5...",
     ["Tends to move about 1.5x as much as the market", "Returns 1.5% more than the market each year", "Has 1.5 times more debt than equity", "Pays a dividend yield of 1.5% each year"],
     "Beta measures market sensitivity: if the market falls 10%, a 1.5-beta stock tends to fall about 15%."),
    ("Behavioural", "The strongest answer to 'Why this role?' ...",
     ["Links a specific experience to the role's daily work and skills", "Explains that this role pays more than the others you considered",
      "Lists every finance course you took in alphabetical order", "Says you're not sure yet but want to keep your options open"],
     "Interviewers want evidence you understand the job and have done something that proves your interest."),
    ("Behavioural", "'Tell me about yourself' should take about...",
     ["1-2 minutes, structured past - present - future", "10 minutes, covering your whole life story",
      "15 seconds, just your name and your program", "5 minutes, reading your resume line by line"],
     "Keep it tight: background, what you're doing now (e.g. TCF), and why this role is the logical next step."),
    ("Behavioural", "You're asked a technical question you don't know. You should...",
     ["Say so, reason aloud from what you know, and follow up later", "Give a confident made-up answer and hope it isn't checked",
      "Change the subject to a topic you know much better", "Stay silent until the interviewer moves to the next one"],
     "Honesty plus structured reasoning beats bluffing - interviewers test how you think, not just what you've memorized."),
    ("Behavioural", "A strong 'pitch me a stock' answer includes...",
     ["A clear call, 2-3 reasons, valuation, catalysts and risks", "The company's complete history since it was founded",
      "Only the stock's chart and its recent price momentum", "A list of every product the company has ever sold"],
     "Use the same structure as a TCF pitch: recommendation, thesis, valuation, catalysts, risks - in about two minutes."),
    ("Behavioural", "The best structure for a 'tell me about a conflict' answer is...",
     ["STAR: Situation, Task, Action, Result - focus on what you did", "Blame the other person and explain why they were wrong",
      "Say you have never had a conflict with anyone before", "Describe the conflict but skip the outcome entirely"],
     "STAR keeps the story short and shows your actions and the result - ideally with what you learned."),
    ("Behavioural", "After an interview, best practice is to...",
     ["Send a short, specific thank-you note within a day", "Call the interviewer every day until you hear back",
      "Send nothing, because follow-ups look desperate", "Email your full transcript and reference letters"],
     "A brief note that mentions something specific from the conversation is professional and memorable."),
]
IV_TIME = 45
IV_TRACK = ["SUPERDAY", "RESULTS"]
IV_MIX = {"Accounting": 3, "Valuation": 3, "Deals": 2, "Markets": 2, "Behavioural": 2}


def build_interview(g):
    seen = g.quiz_meta.setdefault("iv_seen", {})
    out = []
    for cat, n in IV_MIX.items():
        pool = [i for i, q in enumerate(IV_BANK) if q[0] == cat]
        g.rng.shuffle(pool)
        pool.sort(key=lambda i: seen.get(str(i), 0))      # least-seen first: new questions each session
        for i in pool[:n]:
            cat_, q, opts, expl = IV_BANK[i]
            o = list(opts)
            g.rng.shuffle(o)
            out.append(dict(id=str(i), cat=cat_, q=q, opts=o, ans=o.index(opts[0]), expl=expl))
    g.rng.shuffle(out)
    return out


def draw_interviewer(s, x, y, sc=4):
    rows = ["...KKKK...", "..KHHHHK..", ".KHHHHHHK.", ".KSKSSKSK.", ".KSSSSSSK.", "..KSSSSK..", "...KSSK...",
            ".KKJJJJKK.", "KJJJWWJJJK", "KJJJWPJJJK", "KJJJWWJJJK", "KJJJJJJJJK"]
    draw_pixels(s, rows, {"K": OUTLINE, "H": (90, 50, 40), "S": (230, 185, 150), "J": (60, 40, 110), "W": WHITE, "P": PINK}, x, y, sc)


class IVState(State):
    track, stage = IV_TRACK, "SUPERDAY"

    def __init__(self, g):
        super().__init__(g)
        self.qs = build_interview(g)
        self.i, self.chosen, self.right = 0, None, 0
        self.left = IV_TIME
        self.log = []

    def answer(self, k):
        if self.chosen is not None:
            return
        q = self.qs[self.i]
        self.chosen = k
        ok = k == q["ans"]
        self.right += ok
        self.log.append(dict(cat=q["cat"], q=q["q"], ok=ok, timeout=k < 0, time=IV_TIME - self.left, right=q["opts"][q["ans"]]))
        seen = self.g.quiz_meta.setdefault("iv_seen", {})
        seen[q["id"]] = seen.get(q["id"], 0) + 1
        self.g.sfx.play("good" if ok else "bad")

    def update(self, dt):
        super().update(dt)
        if self.chosen is None and self.i < len(self.qs):
            self.left -= dt
            if self.left <= 0:
                self.answer(-1)

    def next(self):
        if self.chosen is None:
            return
        self.i += 1
        self.chosen = None
        self.left = IV_TIME
        if self.i >= len(self.qs):
            self.g.save_quiz_meta()
            self.g.goto(IVEndState(self.g, self.log))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN:
            if pygame.K_1 <= e.key <= pygame.K_4:
                self.answer(e.key - pygame.K_1)
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.next()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "INTERVIEW PREP")
        self.home_btn(s)
        if self.i >= len(self.qs):
            return
        q = self.qs[self.i]
        text(s, "QUESTION {}/{}  -  {}".format(self.i + 1, len(self.qs), q["cat"].upper()), 24, 66, 15, PINK)
        secs = max(0, int(self.left + 0.99))
        text(s, "TIME {}s".format(secs), W - 240, 66, 16, RED if secs <= 10 and self.chosen is None else WHITE, "right")
        s.fill(DGREY, (24, 92, W - 48, 6))
        s.fill(PINK if secs > 10 else RED, (24, 92, int((W - 48) * max(0, self.left) / IV_TIME), 6))
        s.fill((60, 30, 70), (24, 110, 150, 120))
        draw_interviewer(s, 64, 120, 5)
        s.fill((120, 70, 50), (24, 216, 150, 14))
        fr = frame(s, (190, 110, W - 214, 120), color=OUTLINE, fill=CREAM)
        text(s, "INTERVIEWER:", fr.x + 16, fr.y + 12, 12, (120, 40, 170), shadow=False)
        text_wrap(s, q["q"], fr.x + 16, fr.y + 34, fr.w - 32, 18, OUTLINE, line_h=23)
        for k, opt in enumerate(q["opts"]):
            r = pygame.Rect(24, 246 + k * 62, W - 48, 54)
            col, fill = BLUE, PANEL
            if self.chosen is not None:
                if k == q["ans"]:
                    col, fill = GREEN, (20, 60, 40)
                elif k == self.chosen:
                    col, fill = RED, (70, 16, 30)
            elif r.collidepoint(self.mouse):
                col = PINK
            frame(s, r, color=col, fill=fill)
            text(s, str(k + 1), r.x + 20, r.y + 14, 20, PINK)
            text_wrap(s, opt, r.x + 54, r.y + 9, r.w - 70, 15, WHITE, line_h=19, max_lines=2)
            self.add_btn(r, lambda k=k: self.answer(k), sound=None)
        if self.chosen is not None:
            ok = self.chosen == q["ans"]
            fr2 = frame(s, (24, 498, W - 270, 190), color=GREEN if ok else RED, fill=BLACK, title="HOW TO ANSWER IT")
            msg = "CORRECT!" if ok else ("TIME'S UP!" if self.chosen < 0 else "NOT QUITE.")
            text(s, msg, fr2.x + 16, fr2.y + 14, 17, GREEN if ok else RED)
            text_wrap(s, q["expl"], fr2.x + 16, fr2.y + 44, fr2.w - 32, 15, WHITE, line_h=20, max_lines=6)
            br = (W - 234, 600, 210, 50)
            button(s, br, "NEXT >" if self.i < len(self.qs) - 1 else "FINISH >", self.hot(br), size=16)
            self.add_btn(br, self.next)
        else:
            text(s, "Answer with 1-4 or click. You have {} seconds - like a real superday.".format(IV_TIME), W // 2, 510, 14, GREY, "center")


class IVEndState(State):
    track, stage = IV_TRACK, "RESULTS"

    def __init__(self, g, log):
        super().__init__(g)
        self.log = log
        self.pct = 100 * sum(x["ok"] for x in log) / len(log)
        g.record("iv", self.pct, by={c: [sum(1 for x in log if x["cat"] == c and x["ok"]), sum(1 for x in log if x["cat"] == c)] for c in IV_MIX})
        g.save_report("interview", ["INTERVIEW PREP REPORT - {}".format(g.name), "Score {:.0f}%".format(self.pct), ""] +
                      ["[{}] {} {}\n   Best answer: {}".format(x["cat"], "OK " if x["ok"] else ("TIMEOUT" if x["timeout"] else "MISS"), x["q"], x["right"]) for x in log])

    def enter(self):
        self.g.sfx.play("fanfare")

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "INTERVIEW PREP")
        n = len(self.log)
        k = sum(x["ok"] for x in self.log)
        text_outline(s, "SUPERDAY SCORE: {}/{} ({:.0f}%)".format(k, n, self.pct), W // 2, 66, 26, YELLOW, px=2)
        verdict = "OFFER! You'd move to the final round." if self.pct >= 75 else ("Close - review the misses and try again." if self.pct >= 50 else "Keep practising - every superday makes you sharper.")
        text(s, verdict, W // 2, 104, 16, PINK, "center")
        fr = frame(s, (24, 136, W - 48, 480), color=BLUE, title="REVIEW")
        for i, x in enumerate(self.log):
            y = fr.y + 18 + i * 38
            text(s, ("OK  " if x["ok"] else ("TIME" if x["timeout"] else "X   ")) + "  " + x["cat"], fr.x + 14, y, 12, GREEN if x["ok"] else RED, shadow=False)
            text(s, fit(x["q"], 12, fr.w - 200), fr.x + 160, y, 12, WHITE, shadow=False)
            text(s, fit("-> " + x["right"], 12, fr.w - 200), fr.x + 160, y + 16, 12, GREY, shadow=False)
        b1 = (W // 2 - 160, 630, 320, 50)
        button(s, b1, "EMPIRICAL ANALYSIS >", self.hot(b1), size=15)
        self.add_btn(b1, lambda: self.g.goto(AnalysisState(self.g, "iv", "INTERVIEW PREP", *iv_analysis(self.g, self.log))))


def iv_analysis(g, log):
    n = len(log)
    k = sum(x["ok"] for x in log)
    p = binom_tail(n, k, 0.25)
    by = {c: [sum(1 for x in log if x["cat"] == c and x["ok"]), sum(1 for x in log if x["cat"] == c)] for c in IV_MIX}
    avg_t = sum(x["time"] for x in log) / n
    tos = sum(x["timeout"] for x in log)
    hist = [h["score"] for h in g.history.get("iv", [])]
    stats = [("Accuracy", "{}/{} = {:.0f}%".format(k, n, 100 * k / n), "Random guessing expects 25%"),
             ("Chance by guessing", "{:.4f}".format(p) if p >= 0.0001 else "< 0.0001", "Binomial test")]
    for c, (r, t) in by.items():
        stats.append((c, "{}/{}".format(r, t), ""))
    stats.append(("Average time / timeouts", "{:.0f}s / {}".format(avg_t, tos), "Real interviews reward fast, structured answers"))
    weakest = min(by, key=lambda c: by[c][0] / max(1, by[c][1]))
    findings = ["Your weakest area was {} ({}/{}). Interviewers usually start with accounting and valuation - weak basics end an interview early.".format(
        weakest, by[weakest][0], by[weakest][1]),
        "Probability of scoring {}/{} by guessing: {}. {}".format(k, n, "{:.4f}".format(p) if p >= 0.0001 else "below 0.0001",
                                                                "Your knowledge is clearly beyond chance." if p < 0.05 else "Not yet clearly beyond chance."),
        "You averaged {:.0f} seconds per answer with {} timeout(s). In a live interview you'd have to explain the answer out loud too.".format(avg_t, tos)]
    if len(hist) >= 2:
        findings.append("Trend: {} -> {} over your last {} sessions.".format("{:.0f}%".format(hist[-min(4, len(hist))]), "{:.0f}%".format(hist[-1]), min(4, len(hist))))
    tips = {"Accounting": "Practise walking through the 3 statements out loud for depreciation, inventory, debt and capex changes until each takes under 60 seconds.",
            "Valuation": "Rebuild a simple DCF for a TCF holding from scratch: FCF, WACC, terminal value, EV-to-equity bridge.",
            "Deals": "Learn the LBO 'paper model': buy at 8x EBITDA with 5x debt, grow EBITDA, repay debt, sell - and compute the IRR by hand.",
            "Markets": "Read one markets headline a day and explain its effect on rates, the loonie and two TSX sectors.",
            "Behavioural": "Write and rehearse 4 STAR stories (teamwork, conflict, failure, leadership) and your 90-second 'tell me about yourself'."}
    order = sorted(by, key=lambda c: by[c][0] / max(1, by[c][1]))
    actions = [tips[c] for c in order[:2]]
    actions.append("Do a mock interview with a TCF teammate: they read questions from this game, you answer out loud with no options shown.")
    actions.append("Play again - you'll get questions you haven't seen yet, so you cover the whole bank.")
    return stats[:8], findings[:4], actions


# ------------------------------------------------------------------
#  GAME
# ------------------------------------------------------------------
def web_sync():
    """In the browser, persist the reports folder to this browser's storage (IndexedDB)."""
    if WEB:
        try:
            import js
            js.tcfSync()
        except Exception:
            pass



# ====================================================================================================
#  RISK DESK  -  a week as the TCF risk officer, built on ADM 4357 Lectures 2-5 + Risk Management
#  Uses the fund's real holdings (24-Nov-2026 pro forma, $1.014M CAD) plus a watchlist of other names.
#  Betas / volatilities are ILLUSTRATIVE teaching inputs (as in Lecture 2) - replace with estimates
#  from price history before using any number for a real decision.
# ====================================================================================================
RD_SECTORS = ["Financials", "Info Tech", "Industrials", "Cons. Discr.", "Materials", "Comm. Services",
              "Health Care", "Cons. Staples", "Energy", "Utilities", "Real Estate"]
# Lecture 2 benchmark (27-Feb-2026): 70% S&P/TSX Composite + 30% S&P 500, bands = benchmark +/-10pp (floor 0)
RD_BENCH = {"Financials": 25.2, "Info Tech": 14.6, "Industrials": 10.0, "Cons. Discr.": 5.2, "Materials": 16.2,
            "Comm. Services": 4.5, "Health Care": 3.2, "Cons. Staples": 3.9, "Energy": 12.5, "Utilities": 3.2,
            "Real Estate": 1.6}
RD_BAND = {s: (max(0.0, round(b - 10, 1)), round(b + 10, 1)) for s, b in RD_BENCH.items()}
RD_BAND["Energy"] = (0.0, 0.0)   # IPS: no fossil-fuel companies (GICS 101010, 101020, 551020)
# Lecture 2 illustrative single-index inputs (sector beta, idiosyncratic vol); sigma_m = 16%, Rf = 3%, ERP = 5%
RD_SECT_BETA = {"Financials": 1.05, "Info Tech": 1.25, "Industrials": 1.05, "Cons. Discr.": 1.15, "Materials": 1.10,
                "Comm. Services": 0.90, "Health Care": 0.75, "Cons. Staples": 0.60, "Energy": 1.10, "Utilities": 0.55,
                "Real Estate": 0.85}
RD_SECT_IDIO = {"Financials": 0.12, "Info Tech": 0.18, "Industrials": 0.13, "Cons. Discr.": 0.15, "Materials": 0.17,
                "Comm. Services": 0.14, "Health Care": 0.12, "Cons. Staples": 0.10, "Energy": 0.20, "Utilities": 0.11,
                "Real Estate": 0.14}
RD_SIGMA_M, RD_RF, RD_ERP = 0.16, 0.03, 0.05
RD_STOCK_CAP = 8.0          # TCF IPS (Mar 2026): no single stock (excl. ETFs) above 8% of the fund at any time
RD_BUY_CAP = 6.0            # TCF IPS: ...and no more than 6% at the time of purchase
RD_CASH_BAND = (1.0, 10.0)  # TCF IPS: cash 1%-10%
RD_USD_BAND = (25.0, 35.0)  # TCF IPS: USD exposure 30% +/- 5% (CAD 65-75%)
RD_MIN_SECTORS = 7          # TCF IPS: invested in at least 7 sectors
RD_TE_BUDGET = 5.0          # risk lecture example: ex-ante tracking error budget
RD_BETA_MAX = 1.2           # TCF IPS: portfolio beta must not exceed 1.2x the market
RD_FUND_VALUE = 1_014_000
RD_ASOF = "Holdings: 24-Nov-2026 pro forma (settle 25-Nov), $1.014M CAD"
RD_COLOR = {"Financials": (120, 170, 255), "Info Tech": (190, 120, 255), "Industrials": (110, 200, 150),
            "Cons. Discr.": (255, 160, 80), "Materials": (230, 110, 110), "Comm. Services": (180, 140, 255),
            "Health Care": (255, 110, 160), "Cons. Staples": (220, 210, 90), "Energy": (255, 140, 90),
            "Utilities": (110, 210, 235), "Real Estate": (200, 140, 110), "Cash": (200, 190, 170)}
RD_SECTOR_ETF = {"Financials": "XFN", "Info Tech": "XIT", "Industrials": "ZIN", "Materials": "XMA",
                 "Cons. Staples": "XST", "Utilities": "XLU", "Health Care": "XLV", "Cons. Discr.": "XLY",
                 "Comm. Services": "XLC", "Real Estate": "XRE"}

# (ticker, name, sector, ccy, weight %, target %, beta, stock-specific vol, kind)  - the TCF book
RD_BOOK = [
    ("XFN", "iShares S&P/TSX Capped Financials", "Financials", "CAD", 16.2, 16.5, 1.00, 0.03, "ETF"),
    ("RY", "Royal Bank of Canada", "Financials", "CAD", 4.8, 5.0, 0.85, 0.16, "STOCK"),
    ("FFH", "Fairfax Financial", "Financials", "CAD", 2.9, 2.6, 0.75, 0.24, "STOCK"),
    ("SPGI", "S&P Global", "Financials", "USD", 2.2, 2.2, 1.10, 0.20, "STOCK"),
    ("JPM", "JPMorgan Chase", "Financials", "USD", 2.0, 2.0, 1.10, 0.18, "STOCK"),
    ("APO", "Apollo Global Mgmt", "Financials", "USD", 1.1, 1.1, 1.60, 0.32, "STOCK"),
    ("XIT", "iShares S&P/TSX Capped Info Tech", "Info Tech", "CAD", 6.9, 7.3, 1.30, 0.05, "ETF"),
    ("XLK", "Technology Select Sector SPDR", "Info Tech", "USD", 4.0, 4.0, 1.20, 0.03, "ETF"),
    ("ADBE", "Adobe", "Info Tech", "USD", 3.5, 3.5, 1.20, 0.28, "STOCK"),
    ("MSFT", "Microsoft", "Info Tech", "USD", 2.4, 2.5, 1.05, 0.18, "STOCK"),
    ("TOI", "Topicus.com", "Info Tech", "CAD", 1.2, 1.2, 0.90, 0.28, "STOCK"),
    ("XMA", "iShares S&P/TSX Capped Materials", "Materials", "CAD", 8.8, 9.3, 0.95, 0.05, "ETF"),
    ("AEM", "Agnico Eagle Mines", "Materials", "CAD", 2.0, 2.0, 0.60, 0.28, "STOCK"),
    ("SJ", "Stella-Jones", "Materials", "CAD", 2.1, 2.0, 0.70, 0.22, "STOCK"),
    ("ZIN", "BMO Equal Weight Industrials", "Industrials", "CAD", 4.7, 4.8, 0.95, 0.04, "ETF"),
    ("UBER", "Uber Technologies", "Industrials", "USD", 2.0, 2.0, 1.40, 0.32, "STOCK"),
    ("WSP", "WSP Global", "Industrials", "CAD", 1.9, 2.0, 0.90, 0.20, "STOCK"),
    ("WM", "Waste Management", "Industrials", "USD", 2.0, 1.8, 0.65, 0.15, "STOCK"),
    ("MDA", "MDA Space", "Industrials", "CAD", 1.5, 1.6, 1.40, 0.40, "STOCK"),
    ("HONA", "Honeywell Aerospace", "Industrials", "USD", 0.4, 0.4, 1.00, 0.24, "STOCK"),
    ("XST", "iShares S&P/TSX Capped Cons. Staples", "Cons. Staples", "CAD", 5.3, 5.0, 0.55, 0.04, "ETF"),
    ("NPI", "Northland Power", "Utilities", "CAD", 3.0, 3.0, 0.80, 0.28, "STOCK"),
    ("XLU", "Utilities Select Sector SPDR", "Utilities", "USD", 2.1, 1.2, 0.50, 0.03, "ETF"),
    ("BMRN", "BioMarin Pharmaceutical", "Health Care", "USD", 2.5, 2.0, 0.70, 0.32, "STOCK"),
    ("XLV", "Health Care Select Sector SPDR", "Health Care", "USD", 2.1, 2.0, 0.70, 0.03, "ETF"),
    ("XLY", "Cons. Discretionary Select SPDR", "Cons. Discr.", "USD", 3.2, 3.0, 1.20, 0.03, "ETF"),
    ("GRGD", "Groupe Dynamite", "Cons. Discr.", "CAD", 1.1, 1.0, 1.20, 0.38, "STOCK"),
    ("XLC", "Comm. Services Select SPDR", "Comm. Services", "USD", 3.2, 3.0, 1.05, 0.04, "ETF"),
    ("TTWO", "Take-Two Interactive", "Comm. Services", "USD", 0.9, 0.8, 1.00, 0.30, "STOCK"),
    ("XRE", "iShares S&P/TSX Capped REIT", "Real Estate", "CAD", 2.7, 2.6, 0.90, 0.04, "ETF"),
]
RD_CASH = [("USD", "Cash - USD", "USD", 0.4, 1.0), ("CAD", "Cash - CAD", "CAD", 0.7, 1.6)]
# Watchlist (not held): (ticker, name, sector, ccy, beta, stock-specific vol, one-line pitch)
RD_UNIVERSE = [
    ("TD", "TD Bank", "Financials", "CAD", 0.85, 0.18, "big-5 bank with a large US retail arm"),
    ("BMO", "Bank of Montreal", "Financials", "CAD", 0.95, 0.18, "big-5 bank, big US Midwest franchise"),
    ("BN", "Brookfield Corp", "Financials", "CAD", 1.40, 0.26, "global alternative-asset owner and manager"),
    ("MFC", "Manulife Financial", "Financials", "CAD", 1.05, 0.20, "life insurer, fast-growing Asia business"),
    ("V", "Visa", "Financials", "USD", 0.95, 0.16, "global card-payments network"),
    ("NVDA", "NVIDIA", "Info Tech", "USD", 1.80, 0.40, "AI-chip leader riding data-centre capex"),
    ("SHOP", "Shopify", "Info Tech", "CAD", 1.90, 0.42, "commerce software for millions of merchants"),
    ("CSU", "Constellation Software", "Info Tech", "CAD", 0.85, 0.22, "serial acquirer of niche software (TOI's parent)"),
    ("AVGO", "Broadcom", "Info Tech", "USD", 1.40, 0.32, "custom AI chips and infrastructure software"),
    ("CNR", "CN Rail", "Industrials", "CAD", 0.85, 0.18, "transcontinental freight railway"),
    ("CP", "CPKC", "Industrials", "CAD", 0.95, 0.20, "the only rail network linking Canada, the US and Mexico"),
    ("WCN", "Waste Connections", "Industrials", "CAD", 0.70, 0.16, "solid-waste collection and landfills"),
    ("CAT", "Caterpillar", "Industrials", "USD", 1.15, 0.24, "construction & mining equipment, power generation"),
    ("NTR", "Nutrien", "Materials", "CAD", 0.85, 0.28, "world's largest potash producer"),
    ("FNV", "Franco-Nevada", "Materials", "CAD", 0.45, 0.24, "gold royalty and streaming company"),
    ("WPM", "Wheaton Precious Metals", "Materials", "CAD", 0.55, 0.28, "silver and gold streaming"),
    ("ATD", "Alimentation Couche-Tard", "Cons. Staples", "CAD", 0.70, 0.20, "global convenience stores (Circle K)"),
    ("L", "Loblaw", "Cons. Staples", "CAD", 0.40, 0.16, "Canada's largest grocer and pharmacy"),
    ("COST", "Costco", "Cons. Staples", "USD", 0.80, 0.18, "membership warehouse retailer"),
    ("DOL", "Dollarama", "Cons. Discr.", "CAD", 0.65, 0.20, "dollar-store chain that wins when shoppers trade down"),
    ("AMZN", "Amazon", "Cons. Discr.", "USD", 1.30, 0.28, "e-commerce plus AWS cloud"),
    ("LLY", "Eli Lilly", "Health Care", "USD", 0.60, 0.30, "diabetes and obesity drug leader"),
    ("UNH", "UnitedHealth Group", "Health Care", "USD", 0.70, 0.30, "largest US health insurer"),
    ("GOOGL", "Alphabet", "Comm. Services", "USD", 1.10, 0.26, "Search, YouTube and Google Cloud"),
    ("BCE", "BCE Inc.", "Comm. Services", "CAD", 0.45, 0.22, "Bell wireless, fibre and media"),
    ("FTS", "Fortis", "Utilities", "CAD", 0.40, 0.14, "regulated electric & gas utility"),
    ("H", "Hydro One", "Utilities", "CAD", 0.40, 0.14, "Ontario's power transmission & distribution"),
    ("REI.UN", "RioCan REIT", "Real Estate", "CAD", 0.90, 0.22, "grocery-anchored shopping centres + apartments"),
    ("CNQ", "Canadian Natural Resources", "Energy", "CAD", 1.20, 0.26, "low-decline oil sands producer"),
    ("ENB", "Enbridge", "Energy", "CAD", 0.70, 0.18, "North America's largest pipeline company"),
    ("SU", "Suncor Energy", "Energy", "CAD", 1.20, 0.28, "integrated oil sands and refining"),
]

RD_INFO = {}
for _t, _n, _s, _c, _w, _tg, _b, _sl, _k in RD_BOOK:
    RD_INFO[_t] = dict(name=_n, sector=_s, ccy=_c, beta=_b, sel=_sl, kind=_k, held=True, w0=_w, tgt=_tg, blurb="")
for _t, _n, _c, _w, _tg in RD_CASH:
    RD_INFO[_t] = dict(name=_n, sector="Cash", ccy=_c, beta=0.0, sel=0.0, kind="CASH", held=True, w0=_w, tgt=_tg, blurb="")
for _t, _n, _s, _c, _b, _sl, _bl in RD_UNIVERSE:
    RD_INFO[_t] = dict(name=_n, sector=_s, ccy=_c, beta=_b, sel=_sl, kind="STOCK", held=False, w0=0.0, tgt=0.0, blurb=_bl)

RD_SCENARIOS = [   # hypothetical instant shocks: market move, extra sector moves, CAD vs USD move
    ("AI CAPEX BUST", "Hyperscalers cut AI spending plans; chip and software stocks reprice.",
     -0.07, {"Info Tech": -0.10, "Comm. Services": -0.05, "Industrials": -0.02, "Utilities": 0.03, "Cons. Staples": 0.03, "Health Care": 0.02}, -0.02),
    ("TARIFF SHOCK 2.0", "Washington announces new across-the-board tariffs on Canadian goods.",
     -0.05, {"Industrials": -0.04, "Materials": -0.03, "Cons. Discr.": -0.04, "Financials": -0.02, "Cons. Staples": 0.02}, -0.04),
    ("RATES +100 BP", "Long bond yields jump 1 percentage point on a hot inflation print.",
     -0.04, {"Utilities": -0.07, "Real Estate": -0.08, "Info Tech": -0.05, "Financials": 0.03, "Cons. Staples": -0.01}, 0.01),
    ("RECESSION SCARE", "Payrolls collapse in both countries; credit spreads blow out.",
     -0.10, {"Financials": -0.04, "Cons. Discr.": -0.06, "Industrials": -0.04, "Materials": -0.03, "Cons. Staples": 0.05, "Health Care": 0.04, "Utilities": 0.04}, -0.05),
    ("GOLD RUSH, RISK-OFF", "A geopolitical shock sends gold to a record while equities slip.",
     -0.04, {"Materials": 0.07, "Financials": -0.02, "Info Tech": -0.03, "Cons. Discr.": -0.02}, -0.02),
]


def rd_start_weights():
    w = {t: i["w0"] for t, i in RD_INFO.items() if i["held"]}
    tot = sum(w.values())
    return {t: v / tot for t, v in w.items()}


def rd_sector_w(w):
    ws = {s: 0.0 for s in RD_SECTORS}
    for t, v in w.items():
        sec = RD_INFO[t]["sector"]
        if sec in ws:
            ws[sec] += v
    return ws


def rd_stats(w):
    """Single-index risk model (Lecture 2): beta, total vol, ex-ante TE, VaR, limits."""
    ws = rd_sector_w(w)
    bsum = sum(RD_BENCH.values())
    bw = {s: RD_BENCH[s] / bsum for s in RD_SECTORS}
    bp = sum(v * RD_INFO[t]["beta"] for t, v in w.items())
    bb = sum(bw[s] * RD_SECT_BETA[s] for s in RD_SECTORS)
    var_sec = sum(ws[s] ** 2 * RD_SECT_IDIO[s] ** 2 for s in RD_SECTORS)
    var_sel = sum(v ** 2 * RD_INFO[t]["sel"] ** 2 for t, v in w.items())
    sig = math.sqrt(bp ** 2 * RD_SIGMA_M ** 2 + var_sec + var_sel)
    act = {s: ws[s] - bw[s] for s in RD_SECTORS}
    te = math.sqrt((bp - bb) ** 2 * RD_SIGMA_M ** 2 + sum(act[s] ** 2 * RD_SECT_IDIO[s] ** 2 for s in RD_SECTORS) + var_sel)
    mu = RD_RF + bp * RD_ERP
    var95 = (1.65 * sig / math.sqrt(250) - mu / 250) * RD_FUND_VALUE
    var99 = (2.33 * sig / math.sqrt(250) - mu / 250) * RD_FUND_VALUE
    stocks = [(v, t) for t, v in w.items() if RD_INFO[t]["kind"] == "STOCK"]
    big = max(stocks) if stocks else (0, "-")
    breaches = [s for s in RD_SECTORS if not (RD_BAND[s][0] - 0.05 <= ws[s] * 100 <= RD_BAND[s][1] + 0.05)]
    cash = sum(v for t, v in w.items() if RD_INFO[t]["kind"] == "CASH")
    usd = sum(v for t, v in w.items() if RD_INFO[t]["ccy"] == "USD")
    nsec = sum(1 for s_ in RD_SECTORS if ws[s_] > 0.0005)
    return dict(ws=ws, bw=bw, beta=bp, bbeta=bb, sigma=sig, te=te, mu=mu, var95=var95, var99=var99, big=big, usd=usd, nsec=nsec,
                breaches=breaches, cash=cash, act=act, ashare=0.5 * (sum(abs(a) for a in act.values()) + cash))


def rd_risk_contrib(w):
    """% of total risk and risk/capital ratio per position (MCTR/ACTR, Lecture 3)."""
    st = rd_stats(w)
    ws, bp, s2 = st["ws"], st["beta"], st["sigma"] ** 2
    out = {}
    for t, v in w.items():
        i = RD_INFO[t]
        if i["kind"] == "CASH" or v <= 0:
            continue
        cov = i["beta"] * bp * RD_SIGMA_M ** 2 + ws[i["sector"]] * RD_SECT_IDIO[i["sector"]] ** 2 + v * i["sel"] ** 2
        out[t] = (v * cov / s2, cov / s2)       # (% of risk, risk per unit of capital)
    return out


def rd_money(x):
    return ("-$" if x < 0 else "$") + "{:,.0f}".format(abs(x))


def _rd_opts(rng, correct, wrong):
    opts = [correct] + list(wrong)
    rng.shuffle(opts)
    return opts, opts.index(correct)


def _rd_num_opts(rng, correct, cands, fmt, min_gap):
    """Correct value + 3 distractors that differ from it (and each other) by at least min_gap."""
    picked = []
    for c in cands:
        if all(abs(c - p) >= min_gap for p in picked + [correct]):
            picked.append(c)
        if len(picked) == 3:
            break
    k = 2
    while len(picked) < 3:
        c = correct * (1 + 0.35 * k) if correct else min_gap * k
        if all(abs(c - p) >= min_gap for p in picked + [correct]):
            picked.append(c)
        k += 1
    vals = [correct] + picked
    rng.shuffle(vals)
    return [fmt(v) for v in vals], vals.index(correct)


# ---------------------------------------------------------------- event builders
def rd_ev_pitch(g, run):
    rng, w = g.rng, run["w"]
    energy = [t for t, i in RD_INFO.items() if i["sector"] == "Energy"]
    others = [t for t, i in RD_INFO.items() if i["kind"] == "STOCK" and i["sector"] != "Energy" and t not in run["pitched"]]
    t = rng.choice(energy) if rng.random() < 0.15 else rng.choice(others)
    run["pitched"].add(t)
    info = RD_INFO[t]
    sec = info["sector"]
    cur = 100 * w.get(t, 0)
    size = rng.choice([3.0, 4.0, 5.0, 6.0, 8.0]) if cur < 3 else rng.choice([2.0, 3.0, 4.0])
    same = RD_SECTOR_ETF.get(sec)
    usd_etfs = [e for e in ("XLK", "XLY", "XLC", "XLV", "XLU") if w.get(e, 0) * 100 >= 2 and RD_INFO[e]["sector"] != sec]
    if same and w.get(same, 0) * 100 >= 2 and rng.random() < 0.5:
        fund = same
    elif info["ccy"] == "USD" and usd_etfs and rng.random() < 0.6:
        fund = rng.choice(usd_etfs)
    else:
        fund = rng.choice([e for e in ("XFN", "XIT", "ZIN", "XMA") if RD_INFO[e]["sector"] != sec and w.get(e, 0) > 0])
    ws = {s: 100 * v for s, v in rd_sector_w(w).items()}
    fsec = RD_INFO[fund]["sector"]
    lo, hi = RD_BAND[sec]
    limits = []
    if hi <= 0:
        limits.append((0.0, "IPS fossil-fuel exclusion: {} is an oil & gas company, which the fund may not hold".format(t)))
    else:
        limits.append((RD_BUY_CAP - cur, "IPS purchase limit: {} would be {:.1f}% vs the 6% maximum at the time of purchase".format(t, cur + size)))
        usd_now = 100 * sum(v for k, v in w.items() if RD_INFO[k]["ccy"] == "USD")
        if info["ccy"] == "USD" and RD_INFO[fund]["ccy"] == "CAD":
            limits.append((RD_USD_BAND[1] - usd_now, "IPS geography: USD exposure would be {:.1f}% vs the 35% maximum".format(usd_now + size)))
        elif info["ccy"] == "CAD" and RD_INFO[fund]["ccy"] == "USD":
            limits.append((usd_now - RD_USD_BAND[0], "IPS geography: USD exposure would fall to {:.1f}% vs the 25% minimum".format(usd_now - size)))
        if fsec != sec:
            limits.append((hi - ws[sec], "sector band: {} would be {:.1f}% vs its {:.1f}% maximum".format(sec, ws[sec] + size, hi)))
            limits.append((ws[fsec] - RD_BAND[fsec][0], "funding: {} would fall to {:.1f}% vs its {:.1f}% minimum".format(fsec, ws[fsec] - size, RD_BAND[fsec][0])))
        limits.append((100 * w.get(fund, 0), "funding: {} only holds {:.1f}% of the fund".format(fund, 100 * w.get(fund, 0))))
    m = max(0.0, min(x for x, _ in limits))
    binding = [why for x, why in limits if x < size - 1e-9]
    mr = math.floor(m * 2 + 1e-9) / 2
    if m >= size - 1e-9:
        kind = "full"
    elif mr >= 1.0:
        kind = "resize"
    else:
        kind = "reject"
    resize_to = mr if kind == "resize" else size / 2
    o_full = "Approve as pitched: buy {:.1f}% of {}".format(size, t)
    o_res = ("Approve, but resize to {:.1f}%" if kind == "resize" else "Approve, but halve it to {:.1f}% to be safe").format(resize_to)
    o_rej = "Reject: it would break the IPS"
    o_cash = "Approve, but pay with cash instead of {}".format(fund)
    opts = [o_full, o_res, o_rej, o_cash]
    rng.shuffle(opts)
    ans = opts.index({"full": o_full, "resize": o_res, "reject": o_rej}[kind])
    verdict = {"full": "Every limit has room, so approve as pitched. Under-sizing a conviction idea for no reason is not risk management - "
                       "the goal is to choose which risks to take, not to avoid them.",
               "resize": "The pitch breaks a limit, but a smaller trade fits: {:.1f}% is the largest size that keeps every limit intact.".format(mr),
               "reject": "No size of this trade fits the IPS, so the committee must reject it."}[kind]
    checks = binding if binding else ["all limits have room at {:.1f}%".format(size)]
    explain = ("CHECKS: " + "; ".join(checks) + ". " + verdict +
               " Paying with cash fails too: cash is only {:.1f}% and the IPS requires at least 1% cash.".format(100 * run_cash(w)))
    rows = [("CANDIDATE", "{} ({}) - {}".format(info["name"], t, info["ccy"]), WHITE),
            ("SECTOR", "{}   (fund {:.1f}%, IPS band {:.1f}-{:.1f}%)".format(sec, ws[sec], lo, hi), RD_COLOR[sec]),
            ("CURRENCY", "{}  (fund USD exposure {:.1f}%, IPS band 25-35%)".format(info["ccy"], 100 * sum(v for k, v in w.items() if RD_INFO[k]["ccy"] == "USD")), CYAN),
            ("ALREADY HELD", "{:.1f}% of the fund".format(cur) if cur else "no - new position", WHITE),
            ("PITCHED SIZE", "{:.1f}%  funded by trimming {} ({:.1f}% held)".format(size, fund, 100 * w.get(fund, 0)), GOLD),
            ("FUNDING SECTOR", "{} {:.1f}%  (band minimum {:.1f}%)".format(fsec, ws[fsec], RD_BAND[fsec][0]), RD_COLOR[fsec]),
            ("BETA", "{:.2f} (illustrative)".format(info["beta"]), WHITE)]
    why = info["blurb"] or "existing holding - the analyst wants to add more"

    def act(k):
        choice = opts[k]
        if choice == o_rej:
            return "Pitch rejected. No trade.", False
        if choice == o_cash:
            return "COMPLIANCE ALARM: not enough cash, and the fund must stay fully invested. Trade blocked.", True
        x = size if choice == o_full else resize_to
        if x > m + 1e-9:
            return "COMPLIANCE ALARM: {:.1f}% breaks the IPS ({}). Trade blocked.".format(x, binding[0] if binding else "limit"), True
        before = rd_stats(w)
        w[t] = w.get(t, 0) + x / 100
        w[fund] -= x / 100
        if w[fund] < 1e-9:
            del w[fund]
        after = rd_stats(w)
        run["trades"].append("BUY {:.1f}% {} funded by {}".format(x, t, fund))
        return "Executed: +{:.1f}% {} / -{:.1f}% {}. Beta {:.2f} -> {:.2f}, ex-ante TE {:.2f}% -> {:.2f}% (incremental risk).".format(
            x, t, x, fund, before["beta"], after["beta"], 100 * before["te"], 100 * after["te"]), False
    return dict(title="ANALYST PITCH: " + t, tag="LECTURES 2-3  |  IPS CONSTRAINTS & SECTOR BANDS",
                setup="An analyst pitches {} - {}. Check it against the IPS before it goes to the Investment Committee.".format(info["name"], why),
                rows=rows, question="What does the risk desk recommend?", opts=opts, ans=ans, explain=explain, act=act)


def run_cash(w):
    return sum(v for t, v in w.items() if RD_INFO[t]["kind"] == "CASH")


def rd_ev_stress(g, run):
    rng, w = g.rng, run["w"]
    name, story, mkt, extra, dcad = rng.choice(RD_SCENARIOS)

    def pnl(fx=True, sect=True):
        tot, per = 0.0, {}
        for t, v in w.items():
            i = RD_INFO[t]
            r = i["beta"] * mkt + (extra.get(i["sector"], 0.0) if sect else 0.0) + ((-dcad) if (fx and i["ccy"] == "USD") else 0.0)
            per[t] = v * r
            tot += v * r
        return tot, per
    full, per = pnl()
    nofx, _ = pnl(fx=False)
    beta_only, _ = pnl(sect=False, fx=False)
    fmt = lambda x: "{} ({:+.2f}%)".format(rd_money(x * RD_FUND_VALUE), 100 * x)
    opts, ans = _rd_num_opts(rng, full, [nofx, beta_only, full * 2], fmt, 0.0015)
    usd = sum(v for t, v in w.items() if RD_INFO[t]["ccy"] == "USD")
    worst = sorted(per.items(), key=lambda kv: kv[1])[:3]
    best = max(per.items(), key=lambda kv: kv[1])
    rows = [("SCENARIO", name, GOLD), ("MARKET MOVE", "{:+.0f}% x each holding's beta".format(100 * mkt), WHITE)]
    for s, x in sorted(extra.items(), key=lambda kv: kv[1]):
        rows.append(("  " + s.upper(), "{:+.0f}% extra".format(100 * x), RD_COLOR[s]))
    rows.append(("CAD vs USD", "{:+.0f}%  (fund holds {:.0f}% in USD assets)".format(100 * dcad, 100 * usd), CYAN))
    explain = ("Loss = sum of weight x (beta x market + sector shock + FX). Total {}: without the currency effect it would be {}. "
               "A falling loonie raises the CAD value of the {:.0f}% held in USD - the US sleeve is a natural cushion in risk-off shocks. "
               "Biggest hits: {}. Best: {} ({}). Scenario analysis answers 'if this happens, what do we lose?' - VaR can't.").format(
        fmt(full), fmt(nofx), 100 * usd, ", ".join("{} {}".format(t, rd_money(x * RD_FUND_VALUE)) for t, x in worst),
        best[0], rd_money(best[1] * RD_FUND_VALUE))
    return dict(title="STRESS TEST: " + name, tag="RISK MANAGEMENT  |  SCENARIO ANALYSIS & FX",
                setup=story + " The CIO wants the hit to TCF's book before the market opens.",
                rows=rows, question="Estimated instant P&L for the fund (in CAD)?", opts=opts, ans=ans, explain=explain, act=None)


def rd_ev_var(g, run):
    rng = g.rng
    st = rd_stats(run["w"])
    lvl = rng.choice([95, 99])
    z, other = (1.65, 2.33) if lvl == 95 else (2.33, 1.65)
    sd, mu = st["sigma"] / math.sqrt(250), st["mu"] / 250
    correct = (z * sd - mu) * RD_FUND_VALUE
    cands = [(other * sd - mu) * RD_FUND_VALUE, (z * st["sigma"] / 250 - mu) * RD_FUND_VALUE, z * st["sigma"] * RD_FUND_VALUE]
    opts, ans = _rd_num_opts(rng, correct, cands, rd_money, 1500)
    rows = [("FUND VALUE", rd_money(RD_FUND_VALUE), WHITE),
            ("EXPECTED RETURN", "{:.2f}% a year  (CAPM: 3% + beta {:.2f} x 5%)".format(100 * st["mu"], st["beta"]), WHITE),
            ("VOLATILITY", "{:.2f}% a year  (single-index model)".format(100 * st["sigma"]), WHITE),
            ("TRADING DAYS", "250 per year", WHITE),
            ("CONFIDENCE", "{}%  ->  z = {}".format(lvl, z), GOLD)]
    explain = ("Daily mean = {:.2f}%/250 = {:.4f}%; daily sigma = {:.2f}%/sqrt(250) = {:.3f}%. VaR = -(mean - z x sigma) x value = "
               "-({:.4f}% - {} x {:.3f}%) x {} = {}. Meaning: on {}% of days the fund should lose AT LEAST this much - VaR is a minimum "
               "tail loss, not the worst case. Conditional VaR (expected shortfall) averages the losses beyond it, and fat tails mean "
               "normal-based VaR understates real crashes.").format(
        100 * st["mu"], 100 * mu, 100 * st["sigma"], 100 * sd, 100 * mu, z, 100 * sd, rd_money(RD_FUND_VALUE), rd_money(correct), 100 - lvl)
    return dict(title="DAILY VALUE AT RISK", tag="RISK MANAGEMENT  |  PARAMETRIC VaR",
                setup="The risk report goes to the Investment Committee tonight. Compute the fund's 1-day {}% parametric VaR from today's book.".format(lvl),
                rows=rows, question="What is the 1-day {}% VaR?".format(lvl), opts=opts, ans=ans, explain=explain, act=None)


def rd_ev_contrib(g, run):
    rng = g.rng
    rc = rd_risk_contrib(run["w"])
    top = max(rc, key=lambda t: rc[t][1])
    rest = [t for t in rc if rc[t][1] < 0.85 * rc[top][1]]
    pick = rng.sample(rest, 3) + [top]
    opts, ans = _rd_opts(rng, top, pick[:3])
    rows = [("HOLDING", "WEIGHT    BETA    SECTOR", CYAN)]
    for t in opts:
        i = RD_INFO[t]
        rows.append((t, "{:5.1f}%    {:.2f}    {}".format(100 * run["w"][t], i["beta"], i["sector"]), RD_COLOR[i["sector"]]))
    order = sorted(rc, key=lambda t: -rc[t][0])[:3]
    explain = ("Risk per dollar = MCTR / portfolio vol = cov(position, fund) / variance. Of these, {}: {:.1f}% of capital but {:.1f}% of risk "
               "(x{:.2f}). Others: {}. A small, high-beta, volatile name can use far more risk than its weight suggests; diversified "
               "ETFs use less. Largest absolute risk users overall: {}. This is the diagnostic use of risk budgeting.").format(
        top, 100 * run["w"][top], 100 * rc[top][0], rc[top][1],
        ", ".join("{} x{:.2f}".format(t, rc[t][1]) for t in opts if t != top),
        ", ".join("{} {:.1f}%".format(t, 100 * rc[t][0]) for t in order))
    return dict(title="WHO IS USING THE RISK BUDGET?", tag="LECTURE 3  |  RISK BUDGETING (MCTR / ACTR)",
                setup="Capital weights don't show where the risk is. Decompose the fund's volatility position by position.",
                rows=rows, question="Which holding uses the most risk per dollar invested (% of risk / % of capital)?",
                opts=[o for o in opts], ans=ans, explain=explain, act=None)


def rd_ev_attrib(g, run):
    rng = g.rng
    st = rd_stats(run["w"])
    if rng.random() < 0.3:
        rb = rng.choice([0.04, 0.05, 0.06, -0.04, -0.05])
        wb = st["bw"]["Energy"]
        a = (0 - wb) * rb
        opts, ans = _rd_num_opts(rng, a, [-a, wb * rb * 0.5, 0.0], lambda x: "{:+.2f}%".format(100 * x), 0.002)
        rows = [("SECTOR", "Energy", RD_COLOR["Energy"]), ("FUND WEIGHT", "0.0%  (IPS fossil-fuel exclusion)", WHITE),
                ("BENCHMARK WEIGHT", "{:.1f}%".format(100 * wb), WHITE), ("ENERGY RETURN", "{:+.1f}% this month".format(100 * rb), GOLD)]
        explain = ("Allocation A = (wP - wB) x rB = (0 - {:.3f}) x {:+.3f} = {:+.2f}%. With no energy held there is no selection or interaction "
                   "effect. The Energy lock is a policy choice that costs (or saves) the fund every time oil stocks move - it is also the "
                   "biggest single source of TCF's tracking error.").format(wb, rb, 100 * a)
        return dict(title="ATTRIBUTION: THE ENERGY LOCK", tag="LECTURE 5  |  BRINSON ATTRIBUTION",
                    setup="Energy rallied this month and the fund holds none. Quantify what the IPS exclusion did to relative performance.",
                    rows=rows, question="What was Energy's allocation effect?", opts=opts, ans=ans, explain=explain, act=None)
    secs = sorted([s for s in RD_SECTORS if s != "Energy"], key=lambda s: -abs(st["act"][s]))[:4]
    sec = rng.choice(secs)
    wp, wb = st["ws"][sec], st["bw"][sec]
    rb = rng.choice([-0.06, -0.04, -0.03, 0.03, 0.04, 0.05, 0.07])
    rp = rb + rng.choice([-0.02, -0.015, 0.015, 0.02, 0.025])
    A, S, I = (wp - wb) * rb, wb * (rp - rb), (wp - wb) * (rp - rb)
    tot = A + S + I
    opts, ans = _rd_num_opts(rng, tot, [A, S, A + S - I, wp * rp - wb * rb + 0.004], lambda x: "{:+.2f}%".format(100 * x), 0.0008)
    rows = [("SECTOR", sec, RD_COLOR[sec]),
            ("FUND WEIGHT  wP", "{:.1f}%".format(100 * wp), WHITE), ("BENCHMARK WEIGHT  wB", "{:.1f}%".format(100 * wb), WHITE),
            ("FUND'S SECTOR RETURN  rP", "{:+.1f}%".format(100 * rp), WHITE), ("BENCHMARK SECTOR RETURN  rB", "{:+.1f}%".format(100 * rb), WHITE),
            ("WEIGHTS", "beginning-of-month (best practice)", GREY)]
    explain = ("A = (wP-wB) x rB = {:+.2f}%;  S = wB x (rP-rB) = {:+.2f}%;  I = (wP-wB) x (rP-rB) = {:+.2f}%;  total = {:+.2f}%. "
               "Allocation asks 'did we overweight a sector that did well?', selection 'did our picks beat the sector?', interaction "
               "is the joint effect. Summed monthly over a report period (arithmetic linking) they explain the fund's active return.").format(
        100 * A, 100 * S, 100 * I, 100 * tot)
    return dict(title="MONTH-END ATTRIBUTION: " + sec.upper(), tag="LECTURE 5  |  BRINSON ATTRIBUTION",
                setup="Month-end report. Using the fund's actual sector tilt, explain this sector's contribution to active return.",
                rows=rows, question="What is {}'s total active contribution (A + S + I)?".format(sec), opts=opts, ans=ans, explain=explain, act=None)


def rd_ev_perf(g, run):
    rng = g.rng
    v = rng.randrange(3)
    if v == 0:
        te = round(100 * rd_stats(run["w"])["te"], 1)
        ar = rng.choice([-0.6, 0.5, 0.8, 1.4, 1.9, 2.6, 3.2])
        ir = ar / te
        label = "underperformance" if ir < 0 else ("modest value added" if ir < 0.3 else ("good active management" if ir < 0.6 else "very strong performance"))
        correct = "{:.2f} - {}".format(ir, label)
        wrong = ["{:.2f} - {}".format(ar / RD_SIGMA_M / 100, "modest value added"),
                 "{:.2f} - {}".format(te / abs(ar), "very strong performance"),
                 "{:.2f} - {}".format(ir, "very strong performance" if label != "very strong performance" else "modest value added")]
        opts, ans = _rd_opts(rng, correct, wrong)
        rows = [("ACTIVE RETURN", "{:+.1f}% a year vs the blended benchmark".format(ar), WHITE),
                ("TRACKING ERROR", "{:.1f}%  (today's ex-ante estimate)".format(te), WHITE),
                ("SCALE", "<0 under | ~0.2 modest | ~0.4 good | 0.6+ very strong", GREY)]
        explain = ("IR = active return / tracking error = {:+.1f}% / {:.1f}% = {:.2f} -> {}. IR rewards CONSISTENT outperformance: two "
                   "managers with the same 2% active return differ if one needs 8% tracking error and the other 3%.").format(ar, te, ir, label)
        return dict(title="IC QUESTION: WERE WE SKILLED?", tag="LECTURE 5  |  INFORMATION RATIO",
                    setup="A committee member asks whether the fund's outperformance was worth the active risk it took.",
                    rows=rows, question="What is the information ratio, and how good is it?", opts=opts, ans=ans, explain=explain, act=None)
    if v == 1:
        up_b, dn_b = rng.choice([8.0, 10.0, 12.0]), rng.choice([-8.0, -10.0, -6.0])
        up_p = up_b * rng.choice([0.85, 1.1, 1.2])
        dn_p = dn_b * rng.choice([0.7, 0.8, 1.15])
        uc, dc = 100 * up_p / up_b, 100 * dn_p / dn_b
        desc = lambda u, d: "Up capture {:.0f}%, down capture {:.0f}%".format(u, d)
        good = uc > 100 and dc < 100
        correct = desc(uc, dc) + (" - the ideal asymmetry" if good else "")
        wrong = [desc(dc, uc), desc(up_p, -dn_p), desc(100 * up_b / up_p, 100 * dn_b / dn_p)]
        opts, ans = _rd_opts(rng, correct, wrong)
        rows = [("UP MONTHS", "fund {:+.1f}%  vs benchmark {:+.1f}%".format(up_p, up_b), GREEN),
                ("DOWN MONTHS", "fund {:+.1f}%  vs benchmark {:+.1f}%".format(dn_p, dn_b), RED)]
        explain = ("Upside capture = fund / benchmark in up markets = {:.1f}/{:.1f} = {:.0f}%. Downside capture = {:.1f}/{:.1f} = {:.0f}%. "
                   "Best combination: above 100% up, below 100% down - the fund keeps more of the rallies than of the sell-offs.").format(
            up_p, up_b, uc, dn_p, dn_b, dc)
        return dict(title="UP- AND DOWN-MARKET BEHAVIOUR", tag="LECTURE 5  |  CAPTURE RATIOS",
                    setup="Prospective donors want to know how the fund behaves when markets rise versus when they fall.",
                    rows=rows, question="What are the fund's capture ratios?", opts=opts, ans=ans, explain=explain, act=None)
    rs = rng.choice([(-0.5, 0.35, 0.27), (0.3, -0.2, 0.1), (-0.3, 0.4, 0.05), (0.25, -0.35, 0.3)])
    arith = sum(rs) / 3
    geo = (math.prod(1 + r for r in rs)) ** (1 / 3) - 1
    opts, ans = _rd_num_opts(rng, geo, [arith, math.prod(1 + r for r in rs) - 1, geo / 3], lambda x: "{:+.1f}% a year".format(100 * x), 0.01)
    rows = [("YEAR 1", "{:+.0f}%".format(100 * rs[0]), WHITE), ("YEAR 2", "{:+.0f}%".format(100 * rs[1]), WHITE),
            ("YEAR 3", "{:+.0f}%".format(100 * rs[2]), WHITE), ("ARITHMETIC MEAN", "{:+.1f}%".format(100 * arith), GREY)]
    explain = ("Geometric mean = (product of (1+R))^(1/3) - 1 = {:+.1f}%, below the arithmetic {:+.1f}%. The arithmetic mean overstates "
               "compound growth whenever returns vary - and the gap widens with volatility. Time-weighted (geometric) returns are the GIPS "
               "standard for judging a manager, because they ignore cash flows the manager doesn't control.").format(100 * geo, 100 * arith)
    return dict(title="THE NUMBER FOR THE ANNUAL REPORT", tag="LECTURE 5  |  ARITHMETIC vs GEOMETRIC RETURNS",
                setup="A sleeve of the fund had a bumpy three years. The annual report needs its compound annual growth rate.",
                rows=rows, question="What was the compound (geometric) average return?", opts=opts, ans=ans, explain=explain, act=None)


def rd_ev_factor(g, run):
    rng = g.rng
    if rng.random() < 0.65:
        smb, hml, mom = rng.choice([-0.25, 0.30]), rng.choice([-0.35, 0.30]), rng.choice([-0.20, 0.25])
        size = "large-cap" if smb < 0 else "small-cap"
        style = "growth" if hml < 0 else "value"
        tilt = "momentum (recent winners)" if mom > 0 else "contrarian (recent losers)"
        correct = "{} {} with a {} tilt".format(size.capitalize(), style, tilt)
        alt = lambda a, b, c: "{} {} with a {} tilt".format(a.capitalize(), b, c)
        wrong = [alt("small-cap" if smb < 0 else "large-cap", style, tilt), alt(size, "value" if hml < 0 else "growth", tilt),
                 alt(size, style, "contrarian (recent losers)" if mom > 0 else "momentum (recent winners)")]
        opts, ans = _rd_opts(rng, correct, wrong)
        rows = [("ALPHA", "+0.08% a month  (t = 0.9)", WHITE), ("MARKET  (Rm - Rf)", "1.02", WHITE),
                ("SMB  (small minus big)", "{:+.2f}".format(smb), GOLD), ("HML  (value minus growth)", "{:+.2f}".format(hml), GOLD),
                ("MOM  (winners minus losers)", "{:+.2f}".format(mom), GOLD), ("MODEL", "Carhart 4-factor, monthly returns", GREY)]
        explain = ("Negative SMB = tilted to big companies; negative HML = growth (low book-to-market); positive MOM = holds recent winners. "
                   "Here: {}. Alpha isn't significant (t < 2): once factor tilts are counted, there's no proof of stock-picking skill - "
                   "a fund can look skilled just by loading on rewarded factors. TCF's mega-caps (MSFT, JPM, SPGI) push SMB negative.").format(correct.lower())
        return dict(title="FACTOR FINGERPRINT", tag="LECTURE 4  |  FAMA-FRENCH / CARHART FACTORS",
                    setup="A (hypothetical) regression of TCF's monthly excess returns on the Carhart four-factor model came back.",
                    rows=rows, question="What style does this fund really have?", opts=opts, ans=ans, explain=explain, act=None)
    bt = rng.choice([8.0, 10.0, 12.0, 14.0])
    correct = "About {:.0f}% - roughly half the backtest".format(bt / 2)
    wrong = ["About {:.0f}% - the backtest is the best estimate".format(bt), "About {:.0f}% - it should improve once known".format(bt * 1.5),
             "Zero - every anomaly disappears immediately"]
    opts, ans = _rd_opts(rng, correct, wrong)
    rows = [("STRATEGY", "Screen: high earnings yield + high return on capital", WHITE),
            ("BACKTEST", "{:.0f}% a year long-short premium before publication".format(bt), GOLD),
            ("STATUS", "the paper is now published and widely known", GREY)]
    explain = ("McLean & Pontiff (2016): anomaly returns fall by about 50% after publication, as arbitrageurs trade them away and some "
               "results were data-mined. Expect ~{:.0f}% at best, before trading costs (momentum-type turnover can eat much more).").format(bt / 2)
    return dict(title="SCREEN PITCH: A MAGIC FORMULA?", tag="LECTURE 4  |  ANOMALIES & POST-PUBLICATION DECAY",
                setup="An analyst wants to pick TCF's next names with a published 'magic formula' screen and quotes its backtest.",
                rows=rows, question="What premium should the committee realistically expect going forward?", opts=opts, ans=ans, explain=explain, act=None)


def rd_ev_cycle(g, run):
    rng = g.rng
    st = rd_stats(run["w"])
    if rng.random() < 0.5:
        sleeve = rng.choice(["CA", "US"])
        if sleeve == "CA":
            correct = "Overweight Financials (XFN)"
            wrong = ["Overweight Energy (XEG)", "Overweight Utilities (XUT)", "Overweight Materials (XMA)"]
            stage, why = "early recovery", ("Early recovery favours Financials and Discretionary: low/falling rates and easing credit help "
                                            "borrowing and bank margins as the curve steepens. Utilities are a slowdown trade, Materials a "
                                            "late-cycle trade, and Energy is excluded by the IPS anyway.")
        else:
            correct = "Overweight Materials (XLB)"
            wrong = ["Overweight Energy (XLE)", "Overweight Cons. Discretionary (XLY)", "Overweight Info Tech (XLK)"]
            stage, why = "late cycle", ("Late cycle favours Materials and Energy: demand has outrun commodity supply and inflation is "
                                        "peaking. Energy fits the clock but the IPS excludes fossil fuels, so Materials is the only legal late-cycle "
                                        "tilt. Discretionary is an early-recovery trade; Tech a mid-cycle one.")
        opts, ans = _rd_opts(rng, correct, wrong)
        rows = [("CANADA", "BoC 2.25% on hold, unemployment 6.4% falling, slack", CYAN),
                ("UNITED STATES", "Fed debating hikes, core CPI rebounding, AI capex", CYAN),
                ("LECTURE 2 READ", "Canada looks early-cycle; the US looks later-cycle", GOLD),
                ("YOUR TASK", "tilt the {} sleeve ({})".format("Canadian" if sleeve == "CA" else "US", stage), WHITE)]
        return dict(title="SECTOR CLOCK: TWO CYCLES", tag="LECTURE 2  |  BUSINESS-CYCLE SECTOR ROTATION",
                    setup="The IC wants one sector tilt per sleeve, because the two economies are at different stages (Sept 2026 read).",
                    rows=rows, question="Which tilt fits the {} sleeve?".format("Canadian" if sleeve == "CA" else "US"),
                    opts=opts, ans=ans, explain=why + " A single macro view applied to both sleeves would be too blunt.", act=None)
    sec = rng.choice(["Health Care", "Utilities", "Cons. Staples", "Industrials", "Materials", "Financials"])
    b = RD_BENCH[sec]
    lo, hi = RD_BAND[sec]
    wopt = hi if rng.random() < 0.6 else lo
    k = rng.choice([0.25, 0.5, 0.75])
    fin = b + k * (wopt - b)
    opts, ans = _rd_num_opts(rng, fin, [wopt, b + (1 - k) * (wopt - b), k * wopt], lambda x: "{:.1f}%".format(x), 0.6)
    rows = [("SECTOR", sec, RD_COLOR[sec]), ("BENCHMARK WEIGHT", "{:.1f}%".format(b), WHITE),
            ("OPTIMIZER SAYS", "{:.1f}%  (sitting on its band limit)".format(wopt), GOLD),
            ("SHRINKAGE", "kappa = {:.2f}".format(k), WHITE)]
    explain = ("w_final = w_b + kappa x (w_opt - w_b) = {:.1f} + {:.2f} x ({:.1f} - {:.1f}) = {:.1f}%. Mean-variance output is unstable and "
               "loves corner solutions; implementing only part of the tilt keeps most of the Sharpe gain with much less tracking error "
               "(Lecture 2: kappa 0.5 kept Sharpe 0.321 vs 0.323 with 30% less TE).").format(b, k, wopt, b, fin)
    return dict(title="TAMING THE OPTIMIZER", tag="LECTURE 2  |  SHRINKAGE TOWARD THE BENCHMARK",
                setup="The mean-variance optimizer pushed a sector all the way to its band. The IC asks you to shrink it toward the benchmark.",
                rows=rows, question="What weight do you implement?", opts=opts, ans=ans, explain=explain, act=None)


RD_TOOLKIT = [
    ("Hold no oil & gas companies, as the IPS fossil-fuel exclusion requires.", "Prevention & avoidance",
     "Not taking a risk at all is avoidance - it also gives up the opportunity (and creates tracking error vs the benchmark)."),
    ("Hold 30+ positions and let any single-stock blow-up wash out.", "Acceptance (self-insure / diversify)",
     "Bearing a risk deliberately, within tolerance, and diversifying it is acceptance."),
    ("Buy put options on XIT ahead of a crowded tech earnings season.", "Shifting (derivatives)",
     "Derivatives reshape the payoff distribution - shifting is the most common tool for financial risk. BUT the TCF IPS prohibits derivatives, so the fund itself could not do this."),
    ("Lock the CAD/USD rate for next week's FX trade with a forward contract.", "Shifting (derivatives)",
     "A forward locks in an outcome at zero up-front cost - risk shifting. The TCF IPS bans derivatives, so the fund manages FX through its 70/30 CAD/USD band instead."),
    ("Pay an insurer a premium to cover losses from a trading error.", "Transfer (insurance)",
     "Paying someone else to bear the risk is transfer; it works through pooling of uncorrelated risks."),
]
RD_LIMITS = [
    ("Losses pile up slowly for weeks, never breaching the daily VaR limit.", "Stop-loss limit",
     "Stop-loss limits target VaR's blind spot: trending losses that stay under the daily limit but compound."),
    ("A winning stock quietly grows to 12% of the fund.", "Position limit",
     "Position limits (the IPS caps single stocks at 6% when bought and 8% at any time) control concentration and event risk that VaR handles poorly."),
    ("The IC wants to know the loss if 2008 repeated tomorrow.", "Scenario limit / stress test",
     "Scenario limits cap the estimated loss under a defined stress; breaching one forces corrective action."),
    ("The fund drifts far from the benchmark without anyone deciding to.", "Tracking-error budget",
     "An ex-ante TE budget (e.g. 5%) bounds benchmark-relative risk - the key metric for an active, benchmarked equity fund."),
]


def rd_ev_toolkit(g, run):
    rng = g.rng
    if rng.random() < 0.5:
        sit, correct, why = rng.choice(RD_TOOLKIT)
        pool = ["Prevention & avoidance", "Acceptance (self-insure / diversify)", "Transfer (insurance)", "Shifting (derivatives)"]
        title, tag, q = "RISK MODIFICATION", "RISK MANAGEMENT  |  FOUR WAYS TO MODIFY RISK", "Which risk-modification strategy is this?"
    else:
        sit, correct, why = rng.choice(RD_LIMITS)
        pool = ["Stop-loss limit", "Position limit", "Scenario limit / stress test", "Tracking-error budget"]
        title, tag, q = "WHICH CONTROL CATCHES IT?", "RISK MANAGEMENT  |  TURNING TOLERANCE INTO LIMITS", "Which control is designed for this?"
    opts, ans = _rd_opts(rng, correct, [p for p in pool if p != correct])
    rows = [("SITUATION", "", GOLD)] + [("", ln, WHITE) for ln in wrap(sit, 13, 620)]
    explain = why + " No single control or measure is enough on its own - a well-run book combines a risk budget, position limits and a stop-loss."
    return dict(title=title, tag=tag, setup="Risk management is choosing which risks to take, not avoiding them all. Classify the action.",
                rows=rows, question=q, opts=opts, ans=ans, explain=explain, act=None)


RD_EVENTS = {"pitch": rd_ev_pitch, "stress": rd_ev_stress, "var": rd_ev_var, "contrib": rd_ev_contrib, "attrib": rd_ev_attrib,
             "perf": rd_ev_perf, "factor": rd_ev_factor, "cycle": rd_ev_cycle, "toolkit": rd_ev_toolkit}
RD_DAYS = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY"]
RD_TRACK = ["BOOK", "MON", "TUE", "WED", "THU", "FRI", "REPORT"]


def rd_dashboard(s, run, x, y, w, h):
    st = rd_stats(run["w"])
    fr = frame(s, (x, y, w, h), color=BLUE, title="RISK DASHBOARD")
    cx, yy, bw = fr.x + 14, fr.y + 18, fr.w - 28
    text(s, "FUND VALUE", cx, yy, 11, CYAN, shadow=False)
    text(s, rd_money(RD_FUND_VALUE), fr.right - 14, yy - 2, 14, WHITE, "right", False)
    yy += 26
    b = st["beta"]
    ok = b <= RD_BETA_MAX
    text(s, "BETA (IPS MAX 1.2)", cx, yy, 11, CYAN, shadow=False)
    text(s, "{:.2f}".format(b), fr.right - 14, yy - 2, 14, GREEN if ok else RED, "right", False)
    r = pygame.Rect(cx, yy + 17, bw, 9)
    pygame.draw.rect(s, DGREY, r)
    lo = r.x
    hi = r.x + int(bw * (RD_BETA_MAX - 0.6) / 0.8)
    pygame.draw.rect(s, (40, 90, 60), (lo, r.y, hi - lo, r.h))
    mx = r.x + int(bw * max(0, min(1, (b - 0.6) / 0.8)))
    pygame.draw.rect(s, GREEN if ok else RED, (mx - 2, r.y - 3, 5, r.h + 6))
    yy += 38
    te = 100 * st["te"]
    text(s, "EX-ANTE TRACKING ERROR", cx, yy, 11, CYAN, shadow=False)
    text(s, "{:.2f}%".format(te), fr.right - 14, yy - 2, 14, GREEN if te <= RD_TE_BUDGET else RED, "right", False)
    bar(s, (cx, yy + 17, bw, 9), te / 8.0, GREEN if te <= RD_TE_BUDGET else RED, limit=RD_TE_BUDGET / 8.0)
    yy += 38
    for lbl, val, col in [("1-DAY VaR 95%", rd_money(st["var95"]), WHITE), ("1-DAY VaR 99%", rd_money(st["var99"]), WHITE),
                          ("STD DEV (IPS < 20%)", "{:.1f}%".format(100 * st["sigma"]), GREEN if st["sigma"] < 0.20 else RED),
                          ("USD EXPOSURE (25-35%)", "{:.1f}%".format(100 * st["usd"]), GREEN if RD_USD_BAND[0] <= 100 * st["usd"] <= RD_USD_BAND[1] else RED),
                          ("SECTORS HELD (MIN 7)", str(st["nsec"]), GREEN if st["nsec"] >= RD_MIN_SECTORS else RED),
                          ("LARGEST STOCK (MAX 8%)", "{} {:.1f}%".format(st["big"][1], 100 * st["big"][0]),
                           GREEN if st["big"][0] * 100 <= RD_STOCK_CAP + 1e-6 else RED),
                          ("SECTOR BANDS", "all inside" if not st["breaches"] else "BREACH: " + ", ".join(st["breaches"]),
                           GREEN if not st["breaches"] else RED),
                          ("CASH (IPS 1-10%)", "{:.1f}%".format(100 * st["cash"]), GREEN if RD_CASH_BAND[0] <= 100 * st["cash"] + 1e-9 <= RD_CASH_BAND[1] else RED)]:
        text(s, lbl, cx, yy, 11, CYAN, shadow=False)
        text(s, fit(val, 13, bw - 120), fr.right - 14, yy - 2, 13, col, "right", False)
        yy += 24
    yy += 4
    pygame.draw.line(s, DGREY, (cx, yy), (fr.right - 14, yy), 1)
    yy += 10
    text(s, "IC TRUST", cx, yy, 11, PINK, shadow=False)
    for k in range(3):
        heart(s, fr.right - 92 + k * 26, yy - 2, 3, PINK if k < run["hearts"] else DGREY)
    yy += 26
    text(s, "SCORE", cx, yy, 11, PINK, shadow=False)
    text(s, "{}".format(run["points"]), fr.right - 14, yy - 2, 14, GOLD, "right", False)
    yy += 22
    if run["streak"] >= 2:
        text(s, "STREAK x{}".format(run["streak"]), cx, yy, 12, YELLOW, shadow=False)
    return st


def rd_book(s, w, x, y, cw=316, rows_per_col=22, lh=21):
    """Draw the fund's holdings grouped by sector (two columns)."""
    lines = []
    ws = rd_sector_w(w)
    for sec in RD_SECTORS + ["Cash"]:
        held = sorted([t for t in w if RD_INFO[t]["sector"] == sec], key=lambda t: -w[t])
        if sec == "Energy":
            lines.append(("H", sec, "0.0%  excluded by IPS"))
            continue
        if not held:
            continue
        tot = sum(w[t] for t in held)
        lines.append(("H", sec, "{:.1f}%".format(100 * tot) + ("" if sec == "Cash" else "  (band {:.0f}-{:.0f})".format(*RD_BAND[sec]))))
        for t in held:
            lines.append(("R", t, sec))
    for i, ln in enumerate(lines):
        cx = x + (i // rows_per_col) * (cw + 12)
        yy = y + (i % rows_per_col) * lh
        if ln[0] == "H":
            col = RD_COLOR[ln[1]]
            pygame.draw.rect(s, col, (cx, yy + 3, 6, 13))
            text(s, ln[1].upper(), cx + 12, yy + 1, 12, col, shadow=False)
            text(s, ln[2], cx + cw, yy + 1, 11, GREY, "right", False)
        else:
            t = ln[1]
            i_ = RD_INFO[t]
            text(s, t, cx + 12, yy + 1, 12, WHITE, shadow=False)
            text(s, fit(i_["name"], 11, cw - 156), cx + 70, yy + 2, 11, GREY, shadow=False)
            text(s, i_["ccy"], cx + cw - 76, yy + 2, 10, DGREY, shadow=False)
            text(s, "{:.1f}%".format(100 * w[t]), cx + cw, yy + 1, 12, WHITE, "right", False)


class RDBriefState(State):
    track, stage = RD_TRACK, "BOOK"

    def __init__(self, g):
        super().__init__(g)
        types = ["pitch", "stress"] + g.rng.sample(["var", "contrib", "attrib", "perf", "factor", "cycle", "toolkit"], 3)
        g.rng.shuffle(types)
        w = rd_start_weights()
        g.rd_run = dict(w=w, types=types, day=0, hearts=3, points=0, streak=0, log=[], trades=[], pitched=set(), stats0=rd_stats(dict(w)))

    def start(self):
        self.g.goto(RDDayState(self.g, 0))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self.start()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "RISK DESK")
        self.home_btn(s)
        run = self.g.rd_run
        text_outline(s, "RISK DESK: ONE WEEK AS TCF'S RISK OFFICER", W // 2, 62, 22, YELLOW, px=2)
        text(s, RD_ASOF, W // 2, 90, 11, PINK, "center", False)
        fr = frame(s, (24, 116, 664, 506), color=BLUE, title="THE BOOK - EVERY TCF HOLDING")
        rd_book(s, run["w"], fr.x + 14, fr.y + 16)
        fr2 = frame(s, (700, 116, 300, 506), color=PINK, title="THE RULES", title_color=PINK)
        rules = ["Benchmark: 70% TSX + 30% S&P 500 (Lecture 2)",
                 "TCF IPS (Mar 2026): sector bands = benchmark +/- 10pp",
                 "No fossil-fuel companies (oil, gas, energy services, gas utilities)",
                 "Stocks: max 6% when bought, 8% at any time",
                 "CAD/USD 70/30 (+/-5%), cash 1-10%, 7+ sectors",
                 "Long-only: no derivatives, no margin. Beta <= 1.2x",
                 "Risk-lecture example: ex-ante TE budget 5%",
                 "Each day: one task from the lectures",
                 "Right answer: +100 (+25 per streak step)",
                 "Wrong answer: lose 1 IC-trust heart",
                 "Approved trades change the book and the dashboard",
                 "Watchlist: {} more names (TD, NVDA, SHOP, CNR, LLY...) can be pitched".format(len(RD_UNIVERSE))]
        yy = fr2.y + 18
        for r_ in rules:
            heart(s, fr2.x + 12, yy + 4, 1)
            yy = text_wrap(s, r_, fr2.x + 26, yy, fr2.w - 40, 10, WHITE, line_h=14) + 5
        text_wrap(s, "Betas and volatilities are illustrative teaching inputs (as in Lecture 2), not estimates.",
                  fr2.x + 14, fr2.bottom - 44, fr2.w - 28, 9, GREY, line_h=12)
        b0 = (24, 636, 220, 48)
        button(s, b0, "READ THE IPS", self.hot(b0), color=BLUE, size=14)
        self.add_btn(b0, lambda: self.g.goto(IPSRefState(self.g, back=self)))
        br = (W - 284, 636, 260, 48)
        button(s, br, "START THE WEEK >", self.hot(br), size=15)
        self.add_btn(br, self.start)


class RDDayState(State):
    track = RD_TRACK

    def __init__(self, g, day):
        super().__init__(g)
        self.day = day
        self.stage = RD_TRACK[day + 1]
        run = g.rd_run
        self.ev = RD_EVENTS[run["types"][day]](g, run)
        self.chosen = None
        self.msg = None
        self.book = False

    def enter(self):
        self.g.sfx.play("page")

    def choose(self, k):
        if self.chosen is not None or self.book:
            return
        run = self.g.rd_run
        self.chosen = k
        ok = k == self.ev["ans"]
        alarm = False
        if self.ev["act"]:
            self.msg, alarm = self.ev["act"](k)
        if ok:
            run["streak"] += 1
            run["points"] += 100 + 25 * (run["streak"] - 1)
            self.g.sfx.play("good")
        else:
            run["streak"] = 0
            run["hearts"] -= 1
            self.g.sfx.play("bad")
        if alarm:
            self.g.sfx.play("bad")
        run["log"].append((RD_DAYS[self.day], self.ev["title"], self.ev["tag"], ok))

    def next(self):
        if self.chosen is None:
            return
        run = self.g.rd_run
        if run["hearts"] <= 0 or self.day >= len(RD_DAYS) - 1:
            self.g.goto(RDReportState(self.g))
        else:
            self.g.goto(RDDayState(self.g, self.day + 1))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN:
            if pygame.K_1 <= e.key <= pygame.K_4:
                self.choose(e.key - pygame.K_1)
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.next()
            elif e.key == pygame.K_b:
                self.book = not self.book

    def toggle_book(self):
        self.book = not self.book

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "RISK DESK")
        self.home_btn(s)
        run, ev = self.g.rd_run, self.ev
        rd_dashboard(s, run, 24, 104, 290, 518)
        x0, wd = 330, 670
        text(s, RD_DAYS[self.day], x0, 64, 13, PINK)
        text(s, ev["tag"], x0 + 110, 66, 11, CYAN, shadow=False)
        fr = frame(s, (x0, 92, wd, 530), color=BLUE)
        text(s, ev["title"], fr.x + 16, fr.y + 14, 18, YELLOW)
        text_wrap(s, ev["setup"], fr.x + 16, fr.y + 42, fr.w - 32, 13, WHITE, line_h=16, max_lines=3)
        box = pygame.Rect(fr.x + 12, fr.y + 96, fr.w - 24, 176)
        if self.chosen is None:
            pygame.draw.rect(s, BLACK, box, border_radius=8)
            yy = box.y + 10
            for lbl, val, col in ev["rows"][:8]:
                if lbl:
                    text(s, lbl, box.x + 12, yy, 11, CYAN, shadow=False)
                    text(s, fit(val, 13, box.w - 214), box.x + 200, yy - 1, 13, col, shadow=False)
                else:
                    text(s, val, box.x + 12, yy - 1, 13, col, shadow=False)
                yy += 20
        else:
            ok = self.chosen == ev["ans"]
            pygame.draw.rect(s, (20, 50, 36) if ok else (60, 16, 30), box, border_radius=8)
            pygame.draw.rect(s, GREEN if ok else RED, box, 2, border_radius=8)
            text(s, "CORRECT!" if ok else "NOT QUITE.", box.x + 12, box.y + 8, 15, GREEN if ok else RED)
            text(s, fit("Answer: " + ev["opts"][ev["ans"]], 12, box.w - 140), box.x + 128, box.y + 10, 12, GREEN, shadow=False)
            text_wrap(s, ev["explain"], box.x + 12, box.y + 32, box.w - 24, 11, WHITE, line_h=14, max_lines=10)
        text_wrap(s, ev["question"], fr.x + 16, fr.y + 282, fr.w - 32, 15, PINK, line_h=18, max_lines=2)
        for k, opt in enumerate(ev["opts"]):
            r = pygame.Rect(fr.x + 12, fr.y + 324 + k * 50, fr.w - 24, 44)
            col, fill = BLUE, PANEL
            if self.chosen is not None:
                if k == ev["ans"]:
                    col, fill = GREEN, (20, 60, 40)
                elif k == self.chosen:
                    col, fill = RED, (70, 16, 30)
            elif r.collidepoint(self.mouse):
                col = PINK
            frame(s, r, color=col, fill=fill)
            text(s, str(k + 1), r.x + 18, r.y + 11, 18, PINK)
            text(s, fit(opt, 14, r.w - 70), r.x + 50, r.y + 13, 14, WHITE)
            self.add_btn(r, lambda k=k: self.choose(k), sound=None)
        if self.msg:
            alarm = self.msg.startswith("COMPLIANCE")
            col = RED if alarm and int(self.t * 4) % 2 else (GOLD if alarm else GREEN)
            text_wrap(s, self.msg, x0, 628, wd - 250, 12, col, line_h=15, max_lines=3)
        b1 = (24, 636, 150, 46)
        button(s, b1, "BOOK (B)", self.hot(b1), color=BLUE, size=13)
        self.add_btn(b1, self.toggle_book, sound="page")
        if self.chosen is not None:
            last = run["hearts"] <= 0 or self.day >= len(RD_DAYS) - 1
            br = (W - 234, 636, 210, 46)
            button(s, br, "WEEK REPORT >" if last else "NEXT DAY >", self.hot(br), size=14)
            self.add_btn(br, self.next)
        elif not self.msg:
            text(s, "Press 1-4 or click an answer.  B = view the whole book.", x0, 648, 12, GREY, shadow=False)
        if self.book:
            ov = frame(s, (24, 96, 976, 530), color=PINK, fill=BLACK, title="THE BOOK RIGHT NOW (click or press B to close)", title_color=PINK)
            rd_book(s, run["w"], ov.x + 14, ov.y + 20, cw=304, rows_per_col=16, lh=29)
            self.btns = [(ov, self.toggle_book, "page")]


class RDReportState(State):
    track, stage = RD_TRACK, "REPORT"

    def __init__(self, g):
        super().__init__(g)
        run = g.rd_run
        n = len(RD_DAYS)
        max_pts = sum(100 + 25 * i for i in range(n))
        self.score = 100 * run["points"] / max_pts
        self.st0, self.st1 = run["stats0"], rd_stats(run["w"])
        g.record("rd", self.score, correct=sum(1 for x in run["log"] if x[3]), trades=len(run["trades"]))
        L = ["RISK DESK REPORT - {}".format(g.name), datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), RD_ASOF, "",
             "Score {:.0f}/100 | IC trust hearts left {} | points {}".format(self.score, max(0, run["hearts"]), run["points"]), "", "THE WEEK"]
        L += ["  {:<9} {:<4} {}  [{}]".format(d, "OK" if ok else "MISS", t, tag) for d, t, tag, ok in run["log"]]
        L += ["", "TRADES"] + (["  " + x for x in run["trades"]] or ["  none"])
        L += ["", "RISK DASHBOARD          START      END"]
        for lbl, k, f in [("Beta", "beta", "{:.2f}"), ("Ex-ante TE", "te", "{:.2%}"), ("Volatility", "sigma", "{:.2%}")]:
            L.append("  {:<20} {:>8} {:>8}".format(lbl, f.format(self.st0[k]), f.format(self.st1[k])))
        L.append("  {:<20} {:>8} {:>8}".format("1-day VaR 95%", rd_money(self.st0["var95"]), rd_money(self.st1["var95"])))
        L += ["", "Illustrative single-index risk inputs (Lecture 2 style); replace with estimates before real use."]
        self.path = g.save_report("riskdesk", L)

    def enter(self):
        self.g.sfx.play("fanfare" if self.g.rd_run["hearts"] > 0 else "bad")

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "RISK DESK")
        run = self.g.rd_run
        gr, title = grade_for(self.score)
        alive = run["hearts"] > 0
        text_outline(s, ("WEEK SURVIVED!" if alive else "THE IC LOST TRUST") + "   {} - {}".format(gr, title), W // 2, 62, 22, YELLOW if alive else RED, px=2)
        text(s, "Score {:.0f}/100   |   {} points   |   hearts left {}".format(self.score, run["points"], max(0, run["hearts"])), W // 2, 96, 14, PINK, "center")
        fr = frame(s, (24, 124, 600, 300), color=BLUE, title="THE WEEK")
        yy = fr.y + 18
        for d, t, tag, ok in run["log"]:
            text(s, ("OK  " if ok else "X   ") + d, fr.x + 14, yy, 13, GREEN if ok else RED, shadow=False)
            text(s, fit(t, 13, fr.w - 160), fr.x + 140, yy, 13, WHITE, shadow=False)
            text(s, fit(tag, 11, fr.w - 160), fr.x + 140, yy + 18, 11, GREY, shadow=False)
            yy += 48
        fr2 = frame(s, (640, 124, 360, 300), color=PINK, title="DASHBOARD: START -> END", title_color=PINK)
        yy = fr2.y + 22
        for lbl, a, b in [("Beta", "{:.2f}".format(self.st0["beta"]), "{:.2f}".format(self.st1["beta"])),
                          ("Ex-ante TE", "{:.2f}%".format(100 * self.st0["te"]), "{:.2f}%".format(100 * self.st1["te"])),
                          ("Volatility", "{:.1f}%".format(100 * self.st0["sigma"]), "{:.1f}%".format(100 * self.st1["sigma"])),
                          ("VaR 95% (1 day)", rd_money(self.st0["var95"]), rd_money(self.st1["var95"])),
                          ("Largest stock", "{} {:.1f}%".format(self.st0["big"][1], 100 * self.st0["big"][0]),
                           "{} {:.1f}%".format(self.st1["big"][1], 100 * self.st1["big"][0])),
                          ("Sector breaches", str(len(self.st0["breaches"])), str(len(self.st1["breaches"])))]:
            text(s, lbl, fr2.x + 14, yy, 12, CYAN, shadow=False)
            text(s, a, fr2.x + 220, yy, 12, GREY, "right", False)
            text(s, "->", fr2.x + 240, yy, 12, DGREY, shadow=False)
            text(s, b, fr2.right - 14, yy, 12, WHITE, "right", False)
            yy += 30
        text(s, "Saved: " + (os.path.basename(self.path) if self.path else "-"), fr2.x + 14, fr2.bottom - 28, 10, GREEN, shadow=False)
        fr3 = frame(s, (24, 440, 976, 180), color=DGREY, fill=BLACK, title="TRADES & TAKEAWAY")
        yy = fr3.y + 18
        for x in (run["trades"] or ["No trades approved this week."])[:3]:
            text(s, "- " + x, fr3.x + 14, yy, 12, WHITE, shadow=False)
            yy += 18
        text_wrap(s, "Risk management loop: set tolerance -> measure (beta, TE, VaR, scenarios) -> act (approve, resize, reject, hedge) -> "
                     "report and review. No single number is enough: position limits, beta and tracking error do the daily work; VaR, "
                     "CVaR and stress tests are the deeper check.", fr3.x + 14, yy + 6, fr3.w - 28, 12, GREY, line_h=15)
        s.blit(sprite(self.g.avatar, 4), (W - 112, 52 - int(abs(math.sin(self.t * 6)) * (10 if alive else 0))))
        b1, b2 = (W // 2 - 250, 636, 230, 46), (W // 2 + 20, 636, 230, 46)
        button(s, b1, "NEW WEEK", self.hot(b1), color=(170, 70, 230), size=14)
        button(s, b2, "BACK TO ARCADE", self.hot(b2), size=14)
        self.add_btn(b1, lambda: self.g.launch("rd"))
        self.add_btn(b2, self.g.to_hub)




# ====================================================================================================
#  SHARED LAB HELPERS  (Stock Detective, Portfolio Architect)
#  Ex-ante risk uses a single-index model (Lecture 2 style) built only from data known at the decision
#  date: beta + sector residual + stock-specific vol. Inputs are ILLUSTRATIVE teaching values.
# ====================================================================================================
LAB_SIGMA_M = 0.16
LAB_IDIO = {"Energy": 0.20, "Materials": 0.17, "Financials": 0.12, "Industrials": 0.13, "Info Tech": 0.18, "Utilities": 0.11,
            "Cons. Staples": 0.10, "Cons. Discr.": 0.15, "Telecom": 0.14, "Real Estate": 0.14, "Health Care": 0.12}


def lab_sel(st):
    return 0.15 + 0.08 * max(0.0, st.beta - 1.0)


def lab_cov(a, b):
    c = a.beta * b.beta * LAB_SIGMA_M ** 2
    if a.sector == b.sector:
        c += LAB_IDIO.get(a.sector, 0.14) ** 2
    if a is b:
        c += lab_sel(a) ** 2
        if a.rvol:
            c = max(c - lab_sel(a) ** 2 + 0.0004, a.rvol ** 2)
    return c


def lab_vol(st):
    if st.rvol:
        return st.rvol                       # trailing 1-year realised volatility from Yahoo = ex-ante estimate
    return math.sqrt(lab_cov(st, st))


def lab_port_vol(ws, stocks):
    n = len(stocks)
    return math.sqrt(max(0.0, sum(ws[i] * ws[j] * lab_cov(stocks[i], stocks[j]) for i in range(n) for j in range(n))))


def lab_realized(ws, stocks, scn, cash=0.0):
    """Realized quarterly path of a buy-and-hold portfolio (weights drift), with stats."""
    rf = [scn.rf_q(t) for t in range(4)]
    vals = [ws[i] for i in range(len(stocks))]
    c = cash
    path = [sum(vals) + c]
    for q in range(4):
        vals = [v * (1 + stocks[i].rets[q]) for i, v in enumerate(vals)]
        c *= 1 + rf[q]
        path.append(sum(vals) + c)
    rq = [path[q + 1] / path[q] - 1 for q in range(4)]
    sd = stdev(rq)
    peak, mdd = path[0], 0.0
    for v in path:
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1)
    return dict(ret=path[-1] / path[0] - 1, vol=sd * 2, sharpe=(sum(rq[q] - rf[q] for q in range(4)) / 4) / max(1e-9, sd) * 2,
                mdd=mdd, path=[v / path[0] for v in path])


def lab_tsx(scn):
    p = [1.0]
    for r in scn.tsx_r:
        p.append(p[-1] * (1 + r))
    rq = list(scn.tsx_r)
    rf = [scn.rf_q(t) for t in range(4)]
    sd = stdev(rq)
    peak, mdd = 1.0, 0.0
    for v in p:
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1)
    return dict(ret=p[-1] - 1, vol=sd * 2, sharpe=(sum(rq[q] - rf[q] for q in range(4)) / 4) / max(1e-9, sd) * 2, mdd=mdd, path=p)


def lab_proj(v, cap):
    """Project onto {0 <= w <= cap, sum w = 1} by bisection on a shift."""
    lo, hi = min(v) - cap - 1.0, max(v) + 1.0
    for _ in range(70):
        tau = (lo + hi) / 2
        s = sum(min(cap, max(0.0, x - tau)) for x in v)
        if s > 1:
            lo = tau
        else:
            hi = tau
    w = [min(cap, max(0.0, x - hi)) for x in v]
    t = sum(w)
    return [x / t for x in w] if t > 0 else [1.0 / len(v)] * len(v)


def lab_optimize(stocks, mu, rf, cap, kind):
    n = len(stocks)
    C = [[lab_cov(a, b) for b in stocks] for a in stocks]
    w = [1.0 / n] * n
    for k in range(500):
        cw = [sum(C[i][j] * w[j] for j in range(n)) for i in range(n)]
        lr = 0.6 / (1 + k / 150)
        if kind == "MINVAR":
            grad = [-2 * x for x in cw]
        else:
            var = sum(w[i] * cw[i] for i in range(n))
            sig = math.sqrt(max(1e-12, var))
            ex = sum(mu[i] * w[i] for i in range(n)) - rf
            grad = [(mu[i] * sig - ex * cw[i] / sig) / var for i in range(n)]
            lr *= 0.05
        w = lab_proj([w[i] + lr * grad[i] for i in range(n)], cap)
    return w


def lab_hits(txt, words):
    return [w_ for w_ in words if w_ in txt]


def lab_text_score(thesis, risks):
    th, ri = thesis.lower(), risks.lower()
    metrics = ["p/e", "pe ", "p/b", "book", "earnings", "momentum", "beta", "dividend", "yield", "debt", "valuation", "cheap",
               "volatil", "sector", "growth", "value", "revenue", "margin", "ebitda", "profitab", "asset", "market cap", "size", "small", "return"]
    conn = ["because", "due to", "driven by", "since", "therefore", " so ", "which means", "given"]
    riskw = ["beta", "debt", "rate", "oil", "recession", "volatil", "concentrat", "sector", "currency", "inflation", "downturn",
             "commodity", "miss", "valuation", "leverage", "cycle", "regulat"]
    n = len(thesis.strip())
    t = (6 if n >= 120 else (3 if n >= 40 else 0)) + min(10, 4 * len(lab_hits(th, metrics))) + (4 if any(c in th for c in conn) else 0)
    r = (4 if len(risks.strip()) >= 40 else (2 if risks.strip() else 0)) + min(6, 3 * len(lab_hits(ri, riskw)))
    return min(20, t), min(10, r)


def lab_macro_strip(s, scn, y):
    m = scn.macro[0]
    items = [("BoC RATE", "{:.2f}%".format(m["rate"])), ("10Y", "{:.2f}%".format(m["y10"])), ("CPI", "{:.1f}%".format(m["cpi"])),
             ("OIL", "US${:.0f}".format(m["oil"])), ("CAD", "{:.2f}".format(m["cad"])), ("UNEMP", "{:.1f}%".format(m["unemp"])),
             ("GDP", "{:+.1f}%".format(m["gdp"])), ("TSX 12M", "{:+.0f}%".format(m.get("tsx12", 0)))]
    x = 30
    for lbl, v in items:
        text(s, lbl, x, y, 10, CYAN, shadow=False)
        x = text(s, v, x + font(10).size(lbl)[0] + 6, y - 1, 12, WHITE, shadow=False).right + 16


def lab_rng(g, salt):
    return g.rng


def lab_scenario(g):
    g.new_scenario()
    return g.scn


# ====================================================================================================
#  FACTOR ENGINE  -  Fama-French five factors + Carhart momentum + low volatility, built at the decision
#  date from information known then. Long-only "top N" versions (the academic factors are long-short).
# ====================================================================================================
FACTORS = [
    ("VALUE", "HML - value", "pb", False, "Lowest price-to-book (highest book-to-market)",
     "Cheap stocks relative to their book value. Fama-French HML: high book-to-market minus low."),
    ("SIZE", "SMB - size", "mcap", False, "Smallest market capitalisation",
     "Small companies have historically earned more than large ones (SMB: small minus big) - with more risk."),
    ("PROFITABILITY", "RMW - profitability", "opprof", True, "Highest operating profitability",
     "Operating profitability = (revenue - COGS - SG&A - interest) / book equity. RMW: robust minus weak."),
    ("INVESTMENT", "CMA - investment", "assetg", False, "Lowest total-asset growth",
     "Firms that invest conservatively (slow asset growth) have beaten aggressive investors. CMA: conservative minus aggressive."),
    ("MOMENTUM", "MOM - Carhart 12-2", "mom122", True, "Highest return from month -12 to month -2",
     "Recent winners keep winning for a while. The most recent month is skipped because short-term returns tend to reverse."),
    ("LOW VOL", "Low volatility", "vol", False, "Lowest trailing 1-year volatility",
     "Calmer stocks have delivered similar returns with less risk - the 'low-volatility anomaly'."),
]
FACTOR_KEYS = [f[0] for f in FACTORS]


def fval(st, key):
    if key == "mom122":
        return st.mom122 if st.mom122 is not None else st.mom
    if key == "vol":
        return lab_vol(st)
    return getattr(st, key)


def factor_rank(stocks, key, high):
    pool = [st for st in stocks if fval(st, key) is not None]
    return sorted(pool, key=lambda st: fval(st, key), reverse=high)


def factor_picks(stocks, n=3):
    out = {}
    pct = {st: [] for st in stocks}
    for name, _, key, high, _, _ in FACTORS:
        ranked = factor_rank(stocks, key, high)
        out[name] = ranked[:n]
        for i, st in enumerate(ranked):
            pct[st].append(1 - i / max(1, len(ranked) - 1))
    comb = sorted(stocks, key=lambda st: -(sum(pct[st]) / max(1, len(pct[st]))))
    out["COMBINED"] = comb[:n]
    return out


def port_stats(stocks, weights, scn, rebalance=False):
    """Realised stats of a long-only portfolio over the year after the decision date (net of 0.1% trading costs)."""
    monthly = all(st.rets_m for st in stocks) and len(scn.tsx_m) == 12
    steps = 12 if monthly else 4
    per_year = 12 if monthly else 4
    rets = [st.rets_m if monthly else st.rets for st in stocks]
    rf_step = scn.macro[0]["rate"] / 100 / per_year
    tot = sum(weights)
    w = [x / tot for x in weights]
    val, path, turnover = 1.0, [1.0], 1.0          # initial purchase = 100% one-way turnover
    cost = TCF["TXN_COST"]
    val *= 1 - cost
    costs = cost
    path[0] = val
    hold = [val * x for x in w]
    rr = []
    for t in range(steps):
        hold = [h * (1 + rets[i][t]) for i, h in enumerate(hold)]
        nv = sum(hold)
        if rebalance and t < steps - 1 and (monthly is False or (t + 1) % 3 == 0):
            target = [nv * x for x in w]
            traded = sum(abs(a - b) for a, b in zip(hold, target)) / 2
            turnover += traded / nv
            c = traded * cost * 2
            costs += c / nv
            nv -= c
            hold = [nv * x for x in w]
        rr.append(nv / val - 1)
        val = nv
        path.append(val)
    sd = stdev(rr) * math.sqrt(per_year)
    peak, mdd = path[0], 0.0
    for v in path:
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1)
    ret = path[-1] - 1
    rf = scn.macro[0]["rate"] / 100
    tsx = tsx_stats(scn)
    return dict(ret=ret, vol=sd, sharpe=(ret - rf) / max(1e-9, sd), mdd=mdd, path=path, turnover=turnover,
                cost=costs, active=ret - tsx["ret"],
                exante=lab_port_vol(w, stocks), freq="monthly" if monthly else "quarterly")


def tsx_stats(scn):
    monthly = len(scn.tsx_m) == 12
    rr = scn.tsx_m if monthly else scn.tsx_r
    per_year = 12 if monthly else 4
    path = [1.0]
    for r in rr:
        path.append(path[-1] * (1 + r))
    sd = stdev(rr) * math.sqrt(per_year)
    peak, mdd = 1.0, 0.0
    for v in path:
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1)
    rf = scn.macro[0]["rate"] / 100
    return dict(ret=path[-1] - 1, vol=sd, sharpe=(path[-1] - 1 - rf) / max(1e-9, sd), mdd=mdd, path=path, turnover=0.0,
                cost=0.0, active=0.0, exante=None, freq="monthly" if monthly else "quarterly")


# ---------------------------------------------------------------- BRINSON ATTRIBUTION
#  Brinson-Hood-Beebower (1986) with the Brinson-Fachler (1985) allocation term:
#    allocation_s  = (w_p,s - w_b,s) x (R_b,s - R_b)      did you overweight sectors that beat the benchmark?
#    selection_s   =  w_b,s x (R_p,s - R_b,s)             did your stocks beat their own sector?
#    interaction_s = (w_p,s - w_b,s) x (R_p,s - R_b,s)    did you put MORE money where your stock picks were good?
#  Summed over sectors, the three effects add up exactly to portfolio return minus benchmark return.
BRINSON_HELP = ("Brinson attribution splits your return minus the benchmark's into three effects, sector by sector. "
                "ALLOCATION = (your sector weight - benchmark weight) x (sector return - benchmark return): rewarded for "
                "overweighting sectors that beat the market. SELECTION = benchmark weight x (your stocks' return in the sector - "
                "the sector's return): rewarded for picking stocks that beat their own sector. INTERACTION = (your weight - "
                "benchmark weight) x (your stocks' return - sector return): rewarded for putting more money where your picks were "
                "good. The three add up to your active return.")


def stock_year_return(st):
    return math.prod(1 + r for r in st.rets_m) - 1 if st.rets_m else st.path[-1] / st.path[0] - 1


def brinson_single(stocks, weights, scn):
    """One-period Brinson for a buy-and-hold portfolio held for the scenario year, vs the sector-weighted S&P/TSX."""
    tot = sum(weights) or 1.0
    wp = {s: 0.0 for s in SECTORS}
    num = {s: 0.0 for s in SECTORS}
    for st, w in zip(stocks, weights):
        wp[st.sector] += w / tot
        num[st.sector] += w / tot * stock_year_return(st)
    rbs = {s: math.prod(1 + r for r in scn.sector_r[s]) - 1 for s in SECTORS}
    rb = sum(scn.bench_w[s] * rbs[s] for s in SECTORS)
    rows, A = [], dict(alloc=0.0, sel=0.0, inter=0.0)
    for s in SECTORS:
        wb = scn.bench_w[s]
        rps = num[s] / wp[s] if wp[s] > 0 else rbs[s]
        a, se, it = (wp[s] - wb) * (rbs[s] - rb), wb * (rps - rbs[s]), (wp[s] - wb) * (rps - rbs[s])
        A["alloc"] += a
        A["sel"] += se
        A["inter"] += it
        rows.append([s, wp[s], wb, rps if wp[s] > 0 else None, rbs[s], a, se, it])
    rp = sum(num.values())
    return dict(model="Brinson-Hood-Beebower, one period (buy and hold)", port_ret=rp, bench_ret=rb, active=rp - rb,
                alloc=A["alloc"], sel=A["sel"], inter=A["inter"], other=0.0, rows=rows)


def brinson_from_analysis(a, scn):
    """Same three effects for a quarterly-traded portfolio (Time Machine / Portfolio Manager), Carino-linked over 4 quarters."""
    rows = []
    for s in SECTORS:
        al, se, it = a["sect3"][s]
        rows.append([s, a["wp_avg"][s], scn.bench_w[s], a["sect_rp"][s], a["sect_tot"][s], al, se, it])
    return dict(model="Brinson-Hood-Beebower, quarterly, Carino-linked", port_ret=a["p_ret"], bench_ret=a["b_ret"], active=a["active"],
                alloc=a["alloc"], sel=a["sel_pure"], inter=a["inter"], other=a["other"], rows=rows)


def attr_record(b):
    """Compact, JSON-safe copy for the player's history and report."""
    r4 = lambda v: None if v is None else round(v, 5)
    return dict(model=b["model"], port_ret=r4(b["port_ret"]), bench_ret=r4(b["bench_ret"]), active=r4(b["active"]),
                alloc=r4(b["alloc"]), sel=r4(b["sel"]), inter=r4(b["inter"]), other=r4(b["other"]),
                rows=[[x[0]] + [r4(v) for v in x[1:]] for x in b["rows"]])


def attr_lines(b):
    """Plain-text attribution table for the per-game .txt reports."""
    L = ["", "PERFORMANCE ATTRIBUTION - " + b["model"],
         "Portfolio {:+.2f}%  Benchmark (S&P/TSX sectors) {:+.2f}%  Active {:+.2f} pts".format(100 * b["port_ret"], 100 * b["bench_ret"], 100 * b["active"]),
         "Allocation {:+.2f}  Selection {:+.2f}  Interaction {:+.2f}  Other (cash, costs, linking) {:+.2f}  (percentage points)".format(
             100 * b["alloc"], 100 * b["sel"], 100 * b["inter"], 100 * b["other"]),
         "{:<14}{:>8}{:>8}{:>10}{:>10}{:>9}{:>9}{:>9}{:>9}".format("Sector", "Your w", "Bench w", "Your ret", "Sect ret", "Alloc", "Select", "Inter", "Total")]
    for s, wp, wb, rps, rbs, a, se, it in sorted(b["rows"], key=lambda x: -abs(x[5] + x[6] + x[7])):
        L.append("{:<14}{:>7.1f}%{:>7.1f}%{:>10}{:>9.1f}%{:>9.2f}{:>9.2f}{:>9.2f}{:>9.2f}".format(
            s, 100 * wp, 100 * wb, "-" if rps is None else "{:+.1f}%".format(100 * rps), 100 * rbs, 100 * a, 100 * se, 100 * it, 100 * (a + se + it)))
    L.append("How to read it: " + BRINSON_HELP)
    return L


# Bank of Canada overnight target on 31 December of the year before each holding year (risk-free rate for the yearly test)
BOC_RATE_DEC31 = {2008: 4.25, 2009: 1.50, 2010: 0.25, 2011: 1.00, 2012: 1.00, 2013: 1.00, 2014: 1.00, 2015: 1.00, 2016: 0.50,
                  2017: 0.50, 2018: 1.00, 2019: 1.75, 2020: 1.75, 2021: 0.25, 2022: 0.25, 2023: 4.25, 2024: 5.00, 2025: 3.25}
YEARLY_STRATS = ["MOMENTUM", "LOW VOL", "EQUAL WEIGHT"]


def yearly_years():
    return [y for y in range(YEARLY_FIRST, YEARLY_LAST + 1) if str(y) in (YEARLY.get("tsx") or {})]


def yearly_pool(year, ex_energy=False):
    sec = YEARLY.get("sector", YEARLY_UNIVERSE)
    return [(sym, d[str(year)]) for sym, d in sorted((YEARLY.get("stocks") or {}).items())
            if str(year) in d and not (ex_energy and sec.get(sym) == "Energy")]


def yearly_run(year, strat, n=5, rebalance=True, cost=None, ex_energy=False):
    """Price-only screen formed on 31 Dec of year-1 and held for the calendar year (monthly returns)."""
    cost = TCF["TXN_COST"] if cost is None else cost
    pool = yearly_pool(year, ex_energy)
    if strat == "MOMENTUM":
        picks = sorted(pool, key=lambda p: -p[1]["m"])[:n]
    elif strat == "LOW VOL":
        picks = sorted(pool, key=lambda p: p[1]["v"])[:n]
    else:
        picks = pool
    if not picks:
        return None
    w = [1.0 / len(picks)] * len(picks)
    val = 1 - cost
    hold, path, rr, turnover, costs = [val * x for x in w], [val], [], 1.0, cost
    for t in range(12):
        hold = [h * (1 + picks[i][1]["r"][t]) for i, h in enumerate(hold)]
        nv = sum(hold)
        if rebalance and t < 11 and (t + 1) % 3 == 0:
            traded = sum(abs(h - nv * x) for h, x in zip(hold, w)) / 2
            turnover += traded / nv
            c = traded * cost * 2
            costs += c / nv
            nv -= c
            hold = [nv * x for x in w]
        rr.append(nv / path[-1] - 1)
        path.append(nv)
    tsx = 1.0
    for r in YEARLY["tsx"][str(year)]:
        tsx *= 1 + r
    sd = stdev(rr) * math.sqrt(12)
    peak, mdd = path[0], 0.0
    for v in path:
        peak, mdd = max(peak, v), min(mdd, v / max(peak, v) - 1)
    ret, rf = path[-1] - 1, BOC_RATE_DEC31.get(year, 1.0) / 100
    return dict(ret=ret, vol=sd, sharpe=(ret - rf) / max(1e-9, sd), mdd=mdd, turnover=turnover, cost=costs,
                active=ret - (tsx - 1), tsx=tsx - 1, n=len(picks), picks=[p[0] for p in picks])


def num(v, fmt, none="n/m"):
    return none if v is None else fmt.format(v)


def src_line(s, y, extra=""):
    text(s, fit("Data: prices & returns - {}; fundamentals - approximate annual-report values{}".format(DATA_SOURCE, extra), 10, W - 40),
         W // 2, y, 10, GREY, "center", False)


# ====================================================================================================
#  STOCK DETECTIVE  -  pick 3 anonymous stocks from their numbers, then face the factor screens
# ====================================================================================================
SD_TRACK = ["PICK", "ALLOCATE", "WHY", "REVEAL"]
SD_COLS = [("STOCK", 92, "l"), ("SECTOR", 124, "l"), ("MKT CAP $B", 86, "r"), ("P/E", 58, "r"), ("P/B", 58, "r"),
           ("DIV YLD", 70, "r"), ("BETA", 58, "r"), ("MOM 12-2", 82, "r"), ("REV GR", 76, "r"), ("EBITDA M", 82, "r"),
           ("OP PROF", 76, "r"), ("ASSET GR", 80, "r")]


def sd_row(st):
    return [st.sd_label, st.sector, num(st.mcap, "{:.1f}"), num(st.pe if (st.pe and st.pe > 0) else None, "{:.1f}"),
            num(st.pb, "{:.1f}"), "{:.1f}%".format(st.dy), "{:.2f}".format(st.beta), "{:+.1f}%".format(fval(st, "mom122")),
            num(st.revg, "{:+.1f}%"), num(st.ebitda, "{:.1f}%"), num(st.opprof, "{:.1f}%"), num(st.assetg, "{:+.1f}%")]


def draw_table(s, cols, rows, x0, y0, rh, colors=None, size=13, hsize=11):
    x = x0
    for lbl, w_, al in cols:
        text(s, lbl, x + (w_ - 8 if al == "r" else 0), y0, hsize, CYAN, "right" if al == "r" else "left", False)
        x += w_
    for i, row in enumerate(rows):
        x = x0
        y = y0 + 22 + i * rh
        for j, ((lbl, w_, al), v) in enumerate(zip(cols, row)):
            col = colors(i, j, v) if colors else WHITE
            text(s, v, x + (w_ - 8 if al == "r" else 0), y, size, col, "right" if al == "r" else "left", False)
            x += w_


class SDState(State):
    track = SD_TRACK

    def __init__(self, g):
        super().__init__(g)
        scn = lab_scenario(g)
        pool = sorted([st for st in scn.stocks if st.core], key=lambda st: st.ticker)
        g.rng.shuffle(pool)
        self.stocks = pool[:12]
        for i, st in enumerate(self.stocks):
            st.sd_label = "Stock " + "ABCDEFGHJKLM"[i]
        self.scn = scn
        self.sel, self.alloc = [], {}
        self.phase, self.stage = "pick", "PICK"
        self.boxes = {"thesis": TextBox((24, 352, 640, 130), "WHY THESE THREE STOCKS? (which numbers made you choose them)",
                                        placeholder="e.g. Stock C: cheap at 1.2x book, 18% operating profitability and positive momentum..."),
                      "risks": TextBox((24, 520, 640, 96), "MAIN RISKS - what could go wrong?",
                                       placeholder="e.g. high beta in a downturn, commodity exposure, slowing revenue...")}
        self.focus = "thesis"
        self.msg = ""

    def toggle(self, st):
        if st in self.sel:
            self.sel.remove(st)
        elif len(self.sel) < 3:
            self.sel.append(st)
        else:
            self.g.sfx.play("bad")

    def to_alloc(self):
        if len(self.sel) != 3:
            self.g.sfx.play("bad")
            return
        self.alloc = {st: v for st, v in zip(self.sel, [35000, 35000, 30000])}
        self.phase, self.stage = "alloc", "ALLOCATE"

    def adj(self, st, d):
        v = self.alloc[st] + d
        if 5000 <= v <= 90000:
            self.alloc[st] = v
            self.g.sfx.play("blip")

    def to_write(self):
        if sum(self.alloc.values()) != 100000:
            self.g.sfx.play("bad")
            return
        self.phase, self.stage = "write", "WHY"
        pygame.key.start_text_input()

    def submit(self):
        if len(self.boxes["thesis"].value.strip()) < 20:
            self.msg = "Write at least a sentence on why you chose these three."
            self.g.sfx.play("bad")
            return
        pygame.key.stop_text_input()
        self.g.goto(SDResultState(self.g, self))

    def event(self, e):
        if super().event(e):
            return
        if self.phase == "write":
            if e.type == pygame.TEXTINPUT:
                self.boxes[self.focus].add(e.text)
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_BACKSPACE:
                    self.boxes[self.focus].backspace()
                elif e.key == pygame.K_TAB:
                    self.focus = "risks" if self.focus == "thesis" else "thesis"
                elif e.key == pygame.K_RETURN:
                    self.boxes[self.focus].add(" ")
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            (self.to_alloc if self.phase == "pick" else self.to_write)()

    def set_focus(self, k):
        self.focus = k

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "STOCK DETECTIVE")
        self.home_btn(s)
        text_outline(s, "STOCK DETECTIVE", W // 2, 60, 24, YELLOW, px=2)
        text(s, "Date and names are hidden. Only data investors had on that day.", W // 2, 92, 12, PINK, "center", False)
        lab_macro_strip(s, self.scn, 112)
        (self.draw_pick if self.phase == "pick" else (self.draw_alloc if self.phase == "alloc" else self.draw_write))(s)

    def draw_pick(self, s):
        x0, y0, rh = 36, 140, 30
        fr = frame(s, (x0 - 14, y0 - 8, W - 2 * (x0 - 14), 34 + rh * len(self.stocks)), color=BLUE)
        for i, st in enumerate(self.stocks):
            r = pygame.Rect(fr.x + 6, y0 + 22 + i * rh - 4, fr.w - 12, rh - 2)
            if st in self.sel:
                pygame.draw.rect(s, (90, 30, 90), r)
                heart(s, fr.x + 2, r.y + 8, 2)
            elif r.collidepoint(self.mouse):
                pygame.draw.rect(s, (60, 24, 84), r)
            self.add_btn(r, lambda st=st: self.toggle(st), sound="blip")

        def colors(i, j, v):
            st = self.stocks[i]
            if j == 1:
                return SECTOR_COLOR.get(st.sector, WHITE)
            if j in (7, 8, 11) and v not in ("n/m",):
                return GREEN if not v.startswith("-") else RED
            return WHITE
        draw_table(s, SD_COLS, [sd_row(st) for st in self.stocks], x0, y0, rh, colors)
        fy = fr.bottom + 8
        text(s, "PICKED {}/3".format(len(self.sel)), 30, fy + 6, 16, PINK if len(self.sel) == 3 else ORANGE)
        text_wrap(s, "MOM 12-2 = return from 12 months to 1 month ago. REV GR = revenue growth, last fiscal year. OP PROF = operating "
                     "profit / book equity. ASSET GR = total-asset growth. n/m = not meaningful (banks have no EBITDA; negative book equity).",
                  170, fy + 2, 560, 10, GREY, line_h=13)
        br = (W - 254, fy, 230, 46)
        button(s, br, "ALLOCATE $100K >", self.hot(br), size=14, enabled=len(self.sel) == 3)
        self.add_btn(br, self.to_alloc, sound=None)
        src_line(s, H - 16)

    def draw_alloc(self, s):
        fr = frame(s, (60, 150, W - 120, 300), color=BLUE, title="SPLIT $100,000 ACROSS YOUR THREE STOCKS ($5,000 STEPS)")
        for i, st in enumerate(self.sel):
            y = fr.y + 30 + i * 80
            v = sd_row(st)
            text(s, st.sd_label, fr.x + 24, y, 20, WHITE)
            text(s, fit("{} | P/B {} | P/E {} | beta {} | mom {} | op prof {}".format(v[1], v[4], v[3], v[6], v[7], v[10]), 12, 430),
                 fr.x + 24, y + 28, 12, GREY, shadow=False)
            b1 = (fr.x + 470, y + 4, 40, 36)
            button(s, b1, "-", self.hot(b1), color=RED, size=18)
            self.add_btn(b1, lambda st=st: self.adj(st, -5000), sound=None)
            bar(s, (fr.x + 520, y + 14, 220, 16), self.alloc[st] / 100000, PINK)
            b2 = (fr.x + 750, y + 4, 40, 36)
            button(s, b2, "+", self.hot(b2), color=GREEN, size=18)
            self.add_btn(b2, lambda st=st: self.adj(st, 5000), sound=None)
            text(s, fmt_money(self.alloc[st]), fr.right - 20, y + 10, 18, WHITE, "right")
        tot = sum(self.alloc.values())
        ok = tot == 100000
        text(s, "TOTAL {}  {}".format(fmt_money(tot), "- fully invested" if ok else "- must equal $100,000"), W // 2, 470, 18, GREEN if ok else RED, "center")
        b0 = (24, 636, 200, 46)
        button(s, b0, "< CHANGE PICKS", self.hot(b0), color=BLUE, size=13)
        self.add_btn(b0, lambda: (setattr(self, "phase", "pick"), setattr(self, "stage", "PICK")))
        br = (W - 254, 636, 230, 46)
        button(s, br, "EXPLAIN WHY >", self.hot(br), size=14, enabled=ok)
        self.add_btn(br, self.to_write, sound=None)

    def draw_write(self, s):
        fr = frame(s, (24, 140, 640, 190), color=BLUE, title="YOUR PORTFOLIO")
        for i, st in enumerate(self.sel):
            v = sd_row(st)
            text(s, "{}  {}".format(st.sd_label, fmt_money(self.alloc[st])), fr.x + 16, fr.y + 18 + i * 54, 15, WHITE)
            text(s, fit("{} | cap {}B | P/E {} | P/B {} | div {} | beta {}".format(*v[1:7]), 11, fr.w - 32), fr.x + 16, fr.y + 37 + i * 54, 11, GREY, shadow=False)
            text(s, fit("mom {} | rev gr {} | EBITDA m {} | op prof {} | asset gr {}".format(*v[7:]), 11, fr.w - 32), fr.x + 16, fr.y + 52 + i * 54, 11, GREY, shadow=False)
        for k, b in self.boxes.items():
            b.draw(s, self.focus == k, self.t)
            self.add_btn(b.rect, lambda k=k: self.set_focus(k), sound=None)
        fr2 = frame(s, (680, 140, 320, 476), color=PINK, title="HOW YOU'LL BE SCORED", title_color=PINK)
        items = [("Return vs combined-factor screen", "50"), ("Risk-adjusted return (Sharpe)", "20"), ("Your reasons use the numbers", "20"),
                 ("Risks identified", "10")]
        for i, (a, b) in enumerate(items):
            text(s, fit(a, 12, 240), fr2.x + 16, fr2.y + 22 + i * 28, 12, WHITE, shadow=False)
            text(s, b, fr2.right - 16, fr2.y + 22 + i * 28, 13, GOLD, "right", False)
        text_wrap(s, "Then you face seven factor screens - value (P/B), size, profitability, investment, momentum (12-2), low volatility "
                     "and a combined screen that averages their ranks. Each buys its top 3 of these 12 stocks in equal weights.",
                  fr2.x + 16, fr2.y + 150, fr2.w - 32, 12, GREY, line_h=16)
        if self.msg:
            text(s, self.msg, 24, 626, 13, RED)
        else:
            text(s, "Click a box to type. TAB = next box.", 24, 626, 12, GREY, shadow=False)
        br = (W - 254, 636, 230, 46)
        button(s, br, "REVEAL >", self.hot(br), size=15)
        self.add_btn(br, self.submit, sound=None)


SD_METRIC_COLS = [("PORTFOLIO", 170, "l"), ("1Y RETURN", 96, "r"), ("VS TSX", 86, "r"), ("EX-ANTE VOL", 110, "r"),
                  ("REALISED VOL", 116, "r"), ("SHARPE", 76, "r"), ("MAX DD", 84, "r"), ("TURNOVER", 92, "r"), ("COSTS", 76, "r")]


def metric_row(lbl, st):
    return [lbl, "{:+.1f}%".format(100 * st["ret"]), "{:+.1f}pp".format(100 * st["active"]) if st["exante"] is not None else "-",
            "{:.1f}%".format(100 * st["exante"]) if st["exante"] is not None else "-", "{:.1f}%".format(100 * st["vol"]),
            "{:.2f}".format(st["sharpe"]), "{:.1f}%".format(100 * st["mdd"]), "{:.0f}%".format(100 * st["turnover"]),
            "{:.2f}%".format(100 * st["cost"])]


class SDResultState(State):
    track, stage = SD_TRACK, "REVEAL"

    def __init__(self, g, sd):
        super().__init__(g)
        self.sd, scn = sd, sd.scn
        self.page = 0
        w = [sd.alloc[st] for st in sd.sel]
        self.me = port_stats(sd.sel, w, scn)
        self.fp = factor_picks(sd.stocks, 3)
        self.fs = {k: port_stats(v, [1, 1, 1], scn) for k, v in self.fp.items()}
        self.tsx = tsx_stats(scn)
        comb = self.fs["COMBINED"]
        perf = 50 * max(0.0, min(1.0, 0.5 + (self.me["ret"] - comb["ret"]) * 2.5))
        risk = 20.0 if self.me["sharpe"] >= comb["sharpe"] else max(0.0, 20 - 10 * (comb["sharpe"] - self.me["sharpe"]))
        th, ri = lab_text_score(sd.boxes["thesis"].value, sd.boxes["risks"].value)
        self.rows = [("Return vs combined-factor screen", perf, 50), ("Risk-adjusted return (Sharpe)", risk, 20),
                     ("Your reasons use the numbers", th, 20), ("Risks identified", ri, 10)]
        self.score = sum(r[1] for r in self.rows)
        self.beat = self.me["ret"] > comb["ret"]
        g.record("sd", self.score, scenario=scn.raw["id"], ret=round(self.me["ret"], 4), combined=round(comb["ret"], 4),
                 tsx=round(self.tsx["ret"], 4), beat=self.beat, picks=[st.ticker for st in sd.sel],
                 factors={k: round(v["ret"], 4) for k, v in self.fs.items()})
        r1 = lambda st: st.path[4] / st.path[0] - 1
        L = ["STOCK DETECTIVE REPORT - {}".format(g.name), "Scenario: {} ({})".format(scn.raw["reveal_title"], scn.raw["reveal_date"]),
             "Data: " + DATA_SOURCE, ""]
        L += ["Pick: {} = {} {}  1y {:+.1f}%".format(st.sd_label, st.name, fmt_money(sd.alloc[st]), 100 * r1(st)) for st in sd.sel]
        L += ["", "{:<14} {:>8} {:>8} {:>9} {:>9} {:>7} {:>8}".format("", "return", "vs TSX", "ex-ante", "realised", "Sharpe", "max DD")]
        for k, st in [("YOU", self.me)] + list(self.fs.items()) + [("S&P/TSX", self.tsx)]:
            L.append("{:<14} {:>+7.1f}% {:>+7.1f}% {:>8} {:>8.1f}% {:>7.2f} {:>7.1f}%".format(
                k, 100 * st["ret"], 100 * st["active"], "-" if st["exante"] is None else "{:.1f}%".format(100 * st["exante"]),
                100 * st["vol"], st["sharpe"], 100 * st["mdd"]))
        L += ["{} screen: {}".format(k, ", ".join(st.name for st in v)) for k, v in self.fp.items()]
        L += ["", "WHY: " + sd.boxes["thesis"].value, "RISKS: " + sd.boxes["risks"].value, "", "Score {:.0f}/100".format(self.score)]
        self.path = g.save_report("stockdetective", L)

    def enter(self):
        self.g.sfx.play("fanfare" if self.beat else "page")

    def flip(self):
        self.page = 1 - self.page
        self.g.sfx.play("page")

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "STOCK DETECTIVE")
        self.home_btn(s)
        scn = self.sd.scn
        text_outline(s, "{}  -  {}".format(scn.raw["reveal_date"], scn.raw["reveal_title"]), W // 2, 60, 20, YELLOW, px=2)
        (self.draw_metrics if self.page == 0 else self.draw_who)(s)
        b0 = (24, 640, 230, 44)
        button(s, b0, "WHO WAS WHO >" if self.page == 0 else "< THE NUMBERS", self.hot(b0), color=BLUE, size=13)
        self.add_btn(b0, self.flip, sound=None)
        b1, b2 = (W // 2 - 110, 640, 220, 44), (W - 254, 640, 230, 44)
        button(s, b1, "NEW CASE", self.hot(b1), color=(150, 60, 200), size=14)
        button(s, b2, "BACK TO ARCADE", self.hot(b2), size=14)
        self.add_btn(b1, lambda: self.g.launch("sd"))
        self.add_btn(b2, self.g.to_hub)

    def draw_metrics(self, s):
        fr = frame(s, (24, 96, 976, 330), color=BLUE, title="ONE YEAR LATER - YOU vs SEVEN FACTOR SCREENS (net of 0.1% trading costs)")
        rows = [metric_row("YOU", self.me)] + [metric_row(k, self.fs[k]) for k in FACTOR_KEYS + ["COMBINED"]] + [metric_row("S&P/TSX", self.tsx)]

        def colors(i, j, v):
            if i == 0:
                return PINK
            if i == len(rows) - 1:
                return GREY
            if i == 7:
                return CYAN
            return WHITE
        draw_table(s, SD_METRIC_COLS, rows, fr.x + 16, fr.y + 18, 29, colors, size=13)
        text(s, fit("Ex-ante vol = estimate known on the decision date (trailing volatility + correlations). Realised vol = what actually "
                    "happened, from {} returns over the year.".format(self.me["freq"]), 10, fr.w - 32), fr.x + 16, fr.bottom - 22, 10, GREY, shadow=False)
        fr2 = frame(s, (24, 440, 976, 190), color=PINK, title="SCORECARD", title_color=PINK)
        for i, (lbl, pts, mx) in enumerate(self.rows):
            x = fr2.x + 16 + (i % 2) * 480
            y = fr2.y + 22 + (i // 2) * 52
            text(s, lbl, x, y, 13, WHITE, shadow=False)
            bar(s, (x, y + 22, 340, 10), pts / mx, GREEN if pts >= 0.7 * mx else (GOLD if pts > 0 else RED))
            text(s, "{:.0f}/{}".format(pts, mx), x + 440, y + 16, 14, WHITE, "right", False)
        gr, title = grade_for(self.score)
        text(s, "TOTAL {:.0f}/100  ({} - {})".format(self.score, gr, title), fr2.x + 16, fr2.bottom - 40, 16, YELLOW)

    def draw_who(self, s):
        fr3 = frame(s, (24, 96, 976, 470), color=DGREY, fill=BLACK, title="WHO WAS WHO - AND WHICH SCREENS BOUGHT THEM")
        r1 = lambda st: st.path[4] / st.path[0] - 1
        for i, st in enumerate(sorted(self.sd.stocks, key=lambda st: -r1(st))):
            cx = fr3.x + 16 + (i // 6) * 480
            y = fr3.y + 20 + (i % 6) * 34
            mine = st in self.sd.sel
            tags = [k[:3] for k, v in self.fp.items() if st in v]
            if mine:
                heart(s, cx, y + 3, 2)
            text(s, "{} = {}".format(st.sd_label.replace("Stock ", ""), fit(st.name, 13, 200)), cx + 22, y, 13, PINK if mine else WHITE, shadow=False)
            text(s, fit(" ".join(tags), 11, 150), cx + 236, y + 1, 11, CYAN, shadow=False)
            text(s, "{:+.1f}%".format(100 * r1(st)), cx + 456, y, 13, GREEN if r1(st) >= 0 else RED, "right", False)
        y = fr3.y + 236
        short = {"VALUE": "lowest price-to-book", "SIZE": "smallest market cap", "PROFITABILITY": "highest operating profitability",
                 "INVESTMENT": "lowest asset growth", "MOMENTUM": "best return month -12 to -2", "LOW VOL": "lowest trailing volatility"}
        for name, acad, key, high, rule, why in FACTORS:
            text(s, "{} ({}): {}".format(name, acad.split(" - ")[0], short[name]), fr3.x + 16 + (FACTOR_KEYS.index(name) % 2) * 480,
                 y + (FACTOR_KEYS.index(name) // 2) * 24, 12, GREY, shadow=False)
        text_wrap(s, "Heart = your pick. Tags: VAL value, SIZ size, PRO profitability, INV investment, MOM momentum, LOW low vol, COM combined. "
                     "Each screen is a long-only top-3 version; academic factors are long-short portfolios of hundreds of stocks.",
                  fr3.x + 16, fr3.bottom - 62, fr3.w - 32, 11, GREY, line_h=15)
        src_line(s, 578)


# ====================================================================================================
#  FACTOR LAB  -  learn the factors, pick a strategy, build it, then backtest it in every period
# ====================================================================================================
FL_TRACK = ["LEARN", "BUILD", "RESULTS", "ALL PERIODS", "EVERY YEAR"]


def fl_run(scn, factor, n, rebalance):
    core = [st for st in scn.stocks if st.core]
    if factor == "MARKET":
        return None, tsx_stats(scn)
    if factor == "COMBINED":
        picks = factor_picks(core, n)["COMBINED"]
    else:
        _, _, key, high, _, _ = FACTORS[FACTOR_KEYS.index(factor)]
        picks = factor_rank(core, key, high)[:n]
    return picks, port_stats(picks, [1] * len(picks), scn, rebalance)


class FLState(State):
    track = FL_TRACK

    def __init__(self, g):
        super().__init__(g)
        self.scn = lab_scenario(g)
        self.factor, self.n, self.rebal = None, 5, False
        self.phase, self.stage = "learn", "LEARN"

    def pick(self, f):
        self.factor = f

    def build(self):
        if not self.factor:
            self.g.sfx.play("bad")
            return
        self.phase, self.stage = "build", "BUILD"
        self.g.sfx.play("page")

    def run(self):
        self.g.goto(FLResultState(self.g, self))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            (self.build if self.phase == "learn" else self.run)()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "FACTOR LAB")
        self.home_btn(s)
        (self.draw_learn if self.phase == "learn" else self.draw_build)(s)

    def draw_learn(self, s):
        text_outline(s, "FACTOR LAB: CHOOSE A STRATEGY", W // 2, 58, 22, YELLOW, px=2)
        text(s, "A mystery period. Read the economy, then bet on one factor for the next 12 months.", W // 2, 88, 12, PINK, "center", False)
        lab_macro_strip(s, self.scn, 108)
        cards = [("MARKET", "Market (Rm - Rf)", "Hold the S&P/TSX", "The benchmark every factor is measured against. Zero active risk.")] + \
                [(f[0], f[1], f[4], f[5]) for f in FACTORS] + \
                [("COMBINED", "Multi-factor", "Average rank on all six", "Diversifies across factors - rarely the best, rarely the worst.")]
        cw, ch = 238, 150
        for i, (k, acad, rule, why) in enumerate(cards):
            x = 24 + (i % 4) * (cw + 8)
            y = 132 + (i // 4) * (ch + 10)
            r = pygame.Rect(x, y, cw, ch)
            on = self.factor == k
            frame(s, r, color=PINK if on else (BLUE2 if r.collidepoint(self.mouse) else BLUE), fill=(70, 22, 80) if on else PANEL)
            text(s, k, x + 12, y + 10, 15, YELLOW if on else WHITE)
            text(s, fit(acad, 11, cw - 24), x + 12, y + 32, 11, CYAN, shadow=False)
            text_wrap(s, rule, x + 12, y + 50, cw - 24, 11, GOLD, line_h=14, max_lines=2)
            text_wrap(s, why, x + 12, y + 82, cw - 24, 10, GREY, line_h=13, max_lines=5)
            self.add_btn(r, lambda k=k: self.pick(k), sound="blip")
        y = 460
        text(s, "STOCKS IN THE PORTFOLIO", 24, y, 12, CYAN, shadow=False)
        for j, n in enumerate([3, 5, 8]):
            br = (24 + j * 90, y + 20, 80, 36)
            button(s, br, str(n), self.hot(br), color=(150, 60, 200) if self.n == n else DGREY, size=14)
            self.add_btn(br, lambda n=n: setattr(self, "n", n), sound="blip")
        text(s, "REBALANCING", 320, y, 12, CYAN, shadow=False)
        for j, (lbl, v) in enumerate([("BUY & HOLD", False), ("QUARTERLY", True)]):
            br = (320 + j * 170, y + 20, 160, 36)
            button(s, br, lbl, self.hot(br), color=(150, 60, 200) if self.rebal == v else DGREY, size=12)
            self.add_btn(br, lambda v=v: setattr(self, "rebal", v), sound="blip")
        text_wrap(s, "Universe: the {} large Canadian companies of this period. Equal weights. Quarterly rebalancing resets to equal weight "
                     "and costs 0.1% per dollar traded.".format(len([st for st in self.scn.stocks if st.core])), 680, y, 320, 11, GREY, line_h=15)
        text(s, "Scoring: where your factor ranks (by Sharpe ratio) among all 8 strategies in this period.", 24, 580, 12, WHITE, shadow=False)
        br = (W - 284, 634, 260, 48)
        button(s, br, "BUILD IT >", self.hot(br), size=15, enabled=bool(self.factor))
        self.add_btn(br, self.build, sound=None)

    def draw_build(self, s):
        f = self.factor
        text_outline(s, "BUILD: {} PORTFOLIO".format(f), W // 2, 58, 22, YELLOW, px=2)
        core = [st for st in self.scn.stocks if st.core]
        if f == "MARKET":
            text_wrap(s, "You hold the index itself - no stock picking, no factor tilt. Every other strategy has to beat this.",
                      80, 140, W - 160, 16, WHITE, line_h=24)
        else:
            if f == "COMBINED":
                picks = factor_picks(core, self.n)["COMBINED"]
                ranked = picks + [st for st in core if st not in picks]
                key, lbl = None, "AVG RANK"
            else:
                _, acad, key, high, rule, _ = FACTORS[FACTOR_KEYS.index(f)]
                ranked = factor_rank(core, key, high)
                ranked += [st for st in core if st not in ranked]
                lbl = {"pb": "P/B", "mcap": "MKT CAP $B", "opprof": "OP PROF %", "assetg": "ASSET GR %", "mom122": "MOM 12-2 %", "vol": "VOL %"}[key]
                text(s, "Sorted by: " + rule, W // 2, 86, 13, PINK, "center", False)
            fr = frame(s, (120, 118, W - 240, 494), color=BLUE, title="THE UNIVERSE, RANKED - TOP {} GO IN YOUR PORTFOLIO".format(self.n))
            for i, st in enumerate(ranked[:16]):
                y = fr.y + 18 + i * 29
                inn = i < self.n
                if inn:
                    pygame.draw.rect(s, (90, 30, 90), (fr.x + 6, y - 3, fr.w - 12, 26))
                text(s, "{:>2}".format(i + 1), fr.x + 30, y, 13, GREY, "right", False)
                text(s, fit(st.name, 14, 300), fr.x + 46, y, 14, PINK if inn else WHITE, shadow=False)
                text(s, st.sector, fr.x + 380, y, 13, SECTOR_COLOR.get(st.sector, WHITE), shadow=False)
                if key:
                    v = fval(st, key)
                    sv = "n/m" if v is None else ("{:.1f}".format(100 * v) if key == "vol" else "{:.1f}".format(v))
                    text(s, sv, fr.right - 30, y, 14, WHITE, "right", False)
            if key:
                text(s, lbl, fr.right - 30, fr.y - 8, 11, CYAN, "right", False)
        b0 = (24, 634, 200, 48)
        button(s, b0, "< CHANGE", self.hot(b0), color=BLUE, size=14)
        self.add_btn(b0, lambda: (setattr(self, "phase", "learn"), setattr(self, "stage", "LEARN")))
        br = (W - 284, 634, 260, 48)
        button(s, br, "RUN THE YEAR >", self.hot(br), size=15)
        self.add_btn(br, self.run, sound=None)
        src_line(s, H - 14)


class FLResultState(State):
    track = FL_TRACK

    def __init__(self, g, fl):
        super().__init__(g)
        self.fl = fl
        self.page = 0
        self.stage = "RESULTS"
        strategies = ["MARKET"] + FACTOR_KEYS + ["COMBINED"]
        self.res = {k: fl_run(fl.scn, k, fl.n, fl.rebal)[1] for k in strategies}
        order = sorted(strategies, key=lambda k: -self.res[k]["sharpe"])
        self.rank = order.index(fl.factor) + 1
        self.score = 100 * (len(strategies) - self.rank) / (len(strategies) - 1)
        self.periods = []
        for raw in sorted(RAW_SCENARIOS, key=lambda r: SCN_T0[r["id"]]):
            scn = fl.scn if raw["id"] == fl.scn.raw["id"] else Scenario(raw)
            self.periods.append((raw, {k: fl_run(scn, k, fl.n, fl.rebal)[1] for k in strategies}))
        self.years = [(y, {k: yearly_run(y, k, fl.n, fl.rebal) for k in YEARLY_STRATS}) for y in yearly_years()]
        g.record("fl", self.score, scenario=fl.scn.raw["id"], factor=fl.factor, rank=self.rank, n=fl.n, rebalance=fl.rebal,
                 ret=round(self.res[fl.factor]["ret"], 4), tsx=round(self.res["MARKET"]["ret"], 4))
        L = ["FACTOR LAB REPORT - {}".format(g.name), "Period: {} ({})".format(fl.scn.raw["reveal_title"], fl.scn.raw["reveal_date"]),
             "Strategy: {}  top {}  {}".format(fl.factor, fl.n, "quarterly rebalance" if fl.rebal else "buy & hold"), "Data: " + DATA_SOURCE, ""]
        for k in strategies:
            r = self.res[k]
            L.append("{:<14} return {:+.1f}%  vol {:.1f}%  Sharpe {:.2f}  maxDD {:.1f}%  turnover {:.0f}%".format(
                k, 100 * r["ret"], 100 * r["vol"], r["sharpe"], 100 * r["mdd"], 100 * r["turnover"]))
        L += ["", "Rank of your factor: {} of {}. Score {:.0f}/100".format(self.rank, len(strategies), self.score)]
        g.save_report("factorlab", L)

    def enter(self):
        self.g.sfx.play("fanfare" if self.rank <= 3 else "page")

    def flip(self):
        self.page = (self.page + 1) % 3
        self.stage = FL_TRACK[2 + self.page]
        self.g.sfx.play("page")

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "FACTOR LAB")
        self.home_btn(s)
        (self.draw_one, self.draw_all, self.draw_years)[self.page](s)
        b0 = (24, 640, 240, 44)
        button(s, b0, ("ALL PERIODS >", "EVERY YEAR >", "< THIS PERIOD")[self.page], self.hot(b0), color=BLUE, size=13)
        self.add_btn(b0, self.flip, sound=None)
        b1, b2 = (W // 2 - 110, 640, 220, 44), (W - 254, 640, 230, 44)
        button(s, b1, "NEW PERIOD", self.hot(b1), color=(150, 60, 200), size=14)
        button(s, b2, "BACK TO ARCADE", self.hot(b2), size=14)
        self.add_btn(b1, lambda: self.g.launch("fl"))
        self.add_btn(b2, self.g.to_hub)

    def draw_one(self, s):
        raw = self.fl.scn.raw
        text_outline(s, "{}  -  {}".format(raw["reveal_date"], raw["reveal_title"]), W // 2, 58, 20, YELLOW, px=2)
        gr, title = grade_for(self.score)
        text(s, "Your {} strategy ranked {} of 8 by Sharpe ratio  -  score {:.0f}/100 ({})".format(self.fl.factor, self.rank, self.score, gr),
             W // 2, 90, 14, PINK, "center")
        fr = frame(s, (24, 116, 976, 360), color=BLUE, title="EVERY STRATEGY, SAME PERIOD (top {}, {})".format(
            self.fl.n, "quarterly rebalance" if self.fl.rebal else "buy & hold"))
        cols = [("STRATEGY", 170, "l"), ("RETURN", 96, "r"), ("VS TSX", 90, "r"), ("EX-ANTE VOL", 116, "r"), ("REALISED VOL", 120, "r"),
                ("SHARPE", 80, "r"), ("MAX DD", 90, "r"), ("TURNOVER", 96, "r"), ("COSTS", 80, "r")]
        order = sorted(self.res, key=lambda k: -self.res[k]["sharpe"])
        rows = [metric_row(k, self.res[k]) for k in order]
        draw_table(s, cols, rows, fr.x + 16, fr.y + 20, 36, lambda i, j, v: PINK if order[i] == self.fl.factor else WHITE, size=14)
        fr2 = frame(s, (24, 490, 976, 136), color=DGREY, fill=BLACK, title="WHAT IT MEANS")
        best = order[0]
        text_wrap(s, "Best risk-adjusted strategy this year: {}. Factor premiums are real on average but very cyclical: value and small caps "
                     "lead in recoveries, momentum crashes at turning points, low volatility shines in sell-offs. Look at turnover and "
                     "costs too - a premium that needs heavy trading can disappear after costs. Vol and Sharpe come from {} returns over "
                     "one year, so treat them as illustrative.".format(best, self.res[best]["freq"]), fr2.x + 16, fr2.y + 18, fr2.w - 32, 13, WHITE, line_h=18)

    def draw_all(self, s):
        text_outline(s, "THE SAME STRATEGIES IN EVERY PERIOD", W // 2, 58, 20, YELLOW, px=2)
        text(s, "1-year Sharpe ratio of each strategy (top {}, {}). Best per period in green.".format(
            self.fl.n, "quarterly rebalance" if self.fl.rebal else "buy & hold"), W // 2, 90, 13, PINK, "center", False)
        strategies = ["MARKET"] + FACTOR_KEYS + ["COMBINED"]
        fr = frame(s, (24, 116, 976, 360), color=BLUE)
        x0 = fr.x + 200
        cw = (fr.w - 216) // len(strategies)
        for j, k in enumerate(strategies):
            short = {"PROFITABILITY": "PROFIT", "INVESTMENT": "INVEST", "MOMENTUM": "MOMENT.", "COMBINED": "COMBINED"}.get(k, k)
            text(s, short, x0 + j * cw + cw - 8, fr.y + 18, 11, PINK if k == self.fl.factor else CYAN, "right", False)
        rh = (fr.h - 52) // max(1, len(self.periods))
        for i, (raw, res) in enumerate(self.periods):
            y = fr.y + 42 + i * rh
            if i % 2:
                pygame.draw.rect(s, (40, 26, 62), (fr.x + 6, y - 3, fr.w - 12, rh - 2), border_radius=4)
            text(s, fit(nice_title(raw["reveal_title"]), 11, 190), fr.x + 16, y, 11, WHITE, shadow=False)
            text(s, "from " + raw["reveal_date"], fr.x + 16, y + 16, 10, GREY, shadow=False)
            best = max(res, key=lambda k: res[k]["sharpe"])
            for j, k in enumerate(strategies):
                r = res[k]
                col = GREEN if k == best else (PINK if k == self.fl.factor else WHITE)
                text(s, "{:.2f}".format(r["sharpe"]), x0 + j * cw + cw - 8, y, 13, col, "right", False)
                text(s, "{:+.0f}%".format(100 * r["ret"]), x0 + j * cw + cw - 8, y + 17, 10, GREY, "right", False)
        fr2 = frame(s, (24, 490, 976, 136), color=DGREY, fill=BLACK, title="LESSONS")
        text_wrap(s, "No factor wins every period. That is why factor investors diversify across factors, and why a single good backtest "
                     "proves little: published anomalies have shrunk by roughly half after publication. Small samples (16 stocks, one "
                     "year) make these results noisy - the goal is to see the pattern, not to crown a winner.", fr2.x + 16, fr2.y + 18,
                  fr2.w - 32, 13, WHITE, line_h=18)
        src_line(s, H - 14, " (small universe, long-only)")

    def draw_years(self, s):
        text_outline(s, "EVERY YEAR SINCE {}: PRICE-ONLY SCREENS".format(YEARLY_FIRST), W // 2, 58, 20, YELLOW, px=2)
        text(s, fit("Top {} of ~75 large Canadian stocks by 12-2 momentum or lowest volatility, chosen each 31 Dec ({}); "
                    "green = beat the S&P/TSX".format(self.fl.n, "quarterly rebalance" if self.fl.rebal else "buy & hold"), 12, W - 60),
             W // 2, 86, 12, PINK, "center", False)
        fr = frame(s, (24, 106, 976, 470), color=BLUE)
        if not self.years:
            text_wrap(s, "This page needs the Yahoo Finance download. Run the game on a computer with internet once "
                         "(python3 TCF_Time_machine.py --refresh-data); the prices are then saved and used here.",
                      fr.x + 30, fr.y + 60, fr.w - 60, 15, WHITE, line_h=22)
            return
        heads = [("HOLDING YEAR", 150, "l"), ("S&P/TSX", 120, "r"), ("MOMENTUM", 150, "r"), ("LOW VOL", 150, "r"),
                 ("EQUAL WEIGHT", 150, "r"), ("STOCKS", 90, "r")]
        x = fr.x + 20
        xs = []
        for h, w_, a in heads:
            xs.append((x, w_, a))
            text(s, h, x + (w_ if a == "r" else 0), fr.y + 14, 11, CYAN, "right" if a == "r" else "left", False)
            x += w_
        rh = min(20, (fr.h - 110) // len(self.years))
        for i, (y, res) in enumerate(self.years):
            yy = fr.y + 36 + i * rh
            tsx = res["EQUAL WEIGHT"]["tsx"]
            vals = [str(y), "{:+.1f}%".format(100 * tsx)]
            cols = [WHITE, GREY]
            for k in YEARLY_STRATS:
                r = res[k]
                vals.append("{:+.1f}%".format(100 * r["ret"]) if r else "-")
                cols.append((GREEN if r["active"] > 0 else RED) if r else GREY)
            vals.append(str(res["EQUAL WEIGHT"]["n"]))
            cols.append(GREY)
            for (x0, w_, a), v, c in zip(xs, vals, cols):
                text(s, v, x0 + (w_ if a == "r" else 0), yy, 12, c, "right" if a == "r" else "left", False)
        yy = fr.y + 36 + len(self.years) * rh + 8
        pygame.draw.line(s, DGREY, (fr.x + 16, yy - 4), (fr.right - 16, yy - 4), 1)
        labels = ["Avg vs TSX", "Beat TSX", "t-statistic"]
        for li, lab in enumerate(labels):
            text(s, lab, xs[0][0], yy + li * 20, 12, YELLOW, shadow=False)
        for j, k in enumerate(YEARLY_STRATS):
            act = [res[k]["active"] for _, res in self.years if res[k]]
            if len(act) < 3:
                continue
            m, sd = sum(act) / len(act), stdev(act)
            t = m / (sd / math.sqrt(len(act))) if sd > 0 else 0
            x0, w_, a = xs[2 + j]
            text(s, "{:+.1f} pp".format(100 * m), x0 + w_, yy, 12, GREEN if m > 0 else RED, "right", False)
            text(s, "{} of {}".format(sum(1 for v in act if v > 0), len(act)), x0 + w_, yy + 20, 12, WHITE, "right", False)
            text(s, "{:.2f}".format(t), x0 + w_, yy + 40, 12, GREEN if abs(t) >= 2 else WHITE, "right", False)
        text_wrap(s, "A t-statistic above about 2 means the average edge is unlikely to be luck. "
                     "The list is today's survivors, which flatters every screen a little, and the index excludes dividends.",
                  fr.x + 10, fr.bottom + 8, fr.w - 20, 11, GREY, line_h=14)
        src_line(s, H - 14, " (price-only, every year)")


# ====================================================================================================
#  PORTFOLIO ARCHITECT  -  manual weights vs equal weight and minimum variance; max-Sharpe revealed afterwards
# ====================================================================================================
PA_TRACK = ["BUILD", "WHAT HAPPENED", "RESULTS", "ATTRIBUTION"]
PA_CAP = 0.075          # portfolio-construction exercise cap (NOT the position-sizing lecture's buy/hold limits)
PA_APPROACHES = ["MANUAL", "EQUAL", "MINVAR"]
PA_LABEL = {"MANUAL": "MANUAL", "EQUAL": "EQUAL WEIGHT", "MINVAR": "MIN VARIANCE", "MAXSHARPE": "MAX SHARPE"}
PA_N = 16


def macro_tiles(scn, q=0):
    """Ten market indicators known at the start of quarter q (0 = decision date)."""
    m = scn.macro[q]
    t = [("BoC RATE", "{:.2f}%".format(m["rate"])), ("10Y GOC", "{:.2f}%".format(m["y10"])), ("CPI y/y", "{:.1f}%".format(m["cpi"])),
         ("UNEMPLOY.", "{:.1f}%".format(m["unemp"])), ("REAL GDP", "{:+.1f}%".format(m["gdp"])), ("WTI OIL", "US${:.0f}".format(m["oil"])),
         ("CAD/USD", "{:.2f}".format(m["cad"]))]
    if "gold" in m:
        t.append(("GOLD", "US${:,.0f}".format(m["gold"])))
    if "copper" in m:
        t.append(("COPPER", "US${:.2f}".format(m["copper"])))
    if q == 0 and "tsx12" in scn.macro[0]:
        t.append(("TSX 12M", "{:+.0f}%".format(scn.macro[0]["tsx12"])))
    elif "fed" in m:
        t.append(("US FED", "{:.2f}%".format(m["fed"])))
    return t


class PAState(State):
    track, stage = PA_TRACK, "BUILD"

    def __init__(self, g):
        super().__init__(g)
        scn = lab_scenario(g)
        pool = list(scn.stocks)
        if len(pool) > PA_N:
            pool = sorted(pool, key=lambda st: (not st.core, st.ticker))
            core, rest = [x for x in pool if x.core], [x for x in pool if not x.core]
            r = lab_rng(g, "pa")
            r.shuffle(core)
            r.shuffle(rest)
            pool = sorted((core[:10] + rest)[:PA_N], key=lambda st: st.name)
        self.scn, self.stocks = scn, pool
        n = len(pool)
        self.rf = scn.macro[0]["rate"] / 100
        self.mu = [0.5 * max(-0.5, min(0.8, st.mom / 100)) + 0.5 * (self.rf + st.beta * 0.05) for st in pool]
        self.port = {"EQUAL": [1.0 / n] * n,
                     "MINVAR": lab_optimize(pool, self.mu, self.rf, PA_CAP, "MINVAR"),
                     "MAXSHARPE": lab_optimize(pool, self.mu, self.rf, PA_CAP, "MAXSHARPE")}
        self.manual = [1.0 / n for _ in pool]
        self.approach = "MANUAL"
        self.avgcorr = []
        for a in pool:
            cs = [lab_cov(a, b) / (lab_vol(a) * lab_vol(b)) for b in pool if b is not a]
            self.avgcorr.append(sum(cs) / len(cs))
        self.focus = 0

    def weights(self):
        return self.manual if self.approach == "MANUAL" else self.port[self.approach]

    def adj(self, i, d):
        self.focus = i
        if self.approach != "MANUAL":
            return
        self.manual[i] = max(0.0, min(0.20, round((self.manual[i] + d) * 1000) / 1000))
        self.g.sfx.play("blip")

    def checks(self, w):
        errs = []
        if abs(sum(w) - 1) > 0.0051:
            errs.append("weights sum to {:.1f}% (must be 100%)".format(100 * sum(w)))
        over = [self.stocks[i].ticker for i, x in enumerate(w) if x > PA_CAP + 1e-6]
        if over:
            errs.append("over the 7.5% cap: " + ", ".join(over))
        return errs

    def lock(self):
        self.g.goto(PAHistoryState(self.g, self))

    def set_app(self, a):
        self.approach = a

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self.lock()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "PORTFOLIO ARCHITECT")
        self.home_btn(s)
        text_outline(s, "PORTFOLIO ARCHITECT: $1,000,000 TO DEPLOY", W // 2, 56, 21, YELLOW, px=2)
        text(s, "Long-only  |  fully invested  |  max 7.5% per stock  |  date hidden - decide from the data below", W // 2, 84, 12, PINK, "center", False)
        # macro strip
        tiles = macro_tiles(self.scn)
        tw = (W - 48) // len(tiles)
        for i, (lbl, val) in enumerate(tiles):
            r = pygame.Rect(24 + i * tw, 104, tw - 6, 44)
            pygame.draw.rect(s, PANEL, r, border_radius=5)
            pygame.draw.rect(s, (90, 60, 150), r, 1, border_radius=5)
            text(s, lbl, r.x + 7, r.y + 4, 10, CYAN, shadow=False)
            text(s, val, r.x + 7, r.y + 20, 15, WHITE, shadow=False)
        for i, a in enumerate(PA_APPROACHES):
            br = (24 + i * 330, 154, 316, 30)
            button(s, br, PA_LABEL[a], self.hot(br), color=(170, 70, 230) if a == self.approach else DGREY, size=12)
            self.add_btn(br, lambda a=a: self.set_app(a), sound="blip")
        w = self.weights()
        cols = [("COMPANY", 168, "l"), ("SECTOR", 92, "l"), ("MKT CAP", 62, "r"), ("P/E", 42, "r"), ("DIV", 44, "r"),
                ("REV GR", 54, "r"), ("EBITDA", 56, "r"), ("12M RET", 60, "r"), ("VOL", 44, "r"), ("BETA", 44, "r"), ("CORR", 44, "r")]
        x0, y0 = 28, 192
        x = x0
        for lbl, cw, al in cols:
            text(s, lbl, x + (cw - 4 if al == "r" else 0), y0, 10, CYAN, "right" if al == "r" else "left", False)
            x += cw
        text(s, "WEIGHT", 790, y0, 10, CYAN, shadow=False)
        rh = 23
        for i, st in enumerate(self.stocks):
            y = y0 + 16 + i * rh
            row = pygame.Rect(24, y - 2, 976, rh - 1)
            if row.collidepoint(self.mouse):
                self.focus = i
            if i == self.focus:
                pygame.draw.rect(s, (60, 24, 84), row)
            est = "~" if st.est else ""
            vals = [(fit(st.name, 12, 162), WHITE, "l"), (fit(st.sector, 11, 88), SECTOR_COLOR.get(st.sector, WHITE), "l"),
                    (("${:.0f}B".format(st.mcap) if st.mcap >= 1 else "${:.1f}B".format(st.mcap)) if st.mcap else "n/a", WHITE, "r"),
                    ("{:.0f}".format(st.pe) if st.pe else "n/m", WHITE, "r"), ("{:.1f}%".format(st.dy), WHITE, "r"),
                    (est + "{:+.0f}%".format(st.revg) if st.revg is not None else "n/a", WHITE, "r"),
                    (est + "{:.0f}%".format(st.ebitda) if st.ebitda is not None else "n/a", WHITE, "r"),
                    ("{:+.0f}%".format(st.mom), GREEN if st.mom >= 0 else RED, "r"), ("{:.0f}%".format(100 * lab_vol(st)), WHITE, "r"),
                    ("{:.2f}".format(st.beta), WHITE, "r"), ("{:.2f}".format(self.avgcorr[i]), WHITE, "r")]
            x = x0
            for (v, col, al), (lbl, cw, _) in zip(vals, cols):
                text(s, v, x + (cw - 4 if al == "r" else 0), y + 2, 12, col, "right" if al == "r" else "left", False)
                x += cw
            if self.approach == "MANUAL":
                b1 = (752, y, 24, rh - 4)
                button(s, b1, "-", self.hot(b1), color=RED, size=12)
                self.add_btn(b1, lambda i=i: self.adj(i, -0.005), sound=None)
                b2 = (916, y, 24, rh - 4)
                button(s, b2, "+", self.hot(b2), color=GREEN, size=12)
                self.add_btn(b2, lambda i=i: self.adj(i, 0.005), sound=None)
            col = RED if w[i] > PA_CAP + 1e-6 else GREEN
            bar(s, (782, y + 5, 128, 10), w[i] / 0.10, col, limit=PA_CAP / 0.10)
            text(s, "{:.1f}%".format(100 * w[i]), W - 26, y + 2, 12, col, "right", False)
        by = y0 + 16 + len(self.stocks) * rh + 4
        st = self.stocks[self.focus]
        info = "{}: {}.  P/B {}  |  operating profitability {}  |  asset growth {}  |  {}".format(
            st.name, st.desc, "{:.1f}".format(st.pb) if st.pb else "n/a",
            "{:.0f}%".format(st.opprof) if st.opprof is not None else "n/a",
            "{:+.0f}%".format(st.assetg) if st.assetg is not None else "n/a",
            "estimates (~) are sector-typical" if st.est else "annual-report values")
        text(s, fit(info, 11, W - 56), 28, by, 11, GOLD, shadow=False)
        vol = lab_port_vol(w, self.stocks)
        exp = sum(self.mu[i] * w[i] for i in range(len(w)))
        effn = 1 / max(1e-9, sum(x * x for x in w))
        sect = {}
        for i, st_ in enumerate(self.stocks):
            sect[st_.sector] = sect.get(st_.sector, 0) + w[i]
        big = max(sect.items(), key=lambda kv: kv[1])
        errs = self.checks(w)
        text(s, "EST. VOL {:.1f}%   EXP. RETURN {:.1f}%   EFFECTIVE # STOCKS {:.1f}   LARGEST SECTOR {} {:.0f}%".format(
            100 * vol, 100 * exp, effn, big[0], 100 * big[1]), 28, by + 20, 12, WHITE, shadow=False)
        text(s, ("X " + "; ".join(errs)) if errs else "All constraints met.", 28, by + 40, 12, RED if errs else GREEN, shadow=False)
        text(s, "12M RET = past 12 months; VOL/BETA/CORR from trailing prices; fundamentals approximate. Hover a row for details.",
             28, 662, 10, GREY, shadow=False)
        br = (W - 254, 636, 230, 44)
        button(s, br, "LOCK IN >", self.hot(br), size=15)
        self.add_btn(br, self.lock, sound=None)


class PAHistoryState(State):
    """After locking in: what actually happened that year - the story, the macro path, the sector returns. No quiz, no grade."""
    track, stage = PA_TRACK, "WHAT HAPPENED"

    def __init__(self, g, pa):
        super().__init__(g)
        self.pa, scn = pa, pa.scn
        w = pa.weights()
        self.wsect = {sec: 0.0 for sec in SECTORS}
        for st, x in zip(pa.stocks, w):
            self.wsect[st.sector] += x
        self.sect = {sec: math.prod(1 + r for r in scn.sector_r[sec]) - 1 for sec in SECTORS}
        tsx = tsx_stats(scn)
        self.tsx_ret = tsx["ret"]
        self.tsx_q = []
        v = 1.0
        for q in range(4):
            v *= 1 + scn.tsx_r[q]
            self.tsx_q.append(v - 1)

    def go(self):
        self.g.goto(PAResultState(self.g, self.pa))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self.go()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "PORTFOLIO ARCHITECT")
        scn = self.pa.scn
        text_outline(s, "WHAT HAPPENED: {}".format(scn.raw["reveal_title"]), W // 2, 54, 19, YELLOW, px=2)
        fr = frame(s, (24, 102, 600, 128), color=BLUE, title="THE STORY - FROM " + scn.raw["reveal_date"].upper())
        text_wrap(s, scn.raw["reveal_text"], fr.x + 14, fr.y + 16, fr.w - 28, 12, WHITE, line_h=16)
        # macro path
        fr2 = frame(s, (24, 240, 600, 162), color=BLUE, title="HOW THE MACRO MOVED (start of each quarter -> year-end)")
        keys = [("BoC rate %", "rate", "{:.2f}"), ("10Y GoC %", "y10", "{:.2f}"), ("CPI y/y %", "cpi", "{:.1f}"),
                ("Oil US$", "oil", "{:.0f}"), ("CAD/USD", "cad", "{:.2f}")]
        heads = ["START"] + [q.split()[0] for q in scn.raw["quarters"][1:]] + ["END"]
        for j, h in enumerate(heads):
            text(s, h, fr2.x + 220 + j * 74, fr2.y + 14, 10, CYAN, "right", False)
        for i, (lbl, k, f) in enumerate(keys):
            y = fr2.y + 32 + i * 21
            text(s, lbl, fr2.x + 14, y, 12, WHITE, shadow=False)
            for j in range(5):
                text(s, f.format(scn.macro[j][k]), fr2.x + 220 + j * 74, y, 12, WHITE if j in (0, 4) else GREY, "right", False)
        y = fr2.y + 32 + 5 * 21
        text(s, "S&P/TSX (cum.)", fr2.x + 14, y, 12, YELLOW, shadow=False)
        text(s, "0%", fr2.x + 220, y, 12, GREY, "right", False)
        for j in range(4):
            v = self.tsx_q[j]
            text(s, "{:+.0f}%".format(100 * v), fr2.x + 220 + (j + 1) * 74, y, 12, GREEN if v >= 0 else RED, "right", False)
        # headlines by quarter
        fr3 = frame(s, (24, 412, 600, 216), color=DGREY, fill=BLACK, title="WHAT THE NEWS SAID, QUARTER BY QUARTER")
        y = fr3.y + 16
        for q in range(4):
            text(s, scn.raw["quarters"][q], fr3.x + 14, y, 12, GOLD, shadow=False)
            heads_q = scn.news[q + 1][:2]
            for h in heads_q:
                text(s, fit("- " + h, 11, fr3.w - 120), fr3.x + 96, y, 11, WHITE, shadow=False)
                y += 16
            y += 4
        # sector returns with your weights
        fr4 = frame(s, (636, 102, 364, 526), color=PINK, title="SECTOR RETURNS THAT YEAR", title_color=PINK)
        text(s, "YOUR WT", fr4.x + 150, fr4.y + 14, 10, CYAN, "right", False)
        text(s, "TSX WT", fr4.x + 206, fr4.y + 14, 10, CYAN, "right", False)
        text(s, "RETURN", fr4.right - 14, fr4.y + 14, 10, CYAN, "right", False)
        mx = max(0.05, max(abs(v) for v in self.sect.values()))
        for i, sec in enumerate(sorted(SECTORS, key=lambda k: -self.sect[k])):
            y = fr4.y + 36 + i * 40
            ow = self.wsect[sec] - scn.bench_w[sec]
            text(s, fit(sec, 12, 110), fr4.x + 14, y, 12, SECTOR_COLOR.get(sec, WHITE), shadow=False)
            text(s, "{:.0f}%".format(100 * self.wsect[sec]), fr4.x + 150, y, 12, (GREEN if ow > 0.02 else (RED if ow < -0.02 else WHITE)), "right", False)
            text(s, "{:.0f}%".format(100 * scn.bench_w[sec]), fr4.x + 206, y, 12, GREY, "right", False)
            v = self.sect[sec]
            text(s, "{:+.0f}%".format(100 * v), fr4.right - 14, y, 12, GREEN if v >= self.tsx_ret else RED, "right", False)
            wpx = int(120 * abs(v) / mx)
            cx = fr4.x + 220
            pygame.draw.rect(s, GREEN if v >= self.tsx_ret else RED, (cx, y + 18, wpx, 6) if v >= 0 else (cx + 120 - wpx, y + 18, wpx, 6))
        text(s, "Green weight = you were overweight vs the TSX", fr4.x + 14, fr4.bottom - 24, 10, GREY, shadow=False)
        br = (W - 314, 636, 290, 44)
        button(s, br, "SEE MY RESULTS >", self.hot(br), size=14)
        self.add_btn(br, self.go)


class PAResultState(State):
    track = PA_TRACK

    def __init__(self, g, pa):
        super().__init__(g)
        self.pa, scn = pa, pa.scn
        self.stage = "RESULTS"
        self.page = 0
        stocks = pa.stocks
        self.pf = {"YOU": pa.weights()}
        self.pf.update(pa.port)
        self.stats = {k: port_stats(stocks, w, scn) for k, w in self.pf.items()}
        self.tsx = tsx_stats(scn)
        for k, w in self.pf.items():
            st = self.stats[k]
            st["effn"] = 1 / max(1e-9, sum(x * x for x in w))
            sect = {}
            for i, s_ in enumerate(stocks):
                sect[s_.sector] = sect.get(s_.sector, 0) + w[i]
            st["maxsect"] = max(sect.values())
        me = self.stats["YOU"]
        comp = [k for k in ("EQUAL", "MINVAR", "MAXSHARPE") if k != pa.approach]
        beat_sh = sum(1 for k in comp if me["sharpe"] > self.stats[k]["sharpe"])
        beat_r = sum(1 for k in comp if me["ret"] > self.stats[k]["ret"])
        errs = pa.checks(pa.weights())
        div = 25 * min(1.0, me["effn"] / 12) * (1.0 if me["maxsect"] <= 0.30 else 0.7)
        self.rows = [("Risk-adjusted return (Sharpe)", 35 * beat_sh / len(comp), 35), ("Diversification", div, 25),
                     ("Investment return", 25 * beat_r / len(comp), 25), ("Constraints met", max(0, 15 - 7.5 * len(errs)), 15)]
        self.score = sum(r[1] for r in self.rows)
        self.errs = errs
        self.attr = brinson_single(stocks, pa.weights(), scn)
        # report against the actual S&P/TSX and the portfolio's net return; costs and the index-vs-sector-model gap go to 'other'
        self.attr["port_ret"], self.attr["bench_ret"] = me["ret"], self.tsx["ret"]
        self.attr["active"] = me["ret"] - self.tsx["ret"]
        self.attr["other"] = self.attr["active"] - self.attr["alloc"] - self.attr["sel"] - self.attr["inter"]
        self.attr["model"] = "Brinson-Hood-Beebower, one period (buy and hold)"
        g.record("pa", self.score, scenario=scn.raw["id"], approach=pa.approach, ret=round(me["ret"], 4), sharpe=round(me["sharpe"], 3),
                 attr=attr_record(self.attr), **{"ret_" + k.lower(): round(self.stats[k]["ret"], 4) for k in ("EQUAL", "MINVAR", "MAXSHARPE")})
        L = ["PORTFOLIO ARCHITECT REPORT - {}".format(g.name), "Scenario: {} ({})".format(scn.raw["reveal_title"], scn.raw["reveal_date"]),
             "Approach: " + PA_LABEL[pa.approach], "Data: " + DATA_SOURCE, ""]
        for k in ["YOU", "EQUAL", "MINVAR", "MAXSHARPE"]:
            st = self.stats[k]
            L.append("{:<10} return {:+.1f}%  vol {:.1f}%  Sharpe {:.2f}  maxDD {:.1f}%  effective N {:.1f}  max sector {:.0f}%".format(
                k, 100 * st["ret"], 100 * st["vol"], st["sharpe"], 100 * st["mdd"], st["effn"], 100 * st["maxsect"]))
        L += ["TSX return {:+.1f}%".format(100 * self.tsx["ret"]),
              "Weights: " + ", ".join("{} {:.1f}%".format(st.ticker, 100 * w) for st, w in zip(stocks, pa.weights())),
              "Score {:.0f}/100 = " .format(self.score) + ", ".join("{} {:.0f}/{}".format(a, b, c) for a, b, c in self.rows),
              "", "WHAT HAPPENED: " + scn.raw["reveal_text"]] + attr_lines(self.attr)
        self.path = g.save_report("architect", L)

    def enter(self):
        self.g.sfx.play("fanfare")

    def flip(self):
        self.page = 1 - self.page
        self.stage = PA_TRACK[2 + self.page]
        self.g.sfx.play("page")

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_TAB, pygame.K_RIGHT, pygame.K_LEFT):
            self.flip()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "PORTFOLIO ARCHITECT")
        self.home_btn(s)
        scn = self.pa.scn
        if self.page == 1:
            text_outline(s, "PERFORMANCE ATTRIBUTION (BRINSON)", W // 2, 58, 20, YELLOW, px=2)
            draw_brinson(s, self.attr, top=86)
        else:
            self.draw_results(s, scn)
        b0 = (24, 640, 240, 40)
        button(s, b0, "ATTRIBUTION >" if self.page == 0 else "< RESULTS", self.hot(b0), color=BLUE, size=13)
        self.add_btn(b0, self.flip, sound=None)
        b1, b2 = (W // 2 - 110, 640, 220, 40), (W - 244, 640, 220, 40)
        button(s, b1, "NEW UNIVERSE", self.hot(b1), color=(150, 60, 200), size=13)
        button(s, b2, "BACK TO ARCADE", self.hot(b2), size=13)
        self.add_btn(b1, lambda: self.g.launch("pa"))
        self.add_btn(b2, self.g.to_hub)

    def draw_results(self, s, scn):
        text_outline(s, "{}  -  {}".format(scn.raw["reveal_date"], scn.raw["reveal_title"]), W // 2, 58, 19, YELLOW, px=2)
        fr = frame(s, (24, 96, 640, 300), color=BLUE, title="ONE YEAR LATER (net of 0.1% trading costs)")
        cols = [("", 186, "l"), ("RETURN", 76, "r"), ("VOL", 64, "r"), ("SHARPE", 72, "r"), ("MAX DD", 74, "r"), ("EFF. N", 62, "r"), ("MAX SECT", 76, "r")]
        order = [("YOU (" + PA_LABEL[self.pa.approach] + ")", "YOU"), ("EQUAL WEIGHT", "EQUAL"), ("MIN VARIANCE", "MINVAR"),
                 ("MAX SHARPE (revealed)", "MAXSHARPE")]
        rows = []
        for lbl, k in order:
            st = self.stats[k]
            rows.append([lbl, "{:+.1f}%".format(100 * st["ret"]), "{:.1f}%".format(100 * st["vol"]), "{:.2f}".format(st["sharpe"]),
                         "{:.1f}%".format(100 * st["mdd"]), "{:.1f}".format(st["effn"]), "{:.0f}%".format(100 * st["maxsect"])])
        t = self.tsx
        rows.append(["S&P/TSX", "{:+.1f}%".format(100 * t["ret"]), "{:.1f}%".format(100 * t["vol"]), "{:.2f}".format(t["sharpe"]),
                     "{:.1f}%".format(100 * t["mdd"]), "-", "-"])
        draw_table(s, cols, rows, fr.x + 14, fr.y + 18, 38, lambda i, j, v: PINK if i == 0 else (CYAN if i == 3 else (GREY if i == 4 else WHITE)), size=14)
        text_wrap(s, "Vol and Sharpe come from {} returns over one year - illustrative. Buy-and-hold: weights drift with prices.".format(
            self.stats["YOU"]["freq"]), fr.x + 16, fr.bottom - 36, fr.w - 32, 11, GREY, line_h=14)
        fr2 = frame(s, (680, 96, 320, 300), color=PINK, title="SCORECARD", title_color=PINK)
        for i, (lbl, pts, mx) in enumerate(self.rows):
            y = fr2.y + 22 + i * 52
            text(s, fit(lbl, 12, 230), fr2.x + 14, y, 12, WHITE, shadow=False)
            bar(s, (fr2.x + 14, y + 20, 220, 10), pts / mx, GREEN if pts >= 0.7 * mx else (GOLD if pts > 0 else RED))
            text(s, "{:.0f}/{}".format(pts, mx), fr2.right - 14, y + 14, 13, WHITE, "right", False)
        gr, title = grade_for(self.score)
        text(s, "TOTAL {:.0f}/100 ({})".format(self.score, gr), fr2.x + 14, fr2.bottom - 34, 15, YELLOW)
        fr3 = frame(s, (24, 408, 976, 220), color=DGREY, fill=BLACK, title="AFTER THE FACT: THE MAXIMUM-SHARPE PORTFOLIO")
        ms = self.pf["MAXSHARPE"]
        top = sorted(range(len(ms)), key=lambda i: -ms[i])[:5]
        text(s, fit("It held: " + ", ".join("{} {:.1f}%".format(self.pa.stocks[i].name, 100 * ms[i]) for i in top if ms[i] > 0.001), 13, fr3.w - 32),
             fr3.x + 16, fr3.y + 18, 13, CYAN, shadow=False)
        a = self.attr
        text_wrap(s, "The maximum-Sharpe portfolio is built from EXPECTED returns, so it leans hard on a forecast and piles into the names that "
                     "look best on paper - estimation error at work. Minimum variance needs only the risk estimates, and equal weight needs "
                     "no estimates at all, which is why it is so hard to beat out of sample. Your result vs the TSX: allocation {:+.1f} pts, "
                     "selection {:+.1f} pts, interaction {:+.1f} pts (see ATTRIBUTION).".format(100 * a["alloc"], 100 * a["sel"], 100 * a["inter"])
                  + ("  Constraint issues: " + "; ".join(self.errs) if self.errs else ""),
                  fr3.x + 16, fr3.y + 44, fr3.w - 32, 13, WHITE, line_h=19)


# ====================================================================================================
#  RISK MANAGER  -  inherited portfolio with problems: spot them, then fix them under three scenarios
#  Uses the Risk Desk single-index inputs (illustrative). The portfolio must be brought inside the TCF IPS:
#  stocks <= 8%, sector bands, no fossil fuels, USD 25-35%, cash 1-10%, at least 7 sectors.
# ====================================================================================================
RM_TRACK = ["DIAGNOSE", "FIX", "RESULTS"]
RM_START = {"TD": 14, "RY": 12, "BMO": 9, "CNQ": 12, "SU": 9, "ENB": 7, "SHOP": 9, "NVDA": 6, "CP": 5, "ATD": 4, "FTS": 3, "BCE": 3, "CAD": 7}
RM_ADDS = ["XST", "XRE", "ZIN", "XMA", "XLV", "XLU", "XLC", "XLY", "XLK"]
RM_STOCK_CAP, RM_CASH_MAX = 8.0, 10.0
RM_SCEN = [
    ("RATES +1 PP", "Bond yields jump one percentage point", 0.0,
     {"Utilities": -0.08, "Real Estate": -0.09, "Comm. Services": -0.05, "Info Tech": -0.07, "Financials": 0.02, "Cons. Staples": -0.03,
      "Energy": -0.01, "Materials": -0.02, "Industrials": -0.03, "Cons. Discr.": -0.04, "Health Care": -0.03}, 0.0),
    ("OIL -25%", "Crude falls a quarter; the loonie weakens 3%", 0.0,
     {"Energy": -0.18, "Materials": -0.03, "Financials": -0.02, "Industrials": 0.01, "Cons. Discr.": 0.02}, -0.03),
    ("TSX -15%", "Broad market downturn", -0.15, {}, 0.0),
]


def rm_scen_loss(w, sc):
    name, story, mkt, sect, dcad = sc
    tot = 0.0
    for t, v in w.items():
        i = RD_INFO[t]
        if i["kind"] == "CASH":
            r = -dcad if i["ccy"] == "USD" else 0.0
        else:
            sb = RD_SECT_BETA.get(i["sector"], 1.0)
            r = i["beta"] * mkt + sect.get(i["sector"], 0.0) * (i["beta"] / sb) + (-dcad if i["ccy"] == "USD" else 0.0)
        tot += v * r
    return tot


def rm_corr(a, b):
    ia, ib = RD_INFO[a], RD_INFO[b]
    c = ia["beta"] * ib["beta"] * RD_SIGMA_M ** 2 + (RD_SECT_IDIO[ia["sector"]] ** 2 if ia["sector"] == ib["sector"] else 0.0)
    va = math.sqrt(ia["beta"] ** 2 * RD_SIGMA_M ** 2 + RD_SECT_IDIO[ia["sector"]] ** 2 + ia["sel"] ** 2)
    vb = math.sqrt(ib["beta"] ** 2 * RD_SIGMA_M ** 2 + RD_SECT_IDIO[ib["sector"]] ** 2 + ib["sel"] ** 2)
    return c / (va * vb)


def rm_bench_sigma():
    bsum = sum(RD_BENCH.values())
    bw = {s: RD_BENCH[s] / bsum for s in RD_SECTORS}
    bb = sum(bw[s] * RD_SECT_BETA[s] for s in RD_SECTORS)
    return math.sqrt(bb ** 2 * RD_SIGMA_M ** 2 + sum(bw[s] ** 2 * RD_SECT_IDIO[s] ** 2 for s in RD_SECTORS))


def rm_measure(w):
    st = rd_stats(w)
    ws = {s: 100 * v for s, v in st["ws"].items()}
    stocks = {t: 100 * v for t, v in w.items() if RD_INFO[t]["kind"] == "STOCK"}
    top = sorted([t for t in w if RD_INFO[t]["kind"] != "CASH"], key=lambda t: -w[t])[:6]
    pairs = [(a, b) for i, a in enumerate(top) for b in top[i + 1:]]
    avgc = sum(rm_corr(a, b) for a, b in pairs) / max(1, len(pairs))
    hip = sum(1 for a, b in pairs if rm_corr(a, b) > 0.5)
    losses = [rm_scen_loss(w, sc) for sc in RM_SCEN]
    rc = rd_risk_contrib(w)
    top3 = sum(sorted((v[0] for v in rc.values()), reverse=True)[:3])
    cash = 100 * st["cash"]
    usd = 100 * st["usd"]
    br = ["{} {:.1f}% (max 8%)".format(t, v) for t, v in stocks.items() if v > RM_STOCK_CAP + 1e-6]
    br += ["{} {:.1f}% (IPS {:.0f}-{:.0f}%)".format(s_, v, *RD_BAND[s_]) for s_, v in ws.items() if not (RD_BAND[s_][0] - 1e-6 <= v <= RD_BAND[s_][1] + 1e-6)]
    if not (RD_USD_BAND[0] - 1e-6 <= usd <= RD_USD_BAND[1] + 1e-6):
        br.append("USD {:.1f}% (IPS 25-35%)".format(usd))
    if not (RD_CASH_BAND[0] - 1e-6 <= cash <= RD_CASH_BAND[1] + 1e-6):
        br.append("cash {:.1f}% (IPS 1-10%)".format(cash))
    if st["nsec"] < RD_MIN_SECTORS:
        br.append("{} sectors (IPS min 7)".format(st["nsec"]))
    breaches = ([t for t, v in stocks.items() if v > RM_STOCK_CAP + 1e-6], br)
    return dict(w=dict(w), sigma=st["sigma"], beta=st["beta"], ws=ws, stocks=stocks, avgcorr=avgc, hipairs=hip, losses=losses, worst=min(losses),
                usd=usd, nsec=st["nsec"],
                total=sum(losses), top3=top3,
                cash=cash, breaches=breaches, hhi=sum((v / 100) ** 2 for t, v in stocks.items()))


def rm_top_pair(w):
    top = sorted([t for t in w if RD_INFO[t]["kind"] != "CASH"], key=lambda t: -w[t])[:6]
    pairs = [(rm_corr(a, b), a, b) for i, a in enumerate(top) for b in top[i + 1:]]
    return max(pairs) if pairs else (0.0, "-", "-"), top


def rm_explain(m):
    (c, a, b), _ = rm_top_pair(m["w"])
    same = RD_INFO[a]["sector"] == RD_INFO[b]["sector"] if a in RD_INFO and b in RD_INFO else False
    bs = 100 * rm_bench_sigma()
    return [
        ("Volatility (estimated)", "{:.1f}%  vs benchmark {:.1f}%".format(100 * m["sigma"], bs),
         "In a typical year the value swings about +/-{:.0f}% around its average; the benchmark swings +/-{:.0f}%. Higher = bumpier ride.".format(100 * m["sigma"], bs)),
        ("Beta", "{:.2f}".format(m["beta"]),
         "When the market moves 10%, this portfolio tends to move about {:.1f}%. The IPS caps beta at 1.2.".format(10 * m["beta"])),
        ("Correlation (biggest holdings)", "{} & {} = {:.2f}".format(a, b, c),
         "Correlation runs from -1 (move opposite) through 0 (unrelated) to +1 (move in lockstep). {} {} - owning both adds little "
         "diversification. {} of the 15 pairs among the 6 biggest holdings are above 0.5.".format(
             a + " and " + b, "share a sector and the same economic driver" if same else "both ride the same market swings", m["hipairs"])),
        ("Risk concentration", "top 3 = {:.0f}% of risk".format(100 * m["top3"]),
         "The three riskiest positions cause {:.0f}% of all the ups and downs - risk is more concentrated than the weights suggest.".format(100 * m["top3"])),
        ("USD exposure / sectors / cash", "{:.1f}% / {} / {:.1f}%".format(m["usd"], m["nsec"], m["cash"]),
         "IPS: 25-35% in US dollars, at least 7 sectors, cash between 1% and 10%."),
    ]


def rm_corr_overlay(s, st, w):
    _, top = rm_top_pair(w)
    ov = frame(s, (60, 100, W - 120, 528), color=PINK, fill=BLACK, title="CORRELATION MAP - THE 6 BIGGEST HOLDINGS (click anywhere to close)", title_color=PINK)
    n = len(top)
    cell, x0, y0 = 62, ov.x + 120, ov.y + 50
    for j, t in enumerate(top):
        text(s, t, x0 + j * cell + cell // 2, y0 - 22, 12, CYAN, "center", False)
        text(s, t, x0 - 10, y0 + j * cell + cell // 2 - 8, 12, CYAN, "right", False)
    for i, a in enumerate(top):
        for j, b in enumerate(top):
            c = 1.0 if a == b else rm_corr(a, b)
            k = max(0.0, min(1.0, c))
            col = (int(40 + 200 * k), int(20 + 40 * k), int(70 + 90 * k))
            pygame.draw.rect(s, col, (x0 + j * cell + 2, y0 + i * cell + 2, cell - 4, cell - 4), border_radius=6)
            text(s, "{:.2f}".format(c), x0 + j * cell + cell // 2, y0 + i * cell + cell // 2 - 8, 13, WHITE, "center")
    tx = x0 + n * cell + 30
    lines = ["HOW TO READ IT",
             "Each square is the correlation between two holdings - how closely their prices move together.",
             "+1.00: they move in lockstep. 0: unrelated. Negative: one tends to rise when the other falls.",
             "Bright squares (above 0.5) mean the two stocks are partly the same bet. Here they are Canadian banks or oil "
             "producers driven by the same economy or the same oil price.",
             "Diversification works when you combine assets with LOW correlation - for example a bank with a health-care ETF.",
             "Estimates come from a single-index model: market beta plus a shared sector factor (illustrative inputs)."]
    y = y0 - 22
    for i, ln in enumerate(lines):
        y = text_wrap(s, ln, tx, y, ov.right - tx - 20, 13 if i == 0 else 12, PINK if i == 0 else WHITE, line_h=17) + 10
    st.btns = [(ov, lambda: setattr(st, "cmap", False), "page")]


RM_CHECKS = [
    ("Holds fossil-fuel companies the IPS excludes", lambda m: m["ws"]["Energy"] > 0.05),
    ("A single stock is above the IPS 8% limit", lambda m: max(m["stocks"].values()) > RM_STOCK_CAP),
    ("USD exposure is outside the IPS 25-35% band", lambda m: not (RD_USD_BAND[0] <= m["usd"] <= RD_USD_BAND[1])),
    ("Volatility is above the benchmark's", lambda m: m["sigma"] > 1.05 * rm_bench_sigma()),
    ("Several big holdings move together (pairs correlated over 0.5)", lambda m: m["hipairs"] >= 2),
    ("Cash is outside the IPS 1-10% band", lambda m: not (RD_CASH_BAND[0] <= m["cash"] <= RD_CASH_BAND[1])),
    ("Fewer than the IPS minimum of 7 sectors are held", lambda m: m["nsec"] < RD_MIN_SECTORS),
]


class RMState(State):
    track = RM_TRACK

    def __init__(self, g):
        super().__init__(g)
        tot = sum(RM_START.values())
        self.w0 = {t: v / tot for t, v in RM_START.items()}
        self.w = dict(self.w0)
        self.m0 = rm_measure(self.w0)
        self.truth = [f(self.m0) for _, f in RM_CHECKS]
        self.flags = [False] * len(RM_CHECKS)
        self.phase, self.stage = "diagnose", "DIAGNOSE"
        self.rows = sorted([t for t in RM_START if t != "CAD"], key=lambda t: -RM_START[t]) + RM_ADDS

    def toggle(self, i):
        self.flags[i] = not self.flags[i]

    def to_fix(self):
        self.phase, self.stage = "fix", "FIX"
        self.g.sfx.play("page")

    def adj(self, t, d):
        cash = self.w.get("CAD", 0.0)
        cur = self.w.get(t, 0.0)
        if d > 0:
            d = min(d, cash)
            if d <= 1e-9:
                self.g.sfx.play("bad")
                return
        else:
            d = -min(-d, cur)
            if d >= -1e-9:
                return
        self.w[t] = cur + d
        self.w["CAD"] = cash - d
        if self.w[t] < 1e-9:
            del self.w[t]
        self.g.sfx.play("blip")

    def reset(self):
        self.w = dict(self.w0)

    def turnover(self):
        keys = set(self.w) | set(self.w0)
        return 0.5 * sum(abs(self.w.get(k, 0) - self.w0.get(k, 0)) for k in keys)

    def submit(self):
        self.g.goto(RMResultState(self.g, self))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            (self.to_fix if self.phase == "diagnose" else self.submit)()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "RISK MANAGER")
        self.home_btn(s)
        (self.draw_diag if self.phase == "diagnose" else self.draw_fix)(s)

    def holdings_panel(self, s, x, y, wd, w):
        fr = frame(s, (x, y, wd, 188), color=BLUE, title="THE CLIENT PORTFOLIO (inherited)")
        items = sorted(w.items(), key=lambda kv: -kv[1])
        for i, (t, v) in enumerate(items):
            cx = fr.x + 14 + (i // 7) * (wd // 2)
            yy = fr.y + 16 + (i % 7) * 23
            inf = RD_INFO[t]
            text(s, t, cx, yy, 13, WHITE)
            text(s, fit(inf["sector"], 10, 100), cx + 62, yy + 2, 10, RD_COLOR.get(inf["sector"], GREY), shadow=False)
            text(s, "{:.1f}%".format(100 * v), cx + wd // 2 - 40, yy, 13, RED if (inf["kind"] == "STOCK" and 100 * v > RM_STOCK_CAP) else WHITE, "right", False)

    def draw_diag(self, s):
        m = self.m0
        text_outline(s, "RISK MANAGER: WHAT IS WRONG WITH THIS PORTFOLIO?", W // 2, 60, 21, YELLOW, px=2)
        text(s, "Bring it inside the TCF IPS. Tick every problem you see - some statements are decoys.", W // 2, 92, 12, PINK, "center", False)
        self.holdings_panel(s, 24, 116, 470, self.w0)
        fr = frame(s, (24, 316, 470, 310), color=BLUE, title="RISK STATISTICS - WHAT THEY MEAN")
        y = fr.y + 14
        for a, b, meaning in rm_explain(m):
            text(s, a, fr.x + 14, y, 12, CYAN, shadow=False)
            text(s, b, fr.right - 14, y - 1, 13, WHITE, "right", False)
            y = text_wrap(s, meaning, fr.x + 14, y + 17, fr.w - 28, 10, GREY, line_h=13, max_lines=3) + 6
        fr2 = frame(s, (510, 116, 490, 506), color=PINK, title="DIAGNOSIS - CLICK TO TICK", title_color=PINK)
        for i, (lbl, _) in enumerate(RM_CHECKS):
            r = pygame.Rect(fr2.x + 12, fr2.y + 20 + i * 66, fr2.w - 24, 56)
            on = self.flags[i]
            frame(s, r, color=PINK if on else (BLUE2 if r.collidepoint(self.mouse) else BLUE), fill=(70, 22, 80) if on else PANEL)
            text(s, "[X]" if on else "[ ]", r.x + 14, r.y + 17, 16, PINK if on else GREY)
            text_wrap(s, lbl, r.x + 60, r.y + 10, r.w - 76, 14, WHITE, line_h=18, max_lines=2)
            self.add_btn(r, lambda i=i: self.toggle(i), sound="blip")
        b0 = (24, 636, 250, 46)
        button(s, b0, "CORRELATION MAP", self.hot(b0), color=BLUE, size=13)
        self.add_btn(b0, lambda: setattr(self, "cmap", not getattr(self, "cmap", False)), sound="page")
        br = (W - 254, 636, 230, 46)
        button(s, br, "RUN THE SCENARIOS >", self.hot(br), size=13)
        self.add_btn(br, self.to_fix, sound=None)
        if getattr(self, "cmap", False):
            rm_corr_overlay(s, self, self.w0)

    def draw_fix(self, s):
        m = rm_measure(self.w)
        text_outline(s, "FIX IT: REBALANCE THE PORTFOLIO", W // 2, 60, 21, YELLOW, px=2)
        text(s, "- sells 1% into cash, + buys 1% with cash. Clear every IPS breach and cut scenario losses - without churning.", W // 2, 92, 12, PINK, "center", False)
        x0, y0, rh = 24, 116, 22
        text(s, "POSITION", x0 + 8, y0, 11, CYAN, shadow=False)
        text(s, "START", x0 + 300, y0, 11, CYAN, "right", False)
        text(s, "NOW", x0 + 560, y0, 11, CYAN, "right", False)
        for i, t in enumerate(self.rows):
            y = y0 + 18 + i * rh
            inf = RD_INFO[t]
            v = 100 * self.w.get(t, 0)
            new = t in RM_ADDS
            if new and i == len(self.rows) - len(RM_ADDS):
                pygame.draw.line(s, BLUE, (x0, y - 3), (x0 + 580, y - 3), 1)
            text(s, t, x0 + 8, y, 12, GREEN if new else WHITE, shadow=False)
            text(s, fit(inf["name"], 11, 150), x0 + 70, y + 1, 11, GREY, shadow=False)
            text(s, "{:.1f}%".format(100 * self.w0.get(t, 0)), x0 + 300, y, 12, GREY, "right", False)
            b1 = (x0 + 318, y - 1, 26, rh - 3)
            button(s, b1, "-", self.hot(b1), color=RED, size=12)
            self.add_btn(b1, lambda t=t: self.adj(t, -0.01), sound=None)
            over = inf["kind"] == "STOCK" and v > RM_STOCK_CAP + 1e-6
            bar(s, (x0 + 352, y + 3, 120, 10), v / 15.0, RED if over else (GREEN if new else PINK), limit=RM_STOCK_CAP / 15.0 if inf["kind"] == "STOCK" else None)
            b2 = (x0 + 480, y - 1, 26, rh - 3)
            button(s, b2, "+", self.hot(b2), color=GREEN, size=12)
            self.add_btn(b2, lambda t=t: self.adj(t, 0.01), sound=None)
            text(s, "{:.1f}%".format(v), x0 + 560, y, 12, RED if over else WHITE, "right", False)
        y = y0 + 18 + len(self.rows) * rh + 4
        cash = m["cash"]
        text(s, "CASH (CAD)", x0 + 8, y, 12, CYAN, shadow=False)
        text(s, "{:.1f}%".format(cash), x0 + 560, y, 12, WHITE if RD_CASH_BAND[0] <= cash <= RD_CASH_BAND[1] else RED, "right", False)
        fr = frame(s, (620, 116, 380, 230), color=RED, title="SCENARIO LOSSES: START -> NOW")
        for i, sc in enumerate(RM_SCEN):
            yy = fr.y + 20 + i * 64
            text(s, sc[0], fr.x + 14, yy, 13, GOLD)
            text(s, fit(sc[1], 9, 200), fr.x + 14, yy + 19, 9, GREY, shadow=False)
            a, b = self.m0["losses"][i], m["losses"][i]
            text(s, "{:+.1f}%".format(100 * a), fr.right - 110, yy + 2, 13, GREY, "right", False)
            text(s, "->", fr.right - 100, yy + 2, 12, DGREY, shadow=False)
            text(s, "{:+.1f}%".format(100 * b), fr.right - 14, yy + 2, 14, GREEN if b > a + 1e-4 else (RED if b < a - 1e-4 else WHITE), "right", False)
            text(s, rd_money(b * 1_000_000) + " on $1M", fr.right - 14, yy + 22, 10, GREY, "right", False)
        fr2 = frame(s, (620, 360, 380, 262), color=BLUE, title="IPS & RISK NOW")
        st_b, br = m["breaches"]
        rows = [("IPS breaches", "{} left".format(len(br)) if br else "none - compliant", RED if br else GREEN),
                ("USD exposure", "{:.1f}%  (IPS 25-35%)".format(m["usd"]), GREEN if RD_USD_BAND[0] <= m["usd"] <= RD_USD_BAND[1] else RED),
                ("Energy (IPS: 0%)", "{:.1f}%".format(m["ws"]["Energy"]), RED if m["ws"]["Energy"] > 0.05 else GREEN),
                ("Stocks above 8%", ", ".join(st_b) if st_b else "none", RED if st_b else GREEN),
                ("Volatility", "{:.1f}%  (start {:.1f}%)".format(100 * m["sigma"], 100 * self.m0["sigma"]), WHITE),
                ("Top-3 risk share", "{:.0f}%  (start {:.0f}%)".format(100 * m["top3"], 100 * self.m0["top3"]), WHITE),
                ("Turnover (one-way)", "{:.0f}%".format(100 * self.turnover()), WHITE),
                ("Cash / sectors", "{:.1f}%  /  {}".format(cash, m["nsec"]), GREEN if (RD_CASH_BAND[0] <= cash <= RD_CASH_BAND[1] and m["nsec"] >= 7) else RED)]
        for i, (a, b, col) in enumerate(rows):
            text(s, a, fr2.x + 14, fr2.y + 16 + i * 29, 12, CYAN, shadow=False)
            text(s, fit(b, 12, 180), fr2.right - 14, fr2.y + 15 + i * 29, 12, col, "right", False)
        b0 = (24, 636, 150, 46)
        button(s, b0, "RESET", self.hot(b0), color=BLUE, size=13)
        self.add_btn(b0, self.reset)
        br = (W - 254, 636, 230, 46)
        button(s, br, "SUBMIT FIXES >", self.hot(br), size=14)
        self.add_btn(br, self.submit, sound=None)


class RMResultState(State):
    track, stage = RM_TRACK, "RESULTS"

    def __init__(self, g, rm):
        super().__init__(g)
        self.rm = rm
        m0, m1 = rm.m0, rm_measure(rm.w)
        self.m0, self.m1 = m0, m1
        self.turn = rm.turnover()
        red = (m0["total"] - m1["total"]) / m0["total"] if m0["total"] < 0 else 0.0
        n0, n1 = len(m0["breaches"][1]), len(m1["breaches"][1])
        idok = sum(1 for a, b in zip(rm.flags, rm.truth) if a == b)
        rows = [("Cut in total scenario losses", 35 * max(0.0, min(1.0, red / 0.3)), 35),
                ("IPS breaches cleared ({} -> {})".format(n0, n1), 20 * (1 - n1 / max(1, n0)), 20),
                ("Risk reduced (volatility)", 15 * max(0.0, min(1.0, (m0["sigma"] - m1["sigma"]) / m0["sigma"] / 0.15)), 15),
                ("Diagnosis accuracy", 15 * idok / len(RM_CHECKS), 15),
                ("Turnover discipline", 15 * max(0.0, min(1.0, (0.9 - self.turn) / 0.45)), 15)]
        self.rows = rows
        self.score = sum(r[1] for r in rows)
        self.idok = idok
        g.record("rm", self.score, worst0=round(m0["worst"], 4), worst1=round(m1["worst"], 4), vol0=round(m0["sigma"], 4),
                 vol1=round(m1["sigma"], 4), turnover=round(self.turn, 3), diagnosis=idok, beat=m1["total"] > m0["total"], ips_breaches=n1,
                 loss0=round(m0["total"], 4), loss1=round(m1["total"], 4),
                 weights={k: round(v, 4) for k, v in rm.w.items()})
        L = ["RISK MANAGER REPORT - {}".format(g.name), "", "Diagnosis: {}/{} correct".format(idok, len(RM_CHECKS))]
        L += ["  [{}] {} - actually {}".format("X" if f else " ", lbl, "TRUE" if t else "false") for (lbl, _), f, t in zip(RM_CHECKS, rm.flags, rm.truth)]
        L += ["", "Scenario losses (start -> end):"] + ["  {:<12} {:+.1f}% -> {:+.1f}%".format(sc[0], 100 * a, 100 * b) for sc, a, b in zip(RM_SCEN, m0["losses"], m1["losses"])]
        L += ["Volatility {:.1f}% -> {:.1f}% | turnover {:.0f}%".format(100 * m0["sigma"], 100 * m1["sigma"], 100 * self.turn),
              "Final weights: " + ", ".join("{} {:.1f}%".format(k, 100 * v) for k, v in sorted(rm.w.items(), key=lambda kv: -kv[1])),
              "Score {:.0f}/100".format(self.score), "Illustrative single-index risk inputs and hypothetical scenario shocks."]
        self.path = g.save_report("riskmanager", L)

    def enter(self):
        self.g.sfx.play("fanfare" if self.score >= 60 else "page")

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "RISK MANAGER")
        self.home_btn(s)
        gr, title = grade_for(self.score)
        text_outline(s, "RISK REVIEW: {:.0f}/100  ({} - {})".format(self.score, gr, title), W // 2, 60, 22, YELLOW, px=2)
        fr = frame(s, (24, 100, 470, 250), color=BLUE, title="BEFORE -> AFTER")
        m0, m1 = self.m0, self.m1
        rows = [(sc[0] + " loss", "{:+.1f}%".format(100 * a), "{:+.1f}%".format(100 * b)) for sc, a, b in zip(RM_SCEN, m0["losses"], m1["losses"])]
        rows += [("Volatility", "{:.1f}%".format(100 * m0["sigma"]), "{:.1f}%".format(100 * m1["sigma"])),
                 ("Top-3 risk share", "{:.0f}%".format(100 * m0["top3"]), "{:.0f}%".format(100 * m1["top3"])),
                 ("Largest stock", "{:.1f}%".format(max(m0["stocks"].values())), "{:.1f}%".format(max(m1["stocks"].values()) if m1["stocks"] else 0)),
                 ("USD exposure", "{:.1f}%".format(m0["usd"]), "{:.1f}%".format(m1["usd"])),
                 ("IPS breaches", str(len(m0["breaches"][1])), str(len(m1["breaches"][1]))),
                 ("Turnover", "", "{:.0f}%".format(100 * self.turn))]
        for i, (a, b, c) in enumerate(rows):
            y = fr.y + 16 + i * 25
            text(s, a, fr.x + 16, y, 12, CYAN, shadow=False)
            text(s, b, fr.x + 330, y, 13, GREY, "right", False)
            text(s, c, fr.right - 16, y, 13, WHITE, "right", False)
        fr2 = frame(s, (510, 100, 490, 250), color=PINK, title="SCORECARD", title_color=PINK)
        for i, (lbl, pts, mx) in enumerate(self.rows):
            y = fr2.y + 18 + i * 44
            text(s, lbl, fr2.x + 16, y, 12, WHITE, shadow=False)
            bar(s, (fr2.x + 16, y + 18, 360, 10), pts / mx, GREEN if pts >= 0.7 * mx else (GOLD if pts > 0 else RED))
            text(s, "{:.0f}/{}".format(pts, mx), fr2.right - 16, y + 12, 13, WHITE, "right", False)
        fr3 = frame(s, (24, 366, 976, 256), color=DGREY, fill=BLACK, title="YOUR DIAGNOSIS ({}/{} RIGHT)".format(self.idok, len(RM_CHECKS)))
        for i, ((lbl, _), f, t) in enumerate(zip(RM_CHECKS, self.rm.flags, self.rm.truth)):
            y = fr3.y + 18 + i * 26
            ok = f == t
            text(s, "OK" if ok else "X", fr3.x + 16, y, 13, GREEN if ok else RED)
            text(s, lbl, fr3.x + 56, y, 13, WHITE, shadow=False)
            text(s, ("TRUE - a real problem" if t else "false - not a problem here") + ("" if ok else ("  (you missed it)" if t else "  (false alarm)")),
                 fr3.right - 16, y, 12, PINK if t else GREY, "right", False)
        text(s, "IPS breach -> investigate, formulate alternatives, execute (the Risk Committee's 3 steps). Fix what is broken, not everything.",
             fr3.x + 16, fr3.bottom - 26, 11, GREY, shadow=False)
        b1, b2 = (W // 2 - 250, 636, 230, 46), (W // 2 + 20, 636, 230, 46)
        button(s, b1, "TRY AGAIN", self.hot(b1), color=(170, 70, 230), size=14)
        button(s, b2, "BACK TO ARCADE", self.hot(b2), size=14)
        self.add_btn(b1, lambda: self.g.launch("rm"))
        self.add_btn(b2, self.g.to_hub)


# ====================================================================================================
#  HOLD OR FOLD BENCHMARKS (Portfolio Manager)  -  buy-and-hold and quarterly-rebalanced equal weight
# ====================================================================================================
def pm_passive(g):
    pf, scn = g.pf, g.scn
    rf = [scn.rf_q(t) for t in range(4)]

    def stats(path, trades=0, costs=0.0):
        rq = [path[q + 1] / path[q] - 1 for q in range(4)]
        sd = stdev(rq)
        peak, mdd = path[0], 0.0
        for v in path:
            peak = max(peak, v)
            mdd = min(mdd, v / peak - 1)
        return dict(ret=path[-1] / path[0] - 1, vol=sd * 2, sharpe=(sum(rq[q] - rf[q] for q in range(4)) / 4) / max(1e-9, sd) * 2,
                    mdd=mdd, trades=trades, costs=costs)
    w0 = dict(g.weights0)
    cash0 = max(0.0, 1 - sum(w0.values()))
    vals, c, bh = dict(w0), cash0, [1.0]
    for q in range(4):
        vals = {k: v * (1 + scn.by_code[k].rets[q]) for k, v in vals.items()}
        c *= 1 + rf[q]
        bh.append(sum(vals.values()) + c)
    inv = sum(w0.values())
    picks = list(w0.keys())
    ew, costs, v = [1.0], 0.0, 1.0
    for q in range(4):
        r = inv * sum(scn.by_code[k].rets[q] for k in picks) / len(picks) + (1 - inv) * rf[q]
        drift = [inv / len(picks) * (1 + scn.by_code[k].rets[q]) / (1 + r) for k in picks]
        cost = TCF["TXN_COST"] * sum(abs(d - inv / len(picks)) for d in drift) if q < 3 else 0.0
        v *= (1 + r) * (1 - cost)
        costs += cost
        ew.append(v)
    me = [x / pf.values[0] for x in pf.values]
    n_tr = sum(1 for d in g.decisions if d["action"] != "HOLD")
    return {"YOU": stats(me, n_tr, pf.fees / pf.values[0]), "BUY & HOLD": stats(bh), "EQUAL WT (REBAL.)": stats(ew, 3 * len(picks), costs)}


def pm_p_passive(self, s):
    P = self.passive
    fr = frame(s, (24, 100, 976, 300), color=BLUE, title="ACTIVE vs PASSIVE - SAME STARTING STOCKS")
    hdr = ["", "RETURN", "VOL", "SHARPE", "MAX DD", "TRADES", "COSTS"]
    xs = [fr.x + 20, fr.x + 400, fr.x + 500, fr.x + 600, fr.x + 700, fr.x + 800, fr.x + 920]
    for x, h in zip(xs, hdr):
        text(s, h, x, fr.y + 20, 12, CYAN, "right" if h else "left", False)
    for i, k in enumerate(["YOU", "BUY & HOLD", "EQUAL WT (REBAL.)"]):
        st = P[k]
        y = fr.y + 56 + i * 48
        col = PINK if k == "YOU" else WHITE
        text(s, k if k != "YOU" else "YOU (ACTIVE)", xs[0], y, 15, col)
        for x, v in zip(xs[1:], ["{:+.1f}%".format(100 * st["ret"]), "{:.1f}%".format(100 * st["vol"]), "{:.2f}".format(st["sharpe"]),
                                 "{:.1f}%".format(100 * st["mdd"]), str(st["trades"]), "{:.2f}%".format(100 * st["costs"])]):
            text(s, v, x, y, 15, col, "right", False)
    act = P["YOU"]["ret"] - P["BUY & HOLD"]["ret"]
    text(s, "Your quarterly decisions {} {:.1f} percentage points vs simply holding your starting portfolio.".format(
        "ADDED" if act >= 0 else "COST", abs(100 * act)), fr.x + 20, fr.y + 214, 15, GREEN if act >= 0 else RED)
    text(s, "Vol and Sharpe are annualised from 4 quarterly returns - illustrative only.", fr.x + 20, fr.bottom - 34, 11, GREY, shadow=False)
    fr2 = frame(s, (24, 416, 976, 206), color=DGREY, fill=BLACK, title="HOW TO JUDGE A SELL")
    text_wrap(s, "Selling after a decline is not automatically a mistake, and holding is not automatically discipline. Judge each decision "
                 "by whether the original thesis deteriorated, using only what was known that quarter - then look at costs: every trade "
                 "must earn back its fees. Buy-and-hold is the honest benchmark for active management; equal-weight rebalancing shows "
                 "what a mechanical rule would have done with the same stocks.", fr2.x + 16, fr2.y + 20, fr2.w - 32, 14, WHITE, line_h=20)


# ====================================================================================================
#  TIME MACHINE: name the economic environment before picking sectors (Lecture 2 sector clock)
# ====================================================================================================
TM_ENV_OPTS = ["Early recovery", "Mid-cycle expansion", "Late cycle / overheating", "Contraction / recession"]
TM_ENV = {"gfc": (2, "Growth had stalled (GDP -0.3%) while oil hit a record and inflation was rising - a classic late-cycle squeeze. "
                     "The recession came next, so defensives and gold were the late-cycle/contraction trades."),
          "covid": (2, "A record-long expansion: unemployment near lows, the TSX up 19% and the BoC on hold. Late cycle - nobody could "
                       "know a pandemic shock was coming, which is why diversification matters."),
          "hikes2022": (2, "Strong growth (GDP +5.4%), inflation at 4.7% and still-zero rates: the economy was overheating and the BoC had "
                           "signalled hikes. Late-cycle tilts favour energy and materials; long-duration tech suffers."),
          "oil2014": (1, "Steady growth, inflation near 2%, unemployment edging down and stable rates: mid-cycle expansion. Mid-cycle favours "
                         "tech and industrials; nobody yet knew oil was about to collapse.")}
TM_ENV.update({
    "euro2011": (1, "Growth positive but slowing, inflation near 3%, unemployment still elevated after the recession and the BoC on hold "
                    "at 1%: a mid-cycle expansion losing steam. A shock at this stage (here Europe's debt crisis) hurts cyclicals and "
                    "rewards quality, yield and defensives."),
    "oil2016": (0, "Canada had just had a mild commodity-led recession, the BoC had cut to 0.50%, the loonie was very weak and "
                   "unemployment had risen: the classic setup for an early recovery, when beaten-down cyclicals, materials and "
                   "financials lead."),
    "selloff2018": (2, "Unemployment at a 40-year low, inflation at target, the BoC and the Fed both raising rates and a long bull "
                       "market: late cycle. Late cycle punishes high-beta cyclicals when growth fears hit, as they did in the fourth "
                       "quarter."),
    "rates2023": (2, "Inflation near 7%, the fastest rate hikes in decades, short rates above long rates (an inverted curve) and slowing "
                     "growth: late cycle with recession risk. Defensives usually hold up, but long-duration growth can rally hard "
                     "once markets start to expect rate cuts."),
})


class TMEnvState(State):
    track, stage = TM_TRACK, "BRIEFING"

    def __init__(self, g):
        super().__init__(g)
        self.ans, self.why = TM_ENV.get(g.scn.raw["id"], (1, ""))
        self.chosen = None

    def choose(self, k):
        if self.chosen is None:
            self.chosen = k
            self.g.tm_env_ok = k == self.ans
            self.g.sfx.play("good" if k == self.ans else "bad")

    def next(self):
        if self.chosen is not None:
            self.g.goto(SectorState(self.g))

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN:
            if pygame.K_1 <= e.key <= pygame.K_4:
                self.choose(e.key - pygame.K_1)
            elif e.key == pygame.K_RETURN:
                self.next()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "TIME MACHINE")
        self.home_btn(s)
        text_outline(s, "STEP 1: NAME THE ECONOMIC ENVIRONMENT", W // 2 - 90, 64, 20, YELLOW, px=2)
        m = self.g.scn.macro[0]
        nrow = (len(MACRO_FIELDS) + 3) // 4
        fr = frame(s, (60, 100, W - 120, 22 + nrow * 46), color=BLUE, title="THE SNAPSHOT (date still hidden)")
        for i, (k, lbl, f, _) in enumerate(MACRO_FIELDS):
            x = fr.x + 20 + (i % 4) * 225
            y = fr.y + 16 + (i // 4) * 46
            text(s, lbl, x, y, 10, CYAN, shadow=False)
            text(s, f.format(m[k]) if k in m else "-", x, y + 15, 17, WHITE)
        qy = fr.bottom + 10
        text(s, "Where are we in the business cycle?", W // 2, qy, 16, PINK, "center")
        for k, opt in enumerate(TM_ENV_OPTS):
            r = pygame.Rect(160, qy + 28 + k * 50, W - 320, 44)
            col, fill = BLUE, PANEL
            if self.chosen is not None:
                if k == self.ans:
                    col, fill = GREEN, (20, 60, 40)
                elif k == self.chosen:
                    col, fill = RED, (70, 16, 30)
            elif r.collidepoint(self.mouse):
                col = PINK
            frame(s, r, color=col, fill=fill)
            text(s, str(k + 1), r.x + 22, r.y + 11, 20, PINK)
            text(s, opt, r.x + 60, r.y + 13, 17, WHITE)
            self.add_btn(r, lambda k=k: self.choose(k), sound=None)
        if self.chosen is not None:
            ok = self.chosen == self.ans
            fr2 = frame(s, (60, qy + 236, W - 120, 618 - qy - 236), color=GREEN if ok else RED, fill=BLACK, title="CORRECT" if ok else "NOT QUITE")
            text_wrap(s, self.why, fr2.x + 18, fr2.y + 20, fr2.w - 36, 13, WHITE, line_h=18)
            br = (W - 284, 636, 260, 46)
            button(s, br, "PICK SECTORS >", self.hot(br), size=15)
            self.add_btn(br, self.next)


# ====================================================================================================
#  ARCADE HUB - three categories: STOCK SELECTION | PORTFOLIO MANAGEMENT | RISK  (+ career corner)
# ====================================================================================================
GROUPS = [("STOCK SELECTION", "Find, value and vet individual companies", ["sd", "fl", "tl", "mx", "rf", "qz"], (255, 110, 190)),
          ("PORTFOLIO MANAGEMENT", "Allocate sectors, build and run the portfolio", ["tm", "pa", "pm"], (176, 120, 255)),
          ("RISK", "Measure, stress-test and fix portfolio risk", ["rd", "rm", "ip"], (100, 200, 235))]
CAREER_KEYS = ["cq", "iv"]


class HubState(State):
    def enter(self):
        self.g.sfx.play("page")
        self.order = [k for _, _, ks, _ in GROUPS for k in ks]
        self.hover = None

    def launch(self, key):
        self.g.sfx.play("coin")
        self.g.launch(key)

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN and pygame.K_1 <= e.key <= pygame.K_9 and e.key - pygame.K_1 < len(self.order):
            self.launch(self.order[e.key - pygame.K_1])
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.g.running = False

    def draw(self, s):
        self.begin_draw()
        self.g.sky.draw(s)
        by_key = {g_[3]: g_ for g_ in GAMES}
        text_outline(s, "TCF ANALYST ACADEMY", W // 2, 12, 34, YELLOW, px=3)
        r_ = text_outline(s, "Welcome, {}! Pick a game.".format(self.g.name), W // 2 + 30, 64, 18, WHITE, px=2)
        s.blit(sprite(self.g.avatar, 3), (r_.x - 72, 50 + int(math.sin(self.t * 4) * 3)))
        p = getattr(self.g, "participant", None)
        if p:
            text(s, "RESEARCH ID " + p["id"], W - 16, 70, 12, OUTLINE, "right", False)
        cw, gap, y0, ch = 312, 14, 100, 418
        self.hover = None
        n = 0
        for gi, (gname, tag, keys, col) in enumerate(GROUPS):
            x = 26 + gi * (cw + gap)
            r = pygame.Rect(x, y0, cw, ch)
            pygame.draw.rect(s, OUTLINE, r.move(0, 6), border_radius=14)
            pygame.draw.rect(s, CREAM, r, border_radius=14)
            pygame.draw.rect(s, OUTLINE, r, 4, border_radius=14)
            hdr = pygame.Rect(x + 4, y0 + 4, cw - 8, 62)
            pygame.draw.rect(s, col, hdr, border_radius=11)
            text(s, gname, hdr.centerx, hdr.y + 10, 18, WHITE, "center")
            text(s, tag, hdr.centerx, hdr.y + 38, 11, OUTLINE, "center", False)
            for j, k in enumerate(keys):
                n += 1
                title, skill, desc, _ = by_key[k]
                rr = pygame.Rect(x + 12, y0 + 78 + j * 56, cw - 24, 50)
                hov = rr.collidepoint(self.mouse)
                if hov:
                    self.hover = by_key[k]
                pygame.draw.rect(s, (232, 222, 248) if hov else (240, 234, 250), rr, border_radius=9)
                pygame.draw.rect(s, ORANGE if hov else col, rr, 2, border_radius=9)
                badge = pygame.Rect(rr.x + 8, rr.y + 9, 32, 32)
                pygame.draw.rect(s, col, badge, border_radius=8)
                text(s, str(n), badge.centerx, badge.y + 6, 16, WHITE, "center")
                text(s, fit(title, 13, cw - 100), rr.x + 50, rr.y + 7, 13, (120, 40, 170), shadow=False)
                text(s, fit(skill.replace("Skill: ", ""), 11, cw - 120), rr.x + 50, rr.y + 28, 11, (110, 50, 150), shadow=False)
                best = self.g.best.get(k)
                if best is not None:
                    text(s, "{:.0f}".format(best), rr.right - 10, rr.y + 16, 14, (110, 50, 150), "right", False)
                self.add_btn(rr, lambda k=k: self.launch(k), sound=None)
        sr = pygame.Rect(26, 530, 640, 88)
        pygame.draw.rect(s, CREAM, sr, border_radius=12)
        pygame.draw.rect(s, OUTLINE, sr, 3, border_radius=12)
        if self.hover:
            text(s, self.hover[0], sr.x + 14, sr.y + 10, 14, (120, 40, 170), shadow=False)
            text_wrap(s, self.hover[2], sr.x + 14, sr.y + 32, sr.w - 28, 13, OUTLINE, line_h=17, max_lines=3)
        else:
            text_wrap(s, "Hover a game to see what it trains. Numbers 1-9 are keyboard shortcuts; best scores show on the right. "
                         + SLOGANS[int(self.t / 5) % len(SLOGANS)], sr.x + 14, sr.y + 12, sr.w - 28, 13, OUTLINE, line_h=18, max_lines=3)
        cr = pygame.Rect(680, 530, 318, 88)
        pygame.draw.rect(s, CREAM, cr, border_radius=12)
        pygame.draw.rect(s, OUTLINE, cr, 3, border_radius=12)
        text(s, "CAREER CORNER", cr.x + 14, cr.y + 8, 13, (110, 50, 150), shadow=False)
        for j, k in enumerate(CAREER_KEYS):
            br = (cr.x + 12 + j * 150, cr.y + 34, 142, 42)
            button(s, br, by_key[k][0], self.hot(br), color=(170, 70, 230), size=11)
            self.add_btn(br, lambda k=k: self.launch(k), sound=None)
        b1 = (26, H - 60, 190, 44)
        button(s, b1, "CHANGE ANALYST", self.hot(b1), color=BLUE, size=13)
        self.add_btn(b1, lambda: self.g.goto(AvatarState(self.g)))
        b3 = (226, H - 60, 160, 44)
        button(s, b3, "MY REPORT", self.hot(b3), color=(170, 70, 230), size=13)
        self.add_btn(b3, lambda: self.g.goto(ProfileState(self.g)))
        b5 = (396, H - 60, 200, 44)
        button(s, b5, "THE TCF IPS", self.hot(b5), color=(150, 60, 200), size=13)
        self.add_btn(b5, lambda: self.g.goto(IPSRefState(self.g)))
        b2 = (W - 146, H - 60, 120, 44)
        button(s, b2, "EXIT" if WEB else "QUIT", self.hot(b2), color=RED, size=13)
        self.add_btn(b2, lambda: setattr(self.g, "running", False))




# ====================================================================================================
#  TCF INVESTMENT POLICY STATEMENT (approved March 2026) - reference screen + IPS CHALLENGE game
# ====================================================================================================
IPS_SECTORS = [("Financials", 25.2, 15.2, 35.2), ("Info. Tech.", 14.6, 4.6, 24.6), ("Industrials", 10.0, 0.0, 20.0),
               ("Cons. Discretionary", 5.2, 0.0, 15.2), ("Materials", 16.2, 6.2, 26.2), ("Communications", 4.5, 0.0, 14.5),
               ("Health Care", 3.2, 0.0, 13.2), ("Cons. Staples", 3.9, 0.0, 13.9), ("Energy", 12.5, 0.0, 0.0),
               ("Utilities", 3.2, 0.0, 13.2), ("Real Estate", 1.6, 0.0, 11.6)]
IPS_ETFS = ["XLK", "XLF", "XLV", "XLE", "XLY", "XLI", "XLU", "XLC", "XLP", "XLRE", "XLB", "SPY",
            "XIT", "XFN", "XEG", "ZIN", "XUT", "XST", "XRE", "XMA", "XIU", "XIC"]
IPS_PAGES = [
    ("MANDATE & EXCLUSIONS", [
        "Purpose: hands-on learning; maximise returns for the client without taking undue risk of loss, inside the IPS limits.",
        "GHH mission: invest in companies that make Canada Greener, Healthier and Happier.",
        "Fossil fuels are prohibited (uOttawa divestment): GICS 101010 Energy Equipment & Services, 101020 Oil, Gas & Consumable "
        "Fuels, 551020 Gas Utilities.",
        "Also excluded: companies violating UN Global Compact principles in gambling, alcohol, tobacco/cannabis, weaponry or adult entertainment.",
        "GHH checklist: score each pillar 1-5; overall = average. ELIGIBLE: at least one pillar >= 4, no pillar < 2.5, overall >= 3. "
        "WATCHLIST: not eligible, no pillar < 2, overall >= 2.5. EXCLUDED: any pillar < 2 or overall < 2.5.",
        "At purchase, at least 70% of Canadian stocks and 50% of US stocks must be GHH Eligible; non-compliant holdings (excl. ETFs) "
        "need a strong financial justification. Review GHH at least annually."]),
    ("BENCHMARK, GEOGRAPHY, CASH & SECTORS", [
        "Benchmark: 70% S&P/TSX Composite Total Return + 30% S&P 500 Total Return, reported in CAD by a third party.",
        "Geography: 70% CAD / 30% USD (stocks + cash) with a 5% band - CAD 65-75%, USD 25-35%. Fix any deviation within two weeks.",
        "Cash: minimum 1%, maximum 10%. Fix any deviation within two weeks.",
        "Sector bands: benchmark weight +/- 10pp (floor 0%), Energy 0%. At least 7 sectors. Review sector weights at least monthly."]),
    ("HOLDINGS, ASSETS & RESTRICTIONS", [
        "Hold 15-40 securities (excluding ETFs). Target weights 1%-6% by conviction.",
        "No single security (excl. ETFs) above 6% of the fund at the time of purchase, nor above 8% at any time - pare back to 8%.",
        "Out-of-benchmark stocks: GHH Eligible, high conviction, at most 20% of common stock holdings (excl. ETFs).",
        "Minimum market cap at purchase: $100M CAD (Canada), US$500M (US). Listings: NYSE, NASDAQ, TSX or TSX Venture only.",
        "ETFs: only those on the Master List (" + ", ".join(IPS_ETFS) + "). No leveraged, international or bond ETFs.",
        "No fixed income. No derivatives (options, futures - not even through ETFs). No margin. Long positions only. Buy-and-hold focus."]),
    ("RISK, PERFORMANCE & PROCESS", [
        "Objective: beat the benchmark over rolling 5-year periods (gross of fees, net of commissions).",
        "Risk limits (monthly, 60 months): beta <= 1.2x the market; standard deviation < 20%; downside capture < 100; "
        "turnover < 30% over 12 months (ETF trades excluded); WACI carbon intensity below the benchmark.",
        "Report attribution (sector, security), information ratio, Sharpe ratio and alpha - each with a long-term floor of 0.",
        "Any breach: Risk Committee (1) investigates the cause and effect, (2) formulates alternatives, (3) executes - or seeks an exception.",
        "A holding down 20% from purchase (or last revaluation) must be formally re-evaluated and presented to the team.",
        "BUY needs ALL of: two strong theses, reasonable valuation, IPS-eligible, fits sector/country limits, margin of safety >= 15% "
        "(in benchmark) or >= 20% (outside). Approval needs a 75% 'yes' vote of PMs, PMLs and Heads of ESG & Risk.",
        "SELL needs ANY of: thesis changed, IPS violation, invalid assumptions, better opportunity, portfolio needs, target reached."]),
]


class IPSRefState(State):
    def __init__(self, g, back=None):
        super().__init__(g)
        self.page = 0
        self.back = back

    def turn(self, d):
        self.page = (self.page + d) % len(IPS_PAGES)
        self.g.sfx.play("page")

    def leave(self):
        if self.back is not None:
            self.g.goto(self.back)
        else:
            self.g.to_hub()

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_RIGHT, pygame.K_RETURN):
                self.turn(1)
            elif e.key == pygame.K_LEFT:
                self.turn(-1)
            elif e.key == pygame.K_ESCAPE:
                self.leave()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "TCF INVESTMENT POLICY STATEMENT")
        title, items = IPS_PAGES[self.page]
        text_outline(s, "THE IPS ({}/{}): {}".format(self.page + 1, len(IPS_PAGES), title), W // 2, 62, 22, YELLOW, px=2)
        text(s, "Telfer Capital Fund IPS - approved March 2026. Summary for training; the signed IPS governs.", W // 2, 96, 12, PINK, "center", False)
        if self.page == 1:
            fr = frame(s, (24, 120, 560, 500), color=BLUE)
            y = fr.y + 16
            for it in items:
                pellet(s, fr.x + 18, y + 9, 4, PINK)
                y = text_wrap(s, it, fr.x + 32, y, fr.w - 48, 14, WHITE, line_h=19) + 12
            fr2 = frame(s, (600, 120, 400, 500), color=PINK, title="SECTOR BANDS (27-FEB-2026)", title_color=PINK)
            for k, (lbl, x) in enumerate([("SECTOR", 16), ("BENCH", 220), ("MIN", 290), ("MAX", 360)]):
                text(s, lbl, fr2.x + x, fr2.y + 16, 11, CYAN, "left" if k == 0 else "right", False)
            for i, (sec, b, lo, hi) in enumerate(IPS_SECTORS):
                y = fr2.y + 40 + i * 38
                col = RED if sec == "Energy" else WHITE
                text(s, sec, fr2.x + 16, y, 14, col, shadow=False)
                for x, v in [(220, b), (290, lo), (360, hi)]:
                    text(s, "{:.1f}".format(v), fr2.x + x, y, 14, col, "right", False)
        else:
            fr = frame(s, (24, 120, 976, 500), color=BLUE)
            y = fr.y + 18
            for it in items:
                pellet(s, fr.x + 18, y + 9, 4, PINK)
                y = text_wrap(s, it, fr.x + 32, y, fr.w - 52, 15, WHITE, line_h=21) + 14
        for i in range(len(IPS_PAGES)):
            pellet(s, W // 2 - 36 + i * 24, H - 24, 6 if i == self.page else 4, PINK if i == self.page else DGREY)
        b1, b2, b3 = (24, H - 58, 130, 44), (W - 154, H - 58, 130, 44), (180, H - 58, 200, 44)
        button(s, b1, "< BACK", self.hot(b1), color=BLUE, size=14)
        button(s, b2, "NEXT >", self.hot(b2), size=14)
        button(s, b3, "DONE", self.hot(b3), color=(150, 60, 200), size=14)
        self.add_btn(b1, lambda: self.turn(-1), sound=None)
        self.add_btn(b2, lambda: self.turn(1), sound=None)
        self.add_btn(b3, self.leave)


# ---------------------------------------------------------------- IPS CHALLENGE (quick-fire compliance cases)
IP_TRACK = ["BRIEF", "ROUNDS", "SCORE"]
IP_TIME = 40.0
IP_ROUNDS = 12
IP_FIXED = [
    ("EXCLUSIONS", "An analyst pitches Cenovus Energy, an integrated oil & gas producer, as GHH 'improving'. Can TCF buy it?",
     "No - fossil-fuel companies are excluded", ["Yes, if its GHH score is Eligible", "Yes, up to the 6% purchase limit", "Only through the XEG ETF"],
     "GICS 101020 Oil, Gas & Consumable Fuels is on the prohibited list (uOttawa divestment, Term Sheet). GHH scores can't override it."),
    ("EXCLUSIONS", "AltaGas is classified as a Gas Utility (GICS 551020). Can TCF hold it in the Utilities sleeve?",
     "No - Gas Utilities are an excluded GICS industry", ["Yes - utilities are defensive", "Yes, within the Utilities band", "Only if Watchlist-rated"],
     "The IPS excludes 101010, 101020 and 551020 (Gas Utilities). Electric utilities such as Fortis or Hydro One are fine."),
    ("ASSET RESTRICTIONS", "Earnings season looks risky. A PM proposes buying put options on XIT to hedge. Allowed?",
     "No - the IPS prohibits derivatives", ["Yes, up to 5% of the fund", "Yes, if the Risk Committee agrees", "Yes, but only on US ETFs"],
     "Asset Restrictions: no derivatives such as options and futures - not even exposure through ETFs."),
    ("ASSET RESTRICTIONS", "A PM wants to buy on margin to add exposure before an expected rally. Allowed?",
     "No - margin purchases are not permitted", ["Yes, up to 10% of the fund", "Yes, if repaid within two weeks", "Yes, for ETFs only"],
     "Margin: purchases on margin are not permitted; only long positions are allowed."),
    ("ASSET RESTRICTIONS", "An analyst thinks a REIT is overvalued and wants to short it. Allowed?",
     "No - only long positions are permitted", ["Yes, up to 6% of the fund", "Yes, if it is out of benchmark", "Yes, with a 75% vote"],
     "The IPS permits long positions only - no short selling."),
    ("ETFS", "A PM proposes a 2x leveraged Nasdaq-100 ETF for the tech sleeve. Allowed?",
     "No - only ETFs on the Master List, and no leverage", ["Yes - ETFs are exempt from limits", "Yes, below the 6% limit", "Yes, if the vote passes"],
     "Only Master List ETFs (e.g. XLK, XIT, SPY, XIC) may be bought, and ETFs must not hold significant leverage."),
    ("LISTINGS", "A promising Canadian company is listed only on the London Stock Exchange. Can TCF buy it?",
     "No - listings must be NYSE, NASDAQ, TSX or TSX Venture", ["Yes - it is a Canadian company", "Yes, if under US$500M", "Yes, as out-of-benchmark"],
     "Permitted asset classes: stocks must be listed on the NYSE, NASDAQ, TSX or TSX Venture."),
    ("MARKET CAP", "A TSX Venture miner has a $70M CAD market cap and a strong thesis. Can TCF buy it?",
     "No - Canadian stocks need $100M CAD at purchase", ["Yes - Venture stocks have no minimum", "Yes, if GHH Eligible", "No - Venture stocks are banned"],
     "Minimum market cap at the time of purchase: $100M CAD for Canadian stocks, US$500M for US stocks. TSX Venture listings are allowed."),
    ("MARKET CAP", "A NASDAQ-listed health company has a US$400M market cap. Can TCF buy it?",
     "No - US stocks need US$500M at purchase", ["Yes - it is above $100M", "Yes, if out-of-benchmark", "Yes, NASDAQ has no minimum"],
     "US stocks must have at least US$500M market cap at purchase ($100M CAD applies to Canadian stocks)."),
    ("BENCHMARK", "What is TCF's benchmark?", "70% S&P/TSX Composite TR + 30% S&P 500 TR",
     ["50% TSX Composite + 50% S&P 500", "60% TSX 60 + 40% bonds", "100% S&P/TSX 60"],
     "Total-return indices, reported in CAD by a third party. It anchors tracking error and attribution."),
    ("PERFORMANCE", "What is the fund's performance objective?", "Beat the benchmark over rolling 5-year periods",
     ["Beat the TSX every calendar year", "Earn 8% a year in absolute terms", "Beat the benchmark every quarter"],
     "Gross of fees, net of commissions, over rolling 5-year periods - learning comes first, excess return is the secondary goal."),
    ("RISK LIMITS", "What does the IPS say about portfolio beta?", "It must not exceed 1.2x the market's beta",
     ["It must stay between 0.9 and 1.1", "It must stay below 1.0", "There is no beta limit"],
     "Beta is calculated monthly over a rolling 60 months and should not exceed 1.2 times the market beta."),
    ("RISK LIMITS", "What is the turnover threshold?", "Below 30% over 12 months (ETF trades excluded)",
     ["Below 10% a year", "Below 50% including ETFs", "No more than 4 trades a quarter"],
     "Turnover = lesser of purchases or sales / average monthly net assets; large inflow rebalancing and ETF trades are excluded."),
    ("RISK LIMITS", "Standard deviation (monthly, 60 months) reaches 21%. What happens?", "Discuss it - the IPS ceiling is 20%",
     ["Nothing - the ceiling is 25%", "Sell the most volatile stock automatically", "Nothing - only beta is monitored"],
     "Standard deviation should remain below 20%; when breached, discussions should be held (and the Risk Committee steps follow)."),
    ("RISK LIMITS", "Downside capture comes in at 112. What does the IPS expect?", "A discussion - it should stay below 100",
     ["Nothing - only upside capture matters", "Sell all ETFs", "Nothing until it reaches 150"],
     "Downside capture should remain below 100 (measured monthly over 60 months); breaching it triggers a discussion."),
    ("DEPRECIATION", "A holding is now 20% below its purchase price. What must happen?",
     "The sector team formally re-evaluates it and presents to the team", ["Sell it immediately - a stop-loss", "Nothing until it is down 30%", "Buy more to average down"],
     "Each 20% loss vs purchase price (or last revaluation) triggers a formal re-evaluation, an explanation and a recommendation."),
    ("SELL CRITERIA", "Which of these is NOT a valid reason to sell under the IPS?", "The stock fell 10% this month",
     ["The original investment thesis changed", "Holding it now violates the IPS", "Target price reached, no further upside"],
     "Sells need a reason: thesis change, IPS violation, invalid assumptions, better opportunity, portfolio needs or target reached - not a price move alone."),
    ("BUY CRITERIA", "A buy recommendation needs ALL of these EXCEPT:", "A GHH score of 5 in every pillar",
     ["At least two strong investment theses", "A reasonable or justifiable valuation", "A fit within sector and country limits"],
     "Buy criteria: two strong theses, reasonable valuation, IPS-eligible, fits the portfolio, margin of safety 15% (benchmark) / 20% (outside)."),
    ("HOLDINGS", "How many securities (excluding ETFs) should TCF typically hold?", "Between 15 and 40",
     ["Between 5 and 10", "At least 50", "Exactly 30"], "Holdings limits: no more than 40 and no less than 15 securities, excluding ETFs."),
    ("OUT OF BENCHMARK", "What is the cap on out-of-benchmark stocks?", "20% of common stock holdings (excl. ETFs)",
     ["10% of total assets", "35% - the USD band", "No cap if GHH Eligible"],
     "Out-of-benchmark securities must be GHH Eligible, high conviction, and at most 20% of common stock holdings."),
    ("CARBON", "What is the IPS goal for carbon intensity?", "Portfolio WACI below the benchmark's",
     ["Net zero by 2030", "No holdings with Scope 3 emissions", "WACI under 100 tCO2e per $M"],
     "Weighted Average Carbon Intensity (Scope 1+2, tCO2e/$M revenue) should be lower than the benchmark's."),
    ("RISK COMMITTEE", "An IPS threshold is breached. What are the Risk Committee's three steps?",
     "Investigate, formulate alternatives, then execute (or seek an exception)", ["Sell, report, wait a quarter", "Vote, sell, document", "Ignore it if within two weeks"],
     "Every breach is recorded: (1) investigate cause and effect, (2) formulate strategies, (3) execute trades or propose an approved exception."),
    ("GHH", "At purchase, what share of Canadian stocks must be GHH Eligible?", "At least 70% (50% for US stocks)",
     ["100% of all stocks", "At least 50% (70% for US)", "No minimum - GHH is guidance"],
     "At least 70% of Canadian and 50% of US stocks must be Eligible at purchase; exceptions need strong financial justification."),
    ("ASSET CLASSES", "Can TCF buy a 5-year Government of Canada bond to park cash?", "No - TCF does not invest in fixed income",
     ["Yes, up to the 10% cash limit", "Yes, through a bond ETF", "Yes, if the vote passes"],
     "At the current time the TCF does not invest in fixed income, and ETFs may not hold significant fixed income either."),
]


def ip_generated(rng):
    kind = rng.choice(["geo", "cash", "buy", "drift", "sector", "ghh", "ghh", "mos", "vote"])
    if kind == "geo":
        cad = rng.choice([61.5, 63.0, 66.0, 68.5, 72.0, 74.5, 76.5, 78.0])
        ok = 65 <= cad <= 75
        c = "Nothing - it is inside the 65-75% band" if ok else "Bring it back inside 65-75% within two weeks"
        w = ["Bring it back inside the band by year-end", "Nothing - the 70/30 split is only a target", "Sell every US stock immediately"]
        if ok:
            w[1] = "Rebalance to exactly 70% today"
        return ("GEOGRAPHY", "CAD exposure (stocks + cash) is {:.1f}%, USD {:.1f}%. What does the IPS require?".format(cad, 100 - cad), c, w,
                "Target 70% CAD / 30% USD with a 5% band: CAD 65-75%, USD 25-35%. Deviations must be corrected within two weeks of discovery.")
    if kind == "cash":
        cash = rng.choice([0.4, 0.8, 1.5, 4.0, 8.5, 9.8, 11.5, 13.0])
        ok = 1 <= cash <= 10
        c = "Nothing - cash is inside the 1-10% band" if ok else "Correct it within two weeks of discovery"
        w = ["Correct it at the next annual review", "Nothing - cash has no limits", "Raise cash to exactly 5%"]
        return ("CASH", "After a sale, cash is {:.1f}% of the fund. What does the IPS require?".format(cash), c, w,
                "Cash must stay between 1% and 10%; any deviation is corrected within two weeks.")
    if kind == "buy":
        cur = rng.choice([0.0, 0.0, 2.0, 3.5, 4.5])
        size = rng.choice([2.0, 3.0, 4.0, 5.0])
        tot = cur + size
        room = 6.0 - cur
        if tot <= 6.0:
            c, w = "Approve - it stays within the 6% purchase limit", ["Reject - above the 8% limit", "Approve only 1%", "Reject - new names need 15 holdings first"]
        elif room >= 0.5:
            c = "Approve, but cap the buy at {:.1f}%".format(room)
            w = ["Approve as pitched - the limit is 8%", "Reject outright", "Approve - limits apply only to ETFs"]
        else:
            c, w = "Reject - already at the 6% purchase limit", ["Approve - the limit is 8%", "Approve half the size", "Approve - it's a winner"]
        return ("POSITION LIMITS", "The fund holds {:.1f}% in a stock (not an ETF). The team wants to buy {:.1f}% more. Decision?".format(cur, size), c, w,
                "No security may exceed 6% of the fund at the time of purchase (8% at any time). Here it would reach {:.1f}%.".format(tot))
    if kind == "drift":
        wt = rng.choice([6.8, 7.4, 8.6, 9.3])
        if wt <= 8:
            c, w = "No action needed - 6% applies only at purchase", ["Trim it to 6% now", "Sell the whole position", "Trim it to 8% within two weeks"]
        else:
            c, w = "Pare it back to 8% within a reasonable time", ["Nothing - it grew, it wasn't bought", "Trim it to 6%", "Sell the whole position"]
        return ("POSITION LIMITS", "A stock the fund bought at 5% has risen to {:.1f}% of the fund. What does the IPS require?".format(wt), c, w,
                "6% caps a position when it is bought; 8% caps it at any time. Above 8% it must be pared back to 8%.")
    if kind == "sector":
        name, b, lo, hi = rng.choice([x for x in IPS_SECTORS if x[0] != "Energy"])
        cur = round(rng.uniform(max(lo, b - 6), min(hi, b + 6)), 1)
        chg = rng.choice([-8.0, -5.0, -3.0, 3.0, 5.0, 8.0])
        new = cur + chg
        if new > hi:
            c = "Not allowed - {} would exceed its {:.1f}% maximum".format(name, hi)
        elif new < lo:
            c = "Not allowed - {} would fall below its {:.1f}% minimum".format(name, lo)
        else:
            c = "Allowed - it stays inside {:.1f}-{:.1f}%".format(lo, hi)
        pool = ["Allowed - it stays inside {:.1f}-{:.1f}%".format(lo, hi), "Not allowed - {} would exceed its {:.1f}% maximum".format(name, hi),
                "Not allowed - {} would fall below its {:.1f}% minimum".format(name, lo), "Allowed - sector bands are only guidance"]
        w = [x for x in pool if x != c][:3]
        return ("SECTOR BANDS", "{} is {:.1f}% of the fund (benchmark {:.1f}%). A rebalance would {} it by {:.0f}pp to {:.1f}%. Allowed?".format(
            name, cur, b, "raise" if chg > 0 else "cut", abs(chg), new), c, w,
            "Sector bands: benchmark weight +/- 10pp with a 0% floor; for {} that is {:.1f}-{:.1f}%. Outside the band, rebalancing is triggered.".format(name, lo, hi))
    if kind == "ghh":
        while True:
            p = [rng.choice([1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0]) for _ in range(3)]
            ov = sum(p) / 3
            if max(p) >= 4 and min(p) >= 2.5 and ov >= 3:
                c = "ELIGIBLE"
            elif min(p) >= 2 and ov >= 2.5:
                c = "WATCHLIST"
            else:
                c = "EXCLUDED"
            if rng.random() < 0.7 or c != "EXCLUDED":
                break
        w = [x for x in ["ELIGIBLE", "WATCHLIST", "EXCLUDED"] if x != c] + ["ELIGIBLE - the overall score is all that matters"]
        return ("GHH SCORE", "GHH pillar scores: Greener {:.1f}, Healthier {:.1f}, Happier {:.1f} (overall {:.2f}). Recommendation?".format(p[0], p[1], p[2], ov),
                c, w, "Eligible: one pillar >= 4, none < 2.5, overall >= 3. Watchlist: not eligible, none < 2, overall >= 2.5. "
                      "Excluded: any pillar < 2 or overall < 2.5. Here: max {:.1f}, min {:.1f}, overall {:.2f}.".format(max(p), min(p), ov))
    if kind == "mos":
        inb = rng.random() < 0.5
        iv = rng.choice([40.0, 50.0, 60.0, 80.0, 100.0])
        mos = rng.choice([0.10, 0.12, 0.17, 0.18, 0.22, 0.25])
        price = round(iv * (1 - mos), 2)
        need = 0.15 if inb else 0.20
        ok = mos >= need
        c = ("Yes - margin of safety {:.0f}% meets the {:.0f}% minimum" if ok else "No - margin of safety {:.0f}% is below the {:.0f}% minimum").format(100 * mos, 100 * need)
        w = [("No - margin of safety {:.0f}% is below the {:.0f}% minimum" if ok else "Yes - margin of safety {:.0f}% meets the {:.0f}% minimum").format(100 * mos, 100 * need),
             "Yes - any upside above 10% qualifies", "No - the minimum is 30% for every stock"]
        return ("BUY CRITERIA", "A stock {} the benchmark trades at ${:.2f}; the team's intrinsic value is ${:.2f}. Does it meet the margin-of-safety rule?".format(
            "inside" if inb else "outside", price, iv), c, w,
            "Margin of safety = (intrinsic value - price) / intrinsic value = {:.0f}%. Minimum: 15% for benchmark stocks, 20% outside the benchmark.".format(100 * mos))
    n = rng.choice([12, 14, 16, 18, 20])
    k = rng.choice([math.ceil(0.75 * n) - 1, math.ceil(0.75 * n), math.ceil(0.75 * n) + 1])
    ok = k / n >= 0.75
    c = ("Passes - {}/{} = {:.0f}% meets 75%" if ok else "Fails - {}/{} = {:.0f}% is below 75%").format(k, n, 100 * k / n)
    w = [("Fails - {}/{} = {:.0f}% is below 75%" if ok else "Passes - {}/{} = {:.0f}% meets 75%").format(k, n, 100 * k / n),
         "Passes - a simple majority is enough", "Fails - approval must be unanimous"]
    return ("APPROVAL VOTE", "{} PMs, PMLs and Heads of ESG & Risk can vote. {} vote yes. Is the trade approved?".format(n, k), c, w,
            "Step 1 requires a minimum 75% 'yes' vote of the total number of PMs, PMLs and Heads of ESG and Risk (1 person = 1 vote).")


def ip_complex(rng):
    """Multi-step IPS cases: several limits at once, or a calculation before the decision."""
    kind = rng.choice(["multi", "multi", "obm", "turnover", "ghh", "geofix", "maxprice", "dollars"])
    if kind == "multi":
        secs = [x for x in IPS_SECTORS if x[0] != "Energy"]
        while True:
            name, b, lo, hi = rng.choice(secs)
            cur = rng.choice([0.0, 1.5, 3.0, 4.0, 4.5, 5.0])
            buy = rng.choice([1.5, 2.0, 2.5, 3.0])
            us = rng.random() < 0.6
            sw = round(rng.uniform(max(lo, hi - 6), hi - 0.5), 1)
            usd = rng.choice([27.0, 30.0, 32.5, 33.5, 34.0])
            cash = rng.choice([1.8, 2.5, 3.5, 5.0])
            fails = []
            if cur + buy > 6.0 + 1e-9:
                fails.append("No - the position would be {:.1f}%, above the 6% purchase limit".format(cur + buy))
            if sw + buy > hi + 1e-9:
                fails.append("No - {} would reach {:.1f}%, above its {:.1f}% maximum".format(name, sw + buy, hi))
            if us and usd + buy > 35 + 1e-9:
                fails.append("No - USD exposure would reach {:.1f}%, above 35%".format(usd + buy))
            if cash - buy < 1 - 1e-9:
                fails.append("No - cash would fall to {:.1f}%, below the 1% minimum".format(cash - buy))
            if len(fails) <= 1:
                break
        ok = "Yes - every limit still holds"
        pool = ["No - the position would be {:.1f}%, above the 6% purchase limit".format(cur + buy) if cur + buy > 6 else
                "No - the position would break the 8% limit",
                "No - {} would reach {:.1f}%, above its {:.1f}% maximum".format(name, sw + buy, hi),
                "No - USD exposure would reach {:.1f}%, above 35%".format(usd + buy) if us else "No - USD exposure would fall below 25%",
                "No - cash would fall to {:.1f}%, below the 1% minimum".format(cash - buy), ok]
        correct = fails[0] if fails else ok
        wrong = [o for o in pool if o != correct]
        rng.shuffle(wrong)
        q = ("Proposed trade: buy {:.1f}% of the fund in a {} {} stock, paid from cash. Today: the stock is {:.1f}% of the fund, {} is "
             "{:.1f}% (band {:.1f}-{:.1f}%), USD exposure {:.1f}%, cash {:.1f}%. Can it go through?").format(
            buy, "US-listed" if us else "Canadian", name, cur, name, sw, lo, hi, usd, cash)
        return ("MULTI-LIMIT TRADE", q, correct, wrong[:3],
                "Check every limit after the trade: position <= 6% at purchase, sector band, USD 25-35%, cash >= 1%. "
                "Position {:.1f}%, {} {:.1f}%, USD {:.1f}%, cash {:.1f}%.".format(cur + buy, name, sw + buy, usd + (buy if us else 0), cash - buy))
    if kind == "obm":
        stocks = rng.choice([700, 800, 900])
        etf = rng.choice([150, 200, 250])
        obm = rng.choice([110, 130, 150, 160])
        add = rng.choice([20, 30, 40, 50])
        share = (obm + add) / (stocks + add)
        wrong_share = (obm + add) / (stocks + etf + add)
        c = ("Allowed - out-of-benchmark becomes {:.1f}% of stocks (limit 20%)" if share <= 0.20 + 1e-9 else
             "Not allowed - out-of-benchmark becomes {:.1f}% of stocks (limit 20%)").format(100 * share)
        w = [("Not allowed - out-of-benchmark becomes {:.1f}% of stocks (limit 20%)" if share <= 0.20 else
              "Allowed - out-of-benchmark becomes {:.1f}% of stocks (limit 20%)").format(100 * share),
             "Allowed - out-of-benchmark is {:.1f}% of total assets".format(100 * wrong_share),
             "Allowed - the limit only applies to US stocks"]
        return ("OUT OF BENCHMARK", "The fund holds ${}K of common stocks (excl. ETFs) plus ${}K of ETFs. ${}K of the stocks are outside "
                "the benchmark. An analyst proposes buying ${}K of another out-of-benchmark stock with cash. Allowed?".format(stocks, etf, obm, add),
                c, w, "Out-of-benchmark stocks may be at most 20% of COMMON STOCK holdings, excluding ETFs: ({} + {}) / ({} + {}) = {:.1f}%. "
                      "They must also be GHH Eligible and high conviction.".format(obm, add, stocks, add, 100 * share))
    if kind == "turnover":
        A = rng.choice([900, 1000, 1100])
        P, S = rng.choice([420, 380, 460]), rng.choice([360, 400, 340])
        Pe, Se = rng.choice([90, 120, 150]), rng.choice([60, 80, 100])
        t = min(P - Pe, S - Se) / A
        tw = min(P, S) / A
        lab = lambda x: "{:.1f}% - {} the 30% threshold".format(100 * x, "within" if x < 0.30 else "above")
        c = lab(t)
        w = []
        for x in [tw, max(P - Pe, S - Se) / A, (P + S - Pe - Se) / A, max(P, S) / A, (P + S) / (2 * A), t * 1.5]:
            if lab(x) != c and lab(x) not in w:
                w.append(lab(x))
        return ("TURNOVER", "Over 12 months: purchases ${}K (of which ETFs ${}K), sales ${}K (of which ETFs ${}K), average monthly net "
                "assets ${}K. What is the IPS turnover?".format(P, Pe, S, Se, A), c, w,
                "Turnover = the LESSER of purchases or sales, excluding ETF trades, / average monthly net assets = min({}, {}) / {} = {:.1f}%.".format(
                    P - Pe, S - Se, A, 100 * t))
    if kind == "ghh":
        n = rng.choice([10, 12, 14])
        e = rng.choice([n - 2, n - 3, n - 4])
        share = e / (n + 1)
        c = ("Allowed - {:.0f}% of Canadian stocks remain Eligible (min 70%)" if share >= 0.70 - 1e-9 else
             "Only with a strong financial justification - Eligible share falls to {:.0f}%").format(100 * share)
        w = [("Only with a strong financial justification - Eligible share falls to {:.0f}%" if share >= 0.70 else
              "Allowed - {:.0f}% of Canadian stocks remain Eligible (min 70%)").format(100 * share),
             "Allowed - Watchlist stocks count as Eligible", "Not allowed - Watchlist stocks are excluded"]
        return ("GHH SHARE", "The fund holds {} Canadian stocks, {} of them GHH Eligible. The team wants to buy a Canadian stock rated "
                "WATCHLIST. What does the IPS say?".format(n, e), c, w,
                "At purchase, at least 70% of Canadian stocks must be GHH Eligible (50% for US). After the buy: {} / {} = {:.0f}%. Below 70%, "
                "the non-compliant purchase needs a strong financial justification.".format(e, n + 1, 100 * share))
    if kind == "geofix":
        V = rng.choice([1.0, 1.2, 1.5])
        usd = rng.choice([36.0, 37.5, 38.0, 22.5, 23.0, 24.0])
        hi = usd > 35
        need = (usd - 35 if hi else 25 - usd) / 100 * V * 1e6
        to30 = abs(usd - 30) / 100 * V * 1e6
        d = "from USD into CAD" if hi else "from CAD into USD"
        c = "Move at least ${:,.0f} {} within two weeks".format(need, d)
        w = ["Move ${:,.0f} {} within two weeks".format(to30, d), "Move at least ${:,.0f} {} by year-end".format(need, d),
             "Move at least ${:,.0f} {} within two weeks".format(need * usd / 100, d)]
        return ("GEOGRAPHY", "After a currency move, USD exposure is {:.1f}% of a ${:.1f}M fund. What is the minimum fix the IPS requires?".format(usd, V),
                c, w, "The band is 25-35% USD. Bringing exposure back to the edge of the band needs {:.1f}% x ${:.1f}M = ${:,.0f}, "
                      "within two weeks of discovery. Going all the way to 30% is allowed but not required.".format(abs(usd - (35 if hi else 25)), V, need))
    if kind == "maxprice":
        iv = rng.choice([40.0, 55.0, 80.0, 120.0])
        inb = rng.random() < 0.5
        m = 0.15 if inb else 0.20
        c = "${:.2f}".format(iv * (1 - m))
        w = ["${:.2f}".format(iv * (1 - (0.20 if inb else 0.15))), "${:.2f}".format(iv / (1 + m)), "${:.2f}".format(iv * 0.70)]
        return ("BUY CRITERIA", "Your intrinsic value for a stock {} the benchmark is ${:.2f}. What is the HIGHEST price at which it still "
                "meets the IPS margin-of-safety rule?".format("inside" if inb else "outside", iv), c, w,
                "Margin of safety = (value - price) / value must be at least {:.0f}% for a stock {} the benchmark, so price <= ${:.2f} x (1 - {:.2f}) = {}.".format(
                    100 * m, "inside" if inb else "outside", iv, m, c))
    V = rng.choice([1.0, 1.2, 1.4])
    pos = rng.choice([48, 55, 62, 66])
    buy = rng.choice([8, 10, 14, 18])
    wt0, wt1 = pos / (V * 1000), (pos + buy) / (V * 1000)
    room = max(0.0, 0.06 * V * 1000 - pos)
    if wt1 <= 0.06 + 1e-9:
        c = "Approve - the position would be {:.1f}% of the fund".format(100 * wt1)
    elif room >= 1:
        c = "Cap the purchase at ${:,.0f}K - the 6% purchase limit".format(room)
    else:
        c = "Reject - the position is already at the 6% purchase limit"
    w = [x for x in ["Approve - the position would be {:.1f}% of the fund".format(100 * wt1),
                     "Cap the purchase at ${:,.0f}K - the 6% purchase limit".format(room + 10),
                     "Approve - the limit is 8%, so ${:,.0f}K of room remains".format(0.08 * V * 1000 - pos),
                     "Reject - the position is already at the 6% purchase limit"] if x != c][:3]
    return ("POSITION LIMITS", "The fund is worth ${:.1f}M. It holds ${}K of a stock ({:.1f}%). The analyst wants to buy ${}K more. Decision?".format(
        V, pos, 100 * wt0, buy), c, w,
        "At purchase no security may exceed 6% of the fund = ${:,.0f}K. Room left: ${:,.0f}K - ${}K = ${:,.0f}K.".format(
            0.06 * V * 1000, 0.06 * V * 1000, pos, room))


class IPState(State):
    track = IP_TRACK

    def __init__(self, g):
        super().__init__(g)
        rng = g.rng
        fixed = rng.sample(IP_FIXED, 3)
        gen = [ip_complex(rng) for _ in range(6)] + [ip_generated(rng) for _ in range(IP_ROUNDS - 9)]
        pool = fixed + gen
        rng.shuffle(pool)
        self.qs = []
        for sec, q, c, wrong, why in pool:
            opts = [c] + list(dict.fromkeys(w_ for w_ in wrong if w_ != c))[:3]
            rng.shuffle(opts)
            self.qs.append(dict(sec=sec, q=q, opts=opts, ans=opts.index(c), why=why))
        self.phase, self.stage = "brief", "BRIEF"
        self.i, self.chosen, self.right = 0, None, 0
        self.lives, self.combo, self.points = 3, 0, 0
        self.left = IP_TIME
        self.log, self.pop = [], None

    def start(self):
        self.phase, self.stage = "play", "ROUNDS"
        self.left = IP_TIME
        self.g.sfx.play("start")

    def update(self, dt):
        super().update(dt)
        if self.phase == "play" and self.chosen is None:
            self.left -= dt
            if self.left <= 0:
                self.left = 0
                self.answer(-1)

    def answer(self, k):
        if self.phase != "play" or self.chosen is not None:
            return
        self.chosen = k
        q = self.qs[self.i]
        if k == q["ans"]:
            self.right += 1
            self.combo += 1
            mult = min(2.0, 1 + 0.5 * (self.combo - 1))
            gain = int((100 + 50 * self.left / IP_TIME) * mult)
            self.points += gain
            self.pop = ("+{}".format(gain) + ("  COMBO x{:g}".format(mult) if mult > 1 else ""), GREEN, self.t)
            self.g.sfx.play("good")
        else:
            self.combo = 0
            self.lives -= 1
            self.pop = ("TIME'S UP!" if k < 0 else "COMPLIANCE BREACH!", RED, self.t)
            self.g.sfx.play("bad")
        self.log.append((q, k))

    def next(self):
        if self.chosen is None:
            return
        self.i += 1
        self.chosen = None
        self.left = IP_TIME
        if self.lives <= 0 or self.i >= len(self.qs):
            mx = sum(150 * min(2.0, 1 + 0.5 * c) for c in range(len(self.qs)))
            self.score = 100 * self.points / mx
            missed = sorted(set(q["sec"] for q, k in self.log if k != q["ans"]))
            self.g.record("ip", self.score, correct=self.right, played=len(self.log), missed_topics=missed)
            L = ["IPS CHALLENGE REPORT - {}".format(self.g.name), "Score {:.0f}/100 | {}/{} correct | {} points".format(
                self.score, self.right, len(self.log), self.points), ""]
            for q, k in self.log:
                L.append("[{}] {}: {}".format("OK" if k == q["ans"] else "MISS", q["sec"], q["q"]))
                L.append("     answer: {}  |  {}".format(q["opts"][q["ans"]], q["why"]))
            self.g.save_report("ips_challenge", L)
            self.phase, self.stage = "end", "SCORE"
            self.g.sfx.play("fanfare" if self.lives > 0 else "bad")

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN:
            if self.phase == "brief" and e.key == pygame.K_RETURN:
                self.start()
            elif self.phase == "play":
                if pygame.K_1 <= e.key <= pygame.K_4:
                    self.answer(e.key - pygame.K_1)
                elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.next()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        self.draw_track(s, "IPS CHALLENGE")
        self.home_btn(s)
        {"brief": self.draw_brief, "play": self.draw_play, "end": self.draw_end}[self.phase](s)

    def draw_brief(self, s):
        text_outline(s, "IPS CHALLENGE: CAN THIS TRADE GO THROUGH?", W // 2, 64, 24, YELLOW, px=2)
        fr = frame(s, (90, 112, W - 180, 400), color=BLUE, title="HOW IT WORKS")
        lines = ["{} quick-fire cases built from the TCF Investment Policy Statement approved in March 2026.".format(IP_ROUNDS),
                 "Exclusions, GHH scores, position and sector limits, geography, cash, ETFs, vote thresholds and risk limits.",
                 "{} seconds per case. Faster answers score more; streaks multiply points (up to x2).".format(int(IP_TIME)),
                 "Three compliance lives. A wrong answer or running out of time costs one.",
                 "Every answer shows the IPS rule behind it - read it, that is the point."]
        y = fr.y + 24
        for ln in lines:
            pellet(s, fr.x + 22, y + 10, 4, PINK)
            y = text_wrap(s, ln, fr.x + 40, y, fr.w - 64, 16, WHITE, line_h=22) + 16
        b0 = (90, 540, 300, 50)
        button(s, b0, "READ THE IPS FIRST", self.hot(b0), color=BLUE, size=15)
        self.add_btn(b0, lambda: self.g.goto(IPSRefState(self.g, back=self)))
        br = (W - 390, 540, 300, 50)
        button(s, br, "START >", self.hot(br), size=17)
        self.add_btn(br, self.start, sound=None)

    def draw_play(self, s):
        q = self.qs[self.i]
        for h in range(3):
            heart(s, 36 + h * 28, 66, 3, PINK if h < self.lives else DGREY)
        if self.combo >= 2:
            text(s, "COMBO x{}".format(self.combo), 130, 66, 14, GOLD)
        text(s, "CASE {}/{}  -  {}".format(self.i + 1, len(self.qs), q["sec"]), W // 2, 66, 15, CYAN, "center")
        text(s, "PTS {}".format(self.points), W - 124, 68, 15, GOLD, "right")
        fr = frame(s, (60, 92, W - 120, 124), color=BLUE)
        text_wrap(s, q["q"], fr.x + 20, fr.y + 12, fr.w - 40, 15, WHITE, line_h=20, max_lines=5)
        frac = self.left / IP_TIME
        bar(s, (60, 224, W - 120, 10), frac, GREEN if frac > 0.5 else (GOLD if frac > 0.25 else RED))
        for k, opt in enumerate(q["opts"]):
            r = pygame.Rect(60, 242 + k * 50, W - 120, 44)
            col, fill = BLUE, PANEL
            if self.chosen is not None:
                if k == q["ans"]:
                    col, fill = GREEN, (20, 60, 40)
                elif k == self.chosen:
                    col, fill = RED, (70, 16, 30)
            elif r.collidepoint(self.mouse):
                col = PINK
            frame(s, r, color=col, fill=fill)
            text(s, str(k + 1), r.x + 20, r.y + 11, 20, PINK)
            text(s, fit(opt, 15, r.w - 80), r.x + 56, r.y + 11, 15, WHITE)
            self.add_btn(r, lambda k=k: self.answer(k), sound=None)
        if self.chosen is not None:
            ok = self.chosen == q["ans"]
            fr2 = frame(s, (60, 450, W - 120, 176), color=GREEN if ok else RED, fill=BLACK, title="THE IPS SAYS")
            text(s, "CORRECT!" if ok else ("TIME'S UP." if self.chosen < 0 else "NOT QUITE."), fr2.x + 20, fr2.y + 18, 18, GREEN if ok else RED)
            text(s, fit("Answer: " + q["opts"][q["ans"]], 14, fr2.w - 200), fr2.x + 170, fr2.y + 20, 14, GREEN, shadow=False)
            text_wrap(s, q["why"], fr2.x + 20, fr2.y + 54, fr2.w - 40, 15, WHITE, line_h=20, max_lines=5)
            br = (W // 2 - 110, 636, 220, 46)
            last = self.i == len(self.qs) - 1 or self.lives <= 0
            button(s, br, "SEE SCORE >" if last else "NEXT >", self.hot(br), size=16)
            self.add_btn(br, self.next)
        else:
            text(s, "Press 1-4 or click.", W // 2, 456, 14, GREY, "center")
        if self.pop and self.t - self.pop[2] < 1.2:
            text_outline(s, self.pop[0], W // 2, 410 - int((self.t - self.pop[2]) * 40), 22, self.pop[1], px=2)

    def draw_end(self, s):
        gr, title = grade_for(self.score)
        clear = self.lives > 0
        text_outline(s, ("ALL CASES CLEARED" if clear else "OUT OF COMPLIANCE LIVES") + "  -  {} ({})".format(gr, title), W // 2, 62, 22,
                     YELLOW if clear else RED, px=2)
        text(s, "{}/{} correct  |  {} points  |  score {:.0f}/100".format(self.right, len(self.log), self.points, self.score), W // 2, 96, 15, PINK, "center")
        fr = frame(s, (24, 124, 976, 492), color=BLUE, title="REVIEW - THE RULES YOU MISSED")
        y = fr.y + 18
        misses = [(q, k) for q, k in self.log if k != q["ans"]]
        if not misses:
            text(s, "No misses - you know the IPS cold.", fr.centerx, fr.y + 200, 20, GREEN, "center")
        for q, k in misses[:6]:
            text(s, q["sec"], fr.x + 16, y, 13, RED)
            text(s, fit(q["q"], 13, fr.w - 200), fr.x + 180, y, 13, WHITE, shadow=False)
            y = text_wrap(s, "-> " + q["opts"][q["ans"]] + ". " + q["why"], fr.x + 180, y + 20, fr.w - 200, 12, GREY, line_h=16, max_lines=3) + 12
        b0, b1, b2 = (24, 636, 220, 46), (W // 2 - 110, 636, 220, 46), (W - 244, 636, 220, 46)
        button(s, b0, "READ THE IPS", self.hot(b0), color=BLUE, size=14)
        button(s, b1, "PLAY AGAIN", self.hot(b1), color=(150, 60, 200), size=14)
        button(s, b2, "BACK TO ARCADE", self.hot(b2), size=14)
        self.add_btn(b0, lambda: self.g.goto(IPSRefState(self.g, back=self)))
        self.add_btn(b1, lambda: self.g.launch("ip"))
        self.add_btn(b2, self.g.to_hub)



# ====================================================================================================
#  HOW TO PLAY - shown before each game (and once before the arcade)
#  key: (title, track, learning objective, how it differs from similar games, steps, scoring)
# ====================================================================================================
HOWTO = {
    "academy": ("HOW THE ACADEMY WORKS", "WELCOME",
                "Practise the decisions a new Telfer Capital Fund analyst makes - with real historical data and the fund's own IPS.",
                "Games are grouped into three tracks: STOCK SELECTION (find and value companies), PORTFOLIO MANAGEMENT (allocate, "
                "build and run a portfolio) and RISK (measure, stress-test and stay inside the IPS). A career corner sits alongside.",
                ["Pick any game from the arcade screen - each one starts with its own instructions like these.",
                 "Historical games hide the date: you only see what investors knew at the time. The date is revealed at the end.",
                 "Market prices, total returns, dividends, splits and the S&P/TSX come from Yahoo Finance (downloaded once at start-up).",
                 "Every game ends with a score out of 100 and a saved report (MY REPORT on the arcade screen).",
                 "THE TCF IPS button opens a summary of the fund's Investment Policy Statement - the rules behind many games."],
                "Letter grades (uOttawa scale): A+ 90+, A 85+, A- 80+, B+ 75+, B 70+, C+ 65+, C 60+, D+ 55+, D 50+, E 40+, F below 40."),
    "sd": ("STOCK DETECTIVE", "STOCK SELECTION",
           "Pick stocks from their numbers alone, then see whether simple factor rules would have done better.",
           "Bottom-up stock picking. Factor Lab tests whole factor STRATEGIES across periods; here you pick individual stocks.",
           ["12 anonymous Canadian companies, mystery date. You see size, valuation (P/E, P/B), dividend yield, beta, 12-2 momentum, "
            "revenue growth, EBITDA margin, operating profitability and asset growth.",
            "Choose 3 stocks and split $100,000 between them.",
            "Explain in a few lines which numbers made you choose them, and the main risks.",
            "Reveal: one year of real returns vs seven factor screens and the S&P/TSX - return, ex-ante vs realised volatility, Sharpe, "
            "drawdown, turnover and costs."],
           "Return vs the combined-factor screen 50, Sharpe ratio 20, reasons that use the numbers 20, risks 10."),
    "fl": ("FACTOR LAB", "STOCK SELECTION",
           "Understand the Fama-French factors and momentum, and see how factor strategies behave in different market regimes.",
           "Strategy level, not stock level: you choose a RULE (e.g. 'buy the most profitable'), not individual names.",
           ["Read the eight strategy cards: market, value (HML), size (SMB), profitability (RMW), investment (CMA), momentum (12-2), "
            "low volatility and a combined multi-factor strategy.",
            "Choose one for a mystery period, plus the number of stocks and buy-and-hold or quarterly rebalancing.",
            "See the universe ranked by your factor and the stocks it selects.",
            "Results: every strategy over the same year (return, volatility, Sharpe, drawdown, turnover, costs), then the same "
            "strategies in all eight historical periods, plus a price-only test of every year since 2008."],
           "Where your strategy ranks by Sharpe ratio among the 8 strategies: 1st = 100, last = 0."),
    "tl": ("THESIS LAB", "STOCK SELECTION",
           "Write a complete investment thesis on a real company with only the information available at the time.",
           "The only game with a full written pitch - catalysts, risks and valuation - like a TCF stock pitch.",
           ["Choose one of 20 Canadian companies as of December 31, 2021.",
            "Read its overview, recent developments, risks and macro drivers.",
            "Make a BUY / HOLD / SELL call and write your thesis, catalysts and risks.",
            "Get a strength score, then see what happened over the next year."],
           "A rubric for clarity, reasoning, company specifics, macro links, catalysts, risks, valuation and numbers."),
    "mx": ("MULTIPLE MATCH", "STOCK SELECTION",
           "Know which valuation multiple fits which kind of business - and what each one really measures.",
           "Pure valuation vocabulary; no portfolio or prices involved.",
           ["Read the multiples guide (P/E, PEG, P/B, EV/EBITDA, EV/Sales, P/FFO, P/NAV, dividend yield).",
            "Each round describes a company or asks what a multiple means. Pick the best answer.",
            "An explanation follows every answer."],
           "One point per correct answer, shown as a percentage."),
    "rf": ("RED FLAG DETECTIVE", "STOCK SELECTION",
           "Spot accounting warning signs in financial statements before they become headlines.",
           "Statement analysis - the only game that is about the quality of reported numbers.",
           ["You get three years of simplified statements for a made-up company with 2-3 hidden warning signs.",
            "Click suspicious line items before the 120-second timer runs out.",
            "Then explain each warning sign you found from a list of options."],
           "+100 per warning sign found, -40 per healthy line flagged, +50 per correct explanation."),
    "qz": ("TERM QUIZ", "STOCK SELECTION",
           "Learn the vocabulary of every TSX sector.",
           "Sector vocabulary drill; other games use these terms in context.",
           ["Choose a sector (or a mixed bag).",
            "Answer multiple-choice questions with keys 1-4 or the mouse.",
            "Read the explanation after each answer - that is where the learning is."],
           "Percentage of correct answers."),
    "tm": ("TIME MACHINE", "PORTFOLIO MANAGEMENT",
           "Top-down sector rotation: read the economy and tilt toward the sectors that should benefit.",
           "Macro first: you decide WHICH SECTORS before which stocks. Portfolio Manager is about trading over time.",
           ["You land on a mystery date and see the macro dashboard and the headlines known that day.",
            "Name the stage of the business cycle.",
            "Pick 1-3 sectors you expect to beat the S&P/TSX, then 5-8 stocks (equal weights, held one year).",
            "Reveal: the date, every stock's return, your sector calls and a performance attribution."],
           "60% performance vs the S&P/TSX + 40% of your sector calls that beat it."),
    "pa": ("PORTFOLIO ARCHITECT", "PORTFOLIO MANAGEMENT",
           "Turn a list of stocks into a portfolio: weights, diversification and constraints.",
           "One decision at one point in time - HOW MUCH of each stock. No trading afterwards.",
           ["16 stocks, $1,000,000, a 7.5% cap per stock, long-only and fully invested. Date hidden.",
            "Read the macro strip (rates, inflation, growth, oil, CAD, metals) and each company's numbers: size, P/E, "
            "dividend, revenue growth, EBITDA margin, past return, volatility, beta. Hover a row for its story.",
            "Set weights yourself, or start from equal weight or minimum variance.",
            "WHAT HAPPENED: the year's story, how rates, inflation, oil and the TSX moved, and every sector's return.",
            "Results vs equal weight, minimum variance and the maximum-Sharpe portfolio - then a Brinson attribution: "
            "how much came from sector allocation, stock selection and their interaction."],
           "Sharpe 35, diversification 25, return 25, constraints 15."),
    "pm": ("PORTFOLIO MANAGER", "PORTFOLIO MANAGEMENT",
           "Manage a portfolio through a year of news: when to add, trim, hold or sell - and when to do nothing.",
           "Decisions OVER TIME and your behaviour (chasing, panic-selling, holding losers). Risk Manager is a one-off repair job.",
           ["Mystery date. Pick 5-8 stocks and size them inside the fund limits (cash 1-10%).",
            "Each quarter: read the macro update and news, then HOLD / ADD / TRIM / SELL. New stock ideas appear every quarter.",
            "After four quarters: the reveal, risk statistics, attribution and a comparison with buy-and-hold.",
            "A coach flags behavioural mistakes."],
           "50% performance vs the S&P/TSX + 50% discipline (fewer behavioural mistakes)."),
    "rd": ("RISK DESK", "RISK",
           "Use the risk officer's toolkit on the REAL TCF book: VaR, stress tests, risk budgets, attribution and IPS checks.",
           "Measurement and judgement on the actual fund. Risk Manager is about repairing a broken portfolio; IPS Challenge tests the rules.",
           ["One week, one task a day, on the fund's 24-Nov-2026 holdings.",
            "Approve, resize or reject analyst pitches against the IPS; stress-test the book; compute VaR; read attribution and factors.",
            "Approved trades change the book and the risk dashboard."],
           "+100 per correct day (+25 per streak step). Three wrong answers and the committee loses trust."),
    "rm": ("RISK MANAGER", "RISK",
           "Diagnose and repair an inherited portfolio that breaks the IPS and is exposed to shocks - with as little trading as possible.",
           "A repair job: fix what is broken, not everything. Risk Desk is about measuring the real TCF book.",
           ["Read the portfolio and its risk statistics (each one is explained in plain words).",
            "Tick every real problem - some statements are decoys.",
            "Rebalance: sell and buy 1% at a time until the IPS breaches are cleared and scenario losses fall.",
            "Three scenarios are applied: rates +1 point, oil -25%, S&P/TSX -15%."],
           "Scenario losses cut 35, IPS breaches cleared 20, volatility 15, diagnosis 15, low turnover 15."),
    "ip": ("IPS CHALLENGE", "RISK",
           "Know the Telfer Capital Fund's Investment Policy Statement well enough to apply it under time pressure.",
           "Rules and calculations from the IPS itself - many cases combine several limits at once.",
           ["12 cases: exclusions, GHH scores, position, sector, currency and cash limits, out-of-benchmark share, turnover, votes.",
            "Several cases ask you to calculate what a trade does to the fund before deciding.",
            "40 seconds per case, three compliance lives. Read the IPS rule shown after each answer."],
           "Faster correct answers score more; streaks multiply points up to x2."),
    "cq": ("CAREER QUEST", "CAREER CORNER",
           "Find the areas of finance that suit you.",
           "About you, not markets.",
           ["Walk through the doors: purple doors ask about you, gold doors are quick skill checks.",
            "See your top matches among 20 finance careers, then explore the map of finance and its lightning rounds."],
           "Your matches are a conversation starter, not a verdict."),
    "iv": ("INTERVIEW PREP", "CAREER CORNER",
           "Practise technical and behavioural interview questions under time pressure.",
           "Interview format - accounting, valuation, deals, markets and behavioural answers.",
           ["12 questions, 45 seconds each, like a superday.",
            "Answer with 1-4 or the mouse; read the explanation after each one."],
           "Percentage correct, with a breakdown by topic."),
}


class HowToState(State):
    def __init__(self, g, key, then):
        super().__init__(g)
        self.key, self.then = key, then

    def go(self):
        self.g.sfx.play("coin")
        self.then()

    def event(self, e):
        if super().event(e):
            return
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.go()

    def draw(self, s):
        self.begin_draw()
        self.g.arcade.draw(s)
        title, track, obj, diff, steps, scoring = HOWTO[self.key]
        self.draw_track(s, "HOW TO PLAY")
        text(s, track, W // 2, 64, 13, PINK, "center")
        text_outline(s, title, W // 2, 82, 26, YELLOW, px=2)
        fr = frame(s, (40, 128, W - 80, 92), color=PINK, title="WHAT YOU WILL LEARN", title_color=PINK)
        y = text_wrap(s, obj, fr.x + 18, fr.y + 16, fr.w - 36, 15, WHITE, line_h=20, max_lines=2)
        text_wrap(s, diff, fr.x + 18, y + 4, fr.w - 36, 12, GREY, line_h=16, max_lines=2)
        fr2 = frame(s, (40, 236, W - 80, 300), color=BLUE, title="HOW IT WORKS")
        y = fr2.y + 18
        for i, st in enumerate(steps):
            text(s, str(i + 1), fr2.x + 26, y, 16, PINK, "center")
            y = text_wrap(s, st, fr2.x + 48, y, fr2.w - 70, 14, WHITE, line_h=19, max_lines=3) + 10
        fr3 = frame(s, (40, 550, W - 80, 72), color=DGREY, fill=BLACK, title="SCORING")
        text_wrap(s, scoring, fr3.x + 18, fr3.y + 16, fr3.w - 36, 13, GOLD, line_h=18, max_lines=2)
        if self.key != "academy":
            b0 = (40, 636, 200, 48)
            button(s, b0, "< ARCADE", self.hot(b0), color=BLUE, size=14)
            self.add_btn(b0, self.g.to_hub)
        br = (W - 300, 636, 260, 48)
        button(s, br, "START >" if self.key != "academy" else "TO THE ARCADE >", self.hot(br), size=16)
        self.add_btn(br, self.go, sound=None)


# ------------------------------------------------------------------
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((W, H), 0 if WEB else pygame.SCALED | pygame.RESIZABLE)
        pygame.display.set_caption("TCF Analyst Academy")
        self.clock = pygame.time.Clock()
        self.sfx = Sfx()
        self.sky = PinkSky()
        self.arcade = ArcadeBG()
        self.rng = random.Random()
        self.name, self.avatar = "ANALYST", 0
        self.best = {}
        self.history = {}
        self.last_actions = {}
        self.theses = []
        self.hide_names = False
        self.participant = None
        self.intro_seen = set()       # games whose how-to-play screen has been shown this session
        self.tm_env_ok = None
        self.quiz_meta = {}
        self.stats_open = False
        self.stats_close = None
        self.rf_used = 0
        self.theses_done = set()
        self.lr_cleared = set()       # Map of Finance areas whose lightning round was played
        self.last_scn = None
        self.running = True
        self.reset_run()
        self.goto(TitleState(self))

    def reset_run(self):
        self.sectors, self.picks, self.decisions, self.soft_breaches = [], [], [], []
        self.pm_offered = set()
        self.pf, self.weights0 = None, {}

    def new_scenario(self):
        choices = [i for i in range(len(RAW_SCENARIOS)) if i != self.last_scn]
        fixed = (getattr(self, "participant", None) or {}).get("scenario")
        ids = [r["id"] for r in RAW_SCENARIOS]
        self.last_scn = ids.index(fixed) if fixed in ids else self.rng.choice(choices)
        self.scn = Scenario(RAW_SCENARIOS[self.last_scn])

    def launch(self, key):
        if key in HOWTO and key not in self.intro_seen:
            self.intro_seen.add(key)
            self.goto(HowToState(self, key, lambda: self.launch(key)))
            return
        self.reset_run()
        if key in ("tm", "pm"):
            self.new_scenario()
            self.goto(BriefingState(self, key))
        elif key == "qz":
            self.goto(QuizSelectState(self))
        elif key == "tl":
            self.goto(TLChooseState(self))
        elif key == "mx":
            self.goto(MXGuideState(self))
        elif key == "rf":
            self.goto(RFIntroState(self))
        elif key == "cq":
            self.goto(CQState(self))
        elif key == "iv":
            self.goto(IVState(self))
        elif key == "rd":
            self.goto(RDBriefState(self))
        elif key == "sd":
            self.goto(SDState(self))
        elif key == "pa":
            self.goto(PAState(self))
        elif key == "rm":
            self.goto(RMState(self))
        elif key == "fl":
            self.goto(FLState(self))
        elif key == "ip":
            self.goto(IPState(self))

    def run_buy_and_hold(self):
        pf = Portfolio(self.scn, TCF["START_CAPITAL"])
        V = pf.value()
        for c in self.picks:
            pf.buy(c, V * (1 - TCF["MIN_CASH"]) / len(self.picks) / (1 + TCF["TXN_COST"]))
        pf.snapshot()
        for q in range(4):
            pf.advance()
            if q < 3:
                pf.snapshot()
        self.pf = pf

    # ---- per-user saved progress & reports:  TCF_Reports/<NAME>/
    def user_dir(self):
        safe = "".join(ch for ch in self.name.upper() if ch.isalnum() or ch in "-_") or "ANALYST"
        d = os.path.join(HERE, "TCF_Reports", safe)
        try:
            os.makedirs(d, exist_ok=True)
        except OSError:
            pass
        return d

    def save_quiz_meta(self):
        try:
            with open(os.path.join(self.user_dir(), "quiz_meta.json"), "w", encoding="utf-8") as f:
                json.dump(self.quiz_meta, f)
        except OSError:
            pass
        web_sync()

    def load_user(self):
        self.history, self.best, self.last_actions = {}, {}, {}
        self.quiz_meta = {}
        try:
            with open(os.path.join(self.user_dir(), "quiz_meta.json"), encoding="utf-8") as f:
                self.quiz_meta = json.load(f)
        except (OSError, ValueError):
            pass
        try:
            with open(os.path.join(self.user_dir(), "history.json"), encoding="utf-8") as f:
                self.history = json.load(f)
            for k, h in self.history.items():
                if h:
                    self.best[k] = max(x["score"] for x in h)
                    if h[-1].get("actions"):
                        self.last_actions[k] = h[-1]["actions"]
        except (OSError, ValueError):
            pass

    def save_history(self):
        try:
            with open(os.path.join(self.user_dir(), "history.json"), "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=1)
        except OSError:
            pass
        web_sync()

    def record(self, key, score, **extra):
        self.best[key] = max(score, self.best.get(key, 0))
        entry = dict(score=round(score, 1), time=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
        entry.update(extra)
        self.history.setdefault(key, []).append(entry)
        self.save_history()
        if key in ("qz", "mx", "lr"):            # games without their own detailed report get a short one
            gr, title = grade_for(score)
            L = ["{} REPORT - {}".format(GAME_TITLES.get(key, key.upper()), self.name), "Date: " + entry["time"],
                 "Score: {:.0f}/100   Grade: {} ({})".format(score, gr, title.title()), ""]
            L += ["{}: {}".format(k, v) for k, v in extra.items()]
            self.save_report({"qz": "termquiz", "mx": "multiplematch", "lr": "lightning"}[key], L)
        self.write_player_report()

    def write_player_report(self):
        """Refresh the player's summary report (TXT + HTML) - called after every finished game."""
        try:
            self.write_academy_report()
            html = player_report_html(self)
            with open(self.player_report_path(), "w", encoding="utf-8") as f:
                f.write(html)
        except Exception as ex:          # a report problem must never crash the game
            print("Report not written:", ex)
        web_sync()

    def player_report_path(self):
        return os.path.join(self.user_dir(), "{}_REPORT.html".format(os.path.basename(self.user_dir())))

    def write_academy_report(self):
        if self.history and self.last_actions:
            for k, acts in self.last_actions.items():
                if self.history.get(k):
                    self.history[k][-1]["actions"] = acts
            self.save_history()
        L = ["TCF ANALYST ACADEMY - FINAL REPORT", "Analyst: {}".format(self.name),
             "Updated: {}".format(datetime.datetime.now().strftime("%Y-%m-%d %H:%M")), "=" * 60]
        for key, title in GAME_TITLES.items():
            h = self.history.get(key, [])
            L.append("")
            L.append(title)
            if not h:
                L.append("  Not played yet.")
                continue
            sc = [x["score"] for x in h]
            if key == "cq":
                L.append("  Plays: {}   Latest top matches: {}".format(len(sc), ", ".join(h[-1].get("top", []))))
                L.append("  Investment banking ranked #{} for you.".format(h[-1].get("ib_rank", "-")))
            else:
                L.append("  Plays: {}   Best: {:.0f}   Average: {:.0f}   Latest: {:.0f}".format(len(sc), max(sc), sum(sc) / len(sc), sc[-1]))
                L.append("  Score history: " + ", ".join("{:.0f}".format(x) for x in sc[-12:]))
            acts = self.last_actions.get(key) or h[-1].get("actions")
            if acts:
                L.append("  Latest action plan:")
                L += ["    {}. {}".format(i + 1, a) for i, a in enumerate(acts)]
        L += ["", "Detailed reports for every game are saved in this folder."]
        path = os.path.join(self.user_dir(), "{}_ACADEMY_REPORT.txt".format(os.path.basename(self.user_dir())))
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(L))
        except OSError:
            pass

    def save_report(self, kind, lines):
        lines = list(lines)
        try:
            sc = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*/\s*100", "\n".join(lines[:12]))]
            key = {"timemachine": "tm", "portfolio": "pm", "redflag": "rf", "careerquest": None, "interview": "iv", "riskdesk": "rd",
                   "stockdetective": "sd", "factorlab": "fl", "architect": "pa", "riskmanager": "rm", "ips_challenge": "ip"}.get(kind)
            if not sc and key and self.history.get(key):
                sc = [self.history[key][-1]["score"]]
                lines.insert(1, "Score: {:.0f}/100".format(sc[0]))
            if sc and not any("Grade:" in l for l in lines[:12]):
                gr, title = grade_for(sc[0])
                lines.insert(1, "Grade: {} ({})  -  University of Ottawa letter scale".format(gr, title.title()))
        except Exception:
            pass
        fn = "{}_{}.txt".format(kind, datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
        path = os.path.join(self.user_dir(), fn)
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            web_sync()
            return path
        except OSError:
            return None

    def disp(self, st, with_ticker=False):
        if self.hide_names:
            return st.alias
        return "{} ({})".format(st.name, st.ticker) if with_ticker else st.name

    def toggle_names(self):
        self.hide_names = not self.hide_names

    def to_hub(self):
        pygame.key.stop_text_input()
        if "academy" not in self.intro_seen:
            self.intro_seen.add("academy")
            self.goto(HowToState(self, "academy", lambda: self.goto(HubState(self))))
            return
        self.goto(HubState(self))

    def goto(self, st):
        self.stats_open = False
        self.state = st
        st.enter()

    def run(self):
        while self.running:
            self.step(min(0.05, self.clock.tick(FPS) / 1000))
        pygame.quit()

    async def run_async(self):
        """Browser loop: yield to the page every frame instead of blocking."""
        last = time.perf_counter()
        while True:
            now = time.perf_counter()
            self.step(min(0.05, now - last))
            last = now
            if not self.running:            # no real 'quit' in a browser: back to the title screen
                self.running = True
                self.goto(TitleState(self))
            await asyncio.sleep(max(0.0, 1 / FPS - (time.perf_counter() - now)))

    def step(self, dt):
        if True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.running = False
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_F2:
                    self.sfx.muted = not self.sfx.muted
                elif self.stats_open:
                    if (e.type == pygame.KEYDOWN and e.key in (pygame.K_s, pygame.K_ESCAPE)) or \
                            (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.stats_close and self.stats_close.collidepoint(e.pos)):
                        self.stats_open = False
                    elif e.type == pygame.MOUSEMOTION:
                        self.state.mouse = e.pos
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_s and self.state.track in (TM_TRACK, PM_TRACK):
                    self.stats_open = True
                else:
                    self.state.event(e)
            self.sky.update(dt)
            self.arcade.update(dt)
            self.state.update(dt)
            self.state.draw(self.screen)
            if self.stats_open and self.state.track in (TM_TRACK, PM_TRACK):
                draw_stats_overlay(self, self.screen)
            if self.sfx.muted:
                text(self.screen, "MUTED (F2)", 8, H - 18, 11, GREY, shadow=False)
            pygame.display.flip()


# ---------------------------------------------------------------- EMBEDDED FONT DATA (Atkinson Hyperlegible, OFL 1.1)
ATKINSON_REGULAR_B64 = (
    "AAEAAAASAQAABAAgRFNJRwAAAAEAANREAAAACEdERUYmIiVoAACtoAAAAPhHUE9TBhS8lAAArpgAACDKR1NVQs2+72cAAM9kAAAE3k9TLzKBnC"
    "DAAAABqAAAAGBjbWFwMF4gUgAAB8wAAAOOY3Z0IBXBCrQAABooAAAAbGZwZ21iLv99AAALXAAADgxnYXNwAAAAEAAArZgAAAAIZ2x5ZhpHbHEA"
    "AB14AACEOGhlYWQdEfmxAAABLAAAADZoaGVhCIkENgAAAWQAAAAkaG10eMbdPbEAAAIIAAAFwmxvY2GjLsNGAAAalAAAAuRtYXhwAssPEgAAAY"
    "gAAAAgbmFtZXEwlLkAAKGwAAAEpnBvc3S6e2pLAACmWAAAB0BwcmVwWrHfOwAAGWgAAAC9AAEAAAABAYk7pItRXw889QAPA+gAAAAA3G3PNQAA"
    "AADcsOWS/8b/BgUKA3gAAAAGAAIAAAAAAAAAAQAAA7b+3gAABTD/xv63BQoAAQAAAAAAAAAAAAAAAAAAAXAAAQAAAXEAWAAHAFQABAACACoAVw"
    "CNAAAAlQ4MAAIAAQAEAhYBkAAFAAACigK7AAAAjAKKArsAAAHfADEBAgAAAAAAAAAAAAAAAIAAAO8AACBLAAAAAAAAAABOT05FAMAADSXKA7b+"
    "3gAAA7YBIiAAAAMAAAAAAfACnAAAACAAAwIPADICWAAAAAAAAAEYAAABGAAAAogAPAGSACoCJQAiAj4AKgJmACYCRwA2AlYAPAH+AA8CZwA8Al"
    "YAPAJyAAoCawBMApAAMgKhAEwCNwBMAiQATALGADICsgBMAZ4AQgH+AA8CcwBMAhsATAM0AEwCsQBMAtcAMgJZAEwC8QAyAmoATAJUACgCLgAK"
    "ArIATAJNAAoDSAAKAm8ACgJTAAoCXwAsAg4AJgI2AEYB9AAmAjQAJgIbACYBNwAPAjAAJgIiAEYBFgAtAP7/xgHqAEYA7wBGA0kARgIiAEYCKA"
    "AmAjYARgJAACYBVABGAdcAHwFEABQCGABEAbkAAAKOAAABzQAAAa0AAAHMACgBrQA1Aa0ANQGPADUA1gA1AP0ADwEHADUA6wA1AOsANQDrADUB"
    "jgA1AY4ANQGOADUCHQAoAh0AKAG2ADUCuAA1BTAAJgFhADUBYQA1AkoADwFzADUCMgA1AloANQMeADUBfgA1AWAAKAJDADUBfgA1AX8ANQEMAD"
    "UCGgBGAfwAJgDrADUBIwBJAQAANQF9ADkCMgA1AzoANQMsADUDZAA1AikAKAJaADUCKQAoAggAKAMMADIAzQAmAM0AJgE7AEwBeQAPATsAIQIo"
    "ADUBjAAKAQwANQEZAEwBLQAoAo8AJgJSACgDnwAmAsEAJgCgACgBLAAyASwAIwGxAEQCWgA1AM0AJgFwACYAzQAmAXkADwE/ACYA6QBMAT8AIg"
    "IrACgBGQBMAfQAJgJKAEYCRAA1AlMACgDpAEwCEgAfAakANQMeADUCCAAxAlUATAPmAAoBQQAZAcoANQJFADUCWgA1AkMANQJDADUCMQA1AksA"
    "NQJaADUCVgAPAOsANQJGADUDBQA1Aq8AMgJuADUCRgA1AvcANQJJADUCTwAUAZ4ANQGzADUB4AApAyAAKQNQADUBwgA1Aj0AFADtAA8CKAAmAt"
    "cAMgJAAEwDagAmAjcAJgI2AEYCEAA1AloANQQcADIDnwAmAnIACgJyAAoCcgAKAnIACgJyAAoCcgAKAnIACgIOACYCDgAmAg4AJgIOACYCDgAm"
    "Ag4AJgIOACYCkAAyAfQAJgI3AEwCNwBMAjcATAI3AEwCGwAmAhsAJgIbACYCGwAmAZ4AQgGeAEIBngAtAZ4ALwEWABoBFgAtARb/5AEW/+YCsQ"
    "BMAtcAMgLXADIC1wAyAtcAMgLXADICsgBMArIATAKyAEwCsgBMAlMACgIiAEYCKAAmAigAJgIoACYCKAAmAigAJgIYAEQCGABEAhgARAIYAEQB"
    "rQAAAa0AAAJUACgB1wAfAlMACgJfACwBzAAoAsgAFAJ/ADgCfwBtAn8ATwJ/AFQCfwAzAn8AVgJ/AFECfwBZAn8ASAJ/AFECcgAKAg4AJgJyAA"
    "oCDgAmAjcATAIbACYCNwBMAhsAJgI3AEwCGwAmAjcATAIbACYC1wAyAigAJgGeAEIBFv/8AZ4AQgEWACICkAAyAfQAJgKQADIB9AAmAlQAKAHX"
    "AB8CsgBMAhgARAKyAEwCGABEArIATAIYAEQCsgBMAhgARAKxAEwCIgBGArEATAIiAEYCXwAsAcwAKAJfACwBzAAoAsYACgJFABQCxgAyAjAAJg"
    "LGADICMAAmAjAAJgIbAEwA7wA3Ai4ACgDvAEYCGwBMAUQAFAKxAEwCIgBGAmoATAFUAEYCagBMAVQAJQLIABQCWwAmAqEATAI9ACYCcwBMAeoA"
    "RgLGADICkAAyAfQAJgJUACgB1wAfAlQAKAIuAAoCLgAKAAAAAAAAAAAAAAAAAAAAAACMABQAAAAAAAAAFAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAKYAA8BnAAoAAAAAAAAAAAAAAAAAAAAAAEWAC0AAAAAAAAAAAIrAEYAAAAAAAAAAAAAAAAAAAAAAdcAHwFcACYBRAAU"
    "AUQAFAFEABQAAAAAAAAAAAAAAAIAAAADAAAAFAADAAEAAAAUAAQDegAAAIYAgAAGAAYADQAgAC8AOQBAAFoAYAB6AH4AoACpALUAvgEHARMBGw"
    "EjAScBKwEvATEBNwE+AUgBVQFbAWUBawFzAX4BkgIbAscC3QMEAwgDDAMoA5QDqQO8A8AgFCAaIB4gIiAmIDAgOiBEIHQgrCETISIhLiICIg8i"
    "EiIVIhoiHiIrIkgiYCJlJcr//wAAAA0AIAAhADAAOgBBAFsAYQB7AKAAoQCqALYAvwEKARYBHgEmASoBLgExATYBOwFBAVABWAFeAWoBbgF4AZ"
    "ICGALGAtgDAAMGAwoDJgOUA6kDvAPAIBMgGCAcICAgJiAwIDkgRCB0IKwhEyEiIS4iAiIPIhEiFSIZIh4iKyJIImAiZCXK////9f/jAFf/1QAA"
    "/84AF//IAAz/ZP/qAAD/rAAAAAD/8wAAAAX/5//lADEADAAAAAAAAAAAAAD/sf+vAAD/BQAA/X0AAAAAAAAAAAAA/RP8+/yl/OngmeAx4DDgL+"
    "As4CPgG+AS4OngsN+c34zfd96k3pnejd6L3ojehd5t3lHeOt432tMAAQAAAAAAAAAAAH4AAAAAAAAAAAAAAAAAfgAAAJIBIgAAATIAAAAAAAAA"
    "AAAAATIBOAFGAVABVgAAAAABYAAAAWoAAAFuAXgBgAGEAYgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAHAAcQBrAGwAbQBuAG8AVwBYAFkBawBaAFsAXABdAF4AXwBgAWUAlADAAMEAvAC9AL4AvwCWAMoAzADNAM4AzwDUANUA1gDX"
    "APgA3ADdAN4A3wDgAOEAuACzAOIA4wDkAOUA5gC0AJUAxADJAMUAxgDHAMgAtQDLANAA0QDSANMA2ADZANoA2wC2AOcA6ADpAOoA6wDsALkAsg"
    "DtAO4A7wDwAPEAtwDyAMIAwwEDAQQBBQEGARUBFgEXARgBRQFGAUABQQE+AT8BBwEIAS0BLgEvATABRAExATIBMwE2ATUAsACxASMBJAE4ATkB"
    "JQEmAQ8BEAC6ALsBOgE7ATwBPQEZARoBRwFIAPMA9AFKAW0BNAE3APUBJwEoASkBKgD2APcBSQFqAUsBbgBFAEYARwBIAKsAqgFeAUwBVQFvAW"
    "MBTgFaAVgBaAFgAVEBVwFUAWYAALAALCCwAFVYRVkgIEu4AA5RS7AGU1pYsDQbsChZYGYgilVYsAIlYbkIAAgAY2MjYhshIbAAWbAAQyNEsgAB"
    "AENgQi2wASywIGBmLbACLCMhIyEtsAMsIGSzAxQVAEJDsBNDIGBgQrECFENCsSUDQ7ACQ1R4ILAMI7ACQ0NhZLAEUHiyAgICQ2BCsCFlHCGwAk"
    "NDsg4VAUIcILACQyNCshMBE0NgQiOwAFBYZVmyFgECQ2BCLbAELLADK7AVQ1gjISMhsBZDQyOwAFBYZVkbIGQgsMBQsAQmWrIoAQ1DRWNFsAZF"
    "WCGwAyVZUltYISMhG4pYILBQUFghsEBZGyCwOFBYIbA4WVkgsQENQ0VjRWFksChQWCGxAQ1DRWNFILAwUFghsDBZGyCwwFBYIGYgiophILAKUF"
    "hgGyCwIFBYIbAKYBsgsDZQWCGwNmAbYFlZWRuwAiWwDENjsABSWLAAS7AKUFghsAxDG0uwHlBYIbAeS2G4EABjsAxDY7gFAGJZWWRhWbABK1lZ"
    "I7AAUFhlWVkgZLAWQyNCWS2wBSwgRSCwBCVhZCCwB0NQWLAHI0KwCCNCGyEhWbABYC2wBiwjISMhsAMrIGSxB2JCILAII0KwBkVYG7EBDUNFY7"
    "EBDUOwA2BFY7AFKiEgsAhDIIogirABK7EwBSWwBCZRWGBQG2FSWVgjWSFZILBAU1iwASsbIbBAWSOwAFBYZVktsAcssAlDK7IAAgBDYEItsAgs"
    "sAkjQiMgsAAjQmGwAmJmsAFjsAFgsAcqLbAJLCAgRSCwDkNjuAQAYiCwAFBYsEBgWWawAWNgRLABYC2wCiyyCQ4AQ0VCKiGyAAEAQ2BCLbALLL"
    "AAQyNEsgABAENgQi2wDCwgIEUgsAErI7AAQ7AEJWAgRYojYSBkILAgUFghsAAbsDBQWLAgG7BAWVkjsABQWGVZsAMlI2FERLABYC2wDSwgIEUg"
    "sAErI7AAQ7AEJWAgRYojYSBksCRQWLAAG7BAWSOwAFBYZVmwAyUjYUREsAFgLbAOLCCwACNCsw0MAANFUFghGyMhWSohLbAPLLECAkWwZGFELb"
    "AQLLABYCAgsA9DSrAAUFggsA8jQlmwEENKsABSWCCwECNCWS2wESwgsBBiZrABYyC4BABjiiNhsBFDYCCKYCCwESNCIy2wEixLVFixBGREWSSw"
    "DWUjeC2wEyxLUVhLU1ixBGREWRshWSSwE2UjeC2wFCyxABJDVVixEhJDsAFhQrARK1mwAEOwAiVCsQ8CJUKxEAIlQrABFiMgsAMlUFixAQBDYL"
    "AEJUKKiiCKI2GwECohI7ABYSCKI2GwECohG7EBAENgsAIlQrACJWGwECohWbAPQ0ewEENHYLACYiCwAFBYsEBgWWawAWMgsA5DY7gEAGIgsABQ"
    "WLBAYFlmsAFjYLEAABMjRLABQ7AAPrIBAQFDYEItsBUsALEAAkVUWLASI0IgRbAOI0KwDSOwA2BCIGC3GBgBABEAEwBCQkKKYCCwFCNCsAFhsR"
    "QIK7CLKxsiWS2wFiyxABUrLbAXLLEBFSstsBgssQIVKy2wGSyxAxUrLbAaLLEEFSstsBsssQUVKy2wHCyxBhUrLbAdLLEHFSstsB4ssQgVKy2w"
    "HyyxCRUrLbArLCMgsBBiZrABY7AGYEtUWCMgLrABXRshIVktsCwsIyCwEGJmsAFjsBZgS1RYIyAusAFxGyEhWS2wLSwjILAQYmawAWOwJmBLVF"
    "gjIC6wAXIbISFZLbAgLACwDyuxAAJFVFiwEiNCIEWwDiNCsA0jsANgQiBgsAFhtRgYAQARAEJCimCxFAgrsIsrGyJZLbAhLLEAICstsCIssQEg"
    "Ky2wIyyxAiArLbAkLLEDICstsCUssQQgKy2wJiyxBSArLbAnLLEGICstsCgssQcgKy2wKSyxCCArLbAqLLEJICstsC4sIDywAWAtsC8sIGCwGG"
    "AgQyOwAWBDsAIlYbABYLAuKiEtsDAssC8rsC8qLbAxLCAgRyAgsA5DY7gEAGIgsABQWLBAYFlmsAFjYCNhOCMgilVYIEcgILAOQ2O4BABiILAA"
    "UFiwQGBZZrABY2AjYTgbIVktsDIsALEAAkVUWLEOBkVCsAEWsDEqsQUBFUVYMFkbIlktsDMsALAPK7EAAkVUWLEOBkVCsAEWsDEqsQUBFUVYMF"
    "kbIlktsDQsIDWwAWAtsDUsALEOBkVCsAFFY7gEAGIgsABQWLBAYFlmsAFjsAErsA5DY7gEAGIgsABQWLBAYFlmsAFjsAErsAAWtAAAAAAARD4j"
    "OLE0ARUqIS2wNiwgPCBHILAOQ2O4BABiILAAUFiwQGBZZrABY2CwAENhOC2wNywuFzwtsDgsIDwgRyCwDkNjuAQAYiCwAFBYsEBgWWawAWNgsA"
    "BDYbABQ2M4LbA5LLECABYlIC4gR7AAI0KwAiVJiopHI0cjYSBYYhshWbABI0KyOAEBFRQqLbA6LLAAFrAXI0KwBCWwBCVHI0cjYbEMAEKwC0Mr"
    "ZYouIyAgPIo4LbA7LLAAFrAXI0KwBCWwBCUgLkcjRyNhILAGI0KxDABCsAtDKyCwYFBYILBAUVizBCAFIBuzBCYFGllCQiMgsApDIIojRyNHI2"
    "EjRmCwBkOwAmIgsABQWLBAYFlmsAFjYCCwASsgiophILAEQ2BkI7AFQ2FkUFiwBENhG7AFQ2BZsAMlsAJiILAAUFiwQGBZZrABY2EjICCwBCYj"
    "RmE4GyOwCkNGsAIlsApDRyNHI2FgILAGQ7ACYiCwAFBYsEBgWWawAWNgIyCwASsjsAZDYLABK7AFJWGwBSWwAmIgsABQWLBAYFlmsAFjsAQmYS"
    "CwBCVgZCOwAyVgZFBYIRsjIVkjICCwBCYjRmE4WS2wPCywABawFyNCICAgsAUmIC5HI0cjYSM8OC2wPSywABawFyNCILAKI0IgICBGI0ewASsj"
    "YTgtsD4ssAAWsBcjQrADJbACJUcjRyNhsABUWC4gPCMhG7ACJbACJUcjRyNhILAFJbAEJUcjRyNhsAYlsAUlSbACJWG5CAAIAGNjIyBYYhshWW"
    "O4BABiILAAUFiwQGBZZrABY2AjLiMgIDyKOCMhWS2wPyywABawFyNCILAKQyAuRyNHI2EgYLAgYGawAmIgsABQWLBAYFlmsAFjIyAgPIo4LbBA"
    "LCMgLkawAiVGsBdDWFAbUllYIDxZLrEwARQrLbBBLCMgLkawAiVGsBdDWFIbUFlYIDxZLrEwARQrLbBCLCMgLkawAiVGsBdDWFAbUllYIDxZIy"
    "AuRrACJUawF0NYUhtQWVggPFkusTABFCstsEMssDorIyAuRrACJUawF0NYUBtSWVggPFkusTABFCstsEQssDsriiAgPLAGI0KKOCMgLkawAiVG"
    "sBdDWFAbUllYIDxZLrEwARQrsAZDLrAwKy2wRSywABawBCWwBCYgICBGI0dhsAwjQi5HI0cjYbALQysjIDwgLiM4sTABFCstsEYssQoEJUKwAB"
    "awBCWwBCUgLkcjRyNhILAGI0KxDABCsAtDKyCwYFBYILBAUVizBCAFIBuzBCYFGllCQiMgR7AGQ7ACYiCwAFBYsEBgWWawAWNgILABKyCKimEg"
    "sARDYGQjsAVDYWRQWLAEQ2EbsAVDYFmwAyWwAmIgsABQWLBAYFlmsAFjYbACJUZhOCMgPCM4GyEgIEYjR7ABKyNhOCFZsTABFCstsEcssQA6Ky"
    "6xMAEUKy2wSCyxADsrISMgIDywBiNCIzixMAEUK7AGQy6wMCstsEkssAAVIEewACNCsgABARUUEy6wNiotsEossAAVIEewACNCsgABARUUEy6w"
    "NiotsEsssQABFBOwNyotsEwssDkqLbBNLLAAFkUjIC4gRoojYTixMAEUKy2wTiywCiNCsE0rLbBPLLIAAEYrLbBQLLIAAUYrLbBRLLIBAEYrLb"
    "BSLLIBAUYrLbBTLLIAAEcrLbBULLIAAUcrLbBVLLIBAEcrLbBWLLIBAUcrLbBXLLMAAABDKy2wWCyzAAEAQystsFksswEAAEMrLbBaLLMBAQBD"
    "Ky2wWyyzAAABQystsFwsswABAUMrLbBdLLMBAAFDKy2wXiyzAQEBQystsF8ssgAARSstsGAssgABRSstsGEssgEARSstsGIssgEBRSstsGMssg"
    "AASCstsGQssgABSCstsGUssgEASCstsGYssgEBSCstsGcsswAAAEQrLbBoLLMAAQBEKy2waSyzAQAARCstsGosswEBAEQrLbBrLLMAAAFEKy2w"
    "bCyzAAEBRCstsG0sswEAAUQrLbBuLLMBAQFEKy2wbyyxADwrLrEwARQrLbBwLLEAPCuwQCstsHEssQA8K7BBKy2wciywABaxADwrsEIrLbBzLL"
    "EBPCuwQCstsHQssQE8K7BBKy2wdSywABaxATwrsEIrLbB2LLEAPSsusTABFCstsHcssQA9K7BAKy2weCyxAD0rsEErLbB5LLEAPSuwQistsHos"
    "sQE9K7BAKy2weyyxAT0rsEErLbB8LLEBPSuwQistsH0ssQA+Ky6xMAEUKy2wfiyxAD4rsEArLbB/LLEAPiuwQSstsIAssQA+K7BCKy2wgSyxAT"
    "4rsEArLbCCLLEBPiuwQSstsIMssQE+K7BCKy2whCyxAD8rLrEwARQrLbCFLLEAPyuwQCstsIYssQA/K7BBKy2whyyxAD8rsEIrLbCILLEBPyuw"
    "QCstsIkssQE/K7BBKy2wiiyxAT8rsEIrLbCLLLILAANFUFiwBhuyBAIDRVgjIRshWVlCK7AIZbADJFB4sQUBFUVYMFktAEu4AMhSWLEBAY5ZsA"
    "G5CAAIAGNwsQAHQrQAKxsDACqxAAdCtzAEIAgSBwMKKrEAB0K3NAIoBhkFAwoqsQAKQrwMQAhABMAAAwALKrEADUK8AEAAQABAAAMACyq5AAMA"
    "AESxJAGIUViwQIhYuQADAGREsSgBiFFYuAgAiFi5AAMAAERZG7EnAYhRWLoIgAABBECIY1RYuQADAABEWVlZWVm3MgIiBhQFAw4quAH/hbAEjb"
    "ECAESzBWQGAEREAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAGAAYABgAGAKoAAAB8AAA/14CqAAAAfAAAP9eAFoAWgBKAEoC"
    "nAAAApwB8AAA/18CqP/0AssB+P/0/18AGAAYABgAGAMSAZMDEgGNAAAARABEAEQARABEAI4AtAD2AVwBkAHqAkoCbgLeAzgDZgO8BAQEQARuBJ"
    "gFCgU2BWAFkgXABd4GDAY0BnwGuAcSB1gHvAfeCA4IMghiCJAIuAjkCVQJugoCCmwKwAsKC4oLwgwODGYMkgy6DRwNZA2wDhQOqg7oD0QPfg/K"
    "D+4QHhBIEHwQqBDSEPwRMBFaEaAR7hIYEkISbhK0EvYTOhNkE5wTyBQWFPIVFBU2FVIVshXmFggWmBa4FwAXOBd2F9YYCBhcGJAYthkiGUgZih"
    "m+GiIakhtSG2gblBuoHAgcwBz+HUAdZB2AHaQdzB3sHhYeTB5yHsgfQB/oIH4gmCC+IOQhECE4IWQhgCGkIcAiEiIsInoiwCMII1Yj1CRIJIok"
    "tCVEJYQmDiaaJxInVifSKCwolCkGKTQpYil8KbIpzinoKg4qPCqqKv4rWCu+K+IsCCw+LHwsxiziLP4tRi2eLc4uBi52LuAvHi/KMDowiDCkMR"
    "oxsDI4MkQyVjJoMnoyhjKSMqQysDK8Msgy1DLgMuwy+DMEMxAzHDMoMzQzRjNSM14zajN2M4IzjjOaM6wzuDPEM9Az3DPuM/o0BjQSNCQ0NjRC"
    "NE40WjRsNHg0hDSQNJw0qDS0NMA0zDTYNOQ08DT8NQg1GjUmNTg1SjVWNaI1qjXqNfI1+jYCNgo2EjYaNiI2KjY8Nkg2VDZgNnI2fjaQNpw2qD"
    "c2N0g3VDdmN3I3hDeQN5w3qDe0N8A30jfeN+o39jgIOBQ4JjgyOEQ4UDhcOMw42DjkOPY5AjkOORo5LDk4OXo5wjnUOeA58jn+OhI6HjoqOjw6"
    "TjpgOnI6fjqKOpY6ojq0OsA6yDtIO1o7bDt4O4Q7kDuiO647ujvGO9I73jvqPBw8Rjx6PIg8uDziPRI9ID2MPbQ92D4GPkY+VD5+Pow+/D8uP1"
    "g/fj+8P8o/6EAIQBZAgkDQQSRBakF4QYRBoEGsQbhBxEIOQhwABQAyAAAB3QK8AAMABgAJAAwADwA2QDMPDAsKCQgHBwMCAUwAAAACAwACZwAD"
    "AQEDVwADAwFfBAEBAwFPAAAODQYFAAMAAxEFBhcrMxEhEQMTIQERAwMTAxMhAzIBq9a6/o0Be7XNtLQIAXK5Arz9RAFzATX9hwJd/tL+0wEtAS"
    "z9iwE0AAAAAAMAPP/0AkwCqAALABMAHAA1QDIXFhMDAwIBTAACAgFhAAEBKE0FAQMDAGEEAQAAKQBOFRQBABQcFRwSEAcFAAsBCwYIFisFIiY1"
    "NDYzMhYVFAY3NjU0JiMiBxMyNwEGBhUUFgFEgYeHgYGHhxsRVVhBKmtFKv74CgpVDLOop7Kyp6izyjxVg4wo/ggtAXsfTCyDjgABACoAAAEwAp"
    "wACQAjQCAAAQAAAwEAZwACAiJNBAEDAyMDTgAAAAkACRMREQUIGSszESM1MjY2NzMR3LIwUz0OOAH4Qw4qKf1kAAAAAQAiAAACAwKoABoAMEAt"
    "DAsCAgABAQMCAkwAAAABYQABAShNAAICA18EAQMDIwNOAAAAGgAaGCUnBQgZKzM1PgI1NCYjIgYHJzY2MzIWFhUUDgIHIRUidqdZQjsvUQxUEn"
    "hYPl83OGJ+RgFwS1eSfzs0QDM9GElVKU44Om9pZzNNAAAAAQAq//QCAgKoAC4AREBBHh0CAwQoAQIDBQQCAQIDTAADAAIBAwJpAAQEBWEABQUo"
    "TQABAQBhBgEAACkATgEAIiAbGRMSEQ8JBwAuAS4HCBYrBSImJic3FhYzMjY1NC4DIzUyPgI1NCYjIgYHJzY2MzIWFhUUBgcWFhUUBgYBEENfOA"
    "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"
    "MYGyYmGgwNogAAAgA1/3oBWQB1AA0AGwAxQC4PAQIBAAFMAgEAAQEAWQIBAAABXwUDBAMBAAFPDg4AAA4bDhsWFAANAA0mBggXKxc3JiY1NDYz"
    "MhYVFAcHMzcmJjU0NjMyFhUUBwc8LxcfJhobJgU+bC8XHyYbGyUFPYZ7BCMYGyYmGgwNonsEIxgbJiYaDA2iAAEAKAAAAfUCnAALAClAJgACAi"
    "JNBAEAAAFfAwEBASVNBgEFBSMFTgAAAAsACxERERERBwgbKzMRIzUzNTMVMxUjEea+vlG+vgGgUKysUP5gAAAAAAEAKAAAAfUCnAATADdANAcB"
    "AQgBAAkBAGcABAQiTQYBAgIDXwUBAwMlTQoBCQkjCU4AAAATABMRERERERERERELCB8rMzUjNTM1IzUzNTMVMxUjFTMVIxXmvr6+vlG+vr6+rE"
    "+lUKysUKVPrAAAAAABADUAWAGBAaQADwAfQBwAAQAAAVkAAQEAYQIBAAEAUQEACQcADwEPAwgWKzciJiY1NDY2MzIWFhUUBgbbLkstLUsuLkst"
    "LUtYLUwtLkstLUsuLUwtAAAAAwA1//QCgwB1AAsAFwAjADBALQUDAgEBAGEIBAcCBgUAACkAThkYDQwBAB8dGCMZIxMRDBcNFwcFAAsBCwkIFi"
    "sFIiY1NDYzMhYVFAYhIiY1NDYzMhYVFAYzIiY1NDYzMhYVFAYCQxsmJhsaJib+GBomJhobJibMGyUlGxsmJgwmGhsmJhsaJiYaGyYmGxomJhob"
    "JiYbGiYAAAAABwAm//QFCgKoAA8AEwAfAC8APwBLAFcAtUuwFVBYQDIQAQQOAQALBABpCQEHDQELCgcLagAFBQFhAgEBAShNFAwTAwoKA2ESCB"
    "EGDwUDAyMDThtAOhABBA4BAAsEAGkJAQcNAQsKBwtqAAICIk0ABQUBYQABAShNDwEDAyNNFAwTAwoKBmESCBEDBgYpBk5ZQDtNTEFAMTAhIBUU"
    "EBABAFNRTFdNV0dFQEtBSzk3MD8xPyknIC8hLxsZFB8VHxATEBMSEQkHAA8BDxUIFisTIiYmNTQ2NjMyFhYVFAYGAwEzAQMyNjU0JiMiBhUUFg"
    "EiJiY1NDY2MzIWFhUUBgYhIiYmNTQ2NjMyFhYVFAYGJTI2NTQmIyIGFRQWITI2NTQmIyIGFRQW3DJTMTFTMjJSMTFSVAHUWP4sNiw/PywsQEAC"
    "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"
    "kCJgApAAAABgFYZwAAAP//ACb/9AHbAwkCJgApAAAABwFoAJoAAP//ACb/9AHbAsMCJgApAAAABwFMANgAAP//ADL/SwJqAqgCJgARAAAABwFU"
    "AQMAAP//ACb/SwHTAfgCJgArAAAABwFUALUAAP//AEwAAAIRA2ACJgATAAAABwFfALYAAP//AEwAAAIRA2ACJgATAAAABwFNAPYAAP//AEwAAA"
    "IRA2MCJgATAAAABwFWAI4AAP//AEwAAAIRA08CJgATAAABBwCSAFsAlgAIsQECsJawNSsAAP//ACb/9AICAsMCJgAtAAAABwFeAK0AAP//ACb/"
    "9AICAsMCJgAtAAAABwFMAOoAAP//ACb/9AICArcCJgAtAAAABgFVdwAAAP//ACb/9AICArkCJgAtAAAABgFYeQAAAP//AEIAAAFcA2ACJgAXAA"
    "AABgFfVQAAAP//AEIAAAFcA2ACJgAXAAAABwFNAJUAAP//AC0AAAFwA2MCJgAXAAAABgFWLQAAAP//AC8AAAFuA08CJgAXAAABBwCS//oAlgAI"
    "sQECsJawNSsAAP//ABoAAADGAsMCJgFiAAAABgFeGgAAAP//AC0AAAD5AsMCJgFiAAAABgFMVwAAAP///+QAAAEnArcCJgFiAAAABgFV5AAAAP"
    "///+YAAAElArkCJgFiAAAABgFY5gAAAP//AEwAAAJlA1UCJgAcAAABBwCrAJAArAAIsQEBsKywNSsAAP//ADL/9AKlA2ACJgAdAAAABwFfAPIA"
    "AP//ADL/9AKlA2ACJgAdAAAABwFNATIAAP//ADL/9AKlA2MCJgAdAAAABwFWAMoAAP//ADL/9AKlA1UCJgAdAAABBwCrAJIArAAIsQIBsKywNS"
    "sAAP//ADL/9AKlA08CJgAdAAABBwCSAJcAlgAIsQICsJawNSsAAP//AEz/9AJmA2ACJgAjAAAABwFfAN8AAP//AEz/9AJmA2ACJgAjAAAABwFN"
    "AR8AAP//AEz/9AJmA2MCJgAjAAAABwFWALcAAP//AEz/9AJmA08CJgAjAAABBwCSAIQAlgAIsQECsJawNSsAAP//AAoAAAJJA2ACJgAnAAAABw"
    "FNAPAAAP//AEYAAAHeAqkCJgA2AAAABgFvewAAAP//ACb/9AICAsMCJgA3AAAABwFeAKgAAP//ACb/9AICAsMCJgA3AAAABwFMAOUAAP//ACb/"
    "9AICArcCJgA3AAAABgFVcgAAAP//ACb/9AICAqkCJgA3AAAABgFvbwAAAP//ACb/9AICArkCJgA3AAAABgFYdAAAAP//AET/9AHSAsMCJgA9AA"
    "AABwFeAJ8AAP//AET/9AHSAsMCJgA9AAAABwFMANwAAP//AET/9AHSArcCJgA9AAAABgFVaQAAAP//AET/9AHSArkCJgA9AAAABgFYawAAAP//"
    "AAD/XwGtAsMCJgBBAAAABwFMAK0AAP//AAD/XwGtArkCJgBBAAAABgFYPAAAAP//ACj/9AIsA10CJgAhAAABBwBEAFMArAAIsQEBsKywNSsAAP"
    "//AB//9AG5ArECJgA7AAAABgFRTgAAAP//AAoAAAJJA08CJgAnAAABBwCSAFUAlgAIsQECsJawNSsAAP//ACwAAAIzA10CJgAoAAABBwBEAFkA"
    "rAAIsQEBsKywNSsAAP//ACgAAAGuArECJgBCAAAABgFRSwAAAAACABQAAAKWApwAEAAhADdANAYBAQcBAAQBAGcABQUCXwACAiJNAAQEA18IAQ"
    "MDIwNOAAAhIB8eHRsTEQAQAA8hEREJCBkrMxEjNTMRMzIeAhUUDgIjJzMyPgI1NC4CIyMVMxUjc19ftlCFYjY2YoVQWFY0YU0tLU1hNFaMjAEv"
    "UAEdIUyBX2CBTSFPETNnVVVlMxHOUAAA//8AOP/0AkgCqAAGAAX8AAABAG0AAAISApwADQBQS7AqUFhAGgACAAEAAgFnAAMDFE0EAQAABV8GAQ"
    "UFFQVOG0AaAAMCA4UAAgABAAIBZwQBAAAFXwYBBQUVBU5ZQA4AAAANAA0RExEREQcHGyszNTMRIzUyNjY3MxEzFW2ysjBSPQ44oE0Bq0MOKin9"
    "sU0A//8ATwAAAjACqAAGAActAP//AFT/9AIsAqgABgAIKgD//wAzAAACTQKcAAYACQ0A//8AVv/0AikCnAAGAAogAP//AFH/9AIvAqgABgALFQ"
    "D//wBZAAACJgKcAAYADEoA//8ASP/0AjcCqAAGAA0MAP//AFEAAAIvAqcABgAOFQD//wAKAAACaANdAiYADwAAAQcARQBxAKwACLECAbCssDUr"
    "AAD//wAm//QB2wKxAiYAKQAAAAYBTnQAAAD//wAK/1MCaAKdAiYADwAAAAcBZwHKAAD//wAm/1MB2wH4AiYAKQAAAAcBZgE+AAD//wBMAAACEQ"
    "M9AiYAEwAAAQcAWwBxAKEACLEBAbChsDUrAAD//wAm//QCAgKcAiYALQAAAAcBYwCPAAD//wBMAAACEQNmAiYAEwAAAQcARgDFAKwACLEBAbCs"
    "sDUrAAD//wAm//QCAgK6AiYALQAAAAcBWgDjAAD//wBM/1MCEQKcAiYAEwAAAAcBZwFdAAAAAgAm/1MCAgH4ACoAMwCDQA8WFQIDAiEBBAAiAQ"
    "UEA0xLsClQWEAoAAYAAgMGAmcABwcBYQABAStNAAMDAGEIAQAAKU0ABAQFYQAFBScFThtAJQAGAAIDBgJnAAQABQQFZQAHBwFhAAEBK00AAwMA"
    "YQgBAAApAE5ZQBcBADEvLCslIx8dExEODQkHACoBKgkIFisFIiYmNTQ2NjMyHgIHIR4CMzI2NxcGBwYGFRQWMzI2NxUGIyImNTQ2NwMhNCYmIy"
    "IGBgEZTmw5QG1EO1o7GwT+ggIzRh4qORFRHzggIxwVCRMKIh0tMRENmwEkIz8sJUIrDEV1SU9zPy9PZDU+SB0bFhgyGhIoFxgVBAQ2DDMlFiUO"
    "ATAjQCkcPv//AEwAAAIRA10CJgATAAABBwBEAFkArAAIsQEBsKywNSsAAP//ACb/9AICArECJgAtAAAABgFRdwAAAP//ADL/9AKlA3ACJgAdAA"
    "ABBwCqAMUArAAIsQICsKywNSsAAP//ACb/9AICAsQCJgA3AAAABwFgAKIAAP//AEIAAAFcAz0CJgAXAAABBwBbABAAoQAIsQEBsKGwNSsAAP//"
    "//wAAAEQApwCJgFiAAAABgFj/AAAAP//AEL/UwFcApwCJgAXAAAABgFndAAAAP//ACL/UwDbAssCJgAxAAAABgBI7QAAAP//ADL/9AJqA2ACJg"
    "ARAAAABwFNAScAAP//ACb/9AHTAsMCJgArAAAABwFMAOQAAP//ADL/9AJqA2YCJgARAAABBwBGAPYArAAIsQEBsKywNSsAAP//ACb/9AHTAroC"
    "JgArAAAABwFaAN0AAP//ACj/9AIsA2ACJgAhAAAABwFNAPAAAP//AB//9AG5AsMCJgA7AAAABwFMAMEAAP//AEz/9AJmAz0CJgAjAAABBwBbAJ"
    "oAoQAIsQEBsKGwNSsAAP//AET/9AHSApwCJgA9AAAABwFjAIEAAP//AEz/9AJmA3gCJgAjAAABBwBHAN0AbwAIsQECsG+wNSsAAP//AET/9AHS"
    "AwkCJgA9AAAABwFoAJ4AAP//AEz/9AJmA3ACJgAjAAABBwCqALIArAAIsQECsKywNSsAAP//AET/9AHSAsQCJgA9AAAABwFgAJkAAP//AEz/Uw"
    "JmApwCJgAjAAAABwFnAQ4AAAABAET/UwHSAfEAJgBrQBMkAQIBIxECAAIaAQQAGwEFBARMS7ApUFhAHAMBAQElTQACAgBhBgEAAClNAAQEBWIA"
    "BQUnBU4bQBkABAAFBAVmAwEBASVNAAICAGEGAQAAKQBOWUATAQAeHBgWEA8MCgYFACYBJgcIFisXIiYmNREzERQWFjMyNjURMxEGBhUUFjMyNj"
    "cVBiMiJjU0NjcnBgbjOkYfVA4tLTtDVDMkHBUJEwoiHS0xMSwUFUgMMVc4AT3+3CZCJ1NPARH+DxMlExQUBAQ2DDIgJTIIRCQwAAAA//8ATAAA"
    "AmUDYAImABwAAAAHAU0BMAAA//8ARgAAAd4CwwImADYAAAAHAUwA8QAA//8ATAAAAmUDXQImABwAAAEHAEQAkwCsAAixAQGwrLA1KwAA//8ARg"
    "AAAd4CsQImADYAAAAGAVF+AAAA//8ALAAAAjMDYAImACgAAAAHAU0A9gAA//8AKAAAAa4CwwImAEIAAAAHAUwAvgAA//8ALAAAAjMDZgImACgA"
    "AAEHAEYAxQCsAAixAQGwrLA1KwAA//8AKAAAAa4CugImAEIAAAAHAVoAtwAAAAIACgAAArwCnAATABcAO0A4BQMCAQsGAgAKAQBnAAoACAcKCG"
    "cEAQICIk0MCQIHByMHTgAAFxYVFAATABMRERERERERERENCB8rMxEjNTM1MxUhNTMVMxUjESMRIRERITUhVkxMXgFeXkxMXv6iAV7+ogH4TVdX"
    "V1dN/ggBL/7RAYB4AAEAFAAAAgECnAAcADtAOAsBBgcBTAMBAQQBAAUBAGcAAgIiTQAHBwVhAAUFK00JCAIGBiMGTgAAABwAHCQTIxERERERCg"
    "geKzMRIzUzNTMVMxUjFTY2MzIWFREjETQmJiMiBhURaVVVVKCgFUw/WkpUDi8wPUYCJEM1NUN/IzBpVf7GASEmQShTUP7zAAAA//8AMv/0AoID"
    "XQImABUAAAEHAEUAnwCsAAixAQGwrLA1KwAA//8AJv9AAeoCsQImAC8AAAAGAU55AAAA//8AMv/0AoIDZgImABUAAAEHAEYA/ACsAAixAQGwrL"
    "A1KwAA//8AJv9AAeoCugImAC8AAAAHAVoA1gAA//8AJv9AAeoDBQImAC8AAAEPAVcBlQILwAAACbECAbgCC7A1KwAAAP//AEz/BgIRApwCJgAa"
    "AAAABwFXANcAAP//ADf/BgDgApsCJgA0AAAABgFXNwAAAP//AAoAAAIkA10CJgAiAAABBwBEAEAArAAIsQEBsKywNSsAAP//AEYAAAEpAqUCJg"
    "A0AAABBwFSALH//wAJsQEBuP//sDUrAP//AEwAAAIRAqcCJgAaAAABBwFSASEAAQAIsQEBsAGwNSsAAP//ABQAAAFUAtwCJgA8AAABBwFSANwA"
    "NgAIsQEBsDawNSsAAP//AEz/BgJlApwCJgAcAAAABwFXAN0AAP//AEb/BgHeAfgCJgA2AAAABwFXAKcAAP//AEwAAAJMA2ACJgAgAAAABwFNAP"
    "UAAP//AEYAAAFPAsMCJgA6AAAABwFMAJgAAP//AEwAAAJMA10CJgAgAAABBwBEAFgArAAIsQIBsKywNSsAAP//ACUAAAFoArECJgA6AAAABgFR"
    "JQAAAP//ABQAAAKWApwCBgD4AAAAAgAm//QCQgKcAB0AKQCHthsLAggJAUxLsBVQWEAnBQEDBgECAQMCaAAEBCJNAAkJAWEAAQErTQsBCAgAYQ"
    "cKAgAAKQBOG0ArBQEDBgECAQMCaAAEBCJNAAkJAWEAAQErTQAHByNNCwEICABhCgEAACkATllAHx8eAQAlIx4pHykaGRUUExIREA8ODQwJBwAd"
    "AR0MCBYrFyImJjU0NjYzMhYXNSM1MzUzFTMVIxEUFhcjJwYGJzI2NTQmIyIGFRQW+zhiOztiODtQFqOjVFJSBA1PFhZQJUBNTUBATU0MPXNSUn"
    "M9LyeCQzU1Q/6XGWFBSygvSGJYWWFhWVhiAAAA//8ATAAAAm8DXQImABIAAAEHAEQAcACsAAixAgGwrLA1KwAA//8AJv/0AoECpQAmACwAAAEH"
    "AVICCf//AAmxAgG4//+wNSsA//8ATP8GAmkCnAImABkAAAAHAVcA4AAA//8ARv8GAeACnAImADMAAAAHAVcAoQAA//8AMv8GAoICqAImABUAAA"
    "AHAVcBCQAA//8AMv/0AmoDXQImABEAAAEHAEQAigCsAAixAQGwrLA1KwAA//8AJv/0AdMCsQImACsAAAAGAVFxAAAA//8AKP9LAiwCqAImACEA"
    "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"
    "cGABIBEgQHFisXIiY1NDY3MwYGFRQWMzI2NxUGXi0xJhNkKi0cFQkTCiKtMiAkLQoPIRoVFAQENgwAAAIAAAIvANoDCQANABkAObEGZERALgAB"
    "AAMCAQNpBQECAAACWQUBAgIAYQQBAAIAUQ8OAQAVEw4ZDxkJBwANAQ0GCBYrsQYARBMiJiY1NDY2MzIWFRQGJzI2NTQmIyIGFRQWbx8yHh4yHy"
    "49PTAWHh4WFh4eAi8eMh0eMR5BLCxBOh4VFR4eFRUeAAD//wAAAp4A2gN4AQYAR/FvAAixAAKwb7A1KwAA//8AH/8GAbkB+QImADsAAAAHAVcA"
    "jAAAAAEAJgDQATYBIQADAB5AGwAAAQEAVwAAAAFfAgEBAAFPAAAAAwADEQMIFys3NSEVJgEQ0FFRAAD//wAU/0sBHAJtAiYAPAAAAAYBVF4AAA"
    "D//wAU/wYBHAJtAiYAPAAAAAYBV10AAAD//wAU/wYBHAJtAiYAPAAAAAYBV10AAAAAAQAAAj8BSQKpABwAObEGZERALgAEAQAEWQUBAwABAAMB"
    "aQAEBABhAgYCAAQAUQEAFxURDw0LCQgHBQAcARwHCBYrsQYARBMiJicmJiMiByM2NjMyFhYzMjY3NjYzMhYVFAYG6BAgFA8bDyUFQQk5KBwoIx"
    "UPEQcGEAcOERosAj8LCggOKTUzFRYMCwsIEwwPIhkA//8AAALrAUkDVQEHAKv/ywCsAAixAAGwrLA1KwAAAA0AogADAAEECQAAAGIAAAADAAEE"
    "CQABACoAYgADAAEECQACAA4AjAADAAEECQADAE4AmgADAAEECQAEADoA6AADAAEECQAFAEYBIgADAAEECQAGADgBaAADAAEECQAIACIBoAADAA"
    "EECQAJAHoBwgADAAEECQALAEICPAADAAEECQAMAC4CfgADAAEECQANASICrAADAAEECQAOADYDzgBDAG8AcAB5AHIAaQBnAGgAdAAgADIAMAAy"
    "ADAAIABCAHIAYQBpAGwAbABlACAASQBuAHMAdABpAHQAdQB0AGUAIABvAGYAIABBAG0AZQByAGkAYwBhACwAIABJAG4AYwAuAEEAdABrAGkAbg"
    "BzAG8AbgAgAEgAeQBwAGUAcgBsAGUAZwBpAGIAbABlAFIAZQBnAHUAbABhAHIAMQAuADAAMAA2ADsATgBPAE4ARQA7AEEAdABrAGkAbgBzAG8A"
    "bgBIAHkAcABlAHIAbABlAGcAaQBiAGwAZQAtAFIAZQBnAHUAbABhAHIAQQB0AGsAaQBuAHMAbwBuACAASAB5AHAAZQByAGwAZQBnAGkAYgBsAG"
    "UAIABSAGUAZwB1AGwAYQByAFYAZQByAHMAaQBvAG4AIAAxAC4AMAAwADYAOwAgAHQAdABmAGEAdQB0AG8AaABpAG4AdAAgACgAdgAxAC4AOAAu"
    "ADMAKQBBAHQAawBpAG4AcwBvAG4ASAB5AHAAZQByAGwAZQBnAGkAYgBsAGUALQBSAGUAZwB1AGwAYQByAEIAcgBhAGkAbABsAGUAIABJAG4Acw"
    "B0AGkAdAB1AHQAZQBFAGwAbABpAG8AdAB0ACAAUwBjAG8AdAB0ACwAIABNAGUAZwBhAG4AIABFAGkAcwB3AGUAcgB0AGgALAAgAEwAaQBuAHUA"
    "cwAgAEIAbwBtAGEAbgAsACAAVABoAGUAbwBkAG8AcgBlACAAUABlAHQAcgBvAHMAawB5AGgAdAB0AHAAcwA6AC8ALwB3AHcAdwAuAEIAcgBhAG"
    "kAbABsAGUASQBuAHMAdABpAHQAdQB0AGUALgBvAHIAZwAvAGgAdAB0AHAAOgAvAC8AaABlAGwAbABvAGEAcABwAGwAaQBlAGQALgBjAG8AbQBU"
    "AGgAaQBzACAARgBvAG4AdAAgAFMAbwBmAHQAdwBhAHIAZQAgAGkAcwAgAGwAaQBjAGUAbgBzAGUAZAAgAHUAbgBkAGUAcgAgAHQAaABlACAAUw"
    "BJAEwAIABPAHAAZQBuACAARgBvAG4AdAAgAEwAaQBjAGUAbgBzAGUALAAgAFYAZQByAHMAaQBvAG4AIAAxAC4AMQAuACAAVABoAGkAcwAgAGwA"
    "aQBjAGUAbgBzAGUAIABpAHMAIABhAHYAYQBpAGwAYQBiAGwAZQAgAHcAaQB0AGgAIABhACAARgBBAFEAIABhAHQAOgAgAGgAdAB0AHAAcwA6AC"
    "8ALwBzAGMAcgBpAHAAdABzAC4AcwBpAGwALgBvAHIAZwAvAE8ARgBMAGgAdAB0AHAAcwA6AC8ALwBzAGMAcgBpAHAAdABzAC4AcwBpAGwALgBv"
    "AHIAZwAvAE8ARgBMAAAAAgAAAAAAAP+yADkAAAAAAAAAAAAAAAAAAAAAAAAAAAFxAAABAgEDAAMBBAATABQAFQAWABcAGAAZABoAGwAcACQAJQ"
    "AmACcAKAApACoAKwAsAC0ALgAvADAAMQAyADMANAA1ADYANwA4ADkAOgA7ADwAPQBEAEUARgBHAEgASQBKAEsATABNAE4ATwBQAFEAUgBTAFQA"
    "VQBWAFcAWABZAFoAWwBcAF0A2ADhANsA3ADdAOAAtgC3AMQAtAC1AMUAggDCAIcAqwDGAL4AvwC8AJ0AqQCkAIoA2gCDAJMBBQEGAI0BBwCIAM"
    "MA3gEIAJ4AqgD1APQA9gAfACAAIQAiACMAHQAeAD4APwBAAEEAQgBDAAQABQAGAAcACAAJAAoACwAMAA0ADgAPABAAEQASAF4AXwBgAGEAowCE"
    "AIUAvQCWAOgAhgCOAIsAogCJAJAApgCcAKcAjwCUAJUAuQCZAO8BCQEKAKUAkgELAQwAmAENAJoAmwDfANkAsgCzAIwBDgDiAOMAoQCRAO0AoA"
    "DqAO4A8AC4ALAAsQDHAK4AYgBjAK0AyQEPARAAagBrAG0AbABuAGkAZABvAMsAZQDIAMoAcQBwAHIAcwDPAMwAzQDOAHUAdAB2AHcAZgDTANAA"
    "0QCvAGcA1gDUANUAaADrAHgAegB5AHsAfQB8AH8AfgCAAIEA7AC6AOQA5QC7AOYA5wDpAREBEgETARQBFQEWARcBGAEZARoBGwEcAR0BHgEfAS"
    "ABIQEiASMBJAElASYBJwEoASkBKgErASwA/QD+AS0BLgEvATABMQEyATMBNAE1ATYBNwE4ATkBOgE7ATwBPQE+AT8BQAFBAUIA+AD5AUMBRAFF"
    "AUYBRwFIAUkBSgFLAUwBTQFOAU8BUAFRAVIBAQFTAVQBVQFWAVcA/wEAAPsA/AFYAVkBWgFbAVwBXQFeAV8BYAFhAWIBYwFkAWUBZgFnAWgBaQ"
    "FqAWsBbAFtAW4BbwFwANcBcQFyAXMBdAF1AXYBdwF4AXkBegF7AXwBfQF+BE5VTEwCQ1IHdW5pMDBBMAd1bmkwMEIyB3VuaTAwQjMHdW5pMDNC"
    "Qwd1bmkwMEI5B3VuaTIyMTUHdW5pMjIxOQd1bmkwM0E5CWVzdGltYXRlZAd1bmkwMzk0B3VuaTIxMTMHQW1hY3JvbgdhbWFjcm9uB3plcm8udG"
    "YGb25lLnRmBnR3by50Zgh0aHJlZS50Zgdmb3VyLnRmB2ZpdmUudGYGc2l4LnRmCHNldmVuLnRmCGVpZ2h0LnRmB25pbmUudGYGQWJyZXZlBmFi"
    "cmV2ZQdBb2dvbmVrB2FvZ29uZWsHRW1hY3JvbgdlbWFjcm9uCkVkb3RhY2NlbnQKZWRvdGFjY2VudAdFb2dvbmVrB2VvZ29uZWsGRWNhcm9uBm"
    "VjYXJvbg1PaHVuZ2FydW1sYXV0DW9odW5nYXJ1bWxhdXQHSW1hY3JvbgdpbWFjcm9uB0lvZ29uZWsHaW9nb25lawpDZG90YWNjZW50CmNkb3Rh"
    "Y2NlbnQGU2FjdXRlBnNhY3V0ZQdVbWFjcm9uB3VtYWNyb24FVXJpbmcFdXJpbmcNVWh1bmdhcnVtbGF1dA11aHVuZ2FydW1sYXV0B1VvZ29uZW"
    "sHdW9nb25lawZOYWN1dGUGbmFjdXRlBk5jYXJvbgZuY2Fyb24GWmFjdXRlBnphY3V0ZQpaZG90YWNjZW50Cnpkb3RhY2NlbnQESGJhcgRoYmFy"
    "Ckdkb3RhY2NlbnQKZ2RvdGFjY2VudAd1bmkwMTIzB3VuaTAxM0IHdW5pMDEzQwZUY2Fyb24GbGNhcm9uBkxjYXJvbgZ0Y2Fyb24HdW5pMDE0NQ"
    "d1bmkwMTQ2BlJhY3V0ZQZyYWN1dGUGUmNhcm9uBnJjYXJvbgZEY3JvYXQGRGNhcm9uBmRjYXJvbgd1bmkwMTM2B3VuaTAxMzcHdW5pMDEyMgd1"
    "bmkwMjE4B3VuaTAxNjIHdW5pMDIxQQlhY3V0ZWNvbWIOYWN1dGVjb21iLmNhc2UHdW5pMDMwNgx1bmkwMzA2LmNhc2UJY2Fyb24uYWx0B3VuaT"
    "AzMEMLdW5pMDMwQy5hbHQMdW5pMDMwQy5jYXNlB3VuaTAzMjcHdW5pMDMwMgx1bmkwMzAyLmNhc2UHdW5pMDMyNgd1bmkwMzA4DHVuaTAzMDgu"
    "Y2FzZQd1bmkwMzA3DHVuaTAzMDcuY2FzZQRFdXJvB3VuaTIwNzQJZ3JhdmVjb21iDmdyYXZlY29tYi5jYXNlB3VuaTAzMEIMdW5pMDMwQi5jYX"
    "NlB3VuaTAzMDQMdW5pMDMwNC5jYXNlB3VuaTAwQjUHdW5pMDMyOAx1bmkwMzI4LmNhc2UHdW5pMDMwQQx1bmkwMzBBLmNhc2UHdW5pMDIxOQd1"
    "bmkwMEFEB3RjZWRpbGwHdW5pMDE2Mwd1bmkwMjFCCXRpbGRlY29tYg50aWxkZWNvbWIuY2FzZQABAAH//wAPAAEAAgAOAAAAAAAAALQAAgAbAA"
    "8ADwABABEAEwABABUAFwABABkAGgABABwAHQABACAAIwABACcAKQABACsALQABAC8AMAABADMANwABADoAPQABAEEAQgABALwA+AABAQMBEwAB"
    "ARUBIQABASMBKwABAS0BPgABAUABSwABAUwBTwADAVEBWwADAV4BYQADAWIBYgABAWMBZAADAWYBaQADAWoBagABAWwBbgABAW8BcAADAAEAAg"
    "AAAAwAAAAUAAEAAgFUAVcAAQAWAUwBTQFOAU8BUQFTAVUBVgFYAVkBWgFbAV4BXwFgAWEBYwFkAWgBaQFvAXAAAQAAAAoALgBWAANERkxUABRn"
    "cmVrABRsYXRuABQABAAAAAD//wADAAAAAQACAANrZXJuABRtYXJrABpta21rACAAAAABAAAAAAABAAEAAAACAAIAAwAEAAoTVh5wHrYAAgAIAA"
    "IACgsWAAEBDAAEAAAAgQHuAfQB+gIAAg4CFAIeAkQCXgp2AmwKtAqQAtYDRAqoA2YDkApACrQEDgSUCtoK4ATeBkwHegpoCtQKmgquCDAK1Ag+"
    "CEQJLgrUCtQJfAsCCl4J2gnsCl4KIgouCigKkAouCi4KQAqaCrQKkAqaCnYKdgp2CnYKdgp2CnYK1ArUCtQK1ArUCtQK1ArUCpAKkAqQCpAKmg"
    "qaCpoKmgqoCqgKqAqoCrQKtAq0CrQKtApoCtQKXgpeCtoLAgpoCrQKdgrUCnYK1AqQCpoKkAqaCpAKmgqQCpoKqAqoCtQK1AraCwIK1ArUCuAK"
    "ygrUCrQKrgq0CsoK1AraCwIK2grgCuALAgACACUABQAHAAAACQAQAAMAEgAVAAsAFwAaAA8AHQAfABMAIQAiABYAJAAnABgAKwArABwALQAwAB"
    "0AMgA2ACEAOgA7ACYAPgBBACgAfwB/ACwAhACEAC0AhgCGAC4AlgCWAC8ArACtADAAsACwADIAtQC2ADMAugDJADUAywDXAEUA3QDhAFIA5gDn"
    "AFcA8QD1AFkA+AD4AF4BAwEOAF8BEQERAGsBEwETAGwBFgEWAG0BGAEaAG4BJAEkAHEBJgEmAHIBNAE1AHMBOQE5AHUBPgFBAHYBRgFLAHoBag"
    "FqAIAAAQAH/+0AAQCAABAAAQAJ//gAAwAK/+0ADv/qAFz/tAABAA7/8AACAAb/6QAH/+0ACQAGABwACf/RAAwAJAAN/9EAUwAfAHwAHwCE/8kA"
    "rP/JAK3/yQAGAAb/5AAM/+0ADv/pAFP/4ABc/+QAfP/gAAMACf/pAAz/7QAN/+kAGgAP/+0AJP/tACb/7QAn/+QAKf/yALX/8gC8/+0Avf/tAL"
    "7/7QC//+0AwP/tAMH/7QDC/+0Aw//yAMT/8gDF//IAxv/yAMf/8gDI//IAyf/yAOb/5AD1/+QBA//tAQT/8gEF/+0BBv/yABsAD//aABj/4AAi"
    "ABcAKf/qAJb/jgC1/+oAvP/aAL3/2gC+/9oAv//aAMD/2gDB/9oAwv/aAMP/6gDE/+oAxf/qAMb/6gDH/+oAyP/qAMn/6gED/9oBBP/qAQX/2g"
    "EG/+oBNAAXAUoAFwFLABcACAAi/+0AJP/kACf/0QDm/9EA9f/RATT/7QFK/+0BS//tAAoAD//kALz/5AC9/+QAvv/kAL//5ADA/+QAwf/kAML/"
    "5AED/+QBBf/kAB8AEf/RABX/0QAd/9EAH//RAD3/1QA+/84AP//OAEH/zgC6/9EAyv/RAN3/0QDe/9EA3//RAOD/0QDh/9EA7f/VAO7/1QDv/9"
    "UA8P/VAPH/zgDy/84BFf/RARf/0QEc/9UBHv/VASD/1QEi/9UBLf/RAS//0QFE/9EBRf/RACEAD/+uABj/vQAm/+MAJ//tACj/7QAp/+QAO//t"
    "ALX/5AC8/64Avf+uAL7/rgC//64AwP+uAMH/rgDC/64Aw//kAMT/5ADF/+QAxv/kAMf/5ADI/+QAyf/kAOb/7QD0/+0A9f/tAPb/7QED/64BBP"
    "/kAQX/rgEG/+QBGv/tAUj/7QFq/+0AEgAPABwAJgATACf/2gBCABMAvAAcAL0AHAC+ABwAvwAcAMAAHADBABwAwgAcAOb/2gD1/9oA9wATAQMA"
    "HAEFABwBKAATASoAEwBbAA//vQAR/+QAFf/kABj/2gAd/+QAH//kACIAJgAkABMAJQATACcAEwAp/9oAK//RACz/0QAt/9EAL//RADX/7QA2/+"
    "0AN//RADn/0QA7/+0Alv+iALL/0QC1/9oAtv/RALr/5AC7/9EAvP+9AL3/vQC+/70Av/+9AMD/vQDB/70Awv+9AMP/2gDE/9oAxf/aAMb/2gDH"
    "/9oAyP/aAMn/2gDK/+QAy//RAND/0QDR/9EA0v/RANP/0QDd/+QA3v/kAN//5ADg/+QA4f/kAOYAEwDn/+0A6P/RAOn/0QDq/9EA6//RAOz/0Q"
    "D0/+0A9QATAQP/vQEE/9oBBf+9AQb/2gEI/9EBCv/RAQz/0QEO/9EBFf/kARb/0QEX/+QBGP/RARr/7QEk/+0BJv/tAS3/5AEu/9EBL//kATD/"
    "0QEx/9EBNAAmATn/7QE//9EBQf/RAUT/5AFF/+QBRv/RAUj/7QFKACYBSwAmAWr/7QBLAA//0QAR/+0AFf/tABj/5AAd/+0AH//tACIAHAAkAB"
    "MAKf/kACv/6QAs/+kALf/pAC//5AA3/+kAOf/pALL/6QC1/+QAtv/pALr/7QC7/+kAvP/RAL3/0QC+/9EAv//RAMD/0QDB/9EAwv/RAMP/5ADE"
    "/+QAxf/kAMb/5ADH/+QAyP/kAMn/5ADK/+0Ay//pAND/6QDR/+kA0v/pANP/6QDd/+0A3v/tAN//7QDg/+0A4f/tAOj/6QDp/+kA6v/pAOv/6Q"
    "Ds/+kBA//RAQT/5AEF/9EBBv/kAQj/6QEK/+kBDP/pAQ7/6QEV/+0BFv/pARf/7QEY/+kBLf/tAS7/5AEv/+0BMP/kATH/5AE0ABwBP//pAUH/"
    "6QFE/+0BRf/tAUb/6QFKABwBSwAcAC0AEf/kABX/5AAd/+QAH//kACn/7QAv/+0APf/kAD7/7QBB/+0Atf/tALr/5ADD/+0AxP/tAMX/7QDG/+"
    "0Ax//tAMj/7QDJ/+0Ayv/kAN3/5ADe/+QA3//kAOD/5ADh/+QA7f/kAO7/5ADv/+QA8P/kAPH/7QDy/+0BBP/tAQb/7QEV/+QBF//kARz/5AEe"
    "/+QBIP/kASL/5AEt/+QBLv/tAS//5AEw/+0BMf/tAUT/5AFF/+QAAwAn/9EA5v/RAPX/0QABADIAGAA6AA8AHAAR/+0AFf/tAB3/7QAf/+0AK/"
    "/xACz/8QAt//EAN//xADn/8QA8//QAsv/xALb/8QC6/+0Au//xALwAHAC9ABwAvgAcAL8AHADAABwAwQAcAMIAHADK/+0Ay//xAND/8QDR//EA"
    "0v/xANP/8QDd/+0A3v/tAN//7QDg/+0A4f/tAOj/8QDp//EA6v/xAOv/8QDs//EBAwAcAQUAHAEI//EBCv/xAQz/8QEO//EBFf/tARb/8QEX/+"
    "0BGP/xAS3/7QEv/+0BN//0AT//8QFB//EBRP/tAUX/7QFG//EBbP/0AW7/9AATACYAEwAx/+0AOAAVAD4ADABBAAwASwAiAE4AIgBSACIAgwAi"
    "AIUAIgDY/+0A2f/tANr/7QDb/+0A8QAMAPIADAES/+0BFP/tAWL/7QAXACUAHAAp//EALgATADwAEAA+ABoAPwAYAEAAFQBBABoAtf/xAMP/8Q"
    "DE//EAxf/xAMb/8QDH//EAyP/xAMn/8QDxABoA8gAaAQT/8QEG//EBNwAQAWwAEAFuABAABAA+ABAAQQAQAPEAEADyABAADQAPABQAJ//tALwA"
    "FAC9ABQAvgAUAL8AFADAABQAwQAUAMIAFADm/+0A9f/tAQMAFAEFABQAAQAMAB8AAQCG/6EABAAG/9EAB//hAAkAHwAM/8kABwAYABwAI//rAC"
    "T/vgAl/9oAJgAcAD//0QBAABwAAgAm/+0ALgAVAAMAGP/HACQAEwBA/+0ABgAj/+QAJP+9ACX/0QA0/+sAP//UAEAAFAACACQAEQAlABIAAwAk"
    "/9oAJf/kACb/7QABAC7/6wABACUAEwAFABf/5AAk/+QAJf/tACb/7QCW/7oAAgAzADMANQAeAAEAJf/kAAEAJf/tAAgAGP+YACQAJgAlABwALg"
    "ATADX/vgA4/8cAOv/HAJb/gwACABgAFQAk/+0AAgMQAAQAAAQgBkYAGAAQAAD/9QAAAAAAAAAAAAAAAAAAAAAAAP/z//L/x/++AAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAP++/7QAAAAAAAD/7QAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/+T/2gAAAAAAAAAA/+0AAAAAAA"
    "D/2v/R/+0AAAAA/9sAAAAT/+gAAAAAAAAAAP/Y/+UAAP++/74AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/7r/2QAAAAAAAP/kAAAAAAAA"
    "AAAAAAAAAAAAAP/kAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAP/a/8gAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAP/rAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/0f+0AAAAAAAAAAAAAP/kAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/7QAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAD/6QAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAP/tAAAAAAAAAAD/7f/IAAAAAAAVAAAAAAAAAAAAAAAAAAD/7QAAAA"
    "AAAAAAABgAAAAAAAAAAAAAAAAAAAAAAAD/5AAAAAAAAP/kAAAAAAAAAAAAAAAAAAAAAP/k/+QAAAAAAAAAAP+q/9r/x/++/8cAAP/a/74AAAAA"
    "AAD/vQAWABMAAAAA/6r/0f+0/77/2gAA/8cAAP/tAAAAAP+rABMAAAAAAAAAAP/rAAAAEv/tAAAAAAAAAAAAAAAA/+0AAP/wAAAAAAAAAAAAAA"
    "AAAAAAAP/kAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAKgAAAAAAAAAAAAD/6wAA/+EAAAAAAAAAAAAAAAAAAAAAAAAA"
    "HAAAAAAAAAAA/9sAAAAcAAD/7QAAAAAAAP/aAAAAAP+Y/6sAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/9H/5AAAAAEAhgAPABEAEgATAB"
    "cAGgAdACAAIgAjACcAKAArAC0ALgAwADUANgA5ADsAPAA9AD4AQQBCAEoASwBNAE4AUgCDAIUAlgCwALUAtgC6ALsAvAC9AL4AvwDAAMEAwgDD"
    "AMQAxQDGAMcAyADJAMoAywDMAM0AzgDPANAA0QDSANMA1ADVANYA1wDdAN4A3wDgAOEA4gDjAOQA5QDmAOcA7QDuAO8A8ADxAPIA9AD1APYA9w"
    "D4AQMBBAEFAQYBBwEIAQkBCgELAQwBDQEOAREBEwEVARYBFwEYARoBHgEgASIBJAEmAScBKAEpASoBNAE1ATcBOQE6ATwBPgE/AUABQQFFAUYB"
    "SAFKAUsBagFsAW4AAgBbAA8ADwAEABEAEQALABIAEgADABMAEwACABcAFwAGABoAGgAWAB0AHQADACAAIAASACIAIgAQACMAIwAKACcAJwARAC"
    "gAKAAPACsAKwAJAC0ALQABAC4ALgAVADkAOQAXADsAOwAHADwAPAAOAD0APQAFAD4APgANAEEAQQANAEIAQgAMAEoASgATAEsASwAIAE0ATQAT"
    "AE4ATgAIAFIAUgAIAIMAgwAIAIUAhQAIAJYAlgACALAAsAAWALUAtQABALYAtgADALoAugACALsAuwABALwAwgAEAMoAygALAMsAywAJAMwAzw"
    "ACANAA0wABANQA1wAGAN0A4QADAOIA5QAKAOYA5gARAO0A8AAFAPEA8gANAPQA9AAHAPUA9QARAPYA9gAPAPcA9wAMAPgA+AADAQMBAwAEAQUB"
    "BQAEAQcBBwACAQgBCAABAQkBCQACAQoBCgABAQsBCwACAQwBDAABAQ0BDQACAQ4BDgABAREBEQAGARMBEwAGARUBFQALARYBFgAJARcBFwALAR"
    "gBGAAJARoBGgAHAR4BHgAFASABIAAFASIBIgAFAScBJwAPASgBKAAMASkBKQAPASoBKgAMATQBNAAQATUBNQAUATcBNwAOAToBOgASATwBPAAS"
    "AT4BPgADAT8BPwAVAUABQAADAUEBQQAUAUUBRQALAUYBRgAJAUgBSAAHAUoBSwAQAWoBagAHAWwBbAAOAW4BbgAOAAIAUgAPAA8ABAARABEAAg"
    "AVABUAAgAdAB0AAgAfAB8AAgAiACIADQAnACcADgAoACgADwApACkAAwArAC0AAQAvAC8ADAAxADEABgA2ADYACAA3ADcAAQA5ADkAAQA7ADsA"
    "BwA8ADwACwA9AD0ABQA+AD4ACgBBAEEACgBCAEIACQCyALIAAQC1ALUAAwC2ALYAAQC6ALoAAgC7ALsAAQC8AMIABADDAMkAAwDKAMoAAgDLAM"
    "sAAQDQANMAAQDYANsABgDdAOEAAgDmAOYADgDnAOcACADoAOwAAQDtAPAABQDxAPIACgD0APQABwD1APUADgD2APYADwD3APcACQEDAQMABAEE"
    "AQQAAwEFAQUABAEGAQYAAwEIAQgAAQEKAQoAAQEMAQwAAQEOAQ4AAQESARIABgEUARQABgEVARUAAgEWARYAAQEXARcAAgEYARgAAQEaARoABw"
    "EcARwABQEeAR4ABQEgASAABQEiASIABQEkASQACAEmASYACAEoASgACQEqASoACQEtAS0AAgEuAS4ADAEvAS8AAgEwATEADAE0ATQADQE3ATcA"
    "CwE5ATkACAE/AT8AAQFBAUEAAQFEAUUAAgFGAUYAAQFIAUgABwFKAUsADQFiAWIABgFqAWoABwFsAWwACwFuAW4ACwAEAAAAAQAIAAEADAA0AA"
    "QAtgEwAAIABgFMAU8AAAFRAVsABAFeAWEADwFjAWQAEwFmAWkAFQFvAXAAGQACABUADwAPAAAAEQATAAEAFQAXAAQAGQAaAAcAHAAdAAkAIAAj"
    "AAsAJwApAA8AKwAtABIALwAwABUAMwA3ABcAOgA9ABwAQQBCACAAvAD4ACIBAwETAF8BFQEhAHABIwErAH0BLQE+AIYBQAFLAJgBYgFiAKQBag"
    "FqAKUBbAFuAKYAGwAAC0IAAAtIAAALTgAAC1QAAAtaAAEAbgAAC2AAAgqEAAALWgAAC2AAAgqKAAALZgAAC2wAAAtyAAALeAAAC34AAAuEAAAL"
    "igAAC5AAAAuWAAAMPAADAHQAAwB0AAALnAAAC6IAAAuoAAALrgABAAACmwABAJ0AAACpBwYAAAcMBxIF7AAACXwAAAVKAAAJOgAABzwAAAdOB1"
    "QJagAACIwAAAgUAAAIIAAAB6IAAAeoB64JUgAABVAAAAjUCNoI4AAACOwAAAg+AAAFVgdsB3IHeAVcAAAJFgAACZoAAAfSAAAJpgAACLwAAAgU"
    "CBoIIAgmCZoAAAfSAAAHPAAACGIAAAcYAAAHHgckBfgAAAmIAAAJQAlGCUwAAAdCAAAJiAdgCJ4AAAiYAAAFYgAAB64AAAleAAAFaAAACMIIyA"
    "jOAAAFbgAABXQAAAj4AAAISgAABXoHhAeKB5AFgAAACSIAAAnEAAAIbgAACuAJ1gjmAAAFhggCCAgIDgWMAAAG3AAABZIAAAhuAAAFmAAABwwH"
    "EgWeAAAHDAcSBaQAAAcMBxIFqgAABwwHEgWwAAAHDAcSBbYAAAcMBxIFvAAABwwHEgXCAAAHHgckBcgAAAceByQFzgAABx4HJAXUAAAHHgckBd"
    "oAAAceByQF4AAABx4HJAXmAAAHHgckBewAAAXyAAAF+AAABf4AAAYEAAAHTgdUCFAAAAdOB1QGCgAAB04HVAYQAAAHTgdUBtAAAAmIB2AGFgAA"
    "CYgHYAYcAAAJiAdgBiIAAAmIB2AGKAAAB6gHrgYuAAAHqAeuBjQAAAeoB64GOgAAB6gHrgZAAAAJuAm+BkYAAAm4Cb4GTAAACbgJvgZSAAAJuA"
    "m+BlgAAAg+AAAGXgdsB3IHeAZkB2wHcgd4BmoHbAdyB3gGcAdsB3IHeAZ2B2wHcgd4BnwIGgggCCYGgggaCCAIJgaICBoIIAgmBo4IGgggCCYH"
    "zAAAB9IAAAaUAAAISgAABpoHhAeKB5AGoAeEB4oHkAamB4QHigeQBqwHhAeKB5AGsgeEB4oHkAa4CAIICAgOBr4IAggICA4GxAgCCAgIDgbKCA"
    "IICAgOBtAAAAbcAAAG1gAABtwAAAbiAAAH0gAABugAAAhuAAAG7gAAB9IAAAdIAAAIYgAABvQAAAhuAAAJKAAACS4AAAb6AAAHDAcSBwAAAAce"
    "ByQHBgAABwwHEgcYAAAHHgckByoAAAdOB1QHMAAACYgHYAhcAAAHTgdUBzYAAAmIB2AHPAAAB04HVAdCAAAJiAdgB0gAAAdOB1QHWgAACYgHYA"
    "dmB2wHcgd4B34HhAeKB5AHlgAAB6gHrgecAAAJuAm+B6IAAAeoB64HtAAACXwAAAe6AAAJiAAAB8AAAAl8AAAHxgAACYgAAAfMAAAH0gAAB9gA"
    "AAhuAAAH3ggaCCAIJgfkCAIICAgOB+oIGgggCCYH8AgCCAgIDgf2CBoIIAgmB/wIAggICA4IFAgaCCAIJggsAAAIPgAACDIAAAhKAAAIOAAACD"
    "4AAAhEAAAISgAACFAAAAhiAAAIVgAACG4AAAhcAAAIYgAACGgAAAhuAAAIdAAACIwAAAh6AAAIjAAACIAAAAiYAAAIhgAACIwAAAiSAAAImAAA"
    "CJ4AAAikAAAI1AjaCKoAAAjCCMgIsAAACLYAAAi8AAAIwgjICM4AAAjUCNoI4AAACuAJ1gjmAAAI7AAACPIAAAj4AAAI/gAACQQAAAkWAAAJCg"
    "AACSIAAAkQAAAJFgAACRwAAAkiAAAJKAAACS4AAAk0AAAJOgAACUAJRglMAAAJUgAACVgAAAleAAAJZAAACWoAAAlwAAAJdgAACXwAAAmCAAAJ"
    "iAAACZoAAAmOAAAJxAAACZQAAAmaAAAJoAAACaYAAAmsAAAJpgAACawAAAmyAAAJuAm+CcQAAAnKAAAK4AnWCdAAAArgCdYJ3AAACuAJ1gncAA"
    "AAAQFHApwAAQE6AAAAAQFsApwAAQEvApwAAQERAxwAAQD7AAAAAQGlAfAAAQGlAAAAAQEUAfAAAQDHAfAAAQELAfAAAQDcAfAAAQDtAfAAAQE5"
    "A2MAAQE5A1UAAQE5A08AAQE5AxQAAQEWA2AAAQFVA2AAAQE5Az0AAQEHApwAAQDsAsMAAQEHArcAAQEHAqkAAQEHArkAAQEHAwkAAQEpAsMAAQ"
    "FhApwAAQFg/0sAAQETAfAAAQES/0sAAQENA2AAAQEwA2MAAQEwA08AAQE7AsMAAQEZArcAAQEZArkAAQCsA2AAAQDrA2AAAQDPA2MAAQDPA08A"
    "AQBrAsMAAQCoAsMAAQCGArcAAQCGArkAAQFqA1UAAQFJA2AAAQGIA2AAAQFsA2MAAQFsA1UAAQFsA08AAQE2A2AAAQF1A2AAAQFZA2MAAQFZA0"
    "8AAQEgAqkAAQD5AsMAAQE2AsMAAQEUArcAAQEUAqkAAQEUArkAAQDwAsMAAQEtAsMAAQELArcAAQELArkAAQD+AsMAAQDcArkAAQDXAAAAAQEq"
    "A10AAQDwArEAAQEqA08AAQDtArEAAQE5A10AAQEHArEAAQE5ApwAAQE5AAAAAQJnAAAAAQEHAfAAAQEHAAAAAQHbAAAAAQEwAz0AAQEZApwAAQ"
    "EZAroAAQEwApwAAQEZAfAAAQEwA10AAQEcAAAAAQH6AAAAAQEZArEAAQFtAAAAAQGUA3AAAQLDApwAAQFsAAAAAQKOAAoAAQE8AsQAAQIUAfAA"
    "AQEUAAAAAQHxAAoAAQDPAz0AAQCGApwAAQDPApwAAQDPAAAAAQERAAAAAQF9A2AAAQE1AsMAAQFhA2YAAQETAroAAQFGA2AAAQEqAAAAAQESAs"
    "MAAQFZAz0AAQELApwAAQFZA0YAAQELAwkAAQGBA3AAAQEzAsQAAQIEAfAAAQEMAAAAAQHVAAAAAQFZApwAAQKeApwAAQFZAAAAAQGrAAAAAQGG"
    "A2AAAQFCAsMAAQFqA10AAQE3AAAAAQEgArEAAQEBAAAAAQFMA2AAAQEPAsMAAQEwA2YAAQEwAAAAAQDtAroAAQDmAAAAAQFjApwAAQFnA10AAQ"
    "EMArEAAQFnA2YAAQFjAAAAAQEMAroAAQEY/wUAAQEMAfAAAQFFAwUAAQEn/wYAAQCH/wYAAQEXA10AAQEXAAAAAQB1AqgAAQCxApoAAQCRAAAA"
    "AQEOApwAAQEhApwAAQExAAAAAQC3AAAAAQFqApwAAQEt/wYAAQEgAfAAAQD3/wYAAQFLA2AAAQDpAsMAAQEvA10AAQE1AAAAAQDHArEAAQBxAA"
    "AAAQFuApwAAQF4AAAAAQFHA10AAQFRAAAAAQEaAxwAAQIJApoAAQEaAAAAAQE6ApwAAQEw/wYAAQD1AxwAAQDx/wYAAQFnApwAAQFZ/wYAAQFh"
    "A10AAQFcAAAAAQETArEAAQEOAAAAAQEu/0sAAQDq/0sAAQEqApwAAQEg/wYAAQEXApwAAQEN/wYAAQCGAfAAAQCLAAAAAQD6AAoAAQDwAfAAAQ"
    "Dc/wYAAQC7/0sAAQDcAtEAAQCt/wYABgAQAAEACgAAAAEADAAMAAEAFAAqAAEAAgFUAVcAAgAAAAoAAAAQAAEAWQAAAAEAWgAAAAIABgAMAAEA"
    "Xf9LAAEAUP8GAAYAEAABAAoAAQABAAwADAABADwBCAABABYBTAFNAU4BTwFRAVMBVQFWAVgBWQFaAVsBXgFfAWABYQFjAWQBaAFpAW8BcAAWAA"
    "AAWgAAAGAAAABmAAAAbAAAAHIAAAB4AAAAcgAAAHgAAAB+AAAAhAAAAIoAAACQAAAAlgAAAJwAAACiAAAAqAAAAK4AAAFUAAAAtAAAALoAAADA"
    "AAAAxgABAC8B8AABADoCnAABAJMB8AABAJMCnAABAKIB8AABAKICnAABAKAB8AABAKACnAABADYB8AABADYCnAABAGwB8AABAHoCnAABAHIB8A"
    "ABAHICnAABAIoB8AABAG0B8AABAG0CnAABAKUB8AABAKUCnAAWAHAALgA0ADoAQABGAEwAUgBYAF4AZABqAHAAdgB8AIIAiACOAJQAmgCgAKYA"
    "AQBWA2AAAQCTArEAAQCTA10AAQCiArEAAQCiA10AAQCiArcAAQCiA2MAAQCgArkAAQCgA08AAQA2AroAAQA2A2YAAQBRAsMAAQBXA2AAAQCaAs"
    "QAAQCaA3AAAQCKApwAAQCKAz0AAQBtAwkAAQBtA0YAAQClAqkAAQClA1UAAAABAAAACgBKALwAA0RGTFQAFGdyZWsAFGxhdG4AGAAOAAAACgAB"
    "TU9MIAAgAAD//wAIAAAAAQACAAMABQAGAAcACAAA//8AAQAEAAlhYWx0ADhjYXNlAEBjY21wAEZmcmFjAE5sb2NsAFRvcmRuAFpwbnVtAGBzdX"
    "BzAGZ0bnVtAGwAAAACAAAAAQAAAAEADwAAAAIAAgAFAAAAAQAKAAAAAQAIAAAAAQALAAAAAQANAAAAAQAJAAAAAQAOABAAIgDEAPICQgJCAogD"
    "4APgAtIC9AMUA1ADjgOwA8gD4AABAAAAAQAIAAIATgAkAPkA/gD/AQABAQECAFcAZgBXAGYABQAGAAcACAAJAAoACwAMAA0ADgFJAWoBSwFNAU"
    "8BUwFWAVkBWwFfAWEBZAFnAWkBbgFwAAEAJAAFAAoACwAMAA0ADgAPAB0AKQA3APkA+gD7APwA/QD+AP8BAAEBAQIBRwFIAUoBTAFOAVEBVQFY"
    "AVoBXgFgAWMBZgFoAW0BbwADAAAAAQAIAAECPgAEAA4AFAAaACAAAgBlAPoAAgBeAPsAAgBfAPwAAgD9AV0ABgAAAAQADgAgAFwAbgADAAAAAQ"
    "AmAAEANAABAAAAAwADAAAAAQAUAAIAGgAiAAEAAAAEAAEAAQAxAAEAAgFUAWYAAQALAUwBTgFRAVUBWAFaAV4BYAFjAWgBbwADAAECuAABArgA"
    "AAABAAAAAwADAAEAEgABAqYAAAABAAAABAABAGYADwAQABEAEgATABQAFQAWABcAGAAZABoAGwAcAB0AHgAfACAAIQAiACMAJAAlACYAJwAoAJ"
    "YApACnALAAswC0ALoAvAC9AL4AvwDAAMEAwgDKAMwAzQDOAM8A1ADVANYA1wDcAN0A3gDfAOAA4QDiAOMA5ADlAOYA8wD1APYA+AEDAQUBBwEJ"
    "AQsBDQEPAREBEwEVARcBGQEbAR0BHwEhASMBJQEnASkBKwEtAS8BMgE0ATYBOAE6ATwBPgFAAUIBRAFFAUcBSQFKAUsAAQAAAAEACAACACAADQ"
    "FiAU0BTwFTAVYBWQFbAV8BYQFkAWcBaQFwAAEADQAxAUwBTgFRAVUBWAFaAV4BYAFjAWYBaAFvAAYAAAACAAoAHAADAAAAAQF0AAEAJAABAAAA"
    "BgADAAEAEgABAWIAAAABAAAABwABAAwBTQFPAVMBVgFZAVsBXwFhAWQBZwFpAXAAAQAAAAEACAACAA4ABAFJAWoBSwFuAAEABAFHAUgBSgFtAA"
    "EAAAABAAgAAgAOAAQAZQBeAF8BXQACAAEABgAJAAAABAAAAAEACAABACwAAgAKACAAAgAGAA4AaAADAIYACQBpAAMAhgAHAAEABABqAAMAhgAJ"
    "AAEAAgAGAAgABgAAAAIACgAkAAMAAQB8AAEAEgAAAAEAAAAMAAEAAgAPACkAAwABAGIAAQASAAAAAQAAAAwAAQACAB0ANwABAAAAAQAIAAIADg"
    "AEAFcAZgBXAGYAAQAEAA8AHQApADcAAQAAAAEACAABAAb/DAACAAEA+QECAAAAAQAAAAEACAABAAYA9AACAAEABQAOAAAAAQAAAAEACAACAB4A"
    "DAFNAU8BUwFWAVkBWwFfAWEBZAFnAWkBcAABAAwBTAFOAVEBVQFYAVoBXgFgAWMBZgFoAW8AAAAAAAEAAAAA"
)
ATKINSON_BOLD_B64 = (
    "AAEAAAASAQAABAAgRFNJRwAAAAEAANfQAAAACEdERUYmIiVoAACvOAAAAPhHUE9To3iHPAAAsDAAACK+R1NVQs2+72cAANLwAAAE3k9TLzKCyC"
    "DAAAABqAAAAGBjbWFwMF4gUgAAB8wAAAOOY3Z0IBZXCxoAABooAAAAbGZwZ21iLv99AAALXAAADgxnYXNwAAAAEAAArzAAAAAIZ2x5ZiskzcIA"
    "AB14AACF6GhlYWQdYvnWAAABLAAAADZoaGVhCNkEMgAAAWQAAAAkaG10ePFILJoAAAIIAAAFwmxvY2H+tR6AAAAalAAAAuRtYXhwAs4PEAAAAY"
    "gAAAAgbmFtZW1okl8AAKNgAAAEjnBvc3S6e2pLAACn8AAAB0BwcmVwWrHfOwAAGWgAAAC9AAEAAAABAYnWA5APXw889QAPA+gAAAAA3G3PNQAA"
    "AADcsOWS/7r/BQVmA54AAQAGAAIAAAAAAAAAAQAAA7b+3gAABX7/uv5lBWYAAQAAAAAAAAAAAAAAAAAAAXAAAQAAAXEAWAAHAFIABAACACoAVw"
    "CNAAAAmA4MAAIAAQAEAjYCvAAFAAACigK7AAAAjAKKArsAAAHfADEBAgAAAAAAAAAAAAAAAIAAAO8AACBLAAAAAAAAAABOT05FAKAADSXKA7b+"
    "3gAAA7YBIiAAAAMAAAAAAfACnAAAACAAAwIPADICWAAAAAAAAAFAAAABQAAAAowALQHAAC8CSgAiAl0AIQJyABcCZAApAngAMwIfAA8CcQAmAj"
    "EAJgKyAAUCfwAsAqEAIwKuACwCRAAsAiAALALPACMCpwAsAcoAOQIwAAUCkwAsAhkALANKACwCvAAsAvwAIwJyACwDDQAjAo4ALAJrABkCaQAP"
    "ApcALAKQAAoDcwAKArsACgKvAAoCbQAgAikAGAJUADICCAAYAlQAGAI2ABgBbwAFAlUAGAI8ADIBOwAYAQP/ugI3ADIBOgAyA3YAMgI8ADICPQ"
    "AYAlQAMgJZABgBdAAyAhYAFQF7AA0COgAyAg4AAALTAAACFQAAAgYAAAIEAB4B0wAlAdMAJQF1ADkAyQAeAScADwEnACUBFQApARUAKQEVACkB"
    "8gApAfIAKQHyACkCUgApAlIAKQG2ADUDIwApBX4AGAGUACkBlAApAnAADwGLADUCnQA1AmoANQMeADUBlQA1AZQAKAJqADUBlwA1AZ0ANQE6AD"
    "UCOgAyAgMAGAEtADUBQQBJASMANQGZADkCnQA1A1UANQNYADUDvwA1Aj0AKAJqADUCPQAoAmYAKALyACMA8wAYAPMAGAFNACwBugAPAU0AIQJN"
    "ADUBrgAKAToANQEbACwBmgAoAw8AGAJrABkD0QAYAr4AGADeACgBbgAjAW4AIwGyADICagA1APMAGAF2ABgA8wAYAboADwFyABgA6gAsAXIAIg"
    "IVACgBGwAsAggAGAJpADICVAA1Aq8ACgDYACwCQgAVAcQAOwMeADUCZgAyAm0ALAP4AAUBeQAPAeYAKQIUACkCUgApAlIAKQJSACkCXwApAmkA"
    "KQJSACkCiwAPARUAKQLFACkC7QApApAAIwJcACkCVQApAssAKQJmACkCcgANAeoAJQG8ACUB/AApA0oAKQOnACkB+AApAkoADQFCAAUCPQAYAv"
    "sAIwJnACwDcwAYAk0AGAJUADICGwApAlIAKQQlACMDqQAYArIABQKyAAUCsgAFArIABQKyAAUCsgAFArIABQIpABgCKQAYAikAGAIpABgCKQAY"
    "AikAGAIpABgCoQAjAggAGAJEACwCRAAsAkQALAJEACwCNgAYAjYAGAI2ABgCNgAYAcoAOQHKADkBygAiAcoAOQEtABYBLQAYAS3/3AEt//oCvA"
    "AsAvwAIwL8ACMC/AAjAvwAIwL8ACMClwAsApcALAKXACwClwAsAq8ACgI8ADICPQAYAj0AGAI9ABgCPQAYAj0AGAI6ADICOgAyAjoAMgI6ADIC"
    "BgAAAgYAAAJrABkCFgAVAq8ACgJtACACBAAeAwUADQJ4AB4CeABlAngAPAJ4ADgCeAAgAngANgJ4ADMCeABCAngAKQJ4AE0CsgAFAikAGAKyAA"
    "UCKQAYAkQALAI2ABgCRAAsAjYAGAJEACwCNgAYAkQALAI2ABgC/AAjAj0AGAHKADkBLQALAcoAOQE7ABgCoQAjAggAGAKhACMCCAAYAmsAGQIW"
    "ABUClwAsAjoAMgKXACwCOgAyApcALAI6ADIClwAsAjsAMgK8ACwCPAAyArwALAI8ADICbQAgAgQAHgJtACACBAAeAuQADwJ1AA0CzwAjAlUAGA"
    "LPACMCVQAYAlUAGAIZACwBOgAiAmkADwFKADICGQAsAXsADQK8ACwCPAAyAo4ALAF0ADICjgAsAXQAGAMFAA0CeAAYAq4ALAJvABgCkwAsAjcA"
    "MgLPACMCoQAjAggAGAJrABkCFgAVAmsAGQJpAA8CaQAPAAAAAAAAAAAAAAAAAAAAAACvABQAAAAAAAAAFAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAKhAAUBwAA3AAAAAAAAAAAAAAAAAAAAAAEtABgAAAAAAAAAAAJPADIAAAAAAAAAAAAAAAAAAAAAAhYAFQFeABgBewAN"
    "AXsADQF7AA0AAAAAAAAAAAAAAAIAAAADAAAAFAADAAEAAAAUAAQDegAAAIYAgAAGAAYADQAgAC8AOQBAAFoAYAB6AH4AoACpALUAvgEHARMBGw"
    "EjAScBKwEvATEBNwE+AUgBVQFbAWUBawFzAX4BkgIbAscC3QMEAwgDDAMoA5QDqQO8A8AgFCAaIB4gIiAmIDAgOiBEIHQgrCETISIhLiICIg8i"
    "EiIVIhoiHiIrIkgiYCJlJcr//wAAAA0AIAAhADAAOgBBAFsAYQB7AKAAoQCqALYAvwEKARYBHgEmASoBLgExATYBOwFBAVABWAFeAWoBbgF4AZ"
    "ICGALGAtgDAAMGAwoDJgOUA6kDvAPAIBMgGCAcICAgJiAwIDkgRCB0IKwhEyEiIS4iAiIPIhEiFSIZIh4iKyJIImAiZCXK////9f/jAFf/1QAA"
    "/84AF//IAAz/ZP/qAAD/rAAAAAD/8wAAAAX/5//lADEADAAAAAAAAAAAAAD/sf+vAAD/BQAA/X0AAAAAAAAAAAAA/RP8+/yl/OngmeAx4DDgL+"
    "As4CPgG+AS4OngsN+c34zfd96k3pnejd6L3ojehd5t3lHeOt432tMAAQAAAAAAAAAAAH4AAAAAAAAAAAAAAAAAfgAAAJIBIgAAATIAAAAAAAAA"
    "AAAAATIBOAFGAVABVgAAAAABYAAAAWoAAAFuAXgBgAGEAYgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAHAAcQBrAGwAbQBuAG8AVwBYAFkBawBaAFsAXABdAF4AXwBgAWUAlADAAMEAvAC9AL4AvwCWAMoAzADNAM4AzwDUANUA1gDX"
    "APgA3ADdAN4A3wDgAOEAuACzAOIA4wDkAOUA5gC0AJUAxADJAMUAxgDHAMgAtQDLANAA0QDSANMA2ADZANoA2wC2AOcA6ADpAOoA6wDsALkAsg"
    "DtAO4A7wDwAPEAtwDyAMIAwwEDAQQBBQEGARUBFgEXARgBRQFGAUABQQE+AT8BBwEIAS0BLgEvATABRAExATIBMwE2ATUAsACxASMBJAE4ATkB"
    "JQEmAQ8BEAC6ALsBOgE7ATwBPQEZARoBRwFIAPMA9AFKAW0BNAE3APUBJwEoASkBKgD2APcBSQFqAUsBbgBFAEYARwBIAKsAqgFeAUwBVQFvAW"
    "MBTgFaAVgBaAFgAVEBVwFUAWYAALAALCCwAFVYRVkgIEu4AA5RS7AGU1pYsDQbsChZYGYgilVYsAIlYbkIAAgAY2MjYhshIbAAWbAAQyNEsgAB"
    "AENgQi2wASywIGBmLbACLCMhIyEtsAMsIGSzAxQVAEJDsBNDIGBgQrECFENCsSUDQ7ACQ1R4ILAMI7ACQ0NhZLAEUHiyAgICQ2BCsCFlHCGwAk"
    "NDsg4VAUIcILACQyNCshMBE0NgQiOwAFBYZVmyFgECQ2BCLbAELLADK7AVQ1gjISMhsBZDQyOwAFBYZVkbIGQgsMBQsAQmWrIoAQ1DRWNFsAZF"
    "WCGwAyVZUltYISMhG4pYILBQUFghsEBZGyCwOFBYIbA4WVkgsQENQ0VjRWFksChQWCGxAQ1DRWNFILAwUFghsDBZGyCwwFBYIGYgiophILAKUF"
    "hgGyCwIFBYIbAKYBsgsDZQWCGwNmAbYFlZWRuwAiWwDENjsABSWLAAS7AKUFghsAxDG0uwHlBYIbAeS2G4EABjsAxDY7gFAGJZWWRhWbABK1lZ"
    "I7AAUFhlWVkgZLAWQyNCWS2wBSwgRSCwBCVhZCCwB0NQWLAHI0KwCCNCGyEhWbABYC2wBiwjISMhsAMrIGSxB2JCILAII0KwBkVYG7EBDUNFY7"
    "EBDUOwA2BFY7AFKiEgsAhDIIogirABK7EwBSWwBCZRWGBQG2FSWVgjWSFZILBAU1iwASsbIbBAWSOwAFBYZVktsAcssAlDK7IAAgBDYEItsAgs"
    "sAkjQiMgsAAjQmGwAmJmsAFjsAFgsAcqLbAJLCAgRSCwDkNjuAQAYiCwAFBYsEBgWWawAWNgRLABYC2wCiyyCQ4AQ0VCKiGyAAEAQ2BCLbALLL"
    "AAQyNEsgABAENgQi2wDCwgIEUgsAErI7AAQ7AEJWAgRYojYSBkILAgUFghsAAbsDBQWLAgG7BAWVkjsABQWGVZsAMlI2FERLABYC2wDSwgIEUg"
    "sAErI7AAQ7AEJWAgRYojYSBksCRQWLAAG7BAWSOwAFBYZVmwAyUjYUREsAFgLbAOLCCwACNCsw0MAANFUFghGyMhWSohLbAPLLECAkWwZGFELb"
    "AQLLABYCAgsA9DSrAAUFggsA8jQlmwEENKsABSWCCwECNCWS2wESwgsBBiZrABYyC4BABjiiNhsBFDYCCKYCCwESNCIy2wEixLVFixBGREWSSw"
    "DWUjeC2wEyxLUVhLU1ixBGREWRshWSSwE2UjeC2wFCyxABJDVVixEhJDsAFhQrARK1mwAEOwAiVCsQ8CJUKxEAIlQrABFiMgsAMlUFixAQBDYL"
    "AEJUKKiiCKI2GwECohI7ABYSCKI2GwECohG7EBAENgsAIlQrACJWGwECohWbAPQ0ewEENHYLACYiCwAFBYsEBgWWawAWMgsA5DY7gEAGIgsABQ"
    "WLBAYFlmsAFjYLEAABMjRLABQ7AAPrIBAQFDYEItsBUsALEAAkVUWLASI0IgRbAOI0KwDSOwA2BCIGC3GBgBABEAEwBCQkKKYCCwFCNCsAFhsR"
    "QIK7CLKxsiWS2wFiyxABUrLbAXLLEBFSstsBgssQIVKy2wGSyxAxUrLbAaLLEEFSstsBsssQUVKy2wHCyxBhUrLbAdLLEHFSstsB4ssQgVKy2w"
    "HyyxCRUrLbArLCMgsBBiZrABY7AGYEtUWCMgLrABXRshIVktsCwsIyCwEGJmsAFjsBZgS1RYIyAusAFxGyEhWS2wLSwjILAQYmawAWOwJmBLVF"
    "gjIC6wAXIbISFZLbAgLACwDyuxAAJFVFiwEiNCIEWwDiNCsA0jsANgQiBgsAFhtRgYAQARAEJCimCxFAgrsIsrGyJZLbAhLLEAICstsCIssQEg"
    "Ky2wIyyxAiArLbAkLLEDICstsCUssQQgKy2wJiyxBSArLbAnLLEGICstsCgssQcgKy2wKSyxCCArLbAqLLEJICstsC4sIDywAWAtsC8sIGCwGG"
    "AgQyOwAWBDsAIlYbABYLAuKiEtsDAssC8rsC8qLbAxLCAgRyAgsA5DY7gEAGIgsABQWLBAYFlmsAFjYCNhOCMgilVYIEcgILAOQ2O4BABiILAA"
    "UFiwQGBZZrABY2AjYTgbIVktsDIsALEAAkVUWLEOBkVCsAEWsDEqsQUBFUVYMFkbIlktsDMsALAPK7EAAkVUWLEOBkVCsAEWsDEqsQUBFUVYMF"
    "kbIlktsDQsIDWwAWAtsDUsALEOBkVCsAFFY7gEAGIgsABQWLBAYFlmsAFjsAErsA5DY7gEAGIgsABQWLBAYFlmsAFjsAErsAAWtAAAAAAARD4j"
    "OLE0ARUqIS2wNiwgPCBHILAOQ2O4BABiILAAUFiwQGBZZrABY2CwAENhOC2wNywuFzwtsDgsIDwgRyCwDkNjuAQAYiCwAFBYsEBgWWawAWNgsA"
    "BDYbABQ2M4LbA5LLECABYlIC4gR7AAI0KwAiVJiopHI0cjYSBYYhshWbABI0KyOAEBFRQqLbA6LLAAFrAXI0KwBCWwBCVHI0cjYbEMAEKwC0Mr"
    "ZYouIyAgPIo4LbA7LLAAFrAXI0KwBCWwBCUgLkcjRyNhILAGI0KxDABCsAtDKyCwYFBYILBAUVizBCAFIBuzBCYFGllCQiMgsApDIIojRyNHI2"
    "EjRmCwBkOwAmIgsABQWLBAYFlmsAFjYCCwASsgiophILAEQ2BkI7AFQ2FkUFiwBENhG7AFQ2BZsAMlsAJiILAAUFiwQGBZZrABY2EjICCwBCYj"
    "RmE4GyOwCkNGsAIlsApDRyNHI2FgILAGQ7ACYiCwAFBYsEBgWWawAWNgIyCwASsjsAZDYLABK7AFJWGwBSWwAmIgsABQWLBAYFlmsAFjsAQmYS"
    "CwBCVgZCOwAyVgZFBYIRsjIVkjICCwBCYjRmE4WS2wPCywABawFyNCICAgsAUmIC5HI0cjYSM8OC2wPSywABawFyNCILAKI0IgICBGI0ewASsj"
    "YTgtsD4ssAAWsBcjQrADJbACJUcjRyNhsABUWC4gPCMhG7ACJbACJUcjRyNhILAFJbAEJUcjRyNhsAYlsAUlSbACJWG5CAAIAGNjIyBYYhshWW"
    "O4BABiILAAUFiwQGBZZrABY2AjLiMgIDyKOCMhWS2wPyywABawFyNCILAKQyAuRyNHI2EgYLAgYGawAmIgsABQWLBAYFlmsAFjIyAgPIo4LbBA"
    "LCMgLkawAiVGsBdDWFAbUllYIDxZLrEwARQrLbBBLCMgLkawAiVGsBdDWFIbUFlYIDxZLrEwARQrLbBCLCMgLkawAiVGsBdDWFAbUllYIDxZIy"
    "AuRrACJUawF0NYUhtQWVggPFkusTABFCstsEMssDorIyAuRrACJUawF0NYUBtSWVggPFkusTABFCstsEQssDsriiAgPLAGI0KKOCMgLkawAiVG"
    "sBdDWFAbUllYIDxZLrEwARQrsAZDLrAwKy2wRSywABawBCWwBCYgICBGI0dhsAwjQi5HI0cjYbALQysjIDwgLiM4sTABFCstsEYssQoEJUKwAB"
    "awBCWwBCUgLkcjRyNhILAGI0KxDABCsAtDKyCwYFBYILBAUVizBCAFIBuzBCYFGllCQiMgR7AGQ7ACYiCwAFBYsEBgWWawAWNgILABKyCKimEg"
    "sARDYGQjsAVDYWRQWLAEQ2EbsAVDYFmwAyWwAmIgsABQWLBAYFlmsAFjYbACJUZhOCMgPCM4GyEgIEYjR7ABKyNhOCFZsTABFCstsEcssQA6Ky"
    "6xMAEUKy2wSCyxADsrISMgIDywBiNCIzixMAEUK7AGQy6wMCstsEkssAAVIEewACNCsgABARUUEy6wNiotsEossAAVIEewACNCsgABARUUEy6w"
    "NiotsEsssQABFBOwNyotsEwssDkqLbBNLLAAFkUjIC4gRoojYTixMAEUKy2wTiywCiNCsE0rLbBPLLIAAEYrLbBQLLIAAUYrLbBRLLIBAEYrLb"
    "BSLLIBAUYrLbBTLLIAAEcrLbBULLIAAUcrLbBVLLIBAEcrLbBWLLIBAUcrLbBXLLMAAABDKy2wWCyzAAEAQystsFksswEAAEMrLbBaLLMBAQBD"
    "Ky2wWyyzAAABQystsFwsswABAUMrLbBdLLMBAAFDKy2wXiyzAQEBQystsF8ssgAARSstsGAssgABRSstsGEssgEARSstsGIssgEBRSstsGMssg"
    "AASCstsGQssgABSCstsGUssgEASCstsGYssgEBSCstsGcsswAAAEQrLbBoLLMAAQBEKy2waSyzAQAARCstsGosswEBAEQrLbBrLLMAAAFEKy2w"
    "bCyzAAEBRCstsG0sswEAAUQrLbBuLLMBAQFEKy2wbyyxADwrLrEwARQrLbBwLLEAPCuwQCstsHEssQA8K7BBKy2wciywABaxADwrsEIrLbBzLL"
    "EBPCuwQCstsHQssQE8K7BBKy2wdSywABaxATwrsEIrLbB2LLEAPSsusTABFCstsHcssQA9K7BAKy2weCyxAD0rsEErLbB5LLEAPSuwQistsHos"
    "sQE9K7BAKy2weyyxAT0rsEErLbB8LLEBPSuwQistsH0ssQA+Ky6xMAEUKy2wfiyxAD4rsEArLbB/LLEAPiuwQSstsIAssQA+K7BCKy2wgSyxAT"
    "4rsEArLbCCLLEBPiuwQSstsIMssQE+K7BCKy2whCyxAD8rLrEwARQrLbCFLLEAPyuwQCstsIYssQA/K7BBKy2whyyxAD8rsEIrLbCILLEBPyuw"
    "QCstsIkssQE/K7BBKy2wiiyxAT8rsEIrLbCLLLILAANFUFiwBhuyBAIDRVgjIRshWVlCK7AIZbADJFB4sQUBFUVYMFktAEu4AMhSWLEBAY5ZsA"
    "G5CAAIAGNwsQAHQrQAKxsDACqxAAdCtzAEIAgSBwMKKrEAB0K3NAIoBhkFAwoqsQAKQrwMQAhABMAAAwALKrEADUK8AEAAQABAAAMACyq5AAMA"
    "AESxJAGIUViwQIhYuQADAGREsSgBiFFYuAgAiFi5AAMAAERZG7EnAYhRWLoIgAABBECIY1RYuQADAABEWVlZWVm3MgIiBhQFAw4quAH/hbAEjb"
    "ECAESzBWQGAEREAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAGAAYABgAGAKoAAAB8AAA/14CqAAAAfAAAP9eAJsAmwB2AHYC"
    "nAAAApwB8AAA/18CqP/0AvYB/v/0/1QAGAAYABgAGAMRAZMDEQGLAAAARABEAEQARABEAJIAuAD4AVwBkAHkAkYCagLYAyYDVAOmA+wEKARWBI"
    "AE+AUiBUwFfgWsBcoF+AYgBmgGpAb8Bz4HngfAB/QIGAhICHQInAjKCUYJuAoCCnYKxgr8C54L1gwiDHYMogzKDSwNdA22DhwOqg7sD0QPfg/Q"
    "D/QQJBBQEIQQsBDaEQQROBFiEaoR+hImElASiBLOExATYhOME8QT8BQ+FTQVVhV4FZQV9BYoFkoW2Bb4F0AXeBe2GBQYPhiOGMIY6BlUGXgZth"
    "nqGkwa5BvSG+gcFBwqHIYdTB2KHd4eAh4eHkIeaB6IHrAe6B8OH2If0CCQIS4hSCFuIZQhwCHoIiAiPCJgInwi0CLqIzwjhCO+JAwkyiUyJXQl"
    "niYeJl4m6idKJ8IoBChUKLgpJimYKcYp9CoQKkYqYip8KqIqzitEK5gr7ixKLG4slCzKLQQtZC2ALZwt5C48Lmouoi8KL3ovujCkMQ4xXjF6Mc"
    "YyfjL4MwQzFjMoMzozRjNSM2QzcDN8M4gzlDOgM6wzuDPEM9Az3DPoM/Q0BjQSNB40KjQ2NEI0TjRaNGw0eDSENJA0nDSuNLo0xjTSNOQ09jUC"
    "NQ41GjUsNTg1RDVQNVw1aDV0NYA1jDWYNaQ1sDW8Ncg12jXmNfg2CjYWNmI2ajaqNrI2ujbCNso20jbaNuI26jb8Nwg3FDcgNzI3PjdQN1w3aD"
    "faN+w3+DgKOBY4KDg0OEA4TDhYOGQ4djiCOI44mjisOLg4yjjWOOg49DkAOV45ajl2OYg5lDmgOaw5vjnKOgw6UjpkOnA6gjqOOqI6rjq6Osw6"
    "3jrwOwI7DjsaOyY7MjtEO1A7WDv8PA48IDwsPDg8RDxWPGI8bjx6PIY8kjyePMg88D0kPTI9Wj2EPaw9uj4mPlA+dj6iPuI+8D8aPyg/lD/GP+"
    "5AFEBOQFxAekCaQKhBPkGOQeRCLEI6QkZCYkJuQnpChkLmQvQABQAyAAAB3QK8AAMABgAJAAwADwA2QDMPDAsKCQgHBwMCAUwAAAACAwACZwAD"
    "AQEDVwADAwFfBAEBAwFPAAAODQYFAAMAAxEFBhcrMxEhEQMTIQERAwMTAxMhAzIBq9a6/o0Be7XNtLQIAXK5Arz9RAFzATX9hwJd/tL+0wEtAS"
    "z9iwE0AAAAAAMALf/0AmoCqAANABUAHgA1QDIZGBUDAwIBTAACAgFhAAEBKE0FAQMDAGEEAQAAKQBOFxYBABYeFx4UEggGAA0BDQYIFisFIiYm"
    "NTQ2MzIWFRQGBhM2NTQmIyIHEzI3AwYGFRQWAUtdgEGSjI2SQYAeBkc7LSBNMh/LBARIDFWcaqG4uKFqnFUBAicxem8h/k8mASQVLxx5cQAAAA"
    "EALwAAAV4CnAAJACNAIAABAAADAQBnAAICIk0EAQMDIwNOAAAACQAJExERBQgZKzMRIzUyNjY3MxHHmDVGLxJzAcB7Cykt/WQAAAABACIAAAIj"
    "AqgAGAAxQC4MCwICAAFMAQECAUsAAAABYQABAShNAAICA18EAQMDIwNOAAAAGAAYFiUnBQgZKzM1PgI1NCYjIgYHJzY2MzIWFhUUBgchFSKEnE"
    "U3JR88C4obhFhEbD6pkwE/fV2BYisnKCMvMkZLLVc/Za1WfQAAAAEAIf/0AioCqAAtAERAQRoZAgMEJgECAwUEAgECA0wAAwACAQMCaQAEBAVh"
    "AAUFKE0AAQEAYQYBAAApAE4BAB8dFxUREA8OCQcALQEtBwgWKwUiJiYnNxYWMzI2NTQmJiM1MjY1NCYjIgYHJz4CMzIeAhUUBgceAhUUBgYBIz"
    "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"
    "4rFSoVJkofGzMZLCJNMSNDQSEWRQx0HUA2FxVJH0MlL0MqFEtEMichJCAgOx9JEhYqRxsMBxUQD3kREhISDAACADUASwIfAjUAIAAsAEdARBQT"
    "EQsJCAYDACAcGhkCAQYBAgJMEgoCAEobAQFJAAAAAwIAA2kEAQIBAQJZBAECAgFhAAECAVEiISgmISwiLC4tBQgYKzcnNyYmNTQ2Nyc3FzY2Mz"
    "IWFzcXBxYVFAYHFwcnBiMiJzcyNjU0JiMiBhUUFmk0QxMWFhNDNEMbQCMkPxtDNEMoFRNDNEM3R0c3fik6OikpOjpLNEMbQCQjPxtDNEMUFRUU"
    "QzRDN0YkQBtDNEMoKE87KSk5OSkpOwAAAQAKAAACpQKbABYAPkA7CwEDBAFMBgEDBwECAQMCaAgBAQkBAAoBAGcFAQQEIk0LAQoKIwpOAAAAFg"
    "AWFRQRERESEREREREMCB8rITUjNTM1IzUzAzMTEzMDMxUjFTMVIxUBCYGBgXHvuJWVue9ygoKCS0o/SgF9/wABAP6DSj9KSwAAAgAs/18ArAKc"
    "AAMABwAsQCkEAQEBAF8AAAAiTQACAgNfBQEDAycDTgQEAAAEBwQHBgUAAwADEQYIFysTETMRAxEzESyAgIABZgE2/sr9+QE3/skAAgAV/1MCJw"
    "KoADcARAA3QDQfAQMCPzEgFAQDBgEDAkwAAwMCYQACAihNAAEBAGEEAQAALQBOAQAlIxwaCAYANwE3BQgWKwUiJic3FhYzMjY1NCYnJyYmNTQ2"
    "NyYmNTQ2NjMyFhYXBy4CIyIGFRQWFxcWFhUUBgcWFhUUBgYTNjY1NCYnJwYVFBYXARVRbReCCS0hISUmJHNDSjAmEhU7YjkoUEMUggMPIBweIi"
    "EcekhPMSwVFzplDRQWKyJuKSIbrUpALyIiGxYXJBE4IFI4JkEXFzUeMkQjFDErLwcVEBIQEBsOPCNKOSlFGBY2ITZQLAFlCRUQFx0QNhQZFBsO"
    "AAIAOwJCAYkCzwALABcAM7EGZERAKAMBAQAAAVkDAQEBAGEFAgQDAAEAUQ0MAQATEQwXDRcHBQALAQsGCBYrsQYARBMiJjU0NjMyFhUUBjMiJj"
    "U0NjMyFhUUBoIdKiodHSkppR0qKh0dKCgCQikdHSoqHR0pKR0dKiodHSkAAAAAAwA1//QC6QKnABMAJwBBAF+xBmREQFQ/PjMyBAcGAUwAAQAD"
    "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"
    "kndT55SCVh0OIBPy0rQ/71Lj0/LC0/Pgw4dFpaczciIyEkTodYNDMUESw6NUMiIQE3MDEu9EJOTkBATk5CAP//AAUAAAKtA3MCJgAPAAAABwFW"
    "AJQAAP//AAUAAAKtA1ECJgAPAAABBwCrAHsAoAAIsQIBsKCwNSsAAP//AAUAAAKtA2MCJgAPAAABBwCSAHcAlAAIsQICsJSwNSsAAP//AAUAAA"
    "KtA10CJgAPAAABBwBHAMUAPQAIsQICsD2wNSsAAP//AAUAAAKtA3UCJgAPAAAABwFfAMYAAP//AAUAAAKtA3UCJgAPAAAABwFNARMAAP//AAUA"
    "AAKtA00CJgAPAAABBwBbAI4AsQAIsQIBsLGwNSsAAP//ABj/9AIIApwCJgApAAAABwFjAIcAAP//ABj/9AIIAtgCJgApAAAABwFeAJIAAP//AB"
    "j/9AIIAtYCJgApAAAABgFVWAAAAP//ABj/9AIIArECJgApAAAABgFvZAAAAP//ABj/9AIIAs8CJgApAAAABgFYdgAAAP//ABj/9AIIAyACJgAp"
    "AAAABwFoAJgAAP//ABj/9AIIAtcCJgApAAAABwFMANkAAP//ACP/RQKLAqgCJgARAAAABwFUAPkAAP//ABj/RQH2Af4CJgArAAAABwFUAKcAAP"
    "//ACwAAAIuA3UCJgATAAAABwFfAJwAAP//ACwAAAIuA3UCJgATAAAABwFNAOkAAP//ACwAAAIuA3MCJgATAAAABgFWagAAAP//ACwAAAIuA2MC"
    "JgATAAABBwCSAE0AlAAIsQECsJSwNSsAAP//ABj/9AIlAtgCJgAtAAAABwFeAJEAAP//ABj/9AIlAtcCJgAtAAAABwFMANgAAP//ABj/9AIlAt"
    "YCJgAtAAAABgFVVwAAAP//ABj/9AIlAs8CJgAtAAAABgFYdQAAAP//ADkAAAGRA3UCJgAXAAAABgFfVAAAAP//ADkAAAGRA3UCJgAXAAAABwFN"
    "AKEAAP//ACIAAAGrA3MCJgAXAAAABgFWIgAAAP//ADkAAAGRA2MCJgAXAAABBwCSAAUAlAAIsQECsJSwNSsAAP//ABYAAAEPAtgCJgFiAAAABg"
    "FeFgAAAP//ABgAAAEtAtcCJgFiAAAABgFMXQAAAP///9wAAAFlAtYCJgFiAAAABgFV3AAAAP////oAAAFIAs8CJgFiAAAABgFY+gAAAP//ACwA"
    "AAKQA1ECJgAcAAABBwCrAI8AoAAIsQEBsKCwNSsAAP//ACP/9ALZA3UCJgAdAAAABwFfAOsAAP//ACP/9ALZA3UCJgAdAAAABwFNATgAAP//AC"
    "P/9ALZA3MCJgAdAAAABwFWALkAAP//ACP/9ALZA1ECJgAdAAABBwCrAKAAoAAIsQIBsKCwNSsAAP//ACP/9ALZA2MCJgAdAAABBwCSAJwAlAAI"
    "sQICsJSwNSsAAP//ACz/9AJrA3UCJgAjAAAABwFfALkAAP//ACz/9AJrA3UCJgAjAAAABwFNAQYAAP//ACz/9AJrA3MCJgAjAAAABwFWAIcAAP"
    "//ACz/9AJrA2MCJgAjAAABBwCSAGoAlAAIsQECsJSwNSsAAP//AAoAAAKlA3UCJgAnAAAABwFNARIAAP//ADIAAAIKArECJgA2AAAABgFveAAA"
    "AP//ABj/9AIlAtgCJgA3AAAABwFeAJQAAP//ABj/9AIlAtcCJgA3AAAABwFMANsAAP//ABj/9AIlAtYCJgA3AAAABgFVWgAAAP//ABj/9AIlAr"
    "ECJgA3AAAABgFvZgAAAP//ABj/9AIlAs8CJgA3AAAABgFYeAAAAP//ADL/9AIHAtgCJgA9AAAABwFeAJIAAP//ADL/9AIHAtcCJgA9AAAABwFM"
    "ANkAAP//ADL/9AIHAtYCJgA9AAAABgFVWAAAAP//ADL/9AIHAs8CJgA9AAAABgFYdgAAAP//AAD/XwIGAtcCJgBBAAAABwFMAMAAAP//AAD/Xw"
    "IGAs8CJgBBAAAABgFYXQAAAP//ABn/9AJUA20CJgAhAAABBwBEAEYAnQAIsQEBsJ2wNSsAAP//ABX/9AH7AtACJgA7AAAABgFRRwAAAP//AAoA"
    "AAKlA2MCJgAnAAABBwCSAHYAlAAIsQECsJSwNSsAAP//ACAAAAJNA20CJgAoAAABBwBEAE0AnQAIsQEBsJ2wNSsAAP//AB4AAAHwAtACJgBCAA"
    "AABgFRRwAAAAACAA0AAALiApwAEAAhADdANAYBAQcBAAQBAGcABQUCXwACAiJNAAQEA18IAQMDIwNOAAAhIB8eHRsTEQAQAA8hEREJCBkrMxEj"
    "NTMRMzIeAhUUDgIjJzMyPgI1NC4CIyMVMxUjg3Z23FKNaTs7aY1SPkErTz8kJD9PK0FNTQETiQEAIU2BX2CATSGFDilQQkJRKQ99iQAA//8AHv"
    "/0AlsCqAAGAAXxAAABAGUAAAIUApwADQBQS7AqUFhAGgACAAEAAgFnAAMDFE0EAQAABV8GAQUFFQVOG0AaAAMCA4UAAgABAAIBZwQBAAAFXwYB"
    "BQUVBU5ZQA4AAAANAA0RExEREQcHGyszNTMRIzUyNjY3MxEzFWWYmDVGLxJzgHwBRHsLKS394HwA//8APAAAAj0CqAAGAAcaAP//ADj/9AJBAq"
    "gABgAIFwD//wAgAAACWQKcAAYACQkA//8ANv/0AkICnAAGAAoNAP//ADP/9AJCAqgCBgALAAD//wBCAAACNgKcAAYADDMA//8AKf/0Ak4CqAAG"
    "AA0DAP//AE0AAAIrAqcABgAOJwD//wAFAAACrQNTAiYADwAAAQcARQCQAKIACLECAbCisDUrAAD//wAY//QCCAKxAiYAKQAAAAcBTgCNAAD//w"
    "AF/1ICrQKcAiYADwAAAAcBZwGxAAD//wAY/1ICCAH+AiYAKQAAAAcBZgEpAAD//wAsAAACLgNNAiYAEwAAAQcAWwBkALEACLEBAbCxsDUrAAD/"
    "/wAY//QCJQKcAiYALQAAAAcBYwCGAAD//wAsAAACLgNjAiYAEwAAAQcARgDKAJQACLEBAbCUsDUrAAD//wAY//QCJQLPAiYALQAAAAcBWgDVAA"
    "D//wAs/1ICLgKcAiYAEwAAAAcBZwEtAAAAAgAY/1ICJQH+ACkAMABNQEoZAQMCGgcCBAMnAQAEA0wAAwIEAgMEgAAFAAIDBQJnAAYGAWEAAQEr"
    "TQAEBABiBwEAAC0ATgEALy0rKiQiFxUTEg8NACkBKQgIFisFIiYmNTQ2NyYmNTQ2NjMyFhYHIRYWMzI2NxcGBgcGBhUUFjMyNjcVBgYDMyYmIy"
    "IGAUg2PhojF2N5SXlIUnU8Bf6RBEUqIzMOeRY6ISI2HhAPHAYLMariAUAsK0OuHSkTHCYLDohtT3RATYdYNDQVECwgLQ4QJhYSDAgBSwQGAdow"
    "MS4AAAD//wAsAAACLgNtAiYAEwAAAQcARABFAJ0ACLEBAbCdsDUrAAD//wAY//QCJQLQAiYALQAAAAYBUVcAAAD//wAj//QC2QODAiYAHQAAAQ"
    "cAqgCpAKwACLECArCssDUrAAD//wAY//QCJQLXAiYANwAAAAcBYACBAAD//wA5AAABkQNNAiYAFwAAAQcAWwAcALEACLEBAbCxsDUrAAD//wAL"
    "AAABNgKcAiYBYgAAAAYBYwsAAAD//wA5/1IBkQKcAiYAFwAAAAYBZ24AAAD//wAY/1IBHQL2AiYAMQAAAAYASAMAAAD//wAj//QCiwN1AiYAEQ"
    "AAAAcBTQEfAAD//wAY//QB9gLXAiYAKwAAAAcBTADUAAD//wAj//QCiwNjAiYAEQAAAQcARgEAAJQACLEBAbCUsDUrAAD//wAY//QB9gLPAiYA"
    "KwAAAAcBWgDRAAD//wAZ//QCVAN1AiYAIQAAAAcBTQDqAAD//wAV//QB+wLXAiYAOwAAAAcBTADIAAD//wAs//QCawNNAiYAIwAAAQcAWwCBAL"
    "EACLEBAbCxsDUrAAD//wAy//QCBwKcAiYAPQAAAAcBYwCHAAD//wAs//QCawOeAiYAIwAAAQcARwC4AH4ACLEBArB+sDUrAAD//wAy//QCBwMg"
    "AiYAPQAAAAcBaACYAAD//wAs//QCawODAiYAIwAAAQcAqgB3AKwACLEBArCssDUrAAD//wAy//QCGgLXAiYAPQAAAAYBYH8AAAD//wAs/1ICaw"
    "KcAiYAIwAAAAcBZwDbAAAAAQAy/1ICCAHwACoAPkA7KCcRAwACHAEFBAJMAwEBASVNAAICAGIGAQAAKU0ABAQFYQAFBS0FTgEAIB4ZFxAPDAoG"
    "BQAqASoHCBYrFyImJjURMxEUFhYzMjY1ETMRMwYGFRQWMzI2NxUGBiMiJiY1NDY2NycGBt5CSx+YByAlMCiZASI9HhAPHAYLMRM2PhobKBQUFk"
    "EMMV5DASr+/CM8IzxFAQX+EBEhEhIMCAFLBAYdKRMWJBgFRCUtAP//ACwAAAKQA3UCJgAcAAAABwFNAScAAP//ADIAAAIKAtcCJgA2AAAABwFM"
    "AO0AAP//ACwAAAKQA20CJgAcAAABBwBEAIMAnQAIsQEBsJ2wNSsAAP//ADIAAAIKAtACJgA2AAAABgFRbAAAAP//ACAAAAJNA3UCJgAoAAAABw"
    "FNAPEAAP//AB4AAAHwAtcCJgBCAAAABwFMAMgAAP//ACAAAAJNA2MCJgAoAAABBwBGANIAlAAIsQEBsJSwNSsAAP//AB4AAAHwAs8CJgBCAAAA"
    "BwFaAMUAAAACAA8AAALVApwAEwAXADtAOAUDAgELBgIACgEAZwAKAAgHCghnBAECAiJNDAkCBwcjB04AABcWFRQAEwATERERERERERERDQgfKz"
    "MRIzUzNTMVITUzFTMVIxEjESERESE1IUs8PJ4BE547O57+7QET/u0B8GJKSkpKYv4QARL+7gGdUwABAA0AAAJDAroAHAA7QDgLAQcFAUwDAQEE"
    "AQAFAQBnAAcHBWEABQUrTQACAgZfCQgCBgYjBk4AAAAcABwkEyMREREREQoIHiszESM1MzUzFTMVIxU2NjMyFhURIxE0JiYjIgYVFWteXph7ex"
    "FPOWBHmAgfJTAsAitOQUFOfRw0a2X+0gEIIzojRUT///8AI//0AqsDUwImABUAAAEHAEUAqQCiAAixAQGworA1KwAA//8AGP81AiICsQImAC8A"
    "AAAHAU4AmQAA//8AI//0AqsDYwImABUAAAEHAEYBDQCUAAixAQGwlLA1KwAA//8AGP81AiICzwImAC8AAAAHAVoA4gAA//8AGP81AiIDBgImAC"
    "8AAAEPAVcBsgILwAAACbECAbgCC7A1KwAAAP//ACz/BQIKApwCJgAaAAAABwFXAIgAAP//ACL/BQE3ApwCJgA0AAAABgFXIgAAAP//AA8AAAJa"
    "A20CJgAiAAABBwBEAEsAnQAIsQEBsJ2wNSsAAP//ADIAAAFwArIAJgA0AAABBwFSANUAAgAIsQEBsAKwNSsAAP//ACwAAAIKArQCJgAaAAABBw"
    "FSATMABAAIsQEBsASwNSsAAP//AA0AAAGeAucCJgA8AAABBwFSAQMANwAIsQEBsDewNSsAAP//ACz/BQKQApwCJgAcAAAABwFXAL0AAP//ADL/"
    "BQIKAf4CJgA2AAAABwFXAJkAAP//ACwAAAJ9A3UCJgAgAAAABwFNAO0AAP//ADIAAAFpAtcCJgA6AAAABwFMAJkAAP//ACwAAAJ9A20CJgAgAA"
    "ABBwBEAEkAnQAIsQIBsJ2wNSsAAP//ABgAAAGhAtACJgA6AAAABgFRGAAAAP//AA0AAALiApwCBgD4AAAAAgAY//QCZAK6AB0AKQDPS7AVUFhA"
    "CgsBCQEbAQAIAkwbQAoLAQkBGwEHCAJMWUuwE1BYQCgABAMDBHAFAQMGAQIBAwJoAAkJAWEAAQErTQsBCAgAYQcKAgAAKQBOG0uwFVBYQCcABA"
    "MEhQUBAwYBAgEDAmgACQkBYQABAStNCwEICABhBwoCAAApAE4bQCsABAMEhQUBAwYBAgEDAmgACQkBYQABAStNAAcHI00LAQgIAGEKAQAAKQBO"
    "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"
    "FAYGAQInIBMWDhAYA1kJPzUgJyEUDhMKEhITFyEzAjkQCgwREDc8FBULChQXERMlGAAA//8AAALZAXIDUQEHAKv/2wCgAAixAAGwoLA1KwAAAA"
    "0AogADAAEECQAAAGIAAAADAAEECQABACoAYgADAAEECQACAAgAjAADAAEECQADAEgAlAADAAEECQAEADQA3AADAAEECQAFAEYBEAADAAEECQAG"
    "ADIBVgADAAEECQAIACIBiAADAAEECQAJAHoBqgADAAEECQALAEICJAADAAEECQAMAC4CZgADAAEECQANASIClAADAAEECQAOADYDtgBDAG8AcA"
    "B5AHIAaQBnAGgAdAAgADIAMAAyADAAIABCAHIAYQBpAGwAbABlACAASQBuAHMAdABpAHQAdQB0AGUAIABvAGYAIABBAG0AZQByAGkAYwBhACwA"
    "IABJAG4AYwAuAEEAdABrAGkAbgBzAG8AbgAgAEgAeQBwAGUAcgBsAGUAZwBpAGIAbABlAEIAbwBsAGQAMQAuADAAMAA2ADsATgBPAE4ARQA7AE"
    "EAdABrAGkAbgBzAG8AbgBIAHkAcABlAHIAbABlAGcAaQBiAGwAZQAtAEIAbwBsAGQAQQB0AGsAaQBuAHMAbwBuACAASAB5AHAAZQByAGwAZQBn"
    "AGkAYgBsAGUAIABCAG8AbABkAFYAZQByAHMAaQBvAG4AIAAxAC4AMAAwADYAOwAgAHQAdABmAGEAdQB0AG8AaABpAG4AdAAgACgAdgAxAC4AOA"
    "AuADMAKQBBAHQAawBpAG4AcwBvAG4ASAB5AHAAZQByAGwAZQBnAGkAYgBsAGUALQBCAG8AbABkAEIAcgBhAGkAbABsAGUAIABJAG4AcwB0AGkA"
    "dAB1AHQAZQBFAGwAbABpAG8AdAB0ACAAUwBjAG8AdAB0ACwAIABNAGUAZwBhAG4AIABFAGkAcwB3AGUAcgB0AGgALAAgAEwAaQBuAHUAcwAgAE"
    "IAbwBtAGEAbgAsACAAVABoAGUAbwBkAG8AcgBlACAAUABlAHQAcgBvAHMAawB5AGgAdAB0AHAAcwA6AC8ALwB3AHcAdwAuAEIAcgBhAGkAbABs"
    "AGUASQBuAHMAdABpAHQAdQB0AGUALgBvAHIAZwAvAGgAdAB0AHAAOgAvAC8AaABlAGwAbABvAGEAcABwAGwAaQBlAGQALgBjAG8AbQBUAGgAaQ"
    "BzACAARgBvAG4AdAAgAFMAbwBmAHQAdwBhAHIAZQAgAGkAcwAgAGwAaQBjAGUAbgBzAGUAZAAgAHUAbgBkAGUAcgAgAHQAaABlACAAUwBJAEwA"
    "IABPAHAAZQBuACAARgBvAG4AdAAgAEwAaQBjAGUAbgBzAGUALAAgAFYAZQByAHMAaQBvAG4AIAAxAC4AMQAuACAAVABoAGkAcwAgAGwAaQBjAG"
    "UAbgBzAGUAIABpAHMAIABhAHYAYQBpAGwAYQBiAGwAZQAgAHcAaQB0AGgAIABhACAARgBBAFEAIABhAHQAOgAgAGgAdAB0AHAAcwA6AC8ALwBz"
    "AGMAcgBpAHAAdABzAC4AcwBpAGwALgBvAHIAZwAvAE8ARgBMAGgAdAB0AHAAcwA6AC8ALwBzAGMAcgBpAHAAdABzAC4AcwBpAGwALgBvAHIAZw"
    "AvAE8ARgBMAAAAAgAAAAAAAP+yADkAAAAAAAAAAAAAAAAAAAAAAAAAAAFxAAABAgEDAAMBBAATABQAFQAWABcAGAAZABoAGwAcACQAJQAmACcA"
    "KAApACoAKwAsAC0ALgAvADAAMQAyADMANAA1ADYANwA4ADkAOgA7ADwAPQBEAEUARgBHAEgASQBKAEsATABNAE4ATwBQAFEAUgBTAFQAVQBWAF"
    "cAWABZAFoAWwBcAF0A2ADhANsA3ADdAOAAtgC3AMQAtAC1AMUAggDCAIcAqwDGAL4AvwC8AJ0AqQCkAIoA2gCDAJMBBQEGAI0BBwCIAMMA3gEI"
    "AJ4AqgD1APQA9gAfACAAIQAiACMAHQAeAD4APwBAAEEAQgBDAAQABQAGAAcACAAJAAoACwAMAA0ADgAPABAAEQASAF4AXwBgAGEAowCEAIUAvQ"
    "CWAOgAhgCOAIsAogCJAJAApgCcAKcAjwCUAJUAuQCZAO8BCQEKAKUAkgELAQwAmAENAJoAmwDfANkAsgCzAIwBDgDiAOMAoQCRAO0AoADqAO4A"
    "8AC4ALAAsQDHAK4AYgBjAK0AyQEPARAAagBrAG0AbABuAGkAZABvAMsAZQDIAMoAcQBwAHIAcwDPAMwAzQDOAHUAdAB2AHcAZgDTANAA0QCvAG"
    "cA1gDUANUAaADrAHgAegB5AHsAfQB8AH8AfgCAAIEA7AC6AOQA5QC7AOYA5wDpAREBEgETARQBFQEWARcBGAEZARoBGwEcAR0BHgEfASABIQEi"
    "ASMBJAElASYBJwEoASkBKgErASwA/QD+AS0BLgEvATABMQEyATMBNAE1ATYBNwE4ATkBOgE7ATwBPQE+AT8BQAFBAUIA+AD5AUMBRAFFAUYBRw"
    "FIAUkBSgFLAUwBTQFOAU8BUAFRAVIBAQFTAVQBVQFWAVcA/wEAAPsA/AFYAVkBWgFbAVwBXQFeAV8BYAFhAWIBYwFkAWUBZgFnAWgBaQFqAWsB"
    "bAFtAW4BbwFwANcBcQFyAXMBdAF1AXYBdwF4AXkBegF7AXwBfQF+BE5VTEwCQ1IHdW5pMDBBMAd1bmkwMEIyB3VuaTAwQjMHdW5pMDNCQwd1bm"
    "kwMEI5B3VuaTIyMTUHdW5pMjIxOQd1bmkwM0E5CWVzdGltYXRlZAd1bmkwMzk0B3VuaTIxMTMHQW1hY3JvbgdhbWFjcm9uB3plcm8udGYGb25l"
    "LnRmBnR3by50Zgh0aHJlZS50Zgdmb3VyLnRmB2ZpdmUudGYGc2l4LnRmCHNldmVuLnRmCGVpZ2h0LnRmB25pbmUudGYGQWJyZXZlBmFicmV2ZQ"
    "dBb2dvbmVrB2FvZ29uZWsHRW1hY3JvbgdlbWFjcm9uCkVkb3RhY2NlbnQKZWRvdGFjY2VudAdFb2dvbmVrB2VvZ29uZWsGRWNhcm9uBmVjYXJv"
    "bg1PaHVuZ2FydW1sYXV0DW9odW5nYXJ1bWxhdXQHSW1hY3JvbgdpbWFjcm9uB0lvZ29uZWsHaW9nb25lawpDZG90YWNjZW50CmNkb3RhY2Nlbn"
    "QGU2FjdXRlBnNhY3V0ZQdVbWFjcm9uB3VtYWNyb24FVXJpbmcFdXJpbmcNVWh1bmdhcnVtbGF1dA11aHVuZ2FydW1sYXV0B1VvZ29uZWsHdW9n"
    "b25lawZOYWN1dGUGbmFjdXRlBk5jYXJvbgZuY2Fyb24GWmFjdXRlBnphY3V0ZQpaZG90YWNjZW50Cnpkb3RhY2NlbnQESGJhcgRoYmFyCkdkb3"
    "RhY2NlbnQKZ2RvdGFjY2VudAd1bmkwMTIzB3VuaTAxM0IHdW5pMDEzQwZUY2Fyb24GbGNhcm9uBkxjYXJvbgZ0Y2Fyb24HdW5pMDE0NQd1bmkw"
    "MTQ2BlJhY3V0ZQZyYWN1dGUGUmNhcm9uBnJjYXJvbgZEY3JvYXQGRGNhcm9uBmRjYXJvbgd1bmkwMTM2B3VuaTAxMzcHdW5pMDEyMgd1bmkwMj"
    "E4B3VuaTAxNjIHdW5pMDIxQQlhY3V0ZWNvbWIOYWN1dGVjb21iLmNhc2UHdW5pMDMwNgx1bmkwMzA2LmNhc2UJY2Fyb24uYWx0B3VuaTAzMEML"
    "dW5pMDMwQy5hbHQMdW5pMDMwQy5jYXNlB3VuaTAzMjcHdW5pMDMwMgx1bmkwMzAyLmNhc2UHdW5pMDMyNgd1bmkwMzA4DHVuaTAzMDguY2FzZQ"
    "d1bmkwMzA3DHVuaTAzMDcuY2FzZQRFdXJvB3VuaTIwNzQJZ3JhdmVjb21iDmdyYXZlY29tYi5jYXNlB3VuaTAzMEIMdW5pMDMwQi5jYXNlB3Vu"
    "aTAzMDQMdW5pMDMwNC5jYXNlB3VuaTAwQjUHdW5pMDMyOAx1bmkwMzI4LmNhc2UHdW5pMDMwQQx1bmkwMzBBLmNhc2UHdW5pMDIxOQd1bmkwME"
    "FEB3RjZWRpbGwHdW5pMDE2Mwd1bmkwMjFCCXRpbGRlY29tYg50aWxkZWNvbWIuY2FzZQABAAH//wAPAAEAAgAOAAAAAAAAALQAAgAbAA8ADwAB"
    "ABEAEwABABUAFwABABkAGgABABwAHQABACAAIwABACcAKQABACsALQABAC8AMAABADMANwABADoAPQABAEEAQgABALwA+AABAQMBEwABARUBIQ"
    "ABASMBKwABAS0BPgABAUABSwABAUwBTwADAVEBWwADAV4BYQADAWIBYgABAWMBZAADAWYBaQADAWoBagABAWwBbgABAW8BcAADAAEAAgAAAAwA"
    "AAAUAAEAAgFUAVcAAQAWAUwBTQFOAU8BUQFTAVUBVgFYAVkBWgFbAV4BXwFgAWEBYwFkAWgBaQFvAXAAAQAAAAoALgBWAANERkxUABRncmVrAB"
    "RsYXRuABQABAAAAAD//wADAAAAAQACAANrZXJuABRtYXJrABpta21rACAAAAABAAAAAAABAAEAAAACAAIAAwAEAAoVRCBeIKQAAgAIAAIACg0E"
    "AAEBFgAEAAAAhgIKAhACFgIkAioCNAJWAnAMTAJ+DJQMcALoA1YMiAN4A84MEAyUBNgFXgy6DMAFqAcWCFAMOgy0CZIMegyOCZgMtAmmCawKtg"
    "y0DLQLLAzmDPAMMAuqC7wMMAvyC/4L+AxwC/4L/gwQDHoMlAxwDHoMTAxMDEwMTAxMDEwMTAy0DLQMtAy0DLQMtAy0DLQMcAxwDHAMcAx6DHoM"
    "egx6DIgMiAyIDIgMKgyUDJQMlAyUDJQMOgy0DDAMMAy6DOYMOgyUDEwMtAxMDGYMcAx6DHAMegxwDHoMcAx6DIgMiAy0DLQMugzmDLQMtAzADK"
    "oM8Ay0DJQMjgyUDKoMtAy6DOYMugzADMAM5gzwDPAAAgAoAAYABwAAAAkAEAACABIAFQAKABcAGgAOAB0AHwASACEAIgAVACQAJwAXACsAMAAb"
    "ADIANgAhADoAPAAmAD4AQQApAH8AfwAtAIQAhAAuAIYAhgAvAJYAlgAwAKwArQAxALAAsAAzALUAtgA0ALoAyQA2AMsA1wBGANsA2wBTAN0A4Q"
    "BUAOYA5wBZAPEA9QBbAPgA+ABgAQMBDgBhAREBEQBtARMBEwBuARYBFgBvARgBGgBwASQBJABzASYBJgB0ATQBNQB1ATcBNwB3ATkBOQB4AT4B"
    "QQB5AUYBSwB9AWoBagCDAWwBbACEAW4BbgCFAAEAgAAQAAEACf/4AAMACQAUAA7/6gBc/7QAAQAO/+UAAgAG/+kAB//tAAgACf/bAAwAJAAN/9"
    "EAUwAfAHwAHwCE/8kArP/JAK3/yQAGAAb/5AAM/+0ADv/pAFP/5wBc/+QAfP/nAAMACf/pAAz/7QAN/+kAGgAP/+0AJP/tACb/7QAn/+QAKf/y"
    "ALX/8gC8/+0Avf/tAL7/7QC//+0AwP/tAMH/7QDC/+0Aw//yAMT/8gDF//IAxv/yAMf/8gDI//IAyf/yAOb/5AD1/+QBA//tAQT/8gEF/+0BBv"
    "/yABsAD//aABj/4AAiABcAKf/qAJb/jgC1/+oAvP/aAL3/2gC+/9oAv//aAMD/2gDB/9oAwv/aAMP/6gDE/+oAxf/qAMb/6gDH/+oAyP/qAMn/"
    "6gED/9oBBP/qAQX/2gEG/+oBNAAXAUoAFwFLABcACAAi/+0AJP/kACf/0QDm/9EA9f/RATT/7QFK/+0BS//tABUAD//kACn/7wC1/+8AvP/kAL"
    "3/5AC+/+QAv//kAMD/5ADB/+QAwv/kAMP/7wDE/+8Axf/vAMb/7wDH/+8AyP/vAMn/7wED/+QBBP/vAQX/5AEG/+8AQgAR/9EAFf/RAB3/0QAf"
    "/9EAK//fACz/3wAt/98AMf/IADf/3wA5/98APf/VAD7/zgA//84AQf/OALL/3wC2/98Auv/RALv/3wDK/9EAy//fAND/3wDR/98A0v/fANP/3w"
    "DY/8gA2f/IANr/yADb/8gA3f/RAN7/0QDf/9EA4P/RAOH/0QDo/98A6f/fAOr/3wDr/98A7P/fAO3/1QDu/9UA7//VAPD/1QDx/84A8v/OAQj/"
    "3wEK/98BDP/fAQ7/3wES/8gBFP/IARX/0QEW/98BF//RARj/3wEc/9UBHv/VASD/1QEi/9UBLf/RAS//0QE//98BQf/fAUT/0QFF/9EBRv/fAW"
    "L/yAAhAA//rgAY/70AJv/jACf/7QAo/+0AKf/kADv/7QC1/+QAvP+uAL3/rgC+/64Av/+uAMD/rgDB/64Awv+uAMP/5ADE/+QAxf/kAMb/5ADH"
    "/+QAyP/kAMn/5ADm/+0A9P/tAPX/7QD2/+0BA/+uAQT/5AEF/64BBv/kARr/7QFI/+0Bav/tABIADwAcACYAEwAn/9oAQgATALwAHAC9ABwAvg"
    "AcAL8AHADAABwAwQAcAMIAHADm/9oA9f/aAPcAEwEDABwBBQAcASgAEwEqABMAWwAP/70AEf/kABX/5AAY/9oAHf/kAB//5AAiACYAJAATACUA"
    "EwAnABMAKf/aACv/0QAs/9EALf/RAC//0QA1/+0ANv/tADf/0QA5/9EAO//tAJb/ogCy/9EAtf/aALb/0QC6/+QAu//RALz/vQC9/70Avv+9AL"
    "//vQDA/70Awf+9AML/vQDD/9oAxP/aAMX/2gDG/9oAx//aAMj/2gDJ/9oAyv/kAMv/0QDQ/9EA0f/RANL/0QDT/9EA3f/kAN7/5ADf/+QA4P/k"
    "AOH/5ADmABMA5//tAOj/0QDp/9EA6v/RAOv/0QDs/9EA9P/tAPUAEwED/70BBP/aAQX/vQEG/9oBCP/RAQr/0QEM/9EBDv/RARX/5AEW/9EBF/"
    "/kARj/0QEa/+0BJP/tASb/7QEt/+QBLv/RAS//5AEw/9EBMf/RATQAJgE5/+0BP//RAUH/0QFE/+QBRf/kAUb/0QFI/+0BSgAmAUsAJgFq/+0A"
    "TgAP/9EAEf/tABX/7QAY/+QAHf/tAB//7QAiABwAJAATACcADgAp/+QAK//pACz/6QAt/+kAL//kADf/6QA5/+kAsv/pALX/5AC2/+kAuv/tAL"
    "v/6QC8/9EAvf/RAL7/0QC//9EAwP/RAMH/0QDC/9EAw//kAMT/5ADF/+QAxv/kAMf/5ADI/+QAyf/kAMr/7QDL/+kA0P/pANH/6QDS/+kA0//p"
    "AN3/7QDe/+0A3//tAOD/7QDh/+0A5gAOAOj/6QDp/+kA6v/pAOv/6QDs/+kA9QAOAQP/0QEE/+QBBf/RAQb/5AEI/+kBCv/pAQz/6QEO/+kBFf"
    "/tARb/6QEX/+0BGP/pAS3/7QEu/+QBL//tATD/5AEx/+QBNAAcAT//6QFB/+kBRP/tAUX/7QFG/+kBSgAcAUsAHABQABH/5AAV/+QAHf/kAB//"
    "5AAp/+0AK//uACz/7gAt/+4AL//tADH/6wA3/+4AOf/uAD3/5AA+/+0AQf/tALL/7gC1/+0Atv/uALr/5AC7/+4Aw//tAMT/7QDF/+0Axv/tAM"
    "f/7QDI/+0Ayf/tAMr/5ADL/+4A0P/uANH/7gDS/+4A0//uANj/6wDZ/+sA2v/rANv/6wDd/+QA3v/kAN//5ADg/+QA4f/kAOj/7gDp/+4A6v/u"
    "AOv/7gDs/+4A7f/kAO7/5ADv/+QA8P/kAPH/7QDy/+0BBP/tAQb/7QEI/+4BCv/uAQz/7gEO/+4BEv/rART/6wEV/+QBFv/uARf/5AEY/+4BHP"
    "/kAR7/5AEg/+QBIv/kAS3/5AEu/+0BL//kATD/7QEx/+0BP//uAUH/7gFE/+QBRf/kAUb/7gFi/+sAAQAyABEAAwAn/9EA5v/RAPX/0QABADIA"
    "LABCAA8AHAAR/+0AFf/tAB3/7QAf/+0AK//jACz/4wAt/+MAMf/0ADf/4wA5/+MAPP/0ALL/4wC2/+MAuv/tALv/4wC8ABwAvQAcAL4AHAC/AB"
    "wAwAAcAMEAHADCABwAyv/tAMv/4wDQ/+MA0f/jANL/4wDT/+MA2P/0ANn/9ADa//QA2//0AN3/7QDe/+0A3//tAOD/7QDh/+0A6P/jAOn/4wDq"
    "/+MA6//jAOz/4wEDABwBBQAcAQj/4wEK/+MBDP/jAQ7/4wES//QBFP/0ARX/7QEW/+MBF//tARj/4wEt/+0BL//tATf/9AE//+MBQf/jAUT/7Q"
    "FF/+0BRv/jAWL/9AFs//QBbv/0AB0AJgATACkAFgAx/+UAOAAMAEr/5wBLABkATf/nAE4AGQBSABkAgwAZAIUAGQCGAB0AtQAWAMMAFgDEABYA"
    "xQAWAMYAFgDHABYAyAAWAMkAFgDY/+UA2f/lANr/5QDb/+UBBAAWAQYAFgES/+UBFP/lAWL/5QAfACUAHAAp//MALgATADEADwA8ABAAPgAaAD"
    "8AGABAABUAQQAaALX/8wDD//MAxP/zAMX/8wDG//MAx//zAMj/8wDJ//MA2AAPANkADwDaAA8A2wAPAPEAGgDyABoBBP/zAQb/8wESAA8BFAAP"
    "ATcAEAFiAA8BbAAQAW4AEAAEAD4AGgBBABoA8QAaAPIAGgANAA8AFAAn/+0AvAAUAL0AFAC+ABQAvwAUAMAAFADBABQAwgAUAOb/7QD1/+0BAw"
    "AUAQUAFAABAAwAHwABAIb/eAAEAAb/0QAH/+EACQAfAAz/yQAGABgAHAAk/74AJf/aACYAHAA//9EAQAAcAAEANAAUAAIAJv/tAC4AGwAEABj/"
    "xwAkABMAOP/MAED/7QAGACP/5AAk/6cAJf/RADT/6wA//9QAQAAUAAIAJf/kADIAOAACACQAEQAlABIAAwAk/9oAJf/kACb/7QABAC7/6wABAC"
    "UAEwAFABf/5AAk/+QAJf/tACb/7QCW/7oAAgAzADcANQAfAAEAJf/kAAEAJf/tAAkAGP+YACMAEQAkACYAJQAcAC4AEwA1/74AOP/HADr/xwCW"
    "/4MAAgAYABUAJP/tAAIANAAcAD8ADAACAxAABAAABCAGRgAYABAAAP/4AAAAAAAAAAD/8QAAAAAAAAAAAAAAAP/H/74AAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAA//QAAAAA/77/tAAAAAD/7//tAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/5P/aAAAAAAAAAAD/7QAAAAAAAP/a/9H/"
    "7QAAAAD/2wAAABP/6AAAAAAAAAAA/9j/1gAA/77/vgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/uv/ZAAAAAAAA/+QAAAAAAAAAAAAAAA"
    "AAAAAA/+T/6wAAAAAAAAAAAAAAAAAAAAAAAP/0//UAAAAAAAAAAAAA/9r/yAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/+oAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAP/R/7QAAAAAAAAAAAAA/+QAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/7//tAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAP/pAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/+0AAAAA//YAAP/t/8gAAAARAAAAAAAAAAAAAAAAAAAAAP/tAAAAAAAAAAAA"
    "GAAAAAAAAAAAAAAAAAAAAAAAAP/kAAAAAAAA/+QAAAAAAAAAAAAAAAAAAAAA/+T/5AAAAAAAAAAA/6r/2v/H/77/xwAA/9r/vgAAAAAAAP+9AB"
    "4AEwAAAAD/qv/R/7T/vv/a/93/xAAA/+0AAAAA/6sAEwAAAAAAAAAA/+sAAAAS/+0AAAAAAAAAAAAAAAD/7QAA//AAAAAAAAAAAAAAAAAAAAAA"
    "/+QAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA0AAAAAAAAAAAAAP/rAAD/6QAAAAAAAAAAAAAAAAAAAAwAAAAcAAAAAA"
    "AAAAD/2wAMABwAAP/tAAAAAAAA/9oAAAAA/6D/owAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/0f/kAAAAAQCGAA8AEQASABMAFwAaAB0A"
    "IAAiACMAJwAoACsALQAuADAANQA2ADkAOwA8AD0APgBBAEIASgBLAE0ATgBSAIMAhQCWALAAtQC2ALoAuwC8AL0AvgC/AMAAwQDCAMMAxADFAM"
    "YAxwDIAMkAygDLAMwAzQDOAM8A0ADRANIA0wDUANUA1gDXAN0A3gDfAOAA4QDiAOMA5ADlAOYA5wDtAO4A7wDwAPEA8gD0APUA9gD3APgBAwEE"
    "AQUBBgEHAQgBCQEKAQsBDAENAQ4BEQETARUBFgEXARgBGgEeASABIgEkASYBJwEoASkBKgE0ATUBNwE5AToBPAE+AT8BQAFBAUUBRgFIAUoBSw"
    "FqAWwBbgACAFsADwAPAAQAEQARAAsAEgASAAMAEwATAAIAFwAXAAYAGgAaABYAHQAdAAMAIAAgABIAIgAiABAAIwAjAAoAJwAnABEAKAAoAA8A"
    "KwArAAkALQAtAAEALgAuABUAOQA5ABcAOwA7AAcAPAA8AA4APQA9AAUAPgA+AA0AQQBBAA0AQgBCAAwASgBKABMASwBLAAgATQBNABMATgBOAA"
    "gAUgBSAAgAgwCDAAgAhQCFAAgAlgCWAAIAsACwABYAtQC1AAEAtgC2AAMAugC6AAIAuwC7AAEAvADCAAQAygDKAAsAywDLAAkAzADPAAIA0ADT"
    "AAEA1ADXAAYA3QDhAAMA4gDlAAoA5gDmABEA7QDwAAUA8QDyAA0A9AD0AAcA9QD1ABEA9gD2AA8A9wD3AAwA+AD4AAMBAwEDAAQBBQEFAAQBBw"
    "EHAAIBCAEIAAEBCQEJAAIBCgEKAAEBCwELAAIBDAEMAAEBDQENAAIBDgEOAAEBEQERAAYBEwETAAYBFQEVAAsBFgEWAAkBFwEXAAsBGAEYAAkB"
    "GgEaAAcBHgEeAAUBIAEgAAUBIgEiAAUBJwEnAA8BKAEoAAwBKQEpAA8BKgEqAAwBNAE0ABABNQE1ABQBNwE3AA4BOgE6ABIBPAE8ABIBPgE+AA"
    "MBPwE/ABUBQAFAAAMBQQFBABQBRQFFAAsBRgFGAAkBSAFIAAcBSgFLABABagFqAAcBbAFsAA4BbgFuAA4AAgBSAA8ADwAEABEAEQACABUAFQAC"
    "AB0AHQACAB8AHwACACIAIgANACcAJwAOACgAKAAPACkAKQADACsALQABAC8ALwAMADEAMQAGADYANgAIADcANwABADkAOQABADsAOwAHADwAPA"
    "ALAD0APQAFAD4APgAKAEEAQQAKAEIAQgAJALIAsgABALUAtQADALYAtgABALoAugACALsAuwABALwAwgAEAMMAyQADAMoAygACAMsAywABANAA"
    "0wABANgA2wAGAN0A4QACAOYA5gAOAOcA5wAIAOgA7AABAO0A8AAFAPEA8gAKAPQA9AAHAPUA9QAOAPYA9gAPAPcA9wAJAQMBAwAEAQQBBAADAQ"
    "UBBQAEAQYBBgADAQgBCAABAQoBCgABAQwBDAABAQ4BDgABARIBEgAGARQBFAAGARUBFQACARYBFgABARcBFwACARgBGAABARoBGgAHARwBHAAF"
    "AR4BHgAFASABIAAFASIBIgAFASQBJAAIASYBJgAIASgBKAAJASoBKgAJAS0BLQACAS4BLgAMAS8BLwACATABMQAMATQBNAANATcBNwALATkBOQ"
    "AIAT8BPwABAUEBQQABAUQBRQACAUYBRgABAUgBSAAHAUoBSwANAWIBYgAGAWoBagAHAWwBbAALAW4BbgALAAQAAAABAAgAAQAMADQABAC2ATAA"
    "AgAGAUwBTwAAAVEBWwAEAV4BYQAPAWMBZAATAWYBaQAVAW8BcAAZAAIAFQAPAA8AAAARABMAAQAVABcABAAZABoABwAcAB0ACQAgACMACwAnAC"
    "kADwArAC0AEgAvADAAFQAzADcAFwA6AD0AHABBAEIAIAC8APgAIgEDARMAXwEVASEAcAEjASsAfQEtAT4AhgFAAUsAmAFiAWIApAFqAWoApQFs"
    "AW4ApgAbAAALQgAAC0gAAAtOAAALVAAAC1oAAQBuAAALYAACCoQAAAtaAAALYAACCooAAAtmAAALbAAAC3IAAAt4AAALfgAAC4QAAAuKAAALkA"
    "AAC5YAAAxCAAMAdAADAHQAAAucAAALogAAC6gAAAuuAAEAAAKYAAEA3QAAAKkG9AAABvoHAAXOAAAJdgAABUoAAAk0AAAHMAAAB0IHSAlkAAAI"
    "jAAABVAAAAVWAAAHnAAAB6IHqAlMAAAFXAAACM4I1AjaAAAI5gAACDgAAAViB2YHbAdyCNQAAAkQAAAJlAAAB8wAAAmgAAAItgAACA4IFAgaCC"
    "AFaAAABtYAAAVuAAAIXAAABwYAAAcMBxIF2gAACYIAAAk6CUAJRgAABXQAAAdUB1oImAAACOwAAAV6AAAIRAAACVgAAAWAAAAIvAjCCMgAAAWG"
    "AAAFjAAACPIAAAhEAAAFkgd+B4QHigWYAAAJHAAACb4AAAfSAAAJ0AnWCOAAAAcGB/wIAggIBZ4AAAbEAAAJvgAACGgAAAWkAAAG+gcABaoAAA"
    "b6BwAFsAAABvoHAAW2AAAG+gcABbwAAAb6BwAFwgAABvoHAAXIAAAG+gcAB94AAAcMBxIGoAAABwwHEgasAAAHDAcSBu4AAAcMBxIGsgAABwwH"
    "EgfqAAAHDAcSBqYAAAcMBxIFzgAABdQAAAXaAAAF4AAABeYAAAdCB0gF7AAAB0IHSAXyAAAHQgdIByQAAAdCB0gF+AAAB1QHWgX+AAAHVAdaBg"
    "QAAAdUB1oHKgAAB1QHWgYKAAAHogeoBhAAAAeiB6gGFgAAB6IHqAYcAAAHogeoBiIAAAmyCbgGKAAACbIJuAYuAAAJsgm4BjQAAAmyCbgGOgAA"
    "CDgAAAZAB2YHbAdyBkYHZgdsB3IGTAdmB2wHcgZSB2YHbAdyBlgHZgdsB3IGXggUCBoIIAZkCBQIGgggBmoIFAgaCCAGcAgUCBoIIAZ2AAAG1g"
    "AABnwAAAhEAAAGggd+B4QHigaIB34HhAeKBo4HfgeEB4oGlAd+B4QHigaaB34HhAeKBqAH/AgCCAgGpgf8CAIICAasB/wIAggIBrIH/AgCCAgG"
    "uAAABsQAAAa+AAAGxAAABsoAAAfMAAAG4gAAB9IAAAbQAAAG1gAABtwAAAhcAAAG4gAACGgAAAkiAAAJKAAABugAAAb6BwAG7gAABwwHEgb0AA"
    "AG+gcABwYAAAcMBxIHGAAAB0IHSAceAAAHVAdaByQAAAdCB0gHKgAAB1QHWgcwAAAHQgdIBzYAAAdUB1oHPAAAB0IHSAdOAAAHVAdaB2AHZgds"
    "B3IHeAd+B4QHigeQAAAHogeoB5YAAAmyCbgHnAAAB6IHqAeuAAAJdgAAB7QAAAmCAAAHugAACXYAAAfAAAAJggAAB8YAAAfMAAAIUAAAB9IAAA"
    "fYCBQIGgggB94H/AgCCAgH5AgUCBoIIAfqB/wIAggIB/AIFAgaCCAH9gf8CAIICAgOCBQIGgggCCYAAAg4AAAILAAACEQAAAgyAAAIOAAACD4A"
    "AAhEAAAISgAACFwAAAhQAAAIaAAACFYAAAhcAAAIYgAACGgAAAhuAAAIdAAACHoAAAiMAAAIgAAACOwAAAiGAAAIjAAACJIAAAjsAAAImAAACJ"
    "4AAAjOCNQIpAAACLwIwgiqAAAIsAAACLYAAAi8CMIIyAAACM4I1AjaAAAJ0AnWCOAAAAjmAAAI7AAACPIAAAj4AAAI/gAACRAAAAkEAAAJHAAA"
    "CQoAAAkQAAAJFgAACRwAAAkiAAAJKAAACS4AAAk0AAAJOglACUYAAAlMAAAJUgAACVgAAAleAAAJZAAACWoAAAlwAAAJdgAACXwAAAmCAAAJlA"
    "AACYgAAAm+AAAJjgAACZQAAAmaAAAJoAAACaYAAAmgAAAJpgAACawAAAmyCbgJvgAACcQAAAnQCdYJygAACdAJ1gncAAAJ0AnWCdwAAAABAU0C"
    "nAABAVQCnAABAVQAAAABAT8AAAABAX4CnAABAVgCnAABATcCnAABARwB8AABAR4DHAABARwAAAABAbsB8AABAbsAAAABAR8B8AABAN0B8AABAQ"
    "QB8AABAVkDcwABAVkDUQABAVkDYwABAVkDHAABATQDdQABAYADdQABAVkDTQABAWUCnAABAWX/RQABARgB8AABARP/RQABAQoDdQABAVYDdQAB"
    "AS8DcwABAPkC2AABAUAC1wABARwC1gABAMIDdQABAQ4DdQABAOcDcwABAOcDYwABAH4C2AABAMUC1wABAKEC1gABAKECzwABAW0DUQABAVkDdQ"
    "ABAaUDdQABAX4DcwABAX4DUQABAX4DYwABAScDdQABAXMDdQABAUwDcwABAUwDYwABAX8DdQABATECsQABAPwC2AABAUMC1wABAR8C1gABAR8C"
    "sQABAR8CzwABAPoC2AABAUEC1wABAR0C1gABAR0CzwABASgC1wABAQQCzwABAQMAAAABATADbQABAVgDYwABAVgAAAABATcDbQABAQwC0AABAV"
    "kDUwABAR0CsQABAVkCnAABAVkAAAABAo4AAAABAR0B8AABARUAAAABAgYAAAABAS8DTQABARwCnAABAS8DYwABARwCzwABAS8CnAABARsB8AAB"
    "AS8DbQABASIAAAABAgoAAAABARwC0AABARsAAAABAf0ACgABAZwDgwABAugCnAABAX4AAAABArAACgABAU8C1wABAikB8AABAR8AAAABAgQACg"
    "ABAOcDTQABAKECnAABAOcCnAABAOUAAAABAUsAAAABAYwDdQABATwC1wABAWUDYwABARgCzwABAVcDdQABAUkAAAABAQsAAAABAUwDTQABAR0C"
    "nAABAUwDXQABAR0DIAABAWoDgwABAU0C1wABAiYB8AABAR0AAAABAgEACgABAUwCnAABAoMCnAABAUwAAAABAbgAAAABAZQDdQABAVUC1wABAW"
    "0DbQABAUIAAAABATEC0AABAR4AAAABAV4DdQABATAC1wABATcDYwABATcAAAABAQwCzwABAQIAAAABAXMCnAABAXMAAAABAXIDUwABASkCsQAB"
    "AXIDYwABAV4AAAABASkCzwABASkB8AABAUQDBgABAPb/BQABAJD/BQABATUDbQABATUAAAABAIECqAABANUCmgABAKcAAAABAQ0CnAABATMCnA"
    "ABAQ0AAAABAO8AAAABAW0CnAABASv/BQABATEB8AABAQf/BQABAVoDdQABAQEC1wABATMDbQABAUcAAAABAN0C0AABAIAAAAABAaQCnAABAa4A"
    "AAABAU0DbQABAVcAAAABASoDHAABAi4ClwABASoAAAABAUoCnAABASj/BQABARwDHAABAQX/BQABAXICnAABAUf/BQABAWUDbQABAWUAAAABAR"
    "gC0AABARMAAAABAUn/RQABAQv/RQABATACnAABATL/BQABATUCnAABAR7/BQABAKEB8AABAJcAAAABAQ8ACgABAQwB8AABAPT/BQABAO//RQAB"
    "AL4B8AABAQMCzwABANj/BQAGABAAAQAKAAAAAQAMAAwAAQAUACoAAQACAVQBVwACAAAACgAAABAAAQBsAAAAAQCFAAAAAgAGAAwAAQBs/0UAAQ"
    "Bu/wUABgAQAAEACgABAAEADAAMAAEAPAEIAAEAFgFMAU0BTgFPAVEBUwFVAVYBWAFZAVoBWwFeAV8BYAFhAWMBZAFoAWkBbwFwABYAAABaAAAA"
    "YAAAAGYAAABsAAAAcgAAAHgAAAByAAAAeAAAAH4AAACEAAAAigAAAJAAAACWAAAAnAAAAKIAAACoAAAArgAAAVoAAAC0AAAAugAAAMAAAADGAA"
    "EARAHwAAEARgKcAAEAkAHwAAEAkAKcAAEAxQHwAAEAxQKcAAEApwHwAAEApwKcAAEARwHwAAEARwKcAAEAiwHwAAEAkwKcAAEAngHwAAEAsAKc"
    "AAEAlgHwAAEAhQHwAAEAhQKcAAEAuQHwAAEAuQKcABYALgA0ADoAQABGAEwAUgBYAF4AZABqAHAAdgB8AIIAiACOAJQAmgCgAKYArAABAGgC1w"
    "ABAG0DdQABAJACsQABAJADUwABAMUC0AABAMUDbQABAMUC1gABAMUDcwABAKcCzwABAKcDYwABAEcCzwABAEcDYwABAGgC2AABAG4DdQABAM4C"
    "1wABAM4DgwABAJYCnAABAJYDTQABAIUDIAABAIUDXQABALkCsQABALkDUQAAAAEAAAAKAEoAvAADREZMVAAUZ3JlawAUbGF0bgAYAA4AAAAKAA"
    "FNT0wgACAAAP//AAgAAAABAAIAAwAFAAYABwAIAAD//wABAAQACWFhbHQAOGNhc2UAQGNjbXAARmZyYWMATmxvY2wAVG9yZG4AWnBudW0AYHN1"
    "cHMAZnRudW0AbAAAAAIAAAABAAAAAQAPAAAAAgACAAUAAAABAAoAAAABAAgAAAABAAsAAAABAA0AAAABAAkAAAABAA4AEAAiAMQA8gJCAkICiA"
    "PgA+AC0gL0AxQDUAOOA7ADyAPgAAEAAAABAAgAAgBOACQA+QD+AP8BAAEBAQIAVwBmAFcAZgAFAAYABwAIAAkACgALAAwADQAOAUkBagFLAU0B"
    "TwFTAVYBWQFbAV8BYQFkAWcBaQFuAXAAAQAkAAUACgALAAwADQAOAA8AHQApADcA+QD6APsA/AD9AP4A/wEAAQEBAgFHAUgBSgFMAU4BUQFVAV"
    "gBWgFeAWABYwFmAWgBbQFvAAMAAAABAAgAAQI+AAQADgAUABoAIAACAGUA+gACAF4A+wACAF8A/AACAP0BXQAGAAAABAAOACAAXABuAAMAAAAB"
    "ACYAAQA0AAEAAAADAAMAAAABABQAAgAaACIAAQAAAAQAAQABADEAAQACAVQBZgABAAsBTAFOAVEBVQFYAVoBXgFgAWMBaAFvAAMAAQK4AAECuA"
    "AAAAEAAAADAAMAAQASAAECpgAAAAEAAAAEAAEAZgAPABAAEQASABMAFAAVABYAFwAYABkAGgAbABwAHQAeAB8AIAAhACIAIwAkACUAJgAnACgA"
    "lgCkAKcAsACzALQAugC8AL0AvgC/AMAAwQDCAMoAzADNAM4AzwDUANUA1gDXANwA3QDeAN8A4ADhAOIA4wDkAOUA5gDzAPUA9gD4AQMBBQEHAQ"
    "kBCwENAQ8BEQETARUBFwEZARsBHQEfASEBIwElAScBKQErAS0BLwEyATQBNgE4AToBPAE+AUABQgFEAUUBRwFJAUoBSwABAAAAAQAIAAIAIAAN"
    "AWIBTQFPAVMBVgFZAVsBXwFhAWQBZwFpAXAAAQANADEBTAFOAVEBVQFYAVoBXgFgAWMBZgFoAW8ABgAAAAIACgAcAAMAAAABAXQAAQAkAAEAAA"
    "AGAAMAAQASAAEBYgAAAAEAAAAHAAEADAFNAU8BUwFWAVkBWwFfAWEBZAFnAWkBcAABAAAAAQAIAAIADgAEAUkBagFLAW4AAQAEAUcBSAFKAW0A"
    "AQAAAAEACAACAA4ABABlAF4AXwFdAAIAAQAGAAkAAAAEAAAAAQAIAAEALAACAAoAIAACAAYADgBoAAMAhgAJAGkAAwCGAAcAAQAEAGoAAwCGAA"
    "kAAQACAAYACAAGAAAAAgAKACQAAwABAHwAAQASAAAAAQAAAAwAAQACAA8AKQADAAEAYgABABIAAAABAAAADAABAAIAHQA3AAEAAAABAAgAAgAO"
    "AAQAVwBmAFcAZgABAAQADwAdACkANwABAAAAAQAIAAEABv8MAAIAAQD5AQIAAAABAAAAAQAIAAEABgD0AAIAAQAFAA4AAAABAAAAAQAIAAIAHg"
    "AMAU0BTwFTAVYBWQFbAV8BYQFkAWcBaQFwAAEADAFMAU4BUQFVAVgBWgFeAWABYwFmAWgBbwAAAAAAAQAAAAA="
)


if __name__ == "__main__":
    if WEB:
        yahoo_bootstrap(sys.argv)          # loads the frozen tcf_yahoo_cache.json shipped with the web page
        game = Game()
        asyncio.ensure_future(game.run_async())
    else:
        yahoo_bootstrap(sys.argv)          # step 1: install yfinance + download/freeze Yahoo data (first run only)
        Game().run()                       # step 2: play
