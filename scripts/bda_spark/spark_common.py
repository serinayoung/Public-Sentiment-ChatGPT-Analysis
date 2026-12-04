# spark_common.py - shared functions for scripts 01, 02 and 03 (do not run this file directly)
import os, sys, re, sqlite3, threading, time
import pandas as pd
import psutil

# Make sure Spark uses the same Python (important on Windows)
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.ml import Pipeline
from pyspark.ml.feature import RegexTokenizer, StopWordsRemover, HashingTF, IDF, StringIndexer
from pyspark.ml.classification import LogisticRegression

DB_PATH = "bda_group_assignment_cleaned.db"   # same folder as the scripts
os.makedirs("output", exist_ok=True)


def get_spark(driver_mem="4g"):
    spark = (SparkSession.builder
             .master("local[*]")
             .appName("BDA_Group13_Spark")
             .config("spark.driver.memory", driver_mem)
             .config("spark.sql.shuffle.partitions", "8")
             .config("spark.ui.showConsoleProgress", "false")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def load_bdstar():
    """Read cleaned_bdstar into pandas (ID, text, label). Drop empty texts."""
    con = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT ID, text_clean AS text, label FROM cleaned_bdstar", con)
    con.close()
    df = df[df["text"].notna() & (df["text"].str.strip() != "")]
    return df


def load_ids(size):
    return pd.read_csv(f"bench_ids_{size}.csv")["ID"]


def build_pipeline():
    """TF-IDF + Logistic Regression (multinomial: negative/neutral/positive)."""
    return Pipeline(stages=[
        StringIndexer(inputCol="label", outputCol="label_idx", handleInvalid="skip"),
        RegexTokenizer(inputCol="text", outputCol="tokens", pattern="\\W+", toLowercase=True),
        StopWordsRemover(inputCol="tokens", outputCol="filtered"),
        HashingTF(inputCol="filtered", outputCol="tf", numFeatures=1 << 16),
        IDF(inputCol="tf", outputCol="features"),
        LogisticRegression(featuresCol="features", labelCol="label_idx",
                           maxIter=20, regParam=0.01, family="multinomial"),
    ])


class PeakMemory:
    """Sample RSS (MB) of the Python process + all child processes (Spark JVM) every 0.1 s."""
    def __enter__(self):
        self.peak = 0.0
        self._stop = False
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()
        return self

    def _rss(self):
        p = psutil.Process()
        total = 0
        for q in [p] + p.children(recursive=True):
            try:
                total += q.memory_info().rss
            except psutil.Error:
                pass
        return total / 1024 / 1024

    def _run(self):
        while not self._stop:
            self.peak = max(self.peak, self._rss())
            time.sleep(0.1)

    def __exit__(self, *a):
        self._stop = True
        self._t.join()
        self.peak = max(self.peak, self._rss())


def clean_text(x):
    """Same as clean_text() in 00_helpers.R (for the gold set tweets)."""
    x = re.sub(r"<[^>]+>", " ", x)
    x = x.replace("&#x27;", "'").replace("&#39;", "'").replace("&quot;", '"')
    x = x.replace("&#x2F;", "/").replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&")
    x = re.sub(r"https?://\S+", " ", x)
    x = re.sub(r"@\w+", " ", x)
    return re.sub(r"\s+", " ", x).strip()
