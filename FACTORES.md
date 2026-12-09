# Registro de factores — Mocha Picks

Cada factor se prueba con el mismo protocolo: datos conocidos antes del inicio, validación fuera de muestra, criterio
fijado antes de ver resultados. **Aporta** = mejora con IC95% > 0. Dos niveles: frente al **modelo propio** (útil donde
no hay mercado) y frente al **mercado** (Kalshi/casas: la vara más alta, porque el mercado ya incorpora casi todo).

Estados: ✅ en producción · 🟡 aporta al modelo / en sombra · ⚪ no concluyente · ❌ descartado · ⏳ pendiente.

**❌ solo si** hay suficientes partidos, el extremo superior del IC95% está por debajo de +0,002 y se revisó también
por liga o competición. Si no, ⚪ y se vuelve a probar (`AUDITORIA_DESCARTES.md`, 04/12/2026).

## Mercados y combinación
| Factor | Deporte | Estado | Resultado | Dónde |
|---|---|---|---|---|
| Consenso de casas sin margen | todos | ✅ | Referencia más fiable junto con Kalshi | `final_shadow.py` |
| Precio de Kalshi antes del inicio | NBA/NFL | ✅ | Kalshi T-60 ≈ casas; mejora al acercarse el partido | `KALSHI_BENCHMARK.md` |
| Pick final combinado Kalshi + casas + modelo | NBA/NFL | ✅ | Empata con casas; mejora mucho sin casas | `final_pick.py` |
| Pick final combinado Kalshi + casas + modelo | fútbol | ✅ | +0,0147 [+0,0054; +0,0240] en 1.794 partidos (acierto 55,5% → 57,1%); ligas +0,0168 vs modelo; selecciones +0,0205; copas empata | `KALSHI_BENCHMARK.md` |
| Polymarket | NBA/NFL | ⏳ | Se guarda junto a cada pick final (`poly_H` en final_shadow.csv) para entrenar el combinador cuando haya ~200 partidos | `final_shadow.py` |
| Línea de goles de las casas (más/menos de 2,5) + modelo | fútbol | ✅ | Empata con las casas (+0,0001); mejora al modelo solo +0,0113 [0,0079; 0,0145] en 7.769 partidos; picks de goles en copas y selecciones | `goals_bench.py` |
| Movimiento del precio de Kalshi (T-24 h → T-60 min) | NBA/NFL | ⚪ | NBA −0,0001 [−0,0020; +0,0021]; NFL −0,0012: el precio final ya lo incluye — **Auditoría 04/12: no concluyente** (NBA: extremo superior +0,0021 (≥ +0,002); NFL sin IC) | `KALSHI_BENCHMARK.md` |

## Jugadores
| Factor | Deporte | Estado | Resultado | Dónde |
|---|---|---|---|---|
| Jugadores disponibles (lesiones) | NBA | 🟡 | Backtest −0,0098 log loss; sombra en curso; no supera a Kalshi ni aporta en el combinador (peso −0,15) | `LINEUP_RESEARCH.md` |
| Quarterback titular | NFL | 🟡 | Backtest −0,0133; sombra en curso; ≈ Kalshi. En el combinador sube el peso del modelo a 0,44 y mejora el pick +0,0014 [−0,0035; +0,0062] (no significativo, 246 partidos): activar si la sombra lo confirma | `LINEUP_RESEARCH.md` |
| Once titular (continuidad) | copas | 🟡 | Backtest −0,0030 (débil); sombra en curso | `LINEUP_RESEARCH.md` |
| Once titular | selecciones | ⚪ | Sin efecto — **Auditoría 04/12: no concluyente** (sin IC publicado) | `LINEUP_RESEARCH.md` |
| Once titular (continuidad) | 5 grandes ligas | ⚪ | Modelo +0,0011 [−0,0004; +0,0026], ECE empeora; frente a casas −0,0001 (nada) — **Auditoría 04/12: no concluyente** (extremo superior +0,0026) | `XI_LIGAS_RESEARCH.md` |
| Empate ajustado por liga | ligas | ❌ | Confirmación −0,00001 [−0,00045; +0,00044]; el modelo ya acierta el % de empates | `EMPATES_RESEARCH.md` |
| Suspensiones (tarjetas) | fútbol | ⏳ | — | — |
| Valor individual de jugador (no solo presencia) | fútbol | ⏳ | — | — |
| Descanso / back-to-back | NBA | ✅ | En el modelo base | `engine.py` |
| Viajes, husos horarios y reloj del visitante | NBA/NFL | ⚪ | NBA −0,0002 (vs mercado −0,0004); NFL −0,0005: el descanso ya está en el modelo y el mercado lo incorpora — **Auditoría 04/12: no concluyente** (NBA ❌ se mantiene ([−0,0010; +0,0006]); NFL ⚪: [−0,0046; +0,0037], muestra pequeña) | `TRAVEL_RESEARCH.md` |

