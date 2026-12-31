"""Week-by-week recovery with training time and ramp-up, plus a PDF report."""
import math, io, datetime as dt, numpy as np, pandas as pd
from twin import recovery as R, engine as E

def productivity(week, start, ramp):
    """0 before start; then 50% rising to 100% over `ramp` weeks (ramp 0 = full at once)."""
    if week < start: return 0.0
    return min(1.0, .5 + .5*(week-start)/ramp) if ramp else 1.0

def training_plan(res, per_week=8, hours_per_level=R.TRAIN_H, start=None):
    """Training uses only free time left after immediate assignments."""
    rec, hit = res["rec"], res["hit"]
    start = start or dt.date.today()
    free = E.free_hours(hit["employees"].set_index("emp_id"))
    busy = pd.concat([res["kept"], rec[rec.training_hours == 0]]).groupby("emp_id").hours.sum()
    rows = []
    for i, g in rec[rec.training_hours > 0].groupby("emp_id"):
        total = g.training_hours.sum() / R.TRAIN_H * hours_per_level
        rate = min(per_week, free[i] - busy.get(i, 0))
        weeks = math.ceil(total/rate) if rate >= 1 else None
        have = hit["skills"][hit["skills"].emp_id == i]
        rows.append({"emp_id": i, "existing skills": ", ".join(f"{k} L{v}" for k, v in zip(have.skill, have.level)),
            "target": "; ".join(g.training), "training hours": total, "hours per week": round(max(rate, 0), 1),
            "weeks": weeks, "completion": str(start + dt.timedelta(weeks=weeks)) if weeks else "No free time"})
    return pd.DataFrame(rows, columns=["emp_id","existing skills","target","training hours","hours per week","weeks","completion"])

def timeline(res, plan, weeks=16, ramp=4):
    """Immediate work starts in week 1; trained work starts at 50% and ramps to full."""
    done = {x.emp_id: x.weeks for x in plan.itertuples() if pd.notna(x.weeks)}
    rows = []
    for w in range(weeks+1):
        factor = []
        for x in res["rec"].itertuples():
            if x.training_hours == 0: factor.append(1.0 if w else 0.0)
            elif x.emp_id in done and w > done[x.emp_id]: factor.append(productivity(w, done[x.emp_id]+1, ramp))
            else: factor.append(0.0)
        now = res["rec"].assign(hours=res["rec"].hours * factor)[np.array(factor, dtype=float) > 0]
        rows.append({"week": w, **R.state_metrics(*R.apply(res["hit"], res["kept"], now))})
    return pd.DataFrame(rows)

def pdf_report(cfg, res, plan, line):
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Table
    from xml.sax.saxutils import escape
    st, buf = getSampleStyleSheet(), io.BytesIO()
    cell = lambda v: Paragraph(escape(str(v)), st["BodyText"])
    def table(df):
        if df.empty: return Paragraph("None.", st["BodyText"])
        return Table([[cell(c) for c in df.columns]] + [[cell(v) for v in r] for r in df.values.tolist()],
                     repeatRows=1, style=[("GRID",(0,0),(-1,-1),.4,colors.grey), ("VALIGN",(0,0),(-1,-1),"TOP")])
    story = [Paragraph("OrgTwin scenario report (simulated)", st["Title"]), Paragraph(escape(f"Scenario: {cfg}"), st["BodyText"])]
    for title, df in [("Before and after", pd.DataFrame(res["table"]).rename_axis("metric").reset_index()),
            ("Highest risks after disruption", R.advanced_risks(res["hit"]).head(8)[["item","department","holders","score","main driver"]]),
            ("Recommendations (first 25)", res["rec"].head(25)[["emp_id","project_id","skill","hours","training"]].round(1)),
            ("Training", plan[["emp_id","target","weeks","completion"]].fillna("-")),
            ("Recovery timeline", line[line.week % 2 == 0][["week","Project coverage %","Resilience"]])]:
        story += [Paragraph(title, st["Heading2"]), table(df)]
    story += [Paragraph("Assumptions and limitations", st["Heading2"]), Paragraph(
        "Rule-based simulation, not a prediction. No external hiring. Training durations and ramp-up are assumptions. A person must review every action.", st["BodyText"])]
    SimpleDocTemplate(buf).build(story)
    return buf.getvalue()
