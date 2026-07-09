# mu-stock-research

Decision-support tool for a concentrated MU (Micron) position: should we
add/lever, hold, trim/delever, or exit?

## Usage

In Claude Code, from this directory:

```
/mu-signal
```

The skill (`.claude/skills/mu-signal/SKILL.md`) runs three steps:

1. **Quant snapshot** — `uv run python scripts/snapshot.py` pulls live data via
   yfinance: technicals (RSI, MACD, SMA50/200 distances, z-scores — same math as
   `../ml-stock-forward-return/scripts/features.py`), relative strength vs ^SOX/SPY,
   valuation (P/E, fwd P/E, P/B vs historical band), memory-cycle indicators
   (quarterly gross-margin / inventory-days / revenue trajectory), analyst targets,
   and peer multiples (NVDA, WDC, SK Hynix).
2. **News sweep** — WebSearch across the six structural-break themes: hyperscaler
   capex guidance, HBM supply/pricing (Samsung@NVDA qualification), DRAM contract
   prices, China/CXMT, NVDA demand, MU-specific news.
3. **Verdict** — three-pillar scorecard (technical / fundamental / structural) →
   ADD-LEVER / HOLD / TRIM-DELEVER / EXIT-TIER, plus concrete invalidation triggers.
4. **Report history** — each run is saved to `reports/mu-signal-YYYY-MM-DD.md`
   (verdict + scorecard + raw snapshot) with a "change since last run" section
   diffing verdict, pillar scores, and checklist status against the prior report.
   Reports are committed to git, so `git log reports/` is the signal history.

Run the snapshot standalone anytime:

```bash
uv sync                                # first time
uv run python scripts/snapshot.py      # full report
uv run python scripts/snapshot.py --no-peers   # faster
uv run python scripts/snapshot.py --ticker NVDA  # works for any ticker
```

## Design notes

- **Memory is cyclical; the framework is cycle-aware.** Low forward P/E at record
  gross margins is treated as a late-cycle warning, not a value signal — analyst
  forward EPS peaks exactly when the cycle rolls. P/B vs the historical 0.8–3.5
  band, gross-margin *trajectory*, and inventory-days direction are the primary
  cycle locators.
- **The structural news monitor is weighted highest.** Technicals lag, fundamentals
  lag more. The bull case breaks on hyperscaler capex cuts, HBM oversupply, or
  CXMT/China — those show up in news weeks before they show up in the chart.
- Static reference bands (P/B 0.8–3.5, historical GM peak ~61%) live as constants
  at the top of `scripts/snapshot.py` — update them if the regime durably changes.
