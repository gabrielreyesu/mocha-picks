# Modelo propio que aprende de las cuotas históricas (idea 22, issue #93)

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 02/12/2026)

**Objetivo.** Reducir la **brecha del modelo propio** con las casas en las 5 grandes ligas sin usar el mercado al
predecir. Ajustar piezas del modelo no movió la brecha (Elo por liga, localía, empates); los datos nuevos sí (tiros:
−30%).

**Idea.** Hoy `Soccer1X2` aprende de resultados (local, empate o visitante), que tienen mucho azar. Las probabilidades
de cierre de las casas son una estimación mucho menos ruidosa de lo que «debería» pasar. Se entrena el **mismo modelo
con las mismas variables propias**, pero con un objetivo «blando»:
- Cada partido de entrenamiento entra tres veces (local, empate, visitante), con un peso igual a la probabilidad de las
  casas sin margen (cuotas del CSV de football-data, cierre si existe).
- Los partidos de entrenamiento sin cuotas entran con su resultado real (peso 1).
- **Al predecir no se usa ninguna cuota:** solo Elo, Poisson y liga, como hoy.
- No hay fuga: en el walk-forward, las cuotas usadas para entrenar son de temporadas anteriores a la evaluada.

**Variantes (fijadas).**
- **D (principal, decide):** objetivo = probabilidades de las casas (λ = 1), variables actuales (`NUM_1X2` + liga).
- **D½ (descriptiva):** objetivo = mitad casas y mitad resultado real (λ = 0,5).
- **D+tiros (descriptiva):** D con las variables de tiros de `TIROS5_RESEARCH.md`, frente al modelo con tiros
  entrenado con resultados, para ver si las dos mejoras se suman.

**Ventanas.** El walk-forward por temporada de `kalshi_soccer`. Desarrollo 2021/22–2023/24 (solo para mirar).
Confirmación **una sola vez**: 2024/25 en adelante.

**Criterio (D frente al modelo actual).**
- Pasa si el IC95% de la mejora de log loss (bootstrap pareado por fecha) es > 0 y el ECE no empeora más de 0,005.
  Si pasa, entra **solo en sombra**.
- Se informa siempre:
  - la brecha con las casas antes y después;
  - Brier y acierto.

## Resultados

Una sola ejecución (02/12/2026), `python -m kalshi_soccer.aprender_mercado`. El 100% de los partidos de entrenamiento
tiene cuotas.

**Confirmación 2024/25+ (n = 4.100):**

| Modelo | Log loss | ECE | Acierto |
|---|---|---|---|
| Casas (referencia) | 0,9671 | — | — |
| Actual (aprende de resultados) | 0,9899 | 0,012 | 52,4% |
| **D** (aprende de las casas) | 0,9899 | 0,016 | 52,3% |
| D½ (mitad y mitad) | 0,9898 | 0,014 | 52,4% |
| Con tiros (aprende de resultados) | 0,9830 | 0,014 | 53,4% |
| D + tiros | 0,9833 | 0,020 | 53,5% |

| Comparación | Mejora log loss | IC95% |
|---|---|---|
| **D frente al actual** | −0,0001 | [−0,0013; +0,0011] ❌ |
| D½ frente al actual | +0,0001 | [−0,0005; +0,0007] |
| D + tiros frente a tiros | −0,0003 | [−0,0017; +0,0010] |

En desarrollo, lo mismo: D −0,0001 [−0,0010; +0,0008].

**Conclusión (resultado negativo, pero útil).** Aprender de las cuotas en lugar de los resultados **no cambia nada**:
con las mismas variables, el modelo llega al mismo sitio. Por tanto, lo que limita a nuestro modelo **no es el
objetivo de entrenamiento, sino la información que tiene**. Con Elo, goles y liga ya exprime todo lo que esos datos
dicen. La brecha con las casas (0,023) es información que ellas tienen y nosotros no. Solo la cierran **datos nuevos**,
como pasó con los tiros (−30%). **No entra en sombra.**

**Siguiente paso:** buscar más información de partido que no usemos todavía. Se anota como idea 23.
