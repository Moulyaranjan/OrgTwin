from twin.nav import ALL as NAV_PAGES
import pandas as pd
from streamlit.testing.v1 import AppTest
from twin import data as D, assistant as A, recovery as R, store

def button(at, label): return next(b for b in at.button if b.label == label)
def goto(at, page):
    at.button(key="nav_" + page).click().run()
    assert not at.exception, (page, at.exception[0].message)

def test_pages_and_flows(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path/"t.db")
    at = AppTest.from_file("../app.py", default_timeout=200).run()
    for page in NAV_PAGES: goto(at, page)
    goto(at, "Scenario builder"); button(at, "Confirm and run").click().run(); assert store.names() == ["Scenario A"]
    for page in ["Comparison","Recovery timeline and report"]: goto(at, page)
    goto(at, "Recovery workflow"); button(at, "Run simulation").click().run(); assert not at.exception
    goto(at, "Strategy dashboard"); button(at, "Generate strategies").click().run()
    at.slider(key="wEstimated cost").set_value(10).run(); button(at, "Save permanently").click().run(); assert not at.exception
    goto(at, "Saved scenarios"); button(at, "Load into dashboard").click().run()
    at.text_input[0].set_value("Renamed").run(); button(at, "Rename").click().run(); assert "Renamed" in store.names()
    before = len(store.names()); at.checkbox[0].check().run(); button(at, "Delete").click().run()
    assert not at.exception and len(store.names()) == before - 1

def test_consistency(tmp_path):
    d = D.generate(); cfg = {"remove": ["E002"]}
    _, hit, kept = R.prepare(d, cfg)
    assert A.run(d, cfg)["table"]["disrupted"] == R.state_metrics(hit, kept)
    store.save_scenario("a", cfg, d, path=tmp_path/"x.db")
    other = D.generate(seed=8)
    assert store.scenarios(d, tmp_path/"x.db") == {"a": cfg} and store.scenarios(other, tmp_path/"x.db") == {}
    d["employees"]["training_eligible"] = "no"
    assert D.validate(d)

def test_sample_data_imports():
    files = {k: pd.read_csv(f"sample_data/{k}.csv") for k in D.COLUMNS}
    assert D.validate(files) == []
