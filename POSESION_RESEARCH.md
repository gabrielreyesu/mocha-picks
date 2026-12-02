# Posesión y pases que acaban en tiro en el modelo propio (idea 24, parte ESPN; issue #97)

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 02/12/2026)

**Contexto.**
- Las estadísticas de football-data (córners, faltas, tarjetas y goles al descanso) repiten lo que ya dicen los tiros
  (`ESTADISTICAS_RESEARCH.md`).
- La **posesión** mide algo distinto: el estilo y el control del partido.
- Los **pases que acaban en tiro** (*shotAssists*) miden la calidad de la creación.
- ESPN publica las dos cosas en sus resúmenes mensuales de cada liga.
- El xG (Understat) queda para cuando esa web vuelva; hoy muestra un aviso de mantenimiento.

**Datos.**
- Resúmenes mensuales de ESPN (`scoreboard`) de Premier, LaLiga, Serie A, Bundesliga y Ligue 1 desde 2016/17, con caché
  en `data/espn_stats/`.
- **Unión con football-data:**
  - Los nombres de equipo se emparejan por votación: misma liga, fecha y marcador, y partido único ese día. Hacen falta
    al menos 3 coincidencias.
  - El partido se une por liga, fecha (hora de París) y equipos.
- Si los dos equipos marcan menos de 90% de posesión sumada, el partido no tiene dato (ESPN pone 0 cuando falta).

**Variables (fijadas, una sola variante).** Misma receta que los tiros:
- promedio exponencial con media vida de 8 partidos;
- solo días anteriores;
- 50% hacia la media de la liga al cambiar de temporada;
- valor inicial: la media de la liga.

Cada variable es (a favor − en contra del local) − (a favor − en contra del visitante):
1. `poss_diff`: posesión (%).
2. `sa_diff`: pases que acaban en tiro.

Un partido sin dato no actualiza.

**Comparación principal.** `Soccer1X2` con `NUM_1X2 + tiros + las 2` frente a `Soccer1X2` con `NUM_1X2 + tiros` (los
tiros ya están en sombra), con el walk-forward por temporada de `kalshi_soccer`.

**Ventanas.** Desarrollo 2021/22–2023/24 (solo para mirar). Confirmación **una sola vez**: 2024/25 en adelante.

**Cobertura mínima.** Si menos del 80% de los partidos de confirmación tiene dato de ESPN unido, no se evalúa y se
informa como «sin datos suficientes».

**Criterio.**
- Pasa si, en confirmación, el IC95% de la mejora de log loss (bootstrap pareado por fecha) es > 0 y el ECE no empeora
  más de 0,005. Si pasa, entra **solo en sombra**. Para llegar a producción hacen falta n ≥ 300 en sombra y la
  autorización del dueño.
- **Brecha** con las casas en confirmación: casas, modelo, modelo + tiros y modelo + tiros + las 2.
- Descriptivo:
  - modelo + las 2 sin tiros frente al modelo;
  - casas recalibradas + tiros + las 2 frente a casas recalibradas + tiros;
  - Brier, acierto y cobertura por temporada.

Si no pasa, se documenta como resultado negativo en `FACTORES.md`.
