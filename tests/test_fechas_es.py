"""Las fechas visibles salen en español."""
import pandas as pd

from kalshi_nba.pagina import _fecha
from kalshi_nba.resumen import fecha


def test_fechas_en_espanol():
    t = pd.Timestamp("2026-12-04T00:19:58-06:00")
    assert _fecha(t) == "4 dic 2026, 00:19"
    assert fecha(t) == "vie 4 dic 00:19"
    assert fecha(pd.Timestamp("2026-01-11 19:30"), dia=False) == "11 ene 19:30"
