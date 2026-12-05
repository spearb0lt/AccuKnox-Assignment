# Fetch books from the Open Library API, save them in SQLite, then print what got saved.
import sqlite3
import requests

API_URL = "https://openlibrary.org/search.json"

# 1. fetch
resp = requests.get(API_URL, params={"q": "python programming", "limit": 10}, timeout=15)
resp.raise_for_status()
docs = resp.json()["docs"]

books = []
for d in docs:
    author = ", ".join(d.get("author_name", [])) or None
    books.append((d["key"], d["title"], author, d.get("first_publish_year")))

# 2. store (key is Open Library's work id, so re-running doesn't create duplicates)
conn = sqlite3.connect("books.db")
conn.execute("""
    CREATE TABLE IF NOT EXISTS books (
        key    TEXT PRIMARY KEY,
        title  TEXT NOT NULL,
        author TEXT,
        year   INTEGER
    )
""")
conn.executemany("INSERT OR REPLACE INTO books VALUES (?, ?, ?, ?)", books)
conn.commit()

# 3. display, read back from the db so we see what was actually stored
print(f"{'Year':<6} {'Title':<45} Author")
print("-" * 90)
for title, author, year in conn.execute("SELECT title, author, year FROM books ORDER BY year"):
    print(f"{year or '-':<6} {title[:45]:<45} {author or '-'}")

conn.close()
