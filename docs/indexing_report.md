# Indexing Report

Indexes created in `sql/04_indexes.sql`. Each query was run 300 times on SQLite 3.40.1; times are average ms per query.

| Query | Without index (ms) | With index (ms) | Speed-up |
|-------|------:|------:|------:|
| Loans of one member | 0.788 | 0.446 | 1.8x |
| Loans of one book (JOIN) | 0.458 | 0.079 | 5.8x |
| Loans in a date range | 0.563 | 0.127 | 4.4x |
| Members in a city | 0.112 | 0.107 | 1.0x |
| Heavy join: loans per category | 4.030 | 0.735 | 5.5x |

## Query plans (EXPLAIN QUERY PLAN)
**Loans of one member**
- Before: `SCAN loans`
- After: `SEARCH loans USING INDEX idx_loans_member (member_id=?)`

**Loans of one book (JOIN)**
- Before: `SEARCH b USING INTEGER PRIMARY KEY (rowid=?) / SCAN l`
- After: `SEARCH b USING INTEGER PRIMARY KEY (rowid=?) / SEARCH l USING COVERING INDEX idx_loans_book (book_id=?)`

**Loans in a date range**
- Before: `SCAN loans`
- After: `SEARCH loans USING COVERING INDEX idx_loans_issue (issue_date>? AND issue_date<?)`

**Members in a city**
- Before: `SCAN members`
- After: `SEARCH members USING COVERING INDEX idx_members_city (city=?)`

**Heavy join: loans per category**
- Before: `SCAN l / SEARCH b USING INTEGER PRIMARY KEY (rowid=?) / SEARCH c USING INTEGER PRIMARY KEY (rowid=?) / USE TEMP B-TREE FOR GROUP BY`
- After: `SCAN c USING COVERING INDEX sqlite_autoindex_categories_1 / SEARCH b USING COVERING INDEX idx_books_category (category_id=?) / SEARCH l USING COVERING INDEX idx_loans_book (book_id=?)`

`SCAN` = reads every row; `SEARCH ... USING INDEX` = jumps straight to matching rows.
Foreign-key columns (`loans.book_id`, `loans.member_id`, `books.category_id`) and columns used in `WHERE`/`GROUP BY` are the best index candidates. Too many indexes slow down INSERT/UPDATE, so only these were added.
