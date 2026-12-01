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

Una sola ejecución (28/11/2026), `python -m kalshi_soccer.localia`.

**Cómo cambió la ventaja de local** (`hadv_lg` medio por temporada, % victorias locales − % visitantes, 5 grandes):

| 15/16 | 16/17 | 17/18 | 18/19 | 19/20 | **20/21** | 21/22 | 22/23 | 23/24 | 24/25 | 25/26 | 26/27 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0,105 | 0,196 | 0,161 | 0,148 | 0,153 | **0,071** | 0,099 | 0,124 | 0,163 | 0,107 | 0,109 | 0,126 |

La temporada sin público (2020/21) redujo la ventaja de local a la mitad, y después volvió de forma irregular.

| Ventana | n | Mejora log loss | IC95% | ECE base → localía |
|---|---|---|---|---|
| Desarrollo 2021/22–2023/24 | 5.404 | −0,00045 | [−0,00133; +0,00045] | 0,0165 → 0,0190 |
| **Confirmación 2024/25+** | 4.052 | **−0,00049** | [−0,00121; +0,00026] | 0,0110 → 0,0129 ❌ |
| Frente a las casas (recalibradas + localía) | 4.052 | +0,00021 | [−0,00038; +0,00077] | ❌ |

Brecha en confirmación: casas 0,9665 · modelo 0,9887 · modelo con localía 0,9892 (no la reduce).

**Conclusión (resultado negativo).** Aunque la ventaja de local sí cambió con los años, el modelo ya la sigue bien a
través de la media de goles de local y visitante de los últimos 300 partidos de cada liga. Añadir una medida explícita
no aporta, ni al modelo ni a las casas. **No entra en sombra.**
