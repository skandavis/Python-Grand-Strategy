"""The state: taxes, budget, debt, construction queue, laws and the player's actions."""
from data import (BUILDINGS, NB, NPROD, NG, PORT, ROAD, UNIV, LAW_TITLES, LAW_OPTIONS, LAW_TARIFF_MAX,
                   LAW_INTEREST, LAW_CREDIT)
from economy import OPEN
from util import clamp

ADMIN, MILITARY, EDUCATION, RELIEF = range(4)
MAX_QUEUE = 16


class Government:
    def __init__(self, sim, country):
        self.sim = sim
        self.laws = list(country.laws)
        self.law_cooldown = 0
        self.r_land, self.r_poll, self.r_cons = country.taxes
        self.spend = [0.6, 0.6, 0.3, 0.3]     # funding levels 0..1
        self.treasury = country.treasury
        self.debt = 0.0
        self.trust = 70.0                     # credit rating
        self.interest_rate = 0.05
        self.queue = []                       # [building index, months of progress]
        self.tech_cooldown = 0
        self.revenue = self.expenses = self.tariff_income = self.tax_burden = 0.0

    @property
    def tax_efficiency(self):
        return 0.5 + 0.5 * self.spend[ADMIN]

    @property
    def tariff_cap(self):
        return LAW_TARIFF_MAX[self.laws[1]]

    def debt_cap(self):
        s = self.sim
        return s.economy.gdp_sm * 12 * s.money.price_level * LAW_CREDIT[self.laws[3]] * (self.trust / 70.0)

    # ---- monthly budget ---------------------------------------------------------
    def tick(self, tariff_rev):
        s = self.sim
        ec, m, soc, pl = s.economy, s.market, s.society, s.money.price_level
        pop, spend, te = soc.pop, self.spend, self.tax_efficiency
        poll, cons = self.r_poll * pop * te, self.r_cons * m.consumption_value * te
        scale = max(0.5, ec.gdp_sm / pop / ec.pc0) ** 0.8   # public wages rise with prosperity
        war = 1.8 if soc.war_months > 0 else 1.0
        costs = (spend[ADMIN] * 0.02 * pop * scale, spend[MILITARY] * 0.05 * pop * war * scale,
                 spend[EDUCATION] * 0.005 * pop * scale, spend[RELIEF] * 0.01 * pop * scale)
        b = ec.buildings
        upkeep = b[PORT].level * 1.5 + b[ROAD].level + b[UNIV].level * 2
        rev = ec.land_tax + poll + cons + tariff_rev
        exp = sum(costs) + upkeep + ec.subsidy_cost
        self.tax_burden = (ec.land_tax + poll + cons) / (ec.gdp_m + 1)
        gy = ec.gdp_sm * 12 * pl
        self.interest_rate = clamp(0.05 + 0.10 * (1 - self.trust / 100) + 0.04 * self.debt / (gy + 1)
                                   + LAW_INTEREST[self.laws[3]], 0.02, 0.35)
        interest = self.debt * self.interest_rate / 12
        build_spend = self._construct(pl, pop, soc)
        self.treasury += (rev - exp) * pl - interest - build_spend
        self.revenue, self.expenses, self.tariff_income = rev * pl, exp * pl + interest + build_spend, tariff_rev * pl
        if self.treasury < 0:
            if self.debt - self.treasury < self.debt_cap() * 1.2:   # emergency borrowing
                self.debt -= self.treasury
                self.treasury = 0.0
                self.trust -= 0.4
            else:
                self.debt *= 0.5
                self.treasury = 0.0
                self.trust = max(5.0, self.trust - 40)
                soc.stability -= 15
                s.log.add(f"{s.clock.year}: STATE BANKRUPTCY. Creditors take a 50% haircut; credit collapses.", 2)
        self.trust = min(self.trust + 0.15, 90.0)
        if self.law_cooldown > 0:
            self.law_cooldown -= 1
        if self.tech_cooldown > 0:
            self.tech_cooldown -= 1

    def _construct(self, pl, pop, soc):
        """Pay for queued projects out of a monthly construction capacity."""
        s = self.sim
        cap = 0.025 * pop * (0.5 + 0.5 * self.spend[ADMIN]) * pl
        spent, i = 0.0, 0
        while i < len(self.queue):
            idx, prog = self.queue[i]
            step = BUILDINGS[idx].cost * pl / 12
            pay = min(step, cap, max(0.0, self.treasury - spent))
            cap -= pay
            spent += pay
            prog += pay / step
            if prog >= 11.999:
                s.economy.buildings[idx].level += 1
                s.log.add(f"{s.clock.year}: {BUILDINGS[idx].name} construction complete.")
                self.queue.pop(i)
            else:
                self.queue[i][1] = prog
                i += 1
        return spent

    # ---- player actions: each returns (ok, message) ---------------------------------
    def set_tax(self, kind, value):
        value = clamp(value, 0, 0.5 if kind == "poll" else 0.6)
        setattr(self, "r_" + kind, value)
        return True, f"{kind.capitalize()} tax set."

    def set_spend(self, kind, value):
        self.spend[kind] = clamp(value, 0, 1)
        return True, "Funding updated."

    def set_tariff(self, good, imp=None, exp=None):
        m, cap = self.sim.market, self.tariff_cap
        if imp is not None:
            m.imp_tariff[good] = clamp(imp, 0, cap)
        if exp is not None:
            m.exp_tariff[good] = clamp(exp, 0, cap)
        return True, f"Tariffs on {self.sim.good_name(good)} updated (cap {cap:.0%})."

    def toggle_subsidy(self, idx):
        if idx >= NPROD:
            return False, "Only productive buildings can be subsidized."
        b = self.sim.economy.buildings[idx]
        b.subsidy = not b.subsidy
        return True, f"{b.d.name} subsidy {'ON' if b.subsidy else 'OFF'}."

    def build(self, idx):
        ec = self.sim.economy
        b = ec.buildings[idx]
        if len(self.queue) >= MAX_QUEUE:
            return False, "Construction queue is full."
        if ec.status(b) != OPEN:
            return False, "Locked: no deposit yet, or you lack the ports. See the Resources tab."
        queued = sum(1 for q in self.queue if q[0] == idx)
        if b.d.resource and b.level + queued + 1 > b.limit:
            return False, "No more land or resources for that building."
        self.queue.append([idx, 0.0])
        return True, f"Queued: {b.d.name} (12 months)."

    def cancel(self, i):
        if 0 <= i < len(self.queue):
            idx = self.queue.pop(i)[0]
            return True, f"Cancelled {BUILDINGS[idx].name}."
        return False, "Nothing to cancel."

    def set_law(self, law, option):
        s = self.sim
        if option == self.laws[law]:
            return False, "Already in force."
        if s.clock.year < LAW_OPTIONS[law][option][2]:
            return False, f"Not available until {LAW_OPTIONS[law][option][2]}."
        if self.law_cooldown > 0:
            return False, f"Too soon after the last reform ({self.law_cooldown} months)."
        self.laws[law] = option
        self.law_cooldown = 60
        s.society.stability = max(0.0, s.society.stability - 6)
        if law == 1:
            cap = LAW_TARIFF_MAX[option]
            m = s.market
            m.imp_tariff = [min(t, cap) for t in m.imp_tariff]
            m.exp_tariff = [min(t, cap) for t in m.exp_tariff]
        s.log.add(f"{s.clock.year}: Law enacted: {LAW_TITLES[law]} -> {LAW_OPTIONS[law][option][0]}.")
        return True, "Law enacted."

    def borrow(self, amount):
        if amount <= 0:
            return False, "Enter a positive amount."
        if self.debt + amount > self.debt_cap():
            return False, "Creditors refuse: over your credit limit."
        self.debt += amount
        self.treasury += amount
        return True, "Loan granted."

    def repay(self, amount):
        amount = min(amount, self.debt, max(self.treasury, 0.0))
        if amount <= 0:
            return False, "Nothing to repay."
        self.debt -= amount
        self.treasury -= amount
        return True, "Debt repaid."

    def debase(self, pct):
        s = self.sim
        if not 0 < pct <= 0.5:
            return False, "Debase between 1% and 50%."
        mon = s.money
        self.treasury += pct * mon.supply * 0.5 * mon.price_level * 0.2
        mon.supply *= 1 + pct
        self.trust = max(5.0, self.trust - pct * 80)
        s.society.stability = max(0.0, s.society.stability - pct * 40)
        s.log.add(f"{s.clock.year}: Coinage debased by {int(pct * 100)}%.")
        return True, "The mint gets to work."

    def recruit_cost(self):
        return 18 * 0.02 * self.sim.society.pop * self.sim.money.price_level

    def recruit_artisans(self):
        s, soc = self.sim, self.sim.society
        if self.tech_cooldown > 0:
            return False, "You did this recently."
        if soc.frontier < soc.tech * 1.05:
            return False, "You are already at the technological frontier."
        cost = self.recruit_cost()
        if self.treasury < cost:
            return False, "Not enough money."
        self.treasury -= cost
        soc.tech += 0.25 * (soc.frontier - soc.tech)
        self.tech_cooldown = 36
        s.log.add(f"{s.clock.year}: Foreign artisans and engineers recruited.")
        return True, "Artisans recruited."
