# Ideas de mejora — lista priorizada (la usa la rutina de investigación)

**Meta (CLAUDE.md):** cerrar la **brecha del modelo propio frente al mercado** y mantener el pick combinado lo más
fiable posible.

**Cómo se trabaja cada idea:**
1. Protocolo pre-registrado, en su propio commit, antes de ver resultados.
2. Walk-forward sin fugas, probando frente al **mercado** y frente al modelo actual.
3. Resultado en `FACTORES.md`, también si sale negativo.
4. PR para el dueño. Nunca se activa en producción sin pasar la regla y sin su autorización.

Estados: ⬜ pendiente · 🔄 en curso · ✅ hecho (aporta) · ❌ hecho (no aporta) · ⏳ esperando datos

| # | Idea | Deporte | Por qué podría aportar | Estado |
|---|---|---|---|---|
| 1 | Eficiencia ofensiva/defensiva y ritmo desde las estadísticas de cada partido (box score), en vez de solo puntos | NBA | Mide la calidad real mejor que el Elo; puede cerrar la brecha | ❌ no aporta (EFICIENCIA_RESEARCH.md) |
| 2 | Tiros y tiros a puerta como «xG aproximado» del equipo (ESPN), como variables del modelo de fútbol | fútbol | Los goles tienen mucho azar; los tiros predicen mejor la fuerza | ✅ aporta al modelo (−18% de brecha); en sombra (TIROS_RESEARCH.md) |
| 3 | Modelado del empate (Dixon-Coles / inflación de empates) por liga | fútbol | El 1X2 depende mucho de acertar el empate | ❌ sin efecto (EMPATES_RESEARCH.md) |
| 4 | Ventaja de local variable por liga y por temporada (post-COVID) | todos | La ventaja de local cambió en los últimos años | ❌ 5 grandes: sin efecto, el modelo ya la sigue (LOCALIA_RESEARCH.md) |
| 5 | Ajuste de K y de la ventaja de local del Elo por liga (walk-forward) | fútbol | Hoy se usa una configuración común | ❌ 5 grandes: sin efecto (ELO_LIGA_RESEARCH.md) |
| 6 | Impacto de lesiones ponderado por minutos y +/- del jugador dentro del modelo (no solo en sombra) | NBA | Es lo que hoy solo sabe el mercado | ⏳ sombra de alineaciones (30/200) |
| 7 | QB titular dentro del combinador NFL | NFL | La sombra va mejorando | ⏳ sombra QB (12/200) |
| 8 | Polymarket como cuarta fuente del combinador | NBA/NFL | Otra visión del mercado | ⏳ ~200 partidos con resultado |
| 9 | Recalibración por mercado (doble oportunidad, goles, hándicap) | todos | Los primeros datos sugieren que somos algo prudentes | ⏳ ~300 jugadas por mercado |
| 10 | Reentrenar los pesos del combinador con datos nuevos | todos | Cambian los mercados y las fuentes | ⬜ mensual |
| 11 | Árbitros (totales) y clima (totales NFL) con más temporadas | NBA/NFL | Hubo señales sin confirmar | ⏳ nuevas temporadas |
| 12 | Motivación de final de temporada (nada en juego / descenso / clasificación) | fútbol | Se descartó en ligas a mitad de temporada; revisar en mayo | ⏳ final de temporada |
| 13 | Viaje y husos horarios en copas europeas y selecciones | fútbol | Probado en NBA/NFL, no en fútbol internacional | 🟡 copas: pasa → sombra; selecciones ⚪ (VIAJES_FUTBOL_RESEARCH.md) |
| 25 | Sede real en fútbol internacional (ESPN no marca el campo neutral) | fútbol | El modelo daba ventaja de local en sedes neutrales | 🟡 selecciones pasa (+0,0050, brecha −7,5%), pendiente de autorización; copas europeas ⚪ (SEDE_RESEARCH.md) |
| 14 | Mercado de córners y tarjetas con modelo propio frente a las casas (si hay cuotas) | fútbol | Mercados menos eficientes que el 1X2 | ⬜ |
| 15 | Proyección propia de jugadores (NBA) frente a Kalshi en los picks de jugadores | NBA | Medir si nuestro modelo de jugador iguala al mercado (JUGADORES_RESEARCH.md) | ❌ muy por detrás de Kalshi; no aporta |
| 16 | Tiros en el modelo de las 5 grandes ligas (`kalshi_soccer`) y en copas europeas / selecciones | fútbol | Lo mismo que funcionó en el grupo `ligas` | 🟡 5 grandes: pasa (+0,0067, brecha −30%), en sombra (TIROS5_RESEARCH.md); ❌ copas europeas y selecciones sin efecto (TIROS_COPAS_RESEARCH.md) |
| 17 | Activar la sombra de tiros del grupo `ligas` | fútbol | Pasó la prueba histórica | ⏳ 300 partidos resueltos con sombra |
| 18 | Modelo de jugadores con minutos previstos, rival (defensa por posición) y bajas de compañeros | NBA | La media simple no basta; el mercado ve el rol y los minutos | ❌ brecha −0,123 → −0,111, no aporta frente a Kalshi (JUGADORES2_RESEARCH.md) |
| 19 | Repetir la idea 3 (empates por liga): la sesión automática del 21/11 la probó (sin efecto, +0,00003 [−0,00004; +0,00011]) pero no pudo subir el PR | fútbol | Dejarla documentada | ✅ hecho: −0,00001, sin efecto (EMPATES_RESEARCH.md) |
| 20 | Once oficial y movimiento del mercado: ¿hay valor en los minutos entre que sale el once y el cierre? (precios Kalshi antes/después del once) | fútbol | La cuota de cierre ya incorpora el once (XI_LIGAS_RESEARCH.md); el valor estaría en el momento | ⬜ |
| 21 | Jugadores NBA: dispersión por jugador/rol y calibración con las líneas extremas de Kalshi (cuando haya varios meses de precios) | NBA | El modelo de minutos y rival falla en la calibración, no en la media (JUGADORES2_RESEARCH.md) | ⏳ |
| 22 | Modelo propio que **aprende de las cuotas históricas** (las usa solo para entrenar, nunca al predecir): objetivo = probabilidades de cierre de las casas, variables = solo datos propios | fútbol | Ajustar piezas del modelo no mueve la brecha; aprender qué ve el mercado con nuestros datos podría cerrarla sin depender de él al predecir | ❌ sin efecto: el límite es la información (APRENDER_MERCADO_RESEARCH.md) |
| 23 | Más información de partido para el modelo propio: córners, faltas, tarjetas y goles al descanso de los CSV de football-data (dominio territorial y ritmo), como se hizo con los tiros | fútbol | Lo único que movió la brecha fueron datos nuevos (tiros −30%) | ❌ solas aportan, pero repiten lo que dicen los tiros (ESTADISTICAS_RESEARCH.md) |
| 24 | Información de otra naturaleza para el modelo propio de fútbol: goles esperados (xG) por partido y onces con calidad de jugador (no solo continuidad), buscando una fuente gratuita y con histórico | fútbol | Las estadísticas de football-data ya están exprimidas (ESTADISTICAS_RESEARCH.md); la brecha restante es lo que el mercado sabe de quién juega y de la calidad de las ocasiones | 🟡 ESPN (posesión y pases que acaban en tiro): ❌ repite lo de los tiros (POSESION_RESEARCH.md); calidad del once por residuo del Elo: ❌ (CALIDAD_ONCE_RESEARCH.md); xG de Understat pendiente (web en mantenimiento el 02/12) |
| 26 | Árbitro en LaLiga (goles +2,5): positivo en confirmación 2024/25+ (+0,0015, IC > 0) pero negativo en desarrollo | fútbol | Puede ser azar (1 de 16 cortes); revisar cuando termine 2026/27 | ⚪ curiosidad (DESGLOSE_LIGAS.md) |
| 27 | Elo por liga solo en LaLiga, Ligue 1 y Serie A (signo positivo en desarrollo y confirmación; Serie A a −0,0001 del IC > 0) | fútbol | En conjunto lo tapan Premier y Bundesliga; probar solo donde apunta, en sombra 2026/27 con protocolo nuevo | 🔄 sombra prospectiva desde el 09/12; evaluación en junio de 2027 (`SOMBRA_LIGAS_RESEARCH.md`) |
| 28 | Posesión y pases que acaban en tiro **solo en la Bundesliga**, encima de los tiros (única liga que cumple la regla del desglose) | fútbol | Puede ser azar (5 ligas, desarrollo +0,0002); confirmar en sombra prospectiva 2026/27 | 🔄 sombra prospectiva desde el 09/12; evaluación en junio de 2027 (`SOMBRA_LIGAS_RESEARCH.md`) |
| 29 | Altitud de la sede (La Paz, Quito, Bogotá…) en eliminatorias CONMEBOL y Libertadores | fútbol | El viaje mejora mucho las eliminatorias CONMEBOL (+0,046 con 60 partidos); probablemente es la altitud | 🟡 copas CONMEBOL: pasa (+0,018) → sombra; selecciones CONMEBOL ⚪ (+0,071 con 74 partidos); Liga MX ⚪ (`ALTITUD_RESEARCH.md`) |
