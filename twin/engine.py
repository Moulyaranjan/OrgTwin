"""Optimisation, risk, simulation and mobility logic (no UI code)."""
import networkx as nx, numpy as np, pandas as pd
from scipy.optimize import linprog

def free_hours(emps):
    return (emps.capacity - emps.workload).clip(lower=0)

def optimise(d):
    """LP: maximise priority-weighted project hours covered by qualified free hours."""
    e, s, p, r = d["employees"], d["skills"], d["projects"], d["requirements"].reset_index(drop=True)
    free = dict(zip(e.emp_id, free_hours(e))); prio = dict(zip(p.project_id, p.priority))
    pairs = [(x.emp_id, j, x.level) for j, q in r.iterrows()
             for x in s[(s.skill == q.skill) & (s.level >= q.min_level)].itertuples() if free.get(x.emp_id, 0) > 0]
    assigned = []
    if pairs:
        ids = list(free)
        A = np.zeros((len(ids) + len(r), len(pairs)))
        for k, (eid, j, _) in enumerate(pairs):
            A[ids.index(eid), k] = 1; A[len(ids) + j, k] = 1
        b = [free[i] for i in ids] + list(r.hours)
        c = [-(prio[r.project_id[j]] + 0.01 * lvl) for _, j, lvl in pairs]  # small bonus for proficiency
        res = linprog(c, A_ub=A, b_ub=b, bounds=(0, None), method="highs")
        if not res.success: raise RuntimeError(res.message)
        assigned = [[eid, r.project_id[j], r.skill[j], round(h, 1)] for (eid, j, _), h in zip(pairs, res.x) if h > 1e-6]
    a = pd.DataFrame(assigned, columns=["emp_id","project_id","skill","hours"])
    got = a.groupby(["project_id","skill"]).hours.sum()
    gaps = r.assign(covered=[got.get((q.project_id, q.skill), 0) for q in r.itertuples()])
    gaps["shortfall"] = (gaps.hours - gaps.covered).round(1)
    return a, gaps

def risks(d, gaps=None):
    """Score = likelihood (scarcity, 1-5) x impact (project priority, +2 if unstaffed)."""
    if gaps is None: gaps = optimise(d)[1]
    s, p, e = d["skills"], d["projects"].set_index("project_id"), d["employees"]
    rows = []
    for q in gaps.itertuples():
        n = int(((s.skill == q.skill) & (s.level >= q.min_level)).sum())
        score = {0:5, 1:4, 2:3, 3:2}.get(n, 1) * (int(p.priority[q.project_id]) + (2 if q.shortfall > 0 else 0))
        if n > 2 and q.shortfall <= 0: continue
        rows.append({"risk": "No qualified person" if n == 0 else "Single-person dependency" if n == 1 else "Low redundancy or shortfall",
            "project": q.project_id, "department": p.department[q.project_id], "skill": q.skill,
            "evidence": f"{n} qualified (level {q.min_level}+); {q.shortfall:g} of {q.hours:g} h uncovered",
            "impact": f"Priority {p.priority[q.project_id]} project may slip",
            "mitigation": "Train or reassign internal staff" if n else "Upskill internally or plan a hire",
            "score": score, "priority": "High" if score >= 12 else "Medium" if score >= 6 else "Low"})
    for dept, g in e.groupby("department"):
        share = float((g.workload > g.capacity).mean())
        if share > .25:
            score = min(5, int(share*10)) * 3
            rows.append({"risk":"Workload concentration","project":"-","department":dept,"skill":"-",
                "evidence":f"{share:.0%} of staff over capacity","impact":"Delays and burnout",
                "mitigation":"Redistribute work within the department","score":score,"priority":"High" if score>=12 else "Medium"})
    cols = ["risk","project","department","skill","evidence","impact","mitigation","score","priority"]
    return pd.DataFrame(rows, columns=cols).sort_values("score", ascending=False, ignore_index=True)

def resilience(coverage, redundancy, overloaded):
    """Single definition used by every page."""
    return round(100*(.4*coverage + .3*redundancy + .3*(1-overloaded)), 1)

