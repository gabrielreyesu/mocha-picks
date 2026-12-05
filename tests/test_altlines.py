import numpy as np

from kalshi_nba.altlines import p_empirica, p_normal


def test_normal_centrada():
    assert abs(p_normal(5.0, 5.0, 12.0) - 0.5) < 1e-9
    assert p_normal(5.0, 2.5, 12.0) > 0.5 > p_normal(5.0, 7.5, 12.0)


def test_empirica_respeta_numeros_clave():
    err = np.sort(np.array([-3] * 30 + [3] * 30 + [0] * 40, float))     # errores amontonados en ±3
    assert abs(p_empirica(err, 0.0, 2.5) - 0.30) < 1e-9                   # solo los +3 superan 2,5
    assert abs(p_empirica(err, 0.0, 3.5) - 0.0) < 1e-9                    # nadie supera 3,5
    assert abs(p_empirica(err, 0.0, -0.5) - 0.70) < 1e-9
