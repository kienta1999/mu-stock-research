#!/usr/bin/env python3
"""MU decision snapshot — everything quantitative the /mu-signal skill needs.

Prints a markdown report: price/technicals, relative strength, valuation,
memory-cycle indicators (margin + inventory trajectory), analyst view, and
peer context. Indicator math mirrors ml-stock-forward-return/scripts/features.py
(Wilder RSI, MACD(12,26,9), SMA distances, z-scores) so the numbers are
consistent with the ranker project.

Usage:
    uv run python scripts/snapshot.py            # full report for MU
    uv run python scripts/snapshot.py --ticker X # any other ticker
"""

import argparse
import math
import sys

import pandas as pd
import yfinance as yf

PEERS = ["NVDA", "WDC", "000660.KS"]  # demand proxy, NAND comp, HBM comp (SK Hynix)

# Static reference bands for cycle context (update if regime durably changes).
# MU historical ranges pre-HBM-supercycle: P/B 0.8-3.5 (2018 peak ~3.3),
# gross margin cycle peaks ~61% (FY2018), troughs negative (FY2023).
MU_PB_BAND = (0.8, 3.5)
MU_GM_PEAK_HIST = 0.61


def fmt(x, pct=False, nd=2):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    if pct:
        return f"{x * 100:.{nd}f}%"
    if isinstance(x, float) and abs(x) >= 1e9:
        return f"{x / 1e9:.1f}B"
    return f"{x:,.{nd}f}" if isinstance(x, float) else str(x)


