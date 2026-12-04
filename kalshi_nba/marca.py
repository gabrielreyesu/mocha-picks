"""Marca de Mocha Picks: logo, icono de la pestaña y tipografía (compartidos por la página, Progreso y el aviso legal).

El símbolo es un indicador circular de probabilidad (arco verde de 3/4) con un grano de café dentro cuya línea central
es una gráfica que sube. Tipografía: Barlow Condensed (licencia SIL OFL 1.1, `fonts/OFL-Barlow.txt`), incrustada en
base64 para que la página siga siendo un solo archivo sin dependencias.
"""
from __future__ import annotations

import base64
from pathlib import Path
from urllib.parse import quote

ACCENT = "#2ee67f"
FONTS = Path(__file__).with_name("fonts")


def mark_svg(size: int = 34, bg: bool = False) -> str:
    """Símbolo en SVG (64×64). Con bg=True lleva fondo oscuro redondeado (icono de la pestaña / pantalla de inicio)."""
    back = '<rect width="64" height="64" rx="14" fill="#06100b"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="{size}" height="{size}" role="img" aria-label="Mocha Picks">'
            f'{back}<circle cx="32" cy="32" r="25" fill="none" stroke="#1f3a2b" stroke-width="6" stroke-linecap="round" '
            'stroke-dasharray="117.8 157.1" transform="rotate(135 32 32)"/>'
            f'<circle cx="32" cy="32" r="25" fill="none" stroke="{ACCENT}" stroke-width="6" stroke-linecap="round" '
            'stroke-dasharray="86 157.1" transform="rotate(135 32 32)"/>'
            '<ellipse cx="32" cy="32" rx="10.5" ry="14.5" transform="rotate(35 32 32)" fill="#c8925f"/>'
            f'<path d="M24.5 38.5 29.5 33.5 33 36 39.5 26" fill="none" stroke="#06100b" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
            '</svg>')


def logo_html() -> str:
    return f'<span class="logo">{mark_svg(34)}</span><span class="wm">MOCHA<b>PICKS</b></span>'


def favicon() -> str:
    return "data:image/svg+xml," + quote(mark_svg(64, bg=True))


def fonts_css() -> str:
    out = []
    for f, w, st in (("barlow-condensed-latin-700-normal.woff2", 700, "normal"), ("barlow-condensed-latin-800-italic.woff2", 800, "italic")):
        b = base64.b64encode((FONTS / f).read_bytes()).decode()
        out.append(f'@font-face{{font-family:"Barlow Condensed";font-style:{st};font-weight:{w};font-display:swap;'
                   f'src:url(data:font/woff2;base64,{b}) format("woff2")}}')
    return "\n".join(out)


def apply(html: str) -> str:
    """Sustituye __FONTS__, __LOGO__ y __FAVICON__ en una plantilla."""
    return html.replace("__FONTS__", fonts_css()).replace("__LOGO__", logo_html()).replace("__FAVICON__", favicon())
