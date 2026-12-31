"""Skill network: graph building, selection, layout and page. Only relationships present in the data."""
import math, plotly.graph_objects as go, networkx as nx, streamlit as st
from twin import prefs, state

KINDS = {"Employee": ("#3B82F6", 9, "circle"), "Skill": ("#F59E0B", 16, "square"), "Project": ("#10B981", 19, "diamond")}

def build(d, dept=None):
    """Typed node keys avoid clashes between identical names."""
    e, s, p, r = d["employees"], d["skills"], d["projects"], d["requirements"]
    if dept: e, p = e[e.department == dept], p[p.department == dept]
    G = nx.Graph()
    for x in e.itertuples(): G.add_node(f"E:{x.emp_id}", kind="Employee", label=f"{x.name} ({x.emp_id})", dept=x.department)
    for x in p.itertuples(): G.add_node(f"P:{x.project_id}", kind="Project", label=f"{x.name} ({x.project_id})", dept=x.department)
    def skill(k):
        G.add_node(f"S:{k}", kind="Skill", label=k, dept="")
        return f"S:{k}"
    for x in s[s.emp_id.isin(e.emp_id)].itertuples(): G.add_edge(f"E:{x.emp_id}", skill(x.skill), level=x.level)
    for x in r[r.project_id.isin(p.project_id)].itertuples(): G.add_edge(f"P:{x.project_id}", skill(x.skill), level=x.min_level)
    return G

def focus(G, node):
    return {node, *G.neighbors(node)} if node in G else set()

def layout(G):
    """Rings: projects inside, skills in the middle, employees outside, ordered by department."""
    pos = {}
    for kind, radius in [("Project", 1.0), ("Skill", 2.3), ("Employee", 4.0)]:
        nodes = sorted((n for n in G if G.nodes[n]["kind"] == kind), key=lambda n: (G.nodes[n]["dept"], n))
        for i, n in enumerate(nodes):
            a = 2*math.pi*i/max(len(nodes), 1)
            rr = radius + (.35*(i % 2) if kind != "Project" else 0)
            pos[n] = (rr*math.cos(a), rr*math.sin(a))
    return pos

def figure(G, selected=None, kinds=tuple(KINDS), isolate=False, light=False):
    pos, near = layout(G), focus(G, selected)
    show = {n for n in G if G.nodes[n]["kind"] in kinds and (not isolate or not near or n in near)}
    ink, faint = ("#172033", "rgba(100,116,139,.22)") if light else ("#F3F5F8", "rgba(148,163,184,.18)")
    fig = go.Figure()
    for hot, colour, width in [(False, faint, .8), (True, "#EC4899", 2.2)]:
        xs, ys = [], []
        for u, v in G.edges:
            if u in show and v in show and (selected in (u, v)) == hot:
                xs += [pos[u][0], pos[v][0], None]; ys += [pos[u][1], pos[v][1], None]
        fig.add_scatter(x=xs, y=ys, mode="lines", line=dict(color=colour, width=width), hoverinfo="skip", showlegend=False)
    for kind, (colour, size, symbol) in KINDS.items():
        ns = [n for n in G if n in show and G.nodes[n]["kind"] == kind]
        text = [(n[2:] if kind != "Skill" else G.nodes[n]["label"]) if (kind != "Employee" and not near) or n in near else "" for n in ns]
        fig.add_scatter(x=[pos[n][0] for n in ns], y=[pos[n][1] for n in ns], mode="markers+text", name=kind, text=text, textposition="top center",
            textfont=dict(color=ink, size=11), customdata=ns, hovertext=[f"{G.nodes[n]['label']}<br>{G.degree[n]} connections" for n in ns], hoverinfo="text",
            marker=dict(symbol=symbol, color=colour, size=[size*1.6 if n == selected else size for n in ns], opacity=[1 if not near or n in near else .2 for n in ns]))
    fig.update_layout(height=640, margin=dict(l=0, r=0, t=30, b=0), legend=dict(orientation="h", y=1.04), clickmode="event+select", dragmode="pan",
        xaxis=dict(visible=False), yaxis=dict(visible=False, scaleanchor="x"))
    return fig

