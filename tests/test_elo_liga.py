import pandas as pd

from kalshi_soccer.elo_liga import choose


def _r(ll_good):
    # dos ligas; en desarrollo la liga X prefiere la config buena y la Y la otra; la confirmación no cuenta
    rows = []
    for lg, season, p in (("X", "2122", ll_good), ("Y", "2122", 1 - ll_good), ("X", "2425", 1 - ll_good)):
        rows.append({"competition": lg, "season": season, "y": 2, "p_A": (1 - p) / 2, "p_D": (1 - p) / 2, "p_H": p})
    return pd.DataFrame(rows)


def test_choose_uses_only_development_seasons():
    pick = choose({(20, 65): _r(0.4), (30, 80): _r(0.6)})
    assert pick == {"X": (30, 80), "Y": (20, 65)}
