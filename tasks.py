"""Newsroom tasks and structured editorial review."""

from datetime import datetime

from crewai import Task
from pydantic import BaseModel

TODAY = datetime.now().strftime("%d/%m/%Y")


class Review(BaseModel):
    approved: bool
    notes: str
    article: str


def research_task(agent):
    return Task(
        description=(
            f"Today is {TODAY}. Use Top headlines to inspect current coverage. "
            "Select the ONE story covered by the most outlets, then use Search news "
            "to cross-check it. Include only sourced information. If either tool "
            "returns NO RESULTS, report the failure and do not invent facts."
        ),
        expected_output=(
            "TOP HEADLINES: 6 lines formatted title | source | link. "
            "MAIN STORY: chosen story and why it leads. "
            "KEY FACTS: 5-8 bullet points, each with a named source and link. "
            "If insufficient results exist, state this explicitly."
        ), agent=agent,
    )


def write_task(agent, research, draft, notes):
    return Task(
        description=(
            f"Research notes:\n{research}\n\nPrevious draft:\n{draft}\n\n"
            f"Editor notes:\n{notes}\n\nWrite a neutral Hebrew article using ONLY "
            "facts supported by the research. Include a headline and 3-4 short "
            "paragraphs (approximately 250 words). If editor notes are present, "
            "address every point. If no verified news exists, clearly explain that "
            "there is insufficient verified information rather than inventing an article."
        ),
        expected_output="A Hebrew headline followed by 3-4 short paragraphs, with no unsupported claims.",
        agent=agent,
    )


def edit_task(agent, research, article):
    return Task(
        description=(
            f"Research notes:\n{research}\n\nArticle:\n{article}\n\n"
            "Check every factual claim against the research. Check Hebrew grammar, "
            "clarity, and neutral tone. Correct minor language errors yourself. "
            "If a factual claim is unsupported, incorrect, or missing crucial "
            "context, set approved=false and give short actionable notes in English. "
            "Return the corrected article in article."
        ),
        expected_output="A structured Review with approved (bool), notes (str), and article (str).",
        agent=agent, output_pydantic=Review,
    )


def publish_task(agent, research, article, problems=()):
    fix = "\n\nYour previous page was rejected. Fix: " + "; ".join(problems) if problems else ""
    return Task(
        description=(
            f"Today is {TODAY}. Research (including top headline links):\n{research}\n\n"
            f"Final article:\n{article}\n\nCreate a single complete HTML document "
            "in Hebrew, with <!DOCTYPE html>, <html lang=\"he\" dir=\"rtl\">, "
            "<meta charset=\"utf-8\">, a dated header, six top headlines "
            "linked to their original URLs, and the final article. Use inline CSS "
            "only, no JavaScript, no images. Use only links that appear in the research, "
            f"copied exactly. Never invent missing links or facts.{fix}"
        ),
        expected_output="Only raw HTML starting with <!DOCTYPE html>, without Markdown fences.",
        agent=agent,
    )
