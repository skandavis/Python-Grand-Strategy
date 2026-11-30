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
"""Production, labour, profits, wages and private investment."""
from .data import (BUILDINGS, BASE, NPROD, NB, W, WF, GRAIN, COAL, FARM, ROAD, PORT, WEAVER, SMITH, GUILD,
                   MANUFACTURING)
from .util import clamp

OPEN, NO_DEPOSIT, LOCKED_ERA, LOCKED_PORTS = range(4)


class Building:
    """One building type in the player's country: level, deposit limits and last month's results."""
    __slots__ = ("idx", "d", "level", "limit", "unlock_year", "ports_req", "note", "subsidy",
                 "profit", "marginal", "output", "eff", "used", "coal")

    def __init__(self, idx):
        self.idx, self.d = idx, BUILDINGS[idx]
        self.level = 0.0
        self.limit = 0.0           # max levels for deposit-bound buildings
        self.unlock_year = 99999
        self.ports_req = 0
        self.note = ""
        self.subsidy = False
        self.profit = self.marginal = self.output = 0.0
        self.eff = 1.0
        self.used = ()
        self.coal = 0.0

    def status(self, year, ports):
        if not self.d.resource:
            return OPEN
        if self.limit <= 0:
            return NO_DEPOSIT
        if year < self.unlock_year:
            return LOCKED_ERA
        if ports < self.ports_req:
            return LOCKED_PORTS
        return OPEN


