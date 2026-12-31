# Assistant architecture
Question -> keyword intent rules (`twin/assistant.py`) -> existing analytics -> templated text and evidence table.
No LLM or API key is used, so no API integration exists yet. The parser only builds `remove`, `attrition_pct`, `surge_dept`, `surge_pct` and `new_project`; it never runs code or edits records.
"Critical" people: ranked by sum of 1/holders over required skills they qualify for.
Unusual wording may be misread, so check the interpreted scenario.

## V7 (replaces the rule-based page; the old statement that no LLM exists no longer applies)
`chat_ui` -> `chat` (history, up to 6 tool rounds) -> `llm` (HTTPS, 60 s timeout) and `tools` (read-only calls into engine, recovery, strategy, store).
The last 20 messages are resent each turn; earlier tool results are not, so follow-ups may recalculate. Failed turns are not resent. History lasts for the browser session.
Privacy: employee names are not included by tools; IDs, departments, workloads, saved scenarios and whatever you type are sent to the provider.
No tool writes data. The model is instructed to use only tool figures, but its wording is not automatically verified.
`assistant.py` remains for the scenario builder and demo mode.
