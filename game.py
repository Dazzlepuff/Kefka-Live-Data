import json
import os
import random
import sqlite3
import threading
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from flask import Flask, abort, jsonify, render_template, request
from kafka import KafkaProducer
from kafka.errors import KafkaError

from catalog import BREEDS, EGG_PRICE

app = Flask(__name__)
DATA = Path(os.getenv("FARM_DIR", "data/farm"))
DATA.mkdir(parents=True, exist_ok=True)
BROKER = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
TOPIC = "egg-hatches"


def connect():
    return sqlite3.connect(DATA / "farm.db", timeout=10)


with closing(connect()) as db, db:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS farms (
            id TEXT PRIMARY KEY, coins INTEGER, tick INTEGER
        );
        CREATE TABLE IF NOT EXISTS hatches (
            id TEXT PRIMARY KEY, player TEXT, breed TEXT, payload TEXT, sent INTEGER DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS farm_collection ON hatches(player, breed);
    """)


def valid_id(value):
    try:
        return str(UUID(str(value)))
    except ValueError:
        abort(400, "Invalid ID")


def farm(db, player):
    now = int(time.time())
    db.execute("INSERT OR IGNORE INTO farms VALUES (?,40,?)", (player, now))
    coins, tick = db.execute("SELECT coins,tick FROM farms WHERE id=?", (player,)).fetchone()
    collection = dict(db.execute("SELECT breed,count(*) FROM hatches WHERE player=? GROUP BY breed", (player,)))
    rate = 1 + sum(collection.values())
    coins += max(0, now - tick) * rate
    db.execute("UPDATE farms SET coins=?,tick=? WHERE id=?", (coins, now, player))
    return dict(coins=coins, rate=rate, collection=collection)


@app.get("/")
def index():
    return render_template("farm.html", breeds=BREEDS, price=EGG_PRICE)


@app.get("/api/farms/<player>")
def state(player):
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        return jsonify(farm(db, valid_id(player)))


@app.post("/api/farms/<player>/hatches")
def hatch(player):
    player = valid_id(player)
    event_id = valid_id(request.get_json()["id"])
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        current = farm(db, player)
        prior = db.execute("SELECT player,payload FROM hatches WHERE id=?", (event_id,)).fetchone()
        if prior:
            if prior[0] != player:
                abort(409)
            return jsonify(event=json.loads(prior[1]), farm=current)
        if current["coins"] < EGG_PRICE:
            return jsonify(error="Your flock is earning coins. Try again soon."), 409
        rarity, breed, _ = random.choices(BREEDS, weights=[b[2] for b in BREEDS])[0]
        event = dict(event_id=event_id, player_id=player, rarity=rarity, breed=breed,
                     hatched_at=datetime.now(timezone.utc).isoformat())
        db.execute("UPDATE farms SET coins=coins-? WHERE id=?", (EGG_PRICE, player))
        db.execute("INSERT INTO hatches(id,player,breed,payload) VALUES (?,?,?,?)",
                   (event_id, player, breed, json.dumps(event)))
        return jsonify(event=event, farm=farm(db, player))


def publish():
    producer = None
    while True:
        try:
            with closing(connect()) as db:
                pending = db.execute("SELECT id,payload FROM hatches WHERE sent=0 ORDER BY rowid LIMIT 50").fetchall()
                for event_id, payload in pending:
                    if producer is None:
                        producer = KafkaProducer(bootstrap_servers=BROKER, acks="all", retries=3)
                    producer.send(TOPIC, key=event_id.encode(), value=payload.encode()).get(timeout=15)
                    with db:
                        db.execute("UPDATE hatches SET sent=1 WHERE id=?", (event_id,))
        except (KafkaError, OSError) as err:
            app.logger.warning("Hatches waiting for Kafka: %s", err)
            time.sleep(3)
        time.sleep(0.5)


if __name__ == "__main__":
    threading.Thread(target=publish, daemon=True).start()
    app.run(host="0.0.0.0", port=8000)
