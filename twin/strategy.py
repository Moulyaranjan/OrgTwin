"""Recovery strategies, hiring, costs, ranking and aggregated risk. All money values are assumptions."""
import numpy as np, pandas as pd
from twin import recovery as R, timeline as T
from twin.recovery import FACTORS

STRATEGIES = {  # name: (training, hiring, reprioritise)
    "A Redistribution": (False, False, False), "B Plus training": (True, False, False),
    "C Plus hiring": (False, True, False), "D Reprioritise": (False, False, True), "E Combined": (True, True, True)}
COSTS = {"training_hour": 800, "lost_hour": 500, "reassignment": 5000, "delay_hour": 300}
CRITERIA = {"Project coverage %": 1, "Skill coverage %": 1, "Workload balance": 1,
            "Recovery weeks": -1, "Estimated cost": -1, "Resilience": 1}  # -1: lower is better

def add_hires(d, hires):
    out = {k: v.copy() for k, v in d.items()}
    ready, n = {}, 0
    projects = d["projects"].set_index("project_id")
    for h in hires:
        if h["count"] < 0 or not 1 <= h["level"] <= 5 or min(h["cost"], h["recruit_weeks"], h["onboard_weeks"], h["hours"]) < 0:
            raise ValueError("Hiring values must be non-negative and level 1 to 5")
        need = d["requirements"][d["requirements"].skill == h["skill"]]
        dept = projects.department[need.project_id.iloc[0]] if len(need) else d["employees"].department.iloc[0]
        for _ in range(int(h["count"])):
            n += 1; i = f"SIM-H{n:02}"
            out["employees"].loc[len(out["employees"]) + 1000 + n] = [i, f"Simulated hire {n}", dept, "Simulated hire", 0, h["hours"], 0, False]
            out["skills"].loc[len(out["skills"]) + 1000 + n] = [i, h["skill"], h["level"]]
            ready[i] = (int(h["recruit_weeks"] + h["onboard_weeks"]), h["cost"])
    return out, ready

def evaluate(hit, kept, name, hires=(), costs=COSTS, horizon=26, per_week=8, per_level=40, ramp=4):
    training, hiring, reprioritise = STRATEGIES[name]
    data, ready = add_hires(hit, hires if hiring else [])
    prio = data["projects"].set_index("project_id").priority
    released = kept.project_id.map(prio) == 1 if reprioritise else pd.Series(False, index=kept.index)
    keep = kept[~released]
    rec, _ = R.recommend(data, keep, training)
    plan = T.training_plan(dict(hit=data, kept=keep, rec=rec), per_week, per_level)
    done = {x.emp_id: x.weeks for x in plan.itertuples() if pd.notna(x.weeks)}
    starts = []  # week each recommendation becomes productive; None = never
    for x in rec.itertuples():
        if x.training_hours and x.emp_id not in done: starts.append(None)
        else: starts.append(max(int(done[x.emp_id]) + 1 if x.training_hours else 1, ready.get(x.emp_id, (0, 0))[0] + 1))
    ramped = [bool(x.training_hours) or x.emp_id in ready for x in rec.itertuples()]
    line, delay = [], 0.0
    for w in range(1, horizon + 1):
        f = np.array([0 if s is None else T.productivity(w, s, ramp if r else 0) for s, r in zip(starts, ramped)], float)
        now = rec.assign(hours=rec.hours * f)[f > 0]
        gap = R.open_demand(data, pd.concat([keep, now[R.PLAN]]))
        line.append(100*(1 - gap.open.sum()/gap.hours.sum()) if gap.hours.sum() else 100.0)
        delay += float((gap.open * gap.project_id.map(prio)).sum()) * costs["delay_hour"]
    used = rec[np.array([s is not None and s <= horizon for s in starts], dtype=bool)]
    absent = [i for i, (week, _) in ready.items() if week >= horizon]
    after, final_plan = R.apply(data, keep, now)
    after = {**after, "employees": after["employees"][~after["employees"].emp_id.isin(absent)],
             "skills": after["skills"][~after["skills"].emp_id.isin(absent)]}
    m = R.state_metrics(after, final_plan)
    emp = after["employees"].set_index("emp_id")
    util = (emp.workload + final_plan.groupby("emp_id").hours.sum().reindex(emp.index).fillna(0)) / emp.capacity.where(emp.capacity > 0)
    crit = R.open_demand(after, final_plan); crit = crit[crit.project_id.map(prio) == 3]
    train_h = float(plan[plan.weeks.notna()]["training hours"].sum())
    parts = {"Training": train_h*costs["training_hour"], "Lost productivity": train_h*costs["lost_hour"],
             "Recruitment": float(sum(c for _, c in ready.values())),
             "Reassignment": (len(used) + int(released.sum()))*costs["reassignment"], "Delay": delay}
    final = line[-1]
    return {**m, "Critical coverage %": round(100*(1 - crit.open.sum()/crit.hours.sum()), 1) if crit.hours.sum() else 100.0,
            "Workload balance": round(max(0, 100 - 100*float(util.std(ddof=0))), 1),
            "Recovery weeks": next(w for w, c in enumerate(line, 1) if c >= final - .1),
            "Estimated cost": round(sum(parts.values())), "costs": {k: round(v) for k, v in parts.items()},
            "Training hours": train_h, "Hires": len(ready), "New assignments": len(used), "Released": int(released.sum()),
            "timeline": [round(c, 1) for c in line], "keep": keep[R.PLAN].values.tolist(),
            "schedule": [[x.emp_id, x.project_id, x.skill, float(x.hours), s, bool(r), bool(x.training_hours), int(x.min_level)]
                         for x, s, r in zip(rec.itertuples(), starts, ramped)]}

