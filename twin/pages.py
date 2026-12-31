"""Welcome and tour, people directory, recommended actions and settings."""
import streamlit as st
from twin import engine as E, recovery as R, prefs, nav, ui_twin

TOUR = [("Command Centre", "Overview: headline figures and recommended actions."), ("Explorer", "People & Skills: search people and open profiles."),
    ("Digital Twin", "A 3D model of people, projects and skills that plays through a scenario."), ("Risk intelligence", "Insights: ranked, rule-based risk."),
    ("Scenario simulator", "Simulations: test resignations, surges and new projects."), ("Recovery workflow", "Recovery: choose actions and compare."),
    ("Data and export", "Reports: import and export data."), ("AI Insights", "OrgTwin AI: ask questions about the workforce.")]

def welcome():
    saved = prefs.load()
    st.markdown("### Welcome to OrgTwin\nUnderstand your workforce. Discover hidden risks. Explore future scenarios. Make better workforce decisions.")
    actions = [("Explore your organisation", "Explorer"), ("Discover workforce risks", "Risk intelligence"),
               ("Run your first simulation", "Scenario simulator"), ("Explore workforce intelligence", "AI Insights")]
    for col, (label, page) in zip(st.columns(4), actions): col.button(label, on_click=nav.go, args=(page,), use_container_width=True)
    if saved["tour_done"]: return
    i = st.session_state.setdefault("tour", 0)
    with st.container(border=True):
        page, text = TOUR[i]
        st.markdown(f"**Quick tour {i+1} of {len(TOUR)}.** {text}")
        a, b, c, e = st.columns(4)
        a.button("Back", disabled=i == 0, on_click=lambda: st.session_state.update(tour=i-1))
        if b.button("Next" if i < len(TOUR)-1 else "Finish"):
            if i < len(TOUR)-1: st.session_state.tour = i+1
            else: prefs.save(tour_done=True)
            st.rerun()
        c.button("Open this page", on_click=nav.go, args=(page,))
        if e.button("Skip tour"): prefs.save(tour_done=True); st.rerun()

def actions(d):
    st.subheader("Recommended actions")
    st.caption("From rule-based risk scores on current data. A person should review each one.")
    for r in R.advanced_risks(d).head(3).to_dict("records"):
        verb = "Plan hiring or training for" if r["holders"] == 0 else "Cross-train a backup for" if r["holders"] == 1 else "Review capacity for"
        st.markdown(f"- **{verb} {r['item']}** ({r['department']}): {r['holders']} qualified, risk {r['score']}/100.")

def people(d):
    e, s = d["employees"], d["skills"]
    plan = E.optimise(d)[0]
    a, b, c = st.columns(3)
    text = a.text_input("Search by name or ID").strip().lower()
    dept = b.multiselect("Departments", sorted(e.department.unique()))
    role = c.multiselect("Roles", sorted(e.role.unique()))
    a, b, c = st.columns(3)
    skill = a.multiselect("Skills", sorted(s.skill.unique()))
    project = b.multiselect("Projects (optimiser assignments)", list(d["projects"].project_id))
    low, high = c.slider("Weekly workload (hours)", 0, int(max(e.workload.max(), 1)), (0, int(max(e.workload.max(), 1))))
    keep = e.workload.between(low, high)
    if text: keep &= (e.name.str.lower().str.contains(text, regex=False) | e.emp_id.str.lower().str.contains(text, regex=False))
    if dept: keep &= e.department.isin(dept)
    if role: keep &= e.role.isin(role)
    if skill: keep &= e.emp_id.isin(s[s.skill.isin(skill)].emp_id)
    if project: keep &= e.emp_id.isin(plan[plan.project_id.isin(project)].emp_id)
    found = e[keep]
    st.caption(f"{len(found)} of {len(e)} people")
    st.dataframe(found[["name","role","department","experience","workload","capacity","emp_id"]], hide_index=True)
    if len(found):
        st.subheader("Profile")
        names = dict(zip(found.emp_id, found.name))
        ui_twin.profile(d, st.selectbox("Person", list(names), format_func=lambda i: f"{names[i]} · {i}"))
    with st.expander("Skill coverage and projects"):
        st.dataframe(s.groupby("skill").agg(holders=("emp_id","nunique"), mean_level=("level","mean")).sort_values("holders"))
        st.dataframe(d["projects"], hide_index=True)

def _store(name): prefs.save(**{name: st.session_state["pref_" + name]})

def _replay():
    prefs.save(tour_done=False); st.session_state.tour = 0; nav.go("Command Centre")

def appearance():
    saved = prefs.load()
    with st.sidebar.popover("Appearance", icon=":material/tune:", use_container_width=True):
        for name, label in [("animation", "Animated background"), ("reduced_motion", "Reduce motion"), ("expand_nav", "Keep all navigation sections open")]:
            st.toggle(label, saved[name], key="pref_" + name, on_change=_store, args=(name,))
        st.button("Replay guided tour", on_click=_replay)
