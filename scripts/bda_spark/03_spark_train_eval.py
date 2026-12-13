# AI-assisted (Claude)
# 03_spark_train_eval.py - Train the model (500K benchmark rows), then evaluate accuracy and macro-F1.
# Part 1: 80/20 split on the bdstar data.
# Part 2: gold set - saves pred_spark.csv always; evaluates only if gold_labels.csv (gold_id,label) exists.
import os
import pandas as pd
from pyspark.ml.evaluation import MulticlassClassificationEvaluator
from spark_common import *

spark = get_spark()
all_df = load_bdstar().set_index("ID")
ids = load_ids(int(os.environ.get("TRAIN_SIZE", "500000")))
data = all_df.loc[all_df.index.intersection(ids)].reset_index()[["ID", "text", "label"]]
sdf = spark.createDataFrame(data)
train, test = sdf.randomSplit([0.8, 0.2], seed=42)
print("Train:", train.count(), " Test:", test.count())

model = build_pipeline().fit(train)
labels = model.stages[0].labels            # label order follows the index


def evaluate(pred_df, name, label_col="label_idx"):
    ev = MulticlassClassificationEvaluator(labelCol=label_col, predictionCol="prediction")
    acc = ev.setMetricName("accuracy").evaluate(pred_df)
    f1s = [ev.setMetricName("fMeasureByLabel").setMetricLabel(float(i)).evaluate(pred_df)
           for i in range(len(labels))]
    macro = sum(f1s) / len(f1s)
    print(f"\n[{name}] accuracy = {acc:.4f} | macro-F1 = {macro:.4f}")
    for l, f in zip(labels, f1s):
        print(f"   F1 {l}: {f:.4f}")
    return dict(set=name, accuracy=round(acc, 4), macro_f1=round(macro, 4))


results = [evaluate(model.transform(test), "bdstar test (20%)")]

# --- Gold set ---
# Step 1: predict ALL gold set tweets and save pred_spark.csv (no human labels needed).
if os.path.exists("gold_set_master.csv"):
    g = pd.read_csv("gold_set_master.csv")
    g["text"] = g["text"].astype(str).map(clean_text)
    g["label"] = "neutral"          # dummy value, only needed so the pipeline can run; not used for prediction
    gp = model.transform(spark.createDataFrame(g[["gold_id", "text", "label"]]))
    pred = gp.select("gold_id", "prediction").toPandas()
    pred["predicted_label"] = pred["prediction"].astype(int).map(dict(enumerate(labels)))
    pred = pred.drop(columns="prediction").sort_values("gold_id")
    pred.to_csv("output/pred_spark.csv", index=False)
    print(f"\nSaved: output/pred_spark.csv ({len(pred)} gold set tweets)")

    # Step 2: evaluate against human labels, only if Erin's gold_labels.csv exists.
    GOLD_LABELS = "gold_labels.csv"      # from Erin: columns gold_id, label (positive/neutral/negative)
    if os.path.exists(GOLD_LABELS):
        lab = pd.read_csv(GOLD_LABELS)[["gold_id", "label"]]
        g2 = g.drop(columns="label").merge(lab, on="gold_id")
        g2 = g2[g2["label"].isin(labels)]
        gp2 = model.transform(spark.createDataFrame(g2[["gold_id", "text", "label"]]))
        results.append(evaluate(gp2, f"gold set (n={len(g2)})"))
    else:
        print("(gold_labels.csv not found - accuracy / macro-F1 on the gold set will be calculated once Erin sends it.)")
else:
    print("gold_set_master.csv not found - put it in this folder.")

pd.DataFrame(results).to_csv("output/spark_eval.csv", index=False)
print("\nSaved: output/spark_eval.csv")
spark.stop()
