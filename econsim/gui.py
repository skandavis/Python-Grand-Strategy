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
"""Tkinter front end. One small class per tab; the App class owns the simulation and the live tick loop.

The GUI only reads from Simulation (snapshot / *_rows) and calls its action methods (sim.gov.*),
so every rule of the game stays in the core modules.
"""
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .data import COUNTRIES, EXTRA_LAWS, GOODS, LAWS, MULT, NPROD
from .export import write_csv
from .economy import LOCKED_ERA, LOCKED_PORTS, NO_DEPOSIT, OPEN
from .government import ADMIN, EDUCATION, MILITARY, RELIEF
from .help_text import HELP_SECTIONS
from .simulation import Simulation

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
SPEEDS = (("1 month/sec", 1), ("3 months/sec", 3), ("1 year/sec", 12), ("3 years/sec", 36), ("10 years/sec", 120))
GREEN, GREY, RED, AMBER = "#1b7f3b", "#8a8a8a", "#b3261e", "#9a6700"


def money(x):
    a = abs(x)
    for lim, suf in ((1e9, "B"), (1e6, "M"), (1e3, "k")):
        if a >= lim:
            return f"{x / lim:.2f}{suf}"
    return f"{x:.0f}"


# ---- reusable widgets --------------------------------------------------------------------
class LineChart(tk.Canvas):
    """Minimal line chart for yearly history."""

    def __init__(self, parent, title, fmt="{:,.0f}", fixed=None):
        super().__init__(parent, height=150, bg="white", highlightthickness=1, highlightbackground="#bbb")
        self.title, self.fmt, self.fixed, self.xs, self.ys = title, fmt, fixed, [], []
        self.bind("<Configure>", lambda e: self.redraw())

    def set_data(self, xs, ys):
        self.xs, self.ys = xs, ys
        self.redraw()

    def redraw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        self.create_text(8, 8, text=self.title, anchor="nw", font=("TkDefaultFont", 9, "bold"))
        if len(self.ys) < 2 or w < 80:
            return
        l, r, t, b = 58, 10, 34, 18
        lo, hi = self.fixed or (min(self.ys), max(self.ys))
        if hi - lo < 1e-9:
            hi = lo + 1
        x0, x1 = self.xs[0], self.xs[-1]
        sx = (w - l - r) / max(1, x1 - x0)
        sy = (h - t - b) / (hi - lo)
        pts = []
        for x, y in zip(self.xs, self.ys):
            pts += [l + (x - x0) * sx, h - b - (y - lo) * sy]
        self.create_line(l, t, l, h - b, fill="#999")
        self.create_line(l, h - b, w - r, h - b, fill="#999")
        self.create_line(*pts, fill="#2457c5", width=2)
        self.create_text(l - 4, t, text=self.fmt.format(hi), anchor="e", font=("TkDefaultFont", 8))
        self.create_text(l - 4, h - b, text=self.fmt.format(lo), anchor="e", font=("TkDefaultFont", 8))
        self.create_text(l, h - 2, text=str(x0), anchor="sw", font=("TkDefaultFont", 8))
        self.create_text(w - r, h - 2, text=str(x1), anchor="se", font=("TkDefaultFont", 8))


class DataTable(ttk.Frame):
    """A Treeview with a scrollbar that updates rows in place (keeps selection, no flicker)."""

    def __init__(self, parent, columns, height=12):
        super().__init__(parent)
        self.tree = ttk.Treeview(self, columns=[c[0] for c in columns], show="headings", height=height, selectmode="browse")
        for key, title, width, anchor in columns:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, anchor=anchor, stretch=(anchor == "w"))
        sb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for name, color in (("open", GREEN), ("locked", GREY), ("warn", RED), ("busy", AMBER)):
            self.tree.tag_configure(name, foreground=color)

    def set_row(self, iid, values, tag=""):
        tags = (tag,) if tag else ()
        if self.tree.exists(iid):
            self.tree.item(iid, values=values, tags=tags)
        else:
            self.tree.insert("", "end", iid=iid, values=values, tags=tags)

    def selected(self):
        sel = self.tree.selection()
        return sel[0] if sel else None

    def clear(self):
        self.tree.delete(*self.tree.get_children())


class Tab(ttk.Frame):
    """Base class for notebook tabs. `load` runs when a game starts, `refresh` while it is visible."""
    title = "Tab"

    def __init__(self, notebook, app):
        super().__init__(notebook, padding=8)
        self.app = app
        self.build()

    @property
    def sim(self):
        return self.app.sim

    def build(self):
        pass

    def load(self):
        pass

    def refresh(self):
        pass


