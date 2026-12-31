"""Rule-based scenario parsing and question answering. No LLM, no code execution."""
import re
from twin import recovery as R, engine as E

NUM = {"one":1,"two":2,"three":3,"four":4,"five":5}
HELP = "I can answer about urgent risks, vulnerable departments, skill redundancy, who can fill a skill, and resignation, attrition, workload or new-project scenarios."

def _found(text, names):
    return [n for n in names if re.search(rf"\b{re.escape(str(n).lower())}\b", text)]

def _critical(d, dept, count):
    """Rank people by how scarce the required skills they qualify for are."""
    s, e = d["skills"], d["employees"]
    score = dict.fromkeys(e[e.department == dept].emp_id if dept else e.emp_id, 0.0)
    for q in d["requirements"].itertuples():
        ids = s[(s.skill == q.skill) & (s.level >= q.min_level)].emp_id
        for i in ids:
            if i in score: score[i] += 1/len(ids)
    return sorted(score, key=lambda i: (-score[i], i))[:count]

def parse(text, d):
    """Return (cfg, notes, question). A question means the request needs clarifying."""
    t = text.lower(); e = d["employees"]
    depts = _found(t, sorted(e.department.unique())); cfg, notes = {}, []
    if re.search(r"(allow|with) external hiring|hire externally", t): return None, [], "External hiring is not modelled yet."
    if len(depts) > 1: return None, [], f"Which one department do you mean: {', '.join(depts)}?"
    dept = depts[0] if depts else None
    ids = [i for i in re.findall(r"\be\d{3,}\b", t)]
    ids = [i.upper() for i in ids]
    if set(ids) - set(e.emp_id): return None, [], f"Unknown employee ID in: {', '.join(ids)}"
    m = re.search(r"(\d+(?:\.\d+)?)\s*%\s*(?:random )?attrition|attrition of (\d+(?:\.\d+)?)\s*%", t)
    if m:
        if dept: return None, [], "Random attrition applies to the whole organisation. Remove the department, or name a number of resignations."
        cfg["attrition_pct"] = float(m[1] or m[2])
    elif re.search(r"resign|leave|quit", t):
        c = re.search(r"\b(\d+|one|two|three|four|five)\b(?: critical)? (?:employees|people|employee)", t)
        if ids: cfg["remove"] = ids
        elif c:
            count = int(NUM.get(c[1], c[1]))
            cfg["remove"] = _critical(d, dept, count)
            notes.append(f"No names given, so I picked the most critical: {', '.join(cfg['remove'])}")
        else: return None, [], "How many people resign, or which employee IDs?"
    if re.search(r"workload|surge", t):
        m = re.search(r"(\d+(?:\.\d+)?)\s*%(?!\s*(?:random )?attrition)", t)
        if not m or not dept: return None, [], "Which department has the workload surge, and by what percentage?"
        cfg.update(surge_dept=dept, surge_pct=float(m[1]))
    if "new project" in t:
        skills = _found(t, sorted(d["skills"].skill.unique()))
        h = re.search(r"(\d+)\s*(?:hours|h\b)", t)
        if not (skills and h and dept): return None, [], "For a new project, give the department, required skills and hours per skill."
        cfg["new_project"] = dict(name="New project", department=dept, priority=3, requirements=[[k, 3, int(h[1])] for k in skills])
        notes.append("Assumed level 3 and priority 3 for the new project.")
    if "freeze" in t: notes.append("Hiring freeze noted: the model never adds external hires.")
    if not cfg: return None, notes, "I could not find a scenario. Mention resignations, attrition, a workload surge or a new project."
    if any(not 0 <= cfg.get(k, 0) <= 100 for k in ["attrition_pct","surge_pct"]): return None, [], "Percentages must be between 0 and 100."
    return cfg, notes, None

def run(d, cfg, training=True):
    base, hit, kept = R.prepare(d, cfg)
    rec, status = R.recommend(hit, kept, training)
    after, plan = R.apply(hit, kept, rec)
    table = {"original": R.state_metrics(d, base), "disrupted": R.state_metrics(hit, kept), "recovered": R.state_metrics(after, plan)}
    return dict(hit=hit, kept=kept, rec=rec, status=status, table=table)

def answer(question, d):
    """Return (text, evidence table or None), computed from the data."""
    t = question.lower(); risks = R.advanced_risks(d)
    cols = ["item","department","holders","priority","score","main driver"]
    if re.search(r"resign|leave|quit|attrition|workload|new project|recovery", t):
        cfg, notes, ask = parse(question, d)
        if ask: return ask, None
        a, b = run(d, cfg, False)["table"], run(d, cfg)["table"]
        o, x, y, z = a["original"], a["disrupted"], a["recovered"], b["recovered"]
        text = (f"Project coverage goes from {o['Project coverage %']}% to {x['Project coverage %']}% after the disruption. "
                f"Recovery gives {y['Project coverage %']}% with reassignment only and {z['Project coverage %']}% with training "
                f"(training assumed complete; see the timeline). " + " ".join(notes))
        import pandas as pd
        return text, pd.DataFrame({"original": o, "disrupted": x, "reassign only": y, "with training": z})
    skills = _found(t, d["skills"].skill.unique())
    if not skills and "cybersecurity" in t: return "No skill is named cybersecurity. Ask about a specific one, such as Network Security.", None
    if skills:
        have = d["skills"][d["skills"].skill == skills[0]].merge(d["employees"], on="emp_id")
        have["free hours"] = E.free_hours(have)
        out = have[have["free hours"] > 0].sort_values(["level","free hours"], ascending=False)[["emp_id","department","role","level","free hours"]]
        return f"{int((out.level >= 3).sum())} people with free time are qualified in {skills[0]} (level 3+); {int((out.level < 3).sum())} could be considered for training.", out
    if "department" in t and re.search(r"vulnerab|risk", t):
        g = risks.groupby("department").score.mean().round(1).sort_values(ascending=False)
        return f"{g.index[0]} is most vulnerable, with a mean requirement risk score of {g.iloc[0]} out of 100.", g.reset_index()
    if "redundan" in t:
        low = risks.sort_values(["holders","score"], ascending=[True, False]).head(5)
        return f"Lowest redundancy: {low['item'].iloc[0]} with {low.holders.iloc[0]} qualified people.", low[cols]
    if re.search(r"urgent|top|risk", t):
        top = risks.head(3)
        return "Most urgent: " + "; ".join(f"{r['item']} ({r.department}, score {r.score}, {r['main driver'].lower()})" for _, r in top.iterrows()) + ".", top[cols]
    return HELP, None
