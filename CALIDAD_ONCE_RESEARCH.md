# Calidad del once en el modelo propio de las 5 grandes (idea 24, «quién juega»; issue #99)

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 02/12/2026)

**Contexto.**
- Tres fuentes de estadísticas de partido miden lo mismo (dominio del juego) y no cierran más la brecha
  (`ESTADISTICAS_RESEARCH.md`, `POSESION_RESEARCH.md`).
- La otra información que tienen las casas es **quién juega**.
- La continuidad del once (`XI_LIGAS_RESEARCH.md`) solo miraba si salían los habituales, sin saber si los que faltan
  son buenos o no. Quedó en +0,0011 sin confirmar.
- Aquí se mide la **calidad** de los titulares.

**Valoración de cada jugador (fijada).**
- En cada partido terminado, el residuo del equipo es resultado − esperado por el Elo:
  - resultado: 1 si gana, 0,5 si empata, 0 si pierde;
  - esperado: el del Elo antes del partido, con la localía incluida, de `IntlEngine`.
- Cada titular acumula el residuo de su equipo con decaimiento de 0,97 por titularidad.
- Su valoración es la suma decaída / (peso decaído + 8): se encoge hacia 0 con un peso de 8 partidos.
- Un jugador sin historial vale 0.
- Se actualiza solo después de que terminan todos los partidos del día. La valoración usada en un partido nunca incluye
  ese partido.

**Variable (una sola, fijada).**
- `xi_q` = desviación del local − desviación del visitante.
- Desviación de un equipo = media de la valoración de los 11 titulares de hoy − media de las mismas valoraciones
  (actuales) en los 10 onces anteriores del equipo.
- Con menos de 3 onces previos del equipo, el valor es 0.
- Es decir: ¿salen hoy mejores o peores jugadores de lo habitual?

**Descriptiva (no decide).** `xi_q_abs` = media de la valoración de los titulares del local − la del visitante.

**Modelo y datos.**
- Grupo `ligas` (`IntlEngine`, `GROUP_FEATURES["ligas"]`, `et_as_draw=True`), evaluado en las 5 grandes, igual que
  `XI_LIGAS_RESEARCH.md`.
- Onces oficiales de los resúmenes de ESPN desde 2020-07 (caché en `data/intl_box/`).
- Como los tiros ya están en sombra, la comparación principal es **base + tiros (variante B) + `xi_q` frente a base +
  tiros**.

**Ventanas.** Desarrollo 2021/22–2023/24 (solo para mirar). Confirmación **una sola vez**: 2024/25 en adelante.

**Criterio.**
- Pasa si, en confirmación, el IC95% de la mejora de log loss (bootstrap pareado por fecha) es > 0 y el ECE no empeora
  más de 0,005. Si pasa, entra **solo en sombra**. Para llegar a producción hacen falta n ≥ 300 en sombra y la
  autorización del dueño.
- **Brecha** con las casas en confirmación: casas, base, base + tiros y base + tiros + `xi_q`.
- Descriptivo:
  - casas recalibradas + `xi_q` frente a casas recalibradas;
  - base + `xi_q` sin tiros;
  - la variante `xi_q_abs`;
  - Brier y acierto.

Si no pasa, se documenta como resultado negativo en `FACTORES.md`.
