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
- Stack: Python 3.13 (pandas, sqlite3), SQLite, R 4.6.1 with RStudio, Apache Spark (PySpark 4.3.0) on Java 17, and Google Sheets for labelling.
- Repository layout: all code is in scripts/. The two Python scripts sit at the top, with the R scripts in BDA_R_analysis/ and the Spark scripts in bda_spark/. The visualisation dashboard is in dashboard/, next to scripts/. The databases and raw data are not in the repo.

```
README.md
dashboard/
    Group_13_Dashboard.html       visualisation dashboard (open in a browser)
scripts/
    loader.py, clean_data.py      Part 1: ingestion and cleaning (Python)
    BDA_R_analysis/               Part 2: R analysis, EDA and lexicon sentiment
    bda_spark/                    Part 3: Spark pipeline
    BDA_goldset/                  Part 4: gold set sampling and Fleiss' Kappa
    BDA_evaluation/               Part 4: model evaluation
    BDA_benchmark/                Part 4: R vs Spark benchmark results and plots
```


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
- Requirements: Python 3.13 or later, Java 17 or later, and the packages pyspark, pandas, psutil and pyarrow (pip install pyspark pandas psutil pyarrow). Put the three scripts, spark_common.py, bda_group_assignment_cleaned.db, gold_set_master.csv and the bench_ids files together in scripts/bda_spark/. The bench_ids files are made by the R scripts, so copy them over from BDA_R_analysis/output/ first.
  
- Run in this order, from a Command Prompt opened in scripts/bda_spark/:
1) 01_check_setup.py to check the setup (it should end with Pipeline OK)
2) 02_spark_benchmark.py for the Spark benchmark (close other apps first for fair timings)
3) 03_spark_train_eval.py to train and evaluate the model
   
- spark_common.py is a helper used by the other scripts, so don't run it directly. Results go to output/: the benchmark files, spark_eval.csv (accuracy and macro-F1), machine_info_spark.txt, and pred_spark.csv (gold-set predictions, used in Part 4).
- The Spark benchmark reported in Table 5.4 of the report is in scripts/BDA_benchmark/ (Laptop 1 (AMD Ryzen 3 3250U), the same laptop as the R benchmark). The folder scripts/bda_spark/spark output/ holds an earlier run on a second laptop, which showed the same pattern.

PART 4: EVALUATION AND FINAL RESULTS
- Requirements: R 4.6.1, RStudio, and the packages dplyr, readr, tidyr, stringr, lubridate, ggplot2 and scales. For each script, set the working directory to the source file location in RStudio, then click Source.
  
- Run in this order:
1) BDA_goldset/gold_set_sampling.R samples the 1,050 tweets (seed 13) and creates a labelling file per member plus 50 spares. It needs Twitter Jan Mar.csv in the same folder.
Label your own file in Google Sheets, then save it as CSV in BDA_goldset/labelled/.
2) BDA_goldset/build_gold_set.R builds the final gold set (926 tweets) and calculates Fleiss' Kappa (0.406).
3) BDA_evaluation/evaluate_models.R compares the R and Spark models on accuracy, macro-F1, F1 by class and confusion matrices.
4) BDA_benchmark/benchmark_plots.R plots the R and Spark benchmark results for time and memory.
   
- Steps 2 to 4 run directly from the files already in the repo. Results are saved in gold_set_output/, evaluation_output/ and benchmark_output/ and the final plots are in the last two.


[VISUALISATION DASHBOARD]

The dashboard is dashboard/Group_13_Dashboard.html. It is a single, self-contained HTML file, so it needs no internet connection and no installation.
- To open it: download the file (click it on GitHub, then the Download raw file button) and double-click it to open in Chrome, Edge or Firefox. GitHub shows HTML files as code, so it must be opened from your computer.
- To save it as PDF: open it in Chrome, press Ctrl+P and choose Save as PDF. All four tabs are printed.

It has four tabs, and each chart shows exact values on hover and has a Show table option:
1. Data & EDA: records before and after cleaning, gold set labels, weekly post volume, post length and top words per platform
2. RQ1 Models: accuracy, macro-F1, F1 by class and confusion matrices for the R lexicon and Spark MLlib
3. RQ2 Platforms: sentiment share on Twitter and Hacker News, and the weekly positive and negative share
4. RQ3 Scalability: execution time and peak memory of R and Spark at ~10.7K, ~106K and ~515K rows

All numbers come from the result files in this repo (BDA_R_analysis/output/, BDA_goldset/gold_set_output/, BDA_evaluation/evaluation_output/ and BDA_benchmark/benchmark_output/), so they match the report.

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
