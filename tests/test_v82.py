import sqlite3
from pathlib import Path
from streamlit.testing.v1 import AppTest
from twin import data as D, network as N, store, learning

d = D.generate()

def test_graph():
    G = N.build(d)
    kinds = [a["kind"] for _, a in G.nodes(data=True)]
    assert kinds.count("Employee") == 120 and kinds.count("Project") == 12
    assert G.number_of_edges() == len(d["skills"]) + len(d["requirements"])
    data = N.build(d, "Data")
    assert {a["dept"] for _, a in data.nodes(data=True) if a["kind"] != "Skill"} == {"Data"}
    node = "E:E001"
    assert N.focus(G, node) == {node, *G.neighbors(node)} and N.focus(G, "E:none") == set()
    assert len(N.figure(G, node, isolate=True).data) == 5 and N.figure(G, light=True)

def test_empty_graph():
    empty = {k: v.iloc[0:0] for k, v in d.items()}
    assert N.build(empty).number_of_nodes() == 0 and N.figure(N.build(empty))

def test_database(tmp_path):
    p = str(tmp_path/"a.db")
    store.init(p)
    tables = {r[0] for r in sqlite3.connect(p).execute("select name from sqlite_master where type='table'")}
    assert tables == {*D.COLUMNS, "scenarios"}
    loaded, problem = store.load_data(p)
    assert problem is None and store.fingerprint(loaded) == store.fingerprint(d)
    store.save_scenario("one", {"remove": ["E002"]}, loaded, path=p)
    changed = {**d, "employees": d["employees"].assign(workload=30)}
    D.save_db(changed, p); store.init(p)
    assert (store.load_data(p)[0]["employees"].workload == 30).all() and store.names(p) == ["one"]
    store.rename("one", "two", p); assert store.load("two", p)[0]["scenario"] == {"remove": ["E002"]}
    store.delete("two", p); assert store.names(p) == []

def test_pages():
    at = AppTest.from_file(str(Path(__file__).parent.parent/"app.py"), default_timeout=200).run()
    at.button(key="nav_Skill network").click().run()
    next(s for s in at.selectbox if s.label.startswith("Search")).set_value("S:MLOps").run()
    assert not at.exception and any("MLOps" in m.value for m in at.markdown)
    at.button(key="nav_Learning Centre").click().run()
    assert not at.exception and len(at.tabs) == 5 and len(learning.metrics()) >= 8
