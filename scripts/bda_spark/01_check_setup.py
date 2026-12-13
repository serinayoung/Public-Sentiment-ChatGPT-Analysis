# AI-assisted (Claude)
# 01_check_setup.py - check that everything is ready before the benchmark
import os, platform, psutil
from spark_common import *

print("Python  :", platform.python_version())
import pyspark; print("PySpark :", pyspark.__version__)
print("DB found :", os.path.exists(DB_PATH))
for s in (10000, 100000, 500000):
    print(f"bench_ids_{s}.csv found:", os.path.exists(f"bench_ids_{s}.csv"))
print("RAM available (GB):", round(psutil.virtual_memory().available / 1024**3, 1))

df = load_bdstar()
print("bdstar rows:", len(df)); print(df.label.value_counts())

spark = get_spark()
print("Spark version:", spark.version)
sdf = spark.createDataFrame(df.head(1000)[["ID", "text", "label"]])
model = build_pipeline().fit(sdf)
print("Pipeline OK - trained successfully on 1000 rows.")
spark.stop()
