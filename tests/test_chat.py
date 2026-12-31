import json, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
from twin import chat, llm, tools, data as D

d = D.generate()
CFG = llm.config({"LLM_API_KEY": "secret-key"})

def test_missing_key_and_demo():
    assert llm.config({}) is None
    h = []
    assert chat.reply(h, "Hi", d, None)["content"].startswith("Hello") and len(h) == 2

def test_context_and_tool_grounding():
    seen = []
    def fake(cfg, system, messages, specs):
        seen.append(list(messages))
        if messages[-1]["content"] == "What if E002 leaves?": return "", [("t1", "simulate", {"scenario": {"remove": ["E002"]}})], {"role": "assistant", "content": []}
        return "ok", [], {}
    h = []
    chat.reply(h, "What is workforce risk?", d, CFG, fake); chat.reply(h, "Give me an example", d, CFG, fake)
    assert seen[1][0]["content"] == "What is workforce risk?" and len(seen[1]) == 3
    m = chat.reply(h, "What if E002 leaves?", d, CFG, fake)
    result = json.loads(seen[-1][-1]["content"][0]["content"])
    assert m["tools"] == ["simulate"] and result["disrupted"]["Project coverage %"] <= result["with_training"]["Project coverage %"]

def test_tools_are_safe():
    assert "error" in json.loads(tools.run("simulate", {"scenario": {"remove": ["E999"]}}, d))
    assert "Employee 0" not in tools.run("employee", {"emp_id": "E001"}, d)
    for name in ["overview", "risks", "saved_scenarios"]: assert "error" not in json.loads(tools.run(name, {}, d))

@pytest.mark.parametrize("provider", ["anthropic", "openai"])
def test_http_success_and_failure(provider):
    body = {"content": [{"type": "text", "text": "hey"}], "choices": [{"message": {"content": "hey"}}]}
    status = [200]
    class Stub(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["content-length"])); self.send_response(status[0]); self.end_headers()
            self.wfile.write(json.dumps(body).encode())
        def log_message(self, *a): pass
    server = HTTPServer(("127.0.0.1", 0), Stub); threading.Thread(target=server.serve_forever, daemon=True).start()
    cfg = llm.config({"LLM_API_KEY": "secret-key", "LLM_PROVIDER": provider, "LLM_MODEL": "m", "LLM_BASE_URL": f"http://127.0.0.1:{server.server_port}"})
    h = []
    assert chat.reply(h, "Hi", d, cfg)["content"] == "hey"
    status[0] = 401
    m = chat.reply(h, "Hi", d, cfg); server.shutdown()
    assert m["error"] and "401" in m["content"] and "secret-key" not in m["content"]

def test_chat_page(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    at = AppTest.from_file(str(Path(__file__).parent.parent/"app.py"), default_timeout=200).run()
    at.button(key="nav_" + "AI Insights").click().run()
    at.chat_input[0].set_value("Hello").run(); at.chat_input[0].set_value("Top urgent risks?").run()
    assert not at.exception and len(at.chat_message) == 4
