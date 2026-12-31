"""Disruption handling, redistribution (MILP), factor-based risk and recovery comparison."""
import numpy as np, pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds
from twin import engine as E

PLAN = ["emp_id","project_id","skill","hours"]
WEIGHT = {1: 10, 2: 30, 3: 100}   # value of one covered hour by project priority
TRAIN_H = 40                      # assumed training hours per missing level
SYNTHETIC = ("HAND-", "RELIEF-")
FACTORS = {"Skill scarcity": .3, "Low availability": .25, "Departure impact": .2, "Workload concentration": .15, "Department dependency": .1}

def prepare(d, cfg):
    """The one disruption pipeline: existing plan, disrupted data, retained assignments."""
    base = E.optimise(d)[0]
    hit = disrupt(d, **cfg)
    return base, hit, retain(base, hit)

def disrupt(base, **cfg):
    """Scenario plus handover work from leavers and excess work from surges."""
    d = E.simulate(base, **cfg)
    b, e, s = base["employees"], d["employees"], base["skills"]
    projects, reqs = [], []
    def add(pid, name, dept, skill, level, hours):
        projects.append([pid, name, dept, 2]); reqs.append([pid, skill, level, round(float(hours), 1)])
    for x in b[~b.emp_id.isin(e.emp_id)].itertuples():
        own = s[s.emp_id == x.emp_id].sort_values(["level","skill"], ascending=[False, True])
        if len(own) and x.workload > 0:
            add(f"HAND-{x.emp_id}", f"Handover from {x.emp_id}", x.department, own.skill.iloc[0], int(min(3, own.level.iloc[0])), x.workload)
    before = b.set_index("emp_id")
    for dept, g in e.groupby("department"):
        extra = sum(max(x.workload-x.capacity, 0) - max(before.workload[x.emp_id]-before.capacity[x.emp_id], 0) for x in g.itertuples())
        held = d["skills"][d["skills"].emp_id.isin(g.emp_id)].skill
        if extra > .5 and len(held): add(f"RELIEF-{dept}", f"{dept} surge relief", dept, held.mode().iloc[0], 2, extra)
    for key, rows in [("projects", projects), ("requirements", reqs)]:
        if rows: d[key] = pd.concat([d[key], pd.DataFrame(rows, columns=d[key].columns)], ignore_index=True)
    return d

def retain(plan, d):
    """Keep existing assignments; drop leavers and scale down anyone with less free time."""
    free = dict(zip(d["employees"].emp_id, E.free_hours(d["employees"])))
    out = plan[plan.emp_id.isin(free)].copy()
    total = out.groupby("emp_id").hours.transform("sum")
    out["hours"] = out.hours * np.minimum(1, out.emp_id.map(free) / total.where(total > 0, 1))
    return out

def open_demand(d, plan):
    got = plan.groupby(["project_id","skill"]).hours.sum()
    r = d["requirements"].copy()
    r["open"] = [max(q.hours - got.get((q.project_id, q.skill), 0), 0) for q in r.itertuples()]
    return r

def recommend(d, plan, training=True):
    """MILP: maximise priority-weighted hours minus a penalty for each new assignment and training level."""
    e, s = d["employees"].set_index("emp_id"), d["skills"]
    projects = d["projects"].set_index("project_id")
    r = open_demand(d, plan); r = r[r.open > .05].reset_index(drop=True)
    used = plan.groupby("emp_id").hours.sum()
    free = (E.free_hours(d["employees"].set_index("emp_id")) - used.reindex(e.index).fillna(0)).clip(lower=0)
    levels = {i: dict(zip(g.skill, g.level)) for i, g in s.groupby("emp_id")}
    pairs = []
    for j, q in enumerate(r.itertuples()):
        dept = projects.department[q.project_id]
        related = set(d["requirements"][d["requirements"].project_id.map(projects.department) == dept].skill)
        for i in e.index[free > .5]:
            have = levels.get(i, {})
            gap = max(q.min_level - have.get(q.skill, 0), 0)
            transferable = q.skill in have or any(have.get(k, 0) >= 3 for k in related)
            if gap == 0 or (training and e.training_eligible[i] and gap <= 2 and transferable):
                pairs.append((i, j, gap, min(free[i], q.open)))
    columns = ["emp_id","current department","current role","project_id","proposed assignment","skill","matching skills",
               "missing skills","existing workload","hours","training","training_hours","min_level","explanation"]
    if not pairs: return pd.DataFrame(columns=columns), "No eligible employee has free capacity" if len(r) else "Nothing to cover"
    n, ids = len(pairs), list(e.index)
    A = np.zeros((len(ids) + len(r) + n, 2*n))
    for k, (i, j, gap, cap) in enumerate(pairs):
        A[ids.index(i), k] = 1; A[len(ids)+j, k] = 1
        A[len(ids)+len(r)+k, k] = 1; A[len(ids)+len(r)+k, n+k] = -cap
    upper = np.r_[[free[i] for i in ids], r.open, np.zeros(n)]
    cost = np.r_[[-(WEIGHT[int(projects.priority[r.project_id[j]])] - gap) for _, j, gap, _ in pairs],
                 [5 + 20*gap for _, _, gap, _ in pairs]]
    res = milp(cost, constraints=LinearConstraint(A, -np.inf, upper), integrality=np.r_[np.zeros(n), np.ones(n)],
               bounds=Bounds(0, np.r_[[c for *_, c in pairs], np.ones(n)]), options={"time_limit": 15, "mip_rel_gap": .001})
    if res.x is None: return pd.DataFrame(columns=columns), res.message
    rows = []
    for k, (i, j, gap, _) in enumerate(pairs):
        h = float(res.x[k])
        if h < .05: continue
        q, x, have = r.iloc[j], e.loc[i], levels.get(i, {})
        need = set(d["requirements"][d["requirements"].project_id == q.project_id].skill)
        prio = int(projects.priority[q.project_id])
        train = f"{q.skill}: level {have.get(q.skill,0)} to {q.min_level}" if gap else "None"
        why = (f"Priority {prio} work has {q.open:.0f} h open for {q.skill}. {i} has {free[i]:.0f} h free and "
               + (f"needs {gap} level(s) of training first." if gap else f"is already at level {have[q.skill]}."))
        rows.append([i, x.department, x.role, q.project_id, projects.name[q.project_id], q.skill,
                     ", ".join(sorted(need & set(have))) or "None", q.skill if gap else "None",
                     float(x.workload + used.get(i, 0)), h, train, gap*TRAIN_H, int(q.min_level), why])
    status = "Optimal for this model" if res.status == 0 else "Feasible; optimality not proven within time limit"
    return pd.DataFrame(rows, columns=columns), status