# ---- tabs ---------------------------------------------------------------------------------------
class OverviewTab(Tab):
    title = "Overview"
    GROUPS = (
        ("Economy", (("pop", "Population", lambda v: f"{v:,.0f}k"), ("gdp_pc", "GDP per capita (index)", lambda v: f"{v:.0f}"),
                     ("gdp", "Real GDP / year", money), ("wage", "Wage", lambda v: f"{v:.2f}"),
                     ("unemployment", "Unemployment", lambda v: f"{v:.1%}"), ("food", "Food supply", lambda v: f"{v:.0%}"),
                     ("industry", "Industry workforce", lambda v: f"{v:.1%}"))),
        ("State", (("treasury", "Treasury", money), ("revenue", "Income / month", money), ("expenses", "Spending / month", money),
                   ("tariffs", "Tariffs / month", money), ("debt", "Debt", money), ("interest", "Interest rate", lambda v: f"{v:.1%}"),
                   ("credit", "Credit rating", lambda v: f"{v:.0f}"))),
        ("Society", (("literacy", "Literacy", lambda v: f"{v:.1%}"), ("tech", "Technology", lambda v: f"{v:.2f}"),
                     ("frontier", "World frontier", lambda v: f"{v:.2f}"), ("inflation", "Inflation / year", lambda v: f"{v:+.1%}"),
                     ("price_level", "Price level", lambda v: f"{v:.2f}"), ("trade_balance", "Trade balance / month", money),
                     ("harvest", "Last harvest", lambda v: f"{v:.0%}"))),
    )

    def build(self):
        left = ttk.Frame(self)
        left.pack(side="left", fill="y", padx=(0, 10))
        self.vars = {}
        self.fmts = {}
        stab = ttk.LabelFrame(left, text="Stability and politics", padding=3)
        stab.pack(fill="x", pady=(0, 3))
        top = ttk.Frame(stab)
        top.pack(fill="x")
        self.stab_bar = ttk.Progressbar(top, maximum=100, length=230)
        self.stab_bar.pack(side="left")
        self.stab_lbl = ttk.Label(top, width=5, anchor="e")
        self.stab_lbl.pack(side="left", padx=4)
        for key, label, fmt in (("loyalists", "Loyalists", lambda v: f"{v:.1%}"), ("radicals", "Radicals", lambda v: f"{v:.1%}"),
                                ("support", "Influence-weighted support", lambda v: f"{v:+.0%}")):
            row = ttk.Frame(stab)
            row.pack(fill="x")
            ttk.Label(row, text=label).pack(side="left")
            v = tk.StringVar()
            ttk.Label(row, textvariable=v, width=8, anchor="e").pack(side="right")
            self.vars[key], self.fmts[key] = v, fmt
        for name, rows in self.GROUPS:
            box = ttk.LabelFrame(left, text=name, padding=3)
            box.pack(fill="x", pady=(0, 3))
            for r, (key, label, fmt) in enumerate(rows):
                ttk.Label(box, text=label).grid(row=r, column=0, sticky="w")
                v = tk.StringVar()
                ttk.Label(box, textvariable=v, width=12, anchor="e").grid(row=r, column=1, sticky="e", padx=(20, 0))
                self.vars[key], self.fmts[key] = v, fmt
        right = ttk.Frame(self)
        right.pack(side="left", fill="both", expand=True)
        self.charts = [LineChart(right, "Population (thousands)"), LineChart(right, "GDP per capita (index)"),
                       LineChart(right, "Stability", "{:.0f}", fixed=(0, 100)), LineChart(right, "Treasury (nominal)", "{:,.0f}")]
        for i, c in enumerate(self.charts):
            c.grid(row=i // 2, column=i % 2, sticky="nsew", padx=4, pady=4)
        for i in range(2):
            right.columnconfigure(i, weight=1)
            right.rowconfigure(i, weight=1)
        self._hist_len = -1

    def load(self):
        self._hist_len = -1

    def refresh(self):
        s = self.sim.snapshot()
        for k, v in self.vars.items():
            v.set(self.fmts[k](s[k]))
        self.stab_bar["value"] = s["stability"]
        self.stab_lbl.config(text=f"{s['stability']:.0f}")
        h = self.sim.history
        if len(h) != self._hist_len:
            self._hist_len = len(h)
            xs = [r[0] for r in h]
            for chart, col in zip(self.charts, (1, 2, 3, 4)):
                chart.set_data(xs, [r[col] for r in h])


class MarketTab(Tab):
    title = "Markets"

    def build(self):
        cols = (("good", "Good", 100, "w"), ("price", "Price", 70, "e"), ("world", "World", 70, "e"), ("supply", "Supply", 80, "e"),
                ("demand", "Demand", 80, "e"), ("imp", "Imports", 80, "e"), ("exp", "Exports", 80, "e"),
                ("ti", "Import duty", 80, "e"), ("te", "Export duty", 80, "e"), ("note", "", 60, "w"))
        self.table = DataTable(self, cols, height=14)
        self.table.pack(fill="both", expand=True)
        ttk.Label(self, text="Price is the domestic price; World is what foreign merchants would charge. "
                             "Trade flows whenever the gap exceeds transport costs and duties, up to your port capacity.",
                  wraplength=900, foreground=GREY).pack(anchor="w", pady=(6, 0))

    def refresh(self):
        for r in self.sim.goods_rows():
            if not r["active"]:
                vals = (r["name"], "-", "-", "-", "-", "-", "-", f"{r['imp_tariff']:.0%}", f"{r['exp_tariff']:.0%}", "")
                self.table.set_row(str(r["idx"]), vals, "locked")
                continue
            vals = (r["name"], f"{r['price']:.2f}", f"{r['world']:.2f}", f"{r['supply']:.0f}", f"{r['demand']:.0f}",
                    f"{r['imports']:.0f}", f"{r['exports']:.0f}", f"{r['imp_tariff']:.0%}", f"{r['exp_tariff']:.0%}", r["flag"])
            self.table.set_row(str(r["idx"]), vals, "warn" if r["flag"] == "SHORT" else "")


def status_text(sim, r):
    if r["status"] == OPEN:
        return "Open"
    if r["status"] == LOCKED_ERA:
        return f"Opens {r['unlock_year']}"
    if r["status"] == LOCKED_PORTS:
        return f"Needs {r['ports_req']} ports (have {sim.economy.ports:.1f})"
    return "No deposit"


class BuildingsTab(Tab):
    title = "Buildings"

    def build(self):
        cols = (("name", "Building", 150, "w"), ("level", "Levels", 60, "e"), ("limit", "Limit", 55, "e"), ("workers", "Workers", 70, "e"),
                ("output", "Output", 70, "e"), ("profit", "Profit/lvl", 75, "e"), ("marg", "New lvl", 65, "e"), ("cost", "Cost", 60, "e"),
                ("queued", "Queued", 62, "e"), ("sub", "Subsidy", 66, "center"), ("status", "Status", 170, "w"))
        self.table = DataTable(self, cols, height=14)
        self.table.pack(fill="both", expand=True)
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=6)
        ttk.Button(bar, text="Queue one level", command=self.build_one).pack(side="left")
        ttk.Button(bar, text="Toggle subsidy (30% of wages)", command=self.subsidy).pack(side="left", padx=6)
        self.q = tk.StringVar()
        ttk.Label(bar, textvariable=self.q, foreground=GREY).pack(side="left", padx=12)
        qf = ttk.LabelFrame(self, text="Construction queue (12 months each, paid monthly)", padding=4)
        qf.pack(fill="x")
        self.qlist = tk.Listbox(qf, height=4)
        self.qlist.pack(side="left", fill="x", expand=True)
        ttk.Button(qf, text="Cancel selected", command=self.cancel).pack(side="left", padx=6)
        ttk.Label(self, wraplength=900, foreground=GREY, text=(
            "'New lvl' = profit one more level would earn; private investors build where it is high. Ports raise trade capacity and "
            "unlock overseas resources, Roads cut transport costs, Universities speed up technology and literacy.")).pack(anchor="w", pady=(6, 0))

    def load(self):
        self.table.clear()

    def _sel(self):
        s = self.table.selected()
        if s is None:
            self.app.notify("Select a building first.", False)
        return None if s is None else int(s)

    def build_one(self):
        i = self._sel()
        if i is not None:
            self.app.act(self.sim.gov.build(i))

    def subsidy(self):
        i = self._sel()
        if i is not None:
            self.app.act(self.sim.gov.toggle_subsidy(i))

    def cancel(self):
        sel = self.qlist.curselection()
        if sel:
            self.app.act(self.sim.gov.cancel(sel[0]))

    def refresh(self):
        for r in self.sim.building_rows():
            if r["status"] == NO_DEPOSIT:
                continue
            infra = r["idx"] >= NPROD
            vals = (r["name"], f"{r['level']:.1f}", "-" if r["limit"] is None else f"{r['limit']:.0f}",
                    "-" if infra else f"{r['workers']:.0f}k", "-" if infra else f"{r['output']:.0f}",
                    "-" if infra else f"{r['profit']:.1f}", "-" if infra or r["status"] != OPEN else f"{r['marginal']:.1f}", f"{r['cost']:.0f}",
                    r["queued"] or "", "yes" if r["subsidy"] else "", "Infrastructure" if infra and r["status"] == OPEN else status_text(self.sim, r))
            self.table.set_row(str(r["idx"]), vals, "" if r["status"] == OPEN else "locked")
        rows = self.sim.queue_rows()
        self.qlist.delete(0, "end")
        for name, prog in rows:
            self.qlist.insert("end", f"{name}  ({prog:.1f}/12 months)")
        self.q.set(f"Queue {len(rows)}/16   Treasury {money(self.sim.gov.treasury)}")


