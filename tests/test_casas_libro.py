import pandas as pd

from kalshi_external.casas_libro import COLS, latest, parse_books, plan, record
from kalshi_nba.analisis import analyze

EV = {"id": "e1", "home_team": "Arsenal", "away_team": "Chelsea", "commence_time": "2026-12-06T15:00:00Z",
      "bookmakers": [{"key": "draftkings", "title": "DraftKings", "markets": [{"key": "h2h", "outcomes": [
          {"name": "Arsenal", "price": 2.0}, {"name": "Draw", "price": 3.5}, {"name": "Chelsea", "price": 4.0}]}]},
                     {"key": "fanduel", "title": "FanDuel", "markets": [{"key": "h2h", "outcomes": [
                         {"name": "Arsenal", "price": 1.9}, {"name": "Draw", "price": 3.6}, {"name": "Chelsea", "price": 4.2}]}]},
                     {"key": "rota", "title": "Rota", "markets": [{"key": "h2h", "outcomes": [{"name": "Arsenal", "price": 2.0}]}]}]}


def test_parse_quita_margen_y_descarta_incompletas():
    r = parse_books(EV, "eng.1", "2026-12-05T10:00:00Z")
    assert [x["book_key"] for x in r] == ["draftkings", "fanduel"]
    assert abs(r[0]["p_H"] + r[0]["p_D"] + r[0]["p_A"] - 1) < 1e-4 and r[0]["p_H"] > r[0]["p_A"]


def test_plan_rota_cuando_no_alcanza():
    s = list("abcde")
    assert plan(s, 10, 1, 3) == s
    assert plan(s, 2, 1, 0) == ["a", "b"] and plan(s, 2, 1, 1) == ["c", "d"]
    assert plan(s, 1, 2, 0) == []            # 1 crédito no alcanza para 2 regiones


def test_record_solo_antes_del_inicio_y_respeta_reserva(tmp_path):
    later = dict(EV, id="e2", commence_time="2026-12-01T00:00:00Z")      # ya empezó: no se guarda

    class R:
        status_code = 200
        headers = {"x-requests-remaining": "30"}                       # por debajo de la reserva: se detiene tras 1
        def json(self):
            return [EV, later]

    class S:
        calls = 0
        def get(self, *a, **k):
            S.calls += 1
            return R()
    out = tmp_path / "c.csv"
    n = record(key="x", regions="us", budget=5, session=S(), now=pd.Timestamp("2026-12-05T10:00:00Z"), out=out,
               clock=lambda: pd.Timestamp("2026-12-05T10:00:01Z"))
    assert n == 2 and S.calls == 1
    assert list(pd.read_csv(out).columns) == COLS


def test_latest_usa_solo_fotos_previas_y_analisis_contrasta():
    rows = parse_books(EV, "eng.1", "2026-12-05T10:00:00Z")
    rows += [dict(row, snapshot_utc="2026-12-06T16:00:00Z", p_H=0.99) for row in rows]
    third = dict(EV["bookmakers"][0], key="betmgm", title="BetMGM")
    rows += parse_books(dict(EV, bookmakers=[third]), "eng.1", "2026-12-05T11:00:00Z")
    df = pd.DataFrame(rows)[COLS]
    L = latest("Arsenal", "Chelsea", "2026-12-06T15:00:00Z", {"liga", "eng.1"}, df=df)
    assert [b for b, _ in L] == ["BetMGM", "DraftKings", "FanDuel"] and len(L[0][1]) == 3
    assert all(probs[0] < 0.99 for _, probs in L)
    assert latest("Arsenal", "Chelsea", "2026-12-06T15:00:00Z", {"nba"}, df=df) == []
    g = {"sport": "liga", "home": "Arsenal", "away": "Chelsea", "three": True, "pick": "Arsenal", "prob": 0.5,
         "src": "casas", "rows": [], "libros": L}
    a = analyze(g, {}, {})
    assert any("Contraste de 3 casas" in x and "todas lo ven" in x for x in a["puntos"])


def test_record_descarta_respuesta_tardia_y_actualizacion_en_el_inicio(tmp_path):
    kickoff = pd.Timestamp(EV["commence_time"])
    requested = kickoff - pd.Timedelta(seconds=1)

    class Response:
        status_code = 200
        headers = {}
        def json(self):
            return [EV]

    class Session:
        def get(self, *args, **kwargs):
            return Response()

    out = tmp_path / "c.csv"
    assert record(key="x", regions="us", budget=1, session=Session(), now=requested, out=out,
                  clock=lambda: kickoff) == 0
    assert not out.exists()
    late_book = dict(EV["bookmakers"][0], last_update=kickoff.isoformat())
    assert parse_books(dict(EV, bookmakers=[late_book]), "eng.1", requested.isoformat()) == []
