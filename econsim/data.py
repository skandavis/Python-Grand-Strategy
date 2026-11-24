"""Static game data: goods, building types, laws, and the playable countries.

Everything here is immutable. Runtime state lives in the other modules.
"""
from dataclasses import dataclass
from typing import Tuple

# ---- goods (index constants + definitions) ---------------------------------
GRAIN, WOOL, TIMBER, IRON, CLOTH, TOOLS, LUXURY, SALT, SILVER, SPICE, SUGAR, FUR, COAL = range(13)
NG = 13


@dataclass(frozen=True)
class GoodDef:
    name: str
    base: float          # base price
    need: float          # household demand per thousand people per month
    elasticity: float    # price elasticity of household demand
    income_elast: float  # how demand scales with income
    tech_decay: float    # how fast the world price falls as frontier technology advances
    demand_from: int = 0  # year household demand starts (ramps in over 60 years); 0 = always


GOODS = (
    GoodDef("Grain", 1.0, 1.0, 0.25, 0, 0.3),
    GoodDef("Wool", 1.3, 0, 0, 0, 0.3),
    GoodDef("Timber", 0.8, 0.035, 0.5, 0, 0.3),
    GoodDef("Iron", 2.0, 0, 0, 0, 0.5),
    GoodDef("Cloth", 3.0, 0.035, 0.8, 1, 0.8),
    GoodDef("Tools", 4.0, 0.008, 0.9, 1, 0.8),
    GoodDef("Luxuries", 10.0, 0.003, 1.3, 2, 0.8),
    GoodDef("Salt", 0.9, 0.01, 0.3, 0, 0.3),
    GoodDef("Silver", 6.0, 0, 0, 0, 0.1),
    GoodDef("Spice", 9.0, 0.0025, 1.2, 2, 0.5),
    GoodDef("Sugar", 2.5, 0.012, 0.8, 1, 0.4, 1500),
    GoodDef("Furs", 3.5, 0.004, 1.0, 1.5, 0.3),
    GoodDef("Coal", 1.2, 0.02, 0.4, 0.5, 0.5, 1650),
)
BASE = tuple(g.base for g in GOODS)

# ---- building types ---------------------------------------------------------
(FARM, PASTURE, FOREST, MINE, WEAVER, SMITH, GUILD, SALTPAN, SILVERMINE, SPICEPLANT, SUGARPLANT,
 FURTRAP, COALMINE, PORT, ROAD, UNIV) = range(16)
NB, NPROD = 16, 13
W = 5.0    # thousand workers per building level
WF = 0.45  # workforce share of population


@dataclass(frozen=True)
class BuildingDef:
    name: str
    out: int                         # output good index (-1 for infrastructure)
    qty: float                       # output per level per month at technology 1.0
    inputs: Tuple[Tuple[int, float], ...]
    resource: bool                   # limited by a deposit
    cost: float                      # construction cost per level
    upkeep: float                    # monthly upkeep per level


BUILDINGS = (
    BuildingDef("Farms", GRAIN, 17, (), True, 250, 0.5),
    BuildingDef("Pastures", WOOL, 10, (), True, 250, 0.5),
    BuildingDef("Forestry", TIMBER, 12, (), True, 200, 0.5),
    BuildingDef("Mines", IRON, 6, (), True, 400, 1),
    BuildingDef("Weavers", CLOTH, 10, ((WOOL, 8),), False, 350, 1),
    BuildingDef("Smithies", TOOLS, 6, ((IRON, 4), (TIMBER, 2)), False, 420, 1),
    BuildingDef("Guild Workshops", LUXURY, 4, ((CLOTH, 5), (TOOLS, 2)), False, 560, 1.5),
    BuildingDef("Salt Pans", SALT, 22, (), True, 150, 0.5),
    BuildingDef("Silver Mines", SILVER, 5, (), True, 500, 2),
    BuildingDef("Spice Plantations", SPICE, 3, (), True, 450, 1),
    BuildingDef("Sugar Plantations", SUGAR, 8, (), True, 380, 1),
    BuildingDef("Fur Trapping", FUR, 6, (), True, 250, 0.5),
    BuildingDef("Coal Mines", COAL, 16, (), True, 300, 1),
    BuildingDef("Ports", -1, 0, (), False, 500, 1.5),
    BuildingDef("Roads & Markets", -1, 0, (), False, 400, 1),
    BuildingDef("Universities", -1, 0, (), False, 700, 2),
)
MANUFACTURING = range(WEAVER, GUILD + 1)

