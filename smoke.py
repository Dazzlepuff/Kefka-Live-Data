"""Exercise the game API and dashboard with isolated data and no broker."""
import json
import os
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

with TemporaryDirectory() as tmp:
    os.environ["FARM_DIR"] = os.environ["ANALYTICS_DIR"] = tmp
    import dashboard
    import game

    client = game.app.test_client()
    assert client.get("/").status_code == 200
    url = f"/api/farms/{uuid4()}"
    assert client.get(url).json["coins"] == 40
    egg = {"id": str(uuid4())}
    first = client.post(url + "/hatches", json=egg).json
    retry = client.post(url + "/hatches", json=egg).json
    assert first["event"] == retry["event"]
    assert first["farm"]["rate"] == 2
    assert sum(retry["farm"]["collection"].values()) == 1
    with closing(game.connect()) as db:
        assert db.execute("SELECT count(*),sum(sent) FROM hatches").fetchone() == (1, 0)
    assert dashboard.app.server.test_client().get("/").status_code == 200
    assert dashboard.refresh(None)[0].startswith("0 ")
    rows = [dict(minute="2026-11-30 12:01", rarity="Rare", hatches=2)]
    Path(tmp, "counts.json").write_text(json.dumps(rows), encoding="utf-8")
    total, counts, pace, odds = dashboard.refresh(None)
    assert total.startswith("2 ") and sum(counts.data[0].y) == 2
    assert list(pace.data[0].y) == [2] and sum(odds.data[1].y) == 100
    print("Game API, hatch retry, pending event, and three dashboard figures passed.")
