"""Design tokens, global CSS, theme switching, animated background, headers and cards."""
import html, streamlit as st
from pathlib import Path
from streamlit import config
from twin import nav

THEMES = {"dark": dict(bg="#151922", surface="#202633", text="#F3F5F8", muted="#A2AABA", accent="#7895FF", border="#303846", node="120,149,255"),
    "light": dict(bg="#F7F8FA", surface="#FFFFFF", text="#172033", muted="#667085", accent="#315CE8", border="#E5E7EB", node="49,92,232")}
STEPS = {"Scenario simulator": "Choose changes → pick departments or projects → review → save or export",
    "Scenario builder": "Describe → check the interpretation → confirm and run → saved",
    "Recovery workflow": "Choose disruption → run → review risks → select actions → compare",
    "Strategy dashboard": "Choose scenario → set hires and costs → generate → weigh priorities → save"}

def sync_theme(mode):
    """Streamlit's theme is server-wide; change it, then rerun so tables and charts follow."""
    if (config.get_option("theme.base"), config.get_option("theme.backgroundColor")) == (mode, THEMES[mode]["bg"]): return
    t = THEMES[mode]
    for key, value in [("base", mode), ("primaryColor", t["accent"]), ("backgroundColor", t["bg"]), ("secondaryBackgroundColor", t["surface"]), ("textColor", t["text"])]:
        config.set_option("theme." + key, value)
    st.rerun()

INFO = {"Scenario simulator": ("Simulation", "Stress-test the organisation and see what changes before it happens."),
    "Scenario builder": ("Simulation", "Write a scenario in plain English and check how it was read."),
    "Optimiser": ("Calculated", "Best allocation of free hours to open project work."),
    "Talent mobility": ("Calculated", "Skill overlap between people and target roles, not proof of ability."),
    "Risk intelligence": ("Rule-based score", "Where coverage depends on too few people."),
    "Comparison": ("Simulation", "Saved scenarios against the current organisation."),
    "Recovery workflow": ("Simulation", "Pick a disruption, choose actions and compare outcomes."),
    "Recovery timeline and report": ("Simulation", "How recovery unfolds week by week, with a PDF report."),
    "Strategy dashboard": ("Simulation", "Five recovery strategies weighed by your priorities."),
    "Saved scenarios": ("Stored", "Rename, reload, compare or delete saved scenarios."),
    "Skill network": ("Current data", "How people, skills and projects connect."),
    "Learning Centre": ("Guide", "How OrgTwin works and how to read it."),
    "Data and export": ("Current data", "Import CSV files, save to SQLite and download tables.")}

CSS = """
.badge{display:inline-block;padding:2px 10px;margin-right:8px;border-radius:99px;border:1px solid var(--accent);color:var(--accent);font-size:.75rem}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px}
[data-baseweb="tab-list"]{gap:6px;border-bottom:1px solid var(--border)}[data-baseweb="tab"]{padding:8px 16px;border-radius:10px 10px 0 0}
[data-baseweb="tab"][aria-selected="true"]{background:color-mix(in srgb,var(--accent) 14%,transparent)}
h2,h3{letter-spacing:-.01em}[data-testid="stDataFrame"]{border-radius:12px;box-shadow:0 6px 18px rgba(10,20,50,.10)}
.stApp{background:radial-gradient(900px 500px at 10% -10%,color-mix(in srgb,var(--accent) 16%,transparent),transparent 65%),var(--bg);color:var(--text)}
header[data-testid="stHeader"]{background:transparent}
#orgbg{position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:0}
[data-testid="stMain"],[data-testid="stSidebar"]{position:relative;z-index:1}[data-testid="stMain"]{background:transparent}
.st-key-bghost{position:absolute;height:0;overflow:hidden}
.st-key-navbar{gap:.5rem;flex-wrap:wrap;padding:4px 0}
.st-key-navbar button:focus-visible,[data-testid="stSidebar"] button:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.block-container{max-width:1500px;padding:2.5rem 2rem 4rem;animation:enter .35s ease-out}
@keyframes enter{from{opacity:0;transform:translateY(8px)}}
[data-testid="stSidebar"]{background:var(--surface);border-right:1px solid var(--border)}
[data-testid="stSidebar"] button>div{width:100%;justify-content:flex-start}
[data-testid="stSidebar"] button{justify-content:flex-start;transition:transform .15s}[data-testid="stSidebar"] button:hover{transform:translateX(3px)}
[data-testid="stMetric"],.kpi,.hero,[data-testid="stExpander"] details,[data-testid="stPlotlyChart"],[data-testid="stChatMessage"]{background:color-mix(in srgb,var(--surface) 90%,transparent);border:1px solid var(--border);border-radius:16px;box-shadow:0 8px 24px rgba(10,20,50,.10)}
[data-testid="stSidebar"] [data-testid="stExpander"] details{box-shadow:none;background:transparent}
[data-testid="stMetric"],.kpi{padding:14px 16px}[data-testid="stPlotlyChart"]{overflow:hidden}
.kpi{border-top:3px solid var(--a);transition:transform .2s,box-shadow .2s}.kpi:hover{transform:perspective(600px) rotateX(5deg) translateY(-4px);box-shadow:0 18px 34px rgba(10,20,50,.2)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px;margin-bottom:18px}
.kpi small,.kpi span,.hero p,.crumb{color:var(--muted)}.kpi b{display:block;font-size:1.9rem}
.hero{padding:18px 22px;margin-bottom:18px}.hero h1{margin:0;padding:0;font-size:1.8rem}.hero p{margin:4px 0 0}.crumb{font-size:.8rem}
@media(max-width:700px){.block-container{padding:3rem 1rem}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""

def apply(prefs):
    t = THEMES[prefs["theme"]]
    variables = "".join(f"--{k}:{v};" for k, v in t.items() if k != "node")
    motion = "*{animation:none!important;transition:none!important}" if prefs["reduced_motion"] else ""
    st.markdown(f"<style>:root{{{variables}}}{CSS}{motion}</style>", unsafe_allow_html=True)
    component = st.components.v2.component("orgtwin_background", js=(Path(__file__).parent / "background.js").read_text(encoding="utf-8"))
    with st.container(key="bghost"):
        component(key="orgbg", data={"node": t["node"], "strength": 1.0 if prefs["theme"] == "dark" else .85,
                                     "animation": prefs["animation"], "reduced": prefs["reduced_motion"]})

def header(page):
    kind, text = INFO.get(page, ("", ""))
    info = f'<span class="badge">{kind}</span>{text}' if kind else ""
    st.markdown(f'<div class="hero"><h1>{html.escape(page)}</h1><p>{info}</p><p>{STEPS.get(page, "")}</p></div>', unsafe_allow_html=True)

def cards(items):
    """items: (label, value, note, accent colour)."""
    st.markdown('<div class="cards">' + "".join(f'<div class="kpi" style="--a:{c}"><small>{k}</small><b>{v}</b><span>{n}</span></div>' for k, v, n, c in items) + "</div>", unsafe_allow_html=True)
