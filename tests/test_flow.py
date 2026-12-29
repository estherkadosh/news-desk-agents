"""Routing through the real CrewAI flow, with fake agents and no model calls."""
import json
from types import SimpleNamespace

import pytest

import main
from page import PageError
from tasks import Review
from tests.test_page import GOOD, RESEARCH


def run_flow(monkeypatch, tmp_path, reviews, pages=(GOOD,)):
    """reviews: one per round. An exception in the list is raised by the editor."""
    reviews, pages, calls = list(reviews), list(pages), []

    def fake_run(agent, task):
        calls.append(task)
        if task == "research":
            return SimpleNamespace(raw=RESEARCH)
        if task == "write":
            return SimpleNamespace(raw=f"draft {calls.count('write')}")
        if task == "edit":
            item = reviews.pop(0)
            if isinstance(item, Exception):
                raise item
            return SimpleNamespace(pydantic=item)
        return SimpleNamespace(raw=pages.pop(0))

    for name in ("researcher", "writer", "editor", "publisher"):
        monkeypatch.setattr(main, f"make_{name}", lambda: None)
    for name in ("research", "write", "edit", "publish"):
        monkeypatch.setattr(main, f"{name}_task", lambda *args, _name=name: _name)
    monkeypatch.setattr(main, "run_task", fake_run)
    monkeypatch.setattr(main, "OUTPUT_FILE", tmp_path / "page.html")
    monkeypatch.setattr(main, "RUN_FILE", tmp_path / "run.json")
    main.NewsFlow().kickoff()
    return calls, json.loads((tmp_path / "run.json").read_text(encoding="utf-8")), (tmp_path / "page.html").read_text(encoding="utf-8")


YES = Review(approved=True, notes="", article="final")
NO = Review(approved=False, notes="fix the number", article="")


# 1- The rule
@pytest.mark.parametrize("approved, number, step", [(True, 1, "approved"), (True, 2, "approved"),
                                                    (False, 1, "revise"), (False, 2, "round_limit")])
def test_next_step(approved, number, step):
    assert main.next_step(approved, number, 2) == step


# 2- Approved at once
def test_approved(monkeypatch, tmp_path):
    calls, run, page = run_flow(monkeypatch, tmp_path, [YES])
    assert calls == ["research", "write", "edit", "publish"]
    assert (run["exit"], run["rounds"]) == ("approved", 1)
    assert "approved this article after round 1" in page


# 3- Revised, then approved
def test_revised(monkeypatch, tmp_path):
    calls, run, page = run_flow(monkeypatch, tmp_path, [NO, YES])
    assert calls.count("write") == 2
    assert (run["exit"], run["rounds"]) == ("approved", 2)
    assert run["reviews"][0]["notes"] == "fix the number"


# 4- Round limit: published, and the page says it was not approved
def test_round_limit(monkeypatch, tmp_path):
    calls, run, page = run_flow(monkeypatch, tmp_path, [NO, NO])
    assert calls.count("write") == 2
    assert (run["exit"], run["rounds"]) == ("round_limit", 2)
    assert "WITHOUT editor approval" in page


# 5- Editor failure counts as not approved
def test_unreadable_editor(monkeypatch, tmp_path):
    _, run, _ = run_flow(monkeypatch, tmp_path, [RuntimeError("boom"), YES])
    assert run["reviews"][0] == {"round": 1, "approved": False, "notes": main.UNREADABLE}


# 6- A bad page is retried once, then nothing is written
def test_page_is_retried(monkeypatch, tmp_path):
    calls, _, _ = run_flow(monkeypatch, tmp_path, [YES], pages=["<p>oops</p>", GOOD])
    assert calls.count("publish") == 2


def test_bad_page_is_never_written(monkeypatch, tmp_path):
    with pytest.raises(PageError):
        run_flow(monkeypatch, tmp_path, [YES], pages=["<p>oops</p>", "<p>oops</p>"])
    assert not (tmp_path / "page.html").exists()
