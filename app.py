import json
import networkx as nx, pandas as pd, plotly.express as px, plotly.graph_objects as go, streamlit as st
from twin import data as D, engine as E, recovery as R, store, ui, ui_twin, design, prefs, nav, pages, network, learning, state

st.set_page_config(page_title="OrgTwin", layout="wide")
if "data" not in st.session_state:
    st.session_state.data, problem = store.load_data()
    if problem: st.warning(problem)
d = st.session_state.data
e, s, p = d["employees"], d["skills"], d["projects"]
state.install()
nav.init()
saved = prefs.load()
dark = st.sidebar.toggle("Dark mode", saved["theme"] == "dark")
if dark != (saved["theme"] == "dark"): saved = prefs.save(theme="dark" if dark else "light")
pages.appearance()
page = nav.sidebar(saved["expand_nav"])
st.sidebar.caption("Simulated data by default. Decision support only; a person reviews every action.")
design.apply(saved)
nav.bar(page)
design.header(page)
st.query_params["page"] = page

def csv_button(df, name):
    st.download_button(f"Download {name}.csv", df.to_csv(index=False), f"{name}.csv", "text/csv")

if page == "Command Centre":
    pages.welcome()
    ui_twin.command(d)
    pages.actions(d)
elif page == "Digital Twin": ui_twin.digital_twin(d)
elif page == "Explorer": pages.people(d)
elif page == "Skill network": network.page(d)
elif page == "Scenario simulator":
    left, right = st.columns([1, 2])
    with left.container(border=True):
        st.markdown('**Configure the disruption**')
        name = st.text_input("Scenario name", "Scenario 1")
        remove = st.multiselect("Resignations", e.emp_id)
        pct = st.slider("Random attrition %", 0, 50, 0)
        dept = st.selectbox("Surge department", ["None"] + sorted(e.department.unique()))
        surge = st.slider("Workload increase %", 0, 100, 20)
        new = None
        if st.checkbox("Add a new project"):
            pname = st.text_input("Project name", "New project")
            pdept = st.selectbox("Owning department", sorted(e.department.unique()))
            sk = st.multiselect("Required skills", sorted(s.skill.unique()))
            lvl = st.slider("Minimum level", 1, 5, 3); hrs = st.number_input("Hours per skill", 1, 500, 30)
            pri = st.slider("Priority (3 is highest)", 1, 3, 2)
            if sk: new = dict(name=pname, department=pdept, priority=pri, requirements=[[k, lvl, hrs] for k in sk])
    cfg = dict(remove=remove, attrition_pct=pct, surge_dept=None if dept=="None" else dept, surge_pct=surge, new_project=new)
    base_plan, scen, kept = R.prepare(d, cfg)
    with right:
        st.caption("Hiring freeze applies: only existing people can fill gaps.")
        before_m, after_m = R.state_metrics(d, base_plan), R.state_metrics(scen, kept)
        t = pd.DataFrame([{"metric": k, "baseline": v, "scenario": after_m[k], "difference": round(after_m[k]-v, 1)} for k, v in before_m.items()])
        st.plotly_chart(px.bar(t, x="metric", y=["baseline","scenario"], barmode="group"))
        st.dataframe(t, hide_index=True)
        lost = sorted(set(s.skill) - set(scen["skills"].skill))
        if lost: st.error("Skills lost entirely: " + ", ".join(lost))
        key = ["project","department","skill","risk"]
        before = set(map(tuple, E.risks(d)[key].values))
        after = E.risks(scen, R.open_demand(scen, kept).rename(columns={"open": "shortfall"}))
        fresh = after[[tuple(x) not in before for x in after[key].values]]
        st.subheader("New risks and recommended actions")
        st.dataframe(fresh, hide_index=True)
        if st.button("Save scenario"):
            try: store.save_scenario(name, cfg, d); st.success(f"Saved {name}")
            except ValueError as ex: st.error(str(ex))
        st.download_button("Download configuration", json.dumps(cfg, indent=2), "scenario.json")
        csv_button(t, "scenario_results")
