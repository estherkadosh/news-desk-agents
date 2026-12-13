# News Desk: a four-agent newsroom with an editor revision loop

Four CrewAI agents research today's news, write a Hebrew article, review it, and
publish a single right-to-left HTML page. The editor can correct the draft or
send it back to the writer, for up to two rounds.

I designed and built this exercise for the agent module I teach at the Hebrew
University Hi-Tech Academy: the four-agent structure, the task contracts, the
build rules in `CLAUDE.md`, the prompts students work from, and this solution.

## Problem

A single prompt that says "write me today's news" produces confident text with
invented facts. The interesting part of this project is the control structure
around the model: a researcher that may only use tool output, a writer that may
only use the research notes, an editor that checks every claim against those
notes and returns a structured verdict, and a publisher that assembles the page.
The loop stops on approval or on the round limit, and the run says which
happened.

## Pipeline

`main.py` is a CrewAI `Flow` that carries the research notes, the current
draft, the editor's notes and the round number in `self.state`:

1. **Research** — `top_headlines` and `search_news` read Google News RSS
   (`when:1d`). The agent picks the story covered by the most outlets, then
   cross-checks it, and lists 5-8 facts with a named source and link each. If a
   tool returns nothing it reports the failure instead of inventing news.
2. **Write** — a neutral Hebrew article, headline plus 3-4 short paragraphs,
   from the research notes only. On a revision round the previous draft and the
   editor's notes are passed in, so the writer fixes specific points instead of
   rewriting blind.
3. **Review** — the editor returns `Review(approved, notes, article)` through
   `output_pydantic`. It corrects minor language errors itself and returns the
   corrected article; an unsupported factual claim sets `approved=False` with
   short actionable notes in English. If the model returns no parsable object,
   the flow treats the draft as unapproved rather than crashing.
4. **Route** — approved: publish. Not approved and rounds remain: back to the
   writer with the notes. Round limit (`MAX_ROUNDS = 2`) reached: publish the
   last version.
5. **Publish** — one complete RTL Hebrew HTML document (`<html lang="he"
   dir="rtl">`, inline CSS, no JavaScript) with a dated header, six linked
   headlines and the final article, written to `output/news_page.html`.

## Files

| File | Role |
|---|---|
| `main.py` | The flow: research, write, review loop, publish. |
| `agents.py` | The four agent definitions and their LLM settings. |
| `tasks.py` | The four task prompts and the `Review` schema. |
| `tools.py` | Google News RSS: top headlines and a 24-hour keyword search. |
| `app.py` | Optional Streamlit interface that runs the flow and previews the page. |
| `CLAUDE.md` | The build rules the code was written against. |
| `SETUP_HE.md` | The Hebrew run guide handed to students, environment and all. |
| `output/news_page.html` | Generated page (not committed). |

## Run

```bash
pip install -r requirements.txt
cp .env.example .env          # add OPENAI_API_KEY

python tools.py               # check the RSS connection before spending model calls
python main.py                # writes output/news_page.html
streamlit run app.py          # the same run, in the browser
```

`tools.py` can be run on its own: it prints the current headlines and one
search, so a broken connection or a changed feed is caught before a run.

## Design notes

- **Structured review, not prose.** `output_pydantic=Review` means the routing
  decision reads a boolean and a string, not a sentence that has to be parsed
  out of a paragraph.
- **A bounded loop.** `MAX_ROUNDS` caps the writer/editor exchange, so a
  disagreement between two models cannot run up the bill. The state also records
  which exit was taken, so "published after two rounds" is visible in the output.
- **Separation of duties.** The researcher only reports what the tools returned,
  the writer only uses the notes, and the editor only judges against the notes.
  Each task's `expected_output` is a shape, not an adjective, which is what
  keeps the four prompts from collapsing into one.
- **A failure path that does not crash the run.** An unparsable review becomes an
  unapproved draft with a fixed note, so one bad model reply does not throw away
  the research and the draft.

## Limitations

- Google News RSS is an unofficial feed. Headline format and availability can
  change, and the tool reports `NO RESULTS` rather than retrying.
- The editor's approval is a model judgment, not fact checking. A wrong claim
  that also appears in the research notes will pass.
- The publisher's output is sliced from the first `<` to the last `>` in the
  model's reply. It works, but a reply with stray angle brackets before the
  document would corrupt the page; a marker or a parse step would be sturdier.
- One run costs roughly a dozen model calls across four agents, and the run is
  not reproducible: the story changes with the day's news.
- Publishing writes a local HTML file only; there is no deployment step.