def compare(hit, kept, **kw):
    return {name: evaluate(hit, kept, name, **kw) for name in STRATEGIES}

def rank(results, weights, min_critical=0, budget=None):
    """Weighted sum of min-max scaled criteria; feasible strategies rank first."""
    t = pd.DataFrame(results).T
    w = pd.Series({k: max(weights.get(k, 0), 0) for k in CRITERIA}, dtype=float)
    w = w / w.sum() if w.sum() else w + 1/len(w)
    norm = pd.DataFrame(index=t.index)
    for k, sign in CRITERIA.items():
        v = t[k].astype(float) * sign
        norm[k] = (v - v.min())/(v.max() - v.min()) if v.max() > v.min() else 1.0
    out = t[list(CRITERIA) + ["Critical coverage %"]].copy()
    out["Score"] = (norm*w).sum(axis=1).mul(100).round(1)
    out["Feasible"] = (t["Critical coverage %"].astype(float) >= min_critical) & (t["Estimated cost"] <= (np.inf if budget is None else budget))
    varies = [k for k in CRITERIA if t[k].nunique() > 1]
    out["Strongest on"] = [", ".join(k for k in varies if norm.loc[i, k] == 1) or "-" for i in out.index]
    out["Sacrifices"] = [", ".join(k for k in varies if norm.loc[i, k] == 0) or "-" for i in out.index]
    return out.sort_values(["Feasible","Score"], ascending=False)

def risk_scores(d, plan, weights=FACTORS):
    """Requirement risk rolled up by project, department and organisation."""
    r = R.advanced_risks(d, weights)
    r["project"] = r["item"].str.split(" ").str[0]
    gap = R.open_demand(d, plan)
    share = {f"{q.project_id} {q.skill}": q.open/q.hours if q.hours else 0 for q in gap.itertuples()}
    r["recovery difficulty"] = [round(100*(.5*share[i] + .3*s + .2*(n == 0)), 1) for i, s, n in zip(r["item"], r["Skill scarcity"], r.holders)]
    cols = ["score","recovery difficulty"]
    return {"Organisation": r[cols].mean().round(1).to_frame("value"), "Department": r.groupby("department")[cols].mean().round(1),
            "Project": r.groupby("project")[cols].mean().round(1), "Requirement": r[["item","department"] + cols]}
