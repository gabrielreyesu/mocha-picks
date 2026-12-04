# Hándicap y total en NBA/NFL: de la línea de las casas a la probabilidad (issue #133)

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 04/12/2026)

**Motivo.**
- Los picks «Hándicap», «Total de puntos» y sus versiones seguras dan la probabilidad de una línea de Kalshi a partir
  de la línea de las casas, con una normal de σ fijo: NBA 13,4 / 17,9; NFL 12,7 / 13,0 (`cli.BOOK_SIGMA`,
  `_BookPricer`).
- En los primeros 20 días de registro, el hándicap dijo 54,9% y acertó 48,0% (227 jugadas). Son pocas y
  no prueban nada, pero la normal tiene un problema conocido: en la NFL los resultados se amontonan en 3 y 7 puntos.

**Datos.**
- Partidos terminados de ESPN con la línea de consenso de las casas: `load_league(..., with_odds=True)`, columnas
  `line_spread` y `line_total`.
- NBA 2016–2027 (14.246 partidos); NFL 2016–2026 (2.927 partidos).

**Qué se predice.** Para cada partido, líneas alternativas como las de Kalshi (medios puntos) alrededor de la de las
casas:
- **Hándicap.** s = ⌊−línea + d⌋ + 0,5 con d ∈ {−6, −4, −2, 0, 2, 4, 6}; resultado: diferencia local − visitante > s.
- **Total.** s = ⌊total + d⌋ + 0,5 con los mismos d; resultado: puntos totales > s.

**Variantes (fijadas).**
- **A (actual):** normal centrada en la línea de las casas, con el σ actual.
- **B (empírica):** distribución real del error «resultado − línea» de las temporadas ANTERIORES a la evaluada
  (walk-forward por temporada). P(resultado > s) = frecuencia de (error > s − línea) en esas temporadas. Respeta los
  números clave sin suponer ninguna forma.

**Ventanas.**
- **Desarrollo:** temporadas 2018–2021 (solo para mirar).
- **Confirmación (una sola vez):** 2022 en adelante, incluida la temporada en curso.

**Criterio, por deporte y mercado (NBA hándicap, NBA total, NFL hándicap, NFL total).** B sustituye a A si, en
confirmación:
1. la mejora de log loss (media de las 7 líneas) tiene IC95% > 0 (bootstrap pareado por fecha);
2. su ECE (10 tramos) no es mayor que el de A.

**Se informa también:**
- calibración en la línea más cercana al 50% (la que usa el pick «Hándicap»);
- calibración en las líneas seguras (≥ 75%).

**Si pasa:** la página usará B para esos mercados, con la distribución de error de las temporadas anteriores,
reajustada cada temporada. **Si no pasa:** sigue A y se documenta el resultado negativo, aquí y en `FACTORES.md`.

**Limitación.** La línea histórica es el consenso de ESPN (cierre). En la página se usa la línea del momento, antes
del partido.
