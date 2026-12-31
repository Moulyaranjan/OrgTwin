# OrgTwin: workforce digital twin
Simulate workforce changes and see the effect on coverage, workload and risk. **All default data is simulated.**

## Run (Python 3.11+)
    python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    streamlit run app.py
    python -m pytest

## Layout
- `twin/data.py`: synthetic data, CSV validation, SQLite
- `twin/engine.py`: optimiser, risk, simulation, mobility, graph
- `app.py`: Streamlit pages
- `tests/`, `sample_data/` (employees, skills, projects, requirements; hours are weekly, levels 1-5, priority 3 is highest)

## Method and assumptions
- **Project demand** is extra hours on top of each person's existing workload. Free hours = capacity - workload, never below 0.
- **Optimiser:** maximise sum of (priority + 0.01 x level) x assigned hours, subject to free hours and required hours. Optimal only for this model.
- **Risk:** likelihood by qualified holders (0:5, 1:4, 2:3, 3:2, more:1) x (priority, +2 if short). High >= 12, Medium >= 6. Heuristic, not a forecast.
- **Resilience:** 40% project coverage + 30% requirements with 3+ qualified people + 30% staff not overloaded.
- **Attrition:** random with a fixed seed, so results repeat. Departed people's workload is not automatically reassigned.
- **Mobility:** readiness is skill overlap with the role's common skills.

## Limitations and next steps
No FastAPI, LLM or question answering, PDF report, or automatic workload redistribution yet.

## Screenshots
Add after running locally.

## Version 2
Adds `twin/recovery.py` (redistribution, factor risk, recovery comparison), the **Recovery workflow** page and `tests/test_recovery.py`. See `METHODOLOGY.md`.
Limits: training time does not use capacity or delay work; handover uses one skill per leaver; resignations are chosen by name in this workflow (random attrition only through a saved scenario).

## Version 3
See V3_FEATURES.md and AI_ARCHITECTURE.md. Run: `pip install -r requirements.txt && streamlit run app.py`.

## Version 4
See V4_FEATURES.md. Run: `streamlit run app.py`. Saved scenarios live in orgtwin.db.

## Version 5
See V5_FEATURES.md. Install: `pip install -r requirements.txt`. Run: `streamlit run app.py`. Test: `python -m pytest`.

## Version 6
See V6_FEATURES.md.

## Version 7
Conversational assistant: see V7_FEATURES.md for API key setup. No new Python packages.

## Version 8
See V8_FEATURES.md.

## Version 8.2
Install: `pip install -r requirements.txt`. Run: `streamlit run app.py`. Test: `python -m pytest`. See V8_2_FEATURES.md for database behaviour.

## Version 8.3
See CHANGELOG_V8_3.md.
