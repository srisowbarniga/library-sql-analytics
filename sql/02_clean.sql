-- Cleaning: raw_* (all dirty, as loaded from CSV) -> final tables. Every step is plain SQL.

-- STEP 1: members - duplicate detection by email (case-insensitive); keep lowest id, remap others
DROP TABLE IF EXISTS member_map;
CREATE TABLE member_map AS
SELECT m.member_id AS old_id,
       COALESCE((SELECT MIN(m2.member_id) FROM raw_members m2
                 WHERE TRIM(m.email) <> '' AND LOWER(TRIM(m2.email)) = LOWER(TRIM(m.email))), m.member_id) AS new_id
FROM raw_members m;

-- STEP 2: members - trim, standardise case, blank email -> NULL, unify mixed date formats to YYYY-MM-DD
INSERT INTO members (member_id, name, email, city, join_date, membership_type)
SELECT member_id, TRIM(name), NULLIF(LOWER(TRIM(email)), ''),
       UPPER(SUBSTR(TRIM(city),1,1)) || LOWER(SUBSTR(TRIM(city),2)),
       CASE WHEN join_date LIKE '__/__/____'
            THEN SUBSTR(join_date,7,4) || '-' || SUBSTR(join_date,4,2) || '-' || SUBSTR(join_date,1,2)
            ELSE join_date END,
       UPPER(SUBSTR(TRIM(membership_type),1,1)) || LOWER(SUBSTR(TRIM(membership_type),2))
FROM raw_members
WHERE member_id IN (SELECT new_id FROM member_map);

-- STEP 3: books - duplicate ISBNs: keep lowest id, remap others
DROP TABLE IF EXISTS book_map;
CREATE TABLE book_map AS
SELECT b.book_id AS old_id, (SELECT MIN(b2.book_id) FROM raw_books b2 WHERE b2.isbn = b.isbn) AS new_id
FROM raw_books b;

-- STEP 4: dimensions - categories (blank -> 'Uncategorized') and authors (trimmed)
INSERT INTO categories (name)
SELECT DISTINCT COALESCE(NULLIF(TRIM(category),''), 'Uncategorized') FROM raw_books ORDER BY 1;
INSERT INTO authors (name)
SELECT DISTINCT TRIM(author_name) FROM raw_books ORDER BY 1;

-- STEP 5: books - price outliers (<=0 or >5000) become NULL first, then imputed with category average
INSERT INTO books (book_id, isbn, title, author_id, category_id, publish_year, price, copies_total)
SELECT rb.book_id, rb.isbn, TRIM(rb.title), a.author_id, c.category_id, rb.publish_year,
       CASE WHEN CAST(rb.price AS REAL) BETWEEN 1 AND 5000 THEN CAST(rb.price AS REAL) END,
       rb.copies_total
FROM raw_books rb
JOIN authors a    ON a.name = TRIM(rb.author_name)
JOIN categories c ON c.name = COALESCE(NULLIF(TRIM(rb.category),''), 'Uncategorized')
WHERE rb.book_id IN (SELECT new_id FROM book_map);

-- books.price has CHECK(price>0); NULL passes the CHECK, then we impute:
UPDATE books SET price = (SELECT ROUND(AVG(b2.price),2) FROM books b2
                          WHERE b2.category_id = books.category_id AND b2.price IS NOT NULL)
WHERE price IS NULL;

-- STEP 6: loans - remap duplicate ids, drop impossible rows (return before issue), recompute fine = Rs.2/overdue day
INSERT INTO loans (loan_id, book_id, member_id, issue_date, due_date, return_date, fine_amount)
SELECT l.loan_id, bm.new_id, mm.new_id, l.issue_date, l.due_date, NULLIF(l.return_date,''),
       CASE WHEN NULLIF(l.return_date,'') IS NOT NULL AND l.return_date > l.due_date
            THEN 2 * CAST(julianday(l.return_date) - julianday(l.due_date) AS INTEGER) ELSE 0 END
FROM raw_loans l
JOIN book_map bm   ON bm.old_id = l.book_id
JOIN member_map mm ON mm.old_id = l.member_id
WHERE NULLIF(l.return_date,'') IS NULL OR l.return_date >= l.issue_date;
