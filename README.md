# Kefka Live Data

Kefka Live Data tracks events from a multiplayer game as they happen. Each egg hatched in the game creates a record in Apache Kafka. Spark Structured Streaming groups those records by minute and rarity, and a Dash dashboard compares observed hatch rates with the configured odds.

What happens if a player retries a request while the stream processor is offline? The game should charge the player once, and the dashboard should count one hatch when processing resumes.

## Try a recovery test

1. Start the services below. Hatch a few eggs and record the dashboard total after it catches up.
2. Run `docker compose stop spark`. With only one farm active, hatch three more eggs. The game should keep working while the chart stays unchanged.
3. Run `docker compose start spark` and wait for the next batches. The total should increase by three. Check the event IDs if the counts differ.

The [game](game.py) commits the charge and pending event together. The [stream processor](stream.py) counts distinct hatch IDs within each minute and rarity group. Spark retains historical IDs in memory, so a long-running deployment would need a retention policy.

## Run locally

The game runs as **Sunny Side Hatchery** and the dashboard as **Coop Census**.

Install Docker with Compose and start its engine. Run these commands from the repository root.

```sh
docker compose up --build -d
docker compose logs -f spark
```

The first launch downloads images, Python dependencies, and Spark's matching Kafka connector from Maven. Once Spark starts the streaming query, open the [hatchery](http://localhost:8000) and [Coop Census](http://localhost:8050). A private browsing window gives you a second farm. The dashboard initially shows zero hatches. Use `docker compose down` to stop the services and keep the farm, Kafka log, and Spark checkpoint.

## Trace a hatch from the browser to the dashboard

1. The browser keeps a random farmer ID in localStorage. A click supplies that ID and a unique hatch request ID.
2. Flask chooses a breed and commits the coin charge, collection entry, and pending event to SQLite together. Retrying the same request returns the original chicken.
3. A background producer sends the saved JSON event to the Kafka topic `egg-hatches`. Kafka acknowledges the write before the producer marks it sent.
4. Spark Structured Streaming parses Kafka messages, groups them by UTC minute and rarity, and counts distinct hatch IDs within each group. This avoids counting a resent hatch twice. It saves stream progress in a checkpoint and publishes a JSON snapshot every batch with new data.
5. Dash reads the snapshot every two seconds. Plotly shows rarity counts, hatches per active minute, and observed odds alongside configured probabilities.

This setup uses a single broker. Restarting the consumer demonstrates catch-up behavior but does not test broker failover.

## Component check

With Python dependencies from requirements.txt installed, run `python smoke.py` to check the game API, retry handling and dashboard figures. The recovery exercise above checks the live Kafka and Spark integration.
