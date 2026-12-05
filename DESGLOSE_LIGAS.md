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

### 3. Localía reciente (04/12/2026) — ❌ **firme**
`python -m kalshi_soccer.localia --por-liga` (frente al modelo propio de las 5 grandes).

| Liga | Desarrollo | Confirmación 2024/25+ (IC95 %) |
|---|---|---|
| Premier | −0,0002 (1.140) | +0,0002 [−0,0013; +0,0016] (890) |
| LaLiga | −0,0023 (1.140) | −0,0012 [−0,0023; −0,0001] (901) |
| Ligue 1 | +0,0005 (1.066) | −0,0009 [−0,0025; +0,0006] (720) |
| Bundesliga | −0,0010 (918) | +0,0006 [−0,0016; +0,0030] (711) |
| Serie A | +0,0008 (1.140) | −0,0010 [−0,0026; +0,0005] (890) |
| **Todas** | | −0,0005 [−0,0012; +0,0002] (4.112) |

Ninguna liga cumple la regla (en LaLiga incluso empeora con IC < 0) y el conjunto queda por debajo de +0,002.

### 4. Elo por liga (04/12/2026) — ❌ **firme por la regla, con Serie A al límite**
`python -m kalshi_soccer.elo_liga --por-liga` (k y ventaja local elegidos por liga, frente al Elo común).

| Liga | Desarrollo | Confirmación 2024/25+ (IC95 %) |
|---|---|---|
| Premier | −0,0001 (1.140) | −0,0019 [−0,0039; +0,0000] (890) |
| LaLiga | +0,0021 (1.140) | +0,0009 [−0,0021; +0,0042] (901) |
| Ligue 1 | +0,0013 (1.066) | +0,0019 [−0,0021; +0,0057] (720) |
| Bundesliga | −0,0028 (918) | −0,0022 [−0,0064; +0,0024] (711) |
| Serie A | +0,0005 (1.140) | +0,0019 [−0,0001; +0,0039] (890) |
| **Todas** | | +0,0001 [−0,0012; +0,0014] (4.112) |

- Ninguna liga cumple la regla y el conjunto queda por debajo de +0,002, así que el ❌ queda firme tal como se
  pre-registró.
- Aviso honesto: en LaLiga, Ligue 1 y Serie A el signo es positivo en las dos etapas, y Serie A se queda a −0,0001
  del IC > 0. Las ligas que empeoran (Premier, Bundesliga) tapan a las que mejoran. Se anota en `IDEAS.md` una prueba
  nueva y pre-registrada: Elo propio **solo** en LaLiga, Ligue 1 y Serie A, en sombra durante 2026/27.

### 5. Córners, faltas, tarjetas y goles al descanso (04/12/2026) — ❌ **firme, por poco**
`python -m kalshi_soccer.estadisticas --por-liga` (encima de los tiros, modelo de las 5 grandes).

| Liga | Desarrollo | Confirmación 2024/25+ (IC95 %) |
|---|---|---|
| Premier | −0,0022 | −0,0016 [−0,0047; +0,0014] (890) |
| LaLiga | +0,0003 | +0,0004 [−0,0025; +0,0032] (901) |
| Ligue 1 | +0,0023 | +0,0020 [−0,0009; +0,0050] (720) |
| Bundesliga | −0,0004 | +0,0021 [−0,0012; +0,0055] (711) |
| Serie A | −0,0003 | +0,0007 [−0,0019; +0,0033] (890) |
| **Todas** | | +0,0006 [−0,0007; +0,0019] (4.112) |

Ninguna liga cumple la regla y el conjunto queda en +0,0019, justo por debajo de +0,002. Ligue 1 es positiva en las dos
etapas, pero con un IC muy ancho. Solas (sin tiros) sí aportan, +0,0047 [+0,0018; +0,0077]: repiten lo que dicen los tiros.

### 6. Posesión y pases que acaban en tiro (04/12/2026) — ⚪ **en la Bundesliga**, ❌ en las demás
`python -m kalshi_soccer.posesion --por-liga` (encima de los tiros).

| Liga | Desarrollo | Confirmación 2024/25+ (IC95 %) |
|---|---|---|
| Premier | −0,0006 | −0,0007 [−0,0023; +0,0007] (890) |
| LaLiga | −0,0000 | −0,0012 [−0,0028; +0,0004] (901) |
| Ligue 1 | +0,0006 | +0,0012 [−0,0002; +0,0027] (720) |
| **Bundesliga** | **+0,0002** | **+0,0015 [+0,0002; +0,0026]** (711) |
| Serie A | +0,0008 | −0,0002 [−0,0013; +0,0008] (890) |
| **Todas** | | −0,0000 [−0,0007; +0,0007] (4.112) |

