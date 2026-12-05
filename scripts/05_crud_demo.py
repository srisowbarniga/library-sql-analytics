"""Run sql/05_crud.sql on a throwaway copy of the DB and record the output -> docs/crud_output.md"""
import sqlite3, shutil
shutil.copy("library.db", "crud_test.db")
con = sqlite3.connect("crud_test.db"); con.execute("PRAGMA foreign_keys=ON")
out = ["# CRUD Demo Output\n", "Run on a copy of the database (the real DB is untouched).\n"]
stmts = [s.strip() for s in open("sql/05_crud.sql").read().split(";") if s.strip()]
for s in stmts:
    lines = [l for l in s.splitlines() if l.strip()]
    comment = [l for l in lines if l.startswith("--")]; sql = "\n".join(l for l in lines if not l.startswith("--"))
    if not sql: continue
    for c in comment: out.append(f"\n### {c[3:].strip()}")
    cur = con.execute(sql)
    out.append(f"```sql\n{sql};\n```")
    if sql.upper().startswith("SELECT"):
        cols = [d[0] for d in cur.description]; rows = cur.fetchall()
        out.append("Result: `" + " | ".join(cols) + "` -> " + "; ".join(str(r) for r in rows))
    else: out.append(f"Rows affected: {cur.rowcount}")
con.commit(); open("docs/crud_output.md", "w").write("\n".join(out)); print("\n".join(out))
