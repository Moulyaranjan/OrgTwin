import os, streamlit as st
from twin import chat, llm, store

CSS = """<style>[data-testid="stChatMessage"]{border-radius:16px;padding:12px 16px;max-width:85%;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){flex-direction:row-reverse;margin-left:auto;background:color-mix(in srgb,var(--accent) 16%,var(--surface))}
@media(max-width:700px){[data-testid="stChatMessage"]{max-width:100%}}</style>"""

def _settings():
    env = dict(os.environ)
    try: env.update({k: str(v) for k, v in st.secrets.items() if k.startswith("LLM_")})
    except Exception: pass  # no secrets file
    return env

def render(d):
    st.markdown(CSS, unsafe_allow_html=True)
    try: cfg = llm.config(_settings())
    except llm.LLMError as ex: st.error(str(ex)); cfg = None
    if cfg: st.caption(f"AI mode: {cfg['provider']} · {cfg['model']}. Messages and requested workforce figures (IDs, not names) are sent to this provider.")
    else: st.warning("Demo mode: rule-based replies, not generative AI. Set LLM_API_KEY for conversation.")
    chats = st.session_state.setdefault("chats", [[]])
    a, b, c = st.columns([3, 1, 1])
    if b.button("＋ New chat") and chats[-1]:
        chats.append([]); st.session_state.chat_id = len(chats) - 1
    st.session_state.setdefault("chat_id", 0)
    st.session_state.chat_id = min(st.session_state.chat_id, len(chats) - 1)
    i = a.selectbox("Conversation", range(len(chats)), key="chat_id", label_visibility="collapsed",
        format_func=lambda n: next((m["content"][:45] for m in chats[n] if m["role"] == "user"), f"New conversation {n+1}"))
    with c.popover("Clear"):
        if st.button("Yes, clear this chat"): chats[i].clear(); st.rerun()
    mark = store.fingerprint(d)
    if st.session_state.get("chat_data", mark) != mark: st.info("The dataset changed. Earlier answers refer to the previous data.")
    st.session_state.chat_data = mark
    box = st.container()
    def show(m):
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m["role"] == "assistant":
                if m.get("tools"): st.caption("Calculated with: " + ", ".join(m["tools"]))
                with st.popover("Copy"): st.code(m["content"], language=None)
    with box:
        for m in chats[i]: show(m)
    text = st.chat_input("Message OrgTwin")
    if text:
        with box:
            show({"role": "user", "content": text})
            with st.spinner("Thinking…"): chat.reply(chats[i], text, d, cfg)
        st.rerun()
