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
"""Historical Economic Simulator (1337-1837).

    python fun_game.py              launch the GUI
    python fun_game.py --selftest   run every country headless for 500 years and print a summary
"""
import sys


def selftest():
    import time
    from econsim.data import COUNTRIES
    from econsim.simulation import Simulation
    for i, c in enumerate(COUNTRIES):
        t = time.perf_counter()
        sim = Simulation(i, 1)
        sim.advance(sim.clock.END - sim.clock.t)
        s = sim.snapshot()
        revolts = sum(1 for m, _ in sim.log.entries if "REVOLT" in m)
        top = max(sim.group_rows(), key=lambda g: g["power"])
        print(f"{c.name:15} {c.year}-{s['year']}  pop x{s['pop'] / c.pop:4.1f}  GDP/capita {s['gdp_pc']:4.0f}  "
              f"loyal {s['loyalists']:4.0%} radical {s['radicals']:4.0%}  revolts {revolts:2d}  "
              f"strongest group: {top['name']} ({top['power']:.0%})  ({time.perf_counter() - t:.2f}s)")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        from econsim.gui import run
        run()
