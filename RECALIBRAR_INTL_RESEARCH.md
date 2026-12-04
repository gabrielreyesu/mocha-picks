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

## Resultados

Una sola ejecución (03/12/2026), `python -m kalshi_intl.recalibrar`.

| Grupo | Ventana | n | Mejora log loss | IC95% por fecha | ECE modelo → recalibrado |
|---|---|---|---|---|---|
| Copas europeas | Desarrollo | 1.219 | −0,0002 | [−0,0028; +0,0021] | 0,027 → 0,031 |
| **Copas europeas** | **Confirmación** | 1.314 | **+0,0025** | **[+0,0004; +0,0044]** ✅ | 0,039 → 0,026 |
| Selecciones | Desarrollo | 1.825 | +0,0037 | [−0,0016; +0,0090] | 0,041 → 0,022 |
| **Selecciones** | **Confirmación** | 1.441 | **+0,0004** | [−0,0050; +0,0057] ❌ | 0,020 → 0,022 |
| Selecciones, variante B (amistosos aparte) | Confirmación | 1.441 | +0,0015 | [−0,0050; +0,0078] | — |

**Brecha con las casas en confirmación:**
- **Copas europeas** (n = 1.305): casas 0,9237; modelo 0,9531 → recalibrado 0,9505. La brecha baja de 0,029 a
  0,027 (−9%).
  - Champions: de 0,013 a 0,009.
  - Europa League: de 0,036 a 0,035.
  - Conference League: de 0,042 a 0,040.
- **Selecciones** (n = 1.157): casas 0,8334; modelo 0,8884 → recalibrado 0,8914 (sube algo). Mejora en eliminatorias
  CONMEBOL y empeora en Mundial y Nations League.

Acierto: copas 55,6% → 55,8%; selecciones 57,6% en los dos.

**Conclusión.**
- **Copas europeas: pasa el criterio pre-registrado.**
  - El calibrador final (T = 1,08) hace al modelo un poco **más seguro**, no menos: en copas se quedaba corto.
  - **Cautela:** en desarrollo no mejoró (−0,0002). La mejora aparece solo en las dos últimas temporadas, cuando el
    ECE del modelo empeoró (0,039).
  - Es un cambio pequeño (+0,0025) que solo toca la probabilidad del modelo propio.
  - **Se propone al dueño** activarlo en el grupo `clubes`, igual que se hizo en CONMEBOL. Sin su autorización no
    cambia nada.
- **Selecciones: no pasa.** El exceso de seguridad que se veía en el diagnóstico era sobre todo de temporadas
  anteriores (2021/22–2023/24). En confirmación el modelo ya estaba bien calibrado (ECE 0,020), y recalibrar no ayuda.
  La brecha de selecciones (0,055) es otra vez información: amistosos con plantillas cambiadas y quién juega.

## Activación (04/12/2026)
El dueño dio autorización general («tienes autorización para todo»). Se activa en un PR aparte:
- `kalshi_intl/clubes_calibration.json` guarda el calibrador final (`param_produccion` de `reports/recalibrar_intl.json`).
- `kalshi_intl.ligas.recalibrate` aplica también ese archivo, y `kalshi_intl/cli.py` lo usa en el grupo `clubes`.
- Solo cambia el 1X2 del modelo propio en Champions, Europa y Conference League; goles, casas y Kalshi no cambian.
- Seguimiento: la brecha del deporte `club` en `predictions/final_shadow_scoreboard.json`. Si en 200 partidos nuevos no
  mejora frente a la etapa anterior, se desactiva borrando el archivo del calibrador.

