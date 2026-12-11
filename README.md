# The Featherweight Sprinter

[![make.fun · u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c](https://make.fun/badge/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c.svg)](https://make.fun/bounty/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c?utm_source=github&utm_medium=readme&utm_campaign=u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c)
[![rank](https://make.fun/badge/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c/tryaomembe-source/pump3-akun2/rank.svg)](https://make.fun/bounty/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c)
[![reward](https://make.fun/badge/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c/tryaomembe-source/pump3-akun2/reward.svg)](https://make.fun/bounty/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c?utm_source=github&utm_medium=readme&utm_campaign=u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c)

A defensive paper trader for the pump.fun six-hour sprint: 10 SOL of
play money, fresh launches replayed from real chain data, scored on
net PnL after fees. It must complete at least 20 round trips of
0.01 SOL or more on distinct coins and keep maximum drawdown at or
below 50%.

## The idea

Most new coins fade, and fees tax every attempt to prove otherwise.
So the Featherweight bets as little as the rules allow, only in the
first moments of a coin's life, and gets out fast. On the dev replay
this finished essentially at breakeven (-0.0007 SOL over 23 round
trips, 0.22% max drawdown) while bigger, busier versions of the same
idea lost noticeably more.

## Rules it follows

- Remembers each coin's birth spot price from its creation event.
- Buys only within 200 slots of creation, only when the curve's size
  cap allows at least a 0.03 SOL buy, and only while spot is at most
  125% of the birth price.
- Stakes 0.012 SOL per coin - just above the round-trip floor - one
  attempt per coin, at most 24 entries, leaving a small buffer above
  the 20 round-trip guardrail.
- Sells the whole position at +35%, at -35%, or after 1000 slots,
  whichever arrives first.
- Respects the harness caps on open positions, orders per batch and
  free cash including transaction fees, and never queues a second
  sell for a coin already being sold.

Prices are compared by integer cross-multiplication of reserve
ratios, and the bot uses no clock and no randomness, so replays are
deterministic.

The settings were picked from a parameter sweep on the dev window,
preferring a flat region over a sharp optimum: neighbouring stakes,
targets and holding periods all landed within a few thousandths of a
SOL of the chosen values, which suggests the edge is the posture -
small, early, brief - rather than any single magic number.

## Layout

- `main.py` - the strategy, speaking the replay protocol through the
  vendored shim.
- `vendor/makefun_bot.py` - the kit's Python SDK shim, copied
  unchanged.
- `.makefun/owner.json` - the entrant wallet owning this entry.
