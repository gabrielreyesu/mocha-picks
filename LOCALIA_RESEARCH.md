# Ventaja de local reciente por liga (idea 4, issue #84)

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 28/11/2026)

**Pregunta.** La ventaja de jugar en casa cambió en los últimos años: desapareció casi del todo en la temporada sin
público (2020/21) y no volvió del todo igual. El modelo de las 5 grandes ligas (`kalshi_soccer`) ya usa la media de
goles de local y de visitante de los últimos 300 partidos de cada liga, pero:
- la ventaja de local del Elo es fija (65 puntos);
- la regresión logística aprende una sola ventaja de local con todas las temporadas juntas desde 2015.

¿Mejora el 1X2 una medida explícita de la ventaja de local *reciente* de cada liga?

**Variable (fijada).** `hadv_lg` = en los últimos 300 partidos de la misma liga, (% de victorias locales − % de
victorias visitantes), calculada solo con partidos de días anteriores. Hasta reunir 300 partidos se usan los que haya
(mínimo 50; si no, el valor es 0). Se añade también su producto con `elo_diff` (`hadv_x_elo`), para que la ventaja
pueda pesar distinto según la diferencia de nivel. Las dos variables van juntas, en una sola variante, sin elegir.

**Modelo.** `Soccer1X2` con `NUM_1X2 + [hadv_lg, hadv_x_elo]` frente a `Soccer1X2` con `NUM_1X2`, con el walk-forward
por temporada de `kalshi_soccer`. Datos de football-data.co.uk desde 2015/16, los mismos que en `TIROS5_RESEARCH.md`.

**Ventanas.** Desarrollo 2021/22–2023/24 (solo para mirar). Confirmación **una sola vez**: 2024/25 en adelante.

**Criterio.**
- Pasa frente al modelo si el IC95% de la mejora de log loss (bootstrap pareado por fecha) es > 0 y el ECE no
  empeora más de 0,005. Si pasa, entra **solo en sombra**.
- Frente a las casas (cuotas del CSV sin margen, recalibradas con temporadas anteriores) se informa siempre: casas +
  variante frente a casas.
- También se informa la brecha con las casas.
- Descriptivo: la evolución de `hadv_lg` por temporada y liga.

Si no pasa, se documenta como resultado negativo en `FACTORES.md`.

## Resultados

(pendiente — una sola ejecución de `python -m kalshi_soccer.localia`)
