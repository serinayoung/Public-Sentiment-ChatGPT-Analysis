KD44103 Big Data Analytics | Group 13 | Semester 1, 2026/2027
Faculty of Computing and Informatics, Universiti Malaysia Sabah

ASSIGNMENT TITLE: COMPARATIVE SENTIMENT ANALYSIS OF CHATGPT DISCUSSIONS ON TWITTER AND HACKER NEWS USING R AND APACHE SPARK


[ABOUT]

When ChatGPT took off in early 2023, Twitter filled up with reactions from the general public, while Hacker News gave us a more technical crowd. This project asks whether the two communities feel differently about ChatGPT and by how much.
We built an end-to-end big data pipeline which is to load three datasets into SQL, clean them, analyze them in R and Apache Spark, classify each text as positive, neutral or negative and compare the two platforms. A hand-labelled gold set is the answer key for evaluating the models.
All three data types are covered and Tweet metadata is structured. The Hacker News comments and the bdstar labels come as JSON. Therefore, they are semi-structured. The tweet and comment text is unstructured.


[TEAM MEMBERS]

1.  Esther Christine Jude Valentine: SQL database, data cleaning, repository and README
2.  Nurshurayani binti Samsudin: R analysis, EDA and lexicon sentiment
3.  Nurnisriza binti De Afendi: Spark pipeline, TF-IDF and Logistic Regression
4.  Yusrina binti Mohammad Yuseri: gold set, evaluation and report


[DATA]

The files are too big for GitHub. Download them from our shared Drive folder:
https://drive.google.com/drive/folders/13JWRHumkZfNTLKIrnWJ3CtgqsXwJjhVl?usp=drive_link

1. ChatGPT tweets, Jan to Mar 2023 (Kaggle, CSV, 500,036 rows)
   https://www.kaggle.com/datasets/khalidryder777/500k-chatgpt-tweets-jan-mar-2023
2. Hacker News comments, Q1 2023 (Algolia API, JSON, 20,802 comments, keyword "ChatGPT")
   https://hn.algolia.com/api
3. bdstar Tweets Sentiment Analysis (Hugging Face, JSON, 847,118 test rows and 30,122 validation rows)
   https://huggingface.co/datasets/bdstar/Tweets-Sentiment-Analysis
4. Our gold set (CSV, 1,050 labelled tweets)

About bdstar, it has no train split, so we train on its test file, which is the ChatGPT-related one. The validation file is older and unrelated tweets. The label column is what we train on. The negative, neutral and positive columns are model-generated probabilities.


[PIPELINE]

- loader.py copies the raw sources and the gold set into a SQLite database. clean_data.py turns that into a second, cleaned database, which is frozen once shared. R and Spark both read from the cleaned database. Their predictions are scored against the gold set and the final step compares Twitter with Hacker News.
- Stack: Python 3.13 (pandas, sqlite3), SQLite, R 4.6.1 with RStudio, Apache Spark 3.5.9 on Java 17, and Google Sheets for labelling.
- Repository layout: everything is in scripts/. The two Python scripts sit at the top, with the R scripts in BDA_R_analysis/ and the Spark scripts alongside them. The databases and raw data are not in the repo.


[HOW TO RUN]

Run the parts in this order, since each one uses the previous output.

PART 1: INGESTION AND CLEANING (PYTHON)
- Requirements: Python 3.13 and pandas (pip install pandas).
- Put loader.py, clean_data.py, gold_set_master.csv and the extracted "BDA ASSIGNMENT DATASET" folder in one folder. The tweets file must be at: BDA ASSIGNMENT DATASET/dataset/chatgpt tweets/Twitter Jan Mar.csv/Twitter Jan Mar.csv
- Windows often nests the extracted folder twice. If yours has an extra level, move the inner folder up one level, or you will get a FileNotFoundError.
- Then run:
    python loader.py
    python clean_data.py

- loader.py creates bda_group_assignment.db and prints the row counts. You should see 500,036 tweets_raw, 20,802 hn_raw, 877,240 bdstar_raw and 1,050 gold_set. clean_data.py creates bda_group_assignment_cleaned.db, with 493,732 cleaned_tweets, 20,770 cleaned_hn and 868,839 cleaned_bdstar. Both scripts rebuild their database from scratch, so re-running is safe.

PART 2: R ANALYSIS 
- Requirements: R 4.6.1, RStudio, and the packages DBI, RSQLite, dplyr, tidyr, stringr, readr, ggplot2, lubridate, scales and tidytext. Put bda_group_assignment_cleaned.db in the same folder as the scripts.

- Run in this order:
1. 01_eda.R for the EDA plots
2. 02_lexicon_sentiment.R for Bing lexicon sentiment, gold-set predictions and the benchmark
3. 03_benchmark_only.R for the benchmark only (seed 42)

- 00_helpers.R is loaded by the other scripts. Results are written to output/.

PART 3: SPARK ANALYSIS
NURNISRIZA: add requirements, run order and output location, same style as Part 2.

PART 4: EVALUATION AND FINAL RESULTS
YUSRINA: add the evaluation script, how to run it and where the final plots are saved.


[CLEANING]

Cleaning is done in clean_data.py. The raw tables are never edited, and each step is logged so the report numbers can be traced.

Tweets: 34 malformed rows removed (multi-line tweets that broke the CSV), then 6,270 duplicate texts.
Hacker News: HTML tags stripped, then 32 duplicate comments removed.
bdstar: 70 rows matching the gold set removed, then 8,331 duplicate texts.

Each cleaned table also gets a text_clean column, which is the text without URLs and @mentions.
The gold-set step prevents data leakage. bdstar trains the model and the gold set tests it, so a tweet in both would inflate the scores. Matching is done on the text column after normalising case, URLs, @mentions and whitespace, so near-copies are caught too.


[GOLD SET]

We labelled 1,000 tweets (plus 50 spares for skipped rows). Of these, 200 were labelled independently by all four of us to calculate Fleiss' Kappa, which shows how well we agree. The other 800 are 200 per person.
Each tweet is positive, negative, neutral or skip (non-English, spam, or unrelated to ChatGPT or AI). We label the attitude towards ChatGPT and AI, not the author's mood, using a short guideline for sarcasm, mixed feelings, headlines, jokes and emojis.
