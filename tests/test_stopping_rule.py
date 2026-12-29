"""The stopping rule against exact integration, enumeration, brute force and a seeded simulation."""
import json
from fractions import Fraction

import pytest

import stopping_rule as s


# 1- The chance of the next pass
def test_rule_of_succession_from_the_integrals():
    for r in range(12):
        assert s.beta_integral(1, r) / s.beta_integral(0, r) == Fraction(1, r + 2) == s.p_next(r)


def test_with_a_track_record():
    for a in range(5):
        for b in range(5):
            for r in range(5):
                exact = s.beta_integral(a + 1, b + r) / s.beta_integral(a, b + r)
                assert exact == s.p_next(r, a, b)


# 2- Rounds, handoffs and cost
def test_closed_forms_match_enumeration():
    for limit in range(1, 13):
        e = s.enumerate_loop(limit, h=4)
        assert e["rounds"] == s.expected_rounds(limit) == sum(Fraction(1, k) for k in range(1, limit + 1))
        assert e["handoff"] == s.share_at_limit(limit) == Fraction(1, limit + 1)
        assert e["cost"] == s.cost(limit, 4)
    for a, b in ((3, 1), (1, 3), (2, 2)):
        for limit in range(1, 9):
            assert s.enumerate_loop(limit, h=7, s=a, f=b)["cost"] == s.cost(limit, 7, s=a, f=b)


def costs_upto(n, h, c, a, b):
    """Cost of every limit 0..n, one round at a time."""
    out, reach, rounds = [], Fraction(1), Fraction(0)
    for limit in range(n + 1):
        out.append(c * rounds + h * reach)  # reach = chance that round limit + 1 would happen
        rounds += reach
        reach *= 1 - s.p_next(limit, a, b)
    return out


def test_best_limit_is_the_cheapest():
    for h in range(1, 30):
        for c in (1, 2, 3):
            for a, b in ((0, 0), (3, 1), (1, 3), (5, 0), (0, 5)):
                costs = costs_upto(s.best_limit(h, c, a, b) + 15, h, c, a, b)
                assert costs.index(min(costs)) == s.best_limit(h, c, a, b), (h, c, a, b)
    assert costs_upto(12, 4, 1, 0, 0)[1:] == [s.cost(n, 4) for n in range(1, 13)]


def test_no_ceiling_without_a_limit():
    assert s.expected_rounds(1000) > 7 > s.expected_rounds(500) > 6  # the harmonic sum keeps growing


# 3- The numbers on the page
def test_published_numbers():
    assert s.p_next(2) == Fraction(1, 4) and s.p_next(0) == Fraction(1, 2)
    assert s.best_limit(4) == 2 and s.best_limit(10) == 8
    assert [s.best_limit(4, s=a, f=b) for a, b in s.HISTORIES] == [2, 10, 2]
    want = {1: (1.00, .50, 3.00, 6.00), 2: (1.50, .33, 2.83, 4.83), 3: (1.83, .25, 2.83, 4.33),
            5: (2.28, .17, 2.95, 3.95), 8: (2.72, .11, 3.16, 3.83), 10: (2.93, .09, 3.29, 3.84)}
    for n, (r, p, c4, c10) in want.items():
        got = (s.expected_rounds(n), s.share_at_limit(n), s.cost(n, 4), s.cost(n, 10))
        assert [round(float(x), 2) for x in got] == [r, p, c4, c10], n


def test_simulation_agrees():
    for limit, h in ((2, 4), (8, 10)):
        sim = s.simulate(limit, h, draws=60_000)
        assert sim["rounds"] == pytest.approx(float(s.expected_rounds(limit)), abs=0.02)
        assert sim["handoff"] == pytest.approx(float(s.share_at_limit(limit)), abs=0.01)
    sim = s.simulate(3, 4, s=3, f=1, draws=60_000)
    assert sim["cost"] == pytest.approx(float(s.cost(3, 4, s=3, f=1)), abs=0.03)


def test_saved_results_match():
    saved = json.loads(s.OUT.read_text(encoding="utf-8"))
    fresh = s.results()
    for key in ("p_next", "table", "curve", "best_limit", "tied_best", "history"):
        assert saved[key] == fresh[key], key
