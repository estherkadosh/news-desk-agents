"""No model: the batch summary and the cost formula."""
import batch_runs as b


def test_cost_formula():
    assert b.cost(1_000_000, 0) == b.PRICE["input"] and b.cost(0, 1_000_000) == b.PRICE["output"]


def test_summary_counts_exits_and_failures():
    runs = [
        {"exit": "approved", "rounds": 1, "reviews": [{"round": 1, "approved": True}], "unreadable": False,
         "prompt_tokens": 10, "completion_tokens": 2, "usd": 0.1},
        {"exit": "round_limit", "rounds": 2, "reviews": [{"round": 1, "approved": False}, {"round": 2, "approved": False}], "unreadable": True,
         "prompt_tokens": 20, "completion_tokens": 4, "usd": 0.2},
        {"exit": None, "rounds": 0, "reviews": [], "error": "PageError", "prompt_tokens": 5, "completion_tokens": 1, "usd": 0.05},
    ]
    s = b.summarise(runs)
    assert s["runs"] == 2 and s["failed"] == 1 and s["exits"] == {"approved": 1, "round_limit": 1}
    assert s["approved_in_round_1"] == 1 and s["unreadable_reviews"] == 1 and s["usd"] == 0.35
