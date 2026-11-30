# Sunny Side Hatchery

A CSCI 312 Kafka streaming project. Hatch an egg, collect five breeds, and watch live farm statistics across players. A starter hen earns one coin per second. Each new chicken earns another coin per second and each egg costs ten coins.

## Run locally

Install Docker with Compose and start its engine. From this directory run:

```sh
docker compose up --build -d
docker compose logs -f spark
```

The first launch downloads images, Python dependencies, and Spark's matching Kafka connector from Maven. Once Spark starts the streaming query, open the [hatchery](http://localhost:8000) and [Coop Census](http://localhost:8050). A private browsing window gives you a second farm. The dashboard initially shows zero hatches. Use `docker compose down` to stop the services and keep the farm, Kafka log, and Spark checkpoint.

## Follow one egg

1. The browser keeps a random farmer ID in localStorage. A click supplies that ID and a unique hatch request ID.
2. Flask chooses a breed and commits the coin charge, collection entry, and pending event to SQLite together. Retrying the same request returns the original chicken.
3. A background producer sends the saved JSON event to the Kafka topic `egg-hatches`. Kafka acknowledges the write before the producer marks it sent.
4. Spark Structured Streaming parses Kafka messages, groups them by UTC minute and rarity, and counts distinct hatch IDs within each group. This avoids counting a resent hatch twice. It saves stream progress in a checkpoint and publishes a JSON snapshot every batch with new data.
5. Dash reads the snapshot every two seconds. Plotly shows rarity counts, hatches per active minute, and observed odds alongside configured probabilities.

The demo uses one broker and a small in-memory aggregation in Spark. Keeping all historical hatch IDs in Spark state suits a classroom recording and needs a retention strategy for a long-running deployment.

## Five-minute presentation and recording

- 0:00–0:40. Introduce the question: do actual hatches match the advertised odds?
- 0:40–1:30. Show localStorage player identity and hatch eggs in two browser sessions.
- 1:30–2:20. Show a raw event in Kafka, pointing out its hatch ID, breed, rarity, and timestamp:

  ```sh
  docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server kafka:9092 --topic egg-hatches --from-beginning --max-messages 1
  ```
- 2:20–3:35. Show Spark's grouping in stream.py and the three dashboard plots. Compare the plotted total with your hatch count.
- 3:35–4:35. Run `docker compose stop spark`, hatch three eggs and show the dashboard holding steady. Run `docker compose start spark` and wait for the count to catch up.
- 4:35–5:00. Explain why small samples can differ from the configured odds. Submit source, PowerPoint, and the recorded demo to D2L per page 33 of 19.pdf.

## Component check

With Python dependencies from requirements.txt installed, run `python smoke.py` to check the game API, retry handling and dashboard figures. The recording steps above exercise the live Kafka and Spark integration.
