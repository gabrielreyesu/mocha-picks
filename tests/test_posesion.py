import pandas as pd

from kalshi_soccer.posesion import NEW, attach, name_map, parse, poss_features


def _feats():
    return pd.DataFrame({"date": pd.to_datetime(["2024-08-10", "2024-08-10", "2024-08-17", "2024-08-24"]),
                         "competition": "L", "season": "2425", "home": ["A", "C", "B", "A"], "away": ["B", "D", "A", "C"]})


def _st(f):
    return pd.DataFrame({"h_poss": 65.0, "a_poss": 35.0, "h_sa": 12.0, "a_sa": 5.0}, index=f.index)


def test_same_day_and_future_do_not_leak():
    f = _feats(); st = _st(f); out = poss_features(f, st)
    assert (out.iloc[:2][NEW] == 0).all().all()
    st2 = st.copy(); st2.loc[1, "h_poss"] = 99.0; st2.loc[2, "h_sa"] = 40.0
    out2 = poss_features(f, st2)
    assert out2.iloc[0]["poss_diff"] == out.iloc[0]["poss_diff"]
    assert out2.iloc[2]["poss_diff"] == out.iloc[2]["poss_diff"]     # el 17/08 no ve su propio partido
    assert out2.iloc[3]["sa_diff"] != out.iloc[3]["sa_diff"]          # el 24/08 sí lo ve
    assert out.iloc[2]["poss_diff"] < 0                               # B tuvo menos posesión que A


def test_missing_does_not_update():
    f = _feats(); st = _st(f); st.loc[0, "a_sa"] = float("nan")
    assert (poss_features(f, st).iloc[2][NEW] == 0).all()


def test_name_map_and_attach():
    d = pd.to_datetime(["2024-08-10", "2024-08-17", "2024-08-24", "2024-08-31"])
    fd = pd.DataFrame({"competition": "L", "date": d, "home": ["Man City", "Spurs", "Man City", "Spurs"],
                       "away": ["Spurs", "Man City", "Spurs", "Man City"], "hg": [1.0, 2.0, 3.0, 0.0], "ag": [0.0, 2.0, 1.0, 1.0]})
    es = fd.rename(columns={"home": "home_e", "away": "away_e"}).replace({"Man City": "Manchester City", "Spurs": "Tottenham Hotspur"})
    es[["h_poss", "a_poss", "h_sa", "a_sa"]] = [60.0, 40.0, 10.0, 4.0]
    mp = name_map(fd, es)
    assert mp[("L", "Manchester City")] == "Man City" and mp[("L", "Tottenham Hotspur")] == "Spurs"
    st = attach(fd, es, mp)
    assert st["h_poss"].notna().all()


def test_parse_skips_unfinished():
    ev = {"date": "2024-08-10T14:00Z", "status": {"type": {"completed": False}},
          "competitions": [{"competitors": []}]}
    assert parse(ev, "eng.1") is None
