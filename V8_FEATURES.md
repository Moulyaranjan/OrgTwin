# V8: interface upgrade
- Grouped navigation (`twin/nav.py`), breadcrumbs, step hints.
- Light and dark themes, animated 3D-projected network background (canvas, no WebGL), motion settings (`twin/design.py`).
- Welcome, 8-step tour, people filters, recommended actions, Settings (`twin/pages.py`).
- Preferences saved in `preferences.json` (`twin/prefs.py`).
Engines, database, scenario, recovery, report and AI code are unchanged.
Run: `pip install -r requirements.txt && streamlit run app.py`. Test: `python -m pytest`.

## Limits
Theme and preferences are per installation, not per visitor: on a shared server one person's switch affects everyone. Redesign is mainly the shell and styling; several planning, recovery and report pages keep their V7 layouts. No new report previews or page-specific 3D visualisations.
