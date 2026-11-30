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
"""Technology, literacy and national stability. (Who the people are lives in population.py.)"""
from .data import GRAIN, UNIV, tech_growth
from .util import clamp


class Society:
    def __init__(self, sim, country):
        self.sim = sim
        self.literacy = country.literacy
        self.stability = 62.0
        self.harvest = 1.0
        self.war_months = 0
        self.hundred_years_war = False
        self.revolt_cooldown = 0
        f = 1.0  # world technology frontier, integrated from 1337 to our start date
        for t in range(1337 * 12, country.year * 12):
            f *= 1 + 1.4 * tech_growth(t // 12)
        self.frontier = self.frontier_ref = f
        self.tech = f * country.tech

    @property
    def pop(self):
        return self.sim.population.total

    @pop.setter
    def pop(self, v):
        self.sim.population.total = v

    @property
    def relative_tech(self):
        return self.tech / self.frontier_ref

    def tick(self):
        s = self.sim
        m, gov, ec, y = s.market, s.gov, s.economy, s.clock.year
        fx = s.laws.fx
        fs = m.food_sat
        # population follows food supply (Malthus); relief softens famine
        g = 0.00015 + 0.0035 * (fs - 0.93)
        if g < 0:
            g *= 1 - clamp(0.5 * gov.spend[3] * fx["relief"], 0, 0.9)
        if s.clock.t >= 1750 * 12:
            g += 0.00008
        self.pop *= 1 + g
        u = ec.buildings[UNIV].level / (self.pop * 0.001)
        self.literacy += 0.00004 * fx["lit"] * (0.2 + 1.5 * gov.spend[2] + u) * (1 - self.literacy / 0.95)
        k = clamp(0.35 + 3 * self.literacy + 0.7 * u, 0.35, 2.5)
        gg = tech_growth(y)
        self.frontier *= 1 + 1.4 * gg
        self.tech *= 1 + gg * k * (1 + 2 * max(0.0, self.frontier / self.tech - 1)) * (0.6 + 0.004 * self.stability)
        self._stability()

    def _stability(self):
        """National stability mostly mirrors how many people are loyal versus radical."""
        s = self.sim
        gov, mon, pop = s.gov, s.money, s.population
        target = (45 + 75 * (pop.loyal_share - pop.radical_share)
                  - 40 * max(0.0, mon.inflation - 0.04)
                  - (4 if self.war_months > 0 else 0)
                  - 15 * max(0.0, 0.6 - gov.spend[1])
                  + s.laws.fx["order"])
        self.stability = clamp(self.stability + 0.06 * (clamp(target, 0, 100) - self.stability), 0, 100)
        if self.revolt_cooldown > 0:
            self.revolt_cooldown -= 1
        if self.stability < 12 and self.revolt_cooldown == 0:
            who = pop.most_radical()
            for b in s.economy.prod:
                b.level *= 0.95
            gov.treasury *= 0.7
            self.pop *= 0.98
            self.stability = 35.0
            self.revolt_cooldown = 84
            for st in pop.strata:   # the uprising is put down or appeased: anger burns off
                st.radical *= 0.5
                st.loyal = min(1.0 - st.radical, st.loyal + 0.1)
            s.log.add(f"{s.clock.year}: REVOLT! The {who} rise up. Estates burned, treasury looted, order restored at a cost.", 2)
