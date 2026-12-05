"""La página solo muestra precios de Kalshi con mercado de verdad (compra y venta a <= 10¢)."""
from types import SimpleNamespace

from kalshi_nba.pagina import _kmid, _ktri


def test_libro_vacio_no_se_muestra():
    assert _kmid(0.06, 0.92) is None            # Bayern–Paderborn: daba «Kalshi 49%»
    assert _kmid(0.0, 0.05) == 0.025              # favorito claro en contra: precio bajo pero mercado real
    assert _kmid(None, 0.5) is None and _kmid(0.5, 0.5) is None
    assert _kmid(0.84, 0.86) == 0.85 and _kmid(0.80, 0.90) == 0.85


def test_tres_resultados():
    x = SimpleNamespace(k_bid_H=0.84, k_ask_H=0.86, k_bid_D=0.06, k_ask_D=0.93, k_bid_A=0.03, k_ask_A=0.05)
    assert _ktri(x) == [0.85, None, 0.04]


def test_ligas_usan_la_ultima_foto_antes_del_inicio(tmp_path):
    import pandas as pd
    from kalshi_nba.pagina import _ligas_kalshi
    r = pd.DataFrame({"match_id": [1, 2], "kickoff_utc": ["2026-12-04 19:30:00+00:00", "2026-12-05 15:00:00+00:00"],
                      "k_bid_H": [0.06, 0.06], "k_ask_H": [0.92, 0.92]})
    snap = tmp_path / "s.csv"
    snap.write_text("match_id,snapshot_utc,k_event,k_vol,k_bid_H,k_ask_H\n"
                    "1,2026-12-03T17:40:00+00:00,E1,500,0.84,0.86\n"
                    "1,2026-12-04T20:00:00+00:00,E1,900,0.99,1.00\n"      # posterior al inicio: no cuenta
                    "3,2026-12-03T17:40:00+00:00,E3,10,0.5,0.6\n")
    out = _ligas_kalshi(r, snap)
    assert list(out["k_bid_H"]) == [0.84, 0.06] and list(out["k_ask_H"]) == [0.86, 0.92]
    assert _ligas_kalshi(r, tmp_path / "no.csv") is r


def test_casas_de_ligas_antes_y_despues_del_inicio(tmp_path, monkeypatch):
    import json
    import pandas as pd
    from kalshi_nba import pagina
    monkeypatch.setattr(pagina, "P", tmp_path)
    (tmp_path / "stats.json").write_text(json.dumps({"games": {"liga:1": {"eid": "77"}, "liga:2": {"eid": "88"}}}))
    now = pd.Timestamp.now(tz="UTC").floor("min")
    r = pd.DataFrame({"match_id": [1, 2], "competition": ["Bundesliga", "Premier League"],
                      "kickoff_utc": [str(now + pd.Timedelta(hours=2)), str(now - pd.Timedelta(hours=2))]})
    item = {"provider": {"name": "X"}, "homeTeamOdds": {"moneyLine": -400}, "drawOdds": {"moneyLine": 500}, "awayTeamOdds": {"moneyLine": 900}}
    calls = []
    getter = lambda url: calls.append(url) or {"items": [item]}
    out = pagina._ligas_casas(r, now, getter)
    assert list(out) == [1] and abs(sum(out[1][f"mkt_{c}"] for c in "HDA") - 1) < 1e-9
    assert len(calls) == 1 and "ger.1/events/77" in calls[0]     # el partido ya empezado no se descarga (sin cuotas en vivo)
    reg = pd.read_csv(tmp_path / "liga_casas.csv")
    assert len(reg) == 1 and reg["match_id"].iloc[0] == 1
    pagina._ligas_casas(r, now, getter)                          # mismas cuotas: no se repite la foto
    assert len(pd.read_csv(tmp_path / "liga_casas.csv")) == 1
    later = pagina._ligas_casas(r, now + pd.Timedelta(hours=3), False)   # tras el inicio, sin red: la última foto previa
    assert abs(later[1]["mkt_H"] - out[1]["mkt_H"]) < 1e-9
    old = pagina._ligas_casas(r, now - pd.Timedelta(days=1), getter)    # simulación con otra fecha: no escribe
    assert len(pd.read_csv(tmp_path / "liga_casas.csv")) == 1 and old


def test_descarta_cuota_recibida_al_inicio(tmp_path, monkeypatch):
    import json
    import pandas as pd
    from kalshi_nba import pagina

    monkeypatch.setattr(pagina, "P", tmp_path)
    (tmp_path / "stats.json").write_text(json.dumps({"games": {"liga:1": {"eid": "77"}}}))
    start = pd.Timestamp("2026-12-04T19:00Z")
    before = start - pd.Timedelta(minutes=1)
    games = pd.DataFrame({"match_id": [1], "competition": ["Bundesliga"], "kickoff_utc": [start]})
    item = {"provider": {"name": "X"}, "homeTeamOdds": {"moneyLine": -400},
            "drawOdds": {"moneyLine": 500}, "awayTeamOdds": {"moneyLine": 900}}
    getter = lambda url: {"items": [item]}
    path = tmp_path / "liga_casas.csv"

    assert pagina._ligas_casas(games, before, getter, path, clock=lambda: start) == {}
    assert not path.exists()
    original = pagina._ligas_casas(games, before, getter, path, clock=lambda: before)
    snapshot = path.read_bytes()
    item["homeTeamOdds"]["moneyLine"] = -800
    result = pagina._ligas_casas(games, before, getter, path, clock=lambda: start + pd.Timedelta(seconds=1))
    assert result[1]["mkt_H"] == original[1]["mkt_H"]
    assert path.read_bytes() == snapshot
