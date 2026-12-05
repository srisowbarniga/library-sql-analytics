"""Run sql/03_analysis.sql, save result CSVs, draw charts, write docs/insights.md"""
import re, sqlite3, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

con = sqlite3.connect("library.db")
sql = open("sql/03_analysis.sql").read()
blocks = re.split(r"^-- (Q\d+): (.*)$", sql, flags=re.M)[1:]
R, T = {}, {}
for i in range(0, len(blocks), 3):
    qid, title, body = blocks[i], blocks[i+1], blocks[i+2]
    R[qid] = pd.read_sql_query(body.strip().rstrip(";"), con); T[qid] = title
    R[qid].to_csv(f"output/{qid.lower()}.csv", index=False)
    print(f"\n== {qid}: {title}\n{R[qid].head(8).to_string(index=False)}")

C = ["#2E5A88", "#E07A3F", "#4C9F70", "#B5485D", "#7A6FBF", "#C9A227", "#3A8FB7", "#8C8C8C"]
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

def top_books(ax):
    d = R["Q1"].iloc[::-1]; ax.barh(d["title"], d["times_borrowed"], color=C[0])
    ax.set_title("Top 10 most borrowed books"); ax.set_xlabel("Times borrowed")
    for y, v in enumerate(d["times_borrowed"]): ax.text(v, y, f" {v}", va="center", fontsize=8)
def by_cat(ax):
    d = R["Q2"]; ax.bar(d["category"], d["loans"], color=C[1])
    ax.set_title("Loans by category"); ax.set_ylabel("Loans"); ax.tick_params(axis="x", rotation=35)
    for lbl in ax.get_xticklabels(): lbl.set_ha("right")
def trend(ax):
    d = R["Q3"]; ax.plot(d["month"], d["loans"], color=C[2], marker="o", ms=3)
    ax.set_title("Monthly loans"); ax.set_ylabel("Loans")
    ax.set_xticks(range(0, len(d), 4)); ax.set_xticklabels(d["month"][::4], rotation=45, ha="right")
def late(ax):
    d = R["Q4"]; ax.bar(d["membership_type"], d["late_pct"], color=C[3])
    ax.set_title("Late-return rate by membership"); ax.set_ylabel("% of returned loans late")
    for x, v in enumerate(d["late_pct"]): ax.text(x, v, f"{v}%", ha="center", va="bottom")
def city(ax):
    d = R["Q8"]; ax.bar(d["city"], d["loans_per_member"], color=C[4])
    ax.set_title("Loans per member by city"); ax.set_ylabel("Loans / member"); ax.tick_params(axis="x", rotation=30)
def fines(ax):
    d = R["Q7"].iloc[::-1]; ax.barh(d["name"], d["total_fine"], color=C[5])
    ax.set_title("Top 10 members by fines (Rs.)"); ax.set_xlabel("Total fine (Rs.)")

charts = {"top_books": top_books, "loans_by_category": by_cat, "monthly_trend": trend,
          "late_by_membership": late, "loans_per_member_by_city": city, "top_fines": fines}
for name, fn in charts.items():
    fig, ax = plt.subplots(figsize=(8, 4.8)); fn(ax); fig.tight_layout()
    fig.savefig(f"charts/{name}.png", dpi=150); plt.close(fig)
fig, axes = plt.subplots(2, 3, figsize=(20, 11))
for ax, fn in zip(axes.flat, charts.values()): fn(ax)
fig.suptitle("Library Management - Analytics Dashboard", fontsize=18, fontweight="bold")
fig.tight_layout(rect=[0, 0, 1, .96]); fig.savefig("charts/dashboard.png", dpi=130); plt.close(fig)

# ---- headline numbers for insights ----
q = lambda s: con.execute(s).fetchone()
tot_loans, tot_members, tot_books = q("SELECT COUNT(*) FROM loans")[0], q("SELECT COUNT(*) FROM members")[0], q("SELECT COUNT(*) FROM books")[0]
late_all = q("SELECT ROUND(100.0*SUM(return_date>due_date)/COUNT(*),1) FROM loans WHERE return_date IS NOT NULL")[0]
fine_total = q("SELECT SUM(fine_amount) FROM loans")[0]
active = q("SELECT COUNT(DISTINCT member_id) FROM loans")[0]
top3 = q("SELECT ROUND(100.0*(SELECT SUM(c) FROM (SELECT COUNT(*) c FROM loans GROUP BY book_id ORDER BY c DESC LIMIT 30))/COUNT(*),1) FROM loans")[0]
peak = R["Q3"].sort_values("loans", ascending=False).iloc[0]
Q2k = R["Q2"][R["Q2"]["category"] != "Uncategorized"]
cat1, cat2 = Q2k.iloc[0], Q2k.iloc[-1]
l4 = R["Q4"]; city_top = R["Q8"].sort_values("loans_per_member", ascending=False).iloc[0]
never = len(R["Q6"]); overdue = q("SELECT COUNT(*) FROM loans WHERE return_date IS NULL AND due_date < '2026-12-05'")[0]
heavy = len(R["Q5"]); b1 = R["Q1"].iloc[0]
never_txt = ("Every book was borrowed at least once (Q6 returned no rows), so there is no dead stock to weed out." if never == 0 else f"{never} book{chr(115) if never != 1 else chr(0)[:0]} never borrowed (Q6) - candidates for weeding or promotion rather than more purchases.")
ins = f"""# Key Insights

Dataset: {tot_books} books, {tot_members} members, {tot_loans:,} loans (Jan 2024 - Dec 2026, after cleaning).

1. **Borrowing is concentrated.** The top 30 books ({30/tot_books:.0%} of the catalogue) account for **{top3}%** of all loans; the single most borrowed title is *{b1['title']}* ({b1['times_borrowed']} loans). Buying extra copies of these titles will reduce waiting.
2. **{never_txt}**
3. **Category demand:** *{cat1['category']}* leads with {cat1['pct_of_loans']}% of loans, while *{cat2['category']}* is lowest at {cat2['pct_of_loans']}%.
4. **Late returns:** {late_all}% of returned loans are late; fines total **Rs.{fine_total:,.0f}**. The highest late-return rate is among *{l4.iloc[0]['membership_type']}* members ({l4.iloc[0]['late_pct']}%), the lowest among *{l4.iloc[-1]['membership_type']}* ({l4.iloc[-1]['late_pct']}%).
5. **Seasonality:** the busiest month is **{peak['month']}** with {peak['loans']} loans (Q3).
6. **Members:** {active} of {tot_members} members have borrowed at least once; {heavy} borrow above the average (Q5). *{city_top['city']}* has the highest loans per member ({city_top['loans_per_member']}).
7. **Open loans:** {overdue} books are still issued and past their due date as of 2026-12-05 (Q9) - send reminders.
"""
open("docs/insights.md", "w").write(ins); print("\n" + ins)
