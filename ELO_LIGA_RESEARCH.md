# Elo con K y ventaja de local propios de cada liga (idea 5, issue #91)

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 02/12/2026)

**Objetivo.** Reducir la **brecha del modelo propio** con las casas en las 5 grandes ligas (`kalshi_soccer`). Hoy el Elo
usa la misma configuración en todas las ligas: K = 20 (cuánto se mueve el rating tras cada partido) y 65 puntos de
ventaja de local en la actualización. Las ligas difieren en igualdad, en ventaja de local y en cuánto cambian los
equipos, así que una configuración por liga podría medir mejor el nivel de cada equipo.

**Rejilla (fijada).** K ∈ {10, 15, 20, 25, 30, 40} × ventaja de local ∈ {30, 50, 65, 80, 100}: 30 configuraciones.
El resto de `EngineConfig` no cambia. Los ratings de cada liga son independientes (los equipos se identifican por liga),
así que una configuración por liga equivale a correr el motor con esa configuración solo en esa liga.

**Elección (solo desarrollo).** Para cada configuración se corre el motor completo y el walk-forward de `Soccer1X2`
(el modelo de producción). Para cada liga se elige la configuración con **menor log loss en las temporadas de desarrollo
2021/22–2023/24** de esa liga. La configuración actual (20, 65) es una de las candidatas: si gana, esa liga no cambia.

**Confirmación (una sola vez, 2024/25 en adelante).** Se combinan las variables de cada liga con su configuración
elegida, se entrena el mismo walk-forward y se compara con el modelo actual en los mismos partidos.

**Criterio.**
- Pasa si el IC95% de la mejora de log loss (bootstrap pareado por fecha) es > 0 y el ECE no empeora más de 0,005.
  Si pasa, entra **solo en sombra**.
- Se informa siempre:
  - la **brecha** con las casas (cuotas del CSV sin margen) antes y después;
  - casas recalibradas + Elo nuevo frente a casas recalibradas (descriptivo);
  - Brier y acierto.
- Si no pasa, se documenta como resultado negativo.

## Resultados

(pendiente — una sola ejecución de `python -m kalshi_soccer.elo_liga`)
