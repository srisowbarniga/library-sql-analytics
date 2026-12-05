"""Generate a realistic, deliberately messy library dataset (synthetic, seed=42)."""
import csv, random, datetime as dt
random.seed(42)
RAW = "data/raw"

CATS = {"Fiction":22,"Science":14,"Technology":18,"History":10,"Biography":8,
        "Self-Help":10,"Engineering":12,"Children":6}
FIRST = ["Arun","Priya","Karthik","Divya","Suresh","Meena","Vignesh","Lakshmi","Harish","Anitha",
         "Ravi","Kavya","Naveen","Deepa","Mohan","Sangeetha","Gokul","Nithya","Prakash","Revathi",
         "Surya","Janani","Bala","Pooja","Dinesh","Swetha","Manoj","Keerthi","Ashwin","Bharathi"]
LAST = ["Kumar","Raj","Subramanian","Iyer","Nair","Murugan","Selvam","Pillai","Rao","Sundaram",
        "Krishnan","Venkatesh","Narayanan","Gupta","Menon"]
AUTHORS = list({f"{random.choice(FIRST)} {random.choice(LAST)}" for _ in range(80)})[:40]
CITIES = ["Chennai","Karur","Coimbatore","Madurai","Salem","Trichy","Erode"]
CITY_W = [20,35,15,10,8,7,5]
W1 = ["Modern","Practical","Essential","Advanced","Complete","Hidden","Silent","Digital","Ancient","Brave"]
W2 = {"Fiction":["Night","River","Letters","Garden","Promise"],"Science":["Physics","Cosmos","Cells","Atoms","Climate"],
      "Technology":["Java","Python","Databases","Networks","Cloud"],"History":["Empires","Dynasties","Revolt","Trade","Maps"],
      "Biography":["Life","Journey","Memoir","Legacy","Story"],"Self-Help":["Habits","Focus","Mindset","Growth","Discipline"],
      "Engineering":["Circuits","Signals","Machines","Control","Design"],"Children":["Adventures","Tales","Friends","Forest","Stars"]}

# ---------- books ----------
cat_pool = [c for c,w in CATS.items() for _ in range(w)]
books, used = [], set()
for i in range(1, 301):
    cat = random.choice(cat_pool)
    while True:
        title = f"{random.choice(W1)} {random.choice(W2[cat])} {random.choice(['Vol 1','Vol 2','Handbook','Guide','Basics',''])}".strip()
        if title not in used: used.add(title); break
    isbn = "978" + "".join(random.choices("0123456789", k=10))
    price = round(random.uniform(150, 900), 2)
    books.append([i, isbn, title, random.choice(AUTHORS), cat, random.randint(1995, 2025), price, random.randint(1, 5)])
# dirt: duplicate ISBNs (new ids), missing categories, price outliers
for k, src in enumerate(random.sample(books[:300], 8)):
    d = list(src); d[0] = 301 + k; books.append(d)
for r in random.sample(books[:300], 10): r[4] = ""
books[10][6] = 99999; books[55][6] = 99999; books[120][6] = -50
for r in random.sample(books[:300], 6): r[3] = "  " + r[3] + " "   # stray spaces

# ---------- members ----------
members = []
for i in range(1, 401):
    name = f"{random.choice(FIRST)} {random.choice(LAST)}"
    email = f"{name.lower().replace(' ','.')}.{i}@example.com"
    city = random.choices(CITIES, CITY_W)[0]
    d = dt.date(2022,1,1) + dt.timedelta(days=random.randint(0, 1641))
    jd = d.isoformat() if random.random() > .3 else d.strftime("%d/%m/%Y")
    mt = random.choices(["Student","Faculty","Public"], [70,12,18])[0]
    members.append([i, name, email, city, jd, mt])
for r in random.sample(members, 20): r[2] = ""
for r in random.sample(members, 40): r[3] = random.choice([r[3].upper(), r[3].lower(), " "+r[3]+" "])
for k, src in enumerate(random.sample([m for m in members if m[2]], 15)):
    d = list(src); d[0] = 401 + k; d[2] = d[2].upper(); members.append(d)

# ---------- loans (popular books / active members get more loans) ----------
book_w = [random.paretovariate(2.2) for _ in range(len(books))]
mem_w  = [random.paretovariate(2.0) for _ in range(len(members))]
loans = []
for i in range(1, 6001):
    b = random.choices(books, book_w)[0][0]; m = random.choices(members, mem_w)[0][0]
    issue = dt.date(2024,1,1) + dt.timedelta(days=random.randint(0, 1070))
    due = issue + dt.timedelta(days=14)
    if random.random() < .06 and issue > dt.date(2026,10,15):
        ret, fine = "", 0
    elif random.random() < .015 and issue < dt.date(2026,10,1):
        ret, fine = "", 0   # lost / never returned
    else:
        if random.random() < .25:
            ret_d = due + dt.timedelta(days=random.randint(1, 21)); late = (ret_d - due).days
        else:
            ret_d = issue + dt.timedelta(days=random.randint(2, 14)); late = 0
        ret, fine = ret_d.isoformat(), late * 2
    loans.append([i, b, m, issue.isoformat(), due.isoformat(), ret, fine])
for r in random.sample([l for l in loans if l[5]], 25):
    r[5] = (dt.date.fromisoformat(r[3]) - dt.timedelta(days=random.randint(1, 5))).isoformat()  # return before issue
for r in random.sample(loans, 120): r[6] = ""    # missing fine
for r in random.sample(loans, 15):  r[6] = -5    # nonsense fine

def w(name, header, rows):
    with open(f"{RAW}/{name}.csv", "w", newline="") as f:
        cw = csv.writer(f); cw.writerow(header); cw.writerows(rows)
w("books",   ["book_id","isbn","title","author_name","category","publish_year","price","copies_total"], books)
w("members", ["member_id","name","email","city","join_date","membership_type"], members)
w("loans",   ["loan_id","book_id","member_id","issue_date","due_date","return_date","fine_amount"], loans)
print(len(books), len(members), len(loans))
