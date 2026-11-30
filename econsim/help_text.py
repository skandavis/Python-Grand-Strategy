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
"""Text for the in-game 'How to play' window: a list of (heading, [paragraphs]).
    This part is completely AI-generated, so it may contain errors or omissions.
"""

HELP_SECTIONS = (
    ("What is this game?", [
        "You steer the economy of a country from its start date (1337, 1444, 1480 or 1588) to December 1837. There is no map and no "
        "war to fight: the game is about money, people and politics. At the end you get a score based on population growth, income per "
        "head, stability, literacy and debt.",
    ]),
    ("Running time", [
        "Press Play (or the space bar) to let time run. Speeds 1-5 (or keys 1-5) run 1 month, 3 months, 1 year, 3 years or 10 years per "
        "second. '+1 month' steps manually. Time pauses by itself on a revolt or a state bankruptcy. Everything you do (building, taxes, "
        "laws) works while time runs, or while paused.",
    ]),
    ("The economy", [
        "Thirteen goods are made by buildings. Farms, pastures, forestry and mines use the land; weavers, smithies and guild workshops turn "
        "wool, iron, timber, cloth and tools into finished goods. Workers are paid wages, goods are bought by households and industry, and "
        "prices move with supply and demand. Private investors build wherever profit is highest and let losing buildings decay.",
        "You can queue state construction (Buildings tab; 12 months, paid monthly) and subsidise a sector's wages. Ports raise how much "
        "you can trade and unlock overseas resources, roads cut transport costs, universities speed up technology and literacy.",
        "Trade follows price gaps with the world market, limited by port capacity. Set import and export duties per good on the Trade tab "
        "(your trade law caps them). Tariffs earn money but make goods dearer.",
    ]),
    ("Resources", [
        "Each country has its own deposits (Resources tab): salt, silver, spice, sugar, furs, coal. A deposit opens in a given year, and "
        "overseas ones also need a minimum number of port levels. Silver adds to the money supply, so it brings inflation. Coal powers "
        "industry from 1700.",
    ]),
    ("The state", [
        "Budget tab: set land, poll and consumption taxes and fund administration (better tax collection and building speed), military "
        "(order, costly in war), education (literacy, technology) and poor relief (fewer famine deaths, more income for the poor). "
        "Finance tab: borrow, repay, debase the coinage for quick cash (at the price of inflation, credit and unrest), or recruit foreign "
        "artisans to close the technology gap. Heavy taxes and empty granaries make people angry.",
    ]),
    ("The people", [
        "Nine professions in three classes: Upper (Aristocrats, Clergy, Merchants), Middle (Yeomen, Artisans, Officials) and Lower "
        "(Peasants, Laborers, Soldiers). Each earns differently (wages, rents, profits, tithes, public pay) and buys its own basket of goods.",
        "Standard of living (SOL) is how well a profession is fed and how much its income buys. Each also has an expected SOL that rises "
        "with technology and literacy. People inside a profession vary: the share living below expectations turns radical, the rest drift "
        "loyal. National stability follows loyalists minus radicals. If stability collapses, a revolt burns estates and loots the treasury. "
        "The Population tab shows every profession.",
    ]),
    ("Interest groups", [
        "Eight factions: Landed Gentry, The Church, Mercantile League, Craft Guilds, The Court, Reformers, The Commons and The Army. Every "
        "profession backs a mix of them, which sets each group's popularity at the start. A group's power is separate from its popularity: "
        "the Commons are the biggest group but start with little power, the Gentry and Church start with a lot.",
        "Each group wants certain laws. Passing a law can limit the power of some groups (for example Religious Toleration halves the "
        "Church, Free Peasantry cuts the Gentry) and boost others. Support also drifts: unhappy people join groups that are unhappy with "
        "the laws, happy people join satisfied ones. See the Interest Groups tab.",
    ]),
    ("Laws are bills", [
        "Nine laws with 30 options (Laws tab). You do not decree them: you propose a bill, which is debated for 12 months. Each month it "
        "has a chance to pass, based on how loyal and not radical the powerful groups are, and on how much the powerful groups want the "
        "change. Some laws need a certain year or literacy level. Winners cheer, losers seethe, and a failed bill locks that law for a year.",
        "If a reform is blocked, make people happier (relief, lower taxes, food) or first pass laws that weaken the groups in your way.",
    ]),
    ("Events", [
        "Harvests vary every year, plague (the Black Death from 1347 in some countries), epidemics and wars hit population and budgets, "
        "silver floods Europe from 1520 (the Price Revolution), and the Industrial Revolution makes manufactured goods cheaper from 1760. "
        "Countries behind the world technology frontier struggle to compete.",
    ]),
    ("Good first moves", [
        "1. Look at the Population tab: who is below expectations? 2. Check Food on the Overview: famine drives revolt. 3. Build ports if "
        "you want resources or trade. 4. Keep an eye on the treasury: spend it on construction, education or relief rather than hoarding. "
        "5. Test odds on the Laws tab before proposing a bill.",
    ]),
    ("Saving your progress", [
        "'Save CSV' writes a spreadsheet with one row per year up to now (plus the current month): population, GDP, treasury, debt, "
        "stability, loyalists and radicals, every profession's size, SOL and radicals, every interest group's popularity and power, goods "
        "prices, the laws in force and building levels. It is an export for analysis in a spreadsheet; it does not reload a game.",
    ]),
)
