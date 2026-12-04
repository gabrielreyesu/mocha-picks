# Desglose por liga de los ❌ provisionales — protocolo pre-registrado (04/12/2026)

La auditoría de descartes (`AUDITORIA_DESCARTES.md`, PR de auditoría) dejó 9 factores de fútbol con ❌ **provisional**
porque se evaluaron con todas las ligas juntas. Aquí se repite cada prueba **sin cambiar nada de su diseño original**
(mismas variables, mismas temporadas, mismo control) y solo se añade el desglose por liga o competición.

## Regla fija (escrita antes de ver ningún desglose)
- Una liga **aporta** si su mejora de log loss tiene IC95 % inferior > 0 en **confirmación** (≥ 2024/25) **y** la mejora
  media ya era > 0 en **desarrollo** (2021/22–2023/24).
- Solo se consideran ligas con ≥ 100 partidos en confirmación (con menos, el IC no dice nada).
- Si ninguna liga aporta, el ❌ queda **firme** (si además el conjunto cumple el umbral: IC95 % superior < +0,002).
- Si alguna aporta, el factor pasa a ⚪ para esa liga y se propone una prueba prospectiva solo en ella.
- Con unas 8-20 ligas por prueba, alguna puede salir positiva por azar; por eso se exige también el desarrollo.

## Orden
1. Árbitro (goles +2,5 y gana local) — `kalshi_lineup/referees_soccer.py`.
2. Suspensiones, localía reciente, Elo por liga, calidad del once, córners/faltas/tarjetas, posesión, empate por liga,
   tiros en selecciones (por competición).

## Resultados
### 1. Árbitro (04/12/2026) — ❌ **firme**
`python -m kalshi_lineup.referees_soccer --por-liga` (7.957 partidos, 340 árbitros; mismas predicciones que la prueba
original, solo agrupadas por competición). Mejora de log loss frente a las casas solas:

| Competición | Goles +2,5: desarrollo | Goles +2,5: confirmación (IC95 %) | Gana local: confirmación (IC95 %) |
|---|---|---|---|
| Premier | −0,0001 | −0,0001 [−0,0007; +0,0005] (578) | −0,0006 [−0,0014; +0,0003] |
| LaLiga | −0,0001 | **+0,0015 [+0,0006; +0,0024]** (556) | +0,0003 [−0,0006; +0,0012] |
| Ligue 1 | −0,0004 | −0,0004 [−0,0010; +0,0002] (496) | +0,0006 [−0,0004; +0,0016] |
| Bundesliga | −0,0002 | −0,0002 [−0,0009; +0,0005] (336) | +0,0001 [−0,0013; +0,0016] |
| Serie A | −0,0001 | +0,0003 [−0,0004; +0,0010] (701) | +0,0003 [−0,0003; +0,0009] |
| Champions | −0,0004 | −0,0003 [−0,0012; +0,0006] (196) | +0,0004 [−0,0009; +0,0016] |
| Europa League | +0,0005 | +0,0002 [−0,0004; +0,0008] (303) | −0,0004 [−0,0019; +0,0009] |
| Conference | −0,0006 | −0,0001 [−0,0007; +0,0004] (230) | −0,0003 [−0,0012; +0,0008] |
| **Todas** | −0,0001 | +0,0002 [−0,0001; +0,0005] (3.396) | +0,0001 [−0,0003; +0,0004] |

- Ninguna competición cumple la regla. LaLiga en goles sale positiva en confirmación, pero en desarrollo era negativa:
  justo el patrón que la regla descarta como posible azar (8 competiciones × 2 mercados = 16 intentos).
- En conjunto, el IC95 % superior es +0,0005 (goles) y +0,0004 (local), muy por debajo de +0,002.
- **Veredicto: ❌ firme.** Se anota LaLiga-goles en `IDEAS.md` solo como curiosidad para revisar con 2026/27 completa.

### 2. Suspensiones (04/12/2026) — ❌ **firme**
`python -m kalshi_lineup.suspensiones --por-liga` (5 grandes; 5.568 partidos evaluados frente a las casas recalibradas;
el diseño original calienta con el 40 % inicial, así que el «desarrollo» aquí va de sept. 2023 a junio 2024).

| Liga | Desarrollo | Confirmación 2024/25+ (IC95 %) |
|---|---|---|
| Premier | −0,0004 (326) | −0,0002 [−0,0008; +0,0005] (878) |
| LaLiga | −0,0002 (323) | −0,0004 [−0,0011; +0,0004] (892) |
| Ligue 1 | −0,0002 (256) | +0,0003 [−0,0005; +0,0010] (717) |
| Bundesliga | +0,0005 (262) | +0,0001 [−0,0007; +0,0008] (700) |
| Serie A | +0,0003 (333) | 0,0000 [−0,0007; +0,0007] (881) |
| **Todas** | | −0,0000 [−0,0003; +0,0002] (5.568) |

Ninguna liga cumple la regla y el conjunto queda muy por debajo de +0,002. El mercado ya descuenta las sanciones.
