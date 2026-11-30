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
"""Scripted and random events: harvests, plague, wars, deposit discoveries, era flavour."""
from .data import FLAVOR
from .util import clamp


class Events:
    def __init__(self, sim):
        self.sim = sim

    def tick(self):
        s = self.sim
        soc, c, y, t = s.society, s.country, s.clock.year, s.clock.t
        if s.clock.month == 0:
            self._new_year(y)
        if c.plague and 1347 * 12 + 8 <= t < 1352 * 12:
            soc.pop *= 0.9915
            if t == 1347 * 12 + 8:
                s.log.add("1347: The Black Death arrives. Population collapses.", 1)
            if t == 1352 * 12 - 1:
                s.log.add("1351: The plague recedes. Labor is scarce and wages are rising.")
        if y < 1750 and s.rng.random() < 0.025 / 12:
            loss = 0.03 + 0.05 * s.rng.random()
            soc.pop *= 1 - loss
            s.log.add(f"{y}: Epidemic kills {int(loss * 100)}% of the population.", 1)
        self._war(y, t)

    def _new_year(self, y):
        s = self.sim
        soc = s.society
        soc.harvest = clamp(1 + 0.12 * s.rng.gauss() + (-0.03 if 1560 <= y < 1700 else 0.0), 0.55, 1.2)
        if soc.harvest < 0.8:
            s.log.add(f"{y}: Harvest failure ({int(soc.harvest * 100)}% of normal). Grain prices spike.", 1)
        elif soc.harvest > 1.15:
            s.log.add(f"{y}: Bumper harvest.")
        for b in s.economy.prod:
            if b.d.resource and b.note and b.unlock_year == y and y > s.country.year and b.limit > 0:
                if b.ports_req:
                    s.log.add(f"{y}: {b.note} discovered. Build {b.d.name} there (needs {b.ports_req} ports).", 1)
                else:
                    s.log.add(f"{y}: {b.note} open. You can now build {b.d.name}.", 1)
        for fy, text in FLAVOR:
            if fy == y:
                s.log.add(f"{y}: {text}")

    def _war(self, y, t):
        s, soc = self.sim, self.sim.society
        if soc.hundred_years_war:
            if t < 1453 * 12:
                soc.war_months = 1
            else:
                soc.hundred_years_war = False
                soc.war_months = 0
                s.log.add("1453: The Hundred Years' War ends.")
        elif soc.war_months > 0:
            soc.war_months -= 1
            if soc.war_months == 0:
                s.log.add(f"{y}: The war ends.")
        elif s.rng.random() < 0.07 / 12:
            soc.war_months = 12 + int(s.rng.random() * 48)
            s.log.add(f"{y}: War breaks out! Military costs rise for {soc.war_months} months.", 1)
