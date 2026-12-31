import streamlit as st

GROUPS = [("WORKSPACE", [("Overview", "dashboard", ["Command Centre"]), ("People & Skills", "groups", ["Explorer", "Skill network"]),
      ("Workforce Digital Twin", "hub", ["Digital Twin"]), ("Workforce Insights", "insights", ["Risk intelligence", "Talent mobility", "Optimiser"])]),
    ("PLANNING", [("Simulations & Planning", "science", ["Scenario simulator", "Scenario builder", "Strategy dashboard"]),
      ("Scenarios & Recovery", "restore", ["Recovery workflow", "Recovery timeline and report", "Saved scenarios", "Comparison"])]),
    ("INTELLIGENCE", [("OrgTwin AI", "smart_toy", ["AI Insights"]), ("Reports & Exports", "download", ["Data and export"])]),
    ("LEARN", [("OrgTwin Learning Centre", "school", ["Learning Centre"])])]
ALL = [p for _, items in GROUPS for *_, pages in items for p in pages]

def section(page): return next(label for _, items in GROUPS for label, _, pages in items if page in pages)

def init():
    """Start from the page in the address bar, so a browser refresh keeps your place."""
    if "history" not in st.session_state:
        start = st.query_params.get("page")
        st.session_state.page = start if start in ALL else ALL[0]
        st.session_state.history, st.session_state.hpos = [st.session_state.page], 0

def _show(page):
    st.session_state.page = page
    st.session_state.unsaved = st.session_state.leaving = None

def go(page, force=False):
    """Every sidebar button, link, breadcrumb and switcher goes through here."""
    init()
    if page not in ALL or page == st.session_state.page: return
    if st.session_state.get("unsaved") and not force: st.session_state.leaving = ("go", page); return
    history = st.session_state.history[:st.session_state.hpos + 1] + [page]
    st.session_state.history = history[-50:]
    st.session_state.hpos = len(st.session_state.history) - 1
    _show(page)

def step(delta, force=False):
    init()
    i = st.session_state.hpos + delta
    if not 0 <= i < len(st.session_state.history): return
    if st.session_state.get("unsaved") and not force: st.session_state.leaving = ("step", delta); return
    st.session_state.hpos = i
    _show(st.session_state.history[i])

def _jump():
    target = st.session_state.jump
    st.session_state.jump = None
    if target: go(target)

def crumbs(page):
    """(label, target page or None for the current level)."""
    group, label, pages = next((g, l, p) for g, items in GROUPS for l, _, p in items if page in p)
    first = dict(GROUPS)[group][0][2][0]
    out = [(group.title(), None if page == first else first), (label, None if page == pages[0] else pages[0])]
    if len(pages) > 1: out.append((page, None))
    return out

def bar(page):
    with st.container(key="navbar", horizontal=True, vertical_alignment="center"):
        h, i = st.session_state.history, st.session_state.hpos
        st.button("← Back", key="back", on_click=step, args=(-1,), disabled=i == 0, help=f"Back to {h[i-1]}" if i else "No earlier page")
        st.button("→ Forward", key="forward", on_click=step, args=(1,), disabled=i >= len(h)-1, help=f"Forward to {h[i+1]}" if i < len(h)-1 else "No later page")
        for n, (label, target) in enumerate(crumbs(page)):
            if n: st.markdown("›", width="content")
            if target: st.button(label, key=f"crumb_{n}", on_click=go, args=(target,), type="tertiary")
            else: st.markdown(f"**{label}**", width="content")
        with st.popover("Go to page", icon=":material/search:"):
            st.selectbox("Page name", ALL, index=None, key="jump", on_change=_jump, format_func=lambda p: p if section(p) == p else f"{p} · {section(p)}", placeholder="Type a page name")
    leaving = st.session_state.get("leaving")
    if leaving:
        st.warning(f"Leaving this page discards {st.session_state.unsaved}.")
        a, b = st.columns(2)
        a.button("Stay on this page", key="stay", on_click=lambda: st.session_state.update(leaving=None))
        b.button("Leave and discard", key="leave", on_click=go if leaving[0] == "go" else step, args=(leaving[1], True))

def sidebar(expand):
    current = st.session_state.page
    def button(page, label, icon=None):
        st.button(label, key=f"nav_{page}", on_click=go, args=(page,), help=f"Open {page}", use_container_width=True,
                  icon=f":material/{icon}:" if icon else None, type="primary" if page == current else "tertiary")
    with st.sidebar:
        for title, items in GROUPS:
            st.caption(title)
            for label, icon, pages in items:
                if len(pages) == 1: button(pages[0], label, icon)
                else:
                    with st.expander(label, expanded=expand or current in pages, icon=f":material/{icon}:"):
                        for p in pages: button(p, p)
    return current