# ---- population strata ----------------------------------------------------------
CLASSES = ("Upper", "Middle", "Lower")
STRATUM_KEYS = ("arist", "clergy", "merch", "yeo", "art", "off", "peas", "lab", "sold")
(ARISTOCRATS, CLERGY, MERCHANTS, YEOMEN, ARTISANS, OFFICIALS, PEASANTS, LABORERS, SOLDIERS) = range(9)
NS = 9


@dataclass(frozen=True, eq=False)
class StratumDef:
    name: str
    cls: int            # 0 upper, 1 middle, 2 lower
    power: float        # political weight per head
    spread: float       # inequality inside the stratum (relative std-dev of living standards)
    expect: float       # expected SOL at the start, relative to the starting average (1.0)
    desc: str
    basket: dict        # household demand multipliers by good (before normalisation)


def _b(grain=0, timber=0, cloth=0, tools=0, lux=0, salt=0, spice=0, sugar=0, fur=0, coal=0):
    return {GRAIN: grain, TIMBER: timber, CLOTH: cloth, TOOLS: tools, LUXURY: lux, SALT: salt,
            SPICE: spice, SUGAR: sugar, FUR: fur, COAL: coal}


STRATA = (
    StratumDef("Aristocrats", 0, 10, .30, 0.85, "Landowners. Rents from farms, mines and forests.",
               _b(1.6, 3, 5, 2, 14, 1.5, 10, 6, 12, 3)),
    StratumDef("Clergy", 0, 7, .20, 0.85, "Tithes. Fear secular reform.",
               _b(1.2, 1.5, 3, 1.5, 5, 1.2, 3, 3, 2, 2)),
    StratumDef("Merchants", 0, 8, .30, 0.85, "Profits from trade and manufacturing.",
               _b(1.3, 2, 5, 3, 10, 1.2, 8, 5, 6, 2.5)),
    StratumDef("Yeomen", 1, 3, .18, 0.85, "Independent farmers.",
               _b(1.0, 1.3, 1.5, 2.0, .3, 1.1, .3, 1.0, .5, 1.0)),
    StratumDef("Artisans", 1, 2.5, .18, 0.85, "Guild masters and skilled urban craftsmen.",
               _b(1.0, 1.2, 2.0, 2.5, 1.0, 1.1, 1.0, 1.5, 1.0, 1.3)),
    StratumDef("Officials", 1, 3.5, .15, 0.85, "Clerks, lawyers, scholars. Paid by the state.",
               _b(1.1, 1.5, 3.0, 2.0, 3, 1.1, 2.5, 2.5, 2.0, 1.8)),
    StratumDef("Peasants", 2, .5, .22, 0.84, "Farm laborers and serfs. Most of the population.",
               _b(1.0, .8, .5, .4, 0, 1.0, 0, .3, .1, .6)),
    StratumDef("Laborers", 2, .5, .22, 0.84, "Miners, dockers, mill hands, the urban poor.",
               _b(1.0, 1.0, .8, .6, .05, 1.0, .1, .6, .1, 1.0)),
    StratumDef("Soldiers", 2, 1.5, .15, 0.84, "Paid by the military budget.",
               _b(1.1, 1.0, .9, .8, .1, 1.3, .2, .5, .3, .8)),
)
DEFAULT_SHARES = (0.015, 0.02, 0.012, 0.09, 0.06, 0.012, 0.616, 0.15, 0.025)
# shares of: aristocrats, clergy, merchants, officials, soldiers (the rest is the working population)
DEFAULT_ELITE = (0.015, 0.02, 0.012, 0.012, 0.025)
ELITE_SHARES = {"Venice": (0.02, 0.02, 0.08, 0.02, 0.02), "Dutch Republic": (0.01, 0.012, 0.06, 0.02, 0.015),
                "England": (0.015, 0.02, 0.015, 0.01, 0.02), "Ottoman Empire": (0.02, 0.02, 0.015, 0.015, 0.04),
                "Portugal": (0.02, 0.025, 0.02, 0.012, 0.025), "Muscovy": (0.02, 0.02, 0.008, 0.008, 0.03)}