elif page == "Optimiser":
    a, gaps = E.optimise(d)
    st.caption("Linear programme (SciPy HiGHS): maximise priority-weighted covered hours, within each person's free hours and each requirement. Optimal for this model only.")
    design.cards([("Assigned hours", round(a.hours.sum()), "per week", "#38bdf8"), ("People used", a.emp_id.nunique(), "have new work", "#818cf8"),
        ("Unfilled hours", round(gaps.shortfall.sum()), "no free qualified capacity", "#f43f5e")])
    t1, t2, t3 = st.tabs(["Assignments", "Coverage and shortages", "Utilisation"])
    with t1: st.dataframe(a, hide_index=True); csv_button(a, "assignments")
    with t2:
        st.subheader("Coverage and remaining shortages"); st.dataframe(gaps, hide_index=True)
    with t3:
        u = e[["emp_id","capacity","workload"]].copy()
        u["after"] = u.workload + u.emp_id.map(a.groupby("emp_id").hours.sum()).fillna(0)
        st.metric("Utilisation after assignment %", round(100*u.after.sum()/u.capacity.sum(),1), round(100*(u.after.sum()-u.workload.sum())/u.capacity.sum(),1))
        st.dataframe(u, hide_index=True)
elif page == "Talent mobility":
    role = st.selectbox("Target role", sorted(e.role.unique()))
    m = E.mobility(d, role)
    if m.empty: st.info("No one outside this role shares its core skills.")
    else:
        design.cards([("Candidates shown", len(m), role, "#38bdf8"), ("Best readiness", f"{m['readiness %'].max()}%", "skill overlap", "#2dd4bf")])
        st.plotly_chart(px.bar(m, x="readiness %", y="emp_id", orientation="h", title="Readiness by person"))
        st.dataframe(m, hide_index=True)
    st.caption("Readiness is skill overlap, not proof of ability. No personal attributes are used.")
elif page == "Risk intelligence":
    r = E.risks(d)
    t1, t2 = st.tabs(["Findings", "Factor scores"])
    with t1:
        if r.empty: st.info("No risks found under the current rules.")
        else:
            st.plotly_chart(px.density_heatmap(r, x="department", y="priority", title="Risk count heatmap", text_auto=True))
            st.dataframe(r, hide_index=True); csv_button(r, "risk_report")
            st.caption("Above: rule-based findings. Below: factor scores.")
    with t2:
        st.subheader("Factor-based risk")
        a = R.advanced_risks(d)
        top = a.head(15).set_index("item")[["Skill scarcity","Low availability","Departure impact","Workload concentration","Department dependency"]]
        st.plotly_chart(px.imshow(top, text_auto=True, aspect="auto", color_continuous_scale="YlOrRd", zmin=0, zmax=1, title="Top 15 risks by factor (0 to 1)"))
        st.dataframe(a, hide_index=True); csv_button(a, "factor_risks")
        ui.risk_rollups(d)
elif page == "Comparison":
    found = store.scenarios(d)
    if not found: st.info("Save a scenario for this dataset first.")
    else:
        rows = [{"scenario": "Baseline", **R.state_metrics(d, E.optimise(d)[0])}]
        for n, c in found.items():
            _, hit, kept = R.prepare(d, c)
            rows.append({"scenario": n, **R.state_metrics(hit, kept)})
        t = pd.DataFrame(rows)
        best = t.iloc[t.Resilience.idxmax()]
        design.cards([("Scenarios compared", len(t)-1, "plus baseline", "#38bdf8"), ("Highest resilience", best.Resilience, best.scenario, "#2dd4bf")])
        st.dataframe(t, hide_index=True)
        st.plotly_chart(px.bar(t, x="scenario", y=[c for c in t if c.endswith("%") or c == "Resilience"], barmode="group"))
