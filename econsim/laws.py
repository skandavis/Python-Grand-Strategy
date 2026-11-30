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
"""LawBook: which option of each law is in force, and the combined economic effects."""
from .data import LAWS, NLAWS, MULT_KEYS, ADD_KEYS, STRATUM_KEYS, EXTRA_LAWS


class LawBook:
    def __init__(self, country):
        self.current = list(country.laws) + list(EXTRA_LAWS.get(country.name, (0,) * (NLAWS - len(country.laws))))
        self.fx = {}
        self.recompute()

    def recompute(self):
        fx = {k: 1.0 for k in MULT_KEYS}
        fx.update({k: 0.0 for k in ADD_KEYS})
        fx["tariff_cap"] = 1.0
        for law, opt in enumerate(self.current):
            for k, v in (LAWS[law].options[opt].fx or {}).items():
                if k in MULT_KEYS:
                    fx[k] *= v
                elif k == "tariff_cap":
                    fx[k] = min(fx[k], v)
                else:
                    fx[k] += v
        self.fx = fx

    def option(self, law):
        return LAWS[law].options[self.current[law]]

    def set(self, law, option):
        self.current[law] = option
        self.recompute()

    def stance(self, law, option, stratum):
        """Stance of a stratum (index) toward an option of a law."""
        return (LAWS[law].options[option].st or {}).get(STRATUM_KEYS[stratum], 0.0)

    def stance_total(self, stratum):
        """Sum of a stratum's feelings about every law currently in force."""
        return sum(self.stance(l, o, stratum) for l, o in enumerate(self.current))
