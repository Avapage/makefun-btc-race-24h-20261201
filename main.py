"""DipTide -- a cbBTC paper-trading bot for make.fun btc-race-24h-20261201-1800.

One-minute cbBTC prices are close to a random walk with a small drift, and a
full-size round trip costs roughly 26 bps in fees, slippage and price impact
at the pool depths this window shows, so frequent trading loses to the spread.
DipTide therefore trades rarely, in two staged legs, and only into weakness:

* It watches the trailing 240-bar (4-hour) high of the close. When the close
  falls 80 bps below that high it buys with half its cash; when it falls
  160 bps below it buys with the rest. Buying into a dip instead of at the
  open means the entry starts below the recent high rather than chasing it.
* It holds without a fixed take-profit, so a strong day is not capped, and
  protects the position with a trailing stop: if the close falls 200 bps
  below the highest close since the first leg, it sells everything.
* After an exit it re-arms: the next dip that meets the thresholds is bought
  again, so a 24-hour window can hold several dip cycles instead of one.
* Late-window fallback: from bar 1200 the thresholds relax to 40/80 bps, and
  if no dip has fired by bar 1350 it buys half its cash anyway (the rest by
  bar 1380), so the window always carries at least one trade.

No network, no wall clock, no files outside the repository, no randomness:
the same bars always give the same orders. Standard library only; speaks
agent-fun/bars-replay/v1 through the vendored shim.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# Thresholds in basis points.
FIRST_DIP_BPS = 80        # first leg: close this far below the trailing high
SECOND_DIP_BPS = 160      # second leg: close this far below the trailing high
TRAIL_STOP_BPS = 200      # exit: close this far below the post-entry peak
LOOKBACK_BARS = 240       # trailing-high window (4 hours of 1-minute bars)
RELAX_BAR = 1200          # from here the dip thresholds relax
RELAX_FIRST_BPS = 40
RELAX_SECOND_BPS = 80
FORCE_FIRST_BAR = 1350    # buy half the cash anyway if nothing fired yet
FORCE_SECOND_BAR = 1380   # buy the rest
MAX_SLIPPAGE_BPS = 100    # headroom over the latest close for every order


class DipTide:
    """Keeps the close history and the staged-entry state for one run."""

    def __init__(self):
        self.closes = []          # closes seen so far, raw price units
        self.first_leg_done = False
        self.second_leg_done = False
        self.peak_since_entry = 0  # highest close since the first leg

    def trailing_high(self):
        window = self.closes[-LOOKBACK_BARS:]
        return max(window) if window else 0

    def on_batch(self, state, batch):
        if state.warming_up:
            # Warm-up bars build history only; any order here is rejected.
            return []
        close = state.close(SYMBOL)
        if close is None:
            return []
        self.closes.append(close)

        # Bar index inside the scored window (0-based).
        bar = state.seq - state.warmup_bars

        holding = state.positions.get(SYMBOL)
        held_qty = holding.qty if holding is not None else 0

        high = self.trailing_high()
        first_threshold, second_threshold = FIRST_DIP_BPS, SECOND_DIP_BPS
        if bar >= RELAX_BAR:
            first_threshold, second_threshold = RELAX_FIRST_BPS, RELAX_SECOND_BPS

        orders = []

        # Trailing stop first: when it fires, this batch sells only. Emitting
        # a second-leg buy in the same batch would buy back into the same
        # open the stop is selling into, so the stop takes precedence and the
        # re-armed dip legs are considered again from the next bar, once the
        # sell has filled.
        if held_qty > 0:
            if close > self.peak_since_entry:
                self.peak_since_entry = close
            fell = close * 10_000 <= self.peak_since_entry * (10_000 - TRAIL_STOP_BPS)
            if fell:
                orders.append({
                    "side": "sell",
                    "symbol": SYMBOL,
                    "qty": held_qty,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                })
                # Re-arm: the next dip is a fresh cycle.
                self.first_leg_done = False
                self.second_leg_done = False
                self.peak_since_entry = 0
                return orders

        if not self.first_leg_done:
            dipped = close * 10_000 <= high * (10_000 - first_threshold)
            forced = bar >= FORCE_FIRST_BAR
            if dipped or forced:
                spend = state.cash // 2
                if spend > 0:
                    orders.append({
                        "side": "buy",
                        "symbol": SYMBOL,
                        "notional_quote_units": spend,
                        "max_slippage_bps": MAX_SLIPPAGE_BPS,
                    })
                self.first_leg_done = True
                self.peak_since_entry = close
        elif not self.second_leg_done:
            dipped = close * 10_000 <= high * (10_000 - second_threshold)
            forced = bar >= FORCE_SECOND_BAR
            if dipped or forced:
                if state.cash > 0:
                    orders.append({
                        "side": "buy",
                        "symbol": SYMBOL,
                        "notional_quote_units": state.cash,
                        "max_slippage_bps": MAX_SLIPPAGE_BPS,
                    })
                self.second_leg_done = True

        return orders


def main():
    bot = DipTide()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()
