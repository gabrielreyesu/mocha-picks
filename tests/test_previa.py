import pandas as pd

from kalshi_nba.previa import previa, season_start, table


def _rows():
    rows, t0 = [], pd.Timestamp("2026-08-15", tz="UTC")
    teams = [str(i) for i in range(8)]
    k = 0
    for w in range(6):
        for i in range(0, 8, 2):
            h, a = teams[(i + w) % 8], teams[(i + 1 + 2 * w) % 8]
            if h == a:
                continue
            t = t0 + pd.Timedelta(days=7 * w + i)
            gf, ga = (3, 0) if h == "0" else (1, 1)
            for team, opp, ha, f, g_ in ((h, a, "L", gf, ga), (a, h, "V", ga, gf)):
                rows.append({"eid": str(k), "t": t, "code": "esp.1", "team": team, "name": f"T{team}", "opp": f"T{opp}", "ha": ha,
                             "gf": f, "ga": g_, "sh_f": 10 + (5 if team == "0" else 0), "sh_a": 10, "sot_f": 4, "sot_a": 4,
                             "cor_f": 5, "cor_a": 5, "fou_f": 11, "car_f": 2})
            k += 1
    return pd.DataFrame(rows)


def test_only_past_games_are_used():
    r = _rows(); kick = r["t"].iloc[len(r) // 2]
    out = previa(r, [], "0", "1", kick, "esp.1", "LaLiga")
    r2 = r.copy(); r2.loc[r2["t"] >= kick, ["gf", "sh_f"]] = [9, 99]     # cambiar el futuro no cambia la previa
    assert previa(r2, [], "0", "1", kick, "esp.1", "LaLiga") == out


def test_rank_table_and_dato():
    r = _rows(); kick = r["t"].max() + pd.Timedelta(days=1)
    out = previa(r, [], "0", "1", kick, "esp.1", "LaLiga")
    assert out["tabla"]["h"]["pos"] == 1
    assert out["rangos"]["sh_f"]["h"][1] == 1
    assert any("el que más remates a favor" in x for x in out["datos"])
    assert out["descanso"]["h"]["dias"] >= 1


def test_season_start_and_us_table():
    assert season_start(pd.Timestamp("2026-03-01", tz="UTC"), "esp.1") == pd.Timestamp("2025-07-01", tz="UTC")
    assert season_start(pd.Timestamp("2026-03-01", tz="UTC"), "bra.1") == pd.Timestamp("2026-01-01", tz="UTC")
    assert season_start(pd.Timestamp("2026-12-01", tz="UTC"), "nba") == pd.Timestamp("2026-10-01", tz="UTC")
    d = pd.DataFrame({"eid": ["1", "1", "2", "2", "3", "3"], "team": ["a", "b", "a", "b", "a", "b"], "name": list("ababab"),
                      "gf": [100, 90, 100, 90, 80, 95], "ga": [90, 100, 90, 100, 95, 80]})
    tb = table(d, soccer=False)
    assert tb.loc["a", "pts"] == 2 and tb.loc["a", "pos"] == 1
