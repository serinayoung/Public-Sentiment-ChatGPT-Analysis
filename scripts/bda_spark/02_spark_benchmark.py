# 02_spark_benchmark.py - Benchmark Spark MLlib (TF-IDF + LogReg) on 10K/100K/500K
# Run on the SAME laptop as the R benchmark. Close other apps first.
# Output: output/benchmark_Spark.csv (same format as benchmark_R.csv),
#         output/benchmark_Spark_all_runs.csv, output/machine_info_spark.txt
import os, platform, statistics as st
import pandas as pd
from spark_common import *

SIZES = [int(s) for s in os.environ.get("BENCH_SIZES", "10000,100000,500000").split(",")]
REPS = 3

spark = get_spark()
all_df = load_bdstar().set_index("ID")

# Warm-up (cold JVM on first run) - not counted in the results
warm = spark.createDataFrame(all_df.head(2000).reset_index()[["ID", "text", "label"]])
build_pipeline().fit(warm).transform(warm).count()

runs = []
for s in SIZES:
    ids = load_ids(s)
    sub = all_df.loc[all_df.index.intersection(ids)].reset_index()[["ID", "text", "label"]]
    sdf = spark.createDataFrame(sub).repartition(8).cache()
    sdf.count()                                  # load into cache; this time is NOT counted
    for r in range(1, REPS + 1):
        with PeakMemory() as pm:
            t0 = time.perf_counter()
            model = build_pipeline().fit(sdf)    # train
            model.transform(sdf).count()         # predict all rows
            secs = time.perf_counter() - t0
        runs.append(dict(tool="Spark MLlib", n_rows=len(sub), run=r,
                         seconds=round(secs, 2), peak_mem_mb=round(pm.peak, 1)))
        print(f"Done: {s} rows, run {r} - {secs:.2f} s, peak {pm.peak:.0f} MB")
    sdf.unpersist()

runs = pd.DataFrame(runs)
runs.to_csv("output/benchmark_Spark_all_runs.csv", index=False)
bench = (runs.groupby(["tool", "n_rows"])
             .agg(median_seconds=("seconds", "median"),
                  median_peak_mem_mb=("peak_mem_mb", "median")).reset_index())
print(bench)
bench.to_csv("output/benchmark_Spark.csv", index=False)

with open("output/machine_info_spark.txt", "w") as f:
    import pyspark
    f.write(f"Python: {platform.python_version()}\nPySpark: {pyspark.__version__}\n"
            f"OS: {platform.system()} {platform.release()}\nMachine: {platform.node()}\n"
            f"Date: {pd.Timestamp.now()}\n")
print("\nDONE. Send output/benchmark_Spark.csv and machine_info_spark.txt to Erin.")
spark.stop()