class ResourcesTab(Tab):
    title = "Resources"

    def build(self):
        cols = (("name", "Building", 150, "w"), ("note", "Deposit", 230, "w"), ("level", "Levels", 60, "e"), ("limit", "Limit", 55, "e"),
                ("status", "Status", 190, "w"), ("price", "Price", 65, "e"), ("output", "Output", 70, "e"))
        self.table = DataTable(self, cols, height=12)
        self.table.pack(fill="both", expand=True)
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=6)
        ttk.Button(bar, text="Queue one level on selected deposit", command=self.build_one).pack(side="left")
        self.ports = tk.StringVar()
        ttk.Label(bar, textvariable=self.ports, foreground=GREY).pack(side="left", padx=12)
        ttk.Label(self, wraplength=900, foreground=GREY, text=(
            "Deposits open in a given year. Overseas ones also need a minimum number of Port levels: build ports first. "
            "Silver adds to your money supply (watch inflation), sugar and coal demand ramp in over several decades.")).pack(anchor="w")

    def load(self):
        self.table.clear()

    def build_one(self):
        s = self.table.selected()
        if s is None:
            self.app.notify("Select a deposit first.", False)
        else:
            self.app.act(self.sim.gov.build(int(s)))

    def refresh(self):
        for r in self.sim.building_rows():
            if not r["resource"] or r["status"] == NO_DEPOSIT:
                continue
            vals = (r["name"], r["note"] or "Home farmland, pasture, forest, ore", f"{r['level']:.1f}", f"{r['limit']:.0f}",
                    status_text(self.sim, r), f"{r['price']:.2f}" if r["status"] == OPEN else "-", f"{r['output']:.0f}")
            self.table.set_row(str(r["idx"]), vals, "open" if r["status"] == OPEN else "locked")
        self.ports.set(f"You have {self.sim.economy.ports:.1f} port levels.")


class BudgetTab(Tab):
    title = "Budget"

    def build(self):
        self.rows = []
        tax = ttk.LabelFrame(self, text="Taxes", padding=8)
        tax.pack(fill="x")
        spend = ttk.LabelFrame(self, text="Spending (funding level)", padding=8)
        spend.pack(fill="x", pady=8)
        defs = (
            (tax, "Land tax (% of primary output)", 60, lambda v: self.sim.gov.set_tax("land", v / 100), lambda g: g.r_land * 100),
            (tax, "Poll tax (per 1000 people per month x100)", 50, lambda v: self.sim.gov.set_tax("poll", v / 100), lambda g: g.r_poll * 100),
            (tax, "Consumption tax (%)", 60, lambda v: self.sim.gov.set_tax("cons", v / 100), lambda g: g.r_cons * 100),
            (spend, "Administration: tax collection and build speed", 100, lambda v: self.sim.gov.set_spend(ADMIN, v / 100), lambda g: g.spend[ADMIN] * 100),
            (spend, "Military: order; costly during war", 100, lambda v: self.sim.gov.set_spend(MILITARY, v / 100), lambda g: g.spend[MILITARY] * 100),
            (spend, "Education: literacy and technology", 100, lambda v: self.sim.gov.set_spend(EDUCATION, v / 100), lambda g: g.spend[EDUCATION] * 100),
            (spend, "Poor relief: fewer famine deaths and less unrest", 100, lambda v: self.sim.gov.set_spend(RELIEF, v / 100), lambda g: g.spend[RELIEF] * 100),
        )
        for parent, label, maxv, setter, getter in defs:
            row = ttk.Frame(parent)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label, width=48).pack(side="left")
            val = tk.StringVar()
            scale = ttk.Scale(row, from_=0, to=maxv, length=300, command=lambda x, s=setter, v=val: self._moved(x, s, v))
            scale.pack(side="left")
            ttk.Label(row, textvariable=val, width=8).pack(side="left", padx=6)
            self.rows.append((scale, val, getter))
        self.info = tk.StringVar()
        ttk.Label(self, textvariable=self.info, font=("TkDefaultFont", 10, "bold")).pack(anchor="w", pady=4)

    def _moved(self, x, setter, var):
        v = round(float(x))
        var.set(f"{v}%")
        if self.app.sim:
            setter(v)

    def load(self):
        g = self.sim.gov
        for scale, val, getter in self.rows:
            scale.set(getter(g))
            val.set(f"{round(getter(g))}%")

    def refresh(self):
        s = self.sim.snapshot()
        self.info.set(f"Treasury {money(s['treasury'])}   Income {money(s['revenue'])}/mo   Spending {money(s['expenses'])}/mo   "
                      f"Net {money(s['revenue'] - s['expenses'])}/mo")


