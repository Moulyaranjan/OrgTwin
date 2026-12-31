# V8.2
- Skill Network (`twin/network.py`): all or one department, click or search, highlight, isolate, details, fit view.
- OrgTwin Learning Centre (`twin/learning.py`) replaces Settings; appearance options moved to the sidebar.
- `orgtwin.db` in the project root.

## Database
Tables: employees, skills, projects, requirements, scenarios. It ships with the synthetic sample and no saved scenarios (no earlier database was supplied).
The app loads its data from this file at startup. Missing tables are created; existing tables are never replaced at startup.
Importing CSVs changes the session only; "Save current data to SQLite" replaces the four data tables (saved scenarios are kept).
Scenarios belong to the dataset they were saved with. To keep earlier scenarios, replace this file with your old `orgtwin.db` before starting.
