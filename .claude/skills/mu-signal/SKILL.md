---
name: mu-signal
description: MU (Micron) buy/hold/trim/exit decision support. Pulls live technicals + fundamentals + memory-cycle indicators via scripts/snapshot.py, sweeps news for structural bull-case breaks (hyperscaler capex, HBM supply, China DRAM), and outputs a scored verdict with an exposure/leverage stance. Use when the user asks "should I buy/sell/trim MU", "MU check", or wants the MU signal refreshed.
---

# MU signal — buy / hold / trim / exit

Context: the user holds ~1/3 of their net worth in MU and adjusts leverage on it —
**read `position.md` at the start of every run** for current holdings (common shares +
any levered sleeve such as MUU, the 2× daily ETF) and standing pre-commitments.
The goal is not to predict the memory-cycle top (nobody can) — it is to (a) read the
current technical/fundamental state mechanically, (b) detect **structural breaks** in
the AI-memory bull case early, and (c) translate that into an exposure stance.

## Step 1 — quantitative snapshot

```bash
uv run python scripts/snapshot.py
```

(Run from the repo root. `--no-peers` if in a hurry.) This prints price/technicals,
relative strength vs ^SOX/SPY, valuation, quarterly gross-margin + inventory (DIO) +
revenue trajectory, next earnings date, analyst targets, and peer multiples.

## Step 2 — news sweep (structural-break monitor)

Run WebSearch on each theme below. Prioritize items from the last ~3 weeks; note the
date of everything you cite. The question for each: **does this structurally break or
confirm the MU bull case?**

1. **Hyperscaler capex** — `Microsoft Meta Google Amazon AI capex guidance <current quarter/year>`.
   The bull case rests on hyperscaler AI datacenter spend. One company trimming =
   noise; **two or more guiding capex down, or a "digestion year" narrative = break.**
2. **HBM supply/pricing** — `HBM4 pricing supply Samsung SK Hynix Micron`, `Samsung HBM Nvidia qualification`.
   MU's margins rest on HBM tightness. Samsung qualified at NVDA **in volume** +
   reports of HBM price concessions = break. Capacity-add announcements from all
   three vendors at once = late-cycle warning.
3. **DRAM/NAND price trend** — `DRAM contract price trend <current month/year>`.
   Contract price direction is the cycle's heartbeat. Rising = cycle intact;
   flattening = late; falling = the downturn has already started.
4. **China / CXMT** — `CXMT DRAM capacity HBM progress`, plus any US export-control
   or China-retaliation news touching Micron (MU has China revenue exposure and was
   banned from Chinese infrastructure once already, May 2023).