class TradeTab(Tab):
    title = "Trade"

    def build(self):
        cols = (("good", "Good", 110, "w"), ("price", "Price", 70, "e"), ("world", "World", 70, "e"), ("imp", "Imports", 80, "e"),
                ("exp", "Exports", 80, "e"), ("ti", "Import duty", 90, "e"), ("te", "Export duty", 90, "e"))
        self.table = DataTable(self, cols, height=13)
        self.table.pack(fill="both", expand=True)
        self.table.tree.bind("<<TreeviewSelect>>", lambda e: self._load_sel())
        box = ttk.LabelFrame(self, text="Set tariffs for the selected good", padding=8)
        box.pack(fill="x", pady=8)
        self.cap = tk.StringVar()
        ttk.Label(box, textvariable=self.cap, foreground=GREY).grid(row=0, column=0, columnspan=4, sticky="w")
        self.imp, self.exp = tk.IntVar(), tk.IntVar()
        self.scales = []
        for r, (lbl, var) in enumerate((("Import duty %", self.imp), ("Export duty %", self.exp)), start=1):
            ttk.Label(box, text=lbl, width=14).grid(row=r, column=0, sticky="w")
            sc = ttk.Scale(box, from_=0, to=80, length=280, command=lambda x, v=var: v.set(round(float(x))))
            sc.grid(row=r, column=1)
            ttk.Label(box, textvariable=var, width=5).grid(row=r, column=2)
            self.scales.append(sc)
        ttk.Button(box, text="Apply to selected", command=self.apply).grid(row=1, column=3, padx=8)
        ttk.Button(box, text="Apply import duty to all", command=self.apply_all).grid(row=2, column=3, padx=8)

    def _load_sel(self):
        s = self.table.selected()
        if s is not None:
            row = self.sim.goods_rows()[int(s)]
            self.scales[0].set(row["imp_tariff"] * 100)
            self.scales[1].set(row["exp_tariff"] * 100)

    def apply(self):
        s = self.table.selected()
        if s is None:
            self.app.notify("Select a good first.", False)
        else:
            self.app.act(self.sim.gov.set_tariff(int(s), self.imp.get() / 100, self.exp.get() / 100))

    def apply_all(self):
        for g in range(len(GOODS)):
            self.sim.gov.set_tariff(g, imp=self.imp.get() / 100)
        self.app.notify(f"Import duty applied to all goods (cap {self.sim.gov.tariff_cap:.0%}).")

    def refresh(self):
        self.cap.set(f"Your trade law caps tariffs at {self.sim.gov.tariff_cap:.0%}. Port capacity limits total trade.")
        for r in self.sim.goods_rows():
            vals = (r["name"], f"{r['price']:.2f}", f"{r['world']:.2f}", f"{r['imports']:.0f}", f"{r['exports']:.0f}",
                    f"{r['imp_tariff']:.0%}", f"{r['exp_tariff']:.0%}")
            self.table.set_row(str(r["idx"]), vals, "" if r["active"] else "locked")


class BarPairs(tk.Canvas):
    """Popularity (blue) versus political power (red) for each group."""

    def __init__(self, parent):
        super().__init__(parent, height=250, bg="white", highlightthickness=1, highlightbackground="#bbb")
        self.rows = []
        self.bind("<Configure>", lambda e: self.redraw())

    def set_data(self, rows):
        sig = tuple((round(r["pop"], 3), round(r["power"], 3)) for r in rows)
        if sig == getattr(self, "_sig", None):
            self.rows = rows
            return
        self._sig, self.rows = sig, rows
        self.redraw()

    def redraw(self):
        self.delete("all")
        w = self.winfo_width()
        if w < 200 or not self.rows:
            return
        top, left, right = 26, 160, 70
        self.create_rectangle(left, 6, left + 10, 16, fill="#2457c5", outline="")
        self.create_text(left + 16, 11, text="Popularity (share of people)", anchor="w", font=("TkDefaultFont", 9))
        self.create_rectangle(left + 220, 6, left + 230, 16, fill="#c5412b", outline="")
        self.create_text(left + 236, 11, text="Political power (share of influence)", anchor="w", font=("TkDefaultFont", 9))
        mx = max(max(r["pop"], r["power"]) for r in self.rows) or 1.0
        scale = (w - left - right) / mx
        rh = (self.winfo_height() - top - 4) / len(self.rows)
        for i, r in enumerate(self.rows):
            y = top + i * rh
            self.create_text(8, y + rh / 2, text=r["name"], anchor="w", font=("TkDefaultFont", 10, "bold"))
            for k, (v, col) in enumerate(((r["pop"], "#2457c5"), (r["power"], "#c5412b"))):
                y0 = y + 3 + k * (rh - 6) / 2
                self.create_rectangle(left, y0, left + max(1, v * scale), y0 + (rh - 6) / 2 - 1, fill=col, outline="")
                self.create_text(left + v * scale + 4, y0 + (rh - 6) / 4, text=f"{v:.0%}", anchor="w", font=("TkDefaultFont", 8))