- **La Bundesliga cumple la regla**: es la única de las 5 grandes en la que la posesión añade algo encima de los tiros.
- Cautela: la mejora en desarrollo es muy pequeña (+0,0002) y se han mirado 5 ligas, así que puede ser azar. Por eso
  no cambia nada en producción: pasa a ⚪ solo en la Bundesliga y se propone una **sombra prospectiva solo en la
  Bundesliga** (posesión encima de los tiros) durante 2026/27, con su propio protocolo. En las otras 4 ligas, ❌ firme.

### 7. Calidad del once (04/12/2026) — ❌ **firme**
`python -m kalshi_lineup.calidad_once --por-liga` (residuo del Elo de cada titular, encima de los tiros).

| Liga | Desarrollo | Confirmación 2024/25+ (IC95 %) |
|---|---|---|
| Premier | +0,0002 | +0,0001 [−0,0010; +0,0011] (890) |
| LaLiga | +0,0004 | +0,0002 [−0,0009; +0,0011] (901) |
| Ligue 1 | +0,0007 | −0,0002 [−0,0017; +0,0011] (719) |
| Bundesliga | +0,0001 | +0,0006 [−0,0006; +0,0019] (711) |
| Serie A | −0,0008 | −0,0013 [−0,0024; −0,0003] (890) |
| **Todas** | | −0,0002 [−0,0007; +0,0004] (4.111) |

Ninguna liga cumple la regla (en Serie A empeora con IC < 0); el conjunto queda en +0,0004 como mucho.

### 8. Empate por liga (04/12/2026) — ❌ **firme**
`python -m kalshi_intl.empates --por-liga` (ajuste del empate por liga, 20 ligas del grupo `ligas`).
Ninguna de las 20 cumple la regla. Las únicas positivas en las dos etapas tienen IC muy anchos: Serie B
(+0,0035 → +0,0036 [−0,0015; +0,0089], 920 partidos), Liga Profesional Argentina (+0,0003 → +0,0013 [−0,0006; +0,0033])
y Ligue 1 (−0,0001 → +0,0002). El conjunto: +0,0000 [−0,0004; +0,0004] → muy por debajo de +0,002.

### 9. Tiros en selecciones y copas europeas (04/12/2026) — ❌ **firme en selecciones**, ⚪ en copas (sin cambios)
`python -m kalshi_intl.tiros_grupos --por-liga`.

| Competición | Desarrollo | Confirmación 2024/25+ (IC95 %) |
|---|---|---|
| Amistosos | −0,0012 (1.007) | −0,0008 [−0,0032; +0,0017] (704) |
| Nations League | +0,0002 (170) | −0,0022 [−0,0052; +0,0006] (344) |
| Eliminatorias UEFA | +0,0010 (183) | +0,0033 [−0,0019; +0,0093] (204) |
| Mundial | −0,0025 (64) | −0,0012 [−0,0075; +0,0054] (104) |
| Eliminatorias CONMEBOL | −0,0070 (89) | −0,0000 (60, muy pocos) |
| **Selecciones, todas** | | −0,0005 [−0,0021; +0,0011] |
| Champions | +0,0000 (375) | −0,0050 [−0,0109; +0,0008] (468) |
| Europa League | +0,0014 (421) | +0,0007 [−0,0043; +0,0056] (468) |
| Conference | +0,0099 (423) | +0,0019 [−0,0036; +0,0084] (378) |
| **Copas, todas** | | −0,0010 [−0,0047; +0,0024] |

- Selecciones: ninguna competición cumple la regla y el conjunto queda en +0,0011 como mucho → ❌ firme. Las
  eliminatorias UEFA son positivas en las dos etapas, pero con solo 204 partidos y un IC muy ancho.
- Copas europeas: ya eran ⚪ (IC superior +0,0024 > +0,002) y siguen así; ninguna copa cumple la regla.

## Resumen
| Factor | Antes | Después del desglose |
|---|---|---|
| Árbitro | ❌ provisional | ❌ firme (LaLiga-goles: curiosidad, IDEAS 26) |
| Suspensiones | ❌ provisional | ❌ firme |
| Localía reciente | ❌ provisional | ❌ firme |
| Elo por liga | ❌ provisional | ❌ firme por la regla; prueba nueva solo en LaLiga, Ligue 1 y Serie A (IDEAS 27) |
| Córners, faltas, tarjetas | ❌ provisional | ❌ firme (+0,0019 de techo, por poco) |
| Posesión | ❌ provisional | **⚪ en la Bundesliga** (sombra prospectiva, IDEAS 28); ❌ en las demás |
| Calidad del once | ❌ provisional | ❌ firme |
| Empate por liga | ❌ provisional | ❌ firme |
| Tiros en selecciones | ❌ provisional | ❌ firme |

Nada de esto cambia la producción. Lo único nuevo para probar en sombra: posesión en la Bundesliga y Elo propio por
liga en LaLiga, Ligue 1 y Serie A (cada uno necesitará su protocolo antes de empezar).
