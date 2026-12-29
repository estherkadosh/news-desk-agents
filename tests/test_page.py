"""The publisher's reply is parsed and validated, never sliced."""
import pytest

from page import PageError, build_page

LINK = "https://example.com/a"
RESEARCH = f"TOP HEADLINES: Title | Source | {LINK}"
GOOD = (f'<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8"><title>t</title></head>'
        f'<body><h1>h</h1><ul><li><a href="{LINK}">x</a></li></ul><p>text</p></body></html>')


# 1- Accepted
@pytest.mark.parametrize("raw", [GOOD, f"Sure! 3 < 5 and here it is:\n```html\n{GOOD}\n```\nEnjoy <3 >"])
def test_document_is_found_inside_noise(raw):
    html = build_page(raw, RESEARCH, "approved", 1, 2)
    assert html.startswith("<!DOCTYPE html>")
    assert "Sure!" not in html and "Enjoy" not in html


# 2- The exit is on the page
@pytest.mark.parametrize("exit_name, text", [("approved", "Editor approved this article after round 1 of 2."),
                                             ("round_limit", "WITHOUT editor approval")])
def test_exit_is_stamped(exit_name, text):
    html = build_page(GOOD, RESEARCH, exit_name, 1, 2)
    assert text in html and f'data-exit="{exit_name}"' in html


# 3- Rejected
@pytest.mark.parametrize("raw, problem", [
    ("<p>no document</p>", "found 0"),
    ("", "found 0"),
    (GOOD + GOOD, "found 2"),
    (GOOD.replace('dir="rtl"', ""), 'dir="rtl"'),
    (GOOD.replace('<meta charset="utf-8">', ""), "charset"),
    (GOOD.replace("<h1>h</h1>", ""), "headline"),
    (GOOD.replace("<p>text</p>", ""), "article text"),
    (GOOD.replace("<p>text</p>", "<p>text</p><script>x</script>"), "script"),
    (GOOD.replace("<h1>", '<h1 onclick="x()">'), "event handler"),
    (GOOD.replace(LINK, "https://invented.example/b"), "not in the research"),
])
def test_bad_pages_are_rejected(raw, problem):
    with pytest.raises(PageError, match=problem):
        build_page(raw, RESEARCH, "approved", 1, 2)
