# Current MU position

_Last updated: 2026-07-09 (price ref $948.80). Update this file after every trade —
/mu-signal reads it to turn ladder percentages into dollar actions._

| Holding | Value | Notes |
|---|---|---|
| MU (common) | ~$150,000 (~158 sh @ $948.80) | core position |
| MUU (GraniteShares 2× long MU daily ETF) | ~$30,000 | leverage sleeve — counts as ~$60k notional |
| **Total notional MU exposure** | **~$210,000** | ~39% of net worth (~$540k) |

## Standing ladder pre-commitments

- **Leverage sleeve (MUU) is first out** — at L1 it goes to zero in full, no partial.
  MUU is a 2× *daily-reset* product: on a ~118%-vol underlying, volatility decay makes
  it a trading instrument, not a holding. Any extended chop bleeds it even if MU ends flat.
- **L1 trim size (pre-committed): ____ %** ← user to fill in (framework default 20–25%
  of MU common).
- Rungs are one-way down; re-add only on a daily re-close above SMA50.
