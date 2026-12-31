"""OrgTwin Learning Centre. Formulas describe the code in engine, recovery and strategy."""
import streamlit as st
from twin import data as D, recovery as R

GUIDE = {  # topic: (does, why, information, how, actions)
 "Overview": ("Summarises the organisation", "Shows where to look first", "Headcount, coverage, risk, resilience", "Read the cards, then the charts", "Open quick links and the tour"),
 "People & Skills": ("Searchable directory", "Find who can do what", "Roles, skills, workload, profiles", "Filter, then pick a person", "View profiles"),
 "Workforce Digital Twin": ("3D model of people, projects and skills", "See effects over weeks", "Node states and coverage", "Choose leavers and a strategy, press Play", "Rotate, zoom, filter, inspect"),
 "Skill Network": ("Map of skills, people and projects", "Spot dependence on few people", "Holders and requirements", "Choose a department, click a node", "Search, isolate, fit"),
 "Workforce Insights": ("Optimiser and talent mobility", "Use existing capacity", "Assignments, gaps, readiness", "Open a page in the group", "Download assignments"),
 "Risk Intelligence": ("Ranks exposed requirements", "Act before a gap hurts", "Findings and factor scores", "Read highest scores first", "Adjust weights, download"),
 "Simulations & Planning": ("Tests resignations, surges, new projects, strategies", "Compare before deciding", "Before and after figures", "Configure, run, review", "Save scenarios"),
 "Scenarios & Recovery": ("Recovery actions, timeline, saved scenarios", "Plan a response", "Coverage over time", "Load or configure a scenario", "Compare, rename, delete, PDF"),
 "Reports & Exports": ("Import and export data", "Share or reuse results", "CSV tables and SQLite", "Open Data and export", "Upload, download, save"),
 "OrgTwin AI": ("Chat about the workforce", "Ask in words", "Answers from engine tools; demo mode without a key", "Type a question", "New or clear chat")}

def metrics():
    weights = ", ".join(f"{v:g} {k.lower()}" for k, v in R.FACTORS.items())
    return [  # name, kind, meaning, formula and inputs, interpretation, limitation
     ("Workforce utilisation", "Calculated", "Share of capacity in use", "100 × (workload + committed assigned hours) / total weekly capacity", "Above 100% means overload", "An average can hide overloaded people"),
     ("Project coverage", "Calculated", "Required project hours staffed", "100 × covered hours / required hours (required minus open)", "Higher is better", "Uses optimiser assignments, not a real roster; disruption adds handover and relief work"),
     ("Skill coverage", "Calculated", "Requirements with someone qualified", "100 × requirements with ≥1 holder at minimum level / requirements", "Below 100% means a missing skill", "Ignores free time"),
     ("Skill scarcity", "Rule-based", "How few can meet a requirement", "1 / (1 + qualified holders)", "1 means nobody", "Counts people, not their availability"),
     ("Critical dependencies", "Calculated", "Reliance on one person", "Single-holder skills: skills held by exactly one person. At risk (twin): sole qualified holder of a requirement", "Cross-train these first", "Levels are self-contained data values"),
     ("Risk findings", "Rule-based", "Priority of a shortage", "Likelihood (0 holders 5, 1: 4, 2: 3, 3: 2, more: 1) × (project priority + 2 if short). High ≥12, Medium ≥6", "Larger is more urgent", "Not a probability"),
     ("Factor risk score", "Rule-based", "Weighted exposure, 0 to 100", f"100 × weighted mean of factors ({weights}) × (0.5 + 0.5 × priority / 3)", "Critical ≥60, High ≥45, Moderate ≥30", "Weights are judgement calls, not validated"),
     ("Mobility readiness", "Rule-based", "Skill overlap with a role", "100 × mean of min(level, 3)/3 over skills held by at least half of that role", "100% means level 3 in all", "Not proof of ability"),
     ("Workforce resilience", "Rule-based", "Combined robustness, 0 to 100", "100 × (0.4 × coverage + 0.3 × share of requirements with 3+ holders + 0.3 × share of staff within capacity)", "Compare scenarios, not organisations", "A composite index"),
     ("Recovery outcomes", "Simulation", "Coverage after chosen actions", f"Assignments solved by optimisation; training {R.TRAIN_H} h per level; trained or hired people ramp from 50% to 100%", "Hypothetical", "No guarantee of real results; costs are assumptions")]

DICTIONARY = {"employees": "One row per person. emp_id identifies them; capacity and workload are weekly hours; experience is years; training_eligible is true or false.",
    "skills": "One row per person and skill. emp_id links to employees; level is 1 to 5.",
    "projects": "One row per project. project_id identifies it; priority is 1 to 3, with 3 highest.",
    "requirements": "One row per project and skill. project_id links to projects; min_level is 1 to 5; hours is demand per week.",
    "scenarios": "Saved scenarios: name, configuration (JSON) and results (JSON)."}

HELP = [("Navigating OrgTwin", "Use the grouped sidebar; open a section to see its pages."), ("Changing themes", "Use Dark mode in the sidebar. Animation and motion options are under Appearance."),
    ("Using the Digital Twin", "Drag to rotate, scroll to zoom, click a node to isolate it, press Play."), ("Exploring the Skill Network", "Pick a department, then click or search. Fit view resets zoom."),
    ("Running simulations", "Open Scenario simulator, set changes and read the before and after table."), ("Saving scenarios", "Name the scenario and press Save. Names must be unique."),
    ("Comparing scenarios", "Open Comparison, or select several in Saved scenarios."), ("Exporting reports", "CSV buttons sit by tables; the PDF is in Recovery timeline and report."),
    ("Understanding simulated data", "The sample organisation is synthetic. Results are model outputs, not facts about real people.")]

def page():
    t1, t2, t3, t4, t5 = st.tabs(["Getting started", "Platform guide", "Metrics and methodology", "Data dictionary", "Help"])
    with t1:
        st.markdown("""#### What is OrgTwin?
A **workforce digital twin**: a data model of people, skills and project demand that you can change safely to see what might happen.

It helps with hidden dependencies, skill shortages, resignations, workload surges and recovery planning. It supports decisions; it does not make them.

#### Start in four steps
1. **Command Centre**: read the headline figures and take the tour (replay it from Appearance).
2. **Explorer** and **Skill network**: see who holds which skills.
3. **Risk intelligence**: find the most exposed requirements.
4. **Scenario simulator**: remove a person and see what changes.""")
    with t2:
        q = st.text_input("Search the guide").strip().lower()
        found = {k: v for k, v in GUIDE.items() if q in (k + " ".join(v)).lower()}
        if not found: st.info("No matching topic.")
        for name, values in found.items():
            with st.expander(name):
                for label, value in zip(["What it does", "Why it helps", "Information", "How to use", "Actions"], values): st.markdown(f"**{label}:** {value}")
    with t3:
        for name, kind, meaning, formula, reading, limit in metrics():
            with st.expander(f"{name} · {kind}"):
                st.markdown(f"**Meaning:** {meaning}\n\n**Calculation and inputs:** {formula}\n\n**Interpretation:** {reading}\n\n**Limitation:** {limit}")
    with t4:
        for table, text in DICTIONARY.items():
            with st.container(border=True):
                st.markdown(f"**{table}** · `{', '.join(D.COLUMNS.get(table, ['name','config','results']))}`\n\n{text}")
    with t5:
        for title, text in HELP:
            with st.expander(title): st.write(text)
