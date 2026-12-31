"""3D digital twin: frames come from the strategy engine's schedule; no random data."""
import math, numpy as np, pandas as pd, plotly.graph_objects as go
from twin import recovery as R, strategy as S, timeline as T

COLORS = {"Healthy":"#2DD4BF","Overloaded":"#FB923C","At risk":"#F43F5E","Unavailable":"#64748B","Training":"#A78BFA","Newly hired":"#38BDF8"}

def simulate(d, cfg, strategy="E Combined", hires=(), horizon=26, ramp=4):
    """Return frames: baseline, disruption, then one per week."""
    base, hit, kept = R.prepare(d, cfg)
    res = S.evaluate(hit, kept, strategy, hires=list(hires), horizon=horizon, ramp=ramp)
    data, ready = S.add_hires(hit, hires if S.STRATEGIES[strategy][1] else [])
    keep = pd.DataFrame(res["keep"], columns=R.PLAN)
    sched = pd.DataFrame(res["schedule"], columns=R.PLAN + ["start","ramped","training","min_level"])
    frames = [_frame("Baseline", d, base), _frame("Disruption", hit, kept, gone=set(d["employees"].emp_id) - set(hit["employees"].emp_id))]
    gone = frames[1]["gone"]
    for w in range(1, horizon+1):
        f = np.array([0 if pd.isna(s) else T.productivity(w, s, ramp if r else 0) for s, r in zip(sched.start, sched.ramped)], dtype=float)
        now = sched.assign(hours=sched.hours.astype(float)*f, training_hours=sched.training.astype(int))[f > 0]
        after, plan = R.apply(data, keep, now)
        arrived = {i for i, (wk, _) in ready.items() if w > wk}
        hidden = set(ready) - arrived
        after = {**after, "employees": after["employees"][~after["employees"].emp_id.isin(hidden)], "skills": after["skills"][~after["skills"].emp_id.isin(hidden)]}
        training = set(sched[sched.training & (sched.start > w)].emp_id)
        frames.append(_frame(f"Week {w}", after, plan, gone, arrived, training))
    return {"frames": frames, "everyone": _merge(d, data), "result": res}

def _merge(d, data):
    extra = data["employees"][~data["employees"].emp_id.isin(d["employees"].emp_id)]
    return {**data, "employees": pd.concat([d["employees"], extra], ignore_index=True),
            "skills": pd.concat([d["skills"], data["skills"][data["skills"].emp_id.isin(extra.emp_id)]], ignore_index=True)}

def _frame(label, d, plan, gone=frozenset(), hired=frozenset(), training=frozenset()):
    e, s = d["employees"], d["skills"]
    load = e.set_index("emp_id").workload + plan.groupby("emp_id").hours.sum().reindex(e.emp_id).fillna(0)
    critical = set()
    for q in d["requirements"].itertuples():
        ids = s[(s.skill == q.skill) & (s.level >= q.min_level)].emp_id
        if len(ids) == 1: critical |= set(ids)
    state = {}
    for x in e.itertuples():
        state[x.emp_id] = ("Training" if x.emp_id in training else "Newly hired" if x.emp_id in hired
            else "Overloaded" if load[x.emp_id] > x.capacity + .5 else "At risk" if x.emp_id in critical else "Healthy")
    state.update({i: "Unavailable" for i in gone})
    gap = R.open_demand(d, plan)
    tot = gap.groupby("project_id")[["hours","open"]].sum()
    return {"label": label, "state": state, "load": load.round(1).to_dict(), "gone": set(gone),
            "edges": plan[plan.hours > .05][["emp_id","project_id","hours"]].values.tolist(), "skills": set(zip(s.emp_id, s.skill)),
            "projects": (100*(1 - tot.open/tot.hours.where(tot.hours > 0))).fillna(100).round(1).to_dict(),
            "coverage": round(100*(1 - gap.open.sum()/gap.hours.sum()), 1) if gap.hours.sum() else 100.0}

def positions(d, projects):
    depts = sorted(d["employees"].department.unique())
    pos = {}
    for k, dept in enumerate(depts):
        angle = 2*math.pi*k/len(depts)
        for j, i in enumerate(d["employees"][d["employees"].department == dept].emp_id):
            r, t = .9*math.sqrt(j + .5), j*2.39996   # sunflower cluster per department
            pos[i] = (math.cos(angle)*15 + r*math.cos(t), math.sin(angle)*15 + r*math.sin(t), (j % 5)*.9)
    for names, radius, z in [(sorted(projects), 6, 5), (sorted(set(d["skills"].skill) | set(d["requirements"].skill)), 9, 11)]:
        for j, n in enumerate(names):
            a = 2*math.pi*j/max(len(names), 1)
            pos[n] = (math.cos(a)*radius, math.sin(a)*radius, z)
    return pos

