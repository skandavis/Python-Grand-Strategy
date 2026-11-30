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
"""Interest groups: organised factions that people back, that want particular laws, and whose power
is capped or boosted by certain laws.

Every stratum backs a mix of groups (IG_AFFINITY); that mix defines each group's starting popularity.
Afterwards support drifts: unhappy people drift to groups that are unhappy with the laws, happy people
to groups that are satisfied. A group's power = its clout x the laws' multipliers x (popularity trend)."""
import math
from .data import IG_DEFS, IG_AFFINITY, IG_LAW_POWER, IG_KEYS, NIG, NS, LAWS, NLAWS, STRATA
from .util import clamp


class InterestGroup:
    __slots__ = ("d", "idx", "popularity", "pop0", "power", "power_share", "satisfaction", "loyal", "radical",
                 "law_mult", "agenda_laws")

    def __init__(self, d, idx):
        self.d, self.idx = d, idx
        self.popularity = self.pop0 = 0.0
        self.power = self.power_share = 0.0
        self.satisfaction = 0.0       # how well the laws in force match their agenda (-1 .. +1)
        self.loyal = self.radical = 0.0
        self.law_mult = 1.0           # product of the laws' power multipliers
        self.agenda_laws = len({law for law, _ in d.agenda})


class InterestGroups:
    POWER_MIN, POWER_MAX = 0.15, 3.0

    def __init__(self, sim):
        self.sim = sim
        self.groups = [InterestGroup(d, i) for i, d in enumerate(IG_DEFS)]
        self.support = [list(row) for row in IG_AFFINITY]   # support[stratum][group]
        self.pull0 = [[0.0] * NIG for _ in range(NS)]
        self.refresh_laws()
        self._aggregate()
        for g in self.groups:
            g.pop0 = max(g.popularity, 1e-6)
        self._powers()

    # ---- laws -> satisfaction and power multipliers ------------------------------------
    def desire(self, g, law, option):
        return g.d.agenda.get((law, option), 0.0)

    def refresh_laws(self):
        cur = self.sim.laws.current
        for g in self.groups:
            tot = sum(g.d.agenda.get((law, opt), 0.0) for law, opt in enumerate(cur))
            g.satisfaction = clamp(tot / max(g.agenda_laws, 1) * 1.5, -1, 1)
            m = 1.0
            for law, opt in enumerate(cur):
                m *= IG_LAW_POWER.get((law, opt), {}).get(g.d.key, 1.0)
            g.law_mult = clamp(m, self.POWER_MIN, self.POWER_MAX)
        self._powers()

    def power_multipliers(self, law, option):
        """{group index: multiplier} an option applies."""
        eff = IG_LAW_POWER.get((law, option), {})
        return {i: eff[k] for i, k in enumerate(IG_KEYS) if k in eff}

    def power_change(self, law, option):
        """Relative power change of every group if `option` replaced the current one: {group index: ratio}."""
        cur = self.sim.laws.current[law]
        old, new = self.power_multipliers(law, cur), self.power_multipliers(law, option)
        out = {}
        for i in range(NIG):
            r = new.get(i, 1.0) / old.get(i, 1.0)
            if abs(r - 1) > 0.04:
                out[i] = r
        return out

    # ---- popularity, power, mood ---------------------------------------------------------
    def _aggregate(self):
        pop = self.sim.population
        sup = self.support
        for g in self.groups:
            i = g.idx
            num = lo = ra = 0.0
            for st in pop.strata:
                w = st.share * sup[st.idx][i]
                num += w
                lo += w * st.loyal
                ra += w * st.radical
            g.popularity = num
            g.loyal = lo / num if num > 1e-9 else 0.0
            g.radical = ra / num if num > 1e-9 else 0.0

    def _powers(self):
        tot = 0.0
        for g in self.groups:
            trend = (g.popularity / g.pop0) ** 0.6 if g.pop0 > 0 else 1.0
            g.power = g.d.clout * g.law_mult * trend
            tot += g.power
        for g in self.groups:
            g.power_share = g.power / tot if tot > 0 else 0.0

    def calibrate(self):
        """After warm-up: remember today's mood so only *changes* move people between groups."""
        for st in self.sim.population.strata:
            mood = st.loyal - st.radical
            for g in self.groups:
                self.pull0[st.idx][g.idx] = mood * g.satisfaction
        self._aggregate()
        for g in self.groups:
            g.pop0 = max(g.popularity, 1e-6)
        self._powers()

    def update(self, rate=0.01):
        """Monthly: people drift toward the groups that match their mood, then recompute power."""
        sat = [g.satisfaction for g in self.groups]
        for st in self.sim.population.strata:
            mood = st.loyal - st.radical
            row, p0 = IG_AFFINITY[st.idx], self.pull0[st.idx]
            tw = [row[i] * math.exp(1.5 * (mood * sat[i] - p0[i])) if row[i] > 0 else 0.0 for i in range(NIG)]
            tot = sum(tw) or 1.0
            cur = self.support[st.idx]
            for i in range(NIG):
                cur[i] += rate * (tw[i] / tot - cur[i])
        self._aggregate()
        self._powers()

    # ---- politics ---------------------------------------------------------------------------
    def weighted_support(self):
        """Power-weighted loyalists minus radicals across the groups: do the people who matter back you?"""
        return sum(g.power_share * (g.loyal - g.radical) for g in self.groups)

    def top_group(self, stratum):
        row = self.support[stratum]
        i = max(range(NIG), key=lambda k: row[k])
        return self.groups[i], row[i]

    def members(self, group):
        """Stratum composition of a group: [(stratum name, share of the group)]."""
        i = group.idx
        pop = self.sim.population
        parts = [(st.d.name, st.share * self.support[st.idx][i]) for st in pop.strata]
        tot = sum(p for _, p in parts) or 1.0
        return sorted(((n, p / tot) for n, p in parts if p / tot > 0.02), key=lambda x: -x[1])
