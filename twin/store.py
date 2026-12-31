"""Saved scenarios in SQLite (table `scenarios`)."""
import hashlib, json, sqlite3
from contextlib import closing
from pathlib import Path

DB = str(Path(__file__).resolve().parent.parent / "orgtwin.db")  # same file from any folder

def _run(sql, args=(), path=None):
    with closing(sqlite3.connect(path or DB)) as con, con:
        con.execute("CREATE TABLE IF NOT EXISTS scenarios(name TEXT PRIMARY KEY, config TEXT, results TEXT)")
        cur = con.execute(sql, args)
        return cur.fetchall(), cur.rowcount

def _name(name):
    if not name.strip(): raise ValueError("Name cannot be empty")
    return name.strip()

def save(name, config, results, path=None):
    try: _run("INSERT INTO scenarios VALUES(?,?,?)", (_name(name), json.dumps(config), json.dumps(results)), path)
    except sqlite3.IntegrityError: raise ValueError("That name already exists")

def names(path=None): return [r[0] for r in _run("SELECT name FROM scenarios ORDER BY name", path=path)[0]]

def load(name, path=None):
    rows = _run("SELECT config, results FROM scenarios WHERE name=?", (name,), path)[0]
    if not rows: raise ValueError("Scenario not found")
    return json.loads(rows[0][0]), json.loads(rows[0][1])

def rename(old, new, path=None):
    try: count = _run("UPDATE scenarios SET name=? WHERE name=?", (_name(new), old), path)[1]
    except sqlite3.IntegrityError: raise ValueError("That name already exists")
    if not count: raise ValueError("Scenario not found")

def delete(name, path=None): _run("DELETE FROM scenarios WHERE name=?", (name,), path)

def fingerprint(data):
    return hashlib.sha256("".join(data[k].to_csv(index=False) for k in sorted(data)).encode()).hexdigest()[:12]

def save_scenario(name, cfg, data, results=None, extra=None, path=None):
    save(name, {"scenario": cfg, "dataset": fingerprint(data), **(extra or {})}, results or {}, path)

def scenarios(data, path=None):
    """Saved scenario configs that belong to the loaded dataset."""
    found = {n: load(n, path)[0] for n in names(path)}
    return {n: c["scenario"] for n, c in found.items() if c.get("dataset") == fingerprint(data)}

def init(path=None):
    """Create any missing table from the sample data. Existing tables are never replaced."""
    from twin import data as D
    path = path or DB
    have = {r[0] for r in _run("SELECT name FROM sqlite_master WHERE type='table'", path=path)[0]}
    missing = [t for t in D.COLUMNS if t not in have]
    if missing:
        sample = D.generate()
        with closing(sqlite3.connect(path)) as con, con:
            for t in missing: sample[t].to_sql(t, con, index=False)
    names(path)  # creates the scenarios table

def load_data(path=None):
    """Return (dataset, warning). Falls back to sample data without touching the file."""
    from twin import data as D
    try:
        init(path); data = D.load_db(path or DB)
        data["employees"]["training_eligible"] = data["employees"].training_eligible.astype(bool)
        errors = D.validate(data)
        if not errors: return data, None
        return D.generate(), "Database data is invalid; showing sample data. " + "; ".join(errors[:3])
    except Exception as ex:
        return D.generate(), f"Could not read the database; showing sample data ({type(ex).__name__})."
