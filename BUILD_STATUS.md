# OrgTwin V4 build status (consolidated after integration audit)
"Tested" means automated tests; no one has checked the screens in a real browser.

| Feature | Status | How verified |
|---|---|---|
| Data, validation, SQLite dataset save | Working | unit tests (save button not clicked) |
| CSV import | Validation tested; **upload control untested** | unit tests |
| Overview, Explorer, Skill network, Optimiser, Talent mobility | Working | page load; engine tests |
| Scenario simulator | Working; save button and sliders not clicked | page load, engine tests |
| Comparison, Recovery workflow | Working; unticking recommendations not clicked | UI run |
| Assistant and scenario builder | Partial: rules only, limited phrasing | unit tests, one UI run |
| Recovery timeline, PDF | Working; PDF layout not visually checked | unit tests, page load |
| Strategies, hiring, costs, ranking, weight sliders | Working | unit and UI tests (3 of 6 sliders) |
| Saved scenarios: save, load, rename, delete, restart | Working; multi-select compare not clicked | UI test, separate-process test |
| Risk findings and factor scores | Working | unit tests, page load |
| CSV exports | Data round-trips for main tables; **download buttons not clicked** | unit tests |
| LLM API, FastAPI, AI-written insights, strategies in PDF | Not built | - |

## V5 (replaces the Overview row above)
| Feature | Status | How verified |
|---|---|---|
| 3D twin data, frames, hire and training timing | Working | unit tests |
| 3D rendering, rotation, play/pause, appearance | **Not visually checked** | figure builds; page loads |
| Command Centre, theme | Loads; **not visually checked** | page load |
| Employee profile in Explorer | Loads | page load |
| Node click selection, navigation regrouping, new lab controls (training capacity, recovery constraints), separate Projects and Reports pages | Not built | - |

## 3D rendering fix
Reported: blank 3D area in Chrome 159, Windows 11, AMD 740M. Figure data was valid (finite coordinates) and Plotly drew it in headless Chromium, so **the cause on that machine is unconfirmed and was not reproduced**.
Change: default renderer is now a canvas 3D view (`twin/canvas3d.py`, no WebGL); Plotly remains selectable; diagnostics and a 10-point WebGL test added; streamlit and plotly versions pinned.
Verified in headless Chromium with WebGL disabled: canvas draws, drag rotates, Play advances.
To check on the target machine: canvas visible, zoom, pan, hover, and whether the Plotly option and 10-point test draw.

## Version 6
41 tests pass. Headless Chromium with WebGL off: all 16 pages load without exceptions; twin draws and Play advances; horizontal overflow measured on desktop (not on AI Insights) and on the twin at 420 px only.
Not verified: Windows/AMD Chrome, mouse hover/zoom/full screen, orbit, animation smoothness, most pages' appearance.

## Version 7
47 tests pass (fake model and local stub server). Chat layout checked in headless Chromium with a stub; all 16 pages load.
NOT tested: any real LLM provider (no API key available), real conversation quality, copy button clicks, mobile layout.

## Version 8
48 automated tests pass. Headless Chromium, WebGL off: 17 pages load with no exceptions or horizontal overflow (desktop); dark/light switch; background animates.
Not verified: a real Windows/AMD browser, tablet layouts, frame rate and CPU use, keyboard-only use, contrast audit, reduced-motion behaviour in browser, download buttons, real LLM provider.

## Version 8.1
Background now uses Streamlit components v2 (`twin/background.js`); remaining pages restructured with intros, cards and tabs; click-to-isolate and label toggle in the twin; theme applied after render so page state is kept. Preferences and theme are per installation: on a shared server they affect all visitors.
Verified: 49 tests; headless Chromium with WebGL off, dark mode: background moves, 17 pages load, twin node selection works. Twin Play advances in a separate focused run (week 12 after 12 s). Light background moves. Not verified: light-mode page sweep, reduced motion and animation-off in browser; real hardware.

## Version 8.2
53 tests pass. Headless Chromium: node click and details in dark mode; Skill network and Learning Centre load in both themes without errors.
Not verified: light-mode appearance (screenshot failed), zoom/pan/Fit view and Isolate clicks, Windows hardware. Overlapping labels are possible when a selected skill has many holders.

## Version 8.3
57 tests pass. See CHANGELOG_V8_3.md for what was and was not verified.
