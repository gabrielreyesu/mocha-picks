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
_(se rellenan tras cada ejecución)_