## Contexto del partido
| Factor | Deporte | Estado | Resultado | Dónde |
|---|---|---|---|---|
| Localía | todos | ✅ | En los modelos base | motores |
| Sede real (ESPN no marca el campo neutral; se deduce del país de la sede) | selecciones | 🟡 | +0,0050 [+0,0001; +0,0097]; brecha −7,5%. Pendiente de autorización para producción | `SEDE_RESEARCH.md` |
| Sede real | copas europeas | ⚪ | +0,0017 [−0,0020; +0,0052]: solo cambia el 4% de partidos; repetir con más finales | `SEDE_RESEARCH.md` |
| Qué se juega cada equipo (clasificación) | ligas | ⚪ | +0,0003, no significativo; aviso informativo | `STAKES_RESEARCH.md` |
| Qué se juega cada equipo | Nations League | ❌ | Sin efecto | `STAKES_RESEARCH.md` |
| Racha / forma reciente | todos | ✅/❌ | En el modelo base; variantes extra solo ayudan en NCAA y selecciones | `reports/variables_extra*.txt` |
| Bloque del modelo de fútbol (Elo, goles, descanso, carga 21 días, H2H, casa/fuera, puntos últimos 5) **frente a las casas 1X2** | fútbol | ❌ | −0,0012 [−0,0023; −0,0001] en 5.200 partidos: empeora; el mercado ya lo incorpora | `market_residual_soccer.py` |
| Todo el bloque del modelo (Elo, descanso, back-to-back, forma, racha, H2H, casa/fuera, carga) **frente al mercado** | NBA/NFL | ⚪ | NBA −0,0006 [−0,0017; +0,0006] (2.816); NFL −0,0007 [−0,0059; +0,0046] (704): el mercado ya lo incorpora todo — **Auditoría 04/12: no concluyente** (NBA ❌ se mantiene; NFL ⚪: extremo superior +0,0046) | `market_residual.py` |
| Enfrentamientos directos | todos | ✅/❌ | Solo aporta en selecciones (activo) | `kalshi_intl/model.py` |
| Clima (viento, lluvia, frío) | NFL | ⚪ | Totales +1,47 [−0,13; +3,14] puntos² frente a solo corregir el sesgo (no significativo); con viento fuerte la línea ya se ajusta; ganador empeora. Probar frente a la línea de apertura | `WEATHER_RESEARCH.md` |
| Hora del partido / zona horaria (reloj biológico del visitante) | NBA/NFL | ⚪ | Incluido en la prueba de viajes (variante B) — **Auditoría 04/12: no concluyente** (NFL ⚪ (igual que viajes)) | `TRAVEL_RESEARCH.md` |
| Árbitros (tendencia del trío) | NBA | ⚪ | Totales +0,50 [−0,30; +1,31] puntos² (misma dirección en desarrollo); ganador sin efecto. Repetir con más temporadas | `REFEREES_RESEARCH.md` |
| Árbitros (tendencia del trío) | NFL | ⚪ | Totales: desarrollo −0,22, confirmación +0,58 (signo inestable); ganador sin efecto | `REFEREES_RESEARCH.md` |
| Árbitro principal | fútbol | ❌ | Goles +0,0002 [−0,0001; +0,0005], local +0,0001 (3.396 partidos): el mercado ya lo incorpora | `REFEREES_RESEARCH.md` |
| Prórrogas en entrenamiento (90 min) | selecciones | ❌ | Empeora | PR #3 |
| Distribución real de márgenes (números clave 3/7) para hándicaps | NFL | ❌ | +0,0001 [−0,0010; +0,0012] frente a la normal: se mantiene la normal | `NFL_MARGINS.md` |
| Promedios de tiros, tiros a puerta, córners y tarjetas (últimos 10, ESPN) | fútbol | ⏳ | Solo informativos en la página (ventana del partido y «Estadísticas»); falta probarlos frente a las casas antes de usarlos en picks | `kalshi_nba/estadisticas.py` |
| Nuevas ligas (segundas divisiones, Portugal, P. Bajos, Bélgica, Turquía, Escocia, Liga MX, Brasil, Argentina, Arabia, MLS) | fútbol | ✅ | Pasan la validación pre-registrada frente a la referencia de cada liga (modelo v2) | `NUEVAS_LIGAS.md` |
| Copas nacionales con categoría del equipo + divisiones inferiores (v2) | fútbol | ✅ | Todas juntas +0,081 [+0,063; +0,099], ECE 0,014 (2.993 partidos) | `NUEVAS_LIGAS.md` |
| Libertadores y Sudamericana con el modelo recalibrado | fútbol | ✅ | Recalibración sin fugas: ECE 0,016 / 0,025, mejora +0,060 / +0,067 frente a la referencia | `NUEVAS_LIGAS.md` |
| Cuotas de The Odds API para copas y ligas nuevas | fútbol | ⏳ | Conectado; se activa con el secreto ODDS_API_KEY | `kalshi_intl/odds_api.py` |
| Muchas casas, una por una (DraftKings, FanDuel, BetMGM, Betway, Novig, Fliff…; The Odds API) | todos | ⏳ | Se registran desde el 04/12/2026 y se muestran en Análisis; prueba pre-registrada con ≥ 300 partidos | `CASAS_RESEARCH.md` |
| Eliminatorias con prórroga = empate a 90' (copas europeas y selecciones) | fútbol | ✅ | Revisado: 2% de partidos afectados; el modelo sigue pasando (ECE 0,028/0,030); etiquetas corregidas en aciertos y evaluación | `CORRECCION_90MIN.md` |
| Suspensiones (rojas y 5.ª amarilla) frente a las casas | fútbol | ❌ | -0.0000 [-0.0003; +0.0003] en 5,477 partidos: el mercado ya las incorpora | `SUSPENSIONES_RESEARCH.md` |
| Ponderar casas (por casa) frente a la mediana | NBA/NFL | ⚪ | NBA -0.0011, NFL -0.0010 (IC con 0). Lo que importa es el momento: la cuota de cierre gana a la de apertura — **Auditoría 04/12: no concluyente** (NBA ❌ se mantiene; NFL ⚪: [−0,0047; +0,0024]) | `CASAS_RESEARCH.md` |
| Precios tomados justo antes del partido (flujo prepartido) | todos | ⏳ | Activado: foto cada 30 min en las 2,5 h previas; se medirá frente a la foto diaria | `.github/workflows/prepartido.yml` |
| Eficiencia ofensiva/defensiva y ritmo (box score) en el modelo | NBA | ❌ | Confirmación +0.0005 [-0.0001; +0.0012]: el Elo y la forma ya lo recogen | `EFICIENCIA_RESEARCH.md` |
| EPA por jugada y tasa de éxito (nflverse) en el modelo | NFL | ⚪ | Confirmación +0,0011 [−0,0026; +0,0052] (737 partidos); frente al mercado −0,0010; repetir al cerrar 2026 | `NFL_EPA_RESEARCH.md` |
| Tiros y tiros a puerta (promedio exponencial) en el modelo | fútbol | 🟡 sombra | Confirmación +0.0050 [+0.0037; +0.0062] en 17,254 partidos; brecha con las casas −18%; frente al mercado no aporta. Sombra prospectiva (399 partidos): +0,0069 [−0,0019; +0,0134], brecha −20%, aún sin IC95% > 0; siguiente evaluación con 800 | `TIROS_RESEARCH.md` |
| Viaje y husos horarios (distancia país del equipo → sede) en copas europeas | fútbol | 🟡 sombra | Confirmación +0,0024 [+0,0006; +0,0041] (1.314), brecha −8,5 %; desarrollo −0,0004; frente al mercado empeora; sombra diaria desde el 09/12 (`kalshi_intl/sombra_sede.py`) | `VIAJES_FUTBOL_RESEARCH.md` |
| Viaje y husos horarios en selecciones | fútbol | ⚪ | Confirmación −0,0016 [−0,0065; +0,0037]; CONMEBOL muy positivo con 60 partidos (la altitud explica gran parte: ver abajo) | `VIAJES_FUTBOL_RESEARCH.md` |
| Altitud de la sede (subida del visitante respecto a su ciudad) en Libertadores y Sudamericana | fútbol | 🟡 sombra | Confirmación **+0,0181 [+0,0104; +0,0262]** (696), desarrollo +0,0116; las dos copas cumplen el desglose; ECE 0,065 → 0,050; brecha con las casas −31 %; frente al mercado −0,0016 [−0,0037; +0,0006] | `ALTITUD_RESEARCH.md` |
| Altitud de la sede en selecciones CONMEBOL (eliminatorias + Copa América) | fútbol | ⚪ | Confirmación +0,071 [+0,018; +0,134] y desarrollo +0,034, pero solo 74 partidos en confirmación (la regla pide ≥ 100) | `ALTITUD_RESEARCH.md` |
| Altitud de la sede en Liga MX | fútbol | ⚪ | Confirmación +0,0029 [−0,0027; +0,0084] (842); muchos equipos ya viven en altura | `ALTITUD_RESEARCH.md` |
| Tiros y tiros a puerta en el modelo de las 5 grandes (`kalshi_soccer`) | fútbol | 🟡 sombra | Confirmación +0,0067 [+0,0030; +0,0104] en 4.052 partidos; brecha con las casas −30%; frente al mercado no aporta | `TIROS5_RESEARCH.md` |
| Córners, faltas, tarjetas y goles al descanso en el modelo de las 5 grandes (encima de los tiros) | fútbol | ❌ | Confirmación +0,0006 [−0,0008; +0,0019]; solas +0,0047 [+0,0016; +0,0077] pero repiten lo que dicen los tiros; brecha 0,0158 → 0,0153; frente a casas nada | `ESTADISTICAS_RESEARCH.md` |
| Posesión y pases que acaban en tiro (ESPN) en el modelo de las 5 grandes (encima de los tiros) | fútbol | ❌ (⚪ Bundesliga: sombra diaria desde el 09/12, `SOMBRA_LIGAS_RESEARCH.md`) | Confirmación −0,0000 [−0,0007; +0,0007]; solas +0,0063 [+0,0032; +0,0091] pero miden lo mismo que los tiros; brecha 0,0158 sin cambio; frente a casas nada | `POSESION_RESEARCH.md` Desglose por liga: la Bundesliga cumple la regla (+0,0015 [+0,0002; +0,0026]); sombra solo allí (DESGLOSE_LIGAS.md) |
| Calidad del once (valoración de cada titular por el residuo del Elo de su equipo) en las 5 grandes | fútbol | ❌ | Confirmación −0,0002 [−0,0007; +0,0004] encima de los tiros; calidad absoluta +0,0001; frente a casas nada; con solo resultados la valoración individual es ruido | `CALIDAD_ONCE_RESEARCH.md` |
| Escala logit de Poisson/DC para los favoritos claros (5 grandes) | fútbol | ❌ | El modelo se queda corto con favoritos de >75% (0,774 frente a 0,802 de las casas y 0,848 real), pero no es por la escala: −0,0001 [−0,0003; +0,0001]; es falta de información | `EXTREMOS_RESEARCH.md` |
| Recalibración sin fugas del modelo en copas europeas | fútbol | ✅ propuesto | Confirmación +0,0025 [+0,0004; +0,0044], ECE 0,039 → 0,026, brecha −9% (en desarrollo −0,0002); activación propuesta en PR con autorización del dueño (04/12/2026) | `RECALIBRAR_INTL_RESEARCH.md` |
| Recalibración sin fugas del modelo en selecciones | fútbol | ⚪ | Confirmación +0,0004 [−0,0050; +0,0057]; el exceso de seguridad era de temporadas anteriores — **Auditoría 04/12: no concluyente** (extremo superior +0,0057) | `RECALIBRAR_INTL_RESEARCH.md` |
| Motivación de final de temporada (eliminados / ya clasificados) | NBA | ❌ | Confirmación +0,0001 [−0,0007; +0,0008] sobre modelo + alineación; frente al mercado empeora (−0,0006); los descansos ya los recoge la alineación | `NBA_MOTIVACION_RESEARCH.md` |
| Tiros y tiros a puerta en copas europeas y selecciones | fútbol | ⚪ | Copas −0,0007 [−0,0044; +0,0031]; selecciones −0,0005 [−0,0021; +0,0011]; frente a casas en copas empeora — **Auditoría 04/12: no concluyente** (selecciones ❌ se mantiene; copas ⚪: extremo superior +0,0031) | `TIROS_COPAS_RESEARCH.md` |
| Proyección propia de jugadores (media de 10 partidos) junto a Kalshi | NBA | ❌ | Kalshi + proyección -0.0005 (IC con 0); la proyección sola es mucho peor (log loss 0.686 frente a 0.547) | `JUGADORES_RESEARCH.md` |
| Modelo de jugadores NBA con minutos, ritmo y rival (idea 18) | NBA | ❌ | Frente a la media de 10: +0,012 [−0,005; +0,024]; brecha con Kalshi −0,111; combinado con Kalshi −0,0012 | `JUGADORES2_RESEARCH.md` |
| Ventaja de local reciente por liga (post-COVID) | 5 grandes | ❌ | Confirmación −0,0005 [−0,0012; +0,0003]; el modelo ya la sigue con los goles medios de los últimos 300 partidos | `LOCALIA_RESEARCH.md` |
| Elo con K y ventaja de local por liga | 5 grandes | ❌ (LaLiga, Ligue 1 y Serie A: sombra diaria desde el 09/12, `SOMBRA_LIGAS_RESEARCH.md`) | Confirmación +0,0001 [−0,0012; +0,0015]; la brecha no se mueve | `ELO_LIGA_RESEARCH.md` |
| Aprender de las cuotas históricas (objetivo blando al entrenar) | 5 grandes | ❌ | Confirmación −0,0001 [−0,0013; +0,0011]: el límite es la información, no el objetivo | `APRENDER_MERCADO_RESEARCH.md` |
| Probabilidades de líneas de remates y remates a puerta (esperado de la página + binomial negativa) | fútbol | ✅ página | Confirmación frente a la media de la liga: remates +0,0110 [+0,0091; +0,0131], ECE 0,022; a puerta +0,0034 [+0,0018; +0,0052], ECE 0,017; sin cuotas históricas para comparar con casas; descriptivo, no entra en picks | `LINEAS_RESEARCH.md` |
| Probabilidades de líneas de córners (mismo método) | fútbol | ❌ | Confirmación −0,0040 [−0,0057; −0,0023] frente a la media de la liga: los promedios de los equipos no predicen mejor; no se muestran | `LINEAS_RESEARCH.md` |
| Líneas de remates: calibrador reciente + nivel de cada liga (365 días) | fútbol | ✅ página | Segunda prueba, confirmación 2025/26+: +0,0015 [+0,0001; +0,0028] frente al calibrador anterior, ECE 0,041 → 0,026 | `LINEAS_RESEARCH.md` |
| Líneas de remates a puerta: mismo ajuste | fútbol | ⚪ | +0,0011 [−0,0003; +0,0027]; aviso: desde 2025/26 ya no bate a la media de la liga, a revisar — **Auditoría 04/12: no concluyente** (extremo superior +0,0027) | `LINEAS_RESEARCH.md` |
| Hándicap y total NBA/NFL: distribución empírica del error en vez de la normal | NBA/NFL | ❌ | Confirmación (2022+): NBA −0,0001 / −0,0002, NFL +0,0001 / −0,0008, todos con IC95% que incluye 0; la normal actual está bien calibrada (ECE 0,003–0,021) | `ALTLINES_RESEARCH.md` |
