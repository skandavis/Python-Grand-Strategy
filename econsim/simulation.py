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
"""Simulation: owns every subsystem and runs the monthly loop.

Subsystems (each in its own module):
    Market      goods, prices, trade            Economy     production, labour, investment
    Population  9 strata: incomes, SOL, mood    Politics    bills and the chance they pass
    LawBook     laws in force and their effects InterestGroups  factions, popularity, power
    Government  taxes, budget, debt, construction
    Society     technology, literacy, stability MoneySystem money and inflation
    Events      plague, war, harvests, discoveries
"""
from .data import COUNTRIES, GOODS, BUILDINGS, NPROD, WOOL, PORT, LAWS, STRATA, CLASSES, IG_LAW_POWER
from .economy import Economy
from .events import Events
from .export import build_row
from .government import Government
from .groups import InterestGroups
from .laws import LawBook
from .market import Market
from .money import MoneySystem
from .politics import Politics, BILL_MONTHS
from .population import Population
from .society import Society
from .util import Clock, EventLog, Rng, clamp

import math


class Simulation:
    WARMUP_MONTHS = 48

    def __init__(self, country_index=0, seed=1):
        c = self.country = COUNTRIES[country_index]
        self.clock = Clock(c.year)
        self.rng = Rng(seed)
        self.log = EventLog()
        self.history = []                      # one record per year (feeds the charts)
        self.records = []                      # full CSV rows, one per year
        self.dramp = [1.0] * len(GOODS)        # household demand ramp per good
        self.cramp = 0.0                       # industrial coal ramp
        self.market = Market(c.tariff)
        self.laws = LawBook(c)
        self.population = Population(self, c)
        self.society = Society(self, c)
        self.economy = Economy(self, c)
        self.gov = Government(self, c)
        self.money = MoneySystem(self)
        self.events = Events(self)
        self.groups = InterestGroups(self)
        self.politics = Politics(self)
        self.population.refresh_stances()
        self.population.update_shares(rate=1.0)
        if c.name == "England":
            self.market.exp_tariff[WOOL] = 0.15  # the wool custom
        self.society.hundred_years_war = c.name in ("England", "France")
        self._update_ramps()
        self._warm_up(c)
        self.log.add(f"{c.year}: You rule {c.name}. The simulation runs until 1837.")
        self._record()

    # ---- setup -------------------------------------------------------------------
    def _warm_up(self, c):
        """Let prices, wages and employment settle before the player takes over."""
        treasury, soc, tech = self.gov.treasury, self.society, self.society.tech
        for _ in range(self.WARMUP_MONTHS):
            self._economy_stage()
        ec = self.economy
        self.population.total, soc.tech, soc.literacy = c.pop, tech, c.literacy
        ec.incref = ec.gdp_m / soc.pop
        ec.pc0 = ec.gdp_sm / soc.pop
        self.money.calibrate(ec.gdp_sm)
        self.population.calibrate()
        self.groups.calibrate()
        self.gov.treasury = treasury
        self.market.food_sat = 1.0

    def _update_ramps(self):
        y = self.clock.year
        self.dramp = [clamp((y - g.demand_from) / 60.0, 0, 1) if g.demand_from else 1.0 for g in GOODS]
        self.cramp = clamp((y - 1700) / 100.0, 0, 1)

    # ---- the monthly loop ----------------------------------------------------------
    def _economy_stage(self):
        """Production, trade, pricing and investment. Returns (tariff revenue, trade balance, bullion)."""
        m, ec, soc, gov, mon, pop = self.market, self.economy, self.society, self.gov, self.money, self.population
        m.begin_month()
        ec.produce()
        pop.update_shares()
        m.add_household(pop.household_demand(m.price, self.dramp, gov.r_cons))
        capacity = (self.country.coast + 60 * ec.buildings[PORT].level) * self.laws.fx["trade_cap"]
        flows = m.trade(capacity, ec.transport, math.log(soc.frontier_ref / soc.frontier),
                        mon.world_level / mon.price_level)
        m.clear(pop.total)
        ec.account()
        pop.compute_incomes()
        pop.evaluate_sol(m.fill, m.price, self.dramp)
        m.update_prices()
        ec.invest()
        return flows

    def step(self):
        """Advance one month."""
        if self.clock.finished:
            return
        self.events.tick()
        if self.clock.month == 0:
            self._update_ramps()
        tariff, balance, bullion = self._economy_stage()
        self.gov.tick(tariff)
        self.population.update_politics()
        self.groups.update()
        self.society.tick()
        self.politics.tick()
        self.money.tick(balance, bullion)
        self.market.drift_world(self.rng)
        self.clock.t += 1
        if self.clock.month == 0:
            self._record()

    def advance(self, months):
        for _ in range(months):
            if self.clock.finished:
                break
            self.step()

    def _record(self):
        s = self.snapshot()
        self.history.append((s["year"], s["pop"], s["gdp_pc"], s["stability"], s["treasury"], s["wage"]))
        self.records.append(build_row(self))

    @property
    def finished(self):
        return self.clock.finished

    # ---- read-only views for UIs ---------------------------------------------------------
    def good_name(self, g):
        return GOODS[g].name

    def snapshot(self):
        ec, gov, soc, mon, m = self.economy, self.gov, self.society, self.money, self.market
        return {
            "country": self.country.name, "year": self.clock.year, "month": self.clock.month,
            "pop": soc.pop, "gdp": ec.gdp_sm * 12, "gdp_pc": ec.gdp_sm / soc.pop / ec.pc0 * 100,
            "treasury": gov.treasury, "debt": gov.debt, "debt_cap": gov.debt_cap(), "interest": gov.interest_rate,
            "revenue": gov.revenue, "expenses": gov.expenses, "tariffs": gov.tariff_income, "trade_balance": mon.trade_balance,
            "stability": soc.stability, "credit": gov.trust, "inflation": mon.inflation, "price_level": mon.price_level,
            "food": m.food_sat, "unemployment": ec.unemp, "wage": ec.wage, "literacy": soc.literacy,
            "industry": ec.industry_share, "tech": soc.relative_tech, "frontier": soc.frontier / soc.frontier_ref,
            "harvest": soc.harvest, "war": soc.war_months > 0, "queue": len(gov.queue),
            "loyalists": self.population.loyal_share, "radicals": self.population.radical_share,
            "support": self.groups.weighted_support(), "bill": self.bill_info(),
        }

    def goods_rows(self):
        m = self.market
        rows = []
        pl = self.money.price_level
        for g, gd in enumerate(GOODS):
            sup, dem = m.supply[g], m.demand[g]
            rows.append({"idx": g, "name": gd.name, "price": m.price[g] * pl, "world": m.world_price[g] * pl,
                         "supply": sup, "demand": dem, "imports": m.imports[g], "exports": m.exports[g],
                         "imp_tariff": m.imp_tariff[g], "exp_tariff": m.exp_tariff[g],
                         "active": sup + dem + m.imports[g] + m.exports[g] > 1e-6,
                         "flag": "SHORT" if dem > sup * 1.05 else ("glut" if sup > dem * 1.15 else "")})
        return rows

    def building_rows(self):
        ec, pl = self.economy, self.money.price_level
        queued = {}
        for idx, _ in self.gov.queue:
            queued[idx] = queued.get(idx, 0) + 1
        rows = []
        for b in ec.buildings:
            st = ec.status(b)
            rows.append({"idx": b.idx, "name": b.d.name, "level": b.level, "limit": b.limit if b.d.resource else None,
                         "workers": b.level * ec.emp * 5.0 if b.idx < NPROD else 0.0, "output": b.output,
                         "profit": b.profit / b.level if b.level > 0 and b.idx < NPROD else 0.0,
                         "marginal": b.marginal if b.idx < NPROD else 0.0, "cost": b.d.cost * pl,
                         "queued": queued.get(b.idx, 0), "subsidy": b.subsidy, "status": st,
                         "unlock_year": b.unlock_year, "ports_req": b.ports_req, "note": b.note,
                         "good": b.d.out, "resource": b.d.resource,
                         "price": self.market.price[b.d.out] * pl if b.d.out >= 0 else 0.0})
        return rows

    def bill_info(self):
        b = self.politics.bill
        if not b:
            return None
        return {"law": LAWS[b.law].title, "option": LAWS[b.law].options[b.option].name, "months_left": b.months_left,
                "chance": self.politics.chance(b.law, b.option)}

    def strata_rows(self):
        pop, groups = self.population, self.groups
        rows = []
        for st in pop.strata:
            g, share = groups.top_group(st.idx)
            rows.append({"idx": st.idx, "name": st.d.name, "cls": CLASSES[st.d.cls], "pop": st.share * pop.total, "share": st.share,
                         "income": st.aff, "sol": st.sol * 10, "expected": st.expected * 10, "below": st.below,
                         "radical": st.radical, "loyal": st.loyal, "backs": f"{g.d.name} {share:.0%}", "desc": st.d.desc})
        return rows

    def group_rows(self):
        """Interest groups with popularity, power, mood, agenda and what limits their power."""
        gr, laws = self.groups, self.laws
        rows = []
        for g in gr.groups:
            wants, resents = [], []
            for li, law in enumerate(LAWS):
                best = max(range(len(law.options)), key=lambda o: g.d.agenda.get((li, o), 0.0))
                w = g.d.agenda.get((li, best), 0.0)
                if best != laws.current[li] and w >= 0.5:
                    wants.append((w, f"{law.options[best].name}"))
                cw = g.d.agenda.get((li, laws.current[li]), 0.0)
                if cw <= -0.4:
                    resents.append((cw, law.options[laws.current[li]].name))
            mods = []
            for li, opt in enumerate(laws.current):
                m = IG_LAW_POWER.get((li, opt), {}).get(g.d.key)
                if m and abs(m - 1) > 0.04:
                    mods.append(f"{LAWS[li].options[opt].name} x{m:.2f}")
            rows.append({"idx": g.idx, "name": g.d.name, "desc": g.d.desc, "pop": g.popularity, "pop0": g.pop0,
                         "power": g.power_share, "clout": g.d.clout, "sat": g.satisfaction, "loyal": g.loyal, "radical": g.radical,
                         "wants": [n for _, n in sorted(wants, reverse=True)[:3]], "resents": [n for _, n in sorted(resents)[:3]],
                         "mods": mods, "members": gr.members(g)})
        return rows

    def law_rows(self):
        """Every option of every law with its status and the odds of passing it."""
        pol, laws, lit = self.politics, self.laws, self.society.literacy
        rows = []
        for li, law in enumerate(LAWS):
            for oi, o in enumerate(law.options):
                if oi == laws.current[li]:
                    status, ex = "In force", None
                else:
                    why = pol.block_reason(li, oi)
                    ex = pol.explain(li, oi)
                    status = why or "Can propose"
                rows.append({"law": li, "option": oi, "title": law.title, "name": o.name, "desc": o.desc, "status": status,
                             "current": oi == laws.current[li], "year": o.year, "lit": o.lit,
                             "chance": ex["total"] if ex else None, "monthly": ex["monthly"] if ex else None,
                             "for": ex["for"] if ex else [], "against": ex["against"] if ex else [], "power": ex["power"] if ex else ""})
        return rows

    def queue_rows(self):
        return [(BUILDINGS[i].name, p) for i, p in self.gov.queue]

    def final_score(self):
        s, h0 = self.snapshot(), self.history[0]
        pop_x, pc_x = s["pop"] / h0[1], s["gdp_pc"] / h0[2]
        debt_ok = 1.0 if s["debt"] < s["gdp"] else 0.8
        score = int(100 * pop_x ** 0.4 * pc_x ** 0.8 * (0.5 + s["stability"] / 100) * (1 + s["literacy"]) * debt_ok)
        return {"score": score, "pop_x": pop_x, "pc_x": pc_x, "tech": s["tech"], "frontier": s["frontier"]}
