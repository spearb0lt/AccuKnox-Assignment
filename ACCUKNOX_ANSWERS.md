# AI Security Engineer, AccuKnox: Assignment

**Shubhro Dev** · GitHub [spearb0lt](https://github.com/spearb0lt) · Portfolio [spearb0lt.github.io](https://spearb0lt.github.io/projects/)

## Assumptions

1. **Books API:** no API was given, so I used the free [Open Library search API](https://openlibrary.org/dev/docs/api/search) (no api key needed).
2. **Scores API:** there's no public API for student scores, so I serve `sample_scores.json` with `python -m http.server 8000` and fetch it over HTTP like a real API. Scores are out of 100.
3. **Users CSV:** email identifies a user, so a repeated email (any case) is a duplicate and gets skipped.
4. Python 3.10+, `sqlite3` and `csv` from the standard library, plus `requests`, `pandas` and `matplotlib`.

Each script has a matching `.ipynb` notebook that runs the same steps cell by cell with the outputs saved. All the output below is from real runs.

---

## Problem Statement 1

### 1. API data retrieval and storage

`books_api_to_sqlite.py` / `books_api_to_sqlite.ipynb`

```python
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
```

```
Year   Title                                         Author
------------------------------------------------------------------------------------------
1999   Learning Python                               Mark Lutz, David Ascher
2003   Python programming                            John M. Zelle
2006   Core Python programming                       Wesley Chun
2014   Black Hat Python                              Justin Seitz, Tim Arnold
2016   Core Python Programming                       R. Nageswara Rao
2016   Python Programming                            Adam Stewart
2017   Python                                        Joshua Welsh
2019   Python Programming                            Reema Thareja
2019   Python Programming                            Sarah Stewart
2022   Python Programming Crash Course               Alex Jaxson
```

Running it a second time still leaves 10 rows, because the Open Library key is the primary key. The `?` placeholders keep values out of the SQL text, so there's no injection risk.

### 2. Data processing and visualization

`scores_api_chart.py` / `scores_api_chart.ipynb`. I used **pandas** to clean the data and work out the average, and **matplotlib** for the chart.

```python
# Fetch student scores from an API, find the average and plot a bar chart.
# There's no public scores API, so serve the sample file locally first:
#     python -m http.server 8000
import requests
import pandas as pd
import matplotlib.pyplot as plt

API_URL = "http://localhost:8000/sample_scores.json"

# 1. fetch
data = requests.get(API_URL, timeout=15).json()
df = pd.DataFrame(data["scores"])

# 2. clean: non-numeric scores ("absent") become NaN, and anything outside 0-100 is dropped
df["score"] = pd.to_numeric(df["score"], errors="coerce")
bad = df[df["score"].isna() | ~df["score"].between(0, 100)]
df = df.drop(bad.index)
print("Dropped rows:\n", bad, "\n")

# 3. average
avg = df["score"].mean()
print(f"Average score: {avg:.2f} ({len(df)} students)")

# 4. bar chart
fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.bar(df["student"], df["score"], color="#257de0", width=0.6)
ax.bar_label(bars, padding=3, fontsize=9)
ax.axhline(avg, color="#191919", linestyle="--", linewidth=1)
ax.text(1.01, avg, f"avg {avg:.1f}", transform=ax.get_yaxis_transform(), va="center", fontsize=9)
ax.set_ylim(0, 105)
ax.set_ylabel("Score")
ax.set_title("Test scores by student")
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", alpha=0.3)
ax.set_axisbelow(True)
plt.tight_layout()
plt.savefig("scores_chart.png", dpi=150)
plt.show()
```

```
Dropped rows:
   student  score
7  Nikhil    NaN
8   Priya  104.0

Average score: 77.00 (7 students)
```

I put two bad rows in the sample data on purpose: `"absent"` would crash the average and `104` would pull it up. Both get dropped. Check: (82+67+91+74+58+88+79) / 7 = 539 / 7 = 77.0.

![Bar chart of test scores with the average line](scores_chart.png)

### 3. CSV data import to a database

`csv_to_sqlite.py` / `csv_to_sqlite.ipynb`

```python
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
```

```
Inserted 4, duplicates ignored 1, invalid 2
  invalid: {'name': 'Kabir Singh', 'email': 'kabir.singh@example'}
  invalid: {'name': '', 'email': 'no.name@example.com'}

users table:
  (1, 'Asha Verma', 'asha.verma@example.com')
  (2, 'Rohan Das', 'rohan.das@example.com')
  (3, 'Meera Iyer', 'meera.iyer@example.com')
  (4, 'Zoya Khan', 'zoya.khan@example.com')
```

`users.csv` has the kind of mess real files have: `MEERA.IYER@` and `meera.iyer@` are the same person, one email has no domain ending, and one row has no name. `utf-8-sig` handles the hidden BOM that Excel adds to the start of CSV files.

### 4. Most complex Python code I have written

**[Context-Aware Multimodal Knowledge Retrieval System](https://github.com/spearb0lt/Context-Aware-Multimodal-Knowledge-Retrieval-System)**

A RAG system that turns a PDF into a searchable knowledge base across text, tables, figures, formulas and form fields, and answers with citations. The main app is about 3,000 lines of Python.

How it works:
- **Parsing:** Docling splits the PDF into elements, with pdfplumber as a fallback for tables Docling misses and Tesseract/EasyOCR for text inside figures. Every element is kept in its original form in a docstore.
- **Three retrieval paths run on every query:** (A) BGE embeddings of LLM-written summaries for "what is this about" questions, (B) BGE embeddings of the raw content (table cells, formulas, form fields, OCR text) for exact values such as a BLEU score of 41.0, and (C) CLIP text-to-image search for figures.
- **Ranking:** HyDE drafts a hypothetical answer and searches with it, results from the three paths are merged and deduplicated, and a cross-encoder (`ms-marco-MiniLM-L-6-v2`) reranks them.
- **Answering:** Gemini gets the raw table and the real image, never the summary, so it doesn't answer from a paraphrase. Groq LLaMA 3.3 70B writes the text and table summaries and Gemini 2.5 Flash describes the images.
- **Engineering:** every expensive step (parsing, summaries, OCR, embeddings) is cached by the PDF's SHA-256, so re-runs are close to free. CLIP vectors live in their own ChromaDB directory, because two persistent clients sharing one directory left one collection's HNSW files unwritten and it failed on reload.

### 5. Most complex database code I have written

**[BidRAG](https://github.com/spearb0lt/BidRAG)**

An open-source rebuild of Bidify, the tender-document RAG tool I worked on at Siemens. Postgres with pgvector is the only database: it stores the app data and the vectors together.
- **Two vector tables:** `embeddings` (one row per chunk) and `hierarchy_chunks` (a heading and taxonomy index). Each has an HNSW index (`vector_cosine_ops`, m = 16, ef_construction = 64), created by an SQLAlchemy `after_create` hook.
- **The whole chunk lives in a JSONB column** next to its vector, so a search returns the text, file name and page numbers straight away, with no join.
- **Every query is scoped by `project_id`,** with B-tree indexes on `(project_id)`, `(project_id, file_id)` and `(project_id, chunk_id)`. Deleting a file removes its rows from both tables in one transaction.
- **Getting startup order right:** the Postgres `initdb` hook only creates the `vector` extension, because the tables don't exist yet at that point and a failing init script kills the container. Seed data runs from the backend after SQLAlchemy has created the tables.
- **Safe seeding:** the RBAC seed uses `ON CONFLICT DO NOTHING` so it can run on every boot, and there's no hard-coded admin (the first account to register becomes admin). The 33 extraction prompts only load when the table is empty, so prompt edits made in the UI aren't overwritten. They're run through the raw DBAPI cursor because `:` and `%` inside the prompts would otherwise be read as bind parameters.
- The embedding dimension is fixed in the `vector(n)` column type when the tables are created, so switching embedding model families means re-ingesting.

---

## Problem Statement 2

### 1. Self-rating

| Area | Rating | Why |
|---|---|---|
| LLM | A | Built RAG and agent systems end to end ([Legal-RAG](https://github.com/spearb0lt/Legal-RAG), [BidRAG](https://github.com/spearb0lt/BidRAG), [Multi-Agent Fact Verifier](https://github.com/spearb0lt/Multi-Agent-Fact-Verifier)); LLM output validation at Siemens |
| Deep Learning | A | IEEE ISACC 2025 paper (soft-attention transfer learning for lung cancer); LoRA fine-tunes of SDXL and SD3.5 |
| AI | A | Global Rank 10, Meta Hacker Cup 2025 AI Track; AIR 722, GATE DA 2025 |
| ML | A | Federated and differentially private learning on industrial time series; causal inference on the Olist project |

### 2. Key architectural components of an LLM chatbot

```
User → Gateway → Input guard → Memory → Router ─┬─ Retrieval (RAG) ─┐
                                                ├─ Tools ───────────┼→ Prompt → LLM → Output guard → User
                                                └─ direct ──────────┘
Ingestion: docs → parse → chunk → embed → vector DB          Monitoring: logs, evals, cost
```

1. **API gateway:** login, rate limits and per-user quotas.
2. **Input guardrails:** catch prompt injection, mask PII, block off-topic requests.
3. **Conversation memory:** keeps chat history and summarises old turns so the context window doesn't overflow.
4. **Router:** decides whether a message needs retrieval, a tool call, or just a direct reply.
5. **Ingestion pipeline:** parse documents, split them into chunks, embed them and store them in a vector DB.
6. **Retriever:** hybrid search (vectors + BM25), then a reranker to pick the best chunks.
7. **Tools:** function calls with the least privilege they need (search, DB lookups, APIs).
8. **Prompt builder:** combines the system prompt, history and retrieved context within the token budget.
9. **LLM:** the model, behind one interface with a fallback provider.
10. **Output guardrails:** check citations, PII leaks and format before the answer is shown.
11. **Monitoring and evals:** trace every step, track cost and latency, and run a test set before each release.

**Approach:** start with the data (ingestion and retrieval quality decide most of the answer quality), add the LLM with a strict grounded prompt, then add guardrails on both sides and an eval set so changes can be measured. From a security view, treat everything the model reads or writes (user input, retrieved documents, tool output) as untrusted.

### 3. Vector databases

**What they are.** An embedding model converts text or images into vectors, so things with similar meaning end up close together. A vector database stores those vectors with their metadata and quickly finds the nearest ones to a query vector. It's the retrieval layer behind RAG, semantic search and recommendation engines.

Comparing the query to every vector (exact search) is too slow at millions of rows, so vector databases use approximate nearest neighbour (ANN) indexes:

| Index | How it works | Trade-off |
|---|---|---|
| **HNSW** | Multi-layer graph; search hops from coarse to fine neighbours | Fast with high recall, but uses the most memory |
| **IVF** | Groups vectors into clusters and only searches the nearest few | Less memory; recall depends on how many clusters you probe |
| **PQ** | Compresses vectors into short codes | Much smaller, loses some accuracy; often combined as IVF-PQ |

Other things that matter: metadata filtering, hybrid search (keyword search catches exact IDs like `CVE-2024-3094` that vectors miss), and updates or deletes without rebuilding the index.

**Hypothetical problem.** A security assistant for a multi-tenant cloud-security platform. Analysts ask questions over their own alerts, runbooks and incident notes plus shared CVE and NIST data. About 20 million chunks, 2,000 tenants, constant new alerts, and one hard rule: one tenant must never see another tenant's data.

**My choice: PostgreSQL + pgvector with an HNSW index.**
- **Tenant isolation:** Postgres row-level security enforces the tenant filter inside the database, so a bug in app code can't leak another tenant's data.
- **Hybrid search:** built-in full-text search (`tsvector`) covers the keyword side.
- **Consistency:** a row and its embedding commit in one transaction, and deleting a record deletes its vector too.
- **Scale and ops:** 20M vectors fits pgvector's HNSW on one large instance (`halfvec` halves the memory if needed), and it's one database the team already knows how to back up, secure and audit.
- **Why HNSW over IVF:** better recall at low latency, and it doesn't need retraining as new data arrives.

**When I'd choose something else:**
- **Qdrant or Milvus** for hundreds of millions of vectors or very high query rates, where a dedicated, distributed engine is worth running.
- **Pinecone** when a team wants zero ops, as long as sending data to a third party is acceptable (a hard sell for security data).
- **Chroma** for quick prototypes.
- **FAISS** for an in-process index inside one service, such as offline batch search.

---

## Problem Statement 3

**Project:** [Context-Aware Multimodal Knowledge Retrieval System](https://github.com/spearb0lt/Context-Aware-Multimodal-Knowledge-Retrieval-System)

A RAG system that turns a PDF into a searchable knowledge base across text, tables, figures, formulas and form fields, and answers with citations to the original content.

**Why it is hard:**
1. Summarising content before embedding matches how people ask questions, but breaks exact-value lookup: a question about the base model's BLEU score has to match the table cell "41.0", while the table's summary only says it reports BLEU scores.
2. I fixed it with a second index over raw table cells, formulas, form fields and OCR text, keyed to the same element ids so both paths return the original element, plus a CLIP index so figures can be found by description.
3. Three retrieval paths with incompatible scores then have to become one answer: results are merged and deduplicated, text and tables are reranked with a cross-encoder, and the model is always given the raw table and the real image rather than their summaries, so it never answers from a paraphrase.
