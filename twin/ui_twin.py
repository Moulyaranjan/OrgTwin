"""Theme, Command Centre, 3D twin page and employee profile."""
import math
import pandas as pd, plotly.express as px, plotly.graph_objects as go, streamlit as st
import streamlit.components.v1 as components
from twin import engine as E, recovery as R, strategy as S, store, twin3d, canvas3d, design, prefs

def profile(d, emp):
    x = d["employees"].set_index("emp_id").loc[emp]
    s = d["skills"][d["skills"].emp_id == emp]
    plan = E.optimise(d)[0]; mine = plan[plan.emp_id == emp]
    st.markdown(f"**{emp} · {x.role}**, {x.department}. Workload {x.workload} of {x.capacity} h, {int(mine.hours.sum())} h of project work assigned.")
    st.dataframe(s[["skill","level"]], hide_index=True)
    if len(mine): st.dataframe(mine[["project_id","skill","hours"]], hide_index=True)
    reasons = [f"Only qualified person for {q.skill} on {q.project_id}" for q in d["requirements"].itertuples()
               if list(d["skills"][(d["skills"].skill == q.skill) & (d["skills"].level >= q.min_level)].emp_id) == [emp]]
    if x.workload > x.capacity: reasons.append("Workload is above capacity")
    st.write("Risk reasons: " + ("; ".join(reasons) if reasons else "none under the current rules."))

def command(d):
    plan, gaps = E.optimise(d); m = R.state_metrics(d, plan)
    crit = gaps[gaps.project_id.map(d["projects"].set_index("project_id").priority) == 3]
    values = {"Employees": len(d["employees"]), "Projects": len(d["projects"]), "Skills": d["skills"].skill.nunique(),
        "Skill shortages": int(gaps[gaps.shortfall > .05].skill.nunique()), "Utilisation %": m["Workload utilisation %"],
        "Coverage %": m["Project coverage %"], "Critical coverage %": round(100*crit.covered.sum()/crit.hours.sum(), 1) if len(crit) else 100.0,
        "Risk (0-100)": float(S.risk_scores(d, plan)["Organisation"].loc["score","value"]), "Saved scenarios": len(store.scenarios(d))}
    e = d["employees"]
    sole = {ids.iloc[0] for q in d["requirements"].itertuples()
            if len(ids := d["skills"][(d["skills"].skill == q.skill) & (d["skills"].level >= q.min_level)].emp_id) == 1}
    at_risk = len(sole | set(e[e.workload > e.capacity].emp_id))
    design.cards([("Total employees", values["Employees"], f"{values['Skills']} distinct skills", "#38bdf8"),
        ("Active projects", values["Projects"], f"{values['Saved scenarios']} saved scenarios", "#818cf8"),
        ("Critical coverage", f"{values['Critical coverage %']}%", "priority 3 hours covered", "#22d3ee"),
        ("Workforce risk", values["Risk (0-100)"], "mean score out of 100", "#f43f5e"),
        ("Project coverage", f"{values['Coverage %']}%", f"{values['Skill shortages']} skills short", "#a78bfa"),
        ("Employees at risk", at_risk, "over capacity or sole skill holder", "#fb923c"),
        ("Resilience", m["Resilience"], "0 to 100, rule-based", "#10b981"),
        ("Workforce capacity", f"{int(e.capacity.sum()):,} h", f"{values['Utilisation %']}% utilised per week", "#2dd4bf")])
    e = d["employees"]
    a, b = st.columns(2)
    a.plotly_chart(px.pie(e, names="department", hole=.6, title="Workforce distribution"))
    b.plotly_chart(px.bar(d["skills"].groupby("skill").emp_id.nunique().sort_values(), orientation="h", title="People per skill"))
    a.plotly_chart(px.histogram(e, x="workload", color="department", title="Employee workload (hours)"))
    b.plotly_chart(px.pie(R.advanced_risks(d), names="category", hole=.6, title="Requirement risk categories"))
    st.plotly_chart(px.bar(gaps, x="project_id", y=["covered","shortfall"], title="Project hours: covered and short"))

@st.cache_data(show_spinner="Running simulation")
def _sim(d, cfg, strategy, hires):
    return twin3d.simulate(d, cfg, strategy, hires)