def apply(d, plan, chosen):
    """Return (data, plan) with selected recommendations and their training applied."""
    out = {k: v.copy() for k, v in d.items()}
    s = out["skills"]
    for x in chosen[chosen.training_hours > 0].itertuples():
        m = (s.emp_id == x.emp_id) & (s.skill == x.skill)
        if m.any(): s.loc[m, "level"] = np.maximum(s.loc[m, "level"], x.min_level)
        else: s = pd.concat([s, pd.DataFrame([[x.emp_id, x.skill, x.min_level]], columns=s.columns)], ignore_index=True)
    out["skills"] = s
    return out, pd.concat([plan, chosen[PLAN]], ignore_index=True)

def state_metrics(d, plan):
    """Metrics for committed assignments (not the theoretical best allocation)."""
    e, s, r = d["employees"].copy(), d["skills"], d["requirements"]
    work = e.set_index("emp_id").workload.astype(float) + plan.groupby("emp_id").hours.sum().reindex(e.emp_id).fillna(0)
    # Relief hours taken on by others come off the overloaded people in that department
    for q in r[r.project_id.str.startswith("RELIEF-")].itertuples():
        moved = plan[plan.project_id == q.project_id].hours.sum()
        g = e[e.department == q.project_id[7:]].set_index("emp_id")
        excess = (g.workload - g.capacity).clip(lower=0)
        if excess.sum(): work.loc[g.index] -= excess * min(moved / excess.sum(), 1)
    real = r[~r.project_id.str.startswith(SYNTHETIC)]
    holders = [((s.skill == q.skill) & (s.level >= q.min_level)).sum() for q in real.itertuples()]
    total = r.hours.sum()
    coverage = 1 - open_demand(d, plan).open.sum() / total if total else 1.0
    cap = e.set_index("emp_id").capacity
    redundancy = float(np.mean([n >= 3 for n in holders])) if holders else 1.0
    over = float((work > cap + .5).mean()) if len(e) else 1.0
    return {"Project coverage %": round(100*coverage, 1),
            "Skill coverage %": round(100*float(np.mean([n > 0 for n in holders])), 1) if holders else 100.0,
            "Workload utilisation %": round(100*work.sum()/cap.sum(), 1) if cap.sum() else 0.0,
            "Single-holder skills": int((s.groupby("skill").emp_id.nunique() == 1).sum()),
            "Resilience": E.resilience(coverage, redundancy, over)}

def advanced_risks(d, weights=FACTORS):
    """Score 0-100 = weighted factors x (0.5 + 0.5 x priority/3)."""
    e, s = d["employees"].set_index("emp_id"), d["skills"]
    projects = d["projects"].set_index("project_id")
    free, rows = E.free_hours(e), []
    for q in d["requirements"].itertuples():
        ids = [i for i in s[(s.skill == q.skill) & (s.level >= q.min_level)].emp_id if i in e.index]
        f = free.reindex(ids)
        total, best = f.sum(), f.max() if ids else 0
        factors = {"Skill scarcity": 1/(1+len(ids)),
            "Low availability": 1 - min(total/q.hours, 1) if q.hours else 0,
            "Departure impact": (min(total, q.hours) - min(total-best, q.hours))/q.hours if q.hours else 0,
            "Workload concentration": float((e.workload[ids] >= e.capacity[ids]).mean()) if ids else 1,
            "Department dependency": float(e.department[ids].value_counts(normalize=True).max()) if ids else 1}
        prio = int(projects.priority[q.project_id])
        score = 100*sum(weights[k]*v for k, v in factors.items())/(sum(weights.values()) or 1)*(.5+.5*prio/3)
        rows.append({"item": f"{q.project_id} {q.skill}", "department": projects.department[q.project_id], "holders": len(ids),
            "priority": prio, **{k: round(v, 2) for k, v in factors.items()}, "score": round(score),
            "category": "Critical" if score >= 60 else "High" if score >= 45 else "Moderate" if score >= 30 else "Low",
            "main driver": max(factors, key=factors.get)})
    return pd.DataFrame(rows).sort_values("score", ascending=False, ignore_index=True)
