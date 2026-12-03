# Recalibrar el modelo propio en selecciones y copas europeas (issue #103)

## Diagnóstico (descriptivo, antes del protocolo)

Modelo de cada grupo (`kalshi_intl`, walk-forward desde 2021/22) frente a las casas, en los partidos con cuotas:

| Grupo | n | Modelo | Casas | Brecha |
|---|---|---|---|---|
| Copas europeas (`clubes`) | 2.241 | 0,958 | 0,923 | 0,035 |
| Selecciones | 2.543 | 0,904 | 0,840 | 0,064 |

**Selecciones.** El modelo está **demasiado seguro**: agrupando por la probabilidad que el propio modelo da al
favorito, gana menos de lo que dice.

| El modelo da al favorito | n | Modelo | Gana de verdad |
|---|---|---|---|
| 60–75% | 623 | 0,670 | 0,621 |
| 75–90% | 403 | 0,820 | 0,759 |

Los amistosos son el 61% de la brecha de selecciones (0,098 por partido).

**Copas europeas.** El 83% de la brecha está en Europa League y Conference League (0,047–0,048 por partido, frente a
0,015 en Champions). Por tramos del propio modelo, la calibración es razonable, aunque se queda algo corto en el tramo
del 60–75% (0,664 frente a 0,713 real).

**Precedente.** La misma recalibración sin fugas ya funcionó en Libertadores y Sudamericana (`conmebol_cal.py`,
`NUEVAS_LIGAS.md`): el ECE bajó de 0,052 a 0,016.

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 03/12/2026)

**Recalibración (fijada, la de producción en CONMEBOL).** `p_c ∝ exp(a_c + T · log p_c)`, con `a_H = 0` y 3
parámetros (`fit_cal` y `apply_cal` de `kalshi_intl/ligas.py`).

**Sin fugas.**
- Para cada temporada de prueba, los parámetros se ajustan solo con las predicciones fuera de muestra de las temporadas
  **anteriores** del mismo grupo, en sus competiciones objetivo.
- Esas predicciones salen de `walk_forward(first_year=2018)`.
- Hacen falta al menos 300 partidos anteriores; si no, esa temporada no se recalibra.

**Variantes.**
- **A (decide):** un solo calibrador por grupo.
- **B (descriptiva, solo selecciones):** dos calibradores, uno para amistosos y otro para partidos oficiales.

**Ventanas.** Desarrollo 2021/22–2023/24 (solo para mirar). Confirmación **una sola vez**: 2024/25 en adelante.

**Criterio (cada grupo por separado).**
- Pasa si, en confirmación, el IC95% de la mejora de log loss frente al modelo sin recalibrar (bootstrap pareado por
  fecha) es > 0 y el ECE no empeora más de 0,005.
- Si pasa, se guarda el calibrador del grupo y se propone al dueño activarlo. Es el mismo tipo de cambio que ya se hizo
  en CONMEBOL: solo cambia la probabilidad del modelo propio. Sin su autorización no cambia nada en la página.
- **Brecha** con las casas en confirmación, antes y después.
- Descriptivo: brecha por competición, Brier y acierto.
