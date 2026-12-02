import numpy as np
import pandas as pd

from kalshi_soccer.extremos import add_logits


def test_logits_row_wise_and_finite():
    f = pd.DataFrame({"p_H": [0.8, 0.3, 0.0], "p_D": [0.15, 0.3, 0.2], "p_A": [0.05, 0.4, 0.8]})
    out = add_logits(f)
    assert np.isfinite(out.to_numpy()).all()
    assert out.loc[0, "lo_H"] > 0 > out.loc[0, "lo_A"]
    g = f.copy(); g.loc[1, "p_H"] = 0.9                       # otra fila no cambia la primera
    assert add_logits(g).loc[0, "lo_H"] == out.loc[0, "lo_H"]