class GroupsTab(Tab):
    title = "Interest Groups"

    def build(self):
        self.bars = BarPairs(self)
        self.bars.pack(fill="x")
        cols = (("name", "Group", 150, "w"), ("pop", "Popularity", 80, "e"), ("pop0", "At start", 70, "e"), ("power", "Power", 65, "e"),
                ("clout", "Clout", 55, "e"), ("sat", "Satisfied", 75, "e"), ("loy", "Loyalists", 70, "e"), ("rad", "Radicals", 70, "e"),
                ("mods", "Laws shaping its power", 460, "w"))
        self.table = DataTable(self, cols, height=8)
        self.table.pack(fill="both", expand=True, pady=(8, 0))
        self.table.tree.bind("<<TreeviewSelect>>", lambda e: self.refresh())
        self.detail = tk.StringVar()
        ttk.Label(self, textvariable=self.detail, wraplength=1050, justify="left").pack(anchor="w", pady=6)
        ttk.Label(self, wraplength=1050, foreground=GREY, text=(
            "Every profession backs a mix of groups, which sets each group's popularity at the start; support then drifts (unhappy people "
            "toward groups unhappy with the laws, happy people toward satisfied ones). Power is clout x the laws' multipliers x popularity trend. "
            "A bill's chance depends on the power-weighted wishes of the groups, so the laws you pass can cap the groups that block you.")).pack(anchor="w")

    def refresh(self):
        rows = self.sim.group_rows()
        self.bars.set_data(rows)
        for r in rows:
            vals = (r["name"], f"{r['pop']:.1%}", f"{r['pop0']:.1%}", f"{r['power']:.1%}", f"{r['clout']:.0f}", f"{r['sat']:+.2f}",
                    f"{r['loyal']:.0%}", f"{r['radical']:.0%}", ", ".join(r["mods"]) or "-")
            self.table.set_row(str(r["idx"]), vals, "warn" if r["radical"] > 0.4 else ("open" if r["sat"] > 0.5 else ""))
        sel = self.table.selected()
        if sel is None:
            self.detail.set("Select a group for its members and agenda.")
            return
        r = rows[int(sel)]
        self.detail.set(f"{r['name']}: {r['desc']}\nMembers: " + ", ".join(f"{n} {p:.0%}" for n, p in r["members"][:4]) +
                        "\nWants now: " + (", ".join(r["wants"]) or "nothing; it is content") +
                        "   |   Resents: " + (", ".join(r["resents"]) or "nothing in force"))


class PopulationTab(Tab):
    title = "Population"

    def build(self):
        cc = (("cls", "Class", 110, "w"), ("share", "Share", 80, "e"), ("sol", "Avg SOL", 80, "e"), ("rad", "Radicals", 80, "e"),
              ("loy", "Loyalists", 80, "e"))
        self.classes = DataTable(self, cc, height=3)
        self.classes.pack(anchor="w")
        cols = (("cls", "Class", 62, "w"), ("name", "Profession", 100, "w"), ("pop", "People", 75, "e"), ("share", "Share", 55, "e"),
                ("inc", "Income", 60, "e"), ("sol", "SOL", 50, "e"), ("exp", "Expected", 65, "e"), ("below", "Below exp.", 75, "e"),
                ("rad", "Radicals", 65, "e"), ("loy", "Loyalists", 65, "e"), ("backs", "Backs (interest group)", 170, "w"))
        self.table = DataTable(self, cols, height=9)
        self.table.pack(fill="both", expand=True, pady=(8, 0))
        self.table.tree.bind("<<TreeviewSelect>>", lambda e: self.refresh())
        self.detail = tk.StringVar()
        ttk.Label(self, textvariable=self.detail, wraplength=1000, justify="left").pack(anchor="w", pady=6)
        ttk.Label(self, wraplength=1000, foreground=GREY, text=(
            "Each profession earns differently (wages, rents, profits, tithes, public pay), buys its own basket of goods, and has a standard "
            "of living (SOL) it expects, which rises with technology and literacy. Inside every profession some people do better and some "
            "worse; the share living below expectations turns radical, the rest drift toward loyalty. Income is relative to the start (1.00).")).pack(anchor="w")

    def refresh(self):
        rows = self.sim.strata_rows()
        for c in self.sim.population.class_summary():
            self.classes.set_row(c["name"], (c["name"], f"{c['share']:.1%}", f"{c['sol'] * 10:.1f}", f"{c['radical']:.0%}", f"{c['loyal']:.0%}"),
                                 "warn" if c["radical"] > 0.4 else "")
        for r in rows:
            vals = (r["cls"], r["name"], f"{r['pop']:,.0f}k", f"{r['share']:.1%}", f"{r['income']:.2f}", f"{r['sol']:.1f}",
                    f"{r['expected']:.1f}", f"{r['below']:.0%}", f"{r['radical']:.0%}", f"{r['loyal']:.0%}", r["backs"])
            self.table.set_row(str(r["idx"]), vals, "warn" if r["radical"] > 0.4 else ("open" if r["loyal"] > 0.6 else ""))
        sel = self.table.selected()
        if sel is not None:
            r = rows[int(sel)]
            buys = sorted(((MULT[r["idx"]][g], GOODS[g].name) for g in range(len(GOODS)) if MULT[r["idx"]][g] > 0 and self.sim.dramp[g] > 0), reverse=True)[:5]
            self.detail.set(f"{r['name']}: {r['desc']}  Buys most: " + ", ".join(f"{n} x{m:.1f}" for m, n in buys) +
                            f".  {r['below']:.0%} live below expectations.")
        else:
            self.detail.set("Select a profession for details.")


