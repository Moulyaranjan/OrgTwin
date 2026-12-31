"""Synthetic data, validation and SQLite storage. All data is simulated."""
import numpy as np, pandas as pd
from sqlalchemy import create_engine

COLUMNS = {"employees": ["emp_id","name","department","role","experience","capacity","workload","training_eligible"],
           "skills": ["emp_id","skill","level"],
           "projects": ["project_id","name","department","priority"],
           "requirements": ["project_id","skill","min_level","hours"]}
DEPTS = {  # department: (roles, skills)
 "Engineering": (["Backend Engineer","Frontend Engineer","QA Engineer"], ["Python","Java","React","Testing","API Design"]),
 "Data": (["Data Analyst","Data Scientist","Data Engineer"], ["SQL","Python","Machine Learning","Statistics","ETL"]),
 "Security": (["Security Analyst","Security Engineer","Compliance Lead"], ["Network Security","Incident Response","Risk Audit","Cryptography","Cloud"]),
 "Operations": (["DevOps Engineer","SRE","IT Support"], ["Cloud","Docker","Linux","Monitoring","Networking"]),
 "Product": (["Product Manager","UX Designer","Business Analyst"], ["UX Research","Figma","Roadmapping","Communication","SQL"])}

def generate(n=120, seed=7):
    rng = np.random.default_rng(seed)
    emps, skills, projects, reqs = [], [], [], []
    names = list(DEPTS)
    for i in range(n):
        d = names[i % 5]; roles, pool = DEPTS[d]; eid = f"E{i+1:03}"
        emps.append([eid, f"Employee {i+1:03}", d, str(rng.choice(roles)), int(rng.integers(1,16)), 40,
                     int(rng.integers(26,46)), bool(rng.random() < .8)])
        for s in rng.choice(pool, int(rng.integers(2,5)), replace=False):
            skills.append([eid, str(s), int(rng.integers(1,6))])
    # Deliberate rare skills so single-person dependencies exist
    skills += [["E003","Penetration Testing",5], ["E002","MLOps",4], ["E007","MLOps",2]]
    for i in range(12):
        d = names[i % 5]; pid = f"P{i+1:02}"
        projects.append([pid, f"{d} initiative {i//5+1}", d, int(rng.integers(1,4))])
        for s in rng.choice(DEPTS[d][1], 3, replace=False):
            reqs.append([pid, str(s), 3, int(rng.integers(15,60))])
    reqs += [["P03","Penetration Testing",3,12], ["P02","MLOps",3,16]]
    return {k: pd.DataFrame(v, columns=COLUMNS[k]) for k, v in zip(COLUMNS, [emps, skills, projects, reqs])}

def validate(data):
    """Return a list of problems; empty means valid."""
    errors = []
    for table, cols in COLUMNS.items():
        if table not in data: errors.append(f"Missing table: {table}"); continue
        missing = set(cols) - set(data[table].columns)
        if missing: errors.append(f"{table}: missing columns {sorted(missing)}")
        elif data[table][cols].isna().any().any(): errors.append(f"{table}: blank values")
    errors += [f"{t}: table is empty" for t in COLUMNS if t in data and data[t].empty]
    if errors: return errors
    e, s, p, r = (data[t] for t in COLUMNS)
    for table, cols in [(e,["experience","capacity","workload"]),(s,["level"]),(p,["priority"]),(r,["min_level","hours"])]:
        for c in cols:
            if not pd.api.types.is_numeric_dtype(table[c]) or (table[c] < 0).any(): errors.append(f"{c}: must be non-negative numbers")
    if not pd.api.types.is_bool_dtype(e.training_eligible): errors.append("training_eligible: must be True or False")
    for name, col in [("skills", s.level), ("requirements", r.min_level)]:
        if pd.api.types.is_numeric_dtype(col) and not col.between(1, 5).all(): errors.append(f"{name}: levels must be 1 to 5")
    if not p.priority.isin([1, 2, 3]).all(): errors.append("priority: must be 1, 2 or 3")
    if s.duplicated(["emp_id","skill"]).any(): errors.append("skills: duplicate employee and skill rows")
    if r.duplicated(["project_id","skill"]).any(): errors.append("requirements: duplicate project and skill rows")
    if e.emp_id.astype(str).str.startswith("SIM-H").any() or p.project_id.astype(str).str.startswith(("HAND-","RELIEF-")).any():
        errors.append("IDs must not use the reserved prefixes SIM-H, HAND- or RELIEF-")
    if e.emp_id.duplicated().any(): errors.append("Duplicate employee IDs")
    if p.project_id.duplicated().any(): errors.append("Duplicate project IDs")
    if not set(s.emp_id) <= set(e.emp_id): errors.append("skills: unknown emp_id")
    if not set(r.project_id) <= set(p.project_id): errors.append("requirements: unknown project_id")
    return errors

def save_db(data, path="orgtwin.db"):
    engine = create_engine(f"sqlite:///{path}")
    for k, df in data.items(): df.to_sql(k, engine, if_exists="replace", index=False)

def load_db(path="orgtwin.db"):
    engine = create_engine(f"sqlite:///{path}")
    return {k: pd.read_sql_table(k, engine) for k in COLUMNS}
