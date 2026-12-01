# makefun-btc-race-24h-20261201

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/Avapage/makefun-btc-race-24h-20261201/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/Avapage/makefun-btc-race-24h-20261201/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

**DipTide** — a cbBTC paper-trading bot for [Race a BTC trading bot live for 24 hours](https://make.fun/bounty/btc-race-24h-20261201-1800) ($100 in prizes, 50 places paid).

One-minute cbBTC prices are close to a random walk with a small drift, and a
full-size round trip costs about 26 bps in fees, slippage and price impact at
the pool depths this window shows (4 bps fee + 2 bps slippage + ~20 bps of
price impact), so frequent trading loses to the spread. DipTide therefore
trades rarely and in stages:

1. It waits for weakness: it buys half its cash only when the close sits at
   least 80 bps below the trailing 240-bar (4-hour) high, and the other half
   only when the close reaches 160 bps below that high. Buying into a dip
   instead of at the open means the entry starts below the recent high
   rather than chasing it.
2. It holds and lets the position run — no fixed take-profit, so a strong day
   is not capped.
3. It protects the gain with a trailing stop: it sells everything if the
   close falls 200 bps below the highest close since the first leg.
4. After an exit it re-arms, so a 24-hour window can hold several dip cycles
   instead of one.
5. Late-window fallback: from bar 1200 the dip thresholds relax to 40/80
   bps, and if no dip has fired by bar 1350 it buys half its cash anyway
   (the rest by bar 1380), so the window always carries at least one trade.

## Local grade (dev window)

`makefun grade-local --kit <kit> --bot . --driver process` on the kit's
frozen 24-hour dev window (30 Nov 18:01 → 1 Dec 18:00 UTC, drift +2.87%):

- **Net PnL +$37.80** (result_sha256 `2a7c03fe507c3472b6991c684e6a2477e271f11c225fa7ca871e6a540ac07e99`)
- 2 trades, 0 rejected, maximum drawdown 1.94%, fees $0.82
- Net PnL at 2x fees still +$36.98
- Deterministic: L1 regrade reproduced, action_log_sha256 `55152c5557d46f383c767c21b51e535a0f16115f0047cc808a60e2ee5acc5905`

For comparison on the same window, buy-and-hold nets about +$25.25 (the
window drifts +2.87% while a full-size round trip costs ~26 bps), and the
earlier dip-ladder variant with deeper 100/200 bps thresholds nets +$17.33 —
buying the shallower 80 bps dip catches more of the rise. Every momentum /
mean-reversion / RSI grid tried on the sibling windows lost money, which is
why this bot does not chase them.

## Layout

- `main.py` — the bot (Python 3.13, standard library only; speaks
  `agent-fun/bars-replay/v1` through the vendored shim)
- `vendor/makefun_bars.py` — a byte-identical copy of the kit's Python SDK
  shim (`sdk/makefun_bars.py`), kept under `vendor/` as the rules allow

## Run it

```sh
python3.13 main.py   # reads newline-delimited JSON on stdin, replies on stdout
```

No network, no wall clock, no files outside the repository, no randomness:
the same bars always give the same orders.
