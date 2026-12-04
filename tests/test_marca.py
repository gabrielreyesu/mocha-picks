from pathlib import Path

from kalshi_nba import marca


def test_apply_replaces_placeholders():
    out = marca.apply("<style>__FONTS__</style><link href=\"__FAVICON__\"><div>__LOGO__</div>")
    assert "__" not in out
    assert "@font-face" in out and "font/woff2;base64," in out
    assert out.count("<svg") == 1 and "MOCHA<b>PICKS</b>" in out
    assert "data:image/svg+xml," in out


def test_templates_use_brand():
    root = Path(marca.__file__).parent
    for f in ("pagina_template.html", "legal.html"):
        s = (root / f).read_text(encoding="utf-8")
        assert "__LOGO__" in s and "__FONTS__" in s and "__FAVICON__" in s and "☕" not in s
    assert (root / "fonts" / "OFL-Barlow.txt").exists()