def _normalised_baskets():
    """Scale each good so the default population averages exactly 1.0x the base need."""
    mult = [[st.basket.get(g, 0.0) for g in range(NG)] for st in STRATA]
    for g in range(NG):
        norm = sum(DEFAULT_SHARES[s] * mult[s][g] for s in range(NS))
        if norm > 0:
            for s in range(NS):
                mult[s][g] /= norm
    return tuple(tuple(r) for r in mult)


MULT = _normalised_baskets()
NEED_IDX = tuple(g for g, gd in enumerate(GOODS) if gd.need > 0)
NEED = tuple(gd.need for gd in GOODS)
SOL_CAP = tuple(1.0 if g in (GRAIN, SALT) else 1.2 if g == TIMBER else 3.0 for g in range(NG))

# which professions staff each building (farms are split between peasants and yeomen by law)
WORKER_MAP = {
    FARM: (), PASTURE: ((PEASANTS, 1.0),), FOREST: ((PEASANTS, .7), (LABORERS, .3)), MINE: ((LABORERS, 1.0),),
    WEAVER: ((ARTISANS, .5), (LABORERS, .5)), SMITH: ((ARTISANS, .7), (LABORERS, .3)), GUILD: ((ARTISANS, 1.0),),
    SALTPAN: ((LABORERS, 1.0),), SILVERMINE: ((LABORERS, 1.0),), SPICEPLANT: ((LABORERS, 1.0),),
    SUGARPLANT: ((LABORERS, 1.0),), FURTRAP: ((PEASANTS, .5), (LABORERS, .5)), COALMINE: ((LABORERS, 1.0),)}
# who receives each building's profit
PROFIT_MAP = {
    FOREST: ((ARISTOCRATS, .8),), MINE: ((ARISTOCRATS, .8),), SALTPAN: ((ARISTOCRATS, .8),), COALMINE: ((ARISTOCRATS, .8),),
    SILVERMINE: ((MERCHANTS, .7), (ARISTOCRATS, .2)), SPICEPLANT: ((MERCHANTS, .7), (ARISTOCRATS, .2)),
    SUGARPLANT: ((MERCHANTS, .7), (ARISTOCRATS, .2)), FURTRAP: ((MERCHANTS, .7), (ARISTOCRATS, .2)),
    WEAVER: ((MERCHANTS, .55), (ARTISANS, .25)), SMITH: ((MERCHANTS, .55), (ARTISANS, .25)),
    GUILD: ((MERCHANTS, .55), (ARTISANS, .25))}

# ---- laws ---------------------------------------------------------------------------
MULT_KEYS = ("farm", "land_tax", "trade_cap", "manu", "credit", "velocity", "relief", "mil_cost", "lit", "tithe",
             "labor", "burden")
ADD_KEYS = ("interest", "tax_eff", "order", "yeomen")


@dataclass(frozen=True, eq=False)
class LawOption:
    name: str
    desc: str
    year: int = 0        # earliest year it can be passed
    lit: float = 0.0     # minimum national literacy
    fx: dict = None      # economic effects (see MULT_KEYS / ADD_KEYS / tariff_cap)
    st: dict = None      # stance of each stratum, -1 (hates it) .. +1 (loves it), keyed by STRATUM_KEYS


@dataclass(frozen=True, eq=False)
class LawDef:
    title: str
    options: Tuple[LawOption, ...]


