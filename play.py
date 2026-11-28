#!/usr/bin/env python3
"""Historical Economic Simulator (1337-1837).

    python3 play.py              launch the GUI
    python3 play.py --selftest   run every country headless for 500 years and print a summary
"""
import sys


def selftest():
    import time
    from econsim.data import COUNTRIES
    from econsim.simulation import Simulation
    for i, c in enumerate(COUNTRIES):
        t = time.perf_counter()
        sim = Simulation(i, 1)
        sim.advance(6000)
        s = sim.snapshot()
        print(f"{c.name:15} {c.year}-{s['year']}  pop x{s['pop'] / c.pop:4.1f}  GDP/capita index {s['gdp_pc']:4.0f}  "
              f"stability {s['stability']:3.0f}  ({time.perf_counter() - t:.2f}s)")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        from econsim.gui import run
        run()
