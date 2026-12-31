import pytest
from twin import data as D, engine as E, recovery as R, strategy as S, store

d = D.generate()
base = E.optimise(d)[0]
hit = R.disrupt(d, remove=["E002","E003"])
kept = R.retain(base, hit)
HIRE = dict(skill="Penetration Testing", level=4, count=1, cost=1000, recruit_weeks=6, onboard_weeks=2, hours=30)
results = S.compare(hit, kept, hires=[HIRE])

def test_strategies_and_hiring():
    assert set(results) == set(S.STRATEGIES)
    assert results["C Plus hiring"]["Hires"] == 1 and results["A Redistribution"]["Hires"] == 0
    assert "SIM-H01" not in set(hit["employees"].emp_id)

def test_recruitment_delay():
    a, c = results["A Redistribution"]["timeline"], results["C Plus hiring"]["timeline"]
    assert c[:8] == pytest.approx(a[:8], abs=.2) and c[-1] > a[-1]
    late = S.evaluate(hit, kept, "C Plus hiring", hires=[{**HIRE, "recruit_weeks": 100}])
    assert late["timeline"][-1] == pytest.approx(a[-1], abs=.2) and late["Skill coverage %"] < 100

def test_costs():
    r = results["E Combined"]
    assert r["Estimated cost"] == pytest.approx(sum(r["costs"].values()), abs=3)
    assert r["costs"]["Training"] == r["Training hours"]*S.COSTS["training_hour"]

def test_ranking_weights_and_infeasible():
    cheap = S.rank(results, {"Estimated cost": 1})
    assert cheap["Estimated cost"].iloc[0] == min(x["Estimated cost"] for x in results.values())
    cover = S.rank(results, {"Project coverage %": 1})
    assert cover["Project coverage %"].iloc[0] == max(x["Project coverage %"] for x in results.values())
    assert not S.rank(results, {}, budget=0).Feasible.any()
    with pytest.raises(ValueError): S.add_hires(hit, [{**HIRE, "count": -1}])

def test_persistence(tmp_path):
    p = tmp_path/"x.db"
    store.save("a", {"k": 1}, results, p)
    with pytest.raises(ValueError): store.save("a", {}, {}, p)
    store.rename("a", "b", p)
    assert store.names(p) == ["b"] and store.load("b", p)[0] == {"k": 1}
    store.delete("b", p); assert store.names(p) == []

def test_risk_scores():
    out = S.risk_scores(hit, kept)
    assert out["Project"].score.between(0, 100).all() and set(out) == {"Organisation","Department","Project","Requirement"}
