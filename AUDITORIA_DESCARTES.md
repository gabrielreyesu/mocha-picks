# Auditoría de los factores descartados (04/12/2026)

El dueño pidió estar **muy seguro** antes de decir que algo «no aporta» (`CLAUDE.md`, «Hacia dónde quiere ir el
dueño»). Desde ahora, un factor solo queda ❌ si cumple las tres condiciones:
1. suficientes partidos;
2. el extremo superior del IC95% de la mejora de log loss por debajo de **+0,002**;
3. revisado también por liga o competición.

Si no, queda ⚪ **no concluyente** y se vuelve a probar. Aquí se aplicó la regla a los 32 ❌ de `FACTORES.md`.

## Pasan a ⚪ no concluyente (10)
| Factor | Deporte | Por qué no basta la prueba | Qué hacer |
|---|---|---|---|
| Movimiento del precio de Kalshi (T-24 h → T-60 min) | NBA/NFL | NBA: extremo superior +0,0021; NFL sin IC | Repetir con la temporada 2026/27 completa |
| Once titular | selecciones | No se publicó IC | Repetir con IC y con el Mundial 2026 |
| Once titular (continuidad) | 5 grandes | Extremo superior +0,0026 | Repetir por liga y con 2025/26 completa |
| Viajes y husos horarios | NFL | [−0,0046; +0,0037]: 707 partidos son pocos | Repetir al acabar la temporada 2026 |
| Hora del partido | NFL | Igual que viajes | Ídem |
| Todo el bloque del modelo frente al mercado | NFL | Extremo superior +0,0046 | Ídem |
| Ponderar casas | NFL | [−0,0047; +0,0024] | Repetir con las casas por casa de The Odds API |
| Recalibración del modelo de selecciones | fútbol | Extremo superior +0,0057 | Repetir con la sede real (`SEDE_RESEARCH.md`) ya corregida |
| Tiros y tiros a puerta | copas europeas | Extremo superior +0,0031 | Repetir con 2025/26 completa |
| Líneas de remates a puerta | fútbol | Extremo superior +0,0027 | Revisar por liga en la próxima revisión de líneas |

## Siguen ❌ (cumplen el umbral en conjunto)
Empate por liga, el bloque del modelo de fútbol frente a las casas, el bloque del modelo NBA frente al mercado, viajes
NBA, árbitro, márgenes NFL, suspensiones frente a casas, ponderar casas NBA, eficiencia NBA, córners/faltas/tarjetas
encima de los tiros, posesión encima de los tiros, calidad del once, escala logit, motivación NBA, tiros en
selecciones, localía reciente, Elo por liga, aprender de las cuotas y líneas de córners (que empeoran con IC < 0).

También siguen ❌ los que no son factores sino decisiones de método (prórrogas en entrenamiento, racha y H2H ya
incluidos en el modelo) y los de jugadores NBA. En estos últimos la brecha con Kalshi es enorme (−0,11): ninguna
variante se le acerca.

## Pendiente: desglose por liga o competición
Estas pruebas de fútbol se evaluaron con **todas las ligas juntas**. Un efecto real en una liga puede quedar oculto
por las demás. Se repetirán con el desglose por liga (o competición) antes de darlas por cerradas:
- árbitro;
- suspensiones;
- localía reciente;
- Elo por liga;
- calidad del once;
- córners/faltas/tarjetas;
- posesión;
- empate por liga;
- tiros en selecciones (por competición).

Mientras tanto, su estado ❌ es **provisional**.

**Hecho el 04/12/2026** (`DESGLOSE_LIGAS.md`, PR #150): 8 quedan ❌ firmes. La **posesión** pasa a ⚪ solo en la
**Bundesliga** (+0,0015 [+0,0002; +0,0026]), con sombra prospectiva propuesta. El Elo por liga queda firme por la regla,
pero con LaLiga, Ligue 1 y Serie A positivas en las dos etapas (prueba nueva propuesta en `IDEAS.md`).

Para no buscar efectos al azar en muchas ligas, el desglose se juzga con una regla fija:
- una liga solo «aporta» si su IC95% es > 0 en confirmación **y** ya era positiva en desarrollo;
- si ninguna lo cumple, el ❌ queda firme.
