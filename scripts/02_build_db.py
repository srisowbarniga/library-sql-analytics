"""Load raw CSVs -> run schema + cleaning SQL -> write docs/cleaning_log.md"""
import csv, sqlite3, os
DB = "library.db"
if os.path.exists(DB): os.remove(DB)
con = sqlite3.connect(DB); cur = con.cursor()

def load(table, cols_types, path):
    cur.execute(f"DROP TABLE IF EXISTS {table}")
    cur.execute(f"CREATE TABLE {table} ({', '.join(f'{c} {t}' for c, t in cols_types)})")
    with open(path, newline="") as f:
        rows = list(csv.reader(f))[1:]
    cur.executemany(f"INSERT INTO {table} VALUES ({','.join('?'*len(cols_types))})", rows)

load("raw_books", [("book_id","INTEGER"),("isbn","TEXT"),("title","TEXT"),("author_name","TEXT"),("category","TEXT"),
                   ("publish_year","INTEGER"),("price","TEXT"),("copies_total","INTEGER")], "data/raw/books.csv")
load("raw_members", [("member_id","INTEGER"),("name","TEXT"),("email","TEXT"),("city","TEXT"),("join_date","TEXT"),
                     ("membership_type","TEXT")], "data/raw/members.csv")
load("raw_loans", [("loan_id","INTEGER"),("book_id","INTEGER"),("member_id","INTEGER"),("issue_date","TEXT"),
                   ("due_date","TEXT"),("return_date","TEXT"),("fine_amount","TEXT")], "data/raw/loans.csv")
con.commit()

q = lambda s: cur.execute(s).fetchone()[0]
# ---- measure the mess BEFORE cleaning ----
before = {
 "raw_members": q("SELECT COUNT(*) FROM raw_members"),
 "dup_members": q("SELECT COUNT(*) FROM raw_members WHERE TRIM(email)<>'' AND member_id > (SELECT MIN(m2.member_id) FROM raw_members m2 WHERE LOWER(TRIM(m2.email))=LOWER(TRIM(raw_members.email)))"),
 "blank_email": q("SELECT COUNT(*) FROM raw_members WHERE TRIM(email)=''"),
 "dmy_dates": q("SELECT COUNT(*) FROM raw_members WHERE join_date LIKE '__/__/____'"),
 "messy_city": q("SELECT COUNT(*) FROM raw_members WHERE city <> UPPER(SUBSTR(TRIM(city),1,1))||LOWER(SUBSTR(TRIM(city),2))"),
 "raw_books": q("SELECT COUNT(*) FROM raw_books"),
 "dup_books": q("SELECT COUNT(*) FROM raw_books WHERE book_id > (SELECT MIN(b2.book_id) FROM raw_books b2 WHERE b2.isbn=raw_books.isbn)"),
 "blank_cat": q("SELECT COUNT(*) FROM raw_books WHERE TRIM(category)=''"),
 "price_out": q("SELECT COUNT(*) FROM raw_books WHERE CAST(price AS REAL) NOT BETWEEN 1 AND 5000"),
 "space_author": q("SELECT COUNT(*) FROM raw_books WHERE author_name <> TRIM(author_name)"),
 "raw_loans": q("SELECT COUNT(*) FROM raw_loans"),
 "bad_dates": q("SELECT COUNT(*) FROM raw_loans WHERE return_date<>'' AND return_date < issue_date"),
 "blank_fine": q("SELECT COUNT(*) FROM raw_loans WHERE TRIM(fine_amount)=''"),
 "neg_fine": q("SELECT COUNT(*) FROM raw_loans WHERE CAST(NULLIF(fine_amount,'') AS REAL) < 0"),
 "open_loans": q("SELECT COUNT(*) FROM raw_loans WHERE return_date=''"),
}
con.executescript(open("sql/01_schema.sql").read())
con.executescript(open("sql/02_clean.sql").read())
con.commit()
after = {t: q(f"SELECT COUNT(*) FROM {t}") for t in ["members","books","authors","categories","loans"]}
wrong_fine = q("SELECT COUNT(*) FROM raw_loans r JOIN loans l ON l.loan_id=r.loan_id WHERE TRIM(r.fine_amount)<>'' AND CAST(r.fine_amount AS REAL) <> l.fine_amount")
imputed = before["price_out"]
fk = cur.execute("PRAGMA foreign_key_check").fetchall()
con.close()

b, a = before, after
log = f"""# Data Cleaning Log

Source: synthetic library data created by `scripts/01_generate_data.py` (seed 42) with realistic defects injected.
Raw CSVs are in `data/raw/`; cleaning is done **in SQL** (`sql/02_clean.sql`) from `raw_*` staging tables into the final tables.

| # | Table | Problem found | Count | Fix (SQL) |
|---|-------|---------------|------:|-----------|
| 1 | members | Duplicate members (same email, different case/ID) | {b['dup_members']} | Keep lowest `member_id`, built `member_map`, remapped loans |
| 2 | members | Missing email | {b['blank_email']} | Blank -> `NULL` (kept; email is optional) |
| 3 | members | Mixed date formats (`DD/MM/YYYY` vs `YYYY-MM-DD`) | {b['dmy_dates']} | Rewritten to ISO `YYYY-MM-DD` with `SUBSTR` |
| 4 | members | Inconsistent city text (case/spaces) | {b['messy_city']} | `TRIM` + proper-case |
| 5 | books | Duplicate ISBNs | {b['dup_books']} | Keep lowest `book_id`, built `book_map`, remapped loans |
| 6 | books | Missing category | {b['blank_cat']} | Set to `Uncategorized` |
| 7 | books | Price outliers (99999, negative) | {b['price_out']} | Set `NULL`, imputed with category average price |
| 8 | books | Author names with stray spaces | {b['space_author']} | `TRIM`, moved to `authors` table |
| 9 | loans | Return date before issue date (impossible) | {b['bad_dates']} | Rows removed |
| 10 | loans | Missing fine value | {b['blank_fine']} | Recomputed |
| 11 | loans | Negative fine | {b['neg_fine']} | Recomputed |
| 12 | loans | Fine not matching rule (Rs.2 per late day) | {wrong_fine} | Recomputed from dates |
| 13 | loans | Not yet returned (`return_date` blank) | {b['open_loans']} | Kept as `NULL` = still issued |

## Row counts

| Table | Raw | Clean |
|-------|----:|------:|
| members | {b['raw_members']} | {a['members']} |
| books | {b['raw_books']} | {a['books']} |
| loans | {b['raw_loans']} | {a['loans']} |
| authors (new, normalised) | - | {a['authors']} |
| categories (new, normalised) | - | {a['categories']} |

Foreign-key check after cleaning: **{'passed (0 violations)' if not fk else f'{len(fk)} violations'}**.
"""
open("docs/cleaning_log.md", "w").write(log)
print(log)
