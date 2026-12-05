# Read users (name, email) from a CSV file and insert them into SQLite.
import csv
import sqlite3

conn = sqlite3.connect("users.db")
conn.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id    INTEGER PRIMARY KEY,
        name  TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE
    )
""")

rows, skipped = [], []
with open("users.csv", newline="", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        name = row["name"].strip()
        email = row["email"].strip().lower()
        # basic check: need a name and an email that looks like a@b.c
        if name and "@" in email and "." in email.split("@")[-1]:
            rows.append((name, email))
        else:
            skipped.append(row)

# email is UNIQUE, so INSERT OR IGNORE skips duplicates instead of failing
before = conn.total_changes
conn.executemany("INSERT OR IGNORE INTO users (name, email) VALUES (?, ?)", rows)
conn.commit()
inserted = conn.total_changes - before

print(f"Inserted {inserted}, duplicates ignored {len(rows) - inserted}, invalid {len(skipped)}")
for r in skipped:
    print("  invalid:", r)

print("\nusers table:")
for user in conn.execute("SELECT * FROM users"):
    print(" ", user)

conn.close()
