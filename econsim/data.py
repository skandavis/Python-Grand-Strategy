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

# ---- laws -------------------------------------------------------------------
LAW_TITLES = ("Land Tenure", "Trade Policy", "Labor", "Finance")
LAW_OPTIONS = (
    (("Serfdom", "Farms -10%, land tax +25%, educated serfs grow restless", 0),
     ("Tenant Farming", "Baseline", 0),
     ("Commercial Agriculture", "Farms +10%, land tax -10%", 0)),
    (("Guild Monopolies", "Trade capacity -20%, manufacturing -5%, tariffs up to 50%", 0),
     ("Mercantilism", "Baseline, tariffs up to 80%", 0),
     ("Free Trade", "Trade capacity +40%, tariffs capped at 10%", 1700)),
    (("Guild System", "Manufacturing -8%, +3 stability", 0),
     ("Chartered Manufactories", "Baseline", 1500),
     ("Free Labor", "Manufacturing +15%, -3 stability", 1780)),
    (("Bullionism", "Baseline", 0),
     ("Chartered Banks", "Interest -2%, credit x1.6, more money per coin", 1600),
     ("National Bank", "Interest -3.5%, credit x2.4, most money per coin", 1690)),
)
LAW_FARM = (0.90, 1.0, 1.10)          # law 0: farm output
LAW_LAND_TAX = (1.25, 1.0, 0.9)       # law 0: land tax yield
LAW_TRADE_CAP = (0.8, 1.0, 1.4)       # law 1: trade capacity
LAW_TRADE_MANU = (0.95, 1.0, 1.0)     # law 1: manufacturing
LAW_TARIFF_MAX = (0.5, 0.8, 0.1)      # law 1: tariff ceiling
LAW_LABOR_MANU = (0.92, 1.0, 1.15)    # law 2: manufacturing
LAW_LABOR_STAB = (3, 0, -3)           # law 2: stability target
LAW_INTEREST = (0, -0.02, -0.035)     # law 3: interest modifier
LAW_CREDIT = (1, 1.6, 2.4)            # law 3: credit limit multiplier
LAW_VELOCITY = (1, 1.15, 1.3)         # law 3: money multiplier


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