class LawsTab(Tab):
    title = "Laws"

    def build(self):
        self.bill = tk.StringVar()
        ttk.Label(self, textvariable=self.bill, font=("TkDefaultFont", 10, "bold"), foreground=AMBER).pack(anchor="w")
        cols = (("status", "Status", 165, "w"), ("chance", "Chance/yr", 70, "e"), ("for", "Backed by", 175, "w"),
                ("against", "Opposed by", 175, "w"), ("power", "Power shifts if passed", 330, "w"))
        box = ttk.Frame(self)
        box.pack(side="top", fill="both", expand=True)
        self.tree = ttk.Treeview(box, columns=[c[0] for c in cols], show="tree headings", height=16, selectmode="browse")
        self.tree.heading("#0", text="Law / option")
        self.tree.column("#0", width=185)
        for k, t, w, a in cols:
            self.tree.heading(k, text=t)
            self.tree.column(k, width=w, anchor=a)
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for name, color in (("current", GREEN), ("locked", GREY), ("pending", AMBER)):
            self.tree.tag_configure(name, foreground=color)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.refresh())
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=6)
        ttk.Button(bar, text="Propose bill for selected option", command=self.propose).pack(side="left")
        ttk.Button(bar, text="Withdraw pending bill", command=lambda: self.app.act(self.sim.politics.withdraw())).pack(side="left", padx=6)
        self.detail = tk.StringVar()
        ttk.Label(self, textvariable=self.detail, wraplength=1000, justify="left").pack(anchor="w")
        ttk.Label(self, wraplength=1000, foreground=GREY, text=(
            "Laws are not decreed: a bill is debated for 12 months and each month it has a chance to pass. The chance rises with the share of "
            "loyalists over radicals among the powerful interest groups, and with how much those groups want the change. Winners cheer, losers seethe, and some laws curb a group's power.")).pack(anchor="w")

    def load(self):
        self.tree.delete(*self.tree.get_children())
        for li, law in enumerate(LAWS):
            self.tree.insert("", "end", iid=f"l{li}", text=law.title, open=True)
            for oi, o in enumerate(law.options):
                self.tree.insert(f"l{li}", "end", iid=f"o{li}_{oi}", text=o.name)

    def _selected(self):
        sel = self.tree.selection()
        if sel and sel[0].startswith("o"):
            li, oi = sel[0][1:].split("_")
            return int(li), int(oi)
        return None

    def propose(self):
        s = self._selected()
        if s is None:
            self.app.notify("Select a law option first.", False)
        else:
            self.app.act(self.sim.politics.propose(*s))

    def refresh(self):
        rows = self.sim.law_rows()
        info = self.sim.bill_info()
        for r in rows:
            iid = f"o{r['law']}_{r['option']}"
            pending = info and info["law"] == r["title"] and info["option"] == r["name"]
            chance = "" if r["chance"] is None else f"{r['chance']:.0%}"
            tag = "current" if r["current"] else ("pending" if pending else ("" if r["status"] == "Can propose" else "locked"))
            self.tree.item(iid, values=("IN FORCE" if r["current"] else ("DEBATED NOW" if pending else r["status"]), chance,
                                        ", ".join(r["for"]), ", ".join(r["against"]), r["power"]), tags=(tag,))
        for li in range(len(LAWS)):
            self.tree.item(f"l{li}", values=(f"Current: {self.sim.laws.option(li).name}", "", "", "", ""))
        self.bill.set(f"Pending bill: {info['law']} -> {info['option']}   {info['months_left']} months left, {info['chance']:.0%} chance per month"
                      if info else "No bill pending.")
        sel = self._selected()
        if sel:
            r = next(x for x in rows if (x["law"], x["option"]) == sel)
            req = ", ".join(x for x in ((f"year {r['year']}" if r["year"] else ""), (f"literacy {r['lit']:.0%}" if r["lit"] else "")) if x) or "none"
            self.detail.set(f"{r['name']}: {r['desc']}.  Requires: {req}." + (
                f"  Odds: {r['monthly']:.0%} per month, {r['chance']:.0%} within a year." if r["chance"] is not None else "") +
                (f"\nIf passed: {r['power']}." if r["power"] else ""))


class FinanceTab(Tab):
    title = "Finance"

    def build(self):
        self.info = tk.StringVar()
        ttk.Label(self, textvariable=self.info, font=("TkDefaultFont", 10, "bold"), justify="left").pack(anchor="w")
        loan = ttk.LabelFrame(self, text="Loans", padding=8)
        loan.pack(fill="x", pady=8)
        self.amount = tk.StringVar(value="500")
        ttk.Label(loan, text="Amount").pack(side="left")
        ttk.Entry(loan, textvariable=self.amount, width=12).pack(side="left", padx=6)
        ttk.Button(loan, text="Borrow", command=lambda: self._money(self.sim.gov.borrow)).pack(side="left")
        ttk.Button(loan, text="Repay", command=lambda: self._money(self.sim.gov.repay)).pack(side="left", padx=6)
        mint = ttk.LabelFrame(self, text="Coinage", padding=8)
        mint.pack(fill="x", pady=4)
        self.pct = tk.IntVar(value=10)
        ttk.Label(mint, text="Debase by %").pack(side="left")
        ttk.Spinbox(mint, from_=1, to=50, textvariable=self.pct, width=5).pack(side="left", padx=6)
        ttk.Button(mint, text="Debase coinage", command=lambda: self.app.act(self.sim.gov.debase(self.pct.get() / 100))).pack(side="left")
        ttk.Label(mint, text="Quick cash, but inflation, lost credit and unrest.", foreground=GREY).pack(side="left", padx=10)
        tech = ttk.LabelFrame(self, text="Technology", padding=8)
        tech.pack(fill="x", pady=4)
        self.tech_btn = ttk.Button(tech, command=lambda: self.app.act(self.sim.gov.recruit_artisans()))
        self.tech_btn.pack(side="left")
        ttk.Label(tech, text="Closes 25% of the gap to the world technology frontier (36 month cooldown).", foreground=GREY).pack(side="left", padx=10)

    def _money(self, fn):
        try:
            self.app.act(fn(float(self.amount.get())))
        except ValueError:
            self.app.notify("Enter a number.", False)

    def refresh(self):
        s = self.sim.snapshot()
        self.info.set(f"Treasury {money(s['treasury'])}    Debt {money(s['debt'])}    Credit limit {money(s['debt_cap'])}    "
                      f"Interest {s['interest']:.1%}    Credit rating {s['credit']:.0f}")
        self.tech_btn.config(text=f"Recruit foreign artisans (cost {money(self.sim.gov.recruit_cost())})")


