import pandas as pd, pytest
from twin import data as D, engine as E, recovery as R

def tiny(workload=(20, 20), skills=(("A","Py",4),), reqs=(("P1","Py",3,20),), prio=(3,)):
    ids = ["A","B"]
    emps = [[i, i, "X", "Dev", 3, 40, w, True] for i, w in zip(ids, workload)]
    projects = [[f"P{k+1}", f"P{k+1}", "X", p] for k, p in enumerate(prio)]
    return {k: pd.DataFrame(v, columns=D.COLUMNS[k]) for k, v in zip(D.COLUMNS, [emps, list(skills), projects, list(reqs)])}

EMPTY = pd.DataFrame(columns=R.PLAN)

def test_critical_first_and_capacity():
    d = tiny(reqs=(("P1","Py",3,20),("P2","Py",3,20)), prio=(1,3))
    rec, _ = R.recommend(d, EMPTY, training=False)
    assert rec.hours.sum() == pytest.approx(20) and set(rec.project_id) == {"P2"}

def test_unavailable_and_infeasible():
    rec, message = R.recommend(tiny(workload=(40, 40)), EMPTY)
    assert rec.empty and "No eligible" in message
    assert R.open_demand(tiny(workload=(40, 40)), EMPTY).open.sum() == 20

def test_shortage_and_training():
    d = tiny(skills=(("B","Py",2),))
    assert R.recommend(d, EMPTY, training=False)[0].empty
    rec, _ = R.recommend(d, EMPTY)
    assert rec.training_hours.iloc[0] == R.TRAIN_H
    after, plan = R.apply(d, EMPTY, rec)
    assert R.state_metrics(after, plan)["Project coverage %"] == 100
    assert d["skills"].level.iloc[0] == 2  # original untouched

def test_multiple_resignations_and_recovery():
    base = D.generate(); base_plan = E.optimise(base)[0]
    d = R.disrupt(base, remove=["E002","E003"]); kept = R.retain(base_plan, d)
    assert not {"E002","E003"} & set(kept.emp_id)
    assert {"HAND-E002","HAND-E003"} <= set(d["projects"].project_id)
    rec, _ = R.recommend(d, kept)
    after, plan = R.apply(d, kept, rec)
    assert R.state_metrics(after, plan)["Project coverage %"] >= R.state_metrics(d, kept)["Project coverage %"]
    free = dict(zip(d["employees"].emp_id, E.free_hours(d["employees"])))
    assert all(h <= free[i] + .5 for i, h in plan.groupby("emp_id").hours.sum().items())

def test_surge_and_risk_scores():
    d = R.disrupt(D.generate(), surge_dept="Data", surge_pct=40)
    assert "RELIEF-Data" in set(d["projects"].project_id)
    assert R.advanced_risks(d).score.between(0, 100).all()
