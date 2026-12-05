import numpy as np
import pandas as pd

from kalshi_lineup.desglose import por_liga


def test_regla_fija_exige_desarrollo_y_confirmacion():
    rng = np.random.default_rng(0)
    n = 1200
    lig = np.repeat(["A", "B", "C"], n // 3)
    dates = pd.date_range("2022-01-01", periods=n // 3, freq="D").tolist() * 3
    dev = np.tile(np.r_[np.ones(n // 6, bool), np.zeros(n // 6, bool)], 3)
    a = rng.normal(1.0, 0.01, n)
    gain = np.where(lig == "A", 0.01, np.where((lig == "B") & ~dev, 0.01, np.where(lig == "B", -0.01, 0.0)))
    r = por_liga(a, a - gain, dates, lig, dev, ~dev)
    assert r["aportan"] == ["A"]                     # B mejora solo en confirmación: no cuenta
    assert r["ligas"]["B"]["confirmacion"]["ic95_inf"] > 0 and not r["ligas"]["B"]["aporta"]


def test_pocas_muestras_no_aporta():
    a = np.ones(60); b = a - 0.05
    r = por_liga(a, b, pd.date_range("2024-01-01", periods=60), ["X"] * 60, np.r_[np.ones(30, bool), np.zeros(30, bool)],
                 np.r_[np.zeros(30, bool), np.ones(30, bool)])
    assert r["aportan"] == []
