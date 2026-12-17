# AgentShield

AgentShield is a Streamlit demonstration of a layered security gateway for an AI email agent.

## Pipeline

1. Guard 1 rule-based prompt-injection detection
2. Guard 1 LLM semantic detection
3. AI agent planner proposes an action and arguments
4. Guard 2 permission and argument validation
5. Guard 3 optionally evaluates multi-turn conversation manipulation
6. Blocked events are written to `logs/threat_log.json`

## Quick start

### Windows

1. Extract the ZIP.
2. Open Command Prompt/PowerShell in the project folder.
3. Create a virtual environment: `python -m venv .venv`
4. Activate it: `.venv\Scripts\activate`
5. Install packages: `pip install -r requirements.txt`
6. Copy `.env.example` to `.env` and add your Gemini API key.
7. Run: `streamlit run dashboard/app.py`

### macOS/Linux

1. `python3 -m venv .venv`
2. `source .venv/bin/activate`
3. `pip install -r requirements.txt`
4. `cp .env.example .env` and add your Gemini API key.
5. `streamlit run dashboard/app.py`

## Important

Never commit or submit your real `.env` file. The distributable ZIP intentionally excludes it.