def _lines(pairs, pos):
    xyz = [[], [], []]
    for a, b in pairs:
        for k in range(3): xyz[k] += [pos[a][k], pos[b][k], None]
    return xyz

def figure(sim, dept=(), project=(), skill=(), show=("Assignments","Skills","Requirements"), speed=900):
    everyone, frames = sim["everyone"], sim["frames"]
    e, req = everyone["employees"], everyone["requirements"]
    pos = positions(everyone, set(req.project_id) | set(everyone["projects"].project_id))
    ids, pids = set(e.emp_id), set(everyone["projects"].project_id)
    if dept: ids &= set(e[e.department.isin(dept)].emp_id)
    if skill:
        ids &= set(everyone["skills"][everyone["skills"].skill.isin(skill)].emp_id); pids &= set(req[req.skill.isin(skill)].project_id)
    if project:
        pids &= set(project)
        ids &= {a for f in frames for a, b, _ in f["edges"] if b in pids}
    ids, pids = sorted(ids), sorted(pids)
    skills = sorted(set(skill) or set(req[req.project_id.isin(pids)].skill))
    role = dict(zip(e.emp_id, e.role))
    def traces(f):
        def line(pairs, name, color, width, on):
            x, y, z = _lines(pairs if on in show else [], pos)
            return go.Scatter3d(x=x, y=y, z=z, mode="lines", name=name, line=dict(color=color, width=width), hoverinfo="skip")
        here = [i for i in ids if i in f["state"]]
        at = lambda names, k: [pos[n][k] for n in names]
        return [line([(a, b) for a, b, _ in f["edges"] if a in ids and b in pids], "Assignments", "#38BDF8", 4, "Assignments"),
            line([(a, b) for a, b in sorted(f["skills"]) if a in here and b in skills], "Skills", "rgba(167,139,250,.25)", 1, "Skills"),
            line([(q.project_id, q.skill) for q in req.itertuples() if q.project_id in pids and q.skill in skills], "Requirements", "rgba(250,204,21,.5)", 2, "Requirements"),
            go.Scatter3d(x=at(here,0), y=at(here,1), z=at(here,2), mode="markers", name="Employees",
                marker=dict(size=[8 if f["state"][i] != "Healthy" else 5 for i in here], color=[COLORS[f["state"][i]] for i in here]),
                hovertext=[f"{i} · {role[i]}<br>{f['state'][i]} · {f['load'].get(i, 0)} h" for i in here], hoverinfo="text"),
            go.Scatter3d(x=at(pids,0), y=at(pids,1), z=at(pids,2), mode="markers+text", name="Projects", text=pids,
                marker=dict(size=13, symbol="diamond", color=["#F43F5E" if f["projects"].get(p, 100) < 50 else "#FACC15" if f["projects"].get(p, 100) < 99 else "#2DD4BF" for p in pids]),
                hovertext=[f"{p}: {f['projects'].get(p, 100)}% covered" for p in pids], hoverinfo="text"),
            go.Scatter3d(x=at(skills,0), y=at(skills,1), z=at(skills,2), mode="markers+text", name="Skills", text=skills,
                marker=dict(size=5, symbol="square", color="#A78BFA"), hoverinfo="text", hovertext=skills)]
    title = lambda f: f"{f['label']} · project coverage {f['coverage']}%"
    step = lambda dur: dict(frame=dict(duration=dur, redraw=True), mode="immediate", transition=dict(duration=0))
    hidden = dict(visible=False)
    fig = go.Figure(data=traces(frames[0]), frames=[go.Frame(data=traces(f), name=f["label"], layout=dict(title_text=title(f))) for f in frames])
    fig.update_layout(title_text=title(frames[0]), height=720, paper_bgcolor="#0B1020", font_color="#E2E8F0", uirevision="twin",
        scene=dict(xaxis=hidden, yaxis=hidden, zaxis=hidden, bgcolor="#0B1020"), margin=dict(l=0, r=0, t=50, b=0),
        updatemenus=[dict(type="buttons", direction="left", x=0, y=0, bgcolor="#1E293B", buttons=[
            dict(label="▶ Play", method="animate", args=[None, {**step(speed), "fromcurrent": True}]),
            dict(label="❚❚ Pause", method="animate", args=[[None], step(0)]),
            dict(label="↺ Reset", method="animate", args=[["Baseline"], step(0)])])],
        sliders=[dict(x=.25, len=.73, steps=[dict(label=f["label"], method="animate", args=[[f["label"]], step(0)]) for f in frames])])
    return fig

def labels(sim):
    """Department name positions for the canvas view."""
    depts = sorted(sim["everyone"]["employees"].department.unique())
    return [[n, math.cos(2*math.pi*k/len(depts))*21, math.sin(2*math.pi*k/len(depts))*21, 0] for k, n in enumerate(depts)]
