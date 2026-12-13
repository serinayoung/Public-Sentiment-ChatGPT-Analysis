# AI-assisted (Claude, Anthropic), Semester 1 2026/2027. Drafted with AI; run, tested and edited by Esther Christine Jude Valentine.
import os, sqlite3, json, pandas as pd

BASE = "BDA ASSIGNMENT DATASET/dataset/"

if os.path.exists("bda_group_assignment.db"):
    os.remove("bda_group_assignment.db")
con = sqlite3.connect("bda_group_assignment.db")

for i, c in enumerate(pd.read_csv(BASE + "chatgpt tweets/Twitter Jan Mar.csv/Twitter Jan Mar.csv", chunksize=100_000)):
    c.to_sql("tweets_raw", con, if_exists="replace" if i == 0 else "append", index=False)

pd.read_csv("gold_set_master.csv").to_sql("gold_set", con, if_exists="replace", index=False)

hits = json.load(open(BASE + "hacker news/chatgpt_hn_2023_q1.json", encoding="utf-8"))["hits"]
hn = pd.DataFrame(hits)[["objectID", "author", "comment_text", "story_title", "created_at", "story_id", "parent_id"]]
hn.to_sql("hn_raw", con, if_exists="replace", index=False)

for f, split in [("sentiment/bdstar/test/ChatGPT_sentiment.json", "test"),
                 ("sentiment/bdstar/validation/mteb.json", "validation")]:
    d = pd.read_json(BASE + f)
    d["split"] = split
    d.to_sql("bdstar_raw", con, if_exists="append", index=False)

for t in ["tweets_raw", "hn_raw", "bdstar_raw", "gold_set"]:
    print(t, con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
