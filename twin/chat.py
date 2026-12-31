"""Conversation manager: history, tool loop and clearly labelled demo mode."""
import re
from twin import llm, tools, assistant

SYSTEM = """You are the OrgTwin assistant: friendly, clear and conversational. Chat normally about greetings, general knowledge and code.
For anything about this organisation, call a tool and use only the figures it returns; never invent people, skills or results.
Say whether a figure is current data, a simulation or an assumption. You are read-only: you cannot save, delete or change anything.
If you are unsure, say so. Use Markdown where it helps and do not repeat introductions."""

def demo_reply(text, d):
    t = text.strip().lower()
    if re.fullmatch(r"(hi|hello|hey|good (morning|afternoon|evening))[\s!.,]*", t): return "Hello! How can I help?"
    if re.fullmatch(r"(thanks|thank you|ok|okay|great)[\s!.,]*", t): return "You're welcome."
    answer, table = assistant.answer(text, d)
    if answer == assistant.HELP:
        return "Demo mode can't hold a general conversation or follow context. " + assistant.HELP + " Add an API key for full chat."
    if table is not None: answer += "\n\n```\n" + table.head(8).to_string() + "\n```"
    return answer

def reply(history, text, d, cfg, send=llm.complete):
    """Append the exchange to history and return the assistant message."""
    used, failed = [], False
    if cfg is None: answer = demo_reply(text, d)
    else:
        messages = [{"role": m["role"], "content": m["content"]} for m in history[-20:] if not m.get("error")]
        while messages and messages[0]["role"] != "user": messages.pop(0)
        messages.append({"role": "user", "content": text})
        try:
            for _ in range(6):
                answer, calls, raw = send(cfg, SYSTEM, messages, tools.TOOLS)
                if not calls: break
                used += [name for _, name, _ in calls]
                messages += [raw, *llm.tool_results(cfg, [(i, tools.run(n, a, d)) for i, n, a in calls])]
            else: answer, failed = "I needed too many steps for that. Please narrow the question.", True
            if not answer.strip(): answer, failed = "The AI service returned an empty reply. Please try again.", True
        except llm.LLMError as ex: answer, failed = str(ex), True
    message = {"role": "assistant", "content": answer, "tools": used, "error": failed, "demo": cfg is None}
    # A failed turn is marked on both sides so it is not replayed to the model
    history += [{"role": "user", "content": text, "error": failed}, message]
    return message
