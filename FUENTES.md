# Inventario de fuentes de datos (Fase 1 del plan del dueño, 04/12/2026)

El dueño propuso 50 fuentes y un plan en 4 fases. Este archivo es el inventario: qué ofrece cada fuente, cómo se
puede acceder **de forma legítima** y en qué estado está en el proyecto. Se actualiza en cada PR que conecte o
descarte una fuente.

**Reglas de acceso** (`CLAUDE.md`):
- Solo APIs oficiales, descargas publicadas para ser usadas o datos abiertos con licencia.
- No se extraen datos de webs cuyas condiciones lo prohíben, ni se usan endpoints internos de apps (Sofascore,
  FotMob…).
- Las fuentes de pago necesitan la decisión del dueño (coste mensual).
- Tener acceso no basta. Cada dato nuevo se **prueba** (protocolo pre-registrado, frente al modelo y frente al
  mercado) y se muestra en Previa o Análisis aunque no entre en el modelo.

Acceso: 🟢 abierta o gratis y usable · 🟡 usable con límites o condiciones por verificar · 💲 de pago (decide el
dueño) · ⛔ sin vía automática legítima.

Estado: ✅ ya se usa · 🔄 conectando · ⬜ pendiente · — no se usará (motivo en la tabla).

## Ya en uso (antes de este inventario)
| Fuente | Qué aporta hoy |
|---|---|
| ESPN (API pública) | Resultados de NBA, NFL y fútbol (más de 60 competiciones), estadísticas de partido, alineaciones, lesiones, cuotas, sedes |
| football-data.co.uk | Históricos de las 5 grandes ligas desde 2015 (tiros, córners, tarjetas, árbitro, cuotas de cierre) |
| Kalshi | Precios de mercado (fuente principal del pick) |
| Polymarket | Precios NBA (registro) |
| The Odds API | Cuotas de casas: copas y, desde #142, cada casa por separado |
| Open-Meteo | Clima (NFL) |

