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

(pendiente — una sola ejecución de `python -m kalshi_soccer.aprender_mercado`)
