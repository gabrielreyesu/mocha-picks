# Sede real en fútbol internacional (issue #138)

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 04/12/2026)

**Problema.** ESPN no envía el indicador de campo neutral (`neutralSite`) en fútbol. En la caché de `kalshi_intl`
todos los partidos figuran como «no neutrales», también los del Mundial, la Eurocopa y la Copa América. Así, el
modelo da la ventaja de local (Elo +80 en selecciones, +65 en clubes) al equipo que ESPN lista primero, aunque se
juegue en otro país (ej.: Gales–Irán en Doha, Mundial 2022). Esa ventaja falsa entra también en la actualización
del Elo.

**Dato nuevo.** ESPN sí envía el país de la sede (`venue.address.country`). Se descarga con `kalshi_intl/sede.py`
(caché propia en `data/intl_venue/`). Cobertura medida antes de evaluar nada (solo cuenta de datos):
- copas europeas: 91–100% de los partidos objetivo con sede según el año (≥ 99% desde 2020);
- selecciones: 47–65% hasta 2019, 60–83% en 2020–2024, 91% en 2025 y 98% en 2026.

**País habitual de cada equipo (regla fija).**
- Nombres de país de las sedes normalizados a como ESPN escribe las selecciones (alias fijos): USA→United States,
  China PR→China, Bosnia and Herzegovina→Bosnia-Herzegovina, Cape Verde Islands→Cape Verde, Comoros Islands→Comoros,
  Macao→Macau, St Kitts and Nevis→St. Kitts and Nevis, St Lucia→St. Lucia, Korea Republic→South Korea.
- Selecciones: su propio nombre si aparece como país de sede (ya normalizado). Si no, como en clubes.
- Clubes (y selecciones sin nombre de país reconocible): el país de sede más frecuente en sus partidos como local,
  con al menos 3 partidos con sede conocida.
- Es un dato fijo del equipo (dónde está su estadio), no un resultado.

**Sede de cada partido (variable).**
- +1 si el local juega en su país (lo de hoy);
- −1 si el que juega en su país es el visitante;
- 0 si ninguno de los dos (sede neutral);
- si no se conoce la sede o el país del local: +1 (lo de hoy).

**Variante (una sola, sin elegir).** El motor Elo usa ventaja de local × sede (+hfa, −hfa o 0) al predecir y al
actualizar, y la variable `neutral` del modelo de goles vale 1 cuando la sede es 0. Todo lo demás igual que en
producción (`GROUP_FEATURES`, `CONFIGS`).

**Comparación.** Producción frente a la variante, mismo walk-forward por temporada que `kalshi_intl/tiros_grupos.py`
(`first_year=2020`, partidos a 90': prórroga o penales = empate).

**Grupos.** `selecciones` (principal: es donde hay sedes neutrales) y `clubes` (solo finales neutrales; se espera
efecto casi nulo). Cada uno por separado.

**Ventanas.** Desarrollo 2021/22–2023/24 (solo para mirar). Confirmación **una sola vez**: 2024/25 en adelante (incluye
Eurocopa y Copa América 2024 y el Mundial 2026).

**Criterio (cada grupo por separado).**
- Pasa si, en confirmación, el IC95% de la mejora de log loss (bootstrap pareado por fecha) es > 0 y el ECE no
  empeora más de 0,005.
- Descriptivo:
  - la misma comparación solo en partidos que la variable marca como neutrales o con el visitante en casa;
  - la brecha con las casas (cuotas de ESPN en caché), antes y después.
- Como corrige un dato de entrada erróneo (no añade un factor nuevo), si pasa se pide autorización al dueño para
  llevarlo a producción. Si el dueño lo prefiere, va primero a la sombra.

Si no pasa, se documenta como resultado negativo en `FACTORES.md` y producción no cambia.

## Resultados

Una sola ejecución (04/12/2026), `python -m kalshi_intl.sede`.

**Cuántos partidos cambian (confirmación).**
- Selecciones: 343 de 1.441 (24%) quedan en sede neutral y 8 con el visitante en casa. Son sobre todo amistosos en
  terceros países, el Mundial 2026, la Eurocopa 2024 y la Copa América 2024.
- Copas europeas: 50 de 1.314 (4%) quedan en sede neutral y 3 con el visitante en casa. Son las finales y los clubes que
  juegan como locales fuera de su país (Ucrania, Israel…).

| Grupo | Ventana | n | Mejora log loss | IC95% | ECE base → sede | Acierto base → sede |
|---|---|---|---|---|---|---|
| Selecciones | Desarrollo | 1.825 | +0,0032 | [−0,0009; +0,0074] | 0,041 → 0,033 | 57,0% → 57,5% |
| **Selecciones** | **Confirmación** | 1.441 | **+0,0050** | **[+0,0001; +0,0097]** | 0,020 → 0,022 | 57,6% → 57,7% |
| Selecciones, solo partidos que cambian | Confirmación | 351 | +0,0143 | [−0,0029; +0,0328] | 0,089 → 0,049 | 50,7% → 52,1% |
| Copas europeas | Desarrollo | 1.219 | −0,0003 | [−0,0037; +0,0028] | 0,027 → 0,026 | 52,7% → 52,8% |
| **Copas europeas** | **Confirmación** | 1.314 | **+0,0017** | [−0,0020; +0,0052] | 0,039 → 0,037 | 55,6% → 55,6% |
| Copas europeas, solo partidos que cambian | Confirmación | 53 | +0,0431 | [−0,0428; +0,1257] | 0,138 → 0,116 | 62,3% → 60,4% |

Por competición (selecciones, confirmación):
- amistosos +0,0087 [+0,0008; +0,0168];
- Nations League −0,0040 [−0,0118; +0,0036];
- Mundial 2026 −0,0006 [−0,0264; +0,0260];
- Eliminatorias UEFA +0,0023 [−0,0061; +0,0102].

**Brecha con las casas (confirmación, log loss del modelo menos el de las casas):**
- Selecciones (n = 1.157): de 0,0550 a **0,0509 (−7,5%)**.
- Copas europeas (n = 1.305): de 0,0294 a 0,0280 (−4,7%).

**Veredicto.**
- **Selecciones: ✅ pasa.** El IC95% es > 0 y el ECE sube 0,002, dentro del margen de 0,005. Corrige un dato
  erróneo y es la corrección que más ha reducido la brecha de selecciones hasta ahora. Se pide autorización al dueño
  para llevarlo a producción.
- **Copas europeas: ⚪ no concluyente.** La mejora es positiva pero el IC95% incluye el 0, porque solo cambia el 4% de
  los partidos. Producción no cambia, como dice el protocolo. Se repetirá cuando haya más finales y partidos en sede
  neutral.

**Para producción (si el dueño lo autoriza).**
1. `kalshi_intl/data.py::_parse` debe guardar el país de la sede.
2. El motor debe usar la sede (+1/0/−1) en vez de `neutral`.
3. Hay que regenerar la caché de selecciones una vez, porque los meses cerrados no se vuelven a descargar.
