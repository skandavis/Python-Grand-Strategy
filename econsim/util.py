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
"""Small shared helpers: clamping, a seeded RNG wrapper, and an event log."""
import random
from collections import deque


def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


class Rng:
    """Seeded random source with the cheap bell-curve draw the model uses."""

    def __init__(self, seed):
        self._r = random.Random(seed)
        self.random = self._r.random

    def gauss(self):
        r = self.random
        return (r() + r() + r() + r() - 2.0) * 1.73  # ~N(0,1)


class EventLog:
    """Keeps the last N messages, plus a queue of messages the UI has not shown yet."""

    def __init__(self, keep=400):
        self.entries = deque(maxlen=keep)
        self._pending = []

    def add(self, text, level=0):
        """level: 0 normal, 1 highlighted, 2 crisis (the UI pauses)."""
        entry = (text, int(level))
        self.entries.append(entry)
        self._pending.append(entry)

    def drain(self):
        out, self._pending = self._pending, []
        return out


class Clock:
    """Absolute month counter."""
    END = 1838 * 12  # simulation ends after December 1837

    def __init__(self, year):
        self.t = year * 12

    @property
    def year(self):
        return self.t // 12

    @property
    def month(self):
        return self.t % 12

    @property
    def finished(self):
        return self.t >= self.END
