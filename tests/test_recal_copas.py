"""Activación de la recalibración validada en copas europeas (#104)."""
import json

from kalshi_intl import ligas


def test_copas_europeas_se_recalibran_y_las_demas_no():
    base = [0.55, 0.25, 0.20]
    for code in ("uefa.champions", "uefa.europa", "uefa.europa.conf"):
        p = ligas.recalibrate(code, base)
        assert abs(sum(p) - 1) < 1e-9 and p != base
        assert p[0] > base[0]                       # T = 1,08: el favorito sube un poco (el modelo era poco seguro)
        assert abs(p[0] - base[0]) < 0.03           # cambio pequeño
    for code in ("fifa.world", "fifa.friendly", "esp.2"):
        assert ligas.recalibrate(code, base) == base


def test_parametro_es_el_de_la_prueba():
    cfg = json.loads(ligas.CLUBES_CAL.read_text())        # param_produccion de reports/recalibrar_intl.json (#104)
    assert abs(cfg["param"][0] - 1.0825) < 1e-3 and len(cfg["param"]) == 3
    assert set(cfg["codes"]) == {"uefa.champions", "uefa.europa", "uefa.europa.conf"}


def test_archivo_ausente_no_rompe(tmp_path):
    assert ligas.recalibrate("uefa.champions", [0.5, 0.3, 0.2], files=[tmp_path / "x.json"]) == [0.5, 0.3, 0.2]