elif page == "Learning Centre": learning.page()
elif page in ui.PAGES: ui.render(page, d)
elif page == "Recovery workflow":
    st.caption("Simulated outcomes from stated assumptions, not real-world predictions.")
    st.subheader("1. Choose a disruption")
    found = store.scenarios(d)
    saved = st.selectbox("Use a saved scenario", ["None", *found])
    if saved == "None":
        remove = st.multiselect("Resignations", e.emp_id)
        dept = st.selectbox("Surge department", ["None"] + sorted(e.department.unique()))
        surge = st.slider("Workload increase %", 0, 100, 20)
        cfg = dict(remove=remove, surge_dept=None if dept == "None" else dept, surge_pct=surge)
        if st.checkbox("Add a new project"):
            sk = st.multiselect("Required skills", sorted(s.skill.unique()))
            pdept = st.selectbox("Owning department", sorted(e.department.unique()))
            hrs = st.number_input("Hours per skill", 1, 500, 30)
            pri = st.slider("Priority (3 is highest)", 1, 3, 3)
            if sk: cfg["new_project"] = dict(name="New project", department=pdept, priority=pri, requirements=[[k, 3, hrs] for k in sk])
    else: cfg = found[saved]
    training = st.checkbox("Consider training", True)
    if st.button("Run simulation"):
        base_plan, hit, kept = R.prepare(d, cfg)
        st.session_state.run = (d, base_plan, hit, kept, *R.recommend(hit, kept, training))
    run = st.session_state.get("run")
    if run and run[0] is d:
        _, base_plan, hit, kept, rec, status = run
        st.subheader("2. Affected work and risks")
        short = R.open_demand(hit, kept).query("open > 0.05")
        st.dataframe(short.merge(hit["projects"], on="project_id"), hide_index=True)
        st.dataframe(R.advanced_risks(hit).head(10), hide_index=True)
        st.subheader("3. Choose recommendations")
        st.caption(f"Solver: {status}. Untick any you reject. Training is assumed complete before work starts.")
        view = rec.drop(columns="min_level").rename(columns={"hours":"additional workload","training":"training requirement"})
        view.insert(0, "apply", True)
        edited = st.data_editor(view, hide_index=True, disabled=[c for c in view if c != "apply"])
        after, plan = R.apply(hit, kept, rec[edited["apply"].to_numpy(dtype=bool)])
        st.subheader("4. Original, disrupted and recovered")
        t = pd.DataFrame({"A original": R.state_metrics(d, base_plan), "B disrupted": R.state_metrics(hit, kept), "C recovered": R.state_metrics(after, plan)})
        st.dataframe(t)
        st.plotly_chart(px.bar(t.drop("Single-holder skills"), barmode="group"))
        left = R.open_demand(after, plan).query("open > 0.05")
        st.subheader("Still unfilled")
        if left.empty: st.success("All requirements are covered in this simulation.")
        else: st.dataframe(left, hide_index=True)
        csv_button(view, "recommendations")
else:
    t1, t2 = st.tabs(["Export and storage", "Import data"])
    with t2:
        st.write("Upload all four CSV files to replace the simulated organisation.")
        files = {k: st.file_uploader(f"{k}.csv: {', '.join(c)}", type="csv") for k, c in D.COLUMNS.items()}
        st.session_state.unsaved = "the CSV files you chose but have not imported" if any(files.values()) else None
        if st.button("Import data"):
            try:
                if not all(files.values()): raise ValueError("Upload all four files.")
                new = {k: pd.read_csv(f) for k, f in files.items()}
                errors = D.validate(new)
                if errors: raise ValueError("; ".join(errors))
                st.session_state.data = new
                st.session_state.unsaved = None
                state.clear()
                for key in ["scenario","run","strategies","chats","chat_id","chat_data"]: st.session_state.pop(key, None)
                st.success("Imported")
            except ValueError as ex: st.error(str(ex))
    with t1:
        if st.button("Save current data to SQLite"): D.save_db(d, store.DB); st.success("Saved to orgtwin.db")
        for k, df in d.items(): csv_button(df, k)


design.sync_theme(prefs.load()["theme"])
