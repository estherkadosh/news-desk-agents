# News Desk - project rules

## Project
A CrewAI 1.15 project: four agents create a daily news page.
Files: tools.py (tools), agents.py (agents), tasks.py (tasks), main.py (flow + kickoff).

## Rules
- Python 3.12. All packages are already installed - do not install anything.
- Create only the files you are asked for. No extra files.
- Every agent uses: LLM(model="gpt-6-luna", reasoning_effort="none", temperature=0) from crewai.
- The OpenAI key is in .env and is loaded with python-dotenv in main.py.
- Code in English only, short comments, numbered sections: # 1-, # 2-, ...
