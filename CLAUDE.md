# Mocha Picks — instrucciones del proyecto

## Meta
Una **página de predicciones fiable** (https://gabrielreyesu.github.io/mocha-picks/) que el dueño pueda usar con sus
amigos, para NFL, NBA y fútbol (clubes y selecciones). Se juzga por la **probabilidad real de acertar**, no por pagos.

**A futuro puede convertirse en una página de picks pública.** Por eso el estándar es el máximo: la mejor calidad de
datos, predicciones, análisis y probabilidades posible, teniendo en cuenta hasta el detalle más pequeño (localía,
clima, racha, enfrentamientos directos, hora del partido, contexto, alineaciones, lesiones, suspensiones, descanso,
viajes, árbitros, motivación…). Seguir mejorando sin techo: cada factor se mide, y si aporta, se incorpora.
El registro de factores y su estado está en `FACTORES.md`; mantenerlo al día en cada PR de investigación.

**Decisión del dueño (17/11/2026):** la página es **privada** (uso propio y con amigos). Solo se consideraría hacerla
pública cuando el **modelo propio sea fiable por sí mismo**, sin depender del mercado. Por eso, además del pick
combinado, hay que medir siempre la **brecha modelo solo frente a mercado** (log loss del modelo frente a Kalshi y las
casas, por deporte) y trabajar para cerrarla. Ese es el indicador que decidirá si algún día se publica (Progreso → «Meta», `final_shadow_scoreboard.json` → `brecha`).

## Principio central: juntar TODA la información útil
El pick final debe salir de combinar todas las fuentes disponibles, no de una sola:
- **Mercados**: precio de Kalshi (lo más cerca posible del inicio), consenso de casas sin margen, Polymarket.
- **Modelos propios**: Elo/Poisson/regresiones por deporte.
- **Contexto de jugadores**: lesiones, alineaciones/onces oficiales, quarterback titular, descansos.
- **Contexto de competición**: clasificación, qué se juega cada equipo, sede, calendario.
- Cualquier fuente nueva se **prueba** y, si aporta, se suma al combinador (`kalshi_nba/final_pick.py`).

## Hacia dónde quiere ir el dueño (mensajes del 04/12/2026; usarlos como referencia en cada decisión)
Vale para **todos los deportes, todas las ligas y todas las copas**: NBA, NFL, fútbol de clubes y selecciones, y
cualquier deporte que se agregue en el futuro. Un deporte nuevo se construye desde el inicio con estos tres puntos.

1. **Más información de cada deporte, liga y copa.** Hay mucha información pública e histórica que aún no usamos.
   Hay que buscarla y aprovecharla. Lo que sea útil para entender un partido se muestra en **Análisis** o
   **Previa**, donde quede mejor, **aunque no entre en el modelo**.
2. **Estar muy seguro antes de decir «no aporta».** En cada deporte influyen muchísimas variables. Un factor solo se
   marca ❌ si la prueba tenía potencia para verlo:
   - suficientes partidos;
   - un IC95% estrecho alrededor de 0: el extremo superior de la mejora de log loss por debajo de +0,002 (un efecto
     menor que ese no movería el pick);
   - revisado también por liga o competición, no solo en conjunto.

   Si no, el resultado es **«no concluyente»**: se dice así y se vuelve a probar con más datos o de otra forma.
3. **Contrastar muchas casas**, no solo el consenso de ESPN: bet365, DraftKings, FanDuel, BetMGM, Betway, Stake,
   Novig, Fliff, PrizePicks, Underdog, etc. Siempre por vías legítimas (APIs oficiales como The Odds API, nunca
   endpoints internos de las casas). El objetivo es:
   - ver dónde coinciden y dónde no;
   - mostrar ese contraste en la página;
   - medir si alguna casa o la combinación mejora el pick.

## Equipo
Este repositorio lo trabajan Claude y ChatGPT (Codex) en equipo; la coordinación (issues, etiquetas, revisión cruzada) está en `AGENTS.md`.

## Reglas de trabajo
- Sin fugas de datos futuros: todo dato de un partido debe conocerse antes del inicio.
- Validación temporal fuera de muestra; comparar con log loss, Brier, calibración (ECE) y acierto, con IC95% por fecha.
- Protocolo pre-registrado (escrito antes de ver resultados); reportar también los resultados negativos.
- No cambiar el modelo principal sin pruebas sólidas; lo nuevo va primero en sombra.
- Ramas y Pull Requests; los PRs **no incluyen archivos generados** (`docs/*.html`, `PREDICCIONES.md`): los escriben los bots.
- Nunca ejecutar apuestas. No pedir ni exponer secretos.
- Comunicación con el dueño en español, clara y sin jerga innecesaria.

## Dónde está cada cosa
- `kalshi_nba/` NBA/NFL (motor, página `pagina.py`, progreso `progreso.py`, picks por mercado `picks.py`, pick final `final_pick.py`).
- `kalshi_soccer/` 5 grandes ligas; `kalshi_intl/` copas, selecciones y grupo `ligas` (nuevas ligas y copas nacionales; validación en `kalshi_intl/ligas.py`, `NUEVAS_LIGAS.md`); `kalshi_external/` fuentes externas y pick final en sombra.
- `kalshi_lineup/` investigación: alineaciones, QB, onces, sombras prospectivas, Kalshi histórico, clasificación.
- Pick final: NBA/NFL `kalshi_nba/final_pick.py` (`combine`), fútbol `combine3`; pesos en `kalshi_nba/final_weights.json`
  (reentrenar: `python -m kalshi_nba.final_pick fit ...` y `python -m kalshi_lineup.soccer_kalshi_bench`).
  Goles: `kalshi_nba/picks.py::over25`. Fiabilidad por tramos: `python -m kalshi_nba.fiabilidad`.
- Históricos de Kalshi: `kalshi_lineup/kalshi_history.py` (NBA/NFL) y `kalshi_soccer_history.py` (fútbol); Kalshi
  limita a ~1 petición/s sin clave (usar `prefetch_batch` para mercados recientes).
- Resultados de investigación: `LINEUP_RESEARCH.md`, `KALSHI_BENCHMARK.md`, `STAKES_RESEARCH.md`, `TRAVEL_RESEARCH.md`,
  `WEATHER_RESEARCH.md`, `REFEREES_RESEARCH.md`, `NFL_MARGINS.md`, `NUEVAS_LIGAS.md`, `CORRECCION_90MIN.md`,
  `SUSPENSIONES_RESEARCH.md`, `CASAS_RESEARCH.md`, `EFICIENCIA_RESEARCH.md`, `JUGADORES_RESEARCH.md`, `TIROS_RESEARCH.md`, `VIAJES_FUTBOL_RESEARCH.md`, `ALTITUD_RESEARCH.md`, `SOMBRA_LIGAS_RESEARCH.md`; ideas pendientes en `IDEAS.md`; resumen de todos en `FACTORES.md`.
- Lección aprendida: el mercado (Kalshi + casas) ya incorpora casi todo lo que ven los modelos (racha, descanso, viajes,
  H2H…); los factores nuevos deben probarse **frente al mercado**, no solo frente al modelo propio.
- Datos privados: repositorio `gabrielreyesu/mocha-picks-data` (no publicar datos de terceros aquí).
