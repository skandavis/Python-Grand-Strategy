# Historical Economic Simulator (1337-1837) - pure Python

    python3 play.py              # GUI (needs tkinter; ships with most Python installs)
    python3 play.py --selftest   # headless: all 8 countries x 500 years, prints a summary

No third-party packages. On Debian/Ubuntu, if tkinter is missing: `sudo apt install python3-tk`.

## Using the GUI
Pick a country, press **Play** (or space). Speeds 1-5 (or keys 1-5): 1 month/sec, 3 months/sec,
1 year/sec, 3 years/sec, 10 years/sec. Time auto-pauses on revolts and bankruptcies.
Tabs: Overview (stats + charts), Markets, Buildings (queue, subsidies), Resources (deposits and what unlocks them),
Budget (taxes, spending), Trade (per-good tariffs), Laws, Finance (loans, debasement, foreign artisans), Event log.

## Code map (one concern per module)
| module | class | job |
|---|---|---|
| `econsim/data.py` | `GoodDef`, `BuildingDef`, `Deposit`, `CountryDef` | all static tables: goods, buildings, laws, countries |
| `econsim/util.py` | `Rng`, `EventLog`, `Clock` | helpers |
| `econsim/market.py` | `Market` | prices, household demand, trade, rationing |
| `econsim/economy.py` | `Economy`, `Building` | production, labour, wages, profits, private investment |
| `econsim/government.py` | `Government` | taxes, budget, debt, construction queue, laws; **all player actions** return `(ok, message)` |
| `econsim/society.py` | `Society` | population, literacy, technology, stability, revolts |
| `econsim/money.py` | `MoneySystem` | money supply, inflation, world price level |
| `econsim/events.py` | `Events` | harvests, plague, wars, deposit discoveries |
| `econsim/simulation.py` | `Simulation` | owns the subsystems, runs the monthly loop, exposes read-only views |
| `econsim/gui.py` | `App` + one class per tab | tkinter front end; never contains game rules |

Monthly loop (`Simulation.step`): events -> production -> household demand -> trade -> clearing -> profit & loss ->
price update -> investment -> government budget -> society -> money -> world drift.
To add a good or building, edit `data.py`. To add a country, add a `CountryDef` and its `Deposit`s.
