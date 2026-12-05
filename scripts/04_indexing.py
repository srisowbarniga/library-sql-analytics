"""Show the effect of indexes: EXPLAIN QUERY PLAN + timing before/after -> docs/indexing_report.md"""
import sqlite3, time, shutil, re
shutil.copy("library.db", "idx_test.db")
con = sqlite3.connect("idx_test.db")
for (n,) in con.execute("SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'").fetchall():
    con.execute(f"DROP INDEX {n}")
tests = {
 "Loans of one member": "SELECT * FROM loans WHERE member_id = 356",
 "Loans of one book (JOIN)": "SELECT b.title, COUNT(*) FROM books b JOIN loans l ON l.book_id=b.book_id WHERE b.book_id=1 GROUP BY b.book_id",
 "Loans in a date range": "SELECT COUNT(*) FROM loans WHERE issue_date BETWEEN '2026-01-01' AND '2026-03-31'",
 "Members in a city": "SELECT COUNT(*) FROM members WHERE city='Karur'",
 "Heavy join: loans per category": "SELECT c.name, COUNT(*) FROM categories c JOIN books b ON b.category_id=c.category_id JOIN loans l ON l.book_id=b.book_id GROUP BY c.name",
}
def bench(sql, n=300):
    t = time.perf_counter()
    for _ in range(n): con.execute(sql).fetchall()
    return (time.perf_counter() - t) / n * 1000
def plan(sql): return " / ".join(r[3] for r in con.execute("EXPLAIN QUERY PLAN " + sql))
before = {k: (plan(v), bench(v)) for k, v in tests.items()}
con.executescript(open("sql/04_indexes.sql").read()); con.execute("ANALYZE")
after = {k: (plan(v), bench(v)) for k, v in tests.items()}
rows = "\n".join(f"| {k} | {before[k][1]:.3f} | {after[k][1]:.3f} | {before[k][1]/after[k][1]:.1f}x |" for k in tests)
plans = "\n".join(f"**{k}**\n- Before: `{before[k][0]}`\n- After: `{after[k][0]}`\n" for k in tests)
md = f"""# Indexing Report

Indexes created in `sql/04_indexes.sql`. Each query was run 300 times on SQLite {sqlite3.sqlite_version}; times are average ms per query.

| Query | Without index (ms) | With index (ms) | Speed-up |
|-------|------:|------:|------:|
{rows}

## Query plans (EXPLAIN QUERY PLAN)
{plans}
`SCAN` = reads every row; `SEARCH ... USING INDEX` = jumps straight to matching rows.
Foreign-key columns (`loans.book_id`, `loans.member_id`, `books.category_id`) and columns used in `WHERE`/`GROUP BY` are the best index candidates. Too many indexes slow down INSERT/UPDATE, so only these were added.
"""
open("docs/indexing_report.md", "w").write(md); print(md)
