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
