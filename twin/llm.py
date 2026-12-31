"""Provider-neutral LLM client over HTTPS (standard library only)."""
import json, urllib.request, urllib.error

PROVIDERS = {"anthropic": ("https://api.anthropic.com", "claude-sonnet-5-6"), "openai": ("https://api.openai.com/v1", "")}

class LLMError(Exception): pass

def config(env):
    """Return settings, or None when no key is set (demo mode)."""
    key = env.get("LLM_API_KEY")
    if not key: return None
    provider = env.get("LLM_PROVIDER", "anthropic").lower()
    if provider not in PROVIDERS: raise LLMError("LLM_PROVIDER must be 'anthropic' or 'openai'.")
    base, model = PROVIDERS[provider]
    model = env.get("LLM_MODEL") or model
    if not model: raise LLMError("Set LLM_MODEL for this provider.")
    return {"provider": provider, "key": key, "model": model, "base": (env.get("LLM_BASE_URL") or base).rstrip("/")}

def _post(url, headers, body, timeout=60):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return json.load(r)
    except urllib.error.HTTPError as ex:
        hint = {401: "Check your API key.", 403: "The key lacks access.", 404: "Check the model name and base URL.", 429: "Rate limit or quota reached."}.get(ex.code, "Try again later.")
        raise LLMError(f"The AI service returned HTTP {ex.code}. {hint}") from None
    except (urllib.error.URLError, TimeoutError, OSError): raise LLMError("Could not reach the AI service (network problem or timeout).") from None
    except ValueError: raise LLMError("The AI service sent an unreadable response.") from None

def complete(cfg, system, messages, tools):
    """Return (text, [(id, tool name, arguments)], messages to append for this reply)."""
    try:
        if cfg["provider"] == "anthropic":
            data = _post(cfg["base"] + "/v1/messages", {"x-api-key": cfg["key"], "anthropic-version": "2023-06-01"},
                {"model": cfg["model"], "max_tokens": 4000, "system": system, "messages": messages,
                 "tools": [{"name": n, "description": d, "input_schema": s} for n, d, s in tools]})
            blocks = data["content"]
            text = "".join(b["text"] for b in blocks if b["type"] == "text")
            calls = [(b["id"], b["name"], b["input"]) for b in blocks if b["type"] == "tool_use"]
            if data.get("stop_reason") == "max_tokens": text += "\n\n*(Reply cut off at the length limit.)*"; calls = []
            return text, calls, {"role": "assistant", "content": blocks}
        data = _post(cfg["base"] + "/chat/completions", {"authorization": "Bearer " + cfg["key"]},
            {"model": cfg["model"], "messages": [{"role": "system", "content": system}, *messages],
             "tools": [{"type": "function", "function": {"name": n, "description": d, "parameters": s}} for n, d, s in tools]})
        msg = data["choices"][0]["message"]
        calls = [(c["id"], c["function"]["name"], json.loads(c["function"]["arguments"] or "{}")) for c in msg.get("tool_calls") or []]
        return msg.get("content") or "", calls, msg
    except (KeyError, IndexError, TypeError, json.JSONDecodeError): raise LLMError("The AI service sent an unexpected response.") from None

def tool_results(cfg, results):
    """results: [(id, json string)]."""
    if cfg["provider"] == "anthropic":
        return [{"role": "user", "content": [{"type": "tool_result", "tool_use_id": i, "content": c} for i, c in results]}]
    return [{"role": "tool", "tool_call_id": i, "content": c} for i, c in results]
