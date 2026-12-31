"""Read-only tools over the existing engines. Employee names are never sent out."""
import json
from twin import engine as E, recovery as R, strategy as S, store

SCENARIO = {"type": "object", "properties": {"remove": {"type": "array", "items": {"type": "string"}, "description": "employee IDs leaving"},
    "attrition_pct": {"type": "number"}, "surge_dept": {"type": "string"}, "surge_pct": {"type": "number"},
    "new_project": {"type": "object", "description": "{name, department, priority 1-3, requirements: [[skill, level, hours]]}"}}}
def _obj(**p): return {"type": "object", "properties": p}
TOOLS = [("overview", "Current headcount, departments, coverage, utilisation, projects and skill shortages.", _obj()),
    ("risks", "Current department risk and top requirement risks.", _obj()),
    ("skill", "Who holds a skill, their level and free hours.", _obj(name={"type": "string"})),
    ("employee", "One employee's role, workload, skills and project assignments.", _obj(emp_id={"type": "string"})),
    ("simulate", "Run a what-if: before, after, and recovery by reassignment and training.", _obj(scenario=SCENARIO)),
    ("strategies", "Compare five recovery strategies (including hiring and training) for a scenario.",
        _obj(scenario=SCENARIO, hire_skill={"type": "string"}, hires={"type": "integer"})),
    ("saved_scenarios", "List saved scenarios for this dataset.", _obj())]

def _check(d, c):
    unknown = set(c.get("remove", [])) - set(d["employees"].emp_id)
    if unknown: raise ValueError(f"Unknown employee IDs: {sorted(unknown)}")
    if set(c) - set(SCENARIO["properties"]): raise ValueError("Unknown scenario field")
    depts = set(d["employees"].department)
    if c.get("surge_dept") and c["surge_dept"] not in depts: raise ValueError(f"Departments are {sorted(depts)}")
    if not all(0 <= c.get(k, 0) <= 100 for k in ("attrition_pct", "surge_pct")): raise ValueError("Percentages must be 0 to 100")
    return c

def _records(df): return json.loads(df.to_json(orient="records"))

def _run(name, a, d):
    e = d["employees"]
    if name == "overview":
        plan, gaps = E.optimise(d)
        return {"kind": "current data; coverage is the optimiser's best allocation, not a real roster", "metrics": R.state_metrics(d, plan),
                "departments": e.department.value_counts().to_dict(), "weekly_capacity_h": int(e.capacity.sum()), "weekly_workload_h": int(e.workload.sum()),
                "projects": _records(d["projects"]), "shortages": _records(gaps[gaps.shortfall > .05][["project_id","skill","hours","shortfall"]])}
    if name == "risks":
        t = S.risk_scores(d, E.optimise(d)[0])
        return {"kind": "rule-based scores 0-100", "departments": t["Department"].to_dict("index"),
                "top": _records(R.advanced_risks(d).head(8)[["item","department","holders","priority","score","main driver"]])}
    if name == "skill":
        s = d["skills"][d["skills"].skill.str.lower() == a.get("name", "").lower()].merge(e[["emp_id","department","capacity","workload"]])
        if s.empty: return {"error": "No such skill", "skills": sorted(d["skills"].skill.unique())}
        return {"holders": _records(s.assign(free_h=E.free_hours(s))[["emp_id","department","level","free_h"]].sort_values("level", ascending=False).head(25)), "total": len(s)}
    if name == "employee":
        i = a.get("emp_id", "").upper()
        if i not in set(e.emp_id): raise ValueError("Unknown employee ID")
        plan = E.optimise(d)[0]
        return {"profile": _records(e[e.emp_id == i].drop(columns="name"))[0], "skills": _records(d["skills"][d["skills"].emp_id == i][["skill","level"]]),
                "optimiser_assignments": _records(plan[plan.emp_id == i])}
    if name == "saved_scenarios": return {"saved": store.scenarios(d)}
    if name not in ("simulate", "strategies"): raise ValueError("Unknown tool")
    cfg = _check(d, a.get("scenario") or {})
    base, hit, kept = R.prepare(d, cfg)
    if name == "simulate":
        out = {"kind": "simulated; training assumed complete", "original": R.state_metrics(d, base), "disrupted": R.state_metrics(hit, kept)}
        for label, training in (("reassign_only", False), ("with_training", True)):
            rec = R.recommend(hit, kept, training)[0]
            out[label] = R.state_metrics(*R.apply(hit, kept, rec))
        out["training_recommendations"] = _records(rec[rec.training_hours > 0][["emp_id","project_id","training","training_hours"]].head(10))
        return out
    hires = [dict(skill=a["hire_skill"], level=3, count=int(a.get("hires", 1)), cost=150000, recruit_weeks=8, onboard_weeks=4, hours=30)] if a.get("hire_skill") else []
    results = S.compare(hit, kept, hires=hires)
    keys = ["Project coverage %","Critical coverage %","Recovery weeks","Estimated cost","Resilience","Training hours","Hires"]
    return {"kind": "simulated over 26 weeks; rupee costs are assumptions" + ("" if hires else "; no hiring modelled because no hire_skill given"),
            "strategies": {n: {k: r[k] for k in keys} for n, r in results.items()}}

def run(name, args, d):
    """Always returns a JSON string; bad input becomes an error the model can explain."""
    try: return json.dumps(_run(name, args, d), default=str)
    except Exception as ex: return json.dumps({"error": f"{type(ex).__name__}: {ex}"})
