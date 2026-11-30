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
"""Population: 9 professions in 3 classes, each with its own income, shopping basket,
standard of living (SOL), expectations, and political mood (radicals / loyalists)."""
import math
from .data import (STRATA, NS, NG, GOODS, BASE, MULT, NEED, NEED_IDX, SOL_CAP, WORKER_MAP, PROFIT_MAP, ELITE_SHARES,
                   DEFAULT_ELITE, DEFAULT_SHARES, ARISTOCRATS, CLERGY, MERCHANTS, YEOMEN, ARTISANS, OFFICIALS,
                   PEASANTS, LABORERS, SOLDIERS, FARM, PASTURE, W, CLASSES)
from .util import clamp

SQRT2 = math.sqrt(2.0)


class Stratum:
    """Runtime state of one profession."""
    __slots__ = ("d", "idx", "share", "income_pc", "ref_pc", "aff", "ratio", "demand", "cons_value",
                 "sol", "e0", "expected", "below", "radical", "loyal", "stance")

    def __init__(self, d, idx):
        self.d, self.idx = d, idx
        self.share = DEFAULT_SHARES[idx]
        self.income_pc = self.ref_pc = 0.0
        self.aff = 1.0                 # purchasing power vs. the starting level
        self.ratio = [0.0] * NG        # per-good consumption relative to the desired basket
        self.demand = [0.0] * NG
        self.cons_value = 0.0
        self.sol = 1.0                 # standard of living (1.0 = the starting level)
        self.e0 = 1.0                  # starting expectation, set at calibration
        self.expected = d.expect
        self.below = 0.0               # fraction of the stratum living below expectations
        self.radical = self.loyal = 0.0
        self.stance = 0.0              # mood from the laws currently in force


