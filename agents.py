"""Four newsroom agents."""

from crewai import LLM, Agent

from tools import search_news, top_headlines


def make_llm():
    return LLM(model="gpt-6-luna", reasoning_effort="none", temperature=0)


def make_researcher():
    return Agent(
        role="News Researcher",
        goal="Find today's most widely covered story and collect verifiable facts with source links. Never invent news.",
        backstory="An experienced news researcher who cross-checks breaking stories against multiple outlets.",
        tools=[top_headlines, search_news], llm=make_llm(), verbose=True,
    )


def make_writer():
    return Agent(
        role="News Writer",
        goal="Write a clear, neutral Hebrew news article using only the supplied research notes.",
        backstory="A Hebrew-language reporter who values accuracy and accessible writing.",
        llm=make_llm(), verbose=True,
    )


def make_editor():
    return Agent(
        role="Copy Editor",
        goal="Check facts against research, correct minor language issues, and request revisions for unsupported claims.",
        backstory="A meticulous editor who protects factual accuracy and neutral tone.",
        llm=make_llm(), verbose=True,
    )


def make_publisher():
    return Agent(
        role="Web Publisher",
        goal="Produce one readable right-to-left HTML page with linked headlines and the final Hebrew article.",
        backstory="A web editor who publishes accessible, clean news pages.",
        llm=make_llm(), verbose=True,
    )
