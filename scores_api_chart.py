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
