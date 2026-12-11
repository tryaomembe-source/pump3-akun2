"""The Featherweight Sprinter: tiny stakes, quick feet, low expectations.

Fresh pump.fun launches mostly sink, and every extra trade pays fees for
the privilege of finding out. So this bot bets the smallest amount that
still counts, only on coins that are minutes old and have not already
run away from their starting price, and it leaves quickly - on a solid
gain, on a clear loss, or when its short clock runs out. Once it has
taken enough swings to clear the activity guardrail with a cushion, it
stops trading altogether and lets the balance sit.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bot  # noqa: E402

LAMPORTS = makefun_bot.LAMPORTS_PER_SOL

# How much risk each idea gets, and how many ideas in total. The stake
# sits just above the 0.01 SOL round-trip floor so every completed
# trade counts; the entry budget sits a few trades above the 20
# round-trip guardrail, so a couple of failed fills cannot sink it.
BET = 12 * LAMPORTS // 1000          # 0.012 SOL
MAX_BETS = 24

# A coin must be newborn, liquid enough to absorb a real buy, and still
# priced near where it started - no chasing pumps.
MAX_AGE = 200                        # slots since creation
MIN_CAP = 3 * LAMPORTS // 100        # size cap at least 0.03 SOL
CEILING_NUM, CEILING_DEN = 5, 4      # spot at most 125% of birth spot

# Exits: bank a strong move, cut a broken one, never overstay.
TARGET_NUM, TARGET_DEN = 27, 20      # +35% over cost
FLOOR_NUM, FLOOR_DEN = 13, 20        # -35% under cost
MAX_HOLD = 1000                      # slots
SLIPPAGE = 3000                      # bps tolerance on every order


class Featherweight:
    """Remembers birth prices, open bets and coins already tried."""

    def __init__(self):
        self.birth = {}
        self.bought_at = {}
        self.seen_bets = set()
        self.bets = 0

    @staticmethod
    def _reserves(curve):
        if curve is None or curve.virtual_token_reserves <= 0:
            return None
        return curve.virtual_quote_reserves, curve.virtual_token_reserves

    def _learn_births(self, state, batch):
        for event in batch["events"]:
            if event["event"] != "CreateEvent":
                continue
            mint = event["mint"]
            if mint not in self.birth:
                spot = self._reserves(state.curves.get(mint))
                if spot is not None:
                    self.birth[mint] = spot

    def _still_cheap(self, mint, curve):
        start = self.birth.get(mint)
        now = self._reserves(curve)
        if start is None or now is None:
            return False
        # now_q/now_t <= 5/4 * start_q/start_t, compared in integers.
        return now[0] * start[1] * CEILING_DEN <= CEILING_NUM * start[0] * now[1]

    def _sell_orders(self, state, allowance):
        selling = {p.order["mint"] for p in state.pending.values()
                   if p.order["side"] == "sell"}
        orders = []
        for mint, bag in state.positions.items():
            if len(orders) >= allowance:
                break
            if mint in selling or bag.cost_lamports <= 0:
                continue
            curve = state.curves.get(mint)
            spot = self._reserves(curve)
            if spot is None or curve.complete:
                continue
            # What the bag would fetch at spot, as value_num/value_den.
            value_num = bag.token_amount * spot[0]
            value_den = spot[1]
            cost = bag.cost_lamports
            won = value_num * TARGET_DEN >= TARGET_NUM * cost * value_den
            lost = value_num * FLOOR_DEN <= FLOOR_NUM * cost * value_den
            stale = state.slot - self.bought_at.get(mint, state.slot) >= MAX_HOLD
            if won or lost or stale:
                orders.append({
                    "side": "sell",
                    "mint": mint,
                    "token_amount": bag.token_amount,
                    "max_slippage_bps": SLIPPAGE,
                })
        return orders

    def _buy_orders(self, state, batch, allowance):
        if allowance <= 0 or self.bets >= MAX_BETS:
            return []
        caps = state.hello["caps"]
        slots_free = caps["max_open_positions"] - state.committed_position_count()
        cash = state.free_cash_lamports()
        fee = state.tx_fee_lamports()
        orders = []
        candidates = []
        for event in batch["events"]:
            if event["mint"] not in candidates:
                candidates.append(event["mint"])
        for mint in candidates:
            if len(orders) >= allowance or slots_free <= 0 or self.bets >= MAX_BETS:
                break
            if mint in self.seen_bets or mint in state.positions:
                continue
            curve = state.curves.get(mint)
            if curve is None or curve.complete or curve.created_slot is None:
                continue
            if state.slot - curve.created_slot > MAX_AGE:
                continue
            if state.max_buy_lamports(mint) < MIN_CAP:
                continue
            if not self._still_cheap(mint, curve):
                continue
            if cash < BET + fee:
                break
            orders.append({
                "side": "buy",
                "mint": mint,
                "quote_lamports": BET,
                "max_slippage_bps": SLIPPAGE,
            })
            self.seen_bets.add(mint)
            self.bought_at[mint] = state.slot
            self.bets += 1
            cash -= BET + fee
            slots_free -= 1
        return orders

    def on_batch(self, state, batch):
        self._learn_births(state, batch)
        allowance = state.hello["caps"]["max_orders_per_batch"]
        orders = self._sell_orders(state, allowance)
        orders.extend(self._buy_orders(state, batch, allowance - len(orders)))
        return orders


_bot = Featherweight()

if __name__ == "__main__":
    makefun_bot.run(_bot.on_batch)