class LogTab(Tab):
    title = "Event log"

    def build(self):
        self.text = tk.Text(self, wrap="word", state="disabled", height=20, font=("TkFixedFont", 10))
        sb = ttk.Scrollbar(self, command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        self.text.tag_configure("1", font=("TkFixedFont", 10, "bold"))
        self.text.tag_configure("2", font=("TkFixedFont", 10, "bold"), foreground=RED)
        sb.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True)

    def load(self):
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        self.text.config(state="disabled")

    def append(self, entries):
        if not entries:
            return
        self.text.config(state="normal")
        for msg, level in entries:
            self.text.insert("end", msg + "\n", str(level) if level else ())
        self.text.see("end")
        self.text.config(state="disabled")


class HelpWindow(tk.Toplevel):
    """A scrollable 'How to play' window."""

    def __init__(self, app):
        super().__init__(app)
        self.title("How to play")
        self.geometry("760x640")
        self.transient(app)
        ttk.Button(self, text="Close", command=self.destroy).pack(side="bottom", pady=8)
        frame = ttk.Frame(self, padding=8)
        frame.pack(side="top", fill="both", expand=True)
        text = tk.Text(frame, wrap="word", padx=12, pady=8, font=("TkDefaultFont", 11), spacing3=6, cursor="arrow")
        sb = ttk.Scrollbar(frame, command=text.yview)
        text.configure(yscrollcommand=sb.set)
        text.tag_configure("title", font=("TkDefaultFont", 18, "bold"), spacing3=10)
        text.tag_configure("head", font=("TkDefaultFont", 13, "bold"), foreground="#1f3a8a", spacing1=10, spacing3=4)
        text.insert("end", "Historical Economic Simulator: how to play\n", "title")
        for head, paras in HELP_SECTIONS:
            text.insert("end", head + "\n", "head")
            for p in paras:
                text.insert("end", p + "\n")
        text.config(state="disabled")
        sb.pack(side="right", fill="y")
        text.pack(side="left", fill="both", expand=True)
        self.bind("<Escape>", lambda e: self.destroy())


