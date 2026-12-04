# NBA: motivación de final de temporada en el modelo propio (issue #105)

## Diagnóstico (descriptivo, antes del protocolo)

Modelo NBA + alineaciones (variante D de `LINEUP_RESEARCH.md`) frente al mercado de cierre, 10.306 partidos fuera de
muestra (2019–2027):
- La brecha baja de 0,023 (modelo solo) a 0,014 (con alineaciones).
- Por tramos del propio modelo está bien calibrado.
- Lo que queda está repartido por temporadas, pero es mayor al principio y sobre todo al **final** de la temporada
  regular:

| Día de la temporada | n | Brecha con alineaciones |
|---|---|---|
| 1–20 | 1.323 | 0,016 |
| 21–45 | 1.618 | 0,017 |
| 46–90 | 2.604 | 0,009 |
| 91–130 | 2.394 | 0,014 |
| 131+ (final y playoffs) | 2.367 | 0,018 |

Al final de la temporada el mercado sabe qué se juega cada equipo: los eliminados piensan en el draft y los ya
clasificados dosifican. Los descansos de las estrellas ya los recoge la variable de alineaciones, porque mira quién
está disponible. Aquí se prueba si queda algo más: el esfuerzo.

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 03/12/2026)

**Clasificación.**
- Se reconstruye en cada fecha con los partidos de temporada regular de días anteriores, por conferencia.
- Partidos que le quedan a un equipo = partidos de la temporada − jugados:
  - 82 partidos en general;
  - 72 en 2020/21;
  - en 2019/20 (temporada cortada) se usan los partidos regulares que acabó jugando cada equipo.
- Se ignoran los desempates.

**Variables (fijadas, una sola variante con las dos).** Solo en temporada regular; en playoffs y play-in valen 0.
1. `elim_diff` = eliminado del local − eliminado del visitante.
   - Eliminado = al menos N rivales de su conferencia tienen ya más victorias de las que él puede alcanzar.
   - N = 10 desde 2020/21 (play-in) y N = 8 antes.
2. `clinch_diff` = clasificado del local − clasificado del visitante.
   - Clasificado = como mucho 5 rivales de su conferencia pueden alcanzar o superar sus victorias actuales, así que
     ya tiene plaza directa entre los 6 primeros.

**Modelo.**
- Base = `LEAGUE_FEATURES["nba"]` + alineaciones (variante D, en sombra).
- Variante = base + `elim_diff` + `clinch_diff`.
- Walk-forward por temporada de `kalshi_lineup.evaluate.run_variants`, mismos partidos.

**Ventanas.** Desarrollo: temporadas 2019–2024 (solo para mirar). Confirmación **una sola vez**: temporadas ≥ 2025.

**Criterio.**
- Pasa si, en confirmación, el IC95% de la mejora de log loss (bootstrap pareado por fecha) es > 0, el Brier no
  empeora y el ECE no empeora más de 0,005. Si pasa, entra **solo en sombra**.
- Descriptivo:
  - solo los partidos con algún equipo eliminado o clasificado;
  - mercado + variables frente a mercado recalibrado;
  - la brecha con el mercado antes y después.

Si no pasa, se documenta como resultado negativo en `FACTORES.md`.

## Resultados

Una sola ejecución (03/12/2026), `python -m kalshi_lineup.nba_motivacion`. Hay 1.493 partidos con algún equipo
eliminado o clasificado.

| Comparación | Ventana | n | Mejora log loss | IC95% por fecha |
|---|---|---|---|---|
| Base + alineación + motivación frente a base + alineación | Desarrollo | 7.413 | −0,0000 | [−0,0006; +0,0006] |
| **Base + alineación + motivación frente a base + alineación** | **Confirmación** | 2.894 | **+0,0001** | [−0,0007; +0,0008] ❌ |
| (descriptivo) solo partidos con algo decidido | Confirmación | 289 | +0,0016 | [−0,0059; +0,0087] |
| (descriptivo) mercado + motivación frente a mercado recalibrado | Confirmación | — | −0,0006 | [−0,0009; −0,0002] (empeora) |

Brier: 0,2051 → 0,2052. ECE: 0,021 → 0,023. Acierto: 67,2% → 67,1%.

**Brecha con el mercado en confirmación** (n = 2.893): mercado 0,5802; modelo con alineaciones 0,5951; con motivación
0,5950. La brecha sigue en 0,015.

**Conclusión (resultado negativo).**
- Saber si un equipo ya está eliminado o clasificado no mejora el modelo propio.
- La dirección es la esperada en los partidos con algo decidido, pero el efecto es demasiado pequeño para
  distinguirlo del azar.
- La parte medible de la motivación (que las estrellas descansan) ya la recoge la variable de alineaciones.
- Frente al mercado empeora: el mercado ya lo tiene en cuenta.
- **No entra en sombra.**
- Se repite lo de las ligas de fútbol (`STAKES_RESEARCH.md`).

**Lectura para el modelo propio NBA.** Con alineaciones, la brecha es de 0,015 y está repartida por toda la
temporada, sin un hueco concreto. El paso más importante ya está en marcha: activar las alineaciones, cuya sombra va
por 148 de 200 con +0,024 [+0,007; +0,038].
