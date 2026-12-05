# Viajes y husos horarios en copas europeas y selecciones — protocolo pre-registrado (05/12/2026)

IDEAS.md n.º 13. En NBA/NFL el viaje ya se probó (TRAVEL_RESEARCH.md); en fútbol internacional no. Las distancias son
mucho mayores (Champions con equipos de Kazajistán o Azerbaiyán; eliminatorias en otros continentes), así que puede
pesar más. Escrito antes de calcular ninguna variable ni ver resultados.

## Datos (sin fugas)
- Partidos de `load_group("clubes")` (Champions, Europa League, Conference) y `load_group("selecciones")`.
- País de la sede: `kalshi_intl/sede.py` (dirección del estadio en ESPN, conocida antes del partido).
- País de cada equipo: `home_countries` (donde juega como local al menos 3 veces con partidos ANTERIORES… en la
  práctica, el país donde más juega como local; para selecciones, su propio país).
- Coordenadas: una ciudad de referencia por país (capital o ciudad futbolística principal), tabla fija en
  `kalshi_intl/viajes.py`. Precisión ~100-300 km: suficiente para separar viajes cortos de largos.

## Variables (por partido, desde el punto de vista del local menos el visitante)
- `viaje` = log(1 + km_visitante/100) − log(1 + km_local/100), con km = distancia del país del equipo a la sede
  (0 si juega en su país).
- `husos` = (|Δlongitud visitante| − |Δlongitud local|) / 15, en horas aproximadas de diferencia horaria.
- Equipo sin país conocido: su distancia cuenta como 0 (no se inventa).

## Diseño
- Base: modelo de producción del grupo (`IntlEngine` + `walk_forward(first_year=2020, et_as_draw=True)`).
- Variante: las mismas variables + `viaje` + `husos`.
- Desarrollo 2021/22–2023/24; **confirmación 2024/25+**. Log loss con IC95 % por bootstrap pareado por fecha,
  Brier, ECE y acierto. Desglose por competición con la regla de `DESGLOSE_LIGAS.md`.
- Frente al mercado (descriptivo): casas recalibradas (cuotas de ESPN) frente a casas + `viaje` + `husos`.

## Criterio
- ✅ pasa a **sombra** si en confirmación el IC95 % inferior es > 0 y el ECE no empeora más de 0,005.
- ❌ solo con ≥ 300 partidos en confirmación, IC95 % superior < +0,002 y ninguna competición que cumpla la regla del
  desglose. Si no, ⚪ no concluyente.
- Se informa el resultado sea cual sea.

## Resultados
_(pendiente)_
