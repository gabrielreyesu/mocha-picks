# Altitud de la sede en Sudamérica (y Liga MX) — protocolo pre-registrado (09/12/2026)

IDEAS.md n.º 29. En la prueba de viajes (`VIAJES_FUTBOL_RESEARCH.md`) las eliminatorias CONMEBOL mejoraron mucho
(+0,046 con 60 partidos), probablemente porque el viaje capta la **altitud** (La Paz, Quito, Bogotá). Aquí se mide la
altitud directamente. Escrito antes de calcular ninguna variable ni ver resultados.

## Datos (sin fugas)
- Selecciones: `load_group("selecciones")` (incluye eliminatorias CONMEBOL y Copa América).
- Clubes: `load_group("ligas")` (incluye Libertadores, Sudamericana, Liga MX y, como contexto, las ligas de Brasil,
  Argentina, Colombia y Chile).
- Ciudad de la sede: `kalshi_intl/sede.py` (`venue_city`, dirección del estadio en ESPN, conocida antes del partido).
- Altitud de cada ciudad: tabla fija en `kalshi_intl/altitud.py` (metros sobre el nivel del mar, valores públicos
  redondeados; precisión ±50 m, de sobra para separar 0 m de 2.800 m). Ciudad que no está en la tabla: sin dato.
- Ciudad de cada equipo: la ciudad donde **más veces jugó como local ANTES de ese partido** (moda acumulada, solo con
  partidos anteriores). Sin partidos anteriores como local: sin dato. Si la ciudad del equipo no está en la tabla se
  toma 0 m (la tabla incluye todas las ciudades altas de las regiones estudiadas; aclaración escrita con el código,
  antes de ejecutar).

## Variable (por partido, del local menos el visitante)
- `altitud` = (subida del visitante − subida del local) / 1000, con subida = max(0, altitud de la sede − altitud de
  la ciudad del equipo). Es la «sorpresa de altura» que sufre cada equipo; casi siempre la sufre el visitante.
- Si falta la altitud de la sede, vale 0 en ese partido. Si falta la ciudad de un equipo, su subida cuenta como 0.
- Se informa la cobertura (porcentaje de partidos objetivo con altitud de sede conocida).

## Diseño
- Base: modelo de producción del grupo (`IntlEngine` + `walk_forward(first_year=2020, et_as_draw=True)`).
- Variante: las mismas variables + `altitud`.
- Desarrollo 2021/22–2023/24; **confirmación 2024/25+**. Log loss con IC95 % por bootstrap pareado por fecha,
  Brier, ECE y acierto.
- **Conjuntos principales** (donde se juzga la hipótesis):
  1. Selecciones CONMEBOL: eliminatorias CONMEBOL + Copa América.
  2. Copas CONMEBOL de clubes: Libertadores + Sudamericana (modelo crudo, antes de la recalibración de copas).
- Secundario (descriptivo, no decide nada): Liga MX (Toluca, Pachuca, Ciudad de México, Puebla) y el resto de
  competiciones objetivo de cada grupo, con el desglose de `DESGLOSE_LIGAS.md`.
- Contraste con el viaje (descriptivo): en selecciones CONMEBOL, modelo + `viaje` + `husos` frente a modelo +
  `altitud` + `viaje` + `husos`, para ver si la altitud explica lo que captaba el viaje.
- Frente al mercado (descriptivo): casas recalibradas (cuotas de ESPN) frente a casas + `altitud`, en cada conjunto
  principal, por temporadas hacia delante.

## Criterio (por conjunto principal)
- ✅ pasa a **sombra** si en confirmación hay ≥ 100 partidos, el IC95 % inferior es > 0, la media de desarrollo es
  > 0 y el ECE no empeora más de 0,005. (Más estricto que en viajes: allí el efecto en desarrollo fue nulo y se pidió
  cautela.)
- ❌ solo con ≥ 300 partidos en confirmación e IC95 % superior < +0,002.
- Si no, ⚪ no concluyente (se repetirá con más partidos).
- Nada pasa a producción sin autorización del dueño. Se informa el resultado sea cual sea.

## Resultados
(pendiente)
