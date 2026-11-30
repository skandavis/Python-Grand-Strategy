# By submitting this assignment, I agree to the following:
#   "Aggies do not lie, cheat, or steal, or tolerate those who do."
#   "I have not given or received any unauthorized aid on this assignment."
#
# Names:        Viswanathan Manickam
#               Aiden Bryant
#               Haddon Spencer
#               Jack Naizer
# Section:      517
# Assignment:   Lab 13
# Date:         11/28/2026
#

#
# YOUR CODE HERE
#
"""Goods market: prices, household demand, foreign trade and price adjustment."""
import math
from .data import GOODS, NG, BASE, GRAIN, SILVER
from .util import clamp


class Market:
    def __init__(self, tariff):
        self.price = list(BASE)            # real domestic prices
        self.world_mult = [1.0] * NG       # random walk around the world price
        self.fill = [1.0] * NG             # share of demand actually met (rationing)
        self.supply = [0.0] * NG
        self.demand = [0.0] * NG
        self.household = [0.0] * NG        # household part of demand
        self.imports = [0.0] * NG
        self.exports = [0.0] * NG
        self.world_price = list(BASE)      # world price in domestic terms
        self.imp_tariff = [tariff] * NG
        self.exp_tariff = [0.0] * NG
        self.consumption_value = 0.0
        self.food_sat = 1.0
        self.trade_value = 0.0             # value of imports + exports at world prices

    def begin_month(self):
        self.supply = [0.0] * NG
        self.demand = [0.0] * NG
        self.household = [0.0] * NG

    def add_household(self, totals):
        """Household demand is computed per stratum by Population; the market just adds it to demand."""
        for g, d in enumerate(totals):
            self.household[g] = d
            self.demand[g] += d

    def trade(self, capacity, transport, log_tech_ratio, world_over_domestic):
        """Arbitrage against the world market, limited by port capacity.
        Returns (tariff revenue, trade balance, bullion produced)."""
        cap, tariff, bal, bull, value = capacity, 0.0, 0.0, 0.0, 0.0
        price, sup, dem = self.price, self.supply, self.demand
        for g, gd in enumerate(GOODS):
            pr = gd.base * self.world_mult[g] * math.exp(gd.tech_decay * log_tech_ratio) * world_over_domestic
            self.world_price[g] = pr
            if g == SILVER:  # bullion always sells at the world price
                price[g] = pr
                self.imports[g] = 0.0
                self.exports[g] = sup[g]
                bull += sup[g] * pr
                continue
            ti, te, p = self.imp_tariff[g], self.exp_tariff[g], price[g]
            ic, er = pr * (1 + ti + transport), pr * (1 - te - transport)
            im = ex = 0.0
            if p > ic and dem[g] > 0:
                im = min(dem[g] * (p / ic - 1), 0.8 * dem[g], cap / pr)
            elif p < er and sup[g] > 0:
                ex = min(sup[g] * (er / p - 1), 0.8 * sup[g], cap / er)
            cap = max(0.0, cap - im * pr - ex * er)
            sup[g] += im - ex
            self.imports[g], self.exports[g] = im, ex
            tariff += (im * ti + ex * te) * pr
            bal += (ex - im) * pr
            value += (ex + im) * pr
        self.trade_value = value
        return tariff, bal, bull

    def clear(self, pop):
        """Work out rationing, household spending and food satisfaction."""
        cons = 0.0
        fill, sup, dem, hh, price = self.fill, self.supply, self.demand, self.household, self.price
        for g in range(NG):
            d = dem[g]
            f = min(1.0, sup[g] / d) if d > 1e-9 else 1.0
            fill[g] = f
            cons += hh[g] * f * price[g]
        self.consumption_value = cons
        self.food_sat = min(1.0, hh[GRAIN] * fill[GRAIN] / (pop * GOODS[GRAIN].need))

    def update_prices(self):
        price, sup, dem = self.price, self.supply, self.demand
        for g in range(NG):
            if g == SILVER:
                continue
            r = (dem[g] - sup[g]) / (dem[g] + sup[g] + 1e-9)
            price[g] = clamp(price[g] * math.exp(clamp(0.25 * r, -0.08, 0.08)), 0.25 * BASE[g], 6 * BASE[g])

    def drift_world(self, rng):
        wm = self.world_mult
        for g in range(NG):
            wm[g] = clamp(wm[g] + 0.03 * (1 - wm[g]) + 0.012 * rng.gauss(), 0.6, 1.6)