def wilder_rsi(close: pd.Series, n: int = 14) -> float:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(com=n - 1, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(com=n - 1, adjust=False).mean()
    rsi = 100 - 100 / (1 + gain / loss)
    return float(rsi.iloc[-1])


def technicals(px: pd.DataFrame) -> dict:
    c = px["Close"]
    out = {"price": float(c.iloc[-1]), "asof": str(px.index[-1].date())}
    out["ret_5d"] = float(c.pct_change(5).iloc[-1])
    out["ret_21d"] = float(c.pct_change(21).iloc[-1])
    out["ret_63d"] = float(c.pct_change(63).iloc[-1])
    out["ret_252d"] = float(c.pct_change(252).iloc[-1]) if len(c) > 252 else None

    out["rsi_14"] = wilder_rsi(c)

    ema12 = c.ewm(span=12, adjust=False).mean()
    ema26 = c.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    macd_signal = macd_line.ewm(span=9, adjust=False).mean()
    out["macd_hist"] = float((macd_line - macd_signal).iloc[-1])
    out["macd_hist_5d_ago"] = float((macd_line - macd_signal).iloc[-6])

    sma20 = c.rolling(20).mean()
    sma50 = c.rolling(50).mean()
    sma200 = c.rolling(200).mean()
    out["sma50"] = float(sma50.iloc[-1])
    out["sma200"] = float(sma200.iloc[-1])
    out["dist_sma50"] = float(c.iloc[-1] / sma50.iloc[-1] - 1)
    out["dist_sma200"] = float(c.iloc[-1] / sma200.iloc[-1] - 1)
    out["golden_cross"] = bool(sma50.iloc[-1] > sma200.iloc[-1])

    hi_52w = float(c.rolling(min(252, len(c))).max().iloc[-1])
    out["hi_52w"] = hi_52w
    out["dist_52w_high"] = float(c.iloc[-1] / hi_52w - 1)

    std20 = c.rolling(20).std()
    out["zscore_20d"] = float((c.iloc[-1] - sma20.iloc[-1]) / std20.iloc[-1])

    r = (c / c.shift(1)).apply(math.log)
    out["vol_20d_ann"] = float(r.rolling(20).std().iloc[-1] * math.sqrt(252))
    out["vol_60d_ann"] = float(r.rolling(60).std().iloc[-1] * math.sqrt(252))
    return out


def rel_strength(px: pd.DataFrame, bench: pd.DataFrame, n: int) -> float:
    a = px["Close"].pct_change(n).iloc[-1]
    b = bench["Close"].pct_change(n).iloc[-1]
    return float(a - b)


def cycle_indicators(tk: yf.Ticker) -> dict:
    """Quarterly gross-margin and inventory trajectory — THE memory-cycle tells."""
    out = {"gm_by_q": [], "dio_by_q": [], "rev_by_q": []}
    try:
        inc = tk.quarterly_financials  # columns = quarter end dates, newest first
        bs = tk.quarterly_balance_sheet
        cols = list(inc.columns)[:6]
        for col in cols:
            rev = inc.at["Total Revenue", col] if "Total Revenue" in inc.index else None
            cogs = inc.at["Cost Of Revenue", col] if "Cost Of Revenue" in inc.index else None
            gm = (rev - cogs) / rev if rev and cogs else None
            out["gm_by_q"].append((str(col.date()), gm))
            out["rev_by_q"].append((str(col.date()), rev))
            inv = None
            if bs is not None and "Inventory" in bs.index and col in bs.columns:
                inv = bs.at["Inventory", col]
            dio = inv / cogs * 91 if inv and cogs else None
            out["dio_by_q"].append((str(col.date()), dio))
    except Exception as e:  # yfinance statement schemas shift; degrade gracefully
        out["error"] = str(e)
    return out


def fundamentals(info: dict) -> dict:
    keys = [
        "trailingPE", "forwardPE", "pegRatio", "priceToBook", "trailingEps",
        "forwardEps", "grossMargins", "operatingMargins", "revenueGrowth",
        "earningsGrowth", "marketCap", "totalCash", "totalDebt", "freeCashflow",
        "targetMeanPrice", "targetLowPrice", "targetHighPrice",
        "recommendationKey", "numberOfAnalystOpinions",
        "fiftyTwoWeekHigh", "fiftyTwoWeekLow", "heldPercentInstitutions",
        "shortPercentOfFloat",
    ]
    return {k: info.get(k) for k in keys}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticker", default="MU")
    ap.add_argument("--no-peers", action="store_true", help="skip peer table (faster)")
    args = ap.parse_args()

    tk = yf.Ticker(args.ticker)
    px = tk.history(period="2y", auto_adjust=True)
    if px.empty:
        sys.exit(f"no price data for {args.ticker}")
    t = technicals(px)
    f = fundamentals(tk.info)
    cyc = cycle_indicators(tk)

    sox = yf.Ticker("^SOX").history(period="2y", auto_adjust=True)
    spy = yf.Ticker("SPY").history(period="2y", auto_adjust=True)

    print(f"# {args.ticker} snapshot — {t['asof']}\n")

    print("## Price & technicals")
    print(f"- price: {fmt(t['price'])}  (52w high {fmt(f['fiftyTwoWeekHigh'])}, "
          f"low {fmt(f['fiftyTwoWeekLow'])}, drawdown from 52w high: {fmt(t['dist_52w_high'], pct=True)})")
    print(f"- returns: 5d {fmt(t['ret_5d'], pct=True)} | 21d {fmt(t['ret_21d'], pct=True)} | "
          f"63d {fmt(t['ret_63d'], pct=True)} | 252d {fmt(t['ret_252d'], pct=True)}")
    print(f"- RSI(14): {fmt(t['rsi_14'])}   (>70 overbought, <30 oversold)")
    print(f"- MACD hist: {fmt(t['macd_hist'])} (5d ago {fmt(t['macd_hist_5d_ago'])} — "
          f"{'rising' if t['macd_hist'] > t['macd_hist_5d_ago'] else 'falling'})")
    print(f"- SMA50 {fmt(t['sma50'])} ({fmt(t['dist_sma50'], pct=True)} away) | "
          f"SMA200 {fmt(t['sma200'])} ({fmt(t['dist_sma200'], pct=True)} away) | "
          f"golden cross: {t['golden_cross']}")
    print(f"- zscore_20d: {fmt(t['zscore_20d'])} | vol 20d {fmt(t['vol_20d_ann'], pct=True)} ann. "
          f"| vol 60d {fmt(t['vol_60d_ann'], pct=True)} ann.")
    lvl_l2 = 0.65 * t["hi_52w"]
    print("- exposure-ladder levels (daily close): "
          f"L1 SMA50 {fmt(t['sma50'])} ({fmt(t['sma50'] / t['price'] - 1, pct=True)}) | "
          f"L2 −35% from 52w high {fmt(lvl_l2)} ({fmt(lvl_l2 / t['price'] - 1, pct=True)}) | "
          f"L3 SMA200 {fmt(t['sma200'])} ({fmt(t['sma200'] / t['price'] - 1, pct=True)})\n")

    print("## Relative strength")
    for n, label in [(21, "1m"), (63, "3m")]:
        print(f"- vs ^SOX {label}: {fmt(rel_strength(px, sox, n), pct=True)} | "
              f"vs SPY {label}: {fmt(rel_strength(px, spy, n), pct=True)}")
    print()

    print("## Valuation")
    print(f"- trailing P/E {fmt(f['trailingPE'])} | forward P/E {fmt(f['forwardPE'])} | PEG {fmt(f['pegRatio'])}")
    print(f"- P/B {fmt(f['priceToBook'])}  ← historical MU band {MU_PB_BAND[0]}–{MU_PB_BAND[1]}; "
          f"prior cycle peaks ~3.3")
    print(f"- EPS: trailing {fmt(f['trailingEps'])} → forward {fmt(f['forwardEps'])}")
    print(f"- gross margin {fmt(f['grossMargins'], pct=True)} (historical cycle peak ~{MU_GM_PEAK_HIST:.0%}) | "
          f"op margin {fmt(f['operatingMargins'], pct=True)}")
    print(f"- revenue growth {fmt(f['revenueGrowth'], pct=True)} | earnings growth {fmt(f['earningsGrowth'], pct=True)}")
    print(f"- mkt cap {fmt(float(f['marketCap'] or 0))} | cash {fmt(float(f['totalCash'] or 0))} | "
          f"debt {fmt(float(f['totalDebt'] or 0))} | FCF {fmt(float(f['freeCashflow'] or 0))}")
    print(f"- short % of float: {fmt(f['shortPercentOfFloat'], pct=True)} | "
          f"institutions: {fmt(f['heldPercentInstitutions'], pct=True)}\n")

    print("## Cycle indicators (quarterly, newest first)")
    if cyc.get("error"):
        print(f"- statements unavailable: {cyc['error']}")
    else:
        gm_row = " | ".join(f"{d}: {fmt(g, pct=True, nd=1)}" for d, g in cyc["gm_by_q"])
        dio_row = " | ".join(f"{d}: {fmt(v, nd=0)}" for d, v in cyc["dio_by_q"])
        rev_row = " | ".join(f"{d}: {fmt(float(v) if v else None)}" for d, v in cyc["rev_by_q"])
        print(f"- gross margin: {gm_row}")
        print(f"- days inventory outstanding: {dio_row}   (sustained build = demand rolling over)")
        print(f"- revenue: {rev_row}")
    try:
        cal = tk.calendar
        ed = cal.get("Earnings Date") if isinstance(cal, dict) else None
        if ed:
            print(f"- next earnings: {ed[0]}")
    except Exception:
        pass
    print()

    print("## Analyst view")
    print(f"- consensus: {f['recommendationKey']} ({f['numberOfAnalystOpinions']} analysts)")
    print(f"- targets: low {fmt(f['targetLowPrice'])} | mean {fmt(f['targetMeanPrice'])} | "
          f"high {fmt(f['targetHighPrice'])} "
          f"(mean implies {fmt(f['targetMeanPrice'] / t['price'] - 1 if f['targetMeanPrice'] else None, pct=True)})\n")

    if not args.no_peers:
        print("## Peers")
        print("| ticker | fwd P/E | P/B | gross margin | 63d return |")
        print("|---|---|---|---|---|")
        for p in PEERS:
            try:
                ptk = yf.Ticker(p)
                pi = ptk.info
                ppx = ptk.history(period="6mo", auto_adjust=True)
                r63 = ppx["Close"].pct_change(63).iloc[-1] if len(ppx) > 63 else None
                print(f"| {p} | {fmt(pi.get('forwardPE'))} | {fmt(pi.get('priceToBook'))} | "
                      f"{fmt(pi.get('grossMargins'), pct=True)} | {fmt(r63, pct=True)} |")
            except Exception:
                print(f"| {p} | n/a | n/a | n/a | n/a |")


if __name__ == "__main__":
    main()
