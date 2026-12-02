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

## Resultados

Una sola ejecución (02/12/2026), `python -m kalshi_lineup.calidad_once`. El 98,8% de los partidos evaluados tiene
once válido con historial.

| Comparación | Ventana | n | Mejora log loss | IC95% por fecha |
|---|---|---|---|---|
| Base + tiros + `xi_q` frente a base + tiros | Desarrollo | 5.400 | +0,0001 | [−0,0004; +0,0006] |
| **Base + tiros + `xi_q` frente a base + tiros** | **Confirmación** | 4.109 | **−0,0002** | [−0,0007; +0,0004] ❌ |
| (descriptivo) base + `xi_q`, sin tiros | Confirmación | 4.109 | −0,0001 | [−0,0007; +0,0004] |
| (descriptivo) base + tiros + `xi_q_abs` | Confirmación | 4.109 | +0,0001 | [−0,0002; +0,0004] |
| (descriptivo) casas recalibradas + `xi_q` | Confirmación | 4.078 | +0,0000 | [−0,0006; +0,0006] |

**Brecha con las casas** (confirmación, n = 4.078): casas 0,9666; base 0,9907; base + tiros 0,9855; base + tiros +
`xi_q` 0,9856 (no cambia). ECE 0,018 → 0,014; acierto 52,6% en los dos.

**Conclusión (resultado negativo).** Una valoración de cada jugador según cómo le va al equipo con él de titular no
mejora el modelo: ni la diferencia con los onces habituales ni la calidad absoluta del once. Tampoco frente a las
casas. **No entra en sombra.**

**Lectura.**
- Con solo resultados es muy difícil separar a un jugador de sus compañeros: los titulares de un equipo juegan casi
  siempre juntos, así que el residuo se reparte entre todos y la valoración es sobre todo ruido.
- Las casas saben quién es bueno por otras vías: valor de mercado, estadísticas individuales y seguimiento de
  lesiones.
- Medir «quién juega» bien exigiría una valoración externa de cada jugador con histórico, por ejemplo valor de mercado
  o minutos en selección, y no hay una fuente gratuita y fiable a mano.
- Queda pendiente el xG (Understat).