# ---- application --------------------------------------------------------------------------------------
class App(tk.Tk):
    TABS = (OverviewTab, PopulationTab, GroupsTab, MarketTab, BuildingsTab, ResourcesTab, BudgetTab, TradeTab, LawsTab, FinanceTab, LogTab)

    def __init__(self):
        super().__init__()
        self.title("Historical Economic Simulator 1337-1837")
        self.geometry("1180x840")
        self.minsize(980, 700)
        ttk.Style(self).theme_use("clam")
        self.sim = None
        self.running = False
        self.speed = tk.IntVar(value=3)
        self._acc, self._last, self._drawn = 0.0, time.perf_counter(), 0.0
        self.container = ttk.Frame(self)
        self.container.pack(fill="both", expand=True)
        self.bind("<space>", lambda e: self.toggle() if self.sim and not isinstance(self.focus_get(), (tk.Entry, ttk.Entry, ttk.Spinbox)) else None)
        for i in range(1, 6):
            self.bind(str(i), lambda e, n=i: self._key_speed(n))
        self.bind("<F1>", lambda e: self.show_help())
        self._help = None
        self.show_start()
        self.after(16, self._loop)

    # -- screens
    def _clear(self):
        for w in self.container.winfo_children():
            w.destroy()

    def show_start(self):
        self.running = False
        self.sim = None
        self._clear()
        f = ttk.Frame(self.container, padding=24)
        f.pack(fill="both", expand=True)
        ttk.Label(f, text="Historical Economic Simulator", font=("TkDefaultFont", 20, "bold")).pack(anchor="w")
        ttk.Label(f, text="1337 - 1837. Choose a country and steer its economy through 500 years.", foreground=GREY).pack(anchor="w", pady=(0, 12))
        body = ttk.Frame(f)
        body.pack(fill="both", expand=True)
        self.lb = tk.Listbox(body, width=28, height=10, font=("TkDefaultFont", 12), exportselection=False)
        for c in COUNTRIES:
            self.lb.insert("end", f"{c.name}  ({c.year})")
        self.lb.pack(side="left", fill="y")
        self.lb.selection_set(0)
        info = ttk.Frame(body, padding=(16, 0))
        info.pack(side="left", fill="both", expand=True)
        self.desc = tk.StringVar()
        ttk.Label(info, textvariable=self.desc, wraplength=520, font=("TkDefaultFont", 11), justify="left").pack(anchor="w")
        self.lb.bind("<<ListboxSelect>>", lambda e: self._describe())
        self._describe()
        row = ttk.Frame(info)
        row.pack(anchor="w", pady=20)
        ttk.Label(row, text="Random seed").pack(side="left")
        self.seed = tk.IntVar(value=1)
        ttk.Spinbox(row, from_=0, to=999999, textvariable=self.seed, width=8).pack(side="left", padx=8)
        ttk.Button(row, text="Start game", command=self.start).pack(side="left", padx=12)
        ttk.Button(row, text="How to play", command=self.show_help).pack(side="left")

    def _describe(self):
        sel = self.lb.curselection()
        if sel:
            c = COUNTRIES[sel[0]]
            self.desc.set(f"{c.name}, {c.year}\n\n{c.desc}\n\nPopulation {c.pop:,.0f}k   Treasury {c.treasury:,.0f}   "
                          f"Starting laws: {', '.join(LAWS[i].options[(c.laws + EXTRA_LAWS[c.name])[i]].name for i in range(4))}\n"
                          f"Resources to find: {', '.join(sorted({d.note for d in c.deposits}))}")

    def start(self):
        sel = self.lb.curselection()
        idx = sel[0] if sel else 0
        self.sim = Simulation(idx, int(self.seed.get()))
        self._clear()
        header = ttk.Frame(self.container, padding=(8, 6))
        header.pack(fill="x")
        self.date = tk.StringVar()
        ttk.Label(header, textvariable=self.date, font=("TkDefaultFont", 14, "bold")).pack(side="left")
        self.banner = tk.StringVar()
        ttk.Label(header, textvariable=self.banner, foreground=RED, font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=16)
        ttk.Button(header, text="New game", command=self._confirm_new).pack(side="right")
        ttk.Button(header, text="How to play", command=self.show_help).pack(side="right", padx=4)
        ttk.Button(header, text="Save CSV", command=self.save_csv).pack(side="right", padx=4)
        ctrl = ttk.Frame(header)
        ctrl.pack(side="right", padx=16)
        self.play_btn = ttk.Button(ctrl, text="Play", width=7, command=self.toggle)
        self.play_btn.pack(side="left")
        ttk.Button(ctrl, text="+1 month", command=lambda: self._manual(1)).pack(side="left", padx=4)
        ttk.Label(ctrl, text="  Speed").pack(side="left")
        for i, (name, _) in enumerate(SPEEDS, start=1):
            ttk.Radiobutton(ctrl, text=str(i), value=i, variable=self.speed, command=self._speed_changed).pack(side="left", padx=2)
        self.speed_lbl = tk.StringVar()
        ttk.Label(ctrl, textvariable=self.speed_lbl, width=14).pack(side="left", padx=6)
        self.nb = ttk.Notebook(self.container)
        self.nb.pack(fill="both", expand=True, padx=6)
        self.tabs = [T(self.nb, self) for T in self.TABS]
        for t in self.tabs:
            self.nb.add(t, text=t.title)
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self.refresh())
        self.status = tk.StringVar(value="Game started. Press Play or space to run time.")
        self.status_lbl = ttk.Label(self.container, textvariable=self.status, padding=(8, 4), relief="sunken")
        self.status_lbl.pack(fill="x", side="bottom")
        for t in self.tabs:
            t.load()
        self.log_tab = self.tabs[-1]
        self.log_tab.append(self.sim.log.drain())
        self.running = False
        self._speed_changed()
        self.refresh()

    def show_help(self):
        """Open (or raise) the help window; pause the game while it is open."""
        if self.sim and self.running:
            self.running = False
            self._sync_buttons()
        if self._help is not None and self._help.winfo_exists():
            self._help.lift()
            return
        self._help = HelpWindow(self)

    def save_csv(self):
        """Export every year up to now to a CSV (time is paused while the dialog is open)."""
        if not self.sim:
            return
        was_running, self.running = self.running, False
        self._sync_buttons()
        s = self.sim
        path = filedialog.asksaveasfilename(
            parent=self, title="Save progress as CSV", defaultextension=".csv", filetypes=[("CSV files", "*.csv")],
            initialfile=f"{s.country.name.replace(' ', '_')}_{s.clock.year}.csv")
        if path:
            try:
                n = write_csv(s, path)
                self.notify(f"Saved {n} rows ({s.history[0][0]}-{s.clock.year}) to {path}")
            except OSError as e:
                self.notify(f"Could not save: {e}", False)
        self.running = was_running
        self._sync_buttons()

    def _confirm_new(self):
        if messagebox.askyesno("New game", "Abandon this game and pick another country?"):
            self.show_start()

    # -- time control
    def toggle(self):
        if self.sim and not self.sim.finished:
            self.running = not self.running
            self.banner.set("")
            self._sync_buttons()

    def _key_speed(self, n):
        if self.sim and not isinstance(self.focus_get(), (tk.Entry, ttk.Entry, ttk.Spinbox)):
            self.speed.set(n)
            self._speed_changed()

    def _speed_changed(self):
        self.speed_lbl.set(SPEEDS[self.speed.get() - 1][0])

    def _sync_buttons(self):
        self.play_btn.config(text="Pause" if self.running else "Play")

    def _manual(self, months):
        if self.sim and not self.sim.finished:
            self.running = False
            self._sync_buttons()
            self.sim.advance(months)
            self._after_advance()
            self.refresh()

    def _loop(self):
        now = time.perf_counter()
        dt = min(now - self._last, 0.25)
        self._last = now
        if self.sim and self.running and not self.sim.finished:
            self._acc += dt * SPEEDS[self.speed.get() - 1][1]
            n = int(self._acc)
            self._acc -= n
            if n:
                self.sim.advance(n)
                self._after_advance()
        if self.sim and now - self._drawn > 0.1:
            self._drawn = now
            self.refresh()
        self.after(16, self._loop)

    def _after_advance(self):
        entries = self.sim.log.drain()
        self.log_tab.append(entries)
        for msg, level in entries:
            if level == 2:
                self.running = False
                self.banner.set("Crisis! Time paused.")
                self.notify(msg, False)
                self._sync_buttons()
        if self.sim.finished:
            self.running = False
            self._sync_buttons()
            self._ending()

    # -- UI plumbing
    def refresh(self):
        if not self.sim:
            return
        s = self.sim.snapshot()
        self.date.set(f"{s['country']}  -  {MONTHS[s['month']]} {s['year']}" + ("   [AT WAR]" if s["war"] else ""))
        self.tabs[self.nb.index(self.nb.select())].refresh()

    def notify(self, msg, ok=True):
        self.status.set(msg)
        self.status_lbl.config(foreground="" if ok else RED)

    def act(self, result):
        ok, msg = result
        self.notify(msg, ok)
        self.refresh()

    def _ending(self):
        r = self.sim.final_score()
        messagebox.showinfo("1837 - The simulation ends",
                            f"{self.sim.country.name}\n\nPopulation grew x{r['pop_x']:.2f}\nGDP per capita x{r['pc_x']:.2f}\n"
                            f"Technology {r['tech']:.2f} (frontier {r['frontier']:.2f})\n\nFinal score: {r['score']}")


def run():
    App().mainloop()
