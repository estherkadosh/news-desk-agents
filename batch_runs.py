"""Run the news desk several times and count how each run ended. Real model calls: about a cent a run.

python batch_runs.py [RUNS]    writes output/exits.json (exits, rounds, tokens, cost; no article text)
"""
import datetime
import json
import os
import sys
import tempfile
import time
from pathlib import Path

from dotenv import load_dotenv

# 1- Config
PRICE = {"model": "gpt-6-luna", "input": 0.10, "output": 0.50, "unit": "USD per million tokens"}
BUDGET_USD = 2.50  # stop before this
EXITS_FILE = Path("output/exits.json")


def cost(prompt, completion):
    return (prompt * PRICE["input"] + completion * PRICE["output"]) / 1e6


# 2- Summary of a batch: the share of each exit and of approvals per round
def summarise(runs):
    done = [r for r in runs if r.get("exit")]
    exits = {e: sum(r["exit"] == e for r in done) for e in ("approved", "round_limit")}
    first = [r["reviews"][0] for r in done if r["reviews"]]
    return {"runs": len(done), "failed": len(runs) - len(done), "exits": exits,
            "approved_in_round_1": sum(x for x in (f["approved"] for f in first)),
            "approved_in_round_2": sum(1 for r in done if r["exit"] == "approved" and r["rounds"] == 2),
            "unreadable_reviews": sum(r["unreadable"] for r in done),
            "mean_rounds": round(sum(r["rounds"] for r in done) / len(done), 2) if done else None,
            "tokens": {"prompt": sum(r["prompt_tokens"] for r in runs), "completion": sum(r["completion_tokens"] for r in runs)},
            "usd": round(sum(r["usd"] for r in runs), 4)}


# 3- One run, with every crew's token use added up
def one_run(main, scratch):
    used = {"prompt": 0, "completion": 0}
    original = main.run_task

    def counted(agent, task):
        out = original(agent, task)
        u = getattr(out, "token_usage", None)
        used["prompt"] += getattr(u, "prompt_tokens", 0) or 0
        used["completion"] += getattr(u, "completion_tokens", 0) or 0
        return out

    main.run_task = counted
    main.OUTPUT_FILE, main.RUN_FILE = scratch / "page.html", scratch / "run.json"
    t0 = time.time()
    row = {"exit": None, "rounds": 0, "reviews": []}
    try:
        main.NewsFlow().kickoff()
        rec = json.loads(main.RUN_FILE.read_text(encoding="utf-8"))
        row = {"exit": rec["exit"], "rounds": rec["rounds"], "reviews": [{"round": x["round"], "approved": x["approved"]} for x in rec["reviews"]]}
        row["unreadable"] = any(x["notes"] == main.UNREADABLE for x in rec["reviews"])
    except Exception as exc:  # a failed run is counted, not hidden
        row["error"] = type(exc).__name__
    finally:
        main.run_task = original
    return row | {"seconds": round(time.time() - t0), "prompt_tokens": used["prompt"], "completion_tokens": used["completion"],
                  "usd": round(cost(used["prompt"], used["completion"]), 5)}


def main_batch(n):
    load_dotenv(os.environ.get("NEWS_DESK_ENV", ".env"))
    import main
    main.NewsFlow._skip_auto_memory = True  # the flow uses no memory; this also skips a compiled store some machines block
    runs = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(n):
            if sum(r["usd"] for r in runs) >= BUDGET_USD:
                break
            runs.append(one_run(main, Path(tmp)) | {"run": i + 1})
            print(f"run {i + 1}: {runs[-1].get('exit') or runs[-1].get('error')}, rounds {runs[-1]['rounds']}, ${runs[-1]['usd']}")
    out = {"date": datetime.date.today().isoformat(), "price": PRICE, "max_rounds": main.MAX_ROUNDS, "summary": summarise(runs), "runs": runs,
           "note": "Same-day runs pick from the same headlines, so they are not independent samples of news."}
    EXITS_FILE.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    return out


if __name__ == "__main__":
    print(json.dumps(main_batch(int(sys.argv[1]) if len(sys.argv) > 1 else 12)["summary"], indent=1))
