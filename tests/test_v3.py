from twin import data as D, assistant as A, timeline as T
d = D.generate()

def test_parse():
    cfg, _, ask = A.parse("Two employees from the engineering department resign and workload increases by 20%", d)
    assert ask is None and len(cfg["remove"]) == 2 and cfg["surge_dept"] == "Engineering" and cfg["surge_pct"] == 20

def test_ambiguous_and_invalid():
    for text in ["Workload increases by 30%", "E999 resigns", "Data workload surge of 500%", "hello"]:
        assert A.parse(text, d)[2]

def test_answers():
    assert "most vulnerable" in A.answer("Which department is most vulnerable?", d)[0]
    assert len(A.answer("Top three urgent risks?", d)[1]) == 3
    assert A.answer("What is the weather?", d)[0] == A.HELP

def test_timeline_and_pdf():
    cfg = {"remove": ["E002","E003"]}
    res = A.run(d, cfg)
    plan = T.training_plan(res, per_week=4, hours_per_level=40)
    assert (plan["hours per week"] <= 4).all()
    assert (plan.weeks.dropna() >= 10).all()
    line = T.timeline(res, plan, 30)
    assert line["Project coverage %"].is_monotonic_increasing
    assert T.pdf_report(cfg, res, plan, line).startswith(b"%PDF")
