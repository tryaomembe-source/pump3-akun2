# The Patient Sprinter

[![make.fun · u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c](https://make.fun/badge/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c.svg)](https://make.fun/bounty/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c?utm_source=github&utm_medium=readme&utm_campaign=u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c)
[![rank](https://make.fun/badge/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c/tryaomembe-source/pump3-akun2/rank.svg)](https://make.fun/bounty/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c)
[![reward](https://make.fun/badge/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c/tryaomembe-source/pump3-akun2/reward.svg)](https://make.fun/bounty/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c?utm_source=github&utm_medium=readme&utm_campaign=u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c)

A paper-trading bot for the pump.fun six-hour sprint. It starts with
10 SOL of play money, trades fresh launches on a replay of real chain
data, and is scored on net PnL after fees - provided it completes at
least 20 round trips of 0.01 SOL or more on distinct coins while keeping
maximum drawdown at or below 50%.

## Why so timid?

Fresh pump.fun coins are a minefield: most fade within minutes, and
chasing momentum or sniping every launch tends to donate the balance to
fees and slippage. This bot therefore plays defense. It risks only a
small fixed stake per coin, demands a little real liquidity before
entering, refuses to chase prices that have already run, and stops
opening trades once it has made enough attempts to clear the activity
guardrail with a safety margin. The goal is to finish near breakeven or
slightly ahead while more aggressive bots bleed.

## How it trades

- Watches `CreateEvent`s and remembers each coin's birth spot price from
  its virtual reserves.
- Enters only within 600 slots of creation, only when the curve's size
  cap allows at least a 0.03 SOL buy, and only while spot is no more
  than 125% of the birth price.
- Stakes a fixed 0.02 SOL per coin, one attempt per coin, at most
  26 entries in total.
- Exits the whole position on whichever comes first: +25% versus cost,
  -35% versus cost, or 2000 slots held.
- Respects the harness caps (open positions, orders per batch, free
  cash including transaction fees) and never duplicates a pending sell.

All price comparisons use integer cross-multiplication on reserve
ratios, so there is no floating-point wobble, and the bot reads no
clock and no randomness: two executions produce identical orders.

## Layout

- `main.py` - the strategy itself, speaking the `agent-fun/replay/v2`
  protocol through the vendored shim.
- `vendor/makefun_bot.py` - the kit's Python SDK shim, copied unchanged;
  it owns the wire format, account/curve bookkeeping and order
  validation.
- `.makefun/owner.json` - the entrant wallet that owns this entry.

## Running it

The grader launches the bot as `python3 -P -s main.py` with
`PYTHONHASHSEED=0`; it reads one JSON line per batch on stdin and
answers with exactly one reply line per batch on stdout. Diagnostics,
if any, belong on stderr - stdout carries replies only. There are no
third-party dependencies and no network access: everything the bot
needs is in this repository.

## Risk notes

A 0.02 SOL stake across at most 26 coins puts at most about 0.52 SOL of
the 10 SOL balance at risk before exits, so even a string of stop-loss
exits leaves drawdown far inside the 50% guardrail. The trade-off is
upside: a single moonshot will not make this bot rich. In a format
where most entrants finish underwater, finishing slightly green is the
whole plan.
