import json
import os
from collections import Counter
from pathlib import Path

import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

from catalog import BREEDS

app = Dash(__name__)
app.title = "Coop Census"
app.layout = html.Main([
    html.H1("Coop Census"), html.P("Live hatch records from every farm"),
    html.Div(id="total"), dcc.Graph(id="rarities"), dcc.Graph(id="pace"),
    dcc.Graph(id="odds"), dcc.Interval(id="clock", interval=2000)
], style={"maxWidth": "960px", "margin": "2rem auto", "fontFamily": "system-ui"})


@app.callback(Output("total","children"), Output("rarities","figure"),
              Output("pace","figure"), Output("odds","figure"), Input("clock","n_intervals"))
def refresh(_):
    path = Path(os.getenv("ANALYTICS_DIR", "data/analytics")) / "counts.json"
    rows = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    rarities, minutes = Counter(), Counter()
    for row in rows:
        rarities[row["rarity"]] += row["hatches"]
        minutes[row["minute"]] += row["hatches"]
    names = [b[0] for b in BREEDS]
    total = sum(rarities.values())
    frequency = go.Figure(go.Bar(x=names, y=[rarities[n] for n in names], marker_color="#48785a"))
    frequency.update_layout(title="Chickens hatched by rarity", yaxis_title="Hatches")
    times = sorted(minutes)
    pace = go.Figure(go.Bar(x=times, y=[minutes[t] for t in times], marker_color="#d48832"))
    pace.update_layout(title="Hatches per active minute (UTC)", yaxis_title="Hatches")
    odds = go.Figure()
    odds.add_bar(name="Expected", x=names, y=[b[2] for b in BREEDS])
    odds.add_bar(name="Observed", x=names, y=[100*rarities[n]/total if total else 0 for n in names])
    odds.update_layout(title="Are the eggs beating the odds?", yaxis_title="Percent", barmode="group")
    return f"{total} hatches processed by Spark", frequency, pace, odds


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8050)
