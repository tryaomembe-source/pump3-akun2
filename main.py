"""The Patient Sprinter - a deliberately timid pump.fun paper trader.

Most fresh launches bleed value quickly, so this bot treats survival as the
first job and profit as a pleasant surprise. It only nibbles at brand-new
coins that already show a little real liquidity, never chases a price that
has run away from its birth level, risks a small fixed slice per idea, and
leaves on a modest gain, a firm loss limit, or a clock - whichever comes
first. After enough attempts to satisfy the activity guardrail with room to
spare, it simply stops opening new trades and protects the balance.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bot  # noqa: E402

SOL = makefun_bot.LAMPORTS_PER_SOL

# Entry discipline.
STAKE = SOL // 50                 # 0.02 SOL per trade
MIN_SIZE_CAP = 3 * SOL // 100     # curve must allow a 0.03 SOL buy
MAX_AGE_SLOTS = 600               # only very young coins
MAX_BIRTH_RATIO_NUM = 5           # spot <= 5/4 of the birth spot
MAX_BIRTH_RATIO_DEN = 4
MAX_ENTRIES = 26                  # guardrail needs 20 round trips

# Exit discipline.
TAKE_PROFIT_NUM, TAKE_PROFIT_DEN = 5, 4    # +25% versus cost
STOP_LOSS_NUM, STOP_LOSS_DEN = 13, 20      # -35% versus cost
TIME_STOP_SLOTS = 2000
SLIPPAGE_BPS = 3000


class Sprinter:
    """Small stateful brain: remembers births, entries and exits."""

    def __init__(self):
        self.birth_spot = {}    # mint -> (virtual_quote, virtual_token) at creation
        self.entered_at = {}    # mint -> slot the buy was decided
        self.tried = set()      # every mint ever bought (one shot per coin)
        self.entries = 0

    @staticmethod
    def _spot(curve):
        if curve is None or curve.virtual_token_reserves <= 0:
            return None
        return curve.virtual_quote_reserves, curve.virtual_token_reserves

    def _near_birth(self, mint, curve):
        birth = self.birth_spot.get(mint)
        spot = self._spot(curve)
        if birth is None or spot is None:
            return False
        # spot_q/spot_t <= 5/4 * birth_q/birth_t, cross-multiplied in ints.
        lhs = spot[0] * birth[1] * MAX_BIRTH_RATIO_DEN
        rhs = MAX_BIRTH_RATIO_NUM * birth[0] * spot[1]
        return lhs <= rhs

    def _exits(self, state, budget):
        orders = []
        pending_sells = {
            p.order["mint"] for p in state.pending.values() if p.order["side"] == "sell"
        }
        for mint, holding in state.positions.items():
            if len(orders) >= budget:
                break
            if mint in pending_sells or holding.cost_lamports <= 0:
                continue
            curve = state.curves.get(mint)
            spot = self._spot(curve)
            if spot is None or (curve is not None and curve.complete):
                continue
            # Indicative value of the bag at spot, kept as a fraction.
            value_num = holding.token_amount * spot[0]
            value_den = spot[1]
            cost = holding.cost_lamports
            hit_target = value_num * TAKE_PROFIT_DEN >= TAKE_PROFIT_NUM * cost * value_den
            hit_stop = value_num * STOP_LOSS_DEN <= STOP_LOSS_NUM * cost * value_den
            aged_out = state.slot - self.entered_at.get(mint, state.slot) >= TIME_STOP_SLOTS
            if hit_target or hit_stop or aged_out:
                orders.append({
                    "side": "sell",
                    "mint": mint,
                    "token_amount": holding.token_amount,
                    "max_slippage_bps": SLIPPAGE_BPS,
                })
        return orders

    def _entries(self, state, batch, budget):
        if self.entries >= MAX_ENTRIES or budget <= 0:
            return []
        caps = state.hello["caps"]
        room = caps["max_open_positions"] - state.committed_position_count()
        free = state.free_cash_lamports()
        tx = state.tx_fee_lamports()
        orders = []
        seen_now = []
        for event in batch["events"]:
            mint = event["mint"]
            if event["event"] == "CreateEvent" and mint not in self.birth_spot:
                curve = state.curves.get(mint)
                spot = self._spot(curve)
                if spot is not None:
                    self.birth_spot[mint] = spot
            if mint not in seen_now:
                seen_now.append(mint)
        for mint in seen_now:
            if len(orders) >= budget or room <= 0 or self.entries >= MAX_ENTRIES:
                break
            if mint in self.tried or mint in state.positions:
                continue
            curve = state.curves.get(mint)
            if curve is None or curve.complete or curve.created_slot is None:
                continue
            if state.slot - curve.created_slot > MAX_AGE_SLOTS:
                continue
            if state.max_buy_lamports(mint) < MIN_SIZE_CAP:
                continue
            if not self._near_birth(mint, curve):
                continue
            if free < STAKE + tx:
                break
            orders.append({
                "side": "buy",
                "mint": mint,
                "quote_lamports": STAKE,
                "max_slippage_bps": SLIPPAGE_BPS,
            })
            self.tried.add(mint)
            self.entered_at[mint] = state.slot
            self.entries += 1
            free -= STAKE + tx
            room -= 1
        return orders

    def on_batch(self, state, batch):
        # Learn birth prices even on batches where we cannot trade.
        for event in batch["events"]:
            if event["event"] == "CreateEvent" and event["mint"] not in self.birth_spot:
                spot = self._spot(state.curves.get(event["mint"]))
                if spot is not None:
                    self.birth_spot[event["mint"]] = spot
        cap = state.hello["caps"]["max_orders_per_batch"]
        orders = self._exits(state, cap)
        orders.extend(self._entries(state, batch, cap - len(orders)))
        return orders


_bot = Sprinter()

if __name__ == "__main__":
    makefun_bot.run(_bot.on_batch)