O = LawOption
LAWS = (
    LawDef("Land Tenure", (
        O("Serfdom", "Farms -10%, land tax +25%, few free farmers", 0, 0, dict(farm=.90, land_tax=1.25, yeomen=.03),
          dict(arist=1, clergy=.3, peas=-1, yeo=-.5, lab=-.3)),
        O("Tenant Farming", "Baseline", 0, 0, dict(yeomen=.15), dict(arist=.2, yeo=.3, peas=.2)),
        O("Free Peasantry", "Farms +4%, land tax -5%, many independent farmers; rents collapse", 1500, 0,
          dict(farm=1.04, land_tax=.95, yeomen=.35), dict(arist=-.8, yeo=1, peas=.8, merch=.2, off=.2)),
        O("Enclosure", "Farms +12%, land tax -10%; peasants lose their commons", 1650, 0,
          dict(farm=1.12, land_tax=.9, yeomen=.08), dict(arist=.6, merch=.5, yeo=-.3, peas=-.8, lab=-.2)))),
    LawDef("Trade Policy", (
        O("Guild Monopolies", "Trade capacity -20%, manufacturing -5%, tariffs up to 50%", 0, 0,
          dict(trade_cap=.8, manu=.95, tariff_cap=.5), dict(art=.8, merch=-.5)),
        O("Mercantilism", "Baseline, tariffs up to 80%", 0, 0, dict(tariff_cap=.8), dict(merch=.6, arist=.2, art=.3, off=.2)),
        O("Free Trade", "Trade capacity +40%, tariffs capped at 10%", 1700, 0, dict(trade_cap=1.4, tariff_cap=.1),
          dict(merch=.8, art=-.4, arist=-.3, lab=.2, peas=.2)))),
    LawDef("Labor", (
        O("Guild System", "Manufacturing -8%", 0, 0, dict(manu=.92), dict(art=.8, merch=-.4, lab=-.3, arist=.2)),
        O("Chartered Manufactories", "Baseline", 1500, 0, {}, dict(merch=.5, off=.3, art=-.1)),
        O("Free Labor", "Manufacturing +15%", 1780, .10, dict(manu=1.15),
          dict(merch=.8, lab=.3, art=-.5, arist=-.2, clergy=-.2)))),
    LawDef("Finance", (
        O("Bullionism", "Baseline", 0, 0, {}, dict(arist=.2, art=.1, merch=-.2)),
        O("Chartered Banks", "Interest -2%, credit x1.6, more money per coin", 1600, 0,
          dict(interest=-.02, credit=1.6, velocity=1.15), dict(merch=.8, off=.3, arist=-.2)),
        O("National Bank", "Interest -3.5%, credit x2.4, most money per coin", 1690, .05,
          dict(interest=-.035, credit=2.4, velocity=1.3), dict(merch=.8, off=.5, arist=-.4, yeo=.1)))),
    LawDef("Taxation", (
        O("Tax Farming", "Collection +10%, but lower classes bear 30% more burden", 0, 0, dict(tax_eff=.10, burden=1.3),
          dict(arist=.3, merch=.3, peas=-1, lab=-.8, yeo=-.6, off=-.4, art=-.5)),
        O("Royal Bureaucracy", "Baseline; officials thrive", 1500, 0, {}, dict(off=1, arist=-.3, merch=.2, sold=.3)),
        O("Parliamentary Taxation", "Collection +5%, burden -15%, credit x1.2", 1650, 0,
          dict(tax_eff=.05, burden=.85, credit=1.2), dict(merch=.8, yeo=.6, art=.5, arist=-.2, off=.2, peas=.3)))),
    LawDef("Religion", (
        O("State Church", "Full tithes, literacy growth -15%", 0, 0, dict(tithe=1.0, lit=.85),
          dict(clergy=1, arist=.4, peas=.2, merch=-.2, off=-.3, art=-.2)),
        O("Religious Toleration", "Tithes -40%, normal literacy growth, trade +5%", 1650, 0,
          dict(tithe=.6, lit=1.0, trade_cap=1.05), dict(merch=.7, art=.5, off=.4, clergy=-.8, arist=-.3)),
        O("Secular State", "Tithes -75%, literacy growth +35%, trade +5%", 1790, .15,
          dict(tithe=.25, lit=1.35, trade_cap=1.05), dict(off=1, art=.7, merch=.5, clergy=-1, arist=-.6, peas=-.3)))),
    LawDef("Poor Relief", (
        O("Private Charity", "Relief spending 40% less effective", 0, 0, dict(relief=.6), dict(clergy=.3, arist=.2)),
        O("Parish Relief", "Baseline", 1500, 0, dict(relief=1.0), dict(peas=.4, lab=.5, clergy=.3, arist=-.1)),
        O("Poor Laws", "Relief spending 40% more effective", 1600, 0, dict(relief=1.4),
          dict(lab=.7, peas=.5, arist=-.5, yeo=-.4, merch=-.3, clergy=.1)))),
    LawDef("Military Service", (
        O("Feudal Levies", "Military cost -25%, order -3", 0, 0, dict(mil_cost=.75, order=-3),
          dict(arist=.8, sold=-.4, peas=-.1)),
        O("Mercenary Armies", "Baseline", 0, 0, {}, dict(merch=.3, sold=.3, arist=-.2)),
        O("Standing Army", "Military cost +15%, order +3", 1600, 0, dict(mil_cost=1.15, order=3),
          dict(sold=.8, off=.5, arist=.2, yeo=-.2, peas=-.1)),
        O("Conscription", "Military cost -5%, order +4, workforce -2%", 1790, 0, dict(mil_cost=.95, order=4, labor=.98),
          dict(sold=.4, off=.4, peas=-.7, lab=-.7, yeo=-.5)))),
    LawDef("Franchise", (
        O("Absolute Monarchy", "The Court dominates; reformers and commoners are shut out", 0, 0, {},
          dict(off=.4, sold=.4, arist=-.3, merch=-.3, peas=-.1, yeo=-.1)),
        O("Estates General", "Gentry and Church dominate, townsmen have a voice", 0, 0, {},
          dict(arist=.6, clergy=.6, merch=.2, peas=-.2)),
        O("Property Franchise", "Merchants and reformers gain; gentry and Church lose ground", 1650, .08, {},
          dict(merch=.8, yeo=.7, art=.6, off=.4, arist=-.4, clergy=-.3, peas=-.2)),
        O("Broad Franchise", "Commons and reformers surge; gentry and Church are cut down", 1790, .20, {},
          dict(peas=.8, lab=.8, art=.5, yeo=.5, sold=.3, arist=-.9, clergy=-.5)))),
)
NLAWS = len(LAWS)

