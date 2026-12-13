# AI-assisted (Claude, Anthropic), Semester 1 2026/2027. Drafted with AI; run, tested and edited by Esther Christine Jude Valentine.
import sqlite3, re, html, pandas as pd

RAW = "bda_group_assignment.db"
OUT = "bda_group_assignment_cleaned.db"
import os
if os.path.exists(OUT):
    os.remove(OUT)
src = sqlite3.connect(RAW)
con = sqlite3.connect(OUT)
log = []

def note(table, step, before, after):
    log.append((table, step, before, after))
    print(f"{table:16s} {step:38s} {before:>9,} -> {after:>9,}  (removed {before-after:,})")

def norm(s):
    s = html.unescape(str(s)).lower()
    s = re.sub(r"https?://\S+|@\w+", "", s)
    return re.sub(r"\s+", " ", s).strip()

def text_clean(s):
    s = html.unescape(str(s))
    s = re.sub(r"https?://\S+", " ", s)
    s = re.sub(r"@\w+", " ", s)
    return re.sub(r"\s+", " ", s).strip()

gold = pd.read_sql("SELECT * FROM gold_set", src)
gold_norm = set(gold.text.map(norm))

gold.to_sql("gold_set", con, if_exists="replace", index=False)

# ---------- 1. bdstar ----------
b = pd.read_sql("SELECT * FROM bdstar_raw", src)
n0 = len(b)
b = b.dropna(subset=["text", "label"])
note("bdstar", "drop missing text/label", n0, len(b))
n = len(b)
b["_norm"] = b.text.map(norm)
b = b[~b._norm.isin(gold_norm)]
note("bdstar", "remove gold-set overlap (leakage)", n, len(b))
n = len(b)
b = b.drop_duplicates(subset="_norm")
note("bdstar", "drop duplicate texts", n, len(b))
b = b.drop(columns="_norm")
b["text_clean"] = b.text.map(text_clean)
b.to_sql("cleaned_bdstar", con, if_exists="replace", index=False)

# ---------- 2. tweets ----------
t = pd.read_sql("SELECT * FROM tweets_raw", src)
n0 = len(t)
t["date_parsed"] = pd.to_datetime(t["date"], errors="coerce", utc=True)
t = t.dropna(subset=["date_parsed"])
note("tweets", "drop malformed rows (bad date)", n0, len(t))
n = len(t)
t = t[pd.to_numeric(t["id"], errors="coerce").notna()]
note("tweets", "drop non-numeric id", n, len(t))
n = len(t)
t = t.dropna(subset=["content"])
note("tweets", "drop missing content", n, len(t))
for c in ["like_count", "retweet_count"]:
    t[c] = pd.to_numeric(t[c], errors="coerce").fillna(0).astype(int)
n = len(t)
t["_norm"] = t.content.map(norm)
t = t.drop_duplicates(subset="content")
note("tweets", "drop duplicate texts", n, len(t))
t = t.drop(columns="_norm")
t["date"] = t["date_parsed"].dt.strftime("%Y-%m-%d %H:%M:%S")
t = t.drop(columns="date_parsed")
t["text_clean"] = t.content.map(text_clean)
t.to_sql("cleaned_tweets", con, if_exists="replace", index=False)

# ---------- 3. Hacker News ----------
h = pd.read_sql("SELECT * FROM hn_raw", src)
n0 = len(h)
h = h.dropna(subset=["comment_text"])
note("hacker_news", "drop missing comment_text", n0, len(h))
h["comment_text"] = h.comment_text.map(lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(s)))).strip())
n = len(h)
h = h[h.comment_text != ""]
note("hacker_news", "drop empty after stripping HTML", n, len(h))
n = len(h)
h = h.drop_duplicates(subset="comment_text")
note("hacker_news", "drop duplicate comments", n, len(h))
h["created_at"] = pd.to_datetime(h["created_at"], errors="coerce", utc=True).dt.strftime("%Y-%m-%d %H:%M:%S")
h["text_clean"] = h.comment_text.map(text_clean)
h.to_sql("cleaned_hn", con, if_exists="replace", index=False)

# ---------- summary ----------
print("\nFINAL cleaned tables:")
for tb in ["cleaned_tweets", "cleaned_hn", "cleaned_bdstar"]:
    print(f"  {tb}: {con.execute(f'SELECT COUNT(*) FROM {tb}').fetchone()[0]:,} rows")
left = con.execute("""SELECT COUNT(*) FROM cleaned_bdstar WHERE text IN (SELECT text FROM gold_set)""").fetchone()[0]
print("exact gold-set matches left in cleaned_bdstar:", left)
con.execute("VACUUM")
con.close()
src.close()
