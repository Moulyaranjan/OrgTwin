import pytest
from streamlit.testing.v1 import AppTest
from pathlib import Path
from twin import data as D, twin3d

d = D.generate()
HIRE = [dict(skill="Penetration Testing", level=3, count=1, cost=1, recruit_weeks=4, onboard_weeks=2, hours=30)]
sim = twin3d.simulate(d, {"remove": ["E002","E003"]}, "E Combined", HIRE)

def test_frames_follow_engine():
    f = sim["frames"]
    assert [x["coverage"] for x in f[2:]] == pytest.approx(sim["result"]["timeline"], abs=.2)
    assert f[1]["state"]["E003"] == "Unavailable" and not any(a == "E003" for a, _, _ in f[-1]["edges"])

def test_hire_and_training_timing():
    f = sim["frames"]
    assert "SIM-H01" not in f[7]["state"] and f[8]["state"]["SIM-H01"] == "Newly hired"   # frame index = week + 1
    for emp, _, skill, _, start, _, training, _ in sim["result"]["schedule"]:
        if training and start and start <= 26 and (emp, skill) not in f[0]["skills"]:
            assert (emp, skill) not in f[1]["skills"] and (emp, skill) in f[int(start)+1]["skills"]
            if start > 1: assert (emp, skill) not in f[int(start)]["skills"]

def test_figure_and_no_change():
    fig = twin3d.figure(sim, dept=["Data"])
    assert len(fig.frames) == 28 and len(fig.data) == 6
    assert twin3d.figure(twin3d.simulate(d, {}, "A Redistribution", horizon=2)).frames

def test_twin_page():
    at = AppTest.from_file(str(Path(__file__).parent.parent/"app.py"), default_timeout=200).run()
    at.button(key="nav_" + "Digital Twin").click().run(); at.multiselect[0].set_value(["E002"]).run()
    assert not at.exception and not at.error

def test_canvas_payload():  # 12 projects + 2 handover items for the 2 leavers
    from twin import canvas3d
    fig = twin3d.figure(sim, show=("Assignments","Skills","Requirements"))
    nodes = {t.name: len(t.x) for t in fig.data if t.mode != "lines"}
    assert nodes["Employees"] == 120 and nodes["Projects"] == 14 and nodes["Skills"] > 0
    assert all(len(t.x) for t in fig.data)
    page = canvas3d.html(fig)
    assert "__DATA__" not in page and "WEBGL" not in page.upper().split("<SCRIPT>")[1] and len(fig.frames) == 28
