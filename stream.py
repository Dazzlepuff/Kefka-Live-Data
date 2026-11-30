import json
import os
from pathlib import Path

from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.appName("Coop Census").getOrCreate()
spark.conf.set("spark.sql.session.timeZone", "UTC")
spark.sparkContext.setLogLevel("WARN")
root = Path(os.getenv("ANALYTICS_DIR", "data/analytics"))
root.mkdir(parents=True, exist_ok=True)

records = (spark.readStream.format("kafka")
           .option("kafka.bootstrap.servers", os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"))
           .option("subscribe", "egg-hatches").option("startingOffsets", "earliest").load())
schema = "event_id STRING, player_id STRING, rarity STRING, breed STRING, hatched_at TIMESTAMP"
events = records.select(F.from_json(F.col("value").cast("string"), schema).alias("e")).select("e.*")
# Keep unique IDs per bucket so retried deliveries count once in this classroom demo.
counts = (events.where("event_id IS NOT NULL AND hatched_at IS NOT NULL AND rarity IS NOT NULL")
          .groupBy(F.date_format("hatched_at", "yyyy-MM-dd HH:mm").alias("minute"), "rarity")
          .agg(F.size(F.collect_set("event_id")).alias("hatches")))


def snapshot(batch, batch_id):
    rows = [row.asDict() for row in batch.collect()]
    temp = root / "counts.tmp"
    temp.write_text(json.dumps(rows), encoding="utf-8")
    temp.replace(root / "counts.json")


(counts.writeStream.outputMode("complete").foreachBatch(snapshot)
 .option("checkpointLocation", str(root / "checkpoint"))
 .trigger(processingTime="3 seconds").start().awaitTermination())
