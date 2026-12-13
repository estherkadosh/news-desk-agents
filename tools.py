"""Google News RSS tools."""

from urllib.parse import quote_plus

import feedparser
from crewai.tools import tool

EDITION = "hl=en-US&gl=US&ceid=US:en"


def _read_feed(url: str, limit: int) -> str:
    feed = feedparser.parse(url)
    lines = []
    for item in feed.entries[:limit]:
        source = item.get("source", {})
        source_name = source.get("title", "Unknown") if isinstance(source, dict) else getattr(source, "title", "Unknown")
        lines.append(f"- {item.get('title', 'Untitled')} | {source_name} | {item.get('published', 'Unknown')} | {item.get('link', '')}")
    return "\n".join(lines) if lines else "NO RESULTS: check the internet connection or try other keywords."


@tool("Top headlines")
def top_headlines() -> str:
    """Read today's leading headlines before selecting a news story."""
    return _read_feed(f"https://news.google.com/rss?{EDITION}", 15)


@tool("Search news")
def search_news(query: str) -> str:
    """Search the last 24 hours of news to verify a chosen story."""
    encoded = quote_plus(f"{query} when:1d")
    return _read_feed(f"https://news.google.com/rss/search?q={encoded}&{EDITION}", 10)


if __name__ == "__main__":
    print(top_headlines.run())
    print(search_news.run(query="artificial intelligence"))
