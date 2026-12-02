# Favoritos claros: escala logit en el modelo propio de las 5 grandes (issue #101)

## Diagnóstico (descriptivo, antes del protocolo)

Se repartió la brecha del modelo + tiros frente a las casas (confirmación 2024/25+, n = 4.100, brecha media 0,0158)
por grupos de partidos:
- Por liga, por momento de la temporada y por equipos recién ascendidos está bastante repartida. Con ascendidos
  incluso es menor.
- Se concentra en los **extremos**: favoritos claros y partidos muy igualados, y en las victorias visitantes.
- Con los favoritos el modelo se queda corto:

| Favorito según las casas | n | Modelo | Casas | Gana de verdad | Brecha media |
|---|---|---|---|---|---|
| < 45% | 1.422 | 0,403 | 0,400 | 0,421 | 0,020 |
| 45–60% | 1.590 | 0,516 | 0,519 | 0,520 | 0,008 |
| 60–75% | 825 | 0,651 | 0,667 | 0,693 | 0,020 |
| > 75% | 263 | 0,774 | 0,802 | 0,848 | 0,029 |

Los favoritos de más del 60% son el 27% de los partidos, pero el 37% de la brecha.

**Hipótesis.** La regresión logística recibe las probabilidades de Poisson/Dixon-Coles (`p_H`, `p_D`, `p_A`) en escala
lineal. Cerca de 0 o de 1, una diferencia pequeña en probabilidad es una diferencia grande en logit, así que el modelo
aplana los extremos.

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 02/12/2026)

**Variante (una sola, fijada).** Al modelo + tiros (`NUM_1X2 + sot_diff + sh_diff`) se le añaden `lo_H = log(p_H /
p_D)` y `lo_A = log(p_A / p_D)` (logits de Poisson/Dixon-Coles), sin quitar nada.

**Comparación principal.** Modelo + tiros + logits frente a modelo + tiros, con el walk-forward por temporada de
`kalshi_soccer`.

**Ventanas.** Desarrollo 2021/22–2023/24 (solo para mirar). Confirmación **una sola vez**: 2024/25 en adelante.
El diagnóstico usó la confirmación solo para describir la brecha del modelo actual, no para elegir la variante. La
variante es la corrección estándar para ese síntoma y no se ajusta.

**Criterio.**
- Pasa si, en confirmación, el IC95% de la mejora de log loss (bootstrap pareado por fecha) es > 0 y el ECE no empeora
  más de 0,005. Si pasa, sustituye al modelo + tiros **en la sombra**; el modelo publicado no cambia sin n ≥ 300 en
  sombra y la autorización del dueño.
- **Brecha** con las casas en confirmación, y la tabla de favoritos de arriba con la variante.
- Descriptivo: la misma variante sin tiros (frente al modelo), Brier y acierto.
