import pandas as pd

from kalshi_lineup.nfl_epa import EPARater


def test_sin_fugas_y_orden_local_visitante():
    games = pd.DataFrame({"event_id": ["1", "2"], "date": pd.to_datetime(["2024-09-08", "2024-09-15"]), "season_year": [2024, 2024]})
    emap = {"1": ("g1", "KC", "BAL"), "2": ("g2", "BAL", "KC")}
    tg = pd.DataFrame([("g1", "KC", "BAL", 60, 12.0, 30, 2.0, 30, 1, 35, 4), ("g1", "BAL", "KC", 60, -6.0, 24, -1.0, 30, 2, 35, 1),
                       ("g2", "BAL", "KC", 60, 0.0, 27, 0.0, 30, 0, 35, 2), ("g2", "KC", "BAL", 60, 0.0, 27, 0.0, 30, 0, 35, 2)],
                      columns=["game_id", "posteam", "defteam", "plays", "epa", "succ", "cpoe", "cp_n", "to", "db", "pr"])
    f = EPARater().process(games, tg, emap).set_index("event_id")
    assert f.loc["1", "epa_diff"] == 0                     # primer partido: nadie tiene historial (no ve su propio resultado)
    assert f.loc["2", "epa_diff"] < 0                      # BAL (local) perdió el duelo de EPA en el partido 1
    assert f.loc["2", "to_diff"] < 0                       # BAL cometió 2 pérdidas y forzó 1 en el partido 1
