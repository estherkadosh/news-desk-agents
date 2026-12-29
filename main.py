"""News Desk: research, write, review with a bounded loop, publish a validated page."""
import json
from pathlib import Path

from crewai import Crew
from crewai.flow.flow import Flow, listen, or_, router, start
from dotenv import load_dotenv

from agents import make_editor, make_publisher, make_researcher, make_writer
from page import PageError, build_page
from tasks import Review, edit_task, publish_task, research_task, write_task

# 1- Config
load_dotenv()
MAX_ROUNDS = 2
PUBLISH_ATTEMPTS = 2
OUTPUT_FILE = Path("output/news_page.html")
RUN_FILE = Path("output/run.json")
UNREADABLE = "The editor's answer could not be read."


# 2- Helpers
def run_task(agent, task):
    return Crew(agents=[agent], tasks=[task], verbose=False).kickoff()


def next_step(approved, round_number, limit=MAX_ROUNDS):
    """The whole routing rule: approved, revise, or round_limit."""
    if approved:
        return "approved"
    return "round_limit" if round_number >= limit else "revise"


# 3- Flow
class NewsFlow(Flow):
    @start()
    def research(self):
        print("[1] Researcher: searching today's news...")
        agent = make_researcher()
        self.state.update(research=run_task(agent, research_task(agent)).raw, article="", notes="", round=0,
                          exit=None, reviews=[])

    @listen(or_(research, "revise"))
    def write(self):
        self.state["round"] += 1
        print(f"[2] Writer: round {self.state['round']}...")
        agent = make_writer()
        task = write_task(agent, self.state["research"], self.state["article"], self.state["notes"])
        self.state["article"] = run_task(agent, task).raw

    @router(write)
    def review(self):
        print("[3] Editor: checking the article...")
        agent = make_editor()
        try:
            result = run_task(agent, edit_task(agent, self.state["research"], self.state["article"])).pydantic
        except Exception as exc:
            print(f"editor call failed: {type(exc).__name__}")
            result = None
        review = result or Review(approved=False, notes=UNREADABLE, article="")
        if review.article:
            self.state["article"] = review.article
        self.state["notes"] = review.notes
        self.state["reviews"].append({"round": self.state["round"], "approved": review.approved, "notes": review.notes})
        step = next_step(review.approved, self.state["round"])
        if step != "revise":
            self.state["exit"] = step
        print(f"-> {step}")
        return step

    @listen(or_("approved", "round_limit"))
    def publish(self):
        print("[4] Publisher: building the page...")
        agent, problems = make_publisher(), []
        for _ in range(PUBLISH_ATTEMPTS):
            raw = run_task(agent, publish_task(agent, self.state["research"], self.state["article"], problems)).raw
            try:
                html = build_page(raw, self.state["research"], self.state["exit"], self.state["round"], MAX_ROUNDS)
                break
            except PageError as exc:
                problems = exc.problems
                print(f"page rejected: {exc}")
        else:
            raise PageError(problems)
        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT_FILE.write_text(html, encoding="utf-8")
        record = {"exit": self.state["exit"], "rounds": self.state["round"], "max_rounds": MAX_ROUNDS,
                  "reviews": self.state["reviews"]}
        RUN_FILE.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"Done: {OUTPUT_FILE} (exit: {self.state['exit']}, rounds: {self.state['round']})")
        return str(OUTPUT_FILE)


if __name__ == "__main__":
    NewsFlow().kickoff()
