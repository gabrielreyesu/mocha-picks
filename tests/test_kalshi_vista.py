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
