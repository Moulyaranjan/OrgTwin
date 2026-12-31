from pathlib import Path
from streamlit.testing.v1 import AppTest
from twin import nav, prefs

APP = str(Path(__file__).parent.parent/"app.py")

def test_navigation_theme_tour_and_filters():
    assert len(nav.ALL) == len(set(nav.ALL)) == 17
    at = AppTest.from_file(APP, default_timeout=200).run()
    next(b for b in at.button if b.label == "Skip tour").click().run()
    at.sidebar.toggle[0].set_value(False).run()
    assert prefs.load()["theme"] == "light" and prefs.load()["tour_done"]
    at.button(key="nav_Explorer").click().run()
    at.text_input[0].set_value("E003").run()
    assert not at.exception and len(at.dataframe[0].value) == 1
    
    next(t for t in at.toggle if t.label == "Animated background").set_value(False).run()
    assert not at.exception and prefs.load()["animation"] is False

def test_theme_change_keeps_page_state():
    at = AppTest.from_file(APP, default_timeout=200).run()
    at.button(key="nav_Explorer").click().run(); at.text_input[0].set_value("E003").run()
    at.sidebar.toggle[0].set_value(False).run()
    assert not at.exception and at.text_input[0].value == "E003" and prefs.load()["theme"] == "light"
    at.sidebar.toggle[0].set_value(True).run()
    assert at.text_input[0].value == "E003"
