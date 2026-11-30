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
"""Politics: laws are bills. Each month a pending bill has a chance to pass that depends on how many
influential people are loyalists or radicals, and on who supports or opposes the change."""
from dataclasses import dataclass
from .data import LAWS, NLAWS
from .util import clamp

BILL_MONTHS = 12
COOLDOWN_PASSED, COOLDOWN_FAILED = 36, 12


@dataclass
class Bill:
    law: int
    option: int
    months_left: int = BILL_MONTHS


class Politics:
    def __init__(self, sim):
        self.sim = sim
        self.bill = None
        self.cooldown = [0] * NLAWS

    # ---- pass chance ------------------------------------------------------------------
    def stance_score(self, law, option):
        """Power-weighted desire of the interest groups for changing to this option (-1 .. +1)."""
        groups = self.sim.groups
        cur = self.sim.laws.current[law]
        score = 0.0
        for g in groups.groups:
            delta = groups.desire(g, law, option) - groups.desire(g, law, cur)
            score += g.power_share * clamp(delta / 1.5, -1, 1)
        return score

    def chance(self, law, option):
        """Monthly probability that the bill passes."""
        support = self.sim.groups.weighted_support()
        return clamp(0.02 + 0.5 * support + 0.8 * self.stance_score(law, option), 0.0, 0.6)

    def explain(self, law, option):
        """Everything the UI needs to preview a bill."""
        p = self.chance(law, option)
        groups = self.sim.groups
        cur = self.sim.laws.current[law]
        movers = sorted(((groups.desire(g, law, option) - groups.desire(g, law, cur), g.d.name) for g in groups.groups), reverse=True)
        change = groups.power_change(law, option)
        shifts = ", ".join(f"{groups.groups[i].d.name} {r - 1:+.0%}" for i, r in sorted(change.items(), key=lambda kv: kv[1]))
        return {"monthly": p, "total": 1 - (1 - p) ** BILL_MONTHS,
                "for": [n for d, n in movers if d > 0.15][:3], "against": [n for d, n in reversed(movers) if d < -0.15][:3],
                "power": shifts}

    # ---- player actions -----------------------------------------------------------------
    def block_reason(self, law, option):
        s = self.sim
        o = LAWS[law].options[option]
        if option == s.laws.current[law]:
            return "Already in force."
        if s.clock.year < o.year:
            return f"Not available until {o.year}."
        if s.society.literacy < o.lit:
            return f"Needs {o.lit:.0%} literacy."
        if self.bill:
            return "Another bill is pending."
        if self.cooldown[law] > 0:
            return f"Too soon: {self.cooldown[law]} months left."
        return ""

    def propose(self, law, option):
        why = self.block_reason(law, option)
        if why:
            return False, why
        self.bill = Bill(law, option)
        s = self.sim
        s.log.add(f"{s.clock.year}: Bill introduced: {LAWS[law].title} -> {LAWS[law].options[option].name}.")
        return True, f"Bill introduced. It will be debated for {BILL_MONTHS} months."

    def withdraw(self):
        if not self.bill:
            return False, "No bill is pending."
        self.bill = None
        return True, "Bill withdrawn."

    # ---- monthly -------------------------------------------------------------------------------
    def tick(self):
        for i in range(NLAWS):
            if self.cooldown[i] > 0:
                self.cooldown[i] -= 1
        b = self.bill
        if not b:
            return
        s = self.sim
        if s.rng.random() < self.chance(b.law, b.option):
            self._enact(b)
            return
        b.months_left -= 1
        if b.months_left <= 0:
            self._fail(b)

    def _enact(self, b):
        s = self.sim
        laws, pop = s.laws, s.population
        old = laws.current[b.law]
        for st in pop.strata:  # winners cheer, losers seethe
            d = laws.stance(b.law, b.option, st.idx) - laws.stance(b.law, old, st.idx)
            if d > 0:
                st.loyal = clamp(st.loyal + 0.05 * d, 0, 1)
                st.radical = clamp(st.radical - 0.03 * d, 0, 1)
            elif d < 0:
                st.radical = clamp(st.radical - 0.06 * d, 0, 1)
                st.loyal = clamp(st.loyal + 0.04 * d, 0, 1)
        before = [g.power for g in s.groups.groups]
        laws.set(b.law, b.option)
        pop.refresh_stances()
        s.groups.refresh_laws()
        for st in pop.strata:  # members of groups that wanted the change cheer, members of opponents seethe
            shock = sum(s.groups.support[st.idx][g.idx] * clamp((s.groups.desire(g, b.law, b.option) - s.groups.desire(g, b.law, old)) / 1.5, -1, 1)
                        for g in s.groups.groups)
            st.radical = clamp(st.radical - 0.03 * shock, 0, 1)
            st.loyal = clamp(st.loyal + 0.03 * shock, 0, 1)
        cap = laws.fx["tariff_cap"]
        s.market.imp_tariff = [min(t, cap) for t in s.market.imp_tariff]
        s.market.exp_tariff = [min(t, cap) for t in s.market.exp_tariff]
        self.cooldown[b.law] = COOLDOWN_PASSED
        self.bill = None
        s.log.add(f"{s.clock.year}: LAW PASSED: {LAWS[b.law].title} -> {LAWS[b.law].options[b.option].name}.", 1)
        for g, old_p in zip(s.groups.groups, before):
            if old_p > 0 and abs(g.power / old_p - 1) > 0.1:
                s.log.add(f"      {g.d.name} {'gain' if g.power > old_p else 'lose'} power ({g.power / old_p - 1:+.0%}).")

    def _fail(self, b):
        s = self.sim
        for st in s.population.strata:   # supporters are frustrated
            if s.laws.stance(b.law, b.option, st.idx) - s.laws.stance(b.law, s.laws.current[b.law], st.idx) > 0.3:
                st.radical = clamp(st.radical + 0.02, 0, 1)
        self.cooldown[b.law] = COOLDOWN_FAILED
        self.bill = None
        s.log.add(f"{s.clock.year}: The bill on {LAWS[b.law].title} failed in the legislature.", 1)