## A. Fútbol
| # | Fuente | Datos | Acceso | Estado / plan |
|---|---|---|---|---|
| 1 | FBref | xG, xA, jugadores | ⛔ Sus condiciones limitan la extracción automática | — Se buscará el mismo dato (xG) en fuentes con acceso legítimo |
| 2 | Understat | xG, xGA, tiros por partido | 🟡 Web con datos por partido; red ya permitida | ⏳ Web en mantenimiento desde el 02/12; prueba de xG pre-registrada en cuanto vuelva |
| 3 | Opta Analyst | Métricas y modelos | 💲 Los datos de Opta (Stats Perform) son comerciales | — Solo vía proveedor de pago |
| 4 | Sofascore | Estadísticas y alineaciones | ⛔ Sin API pública (solo endpoints internos de su app) | — ESPN ya da alineaciones y estadísticas |
| 5 | FotMob | Alineaciones, lesiones | ⛔ Igual que Sofascore | — |
| 6 | WhoScored | Rendimiento individual | ⛔ Prohíbe la extracción | — |
| 7 | Transfermarkt | Lesiones, sanciones, plantillas, valor de mercado | ⛔ Prohíbe la extracción | — Lesiones vía API-Football (#69) |
| 8 | Soccerway | Resultados históricos | ⛔ Web sin API | — ESPN + football-data |
| 9 | FootyStats | Goles, tendencias, mercados | 💲 API de pago | Decisión del dueño. Mientras, las mismas tendencias se calculan con nuestros datos (tarea en curso) |
| 10 | Soccerment | Analítica avanzada | 💲 | — |
| 11 | WorldFootball.net | Historial de partidos | ⛔ Web sin API | — Historial largo con ESPN (#143) |
| 12 | Global Sports Archive | Competiciones y resultados | ⛔ Web sin API | — |
| 13 | 11v11 | Enfrentamientos históricos | ⛔ Web sin API | — #143 ya muestra el historial desde 2016 |
| 14 | UEFA | Datos oficiales | ⛔ Sin API pública documentada | — Vía ESPN |
| 15 | FIFA | Selecciones, ranking | 🟡 El ranking FIFA es público | ⬜ Probar el ranking FIFA como variable en selecciones |
| 16 | Premier League | Estadísticas oficiales | ⛔ Sin API pública documentada | — |
| 17 | Understat (datos por partido) | xG por partido | 🟡 = 2 | ⏳ = 2 |
| 18 | **ClubElo** | Elo de clubes europeos desde hace décadas | 🟢 API pública en CSV, pensada para usarse (solo `http://`, sin cifrar) | 🔄 Prueba como rating externo en copas y ligas. Los bots de GitHub la alcanzan; esta sesión no (su red solo permite HTTPS), así que la prueba correrá en un workflow |
| 19 | API-Football | Partidos, lesiones, alineaciones, cuotas | 🟡 Plan gratis 100 peticiones/día; **la cuenta está suspendida** (#69) | Decisión del dueño: reactivar o pagar |
| 20 | Sportmonks | Alineaciones, eventos, xG, predicciones | 💲 (el plan gratis solo trae 2 ligas pequeñas) | Decisión del dueño |

## B. NBA
| # | Fuente | Datos | Acceso | Estado / plan |
|---|---|---|---|---|
| 21 | NBA Stats (stats.nba.com) | Ratings ofensivo/defensivo, ritmo, uso, minutos | 🟡 Endpoints públicos sin documentar; suelen bloquear servidores en la nube; condiciones a verificar | ⬜ Probar si responde desde GitHub Actions. Si no, se calculan con los box scores de ESPN (ya se hizo: `EFICIENCIA_RESEARCH.md`) |
| 22 | Basketball Reference | Historial y rendimiento | ⛔ Sus condiciones limitan la extracción | — |
| 23 | Dunks and Threes | EPM | 💲 / ⛔ | — |
| 24 | Cleaning the Glass | Eficiencia ajustada | 💲 | — |
| 25 | BBall Index | Métricas individuales | 💲 | — |
| 26 | Stathead | Consultas históricas | 💲 | — |
| 27 | RealGM | Plantillas | ⛔ Web sin API | — ESPN |
| 28 | ESPN NBA | Resultados, lesiones, cuotas | 🟢 | ✅ |
| 29 | **Informe oficial de lesiones NBA** | Estado de cada jugador con hora de publicación | 🟢 PDF público oficial | ⬜ Conector: más preciso que el de ESPN para la sombra de alineaciones |
| 30 | Rotowire | Lesiones y alineaciones | 💲 / ⛔ | — |
| 31 | Basketball Monster | Estadísticas individuales | 💲 | — |
| 32 | **PBP Stats** | Jugada a jugada, rendimiento con/sin jugadores | 🟡 API pública usada por analistas; condiciones a verificar | ⬜ Candidata para «cómo rinde el equipo sin X» (#112) |
| 33 | TeamRankings | Rankings y tendencias | ⛔ Web sin API | — |
| 34 | Sportradar | Todo, en tiempo real | 💲 Contrato | Decisión del dueño |
| 35 | SportsDataIO | API NBA | 💲 (la prueba gratis trae datos alterados) | Decisión del dueño |

## C. NFL
| # | Fuente | Datos | Acceso | Estado / plan |
|---|---|---|---|---|
| 36 | Pro Football Reference | Historial | ⛔ Sus condiciones limitan la extracción | — nflverse cubre lo mismo |
| 37 | NFL Stats | Oficiales | — | Vía nflverse |
| 38 | Next Gen Stats | Tracking | 🟢 nflverse publica las tablas semanales de NGS | 🔄 Vía nflverse |
| 39 | PFF | Calificaciones | 💲 | — |
| 40 | **nflverse** | Jugada a jugada desde 1999, EPA, éxito, CPOE, lesiones, plantillas, depth charts, NGS, FTN | 🟢 **Datos abiertos** en GitHub (descarga comprobada desde aquí) | 🔄 **Conectando**: prueba de EPA/jugada, tasa de éxito y CPOE |
| 41 | nflfastR | EPA, probabilidad de victoria | 🟢 = 40 (mismos datos) | 🔄 = 40 |
| 42 | RBSDM | EPA y eficiencia | — Se calcula con nflverse | 🔄 = 40 |
| 43 | FTN | Charting | 🟢 nflverse publica el charting de FTN (desde 2022) con licencia abierta | ⬜ Después de la primera prueba |
| 44 | SumerSports | Analítica | ⛔ Web | — |
| 45 | ESPN NFL | Resultados, lesiones, cuotas | 🟢 | ✅ |
| 46 | Informe de lesiones NFL | Lesiones | 🟢 nflverse publica el informe oficial | ⬜ Vía nflverse (sombra de QB) |
| 47 | PFF Grades | Calificaciones | 💲 | — |
| 48 | TeamRankings NFL | Tendencias | ⛔ | — |
| 49 | CollegeFootballData | Fútbol americano universitario | 🟢 API gratis con clave | ⬜ Si el dueño añade NCAA como deporte |
| 50 | SportsDataIO NFL | API | 💲 | Decisión del dueño |

## Resumen y orden de trabajo
1. **Ahora (abiertas y alcanzables):**
   - **nflverse** (NFL: EPA, éxito, CPOE, lesiones, NGS, FTN);
   - **ClubElo** (fútbol europeo);
   - el **ranking FIFA** (selecciones);
   - el **informe oficial de lesiones NBA**.
2. **Cuando vuelva:** Understat (xG).
3. **A verificar:** NBA Stats y PBP Stats (condiciones y si responden desde los bots).
4. **De pago, decide el dueño:** API-Football (reactivar), Sportmonks (xG y alineaciones de muchas ligas),
   Sportradar o SportsDataIO (NBA/NFL), FootyStats, y un plan de The Odds API con más regiones (#142).
5. **No se usarán:** las webs que prohíben la extracción o solo tienen endpoints internos. Se busca el mismo dato
   por otra vía.

## Fases 2–4 del plan: qué existe ya y qué falta
- **Variables (Fase 2):**
  - Fútbol: tiros (✅ en sombra), posesión (❌ repite lo de los tiros), alineaciones, lesiones (API-Football
    suspendida), localía, descanso y sede real (#140). Falta xG (Understat o pago).
  - NBA: ratings y ritmo (❌ frente al Elo), lesiones y minutos (sombra de alineaciones). Falta EPM (pago).
  - NFL: **EPA, éxito, CPOE, pérdidas y presión → nflverse (en curso)**; clima ✅; localía ✅.
- **Inteligencia (Fase 3):** ya existen:
  - ratings por deporte;
  - modelos por mercado (1X2, goles, hándicap, totales, jugadores);
  - calibración y registro antes del partido;
  - Brier y log loss con IC95%;
  - comparación con Kalshi.

  La simulación de partidos ya es exacta en fútbol (matriz de marcadores de Poisson). El **ROI y el valor
  esperado** se pueden mostrar como información, pero el proyecto se juzga por la probabilidad de acertar y
  **nunca ejecuta apuestas**.
- **Automatización (Fase 4):** ya existen:
  - bots cada 30 minutos antes de cada partido (precios, alineaciones);
  - bots diarios (datos e históricos);
  - revisión semanal y alertas.

  Falta **detectar información contradictoria entre fuentes**. Un primer paso es el contraste de casas (#142),
  que avisa cuando difieren 8 puntos o más.
