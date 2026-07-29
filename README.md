# CM Intelligence POC

A synthetic proof of concept for an executive Construction Management intelligence layer.

The goal is to demonstrate the experience described in the COO/CFO interview: executives should be able to ask questions across project, financial, schedule, design, trade-partner, and risk data and get an immediate answer.

## What is included

- 72 synthetic construction projects
- 5+ years of synthetic project history
- ~9 interconnected warehouse-style tables
- Embedded patterns in architect and subcontractor performance
- DuckDB semantic views
- Streamlit executive Q&A interface
- Preset COO/CFO questions
- Local intent routing that works without an LLM
- Optional free-form LLM-to-SQL mode

All firms, clients, projects, and performance data are fictional.

## Quick start

Python 3.10+ recommended.

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Then open the local Streamlit URL shown in the terminal.

## Streamlit Community Cloud

Deploy this repository directly and set the main file path to `app.py`.

## Optional free-form LLM mode

The core demo works without an API key.

For arbitrary natural-language questions, configure an OpenAI-compatible API using environment variables or Streamlit secrets:

```bash
OPENAI_API_KEY="..."
OPENAI_MODEL="your-model-name"
# Optional:
OPENAI_BASE_URL="https://..."
```

The app asks the model only to produce read-only DuckDB SELECT queries and blocks common write/DDL statements before execution.

## Best demo sequence

1. Which architects generate the most RFIs per $100M?
2. Which architects create the most RFI-related cost impact?
3. Which subcontractors create the most recurring issues?
4. Which active projects should leadership be paying attention to?
5. Which projects are experiencing the most margin erosion?
6. Where are GC/GR costs trending above budget?

The data is synthetic, but the interaction pattern is the target: warehouse + semantic model + natural-language access.
