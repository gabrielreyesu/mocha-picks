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
`python -m kalshi_intl.altitud` (09/12/2026, commit del código `cb2c83d`, anterior a la ejecución).

### Copas CONMEBOL de clubes (Libertadores + Sudamericana) — ✅ **pasa el criterio → sombra**
Altitud de la sede conocida en el 99,8 % de los partidos; 296 partidos jugados a 1.500 m o más.

| | Desarrollo 2021/22–2023/24 | **Confirmación 2024/25+** |
|---|---|---|
| Partidos | 920 | 696 |
| Mejora de log loss (IC95 %) | +0,0116 [+0,0037; +0,0193] | **+0,0181 [+0,0104; +0,0262]** |
| ECE base → con altitud | 0,0281 → 0,0273 | 0,0652 → **0,0501** |
| Brier | 0,5878 → 0,5810 | 0,6290 → 0,6177 |
| Acierto | 51,5 % → 51,9 % | 45,8 % → 47,6 % |

- Positiva en las dos etapas y en las dos copas por separado; las dos cumplen la regla del desglose:
  - Libertadores: confirmación +0,0176 [+0,0045; +0,0316], 338 partidos (desarrollo +0,0107);
  - Sudamericana: confirmación +0,0186 [+0,0073; +0,0302], 358 partidos (desarrollo +0,0125).
- Es el efecto más grande medido hasta ahora en fútbol de clubes (siete veces el del viaje en copas europeas).
- **Brecha con las casas** (680 partidos con cuotas): 0,0613 → **0,0424** (−31 %). Es el mayor paso hacia cerrar
  la brecha en un solo factor.
- **Frente al mercado no aporta**: casas + altitud −0,0016 [−0,0037; +0,0006]. Las casas ya descuentan la altura.
- Se cuidó la fuga: la ciudad de cada equipo sale solo de sus partidos anteriores como local.

### Selecciones CONMEBOL (eliminatorias + Copa América) — ⚪ **no concluyente** (efecto enorme, pocos partidos)
- Desarrollo +0,034 [+0,002; +0,070] (115 partidos); confirmación **+0,071 [+0,018; +0,134]** con solo 74 partidos
  (la regla pide ≥ 100). Brier 0,662 → 0,627; ECE 0,197 → 0,190.
- La altitud explica gran parte de lo que captaba el viaje: sobre el modelo con viaje, añadir la altitud aún mejora
  +0,052 [+0,012; +0,100] en confirmación, y la altitud sola (+0,071) supera al viaje solo (+0,040).
- Hay cuotas de 189 partidos, demasiado pocos para la prueba frente al mercado.
- Cobertura de la sede 83 %. Se repetirá con las próximas eliminatorias (Mundial 2030).

### Liga MX (secundario) — ⚪ no concluyente
- Confirmación +0,0029 [−0,0027; +0,0084] (842 partidos), desarrollo +0,0005. Muchos equipos mexicanos ya viven en
  altura (Ciudad de México, Toluca, Pachuca, Puebla), así que la «sorpresa de altura» es menor y más repartida.

### Resto de competiciones de selecciones
- Sin efecto, como se esperaba (casi no hay sedes altas): Nations League +0,0004 [−0,0007; +0,0015], eliminatorias
  UEFA −0,0002 [−0,0015; +0,0012], amistosos +0,0022 [−0,0007; +0,0051].

## Siguiente paso
- **Sombra prospectiva** de Libertadores y Sudamericana (sección siguiente). Nada cambia en producción.
- Si la sombra lo confirma, se propondrá al dueño añadir la altitud al modelo de las copas CONMEBOL (con una nueva
  recalibración, porque la actual se ajustó sin la altitud).

## Sombra prospectiva de copas CONMEBOL — protocolo (09/12/2026, escrito antes de registrar ningún partido)
- Mismo mecanismo que la sombra de viajes (`VIAJES_FUTBOL_RESEARCH.md`): `kalshi_intl/sombra_sede.py`, prueba
  `altitud`, una vez al día, partidos de Libertadores y Sudamericana que empiecen en las próximas 36 h.
- `p_base`: modelo del grupo `ligas` entrenado con todos los partidos terminados (sin la recalibración de copas, igual
  que en la prueba); `p_variante`: el mismo + `altitud`. Registro en `predictions/sede_shadow.csv`.
- Puntuación a 90 minutos (prórroga y penales = empate) en `predictions/sede_shadow_scoreboard.json`.
- **Regla:** se propone al dueño con ≥ 200 partidos, IC95 % inferior de la mejora > 0 y ECE sin empeorar más de
  0,005; ❌ con ≥ 200 partidos e IC superior < +0,002; si no, se sigue registrando. Las copas CONMEBOL vuelven en
  febrero, así que el primer recuento útil llegará a mitad de 2027.