class Economy:
    def __init__(self, sim, country):
        self.sim = sim
        self.buildings = [Building(i) for i in range(NB)]
        self.prod = self.buildings[:NPROD]
        self.wage = 2.0
        self.gdp_m = self.gdp_sm = 0.0   # real GDP, monthly and smoothed
        self.incref = self.pc0 = 0.0     # reference income and GDP/capita at start
        self.emp = 1.0                   # employment ratio when labour is short
        self.unemp = 0.0
        self.unemp_workers = 0.0
        self.labor_supply = self.labor_demand = 0.0
        self.road_bonus, self.transport = 1.0, 0.22
        self.land_tax = self.subsidy_cost = 0.0
        self.industry_share = 0.0
        self._setup(country)

    def _setup(self, c):
        pop = c.pop
        tl = pop * WF / W * 0.92
        sp = sum(c.shares[:7])
        b = self.buildings
        for i in range(7):
            b[i].level = c.shares[i] / sp * tl
        for i in range(3):
            b[PORT + i].level = c.shares[7 + i] * tl
        for i, idx in enumerate((0, 1, 2, 3)):  # native resources: farmland, pasture, forest, ore
            b[idx].limit = max(b[idx].level * c.limits[i], 4)
            b[idx].unlock_year = 0
        for dep in c.deposits:
            bd = b[dep.building]
            bd.limit, bd.unlock_year, bd.ports_req, bd.note = dep.limit, dep.year, dep.ports, dep.note
            if dep.year <= c.year:
                bd.level = dep.initial

    @property
    def ports(self):
        return self.buildings[PORT].level

    def status(self, b):
        return b.status(self.sim.clock.year, self.ports)

    # ---- monthly stages ----------------------------------------------------
    def produce(self):
        """Labour allocation, output, and input demand."""
        s = self.sim
        m, soc, fx = s.market, s.society, s.laws.fx
        ls = soc.pop * WF * fx["labor"]
        ld = sum(b.level for b in self.prod) * W
        self.labor_supply, self.labor_demand = ls, ld
        emp = ls / ld if ld > ls else 1.0
        un = ls - ld if ld < ls else 0.0
        self.emp, self.unemp_workers, self.unemp = emp, un, un / ls
        rd = self.buildings[ROAD].level / (soc.pop * 0.001 + 1)
        self.road_bonus = 1 + 0.02 * min(rd, 8.0)
        self.transport = 0.22 / (1 + 0.12 * rd)
        stm = 0.85 + 0.0015 * soc.stability
        base_eff = stm * self.road_bonus
        manu_mult = fx["manu"] * (1 + 0.2 * s.cramp * m.fill[COAL])
        fill, supply, demand, cramp = m.fill, m.supply, m.demand, s.cramp
        for b in self.prod:
            d = b.d
            if b.idx == FARM:
                eff = soc.tech ** 0.7 * fx["farm"] * soc.harvest * base_eff
            else:
                eff = soc.tech * base_eff
            manufacturing = WEAVER <= b.idx <= GUILD
            if manufacturing:
                eff *= manu_mult
            l = b.level * emp
            fin = 1.0
            for g, q in d.inputs:
                if fill[g] < fin:
                    fin = fill[g]
            b.output = l * d.qty * eff * fin
            b.eff = eff
            supply[d.out] += b.output
            used = []
            for g, q in d.inputs:
                demand[g] += l * q
                used.append(l * q * fin)
            b.used = used
            b.coal = 0.0
            if manufacturing and cramp > 0:  # industry burns coal once the era arrives
                cd = l * 0.8 * cramp
                demand[COAL] += cd
                b.coal = cd * fill[COAL]
        supply[GRAIN] += un * 1.2 * soc.harvest  # subsistence farming by the unemployed

    def income_index(self):
        if self.incref <= 0:
            return 1.0
        return clamp((self.gdp_m / self.sim.society.pop) / self.incref, 0.5, 3.0)

    def account(self):
        """Profit and loss per building, GDP, state tax take and wages."""
        s = self.sim
        m, gov, soc = s.market, s.gov, s.society
        price, wage, emp, cramp = m.price, self.wage, self.emp, s.cramp
        r_land, lt = gov.r_land, s.laws.fx["land_tax"]
        taxeff = gov.tax_efficiency
        va = vac = taxrev = subcost = 0.0
        for b in self.prod:
            d = b.d
            l = b.level
            rv = b.output * price[d.out]
            ic = b.coal * price[COAL]
            vc = b.coal * BASE[COAL]
            for (g, q), used in zip(d.inputs, b.used):
                ic += used * price[g]
                vc += used * BASE[g]
            wg = l * emp * W * wage
            tx = r_land * rv * lt if d.resource else 0.0
            sb = 0.3 * wg if b.subsidy else 0.0
            b.profit = rv - ic - wg - d.upkeep * l - tx + sb
            taxrev += tx * taxeff
            subcost += sb
            va += rv - ic
            vac += b.output * BASE[d.out] - vc
            # profit a new level would make (drives private investment)
            urv = d.qty * b.eff * price[d.out]
            uic = sum(q * price[g] for g, q in d.inputs)
            if WEAVER <= b.idx <= GUILD:
                uic += 0.8 * cramp * price[COAL]
            uw = W * wage
            b.marginal = urv - uic - uw - d.upkeep - (r_land * urv * lt if d.resource else 0.0) + (0.3 * uw if b.subsidy else 0.0)
        self.land_tax, self.subsidy_cost = taxrev, subcost
        self.gdp_m = vac + self.unemp_workers * 1.2 * soc.harvest * BASE[GRAIN]
        self.gdp_sm = self.gdp_m if self.gdp_sm <= 0 else 0.97 * self.gdp_sm + 0.03 * self.gdp_m
        # wages follow labour tightness, bounded by subsistence and productivity
        ld, ls = self.labor_demand, self.labor_supply
        self.wage *= 1 + clamp(0.08 * (ld / ls - 0.96), -0.02, 0.02)
        wmin = 1.25 * price[GRAIN]
        wmax = max(wmin, 0.85 * va / (min(ld, ls) + 1e-9))
        self.wage = clamp(self.wage, wmin, wmax)

    def invest(self):
        """Capital flows to the best returns; unprofitable levels decay."""
        year, ports = self.sim.clock.year, self.ports
        budget = 0.3 * sum(b.profit for b in self.prod if b.profit > 0)
        weights, total = [], 0.0
        for b in self.prod:
            roi = b.marginal / b.d.cost - 0.008
            room = (b.status(year, ports) == OPEN and b.level < b.limit) if b.d.resource else True
            w = roi if (roi > 0 and room) else 0.0
            weights.append(w)
            total += w
        for b, w in zip(self.prod, weights):
            if total > 0 and w > 0:
                add = budget * w / total / b.d.cost
                b.level += min(add, b.limit - b.level) if b.d.resource else add
            if b.marginal < 0:
                b.level *= 0.997
        ls = self.labor_supply
        self.industry_share = sum(self.buildings[i].level for i in MANUFACTURING) * W / ls if ls else 0.0
