import pandas as pd

from kalshi_intl.sombra_tiros import last_pre


def test_solo_la_ultima_foto_antes_del_inicio():
    s = pd.DataFrame({"event_id": ["1", "1", "1"], "kickoff_utc": ["2026-12-01T20:00Z"] * 3,
                      "snapshot_utc": ["2026-12-01T10:00Z", "2026-12-01T19:00Z", "2026-12-01T21:00Z"],
                      "s_H": [0.5, 0.6, 0.9], "s_D": [0.3] * 3, "s_A": [0.2, 0.1, 0.0],
                      "p_H": [0.5] * 3, "p_D": [0.3] * 3, "p_A": [0.2] * 3})
    r = last_pre(s)
    assert len(r) == 1 and r["s_H"].iloc[0] == 0.6          # la de las 21:00 es posterior al inicio
