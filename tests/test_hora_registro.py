"""El registro corrige la hora de inicio cuando ESPN la cambia, sin tocar nada más."""
import shutil

import pandas as pd

from kalshi_nba.cli import sync_kickoff


def _reg(tmp_path):
    p = tmp_path / "nba_registry.csv"
    p.write_text("event_id,kickoff_utc,home,away,p_home,rest_h,created_utc\n"
                 "1,2026-12-04T05:00Z,Atlanta Hawks,Philadelphia 76ers,0.5526761728653787,,2026-12-01T10:00:00+00:00\n"
                 "2,2026-12-04T00:00Z,Boston Celtics,Miami Heat,0.61,2,2026-12-01T10:00:00+00:00\n")
    return p


def test_corrige_solo_la_hora_cambiada(tmp_path):
    p = _reg(tmp_path)
    before = p.read_text().splitlines()
    n = sync_kickoff(p, {"1": "2026-12-05T00:00Z", "2": "2026-12-04T00:00:00+00:00", "99": "2026-12-06T00:00Z"})
    assert n == 1                                    # «2» es la misma hora en otro formato; «99» no está registrado
    after = p.read_text().splitlines()
    assert after[0] == before[0] and after[2] == before[2]
    assert after[1] == before[1].replace("2026-12-04T05:00Z", "2026-12-05T00:00Z")   # probabilidades y vacíos intactos


def test_sin_cambios_no_reescribe(tmp_path):
    p = _reg(tmp_path)
    before = p.read_bytes()
    assert sync_kickoff(p, {"2": "2026-12-04T00:00Z"}) == 0
    assert sync_kickoff(p, {}) == 0
    assert sync_kickoff(tmp_path / "no_existe.csv", {"1": "2026-12-05T00:00Z"}) == 0
    assert p.read_bytes() == before


def test_registro_real_queda_igual_salvo_la_hora(tmp_path):
    src = "predictions/nba_registry.csv"
    p = tmp_path / "r.csv"
    shutil.copy(src, p)
    r = pd.read_csv(src, dtype=str)
    eid = r["event_id"].iloc[-1]
    sync_kickoff(p, {eid: "2030-01-01T00:00Z"})
    a, b = open(src).read().splitlines(), p.read_text().splitlines()
    diff = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    assert len(a) == len(b) and len(diff) == (r["event_id"] == eid).sum()
