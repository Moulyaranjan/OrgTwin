# Integration audit

## Architecture and dependencies
`app.py` (V1/V2 pages, navigation) -> `twin/ui.py` (assistant, timeline, strategy, saved pages).
`data` -> `engine` (allocation, rules, base simulation) -> `recovery` (disruption pipeline, MILP, factor risk) -> `assistant`, `timeline`, `strategy`; `store` (SQLite scenarios).
Libraries: streamlit, pandas, numpy, plotly, networkx, scipy, sqlalchemy, reportlab, pytest.

## Problems and fixes
- Pages gave different numbers for one scenario -> disruption pages use `recovery.prepare`.
- Scenarios lost on restart / two stores -> one SQLite store with a dataset fingerprint.
- Training 10 h vs 40 h per level -> one constant, 40.
- Duplicated resilience, ramp and factor weights -> one definition each. `ui_v3`/`ui_v4` merged.
- Timeline crashed with no recommendations -> fixed.
- Training beyond the horizon cost nothing -> charged.
- Imports accepted priority 5, levels 9, duplicates, empty tables -> rejected.
- Database path depended on the launch folder -> fixed to the project folder. Saves made elsewhere by older versions are not migrated.

## Tests performed
Full suite on Python 3.11 and 3.12 (see final run); multiple resignations, new project, surge, training, hiring delay, weights, restart, PDF, invalid and empty data. Server started on 3.11 (HTTP 200, no warnings in startup log). pyflakes clean.

## Known limitations
- Overview shows a best-case allocation of current data; disruption pages keep existing assignments.
- Recovery workflow is an end state (training complete); use the timeline for delays.
- "Recovery weeks" can be low simply because little is recovered. Delay cost dominates totals; all rates are invented. Salaries excluded.
- Hires are charged even if they arrive after the horizon. Allocation is not re-optimised weekly.
- Loading a saved scenario restores the disruption, not hiring inputs, costs or weights.
- The builder recognises IDs like E002 only.
- `data.load_db` and `engine.compare` are used by tests only and kept. `engine.metrics` and `recovery.state_metrics` still compute similar figures separately.
- Package versions are not pinned.

## Genuinely working / not implemented
See the table in BUILD_STATUS.md.

## V5 architecture
`ui_twin` (theme, Command Centre, twin page) -> `twin3d` -> `strategy` schedule. No new dependencies.