# ---- interest groups -------------------------------------------------------------------
IG_KEYS = ("gentry", "church", "merch", "guilds", "court", "reform", "commons", "army")
NIG = len(IG_KEYS)


@dataclass(frozen=True, eq=False)
class InterestGroupDef:
    key: str
    name: str
    desc: str
    clout: float    # organisation, wealth and access to power before laws and popularity are counted
    agenda: dict    # {(law, option): how much they want it, -1 .. +1}


IG_DEFS = (
    InterestGroupDef("gentry", "Landed Gentry", "Landowning nobility. Want serfs, levies and an estates parliament.", 10,
                     {(0, 0): 1, (0, 1): .3, (0, 2): -.8, (0, 3): .6, (1, 2): -.3, (3, 2): -.4, (4, 0): .3, (4, 2): -.2, (5, 0): .4,
                      (6, 2): -.5, (7, 0): .8, (7, 3): -.2, (8, 0): -.3, (8, 1): .8, (8, 2): -.6, (8, 3): -1}),
    InterestGroupDef("church", "The Church", "Clergy and devout laity. Want the state church and traditional charity.", 8,
                     {(0, 0): .2, (5, 0): 1, (5, 1): -.8, (5, 2): -1, (6, 0): .5, (6, 1): .5, (6, 2): .2, (8, 1): .5, (8, 3): -.4}),
    InterestGroupDef("merch", "Mercantile League", "Merchants and financiers. Want free trade, banks and a say in taxes.", 7,
                     {(0, 3): .5, (1, 0): -.6, (1, 1): .5, (1, 2): .9, (2, 0): -.5, (2, 1): .5, (2, 2): .8, (3, 1): .8, (3, 2): .8,
                      (4, 0): .2, (4, 2): .8, (5, 1): .5, (8, 0): -.4, (8, 2): .8}),
    InterestGroupDef("guilds", "Craft Guilds", "Master craftsmen. Want monopolies and protection from free trade and free labor.", 4,
                     {(1, 0): .9, (1, 2): -.6, (2, 0): .9, (2, 1): -.1, (2, 2): -.7, (4, 0): -.4, (4, 2): .4, (8, 2): .5}),
    InterestGroupDef("court", "The Court", "Royal officials and favourites. Want bureaucracy and a strong crown.", 6,
                     {(1, 1): .4, (2, 1): .4, (3, 1): .3, (4, 0): .3, (4, 1): 1, (4, 2): -.4, (5, 2): .2, (7, 2): .6, (7, 3): .4,
                      (8, 0): .9, (8, 1): .1, (8, 2): -.5, (8, 3): -.9}),
    InterestGroupDef("reform", "Reformers", "Scholars and lawyers. Want secular rule, free farmers and a wider franchise.", 2,
                     {(0, 0): -1, (0, 2): .8, (1, 2): .5, (2, 2): .5, (3, 2): .4, (4, 2): .6, (5, 1): .7, (5, 2): 1, (6, 2): .6,
                      (7, 3): -.2, (8, 0): -.8, (8, 2): .6, (8, 3): .9}),
    InterestGroupDef("commons", "The Commons", "Peasant and laborer leagues. Want free farms, poor laws and light taxes.", 3,
                     {(0, 0): -1, (0, 2): 1, (0, 3): -.8, (1, 2): .3, (4, 0): -1, (4, 2): .4, (6, 1): .5, (6, 2): .8, (7, 0): -.2,
                      (7, 3): -.8, (8, 3): .8}),
    InterestGroupDef("army", "The Army", "Officers and veterans. Want a standing army and conscription.", 5,
                     {(4, 1): .4, (6, 0): .1, (7, 0): -.6, (7, 2): 1, (7, 3): .7, (8, 0): .5, (8, 3): -.3}),
)
# which interest group each stratum backs at the start (rows follow STRATUM_KEYS, columns IG_KEYS; rows sum to 1)
IG_AFFINITY = (
    (.75, .05, 0, 0, .15, 0, 0, .05),      # Aristocrats
    (.10, .85, 0, 0, .05, 0, 0, 0),        # Clergy
    (0, 0, .80, .05, .05, .10, 0, 0),      # Merchants
    (.15, .15, .20, .05, 0, .10, .35, 0),  # Yeomen
    (0, .05, .15, .60, 0, .15, .05, 0),    # Artisans
    (.05, .05, .05, 0, .60, .25, 0, 0),    # Officials
    (.20, .30, 0, 0, 0, .05, .40, .05),    # Peasants
    (.05, .15, .10, .10, 0, .10, .50, 0),  # Laborers
    (.15, 0, 0, 0, .20, 0, .05, .60),      # Soldiers
)
# laws that limit (or boost) the power of interest groups: {(law, option): {group: power multiplier}}
IG_LAW_POWER = {
    (0, 0): dict(gentry=1.3, commons=.7), (0, 2): dict(gentry=.6, commons=1.3), (0, 3): dict(gentry=.9, merch=1.1, commons=.7),
    (1, 0): dict(guilds=1.3, merch=.8), (1, 1): dict(merch=1.1), (1, 2): dict(guilds=.6, merch=1.3, gentry=.85),
    (2, 0): dict(guilds=1.3), (2, 1): dict(court=1.1), (2, 2): dict(guilds=.5, merch=1.2),
    (3, 1): dict(merch=1.2, gentry=.9), (3, 2): dict(merch=1.3, court=1.1, gentry=.8),
    (4, 0): dict(merch=1.2, court=.9, commons=.8), (4, 1): dict(court=1.3, gentry=.85),
    (4, 2): dict(merch=1.2, reform=1.2, court=.7, gentry=.85),
    (5, 0): dict(church=1.3, reform=.7), (5, 1): dict(church=.65, reform=1.2), (5, 2): dict(church=.3, reform=1.4, court=1.1),
    (6, 0): dict(church=1.2), (6, 1): dict(church=1.1, commons=1.1), (6, 2): dict(church=.8, commons=1.2, reform=1.1),
    (7, 0): dict(gentry=1.3, army=.7), (7, 1): dict(army=.9, merch=1.1), (7, 2): dict(army=1.3, gentry=.8, court=1.2),
    (7, 3): dict(army=1.5, gentry=.7, commons=.8),
    (8, 0): dict(court=1.6, reform=.5, merch=.7, commons=.5, gentry=.8), (8, 1): dict(gentry=1.2, church=1.2),
    (8, 2): dict(gentry=.7, church=.7, merch=1.3, reform=1.2, court=.8, commons=.8),
    (8, 3): dict(gentry=.45, church=.5, commons=1.6, reform=1.4, court=.5, army=.9),
}
LAW_TITLES = tuple(l.title for l in LAWS)
# laws 5-9 at game start: taxation, religion, relief, military, franchise
EXTRA_LAWS = {"England": (2, 0, 0, 1, 1), "France": (0, 0, 0, 1, 1), "Venice": (1, 0, 0, 1, 1), "Castile": (0, 0, 0, 0, 1),
              "Ottoman Empire": (1, 0, 0, 2, 0), "Portugal": (0, 0, 0, 1, 0), "Dutch Republic": (2, 1, 1, 1, 2),
              "Muscovy": (0, 0, 0, 0, 0)}

