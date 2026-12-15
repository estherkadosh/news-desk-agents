"""Parse and validate the publisher's reply. Nothing unvalidated is written to disk."""
import re

from bs4 import BeautifulSoup

# 1- Config
ALLOWED_TAGS = {
    "html", "head", "meta", "title", "style", "body", "header", "main", "footer", "section", "article", "nav",
    "div", "span", "p", "h1", "h2", "h3", "h4", "ul", "ol", "li", "a", "time", "strong", "em", "b", "i", "br", "hr",
    "small", "blockquote",
}
EXIT_LABELS = {
    "approved": "Editor approved this article after round {round} of {limit}.",
    "round_limit": "Published at the round limit ({limit}) WITHOUT editor approval.",
}


class PageError(ValueError):
    """The reply is not a page we are willing to publish."""

    def __init__(self, problems):
        self.problems = problems
        super().__init__("; ".join(problems))


# 2- Links the researcher really returned
def links_in(research):
    return {u.rstrip(").,;]") for u in re.findall(r"https?://[^\s|<>\"']+", research)}


# 3- Find one complete document in the reply
def extract_document(raw):
    found = re.findall(r"(?is)<!doctype html.*?</html\s*>", raw or "")
    if len(found) != 1:
        raise PageError([f"expected one complete HTML document, found {len(found)}"])
    return found[0]


# 4- Validate
def find_problems(soup, allowed_links):
    problems = []
    html = soup.find("html")
    if html.get("lang") != "he" or html.get("dir") != "rtl":
        problems.append('<html> must have lang="he" and dir="rtl"')
    if not soup.find("meta", charset=re.compile("^utf-?8$", re.I)):
        problems.append("missing <meta charset=utf-8>")
    if not soup.find(["h1", "h2"]):
        problems.append("missing headline")
    if not any(p.get_text(strip=True) for p in soup.find_all("p")):
        problems.append("missing article text")
    extra = sorted({t.name for t in soup.find_all(True)} - ALLOWED_TAGS)
    if extra:
        problems.append(f"tags not allowed: {', '.join(extra)}")
    if any(a.lower().startswith("on") for t in soup.find_all(True) for a in t.attrs):
        problems.append("event handler attributes are not allowed")
    invented = [a.get("href", "") for a in soup.find_all("a") if a.get("href", "") not in allowed_links]
    if invented:
        problems.append(f"{len(invented)} link(s) are not in the research notes: {', '.join(invented[:3])}")
    if not soup.find("a"):
        problems.append("no headline links")
    return problems


# 5- Stamp which exit was taken
def add_exit_note(soup, exit_name, round_number, limit):
    note = soup.new_tag("p", attrs={"dir": "ltr", "lang": "en", "data-exit": exit_name})
    note.string = EXIT_LABELS[exit_name].format(round=round_number, limit=limit)
    footer = soup.new_tag("footer")
    footer.append(note)
    soup.body.append(footer)


def build_page(raw, research, exit_name, round_number, limit):
    """Return validated HTML, or raise PageError with every problem found."""
    soup = BeautifulSoup(extract_document(raw), "html.parser")
    if not soup.body:
        raise PageError(["missing <body>"])
    problems = find_problems(soup, links_in(research))
    if problems:
        raise PageError(problems)
    add_exit_note(soup, exit_name, round_number, limit)
    return str(soup)
