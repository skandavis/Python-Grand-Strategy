# Historical Economic Simulator (1337-1837) - pure Python

    python3 play.py              # GUI (needs tkinter; ships with most Python installs)
    python3 play.py --selftest   # headless: all 8 countries x 500 years, prints a summary

No third-party packages. On Debian/Ubuntu, if tkinter is missing: `sudo apt install python3-tk`.

## Using the GUI
Buttons in the header: **Save CSV** (export your progress), **How to play** (also F1) and **New game**.
Pick a country, press **Play** (or space). Speeds 1-5 (or keys 1-5): 1 month/sec, 3 months/sec,
1 year/sec, 3 years/sec, 10 years/sec. Time auto-pauses on revolts and bankruptcies.
Tabs: Overview (stats + charts), Population (nine professions: income, SOL, expectations, radicals/loyalists, which group each backs), Interest Groups (popularity vs power, agendas), Markets, Buildings (queue, subsidies), Resources (deposits and what unlocks them),
Budget (taxes, spending), Trade (per-good tariffs), Laws (bills with a chance to pass), Finance (loans, debasement, foreign artisans), Event log.

## Code map (one concern per module)
| module | class | job |
|---|---|---|
| `econsim/data.py` | `GoodDef`, `BuildingDef`, `Deposit`, `CountryDef` | all static tables: goods, buildings, laws, countries |
| `econsim/util.py` | `Rng`, `EventLog`, `Clock` | helpers |
| `econsim/market.py` | `Market` | prices, household demand, trade, rationing |
| `econsim/economy.py` | `Economy`, `Building` | production, labour, wages, profits, private investment |
| `econsim/population.py` | `Population`, `Stratum` | 9 professions in 3 classes: incomes, shopping baskets, SOL vs expected SOL, radicals/loyalists, influence |
| `econsim/groups.py` | `InterestGroups`, `InterestGroup` | 8 factions: popularity from who people back, power = clout x law multipliers x popularity trend, agendas, satisfaction |
| `econsim/laws.py` | `LawBook` | which option of each of the 9 laws is in force, and their combined effects |
| `econsim/politics.py` | `Politics`, `Bill` | laws are bills: monthly pass chance from the power-weighted loyalists vs radicals of the interest groups and what those groups want |
| `econsim/government.py` | `Government` | taxes, budget, debt, construction queue; economic player actions return `(ok, message)` |
| `econsim/society.py` | `Society` | technology, literacy, national stability (driven by loyalists vs radicals), revolts |
| `econsim/money.py` | `MoneySystem` | money supply, inflation, world price level |
| `econsim/events.py` | `Events` | harvests, plague, wars, deposit discoveries |
| `econsim/simulation.py` | `Simulation` | owns the subsystems, runs the monthly loop, exposes read-only views |
| `econsim/export.py` | `build_row`, `write_csv` | flattens the state into CSV columns; one row per year plus the current month |
| `econsim/help_text.py` | `HELP_SECTIONS` | the text of the in-game 'How to play' window |
| `econsim/gui.py` | `App` + one class per tab, `HelpWindow` | tkinter front end; never contains game rules |

Monthly loop (`Simulation.step`): events -> production -> household demand -> trade -> clearing -> profit & loss ->
price update -> investment -> government budget -> society -> money -> world drift.
To add a good or building, edit `data.py`. To add a country, add a `CountryDef` and its `Deposit`s.

## Population and politics (how it works)
- **Strata:** Upper (Aristocrats, Clergy, Merchants), Middle (Yeomen, Artisans, Officials), Lower (Peasants, Laborers, Soldiers).
  Their sizes shift with the jobs the economy offers, the laws, and your spending on administration and the military.
- **Income:** wages by the buildings they work in, rents and profits, tithes, public pay, relief, minus poll and consumption taxes.
- **Consumption:** each stratum buys its own basket (aristocrats: luxuries, spice, furs; peasants: grain, salt, timber).
- **SOL:** half "is my basket on the table", half real purchasing power. Each stratum *expects* a SOL that rises with
  technology and literacy. People inside a stratum vary; the share below expectations turns **radical**, the rest drift **loyalist**.
- **Stability** follows loyalists minus radicals. Below 12 for long enough, a revolt breaks out.
- **Laws:** 9 laws, 30 options, with era and literacy prerequisites. Proposing starts a 12-month bill; each month it passes with a chance
  set by influence-weighted (loyalists - radicals) plus the weighted stance of the strata. Passing a law cheers its backers and angers its
  opponents. The Franchise law changes who has influence.

## Interest groups
Eight groups: Landed Gentry, The Church, Mercantile League, Craft Guilds, The Court, Reformers, The Commons, The Army.
- **Popularity:** every profession backs a mix of groups (e.g. peasants: Commons 40%, Church 30%, Gentry 20%). That mix sets each group's
  starting popularity (the Commons start as the biggest group, with only ~4% of the power). Afterwards unhappy people drift toward groups
  that are unhappy with the laws in force, and happy people toward satisfied groups.
- **Power:** clout (wealth and organisation; the gentry and Church start strongest) x multipliers from the laws in force x popularity trend.
- **Laws limit power:** e.g. Free Peasantry cuts the Gentry by 40%, Religious Toleration halves the Church, Free Trade and Free Labor curb the Guilds,
  Parliamentary Taxation curbs the Court, Broad Franchise cuts the Gentry and Church. The Laws tab shows each option's power shifts before you propose it.
- **Bills:** monthly chance = base + 0.5 x (power-weighted loyalists - radicals) + 0.8 x (power-weighted wishes of the groups). A bill the powerful
  oppose needs either a very loyal population or a prior law that weakens its opponents.

## Saving progress to CSV
Press **Save CSV** at any time (time pauses while the dialog is open). The file has one row per year from the start up to now, plus a row for the
current month, and about 110 columns: population, GDP per capita, wages, unemployment, food, treasury, debt, income and spending, trade, stability,
loyalists and radicals, inflation, literacy, technology; every profession's people, SOL and radicals; every interest group's popularity and power;
goods prices; the law in force in each of the nine laws; and building levels. It is an export for spreadsheets and charts, not a loadable save.
Headless use: `from econsim.export import write_csv; write_csv(sim, "run.csv")`.
