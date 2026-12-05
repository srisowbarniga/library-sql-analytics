-- Final (clean, normalised) schema. SQLite syntax; works in MySQL with small type tweaks.
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS loans; DROP TABLE IF EXISTS books; DROP TABLE IF EXISTS members;
DROP TABLE IF EXISTS authors; DROP TABLE IF EXISTS categories;

CREATE TABLE categories (
  category_id INTEGER PRIMARY KEY AUTOINCREMENT,
  name        TEXT NOT NULL UNIQUE
);
CREATE TABLE authors (
  author_id INTEGER PRIMARY KEY AUTOINCREMENT,
  name      TEXT NOT NULL UNIQUE
);
CREATE TABLE books (
  book_id      INTEGER PRIMARY KEY,
  isbn         TEXT NOT NULL UNIQUE,
  title        TEXT NOT NULL,
  author_id    INTEGER NOT NULL REFERENCES authors(author_id),
  category_id  INTEGER NOT NULL REFERENCES categories(category_id),
  publish_year INTEGER CHECK (publish_year BETWEEN 1800 AND 2100),
  price        REAL    CHECK (price > 0),
  copies_total INTEGER NOT NULL DEFAULT 1 CHECK (copies_total >= 1)
);
CREATE TABLE members (
  member_id       INTEGER PRIMARY KEY,
  name            TEXT NOT NULL,
  email           TEXT UNIQUE,
  city            TEXT,
  join_date       TEXT NOT NULL,
  membership_type TEXT NOT NULL CHECK (membership_type IN ('Student','Faculty','Public'))
);
CREATE TABLE loans (
  loan_id     INTEGER PRIMARY KEY,
  book_id     INTEGER NOT NULL REFERENCES books(book_id),
  member_id   INTEGER NOT NULL REFERENCES members(member_id),
  issue_date  TEXT NOT NULL,
  due_date    TEXT NOT NULL,
  return_date TEXT,                       -- NULL = still issued
  fine_amount REAL NOT NULL DEFAULT 0 CHECK (fine_amount >= 0),
  CHECK (return_date IS NULL OR return_date >= issue_date)
);
