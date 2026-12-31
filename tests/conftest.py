import pytest

@pytest.fixture(autouse=True)
def temp_prefs(tmp_path, monkeypatch):
    monkeypatch.setenv("ORGTWIN_PREFS", str(tmp_path/"prefs.json"))

@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    from twin import store
    monkeypatch.setattr(store, "DB", str(tmp_path/"test.db"))
