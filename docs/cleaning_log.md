# Data Cleaning Log

Source: synthetic library data created by `scripts/01_generate_data.py` (seed 42) with realistic defects injected.
Raw CSVs are in `data/raw/`; cleaning is done **in SQL** (`sql/02_clean.sql`) from `raw_*` staging tables into the final tables.

| # | Table | Problem found | Count | Fix (SQL) |
|---|-------|---------------|------:|-----------|
| 1 | members | Duplicate members (same email, different case/ID) | 15 | Keep lowest `member_id`, built `member_map`, remapped loans |
| 2 | members | Missing email | 20 | Blank -> `NULL` (kept; email is optional) |
| 3 | members | Mixed date formats (`DD/MM/YYYY` vs `YYYY-MM-DD`) | 118 | Rewritten to ISO `YYYY-MM-DD` with `SUBSTR` |
| 4 | members | Inconsistent city text (case/spaces) | 43 | `TRIM` + proper-case |
| 5 | books | Duplicate ISBNs | 8 | Keep lowest `book_id`, built `book_map`, remapped loans |
| 6 | books | Missing category | 10 | Set to `Uncategorized` |
| 7 | books | Price outliers (99999, negative) | 3 | Set `NULL`, imputed with category average price |
| 8 | books | Author names with stray spaces | 6 | `TRIM`, moved to `authors` table |
| 9 | loans | Return date before issue date (impossible) | 25 | Rows removed |
| 10 | loans | Missing fine value | 119 | Recomputed |
| 11 | loans | Negative fine | 15 | Recomputed |
| 12 | loans | Fine not matching rule (Rs.2 per late day) | 15 | Recomputed from dates |
| 13 | loans | Not yet returned (`return_date` blank) | 96 | Kept as `NULL` = still issued |

## Row counts

| Table | Raw | Clean |
|-------|----:|------:|
| members | 415 | 400 |
| books | 308 | 300 |
| loans | 6000 | 5975 |
| authors (new, normalised) | - | 40 |
| categories (new, normalised) | - | 9 |

Foreign-key check after cleaning: **passed (0 violations)**.
