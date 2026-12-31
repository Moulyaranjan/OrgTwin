import io, subprocess, sys
from pathlib import Path
import pandas as pd, pytest
from streamlit.testing.v1 import AppTest
from twin import data as D, assistant as A, strategy as S, store, timeline as T

ROOT = Path(__file__).resolve().parent.parent
CASES = [{"remove": ["E002","E003","E007"]}, {"surge_dept": "Data", "surge_pct": 40},
         {"new_project": dict(name="N", department="Security", priority=3, requirements=[["Cryptography", 3, 40]])}]

@pytest.mark.parametrize("cfg", CASES)
def test_engines_agree(cfg):
    res = A.run(D.generate(), cfg)
    plan = T.training_plan(res)
    line = T.timeline(res, plan, 26)
    strat = S.evaluate(res["hit"], res["kept"], "B Plus training")
    assert strat["timeline"][-1] == pytest.approx(line["Project coverage %"].iloc[-1], abs=.3)
    assert strat["Training hours"] == pytest.approx(plan[plan.weeks.notna()]["training hours"].sum())
    assert T.pdf_report(cfg, res, plan, line).startswith(b"%PDF")
    for df in [res["rec"], plan, line]:
        assert len(pd.read_csv(io.StringIO(df.to_csv(index=False)))) == len(df)

def test_no_capacity_report():
    d = D.generate(); d["employees"]["workload"] = 40
    res = A.run(d, {"remove": ["E002"]}); plan = T.training_plan(res)
    assert res["rec"].empty
    assert T.pdf_report({}, res, plan, T.timeline(res, plan, 4)).startswith(b"%PDF")

@pytest.mark.parametrize("table,col,value", [("projects","priority",5), ("skills","level",9), ("employees","workload",-1)])
def test_bad_values(table, col, value):
    d = D.generate(); d[table].loc[0, col] = value
    assert D.validate(d)

def test_empty_data():
    assert D.validate({k: pd.DataFrame(columns=c) for k, c in D.COLUMNS.items()})
    assert D.validate({})

def test_restart_persistence(tmp_path):
    p = str(tmp_path/"r.db")
    store.save_scenario("kept", CASES[0], D.generate(), path=p)
    code = f"from twin import store, data; assert store.scenarios(data.generate(), {p!r})"
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, check=True)

def test_weight_sliders_change_ranking(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", str(tmp_path/"w.db"))
    at = AppTest.from_file(str(ROOT/"app.py"), default_timeout=200).run()
    at.button(key="nav_" + "Strategy dashboard").click().run()
    at.multiselect[0].set_value(["E002","E003"]).run()
    next(b for b in at.button if b.label == "Generate strategies").click().run()
    table = lambda: next(x.value for x in at.dataframe if "Score" in x.value)
    for only, col, best in [("Estimated cost","Estimated cost","min"), ("Project coverage %","Project coverage %","max"), ("Recovery speed","Recovery weeks","min")]:
        key = "Recovery weeks" if only == "Recovery speed" else only
        for k in S.CRITERIA: at.slider(key="w" + k).set_value(10 if k == key else 0)
        at.run()
        t = table()
        assert t[col].iloc[0] == getattr(t[col], best)()
    assert not at.exception
