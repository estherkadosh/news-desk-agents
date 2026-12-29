# News Desk: a four-agent newsroom with an editor revision loop

[![ci](https://github.com/estherkadosh/news-desk-agents/actions/workflows/ci.yml/badge.svg)](https://github.com/estherkadosh/news-desk-agents/actions/workflows/ci.yml)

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
The loop stops on approval or on the round limit, and both the page and
`output/run.json` say which happened.

## Pipeline

```mermaid
flowchart LR
  R[Researcher: RSS tools only] --> W[Writer: notes only] --> E{Editor}
  E -->|approved| P[Publisher]
  E -->|not approved, rounds left| W
  E -->|round limit| P
  P --> V{Page valid?}
  V -->|no, once| P
  V -->|yes| O[Page, stamped with the exit]
  V -->|still no| X[Error, nothing written]
```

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
   last version, marked as not approved. The rule is one function, `next_step()`.
5. **Publish**: one complete RTL Hebrew HTML document with six linked headlines
   and the final article. `page.py` takes exactly one document out of the reply
   and rejects it if the language or direction is wrong, a tag or an event handler
   is not allowed, or a link is not in the research notes. The publisher gets one
   more try with the list of problems. The footer says how the run ended.

## A real run

2026-12-16, `gpt-6-luna`: the editor rejected both drafts, so the run ended at the
round limit. The page was published with the footer "Published at the round limit
(2) WITHOUT editor approval". The first version of this code returned "approved"
in that case too. That is one run, not a measurement of how often it happens.

## Twelve real runs

`python batch_runs.py 12` runs the whole desk again and again and writes `output/exits.json`: the exit, rounds, tokens
and cost of each run, never the article text. On 2026-12-29, with `gpt-6-luna` and live feeds:

| Exit | Runs |
|---|---:|
| Approved in round 1 | 0 |
| Approved in round 2 | 0 |
| Round limit, published as not approved | 12 |

- All 12 runs stopped at the round limit (95% Wilson interval 76% to 100%). The editor approved none of the
  24 drafts it read (interval 0% to 14%). No verdict was unreadable and no run failed.
- The batch used 284,467 prompt and 73,463 completion tokens: 0.065 USD in all,
  about 0.005 USD a run at 0.10 / 0.50 USD per million tokens.
- Same-day runs pick from the same headlines, so they are not independent samples of news.
- What it means: with this editor prompt, the second round never earns its cost. The page labels make that visible;
  without them all twelve pages would have looked approved.
- The script turns off CrewAI's automatic flow memory, which this flow never uses (`_skip_auto_memory`).

## When to stop the loop

`stopping_rule.py` asks how many rounds the review loop deserves. A round passes with chance p, the same in every
round. With nothing known about the writer and editor in advance, every p from 0 to 1 is equally likely, and each
rejection is evidence about p (Laplace's rule of succession):

- After R rejections the next round passes with chance 1 / (R + 2): 1 in 2 before the first round, 1 in 4 after two rejections.
- With c per round and h for handing the draft to a person, a limit L costs C(L) = c·(1 + 1/2 + … + 1/L) + h / (L + 1).
- One more round pays while h / (L + 2) > c, so the best limit is L* = ⌈h/c⌉ − 2, never below 0. Ties go to the shorter limit.
- With s passes and f failures from earlier loops: P = (s + 1) / (s + f + 2 + R) and L* = ⌈(s + 1)·h/c⌉ − s − f − 2.

| Limit | Expected rounds | Reach the limit | Cost, person = 4 rounds | Cost, person = 10 rounds |
|---:|---:|---:|---:|---:|
| 1 | 1.00 | 50% | 3.00 | 6.00 |
| 2 | 1.50 | 33% | **2.83** | 4.83 |
| 3 | 1.83 | 25% | 2.83 | 4.33 |
| 5 | 2.28 | 17% | 2.95 | 3.95 |
| 8 | 2.72 | 11% | 3.16 | **3.83** |
| 10 | 2.93 | 9% | 3.29 | 3.84 |

Without a limit the expected number of rounds has no ceiling: the harmonic sum keeps growing. With h = 4, a history of
three passes and one failure moves the best limit from 2 to 10; one pass and three failures leave it at 2.
The rule assumes that the chance does not change between rounds. A writer that learns from the notes would deserve more rounds.

`python stopping_rule.py` writes `output/stopping_rule.json`. `tests/test_stopping_rule.py` checks the closed forms
against exact integration, every possible ending of the loop, a search over limits and a seeded simulation.

## Files

| File | Role |
|---|---|
| `batch_runs.py` | Runs the desk several times and counts exits, tokens and cost. |
| `stopping_rule.py` | The best round limit from the price of a person, with exact checks. |
| `main.py` | The flow: research, write, review loop, publish. |
| `agents.py` | The four agent definitions and their LLM settings. |
| `tasks.py` | The four task prompts and the `Review` schema. |
| `page.py` | Extracts and validates the page, adds the footer. |
| `tools.py` | Google News RSS: top headlines and a 24-hour keyword search. |
| `app.py` | Optional Streamlit interface that runs the flow and previews the page. |
| `CLAUDE.md` | The build rules the code was written against. |
| `SETUP_HE.md` | The Hebrew run guide handed to students, environment and all. |
| `output/` | Generated page and run record (not committed). |

## Run

```bash
pip install -r requirements.txt
cp .env.example .env          # add OPENAI_API_KEY

python tools.py               # check the RSS connection before spending model calls
python main.py                # writes output/news_page.html and output/run.json
streamlit run app.py          # the same run, in the browser
```

`tools.py` can be run on its own: it prints the current headlines and one
search, so a broken connection or a changed feed is caught before a run.

Tests need no key: `pip install -r requirements-dev.txt`, `pytest`.

## Design notes

- **Structured review, not prose.** `output_pydantic=Review` means the routing
  decision reads a boolean and a string, not a sentence that has to be parsed
  out of a paragraph.
- **Routing is tested without a model.** `tests/test_flow.py` runs the real flow
  with fake agents through every exit: approved, revised, round limit, unreadable
  review, invalid page.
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
- The page check proves that links come from the research notes. It does not
  prove that the article is true.
- One run costs roughly a dozen model calls across four agents, and the run is
  not reproducible: the story changes with the day's news.
- Publishing writes a local HTML file only; there is no deployment step.