5. **NVDA/AMD demand** — latest NVDA guidance/commentary on data-center demand and
   supply constraints (NVDA is effectively MU's largest end-demand proxy).
6. **MU-specific** — `Micron guidance analyst downgrade`, insider selling clusters,
   large capex-expansion announcements (memory makers historically destroy the cycle
   by overbuilding at the top).

## Step 3 — score three pillars

**Cycle heuristics (memory-specific — apply before scoring):**

- A **low forward P/E at record gross margins is a late-cycle warning, not a value
  signal.** Memory stocks look cheapest at the top: analyst forward EPS peaks right
  when the cycle rolls. Never count "fwd P/E is only 6" as a bull point by itself.
- **P/B vs the historical 0.8–3.5 band** and **margin trajectory** are better cycle
  locators than P/E level. GM above the prior ~61% peak means supercycle pricing is
  in the numbers; what matters then is the _second derivative_ — the stock tops when
  GM guidance stops rising, typically 1–3 quarters before earnings peak.
- **Inventory (DIO) rising while revenue growth decelerates** = demand rolling over.
  DIO flat/falling with revenue accelerating = cycle intact.
- Analyst **strong-buy consensus is common at tops** — treat it as sentiment data,
  not confirmation.

**Technical (from snapshot):** trend (price vs SMA50/SMA200, golden cross), momentum
(RSI, MACD direction), extension (dist_sma200 > ~+60% = extreme; expect violent
pullbacks), relative strength vs ^SOX, drawdown from 52w high. Price-level risk rails
live in the exposure ladder (Step 4) — score the pillar, but let the ladder drive the
mechanical trim levels.

**Fundamental (from snapshot):** margin trajectory, DIO trajectory, revenue
acceleration/deceleration, P/B vs band, forward-vs-trailing EPS gap, balance sheet.

**Structural (from news):** count confirmed breaks from Step 2. Weight this pillar
highest — technicals lag and fundamentals lag more; the structural monitor is the
early-warning system.

## Step 4 — verdict and exposure stance

Output, in this order:

1. **Verdict** — one of:
    - **ADD / LEVER** — all three pillars positive, no structural breaks, technicals
      not extremely extended (or extended but just reset via a healthy pullback to SMA50).
    - **HOLD** — bull case intact but late-cycle markers accumulating (P/B far above
      band, GM at records) or technicals extended. No new money, no added leverage.
    - **TRIM / DELEVER** — one structural break confirmed, OR margin/DIO trajectory
      turning, OR trend break (below SMA50 with momentum falling). Cut leverage to
      zero first, then reduce the core.
    - **EXIT-TIER** — two+ structural breaks, or GM guided down + DRAM prices falling.
      The memory downcycle playbook: peak-to-trough drawdowns of 50–70% are normal.
2. **Scorecard table** — pillar | reading | score (bull/neutral/bear) | key evidence.
3. **Structural-break checklist** — the 6 themes with a ✅ intact / ⚠️ watch / ❌ broken
   status and the dated evidence for each.
4. **Exposure ladder** — the mechanical price rails. After a parabolic run SMA200
   lags far below price, so the ladder uses an intermediate drawdown rung; never
   leave a >20% gap between adjacent rungs without saying so explicitly. Print this
   table with live dollar levels and distance-from-price each run:

   | Rung | Trigger (daily close) | Action |
   |---|---|---|
   | L0 | above SMA50 | exposure per verdict; leverage only if ADD/LEVER |
   | L1 | below SMA50 with MACD falling | leverage → **zero**, trim ~20–25% of position |
   | L2 | below 0.65 × 52w high (−35% from high) | cut to core: ≤ half the original position |
   | L3 | below SMA200, **or** GM guided down + DRAM prices falling | exit-tier: framework says the downcycle has started (historical norm −50–70% peak-to-trough) |

   Rungs are **one-way down**: after a rung fires, re-add exposure only on a re-close
   above SMA50 or a fresh ADD/LEVER verdict — whipsaw losses are the insurance
   premium, not a reason to abandon the ladder. Confirmed structural breaks (Step 2)
   can jump rungs regardless of price. The snapshot prints all three dollar levels.

   Using `position.md`, add a **dollar-action column**: what each rung means in
   dollars/shares for the actual holdings (e.g. "L1 = sell all $X MUU + ~N shares
   MU"). The levered sleeve always goes to zero at L1 before any common is trimmed.
5. **Invalidation triggers** — 3–5 concrete, checkable *non-price* conditions that
   would flip the verdict (e.g. "MU guides FQ1 GM below prior quarter", "MSFT and
   META both guide capex flat/down", "TrendForce shows DRAM contract prices
   flattening"). Price triggers belong in the ladder above, not here.
6. **Position note** — one honest paragraph relating the verdict to a ~1/3-of-portfolio
   concentrated position with optional leverage. Leverage amplifies a 118%-vol name;
   at extreme extension, leverage stays for traders watching daily, not for a
   set-and-forget holder. This is decision support, not financial advice — say what
   the framework says and let the user decide.

Days-to-earnings matters for leverage: within ~2 weeks of an earnings date, flag that
adding leverage is a bet on the print, not on the trend.

## Step 5 — save the report and diff against the last run

1. Write the full output of Step 4 (verdict, scorecard, checklist, triggers, position
   note) to `reports/mu-signal-YYYY-MM-DD.md`, prefixed with a header line:
   `verdict: <VERDICT> | price: <price> | date: <date>`. Also paste the raw
   `snapshot.py` output at the bottom under a `## Raw snapshot` section.
2. Before writing, read the most recent prior report in `reports/` (if any) and add a
   `## Change since last run (<prior date>)` section near the top: did the verdict
   change, which pillar scores moved, which checklist items changed status, and
   price/GM/DIO deltas. A verdict _change_ is the highest-value output of this whole
   skill — call it out prominently.
3. Commit the new report to git (straight to the default branch, per the user's
   standing git rules — include the session-ID trailer).

First created with: claude --resume 18ec5fee-ebac-4274-bdaa-79d71c2a5fde
First skill run: claude --resume 51d83cd7-b98a-48cc-993b-606c235bb7bf
