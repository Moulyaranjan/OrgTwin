# V6: interface redesign
Shared design system (`twin/design.py`): dark theme, glass panels, page headers, grouped icon sidebar, KPI cards. Rebuilt canvas twin (`twin/canvas3d.py`): department clusters, auto-fit, glow, animated changes, orbit, full screen. Algorithms and data structures are unchanged from V5.
Run: `pip install -r requirements.txt && streamlit run app.py`. Test: `python -m pytest`.
To keep V5 saved scenarios, copy `orgtwin.db` from the V5 folder into this one.
