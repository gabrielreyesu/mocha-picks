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

## Resultados

Una sola ejecución (02/12/2026), `python -m kalshi_soccer.extremos`.

| Comparación | Ventana | n | Mejora log loss | IC95% por fecha |
|---|---|---|---|---|
| Modelo + tiros + logits frente a modelo + tiros | Desarrollo | 5.404 | −0,0002 | [−0,0005; +0,0001] |
| **Modelo + tiros + logits frente a modelo + tiros** | **Confirmación** | 4.100 | **−0,0001** | [−0,0003; +0,0001] ❌ |
| (descriptivo) modelo + logits, sin tiros, frente al modelo | Confirmación | 4.100 | −0,0001 | [−0,0003; +0,0001] |

**Brecha:** 0,0158 → 0,0159, sin cambio. ECE 0,014 en los dos; acierto 53,4% en los dos.

**Favoritos de más del 75%, con la variante:** modelo 0,775 (antes 0,774), casas 0,802, real 0,848. No cambia nada.

**Conclusión (resultado negativo).** La hipótesis era falsa: el modelo no se queda corto con los favoritos por la escala
de las variables. Su problema es que **no ve a esos equipos tan fuertes** como los ven las casas, que a su vez tampoco
los ven tan fuertes como resultaron en 2024–2026. Es otra vez falta de información, no de forma del modelo.
**No cambia la sombra.**

**Lo útil del diagnóstico:**
- la brecha está repartida entre ligas y a lo largo de la temporada;
- no se concentra en los recién ascendidos;
- sí está en los extremos (favoritos claros y partidos igualados) y en las victorias visitantes.

Una pista para el futuro: lo que las casas saben de más tiene que ver con la fuerza real de los grandes equipos, que
mejor reflejan el xG y la calidad de la plantilla.

**Nota posterior (03/12/2026).** La tabla del diagnóstico agrupa los partidos según la probabilidad de las **casas**. Así
se eligen justo los partidos en que las casas ven al favorito más fuerte que el modelo. Por eso el modelo siempre
parecerá «corto» en esos tramos, aunque esté bien calibrado. Para medir la calibración hay que agrupar por la
probabilidad del propio modelo. Desde `RECALIBRAR_INTL_RESEARCH.md` los diagnósticos incluyen las dos tablas.