# ---- countries --------------------------------------------------------------
@dataclass(frozen=True)
class Deposit:
    building: int
    year: int      # opens in this year
    ports: int     # minimum port levels needed (overseas deposits)
    limit: float   # maximum levels
    initial: float  # levels already built if open at start
    note: str


@dataclass(frozen=True)
class CountryDef:
    name: str
    desc: str
    year: int
    pop: float          # thousands
    tech: float         # relative to world frontier
    literacy: float
    coast: float        # base trade capacity
    shares: Tuple[float, ...]   # 7 production shares then ports, roads, universities
    limits: Tuple[float, ...]   # headroom multipliers: arable, pasture, forest, ore
    laws: Tuple[int, ...]
    plague: bool
    treasury: float
    taxes: Tuple[float, float, float]  # land, poll, consumption
    tariff: float       # starting import duty on all goods
    deposits: Tuple[Deposit, ...]


D = Deposit
COUNTRIES = (
    CountryDef("England", "Wool kingdom entering the Hundred Years' War. Rich pastures, thin treasury. Coal later.", 1337, 4400, 1.00, .05, 500,
               (.69, .12, .05, .03, .06, .03, .015, .02, .03, .008), (1.5, 1.8, 1.6, 2.5), (0, 0, 0, 0), True, 2500, (.08, .03, 0), .02,
               (D(SALTPAN, 1337, 0, 4, 2, "East-coast salt pans"), D(COALMINE, 1600, 0, 22, 0, "Newcastle coalfields"),
                D(SUGARPLANT, 1640, 8, 6, 0, "Barbados sugar colonies"), D(FURTRAP, 1670, 8, 3, 0, "Hudson Bay fur trade"),
                D(SPICEPLANT, 1700, 9, 6, 0, "East India Company posts"))),
    CountryDef("France", "Largest population in Latin Christendom; huge grain base, costly wars.", 1337, 14000, .98, .05, 900,
               (.74, .07, .06, .03, .05, .02, .01, .015, .03, .01), (1.4, 1.5, 1.5, 2.0), (0, 0, 0, 0), True, 7000, (.08, .03, 0), .02,
               (D(SALTPAN, 1337, 0, 9, 4, "Atlantic salt marshes"), D(FURTRAP, 1608, 6, 5, 0, "New France fur trade"),
                D(SUGARPLANT, 1660, 6, 8, 0, "Saint-Domingue sugar"), D(COALMINE, 1750, 0, 8, 0, "Northern coalfields"))),
    CountryDef("Venice", "Merchant republic with almost no farmland. Lives on trade, spice and manufactures.", 1337, 700, 1.05, .15, 700,
               (.12, .03, .03, .01, .20, .13, .14, .22, .14, .04), (1.2, 1.2, 1.2, 1.0), (1, 1, 0, 0), True, 1800, (.04, .05, .06), .05,
               (D(SALTPAN, 1337, 0, 6, 2, "Venetian salt pans"), D(SPICEPLANT, 1337, 0, 6, 2, "Levantine spice trade"),
                D(SUGARPLANT, 1337, 0, 3, 1, "Cyprus sugar estates"))),
    CountryDef("Castile", "Iberian kingdom on the eve of the Atlantic age. Sheep, wool, and soon silver.", 1444, 4500, .93, .05, 450,
               (.70, .14, .04, .03, .05, .02, .01, .02, .025, .01), (1.5, 1.6, 1.4, 2.0), (0, 0, 0, 0), False, 2200, (.08, .03, 0), .02,
               (D(SALTPAN, 1444, 0, 4, 2, "Andalusian salt"), D(SUGARPLANT, 1500, 8, 5, 0, "Caribbean sugar"),
                D(SILVERMINE, 1545, 8, 16, 0, "Potosi and Zacatecas silver"), D(COALMINE, 1790, 0, 3, 0, "Asturian coal"))),
    CountryDef("Ottoman Empire", "Vast agrarian empire astride the trade routes between East and West.", 1444, 7000, .88, .03, 600,
               (.74, .08, .04, .04, .04, .02, .01, .015, .03, .01), (1.6, 1.6, 1.5, 2.5), (1, 0, 0, 0), False, 3500, (.08, .03, 0), .03,
               (D(SALTPAN, 1444, 0, 6, 2, "Imperial salt works"), D(SILVERMINE, 1444, 0, 5, 2, "Balkan silver mines"),
                D(SPICEPLANT, 1517, 6, 8, 0, "Egyptian and Red Sea spice route"), D(SUGARPLANT, 1571, 0, 4, 0, "Cyprus and Egypt sugar"))),
    CountryDef("Portugal", "Small Atlantic kingdom with ports and ambition. Needs ships to reach India and Brazil.", 1444, 1000, .92, .04, 450,
               (.66, .04, .08, .01, .05, .03, .01, .07, .04, .02), (1.3, 1.3, 1.5, 1.5), (1, 1, 0, 0), False, 700, (.08, .03, .02), .03,
               (D(SALTPAN, 1444, 0, 4, 2, "Setubal salt"), D(SUGARPLANT, 1450, 0, 10, 1, "Madeira and Brazil sugar"),
                D(SPICEPLANT, 1498, 8, 12, 0, "The sea route to India"), D(SILVERMINE, 1700, 6, 10, 0, "Brazilian gold"))),
    CountryDef("Dutch Republic", "A trading powerhouse built on the sea. Starts in 1588 with banks and free peasants.", 1588, 1500, 1.12, .30, 900,
               (.30, .06, .02, .00, .13, .08, .08, .18, .12, .03), (1.2, 1.5, 1.2, 1.0), (2, 2, 1, 1), False, 2500, (.03, .04, .08), .03,
               (D(SALTPAN, 1588, 0, 3, 1, "Salt refining"), D(SPICEPLANT, 1602, 18, 14, 0, "VOC spice islands"),
                D(SUGARPLANT, 1630, 15, 8, 0, "Brazilian and Guiana sugar"))),
    CountryDef("Muscovy", "A landlocked serf state on the forest frontier. Timber, furs, and a long road to the sea.", 1480, 3000, .80, .02, 120,
               (.80, .05, .07, .01, .02, .01, .00, .01, .02, .01), (2.0, 1.5, 2.5, 2.0), (0, 0, 0, 0), False, 1000, (.10, .04, 0), .02,
               (D(SALTPAN, 1480, 0, 6, 2, "Solvychegodsk salt"), D(FURTRAP, 1480, 0, 8, 3, "Northern fur forests"),
                D(SILVERMINE, 1700, 0, 4, 0, "Nerchinsk silver"), D(COALMINE, 1780, 0, 4, 0, "Donets coalfield"))),
)

FLAVOR = (
    (1492, "Columbus reaches the Americas. A flood of silver is coming."),
    (1520, "The Price Revolution begins: New World silver is pushing up prices across Europe."),
    (1760, "The Industrial Revolution begins in Britain. Machine-made goods get steadily cheaper."),
)


def tech_growth(year):
    """Base monthly technology growth for an era."""
    return 0.00004 if year < 1500 else 0.00007 if year < 1700 else 0.00013 if year < 1760 else 0.0003
