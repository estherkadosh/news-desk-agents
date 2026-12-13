"""News Desk CrewAI Flow."""

from pathlib import Path

from dotenv import load_dotenv
from crewai import Crew
from crewai.flow.flow import Flow, start, listen, router, or_

from agents import make_researcher, make_writer, make_editor, make_publisher
from tasks import Review, research_task, write_task, edit_task, publish_task

load_dotenv()
MAX_ROUNDS = 2
OUTPUT_FILE = Path("output/news_page.html")


def run_task(agent, task):
    return Crew(agents=[agent], tasks=[task], verbose=False).kickoff()


class NewsFlow(Flow):
    @start()
    def research(self):
        print("[1] Researcher: searching today's news...")
        self.state["research"] = run_task(make_researcher(), research_task(make_researcher())).raw
        self.state["article"] = ""
        self.state["notes"] = ""
        self.state["round"] = 0
        return self.state["research"]

    @listen(or_(research, "revise"))
    def write(self):
        self.state["round"] += 1
        print(f"[2] Writer: round {self.state['round']}...")
        agent = make_writer()
        task = write_task(agent, self.state["research"], self.state["article"], self.state["notes"])
        self.state["article"] = run_task(agent, task).raw
        return self.state["article"]

    @router(write)
    def review(self):
        print("[3] Editor: checking the article...")
        agent = make_editor()
        try:
            result = run_task(agent, edit_task(agent, self.state["research"], self.state["article"]))
            review = result.pydantic or Review(
                approved=False, notes="The editor's answer could not be read.", article=""
            )
        except Exception:
            review = Review(approved=False, notes="The editor's answer could not be read.", article="")
        if review.article:
            self.state["article"] = review.article
        if review.approved:
            print("APPROVED")
            return "approved"
        if self.state["round"] >= MAX_ROUNDS:
            print("max rounds reached, publishing the last version")
            return "approved"
        self.state["notes"] = review.notes
        print(f"back to the writer: {review.notes}")
        return "revise"

    @listen("approved")
    def publish(self):
        print("[4] Publisher: building the page...")
        agent = make_publisher()
        result = run_task(agent, publish_task(agent, self.state["research"], self.state["article"]))
        raw = result.raw
        first, last = raw.find("<"), raw.rfind(">")
        if first < 0 or last < first:
            raise ValueError("Publisher did not return valid HTML text")
        html = raw[first:last + 1]
        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT_FILE.write_text(html, encoding="utf-8")
        print(f"Done: {OUTPUT_FILE}")
        return str(OUTPUT_FILE)


if __name__ == "__main__":
    NewsFlow().kickoff()
