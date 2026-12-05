-- Each block starts with "-- Q<n>: title" and is executed by scripts/03_analyze.py

-- Q1: Top 10 most borrowed books (JOIN + GROUP BY)
SELECT b.title, a.name AS author, c.name AS category, COUNT(*) AS times_borrowed
FROM loans l
JOIN books b      ON b.book_id = l.book_id
JOIN authors a    ON a.author_id = b.author_id
JOIN categories c ON c.category_id = b.category_id
GROUP BY b.book_id
ORDER BY times_borrowed DESC, b.title
LIMIT 10;

-- Q2: Loans, average fine and share of all loans per category
SELECT c.name AS category, COUNT(*) AS loans,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM loans), 1) AS pct_of_loans,
       ROUND(AVG(l.fine_amount), 2) AS avg_fine
FROM loans l
JOIN books b      ON b.book_id = l.book_id
JOIN categories c ON c.category_id = b.category_id
GROUP BY c.category_id
ORDER BY loans DESC;

-- Q3: Monthly loan trend
SELECT strftime('%Y-%m', issue_date) AS month, COUNT(*) AS loans
FROM loans
WHERE issue_date < '2026-12-01'   -- exclude partial current month
GROUP BY month
ORDER BY month;

-- Q4: Late-return rate and fine revenue by membership type (GROUP BY + HAVING)
SELECT m.membership_type,
       COUNT(*) AS returned_loans,
       SUM(CASE WHEN l.return_date > l.due_date THEN 1 ELSE 0 END) AS late_returns,
       ROUND(100.0 * SUM(CASE WHEN l.return_date > l.due_date THEN 1 ELSE 0 END) / COUNT(*), 1) AS late_pct,
       SUM(l.fine_amount) AS total_fines
FROM loans l
JOIN members m ON m.member_id = l.member_id
WHERE l.return_date IS NOT NULL
GROUP BY m.membership_type
HAVING COUNT(*) > 50
ORDER BY late_pct DESC;

-- Q5: Heavy borrowers - members with more loans than the average member (subquery)
SELECT m.member_id, m.name, m.city, COUNT(*) AS loans
FROM members m
JOIN loans l ON l.member_id = m.member_id
GROUP BY m.member_id
HAVING COUNT(*) > (SELECT AVG(cnt) FROM (SELECT COUNT(*) AS cnt FROM loans GROUP BY member_id))
ORDER BY loans DESC
LIMIT 15;

-- Q6: Books never borrowed (correlated subquery with NOT EXISTS)
SELECT b.book_id, b.title, c.name AS category, b.price
FROM books b
JOIN categories c ON c.category_id = b.category_id
WHERE NOT EXISTS (SELECT 1 FROM loans l WHERE l.book_id = b.book_id)
ORDER BY b.price DESC;

-- Q7: Top 10 members by total fines paid
SELECT m.name, m.membership_type, COUNT(*) AS loans, SUM(l.fine_amount) AS total_fine
FROM loans l
JOIN members m ON m.member_id = l.member_id
GROUP BY m.member_id
HAVING SUM(l.fine_amount) > 0
ORDER BY total_fine DESC
LIMIT 10;

-- Q8: Member base and loan activity by city (LEFT JOIN keeps members with zero loans)
SELECT m.city, COUNT(DISTINCT m.member_id) AS members, COUNT(l.loan_id) AS loans,
       ROUND(1.0 * COUNT(l.loan_id) / COUNT(DISTINCT m.member_id), 1) AS loans_per_member
FROM members m
LEFT JOIN loans l ON l.member_id = m.member_id
GROUP BY m.city
ORDER BY loans DESC;

-- Q9: Books still issued and already overdue as on 2026-12-05
SELECT b.title, m.name AS member, l.issue_date, l.due_date,
       CAST(julianday('2026-12-05') - julianday(l.due_date) AS INTEGER) AS days_overdue
FROM loans l
JOIN books b   ON b.book_id = l.book_id
JOIN members m ON m.member_id = l.member_id
WHERE l.return_date IS NULL AND l.due_date < '2026-12-05'
ORDER BY days_overdue DESC
LIMIT 15;

-- Q10: Most borrowed book in each category (CTE + window function)
WITH ranked AS (
  SELECT c.name AS category, b.title, COUNT(*) AS times_borrowed,
         ROW_NUMBER() OVER (PARTITION BY c.category_id ORDER BY COUNT(*) DESC) AS rn
  FROM loans l
  JOIN books b      ON b.book_id = l.book_id
  JOIN categories c ON c.category_id = b.category_id
  GROUP BY b.book_id
)
SELECT category, title, times_borrowed FROM ranked WHERE rn = 1 ORDER BY times_borrowed DESC;