def metrics(d):
    e, s, r = d["employees"], d["skills"], d["requirements"]
    _, gaps = optimise(d)
    coverage = gaps.covered.sum() / gaps.hours.sum() if gaps.hours.sum() else 1.0
    redundancy = float(np.mean([((s.skill == q.skill) & (s.level >= q.min_level)).sum() >= 3 for q in r.itertuples()])) if len(r) else 1.0
    over = float((e.workload > e.capacity).mean()) if len(e) else 1.0
    cap = e.capacity.sum()
    return {"Employees": len(e), "Utilisation %": round(100*e.workload.sum()/cap, 1) if cap else 0.0,
        "Project coverage %": round(100*coverage, 1), "Skill redundancy %": round(100*redundancy, 1),
        "Single-holder skills": int((s.groupby("skill").emp_id.nunique() == 1).sum()),
        "Resilience": resilience(coverage, redundancy, over)}

def simulate(d, remove=(), attrition_pct=0, surge_dept=None, surge_pct=0, new_project=None, seed=1):
    """Return a modified copy. No external hiring is ever added (hiring freeze)."""
    out = {k: v.copy() for k, v in d.items()}
    e = out["employees"]
    gone = set(remove)
    rest = e[~e.emp_id.isin(gone)]
    k = round(len(e) * attrition_pct / 100)
    if k: gone |= set(rest.sample(min(k, len(rest)), random_state=seed).emp_id)
    e = e[~e.emp_id.isin(gone)].copy()
    if surge_dept:
        m = e.department == surge_dept
        e["workload"] = e.workload.astype(float)
        e.loc[m, "workload"] *= 1 + surge_pct/100
    out["employees"], out["skills"] = e, out["skills"][~out["skills"].emp_id.isin(gone)]
    if new_project:
        pid = f"NEW{len(out['projects'])+1}"
        out["projects"] = pd.concat([out["projects"], pd.DataFrame([[pid, new_project["name"], new_project["department"], new_project["priority"]]], columns=out["projects"].columns)], ignore_index=True)
        out["requirements"] = pd.concat([out["requirements"], pd.DataFrame([[pid, *q] for q in new_project["requirements"]], columns=out["requirements"].columns)], ignore_index=True)
    return out

def compare(base, scen):
    a, b = metrics(base), metrics(scen)
    return pd.DataFrame([{"metric":k, "baseline":a[k], "scenario":b[k], "difference":round(b[k]-a[k],1),
        "change %": round(100*(b[k]-a[k])/a[k],1) if a[k] else None} for k in a])

def mobility(d, role, top=10):
    """Readiness = mean progress to level 3 across skills held by half or more of the role."""
    e, s = d["employees"], d["skills"]
    holders = e[e.role == role].emp_id
    counts = s[s.emp_id.isin(holders)].skill.value_counts()
    profile = sorted(counts[counts >= max(1, len(holders)*.5)].index)
    rows = []
    for x in e[(e.role != role) & e.training_eligible].itertuples():
        have = dict(zip(s[s.emp_id == x.emp_id].skill, s[s.emp_id == x.emp_id].level))
        match = [k for k in profile if k in have]
        if not match: continue
        missing = [k for k in profile if have.get(k, 0) < 3]
        rows.append({"emp_id":x.emp_id,"current role":x.role,"potential role":role,"matching skills":", ".join(match),
            "training needed (to level 3)":", ".join(missing) or "none",
            "readiness %":round(100*sum(min(have.get(k,0),3)/3 for k in profile)/len(profile))})
    out = pd.DataFrame(rows)
    return out.sort_values("readiness %", ascending=False).head(top) if rows else out

def graph(d, dept):
    """Skill dependency network for one department."""
    G = nx.Graph()
    ids = set(d["employees"][d["employees"].department == dept].emp_id)
    for x in d["skills"][d["skills"].emp_id.isin(ids)].itertuples():
        G.add_node(x.emp_id, kind="Employee"); G.add_node(x.skill, kind="Skill"); G.add_edge(x.emp_id, x.skill)
    pids = set(d["projects"][d["projects"].department == dept].project_id)
    for q in d["requirements"][d["requirements"].project_id.isin(pids)].itertuples():
        G.add_node(q.project_id, kind="Project"); G.add_node(q.skill, kind="Skill"); G.add_edge(q.project_id, q.skill)
    return G
