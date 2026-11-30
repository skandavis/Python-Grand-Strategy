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
"""Money supply, the domestic price level and the world price level."""
from .util import clamp


class MoneySystem:
    def __init__(self, sim):
        self.sim = sim
        self.supply = 1.0          # set after warm-up
        self.base_supply = 1.0
        self.price_level = 1.0     # domestic
        self.world_level = 1.0     # rest of the world
        self.inflation = 0.0       # annualized, smoothed
        self.trade_balance = 0.0

    def calibrate(self, gdp):
        """Fix the money stock so the price level starts at 1.0."""
        self.base_supply = 6 * gdp
        self.supply = self.base_supply / self.sim.laws.fx["velocity"]

    def tick(self, trade_balance, bullion):
        s = self.sim
        self.supply += trade_balance * self.price_level * 0.3 + bullion * self.price_level * 0.25 + 0.00015 * self.base_supply
        if 1520 * 12 <= s.clock.t < 1640 * 12:    # Price Revolution abroad
            self.world_level *= 1.0009
        target = self.supply * s.laws.fx["velocity"] / (6 * s.economy.gdp_sm)
        old = self.price_level
        self.price_level = clamp(old + 0.05 * (target - old), 0.3, 8.0)
        self.inflation += 0.1 * ((self.price_level / old - 1) * 12 - self.inflation)
        self.trade_balance = trade_balance * self.price_level