class Population:
    def __init__(self, sim, country):
        self.sim = sim
        self.total = country.pop       # thousands
        self.strata = [Stratum(d, i) for i, d in enumerate(STRATA)]
        self.elite = ELITE_SHARES.get(country.name, DEFAULT_ELITE)
        self.lit0 = country.literacy

    # ---- structure ---------------------------------------------------------------
    def update_shares(self, rate=0.03):
        """Social mobility: professions grow or shrink with the jobs the economy offers."""
        s = self.sim
        ec, fx, gov, soc = s.economy, s.laws.fx, s.gov, s.society
        y = fx["yeomen"]
        workers = [0.0] * NS
        for b in ec.prod:
            w = b.level * ec.emp * W
            if b.idx == FARM:
                workers[YEOMEN] += w * y
                workers[PEASANTS] += w * (1 - y)
            else:
                for p, wt in WORKER_MAP[b.idx]:
                    workers[p] += w * wt
        workers[PEASANTS] += ec.unemp_workers * 0.5
        workers[LABORERS] += ec.unemp_workers * 0.5
        tot = sum(workers) or 1.0
        ar, cl, me, of, so = self.elite
        sp = gov.spend
        target = [0.0] * NS
        target[ARISTOCRATS], target[MERCHANTS] = ar, me
        target[CLERGY] = cl * (0.5 + 0.5 * fx["tithe"])
        target[OFFICIALS] = of * (0.5 + 0.5 * sp[0] + sp[2])
        target[SOLDIERS] = so * (0.4 + 1.2 * sp[1]) * (1.4 if soc.war_months > 0 else 1.0)
        pool = 1.0 - sum(target)
        for p in (YEOMEN, ARTISANS, PEASANTS, LABORERS):
            target[p] = pool * workers[p] / tot
        for st in self.strata:
            st.share += rate * (target[st.idx] - st.share)

    def compute_incomes(self):
        """Who earns what this month: wages, rents, profits, tithes, public pay, minus taxes."""
        s = self.sim
        ec, m, gov, fx = s.economy, s.market, s.gov, s.laws.fx
        inc = [0.0] * NS
        y, wage, emp = fx["yeomen"], ec.wage, ec.emp
        yy = min(0.9, 2 * y)
        for b in ec.prod:
            w = b.level * emp * W * wage
            if b.idx == FARM:
                inc[YEOMEN] += w * y
                inc[PEASANTS] += w * (1 - y)
            else:
                for p, wt in WORKER_MAP[b.idx]:
                    inc[p] += w * wt
            pr = b.profit if b.profit > 0 else 0.0
            if b.idx in (FARM, PASTURE):  # rents shrink as independent farmers take over
                inc[ARISTOCRATS] += pr * 0.8 * (1 - yy)
                inc[YEOMEN] += pr * 0.8 * yy
            else:
                for p, sh in PROFIT_MAP.get(b.idx, ()):
                    inc[p] += pr * sh
        inc[MERCHANTS] += 0.04 * m.trade_value
        inc[CLERGY] += 0.035 * ec.gdp_m * fx["tithe"]
        adm, mil, edu, rel = gov.last_costs
        inc[OFFICIALS] += 0.6 * (adm + edu)
        inc[SOLDIERS] += 0.7 * mil
        inc[PEASANTS] += 0.5 * rel * fx["relief"]
        inc[LABORERS] += 0.5 * rel * fx["relief"]
        sub = ec.unemp_workers * 1.2 * s.society.harvest * BASE[0]
        inc[PEASANTS] += sub * 0.5
        inc[LABORERS] += sub * 0.5
        burden, r_poll, r_cons = fx["burden"], gov.r_poll, gov.r_cons
        total = self.total
        for st in self.strata:
            head = st.share * total
            if st.d.cls > 0:   # the upper classes are exempt from the poll tax
                inc[st.idx] -= r_poll * head * burden
            inc[st.idx] -= r_cons * st.cons_value * burden
            pc = max(inc[st.idx], 0.0) / head if head > 0 else 0.0
            st.income_pc = pc if st.income_pc == 0 else st.income_pc + 0.2 * (pc - st.income_pc)
            st.aff = clamp(st.income_pc / st.ref_pc, 0.4, 3.0) if st.ref_pc > 0 else 1.0

    # ---- consumption ------------------------------------------------------------------
    def household_demand(self, price, ramp, cons_tax):
        """Each stratum buys its own basket. Returns total household demand per good."""
        taxm = 1 - 0.5 * cons_tax
        pt = [0.0] * NG
        for g in NEED_IDX:
            if ramp[g] > 0:
                gd = GOODS[g]
                pt[g] = (gd.base / price[g]) ** gd.elasticity * taxm
        totals = [0.0] * NG
        pop = self.total
        for st in self.strata:
            la, head = math.log(st.aff), st.share * pop
            mult, ratio, dem = MULT[st.idx], st.ratio, st.demand
            for g in NEED_IDX:
                if ramp[g] > 0:
                    ie = GOODS[g].income_elast
                    r = pt[g] * (math.exp(ie * la) if ie else 1.0)
                    ratio[g] = r
                    d = head * mult[g] * NEED[g] * ramp[g] * r
                else:
                    ratio[g] = d = 0.0
                dem[g] = d
                totals[g] += d
        return totals

    def evaluate_sol(self, fill, price, ramp):
        """Standard of living = half 'is my basket on the table' (capped: you cannot eat twice as much),
        half real purchasing power (income against the cost of this stratum's own basket)."""
        for st in self.strata:
            num = den = cons = cost = 0.0
            mult, ratio, dem = MULT[st.idx], st.ratio, st.demand
            for g in NEED_IDX:
                if ramp[g] <= 0.05:
                    continue
                w = BASE[g] * NEED[g] * mult[g] * ramp[g]
                r = ratio[g] * fill[g]
                num += w * (r if r < SOL_CAP[g] else SOL_CAP[g])
                cost += w * price[g] / BASE[g]
                den += w
                cons += dem[g] * fill[g] * price[g]
            if den > 0:
                sol = 0.5 * num / den + 0.5 * clamp(st.aff / (cost / den), 0.3, 3.0)
            else:
                sol = 1.0
            st.sol += 0.15 * (sol - st.sol)
            st.cons_value = cons

    # ---- politics -------------------------------------------------------------------------
    def expected_sol(self, st):
        soc = self.sim.society
        return st.e0 * (soc.frontier / soc.frontier_ref) ** 0.25 * (1 + 0.3 * (soc.literacy - self.lit0))

    def update_politics(self, rate=0.03):
        """The more people below their expected SOL, the more radicals; the rest drift toward loyalty."""
        s = self.sim
        gov, soc = s.gov, s.society
        for st in self.strata:
            st.expected = self.expected_sol(st)
            mean = max(st.sol, 0.05)
            z = (st.expected - mean) / (st.d.spread * mean)
            st.below = 0.5 * (1 + math.erf(z / SQRT2))
            tr = 0.92 * st.below ** 1.15
            tl = (1 - st.below) * 0.78 + 0.03 * st.stance
            if st.idx == SOLDIERS:
                tl += 0.15 * (gov.spend[1] - 0.5)
            elif st.idx == OFFICIALS:
                tl += 0.10 * (gov.spend[0] - 0.5)
            if soc.war_months > 0 and st.d.cls == 2:
                tl -= 0.04
            tr, tl = clamp(tr, 0, 1), clamp(tl, 0, 1)
            if tr + tl > 1:
                k = 1 / (tr + tl)
                tr, tl = tr * k, tl * k
            st.radical += rate * (tr - st.radical)
            st.loyal += rate * (tl - st.loyal)

    def refresh_stances(self):
        laws = self.sim.laws
        for st in self.strata:
            st.stance = laws.stance_total(st.idx)

    def calibrate(self):
        """After warm-up: today's incomes and living standards become the reference level."""
        for st in self.strata:
            st.ref_pc = max(st.income_pc, 1e-9)
            st.aff = 1.0
            st.e0 = st.sol * st.d.expect   # everyone starts a little above what they expect
        self.refresh_stances()
        self.update_politics(rate=1.0)

    # ---- aggregates ------------------------------------------------------------------------------
    @property
    def loyal_share(self):
        return sum(st.share * st.loyal for st in self.strata)

    @property
    def radical_share(self):
        return sum(st.share * st.radical for st in self.strata)

    def class_summary(self):
        out = []
        for c, name in enumerate(CLASSES):
            members = [st for st in self.strata if st.d.cls == c]
            sh = sum(st.share for st in members) or 1e-9
            out.append({"name": name, "share": sh, "sol": sum(st.share * st.sol for st in members) / sh,
                        "radical": sum(st.share * st.radical for st in members) / sh,
                        "loyal": sum(st.share * st.loyal for st in members) / sh})
        return out

    def most_radical(self):
        return max(self.strata, key=lambda st: st.share * st.radical).d.name
