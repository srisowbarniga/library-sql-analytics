# CRUD Demo Output

Run on a copy of the database (the real DB is untouched).


### CRUD demo. Executed on a throwaway copy of the DB by scripts/05_crud_demo.py

### CREATE
```sql
INSERT INTO authors (name) VALUES ('Sri Sowbarniga');
```
Rows affected: 1
```sql
INSERT INTO books (book_id, isbn, title, author_id, category_id, publish_year, price, copies_total)
VALUES (1001, '9781234567897', 'SQL Made Simple', (SELECT author_id FROM authors WHERE name='Sri Sowbarniga'),
        (SELECT category_id FROM categories WHERE name='Technology'), 2026, 499.00, 2);
```
Rows affected: 1
```sql
INSERT INTO members (member_id, name, email, city, join_date, membership_type)
VALUES (9001, 'Test Reader', 'test.reader@example.com', 'Karur', '2026-12-05', 'Student');
```
Rows affected: 1
```sql
INSERT INTO loans (loan_id, book_id, member_id, issue_date, due_date) VALUES (90001, 1001, 9001, '2026-12-05', '2026-12-19');
```
Rows affected: 1

### READ
```sql
SELECT l.loan_id, b.title, m.name, l.issue_date, l.due_date, l.return_date FROM loans l
JOIN books b ON b.book_id=l.book_id JOIN members m ON m.member_id=l.member_id WHERE l.loan_id = 90001;
```
Result: `loan_id | title | name | issue_date | due_date | return_date` -> (90001, 'SQL Made Simple', 'Test Reader', '2026-12-05', '2026-12-19', None)

### UPDATE (return the book 3 days late and charge the fine)
```sql
UPDATE loans SET return_date = '2026-12-22', fine_amount = 2 * 3 WHERE loan_id = 90001;
```
Rows affected: 1
```sql
UPDATE books SET price = ROUND(price * 1.10, 2) WHERE book_id = 1001;
```
Rows affected: 1
```sql
SELECT loan_id, return_date, fine_amount FROM loans WHERE loan_id = 90001;
```
Result: `loan_id | return_date | fine_amount` -> (90001, '2026-12-22', 6.0)

### DELETE (children first because of foreign keys)
```sql
DELETE FROM loans   WHERE loan_id = 90001;
```
Rows affected: 1
```sql
DELETE FROM members WHERE member_id = 9001;
```
Rows affected: 1
```sql
DELETE FROM books   WHERE book_id = 1001;
```
Rows affected: 1
```sql
SELECT COUNT(*) AS test_rows_left FROM books WHERE book_id = 1001;
```
Result: `test_rows_left` -> (0,)