def details(d, node):
    kind, key = ("Employee", "Skill", "Project")["ESP".index(node[0])], node[2:]
    e, s, p, r = d["employees"].set_index("emp_id"), d["skills"], d["projects"].set_index("project_id"), d["requirements"]
    if kind == "Employee":
        x, own = e.loc[key], s[s.emp_id == key]
        st.markdown(f"#### {x['name']}\n{x.role} · {x.department}")
        st.dataframe(own[["skill","level"]], hide_index=True)
        st.caption("Projects needing a skill this person has at the required level (not an assignment record):")
        fits = r.merge(own, on="skill").query("level >= min_level")
        st.dataframe(fits[["project_id","skill","level","min_level"]], hide_index=True)
    elif kind == "Skill":
        own, need = s[s.skill == key], r[r.skill == key]
        st.markdown(f"#### {key}\nHeld by **{own.emp_id.nunique()}** people" + (f", average level **{own.level.mean():.1f}**" if len(own) else ""))
        holders = own.join(e[["name","department"]], on="emp_id")
        st.dataframe(holders[["name","emp_id","department","level"]], hide_index=True)
        st.caption("Projects requiring it")
        st.dataframe(need.join(p[["department","priority"]], on="project_id")[["project_id","department","priority","min_level","hours"]], hide_index=True)
    else:
        x, need = p.loc[key], r[r.project_id == key]
        st.markdown(f"#### {x['name']}\n{x.department} · priority {x.priority} (3 is highest)")
        st.dataframe(need.assign(qualified=[int(((s.skill == q.skill) & (s.level >= q.min_level)).sum()) for q in need.itertuples()])[["skill","min_level","hours","qualified"]], hide_index=True)

def page(d):
    st.markdown("Explore how employees, skills and projects are connected across your organisation.")
    with st.expander("How to use this network"):
        st.write("Click a node or search for it to highlight its connections. Drag to pan, scroll to zoom. Lines mean 'has this skill' or 'project requires this skill'. The layout is for readability; distance has no meaning.")
    a, b = st.columns(2)
    dept = a.selectbox("Department", ["All departments", *sorted(d["employees"].department.unique())])
    kinds = b.multiselect("Show", list(KINDS), list(KINDS))
    G = build(d, None if dept == "All departments" else dept)
    if not G.number_of_nodes(): st.info("There are no employees or projects for this selection."); return
    if "net_pending" in st.session_state: st.session_state.net_find = st.session_state.pop("net_pending")
    if st.session_state.get("net_find") not in G: st.session_state.net_find = state.recall("net_find") if state.recall("net_find") in G else None
    version = st.session_state.setdefault("net_version", 0)
    def reset(clear):
        if clear: st.session_state.net_find = None
        st.session_state.net_version += 1
    a, b, c, e = st.columns([4, 1.3, 1.3, 1.2])
    node = a.selectbox("Search name, ID, skill or project", sorted(G, key=lambda n: G.nodes[n]["label"]), index=None, key="net_find",
                       format_func=lambda n: f"{G.nodes[n]['kind']}: {G.nodes[n]['label']}")
    isolate = b.toggle("Isolate", help="Show only the selected node and its neighbours")
    c.button("Clear selection", on_click=reset, args=(True,))
    e.button("Fit view", on_click=reset, args=(False,))
    lonely = [G.nodes[n]["label"] for n in nx.isolates(G)]
    if lonely: st.info(f"No recorded connections: {', '.join(lonely[:8])}")
    if not G.number_of_edges(): st.info("No relationships are recorded for this selection.")
    left, right = st.columns([2.3, 1])
    with left:
        event = st.plotly_chart(figure(G, node, kinds, isolate, prefs.load()["theme"] == "light"), key=f"net_{version}_{dept}",
                                on_select="rerun", selection_mode="points", config={"scrollZoom": True, "displaylogo": False})
    points = event.selection.points if event and event.selection else []
    clicked = points[0].get("customdata") if points else None
    clicked = clicked[0] if isinstance(clicked, list) else clicked
    if clicked and clicked != node:
        st.session_state.net_pending = clicked; st.session_state.net_version += 1; st.rerun()
    with right.container(border=True):
        if node: details(d, node)
        else: st.write(f"Select a node to see details. {G.number_of_nodes()} nodes, {G.number_of_edges()} relationships.")
