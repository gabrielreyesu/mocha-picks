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
`python -m kalshi_intl.viajes` (05/12/2026). País conocido del 98,7 % de los equipos en ambos grupos.

### Copas europeas (clubes) — ✅ **pasa el criterio → sombra** (con cautela)
| | Desarrollo 2021/22–2023/24 | **Confirmación 2024/25+** |
|---|---|---|
| Partidos | 1.219 | 1.314 |
| Mejora de log loss (IC95 %) | −0,0004 [−0,0017; +0,0009] | **+0,0024 [+0,0006; +0,0041]** |
| ECE base → con viaje | 0,0267 → 0,0263 | 0,0386 → 0,0389 |
| Brier | 0,5797 → 0,5801 | 0,5652 → 0,5634 |
| Acierto | 52,7 % → 52,7 % | 55,6 % → 55,9 % |

- Por competición (confirmación): Champions +0,0011 [−0,0011; +0,0033], Europa League +0,0021 [−0,0016; +0,0055],
  Conference **+0,0045 [+0,0006; +0,0078]** (la que más viajes largos tiene). Ninguna cumple la regla del desglose
  porque en desarrollo eran ≈ 0 o negativas.
- **Brecha con las casas** (1.305 partidos): 0,0294 → **0,0269** (−8,5 %). Acerca el modelo propio al mercado.
- **Frente al mercado no aporta**: añadir el viaje a las casas empeora, −0,0043 [−0,0083; −0,0006]. Las casas ya
  descuentan el viaje (igual que en NBA/NFL).
- Cautela: en desarrollo el efecto fue nulo. Cumple el criterio pre-registrado, que mira la confirmación, pero puede
  ser en parte suerte. Por eso va a **sombra prospectiva** y no a producción: se compara en partidos futuros y solo se
  propone al dueño si se mantiene.

### Selecciones — ⚪ **no concluyente**
- Confirmación −0,0016 [−0,0065; +0,0037] (1.441 partidos), desarrollo −0,0017; el ECE empeora (0,020 → 0,029).
- El IC superior (+0,0037) pasa de +0,002, así que no se puede marcar ❌.
- **Eliminatorias CONMEBOL**: muy positivo en las dos etapas (+0,025 en desarrollo y **+0,046 [+0,029; +0,064]** en
  confirmación), pero con solo 60 partidos en confirmación (la regla pide ≥ 100). Lo más probable es que el viaje esté
  captando la **altitud** (La Paz, Quito, Bogotá): se anota como idea nueva en `IDEAS.md`.


## Sombra prospectiva de copas europeas — protocolo (09/12/2026, escrito antes de registrar ningún partido)
- **Qué se registra:** una vez al día (`.github/workflows/sede_shadow.yml`, módulo `kalshi_intl/sombra_sede.py`, prueba `viaje`), para cada partido de Champions,
  Europa League y Conference que empiece en las próximas 36 h y aún no esté en el registro:
  - `p_base`: modelo de producción del grupo `clubes` entrenado con todos los partidos terminados;
  - `p_viaje`: el mismo modelo + `viaje` + `husos`.
  - Se guarda en `predictions/sede_shadow.csv` (una fila por partido, con la hora del registro). Solo vale un
    registro hecho antes del inicio.
- **Cómo se puntúa:** 1X2 a 90 minutos (prórroga y penales cuentan como empate), en
  `predictions/sede_shadow_scoreboard.json`. Log loss, acierto e IC95 % de la mejora por bootstrap pareado por fecha.
- **Regla:** se propone al dueño solo con ≥ 200 partidos, el IC95 % inferior de la mejora > 0 y el ECE sin empeorar
  más de 0,005. Con ≥ 200 partidos y el IC superior < +0,002 se descarta (❌). Si no, se sigue registrando.
- No cambia `intl_registry.csv`, las probabilidades publicadas ni la página.
