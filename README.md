# HR People Analytics Platform

A Streamlit dashboard for workforce analytics at a Baltic logistics company. It tracks the
full employee lifecycle — headcount, attrition, headcount vs. budget (BvA), onboarding,
time-to-hire — and generates AI workforce insights via the OpenAI API.

## Features

- **6 live KPIs** — headcount, 90-day attrition, avg time-to-hire, onboarding completion, avg gross salary, 30-day exits.
- **Headcount & Attrition** — headcount trend, monthly attrition rate, headcount by department, exit-reason mix.
- **Headcount vs Budget (BvA)** — per-department variance with ±5% flagging and a per-department trend line.
- **Lifecycle Tracking** — onboarding completion, time-to-hire vs. target, new-hire trend, tenure distribution, and compensation analysis.
- **Flight Risk** — rule-based employee risk scoring (tenure, onboarding, department attrition) with a high-risk watch list.
- **Location View** — headcount and attrition by Baltic location, department breakdown.
- **Export & AI Insights** — multi-sheet Excel export and 3 AI-generated, actionable people insights.

## Screenshots

**Dashboard overview** — 6 live KPIs, headcount trend, attrition rate, and tenure distribution

![Dashboard overview](screenshots/01-overview.png)

**Flight Risk** — rule-based employee risk scoring with department breakdown

![Flight Risk](screenshots/04-flight-risk.png)

**Headcount vs Budget (BvA)** — per-department variance with ±5% flagging

![Headcount vs Budget](screenshots/02-bva.png)

**Lifecycle & Compensation** — onboarding, time-to-hire, salary distribution, and pay vs. tenure

![Lifecycle and compensation](screenshots/03-lifecycle-compensation.png)

*(Screenshots update after each deploy)*

## Tech stack

Python · Streamlit · pandas · NumPy · Plotly · openpyxl · OpenAI

## Quickstart

```bash
pip install -r requirements.txt
python generate_data.py      # writes synthetic data to data/
streamlit run app.py
```

Then open http://localhost:8501.

## Data

`generate_data.py` produces synthetic employee and budget data (no real PII). The app
regenerates it automatically on first run if `data/` is missing.

## Deploy

Deploys free on [Streamlit Community Cloud](https://share.streamlit.io) — point it at this
repo and `app.py`. The AI Insights tab takes an OpenAI API key entered at runtime in the UI.
