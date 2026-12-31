from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent/"app.py")
def start(**query):
    at = AppTest.from_file(APP, default_timeout=200)
    for k, v in query.items(): at.query_params[k] = v
    return at.run()
def press(at, key):
    at.button(key=key).click().run(); assert not at.exception
    return at.session_state["page"]
def widget(items, label): return next(w for w in items if w.label.startswith(label))

def test_history():
    at = start()
    assert at.button(key="back").disabled and at.button(key="forward").disabled
    for p in ["Explorer", "Skill network", "Risk intelligence"]: press(at, "nav_" + p)
    at.run(); assert at.session_state["history"] == ["Command Centre", "Explorer", "Skill network", "Risk intelligence"]
    assert [press(at, "back") for _ in range(3)] == ["Skill network", "Explorer", "Command Centre"]
    assert press(at, "forward") == "Explorer"
    press(at, "nav_Digital Twin")
    assert at.session_state["history"] == ["Command Centre", "Explorer", "Digital Twin"] and at.button(key="forward").disabled

def test_refresh_invalid_breadcrumb_and_switcher():
    assert start(page="Comparison").session_state["page"] == "Comparison"
    at = start(page="<bad>")
    assert at.session_state["page"] == "Command Centre"
    widget(at.selectbox, "Page name").set_value("Skill network").run()
    assert at.session_state["page"] == "Skill network" and at.query_params["page"] == "Skill network"
    assert press(at, "crumb_1") == "Explorer"

def test_inputs_survive_navigation():
    at = start(page="Explorer")
    widget(at.text_input, "Search by").set_value("E003").run()
    widget(at.multiselect, "Departments").set_value(["Security"]).run()
    press(at, "nav_Scenario simulator")
    widget(at.multiselect, "Resignations").set_value(["E002"]).run()
    widget(at.slider, "Random attrition").set_value(10).run()
    press(at, "back"); at.run()
    assert widget(at.text_input, "Search by").value == "E003" and widget(at.multiselect, "Departments").value == ["Security"]
    press(at, "forward")
    assert widget(at.multiselect, "Resignations").value == ["E002"] and widget(at.slider, "Random attrition").value == 10
    at.sidebar.toggle[0].set_value(False).run()
    assert not at.exception and widget(at.slider, "Random attrition").value == 10

def test_unsaved_warning():
    at = start(page="Data and export")
    at.session_state["unsaved"] = "test input"
    at.button(key="nav_Explorer").click().run()
    assert at.session_state["page"] == "Data and export" and "test input" in at.warning[0].value
    assert press(at, "leave") == "Explorer"
