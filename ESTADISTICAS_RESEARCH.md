# Córners, faltas, tarjetas y goles al descanso en el modelo propio (idea 23, issue #95)

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 02/12/2026)

**Contexto.** Retocar el modelo de las 5 grandes ligas no mueve la brecha con las casas: Elo por liga, localía, empates y
aprender de las cuotas salieron negativos. Lo único que la movió fue información nueva, los tiros (−30%,
`TIROS5_RESEARCH.md`). Los mismos CSV de football-data.co.uk traen otras estadísticas de cada partido que el modelo no
usa. ¿Dan una señal nueva, además de los tiros?

**Variables (fijadas, una sola variante, sin elegir).** Para cada equipo, promedio exponencial de lo que hace y de lo
que le hacen, con la misma receta que los tiros:
- media vida de 8 partidos;
- solo partidos de días anteriores;
- 50% hacia la media de la liga al cambiar de temporada;
- valor inicial: la media de la liga.

Cada variable es (a favor − en contra del local) − (a favor − en contra del visitante):
1. `cor_diff`: córners (HC/AC), dominio territorial.
2. `foul_diff`: faltas cometidas (HF/AF).
3. `card_diff`: tarjetas, amarilla = 1 y roja = 2 (HY/AY, HR/AR).
4. `ht_diff`: goles al descanso (HTHG/HTAG).

Si un partido no tiene alguno de esos datos, no actualiza ninguna de las cuatro.

**Comparación principal.** Los tiros ya están en sombra, así que la pregunta es si estas variables suman **encima de
ellos**: `Soccer1X2` con `NUM_1X2 + tiros + las 4` frente a `Soccer1X2` con `NUM_1X2 + tiros`. Se usa el walk-forward
por temporada de `kalshi_soccer`, con datos desde 2015/16.

**Ventanas.** Desarrollo 2021/22–2023/24 (solo para mirar). Confirmación **una sola vez**: 2024/25 en adelante.

**Criterio.**
- Pasa si, en confirmación, el IC95% de la mejora de log loss (bootstrap pareado por fecha) es > 0 y el ECE no empeora
  más de 0,005. Si pasa, entra **solo en sombra**, junto a los tiros. Para llegar a producción hacen falta n ≥ 300 en
  sombra y la autorización del dueño.
- **Brecha** con las casas en confirmación: casas, modelo, modelo + tiros y modelo + tiros + las 4.
- Descriptivo:
  - modelo + las 4 sin tiros frente al modelo;
  - casas recalibradas + tiros + las 4 frente a casas recalibradas + tiros (misma receta que `TIROS5_RESEARCH.md`);
  - Brier y acierto.

Si no pasa, se documenta como resultado negativo en `FACTORES.md`.

## Resultados

Una sola ejecución (02/12/2026), `python -m kalshi_soccer.estadisticas`. Cobertura: 100% de los partidos tienen las
cuatro estadísticas.

| Comparación | Ventana | n | Mejora log loss | IC95% por fecha |
|---|---|---|---|---|
| Modelo + tiros + las 4 frente a modelo + tiros | Desarrollo | 5.404 | −0,0001 | [−0,0015; +0,0014] |
| **Modelo + tiros + las 4 frente a modelo + tiros** | **Confirmación** | 4.100 | **+0,0006** | [−0,0008; +0,0019] ❌ |
| (descriptivo) modelo + las 4, sin tiros, frente al modelo | Desarrollo | 5.404 | +0,0032 | [+0,0002; +0,0062] |
| (descriptivo) modelo + las 4, sin tiros, frente al modelo | Confirmación | 4.100 | +0,0047 | [+0,0016; +0,0077] |
| (descriptivo) casas + tiros + las 4 frente a casas + tiros | Confirmación | 4.100 | +0,0001 | [−0,0006; +0,0007] |

Confirmación (2024/25 en adelante):

| Modelo | Log loss | Brier | ECE | Acierto |
|---|---|---|---|---|
| Casas (sin margen) | **0,9671** | — | — | — |
| Modelo | 0,9899 | 0,590 | 0,012 | 52,4% |
| Modelo + las 4 | 0,9852 | 0,587 | 0,013 | 52,9% |
| Modelo + tiros (en sombra) | 0,9830 | 0,585 | 0,014 | 53,4% |
| Modelo + tiros + las 4 | 0,9824 | 0,585 | 0,014 | 53,1% |

**Brecha con las casas:** modelo 0,0227 → modelo + tiros 0,0158 → modelo + tiros + las 4 0,0153. Las cuatro variables
nuevas casi no la mueven una vez que están los tiros.

**Conclusión (resultado negativo).** Por sí solas, las cuatro estadísticas sí mejoran el modelo (+0,0047, IC95% > 0),
pero cuentan casi lo mismo que los tiros: qué equipo domina los partidos. Encima de los tiros no suman nada que se
pueda confirmar. Frente a las casas tampoco aportan. **No entran en sombra**; se mantiene solo la sombra de tiros.

**Lectura para el objetivo del modelo propio.** Los datos de partido de football-data (tiros, córners, faltas,
tarjetas y descanso) ya están exprimidos: cierran un 30% de la brecha, y el resto no se cierra con más estadísticas del
mismo tipo. Lo que falta debe venir de información de otra naturaleza que el mercado sí tiene: quién juega (bajas y
onces con calidad de jugador, no solo continuidad) y la calidad de las ocasiones (goles esperados, xG).
