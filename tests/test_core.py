import pandas as pd, pytest
from twin import data as D, engine as E

@pytest.fixture
def d(): return D.generate()

def test_data(d, tmp_path):
    assert D.validate(d) == [] and len(d["employees"]) >= 100 and d["skills"].skill.nunique() >= 20
    D.save_db(d, tmp_path/"a.db"); assert len(D.load_db(tmp_path/"a.db")["employees"]) == 120

def test_invalid(d):
    d["employees"] = pd.concat([d["employees"], d["employees"].head(1)])
    assert "Duplicate employee IDs" in D.validate(d)
    assert D.validate({"employees": pd.DataFrame()})

def test_optimiser_limits(d):
    a, gaps = E.optimise(d)
    free = dict(zip(d["employees"].emp_id, E.free_hours(d["employees"])))
    assert all(h <= free[i] + .5 for i, h in a.groupby("emp_id").hours.sum().items())
    assert (gaps.shortfall >= -.5).all()

def test_no_capacity(d):
    d["employees"]["workload"] = 40
    a, gaps = E.optimise(d); assert a.empty and (gaps.covered == 0).all()

def test_resignation_loses_skill(d):
    s = E.simulate(d, remove=["E003"])
    assert "Penetration Testing" not in set(s["skills"].skill)
    assert "No qualified person" in set(E.risks(s).risk)

def test_attrition_surge_project(d):
    s = E.simulate(d, attrition_pct=10, surge_dept="Data", surge_pct=50,
        new_project=dict(name="X", department="Data", priority=3, requirements=[["Quantum", 3, 10]]))
    assert len(s["employees"]) == 108 and len(d["employees"]) == 120
    assert "Quantum" in set(E.risks(s).skill) and len(E.compare(d, s)) == 6

def test_everyone_leaves(d):
    assert E.metrics(E.simulate(d, attrition_pct=100))["Employees"] == 0

def test_mobility_and_graph(d):
    m = E.mobility(d, "Data Engineer")
    assert m["readiness %"].between(0, 100).all()
    assert E.graph(d, "Data").number_of_edges() > 0