def digital_twin(d):
    with st.expander("How to read this model"):
        st.write("Dots are people, diamonds are projects, hexagons are skills. Lines show optimiser assignments, skills and project needs. Colour shows state. Press Play to watch weeks of recovery; drag to rotate. It is a simulation, not live tracking.")
    ids = list(d["employees"].emp_id)
    saved = st.session_state.get("scenario", {})
    cfg = {**saved, "remove": st.multiselect("Employees leaving", ids, [i for i in saved.get("remove", []) if i in ids])}
    a, b, c = st.container(border=True).columns(3)
    strategy = a.selectbox("Recovery strategy", list(S.STRATEGIES), 4)
    skill = b.selectbox("Skill for simulated hires", sorted(d["requirements"].skill.unique()))
    count = c.number_input("Number of hires", 0, 5, 1)
    hires = [dict(skill=skill, level=3, count=count, cost=150000, recruit_weeks=8, onboard_weeks=4, hours=30)]
    with st.expander("Filters and playback"):
        dept = st.multiselect("Departments", sorted(d["employees"].department.unique()))
        proj = st.multiselect("Projects", list(d["projects"].project_id))
        sk = st.multiselect("Skills", sorted(d["skills"].skill.unique()))
        show = st.multiselect("Connections", ["Assignments","Skills","Requirements"], ["Assignments","Skills","Requirements"])
        speed = st.select_slider("Milliseconds per step", [300, 600, 900, 1500, 2500], 900)
    sim = _sim(d, cfg, strategy, hires)
    st.markdown(" ".join(f"<span style='color:{v}'>●</span> {k}" for k, v in twin3d.COLORS.items()), unsafe_allow_html=True)
    renderer = st.radio("3D renderer", ["Canvas (no WebGL)", "Plotly (WebGL)"], horizontal=True)
    fig = twin3d.figure(sim, dept, proj, sk, show, speed)
    if renderer.startswith("Canvas"):
        page = canvas3d.html(fig, speed, twin3d.labels(sim), twin3d.COLORS, light=prefs.load()["theme"] == "light")
        if hasattr(st, "iframe"): st.iframe(page, height=870)
        else: components.html(page, height=870)
    else:
        if prefs.load()["theme"] == "light": fig.update_layout(paper_bgcolor="#fff", scene_bgcolor="#fff", font_color="#172033")
        st.plotly_chart(fig, config={"displaylogo": False})
    with st.expander("3D diagnostics"):
        nodes = {t.name: len(t.x) for t in fig.data if t.mode != "lines"}
        links = {t.name: len(t.x)//3 for t in fig.data if t.mode == "lines"}
        bad = sum(not math.isfinite(v) for t in fig.data for v in [*t.x, *t.y, *t.z] if v is not None)
        st.json({"nodes": nodes, "connections": links, "traces": len(fig.data), "frames": len(fig.frames), "non-finite coordinates": bad})
        if st.checkbox("Show 10-point Plotly WebGL test"):
            st.plotly_chart(go.Figure(go.Scatter3d(x=list(range(10)), y=[i*i for i in range(10)], z=list(range(10)), mode="markers")), key="webgl_test")
    res = sim["result"]
    for col, k in zip(st.columns(4), ["Project coverage %","Critical coverage %","Recovery weeks","Estimated cost"]): col.metric(k + (" ₹" if "cost" in k else ""), res[k])
    st.subheader("Inspect")
    labels = [f["label"] for f in sim["frames"]]
    f = sim["frames"][labels.index(st.select_slider("Moment", labels, labels[-1]))]
    everyone = sim["everyone"]
    emp = st.selectbox("Employee", list(everyone["employees"].emp_id))
    st.write(f"State: **{f['state'].get(emp, 'Not yet hired')}**, load {f['load'].get(emp, 0)} h")
    st.write("Skills at this moment: " + (", ".join(sorted(k for i, k in f["skills"] if i == emp)) or "none"))
    st.dataframe(pd.DataFrame([e for e in f["edges"] if e[0] == emp], columns=["emp_id","project_id","hours"]), hide_index=True)
    st.dataframe(pd.DataFrame({"project": list(f["projects"]), "coverage %": list(f["projects"].values())}), hide_index=True)
