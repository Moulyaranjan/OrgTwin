"""Assistant, scenario, timeline, strategy and saved-scenario pages."""
import pandas as pd, plotly.express as px, streamlit as st
from twin import design, chat_ui, assistant as A, timeline as T, engine as E, recovery as R, strategy as S, store
BUILDER_PAGES = ["AI Insights","Scenario builder","Recovery timeline and report"]

def _assist(page, d):
    if page == "AI Insights": chat_ui.render(d)
    elif page == "Scenario builder":
        text = st.text_area("Describe a scenario", "Two employees from the Engineering department resign and workload increases by 20%")
        cfg, notes, ask = A.parse(text, d)
        for n in notes: st.info(n)
        if ask: st.warning(ask); return
        st.json(cfg)
        name = st.text_input("Name", "Scenario A")
        if st.button("Confirm and run"):
            st.session_state.scenario = cfg
            st.dataframe(pd.DataFrame(A.run(d, cfg)["table"]))
            try: store.save_scenario(name, cfg, d); st.success("Saved. See Comparison or Recovery timeline.")
            except ValueError as ex: st.error(f"Run completed but not saved: {ex}")
    else:
        cfg = st.session_state.get("scenario")
        if not cfg: st.info("Confirm a scenario in Scenario builder first."); return
        st.json(cfg)
        per_week = st.slider("Training hours per week", 1, 20, 8)
        per_level = st.slider("Training hours per skill level", 5, 80, 40)
        ramp = st.slider("Weeks to full productivity after training", 1, 12, 4)
        with st.spinner("Simulating"):
            res = A.run(d, cfg)
            plan = T.training_plan(res, per_week, per_level)
            line = T.timeline(res, plan, 26, ramp)
        design.cards([("Final coverage", f"{line['Project coverage %'].iloc[-1]}%", "week 26", "#38bdf8"), ("Resilience", line.Resilience.iloc[-1], "week 26", "#2dd4bf"), ("People in training", len(plan), "recommended", "#a78bfa")])
        t1, t2, t3 = st.tabs(["Timeline", "Training plan", "Report"])
        t1.plotly_chart(px.line(line, x="week", y=["Project coverage %","Resilience"]))
        t2.dataframe(plan, hide_index=True)
        t3.write('The PDF holds the comparison, risks, recommendations, training and timeline for this scenario.')
        t3.download_button("Download PDF report", T.pdf_report(cfg, res, plan, line), "orgtwin_report.pdf", "application/pdf")
STRATEGY_PAGES = ["Strategy dashboard","Saved scenarios"]

def _strategy(page, d):
    if page == "Strategy dashboard": dashboard(d)
    else: saved(d)

def risk_rollups(d):
    st.subheader("Configurable risk scores")
    w = {k: st.slider(k, 0.0, 1.0, v) for k, v in S.FACTORS.items()}
    for title, t in S.risk_scores(d, E.optimise(d)[0], w).items():
        st.write(title); st.dataframe(t)
    st.caption("Rule-based scores from 0 to 100, not validated predictions.")

def dashboard(d):
    cfg = st.session_state.get("scenario", {})
    ids = list(d["employees"].emp_id)
    remove = st.multiselect("Resignations", ids, [i for i in cfg.get("remove", []) if i in ids])
    cfg = {**cfg, "remove": remove}
    st.json(cfg)
    st.write("External hires (leave the count at 0 for none)")
    hires = st.data_editor(pd.DataFrame([dict(skill=d["requirements"].skill.iloc[0], level=3, count=1, cost=150000, recruit_weeks=8, onboard_weeks=4, hours=30)]),
        num_rows="dynamic", column_config={"skill": st.column_config.SelectboxColumn(options=sorted(d["skills"].skill.unique()))}).dropna().to_dict("records")
    with st.expander("Cost assumptions (₹) and timing"):
        costs = {k: st.number_input(k.replace("_", " "), 0, 1000000, v) for k, v in S.COSTS.items()}
        horizon = st.slider("Horizon in weeks", 8, 52, 26)
    if st.button("Generate strategies"):
        try:
            with st.spinner("Optimising five strategies"):
                _, hit, kept = R.prepare(d, cfg)
                st.session_state.strategies = (cfg, S.compare(hit, kept, hires=hires, costs=costs, horizon=horizon),
                                               dict(hires=hires, costs=costs, horizon=horizon))
        except ValueError as ex: st.error(str(ex))
    if "strategies" not in st.session_state: return
    cfg, results, assumptions = st.session_state.strategies
    if cfg.get("remove") != remove: st.warning("Resignations changed. Generate again to update the results.")
    st.subheader("Priorities")
    box = st.container(border=True)
    weights = {k: box.slider(k, 0, 10, 5, key="w" + k) for k in S.CRITERIA}
    floor = st.slider("Minimum critical-project coverage % to be feasible", 0, 100, 0)
    budget = st.number_input("Budget ₹ (0 means no limit)", 0, value=0)
    t = S.rank(results, weights, floor, budget or None)
    pick = st.multiselect("Compare", list(t.index), list(t.index))
    st.dataframe(t.loc[pick])
    if not t.Feasible.any(): st.error("No strategy meets your limits.")
    else: st.success(f"{t.index[0]} ranks first. Strongest on: {t['Strongest on'].iloc[0]}. Sacrifices: {t['Sacrifices'].iloc[0]}.")
    if pick:
        st.plotly_chart(px.line(pd.DataFrame({n: results[n]["timeline"] for n in pick}), labels={"index": "week index", "value": "coverage %"}))
        st.plotly_chart(px.bar(pd.DataFrame({n: results[n]["costs"] for n in pick}).T, title="Estimated cost (model assumptions, ₹)"))
    name = st.text_input("Save as", "Scenario 1")
    if st.button("Save permanently"):
        try: store.save_scenario(name, cfg, d, results, assumptions); st.success("Saved")
        except ValueError as ex: st.error(str(ex))

def saved(d):
    names = store.names()
    if not names: st.info("Save a scenario from the Strategy dashboard first."); return
    name = st.selectbox("Scenario", names)
    config, _ = store.load(name)
    st.json(config)
    same = config.get("dataset") == store.fingerprint(d)
    if not same: st.warning("Saved with a different dataset, so it cannot be loaded or used in Comparison.")
    if st.button("Load into dashboard", disabled=not same):
        st.session_state.scenario = config["scenario"]; st.success("Loaded. Open Strategy dashboard and generate.")
    new = st.text_input("New name", name)
    if st.button("Rename"):
        try: store.rename(name, new); st.rerun()
        except ValueError as ex: st.error(str(ex))
    sure = st.checkbox(f"Yes, delete {name}")
    if st.button("Delete", disabled=not sure): store.delete(name); st.rerun()
    pick = st.multiselect("Compare saved scenarios", names)
    rows = [{"scenario": n, "strategy": s, **{k: r[k] for k in [*S.CRITERIA, "Critical coverage %"]}} for n in pick for s, r in store.load(n)[1].items()]
    if rows: st.dataframe(pd.DataFrame(rows), hide_index=True)

PAGES = BUILDER_PAGES + STRATEGY_PAGES

def render(page, d):
    (_assist if page in BUILDER_PAGES else _strategy)(page, d)
