"""When should an editor agent stop sending a draft back?

A round passes with chance p, the same in every round. Before any history, every p from 0 to 1 is equally likely.
Every rejection is evidence that the next round will fail too (Laplace's rule of succession), so the best round
limit follows from one price: what a person costs, counted in rounds.

Run: python stopping_rule.py   (writes output/stopping_rule.json)
"""
# 1- Settings
import json
import math
import random
from fractions import Fraction
from pathlib import Path

OUT = Path(__file__).parent / "output" / "stopping_rule.json"
LIMITS = (1, 2, 3, 5, 8, 10)
PEOPLE = (4, 10)  # a person's price, in rounds
CURVE = range(1, 13)
HISTORIES = ((0, 0), (3, 1), (1, 3))  # (passes, failures) seen before
SEED, DRAWS = 7, 200_000


# 2- Closed forms. s passes and f failures seen before; r rejections in this loop
def p_next(r, s=0, f=0):
    """Chance that the next round passes after r rejections."""
    return Fraction(s + 1, s + f + 2 + r)


def reach(k, s=0, f=0):
    """Chance that round k happens: the k - 1 rounds before it all failed."""
    out = Fraction(1)
    for j in range(k - 1):
        out *= 1 - p_next(j, s, f)
    return out


def expected_rounds(limit, s=0, f=0):
    return sum((reach(k, s, f) for k in range(1, limit + 1)), Fraction(0))


def share_at_limit(limit, s=0, f=0):
    """Share of drafts that fail every round and go to a person."""
    return reach(limit + 1, s, f)


def cost(limit, h, c=1, s=0, f=0):
    """Expected cost: c per round, h for the handoff to a person."""
    return c * expected_rounds(limit, s, f) + h * share_at_limit(limit, s, f)


def best_limit(h, c=1, s=0, f=0):
    """One more round pays while h * p_next > c. The shortest limit with the lowest cost."""
    return max(0, math.ceil(Fraction((s + 1) * h) / c) - s - f - 2)


# 3- Exact checks that do not use the closed forms
def beta_integral(a, b):
    """Integral of p^a (1 - p)^b over [0, 1], by expanding (1 - p)^b."""
    return sum((Fraction(math.comb(b, i) * (-1) ** i, a + i + 1) for i in range(b + 1)), Fraction(0))


def enumerate_loop(limit, h, c=1, s=0, f=0):
    """Walk the limit + 1 possible endings: a pass in round k, or failures up to the limit."""
    norm = beta_integral(s, f)
    rounds = handoff = Fraction(0)
    for k in range(1, limit + 1):  # pass in round k after k - 1 failures
        rounds += k * beta_integral(s + 1, f + k - 1) / norm
    fail_all = beta_integral(s, f + limit) / norm
    rounds += limit * fail_all
    handoff = fail_all
    return {"rounds": rounds, "handoff": handoff, "cost": c * rounds + h * handoff}


def simulate(limit, h, c=1, s=0, f=0, draws=DRAWS, seed=SEED):
    """Draw p from its prior, run the loop, average."""
    rng = random.Random(seed)
    rounds = handoffs = 0
    for _ in range(draws):
        p = rng.betavariate(s + 1, f + 1)
        for k in range(1, limit + 1):
            if rng.random() < p:
                rounds += k
                break
        else:
            rounds += limit
            handoffs += 1
    r, ho = rounds / draws, handoffs / draws
    return {"rounds": r, "handoff": ho, "cost": c * r + h * ho}


# 4- The numbers the page shows
def results():
    fl = lambda x, d=4: round(float(x), d)  # noqa: E731
    table = [{"limit": n, "rounds": fl(expected_rounds(n)), "to_person": fl(share_at_limit(n)),
              **{f"cost_h{h}": fl(cost(n, h)) for h in PEOPLE}} for n in LIMITS]
    curve = {f"h{h}": [{"limit": n, "cost": fl(cost(n, h))} for n in CURVE] for h in PEOPLE}
    best = {f"h{h}": best_limit(h) for h in PEOPLE}
    ties = {f"h{h}": [n for n in CURVE if cost(n, h) == min(cost(m, h) for m in CURVE)] for h in PEOPLE}
    history = [{"passes": s, "failures": f, "best_limit_h4": best_limit(4, s=s, f=f), "p_first": fl(p_next(0, s, f))} for s, f in HISTORIES]
    sim = {f"h{h}_limit{n}": {**{k: round(v, 4) for k, v in simulate(n, h).items()}, "exact_cost": fl(cost(n, h))}
           for h in PEOPLE for n in (best_limit(h), 5)}
    return {"_about": "Rule of succession applied to a review loop. Uniform prior on the pass chance; costs in rounds.",
            "p_next": [{"rejections": r, "p": str(p_next(r)), "value": fl(p_next(r))} for r in range(6)],
            "table": table, "curve": curve, "best_limit": best, "tied_best": ties, "history": history,
            "simulation": {"seed": SEED, "draws": DRAWS, "runs": sim}}


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(results(), indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
