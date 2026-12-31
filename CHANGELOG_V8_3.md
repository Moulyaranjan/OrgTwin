# V8.3
- Header on every page: Back, Forward, clickable breadcrumbs, searchable "Go to page" (`twin/nav.py`).
- Inputs, selections and filters are kept when you move between pages (`twin/state.py`).
- Browser refresh keeps the current page (`?page=` in the address).
- Warning before leaving CSV files chosen but not imported.
- No changes to calculations, database schema or dependencies.

## Results
57 tests pass (also from a fresh extraction). Headless Chromium, dark theme: Back, Forward, kept search term, refresh keeps page, no overflow at desktop or 420 px.

## Limitations
- Refresh clears history and unsaved inputs. The browser's own Back button does not step through OrgTwin pages.
- The selected tab, chosen upload files and scroll position are not kept. The twin's camera and playback position reset.
- Keeping inputs relies on a wrapper around Streamlit widgets, checked with the pinned 1.69.0; recheck after upgrading.
- Not checked by hand: every page, light theme appearance, breadcrumb and switcher clicks, upload warning, keyboard use.
