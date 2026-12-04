# Probabilidades de líneas de remates y córners (Previa, fase 2; issue #118, parte de #107)

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 04/12/2026)

**Objetivo.** Mostrar en la Previa probabilidades del tipo «más de 9,5 córners: 58%», como las previas de redes
sociales, pero **solo si se demuestra que aciertan**. Si no pasan, la página sigue mostrando solo los valores esperados y
los hábitos, sin probabilidad.

**Mercados (fijados).**
- Córners totales del partido: líneas 8,5 / 9,5 / 10,5.
- Remates totales del partido: líneas 22,5 / 24,5 / 26,5.
- Remates a puerta totales del partido: líneas 7,5 / 8,5 / 9,5.

**Predictor (fijado).**
- μ = el «esperado» que ya muestra la página (`kalshi_nba/estadisticas._exp`):
  - (ataque local + defensa visitante)/2 + (ataque visitante + defensa local)/2;
  - con los últimos 10 partidos de cada equipo en todas las competiciones de clubes;
  - se usan los de local / visitante si hay al menos 4.
- Solo partidos anteriores al inicio.
- μ se recalibra con una recta μ' = a + b·μ.
- La distribución es binomial negativa con media μ' y dispersión r.
- a, b y r se ajustan por máxima verosimilitud **solo con temporadas anteriores** a la evaluada (walk-forward por
  temporada, temporada = julio–junio).

**Referencia que hay que batir.** La frecuencia de cada línea en la misma competición en los 365 días previos, la
«climatología»: lo que diría alguien que solo conoce la media de la liga.

**Datos.**
- Resultados y estadísticas de ESPN (`data/stats/`, 64 competiciones de clubes, desde 2018/19).
- Partidos terminados con córners y remates de los dos equipos.
- Cada equipo con al menos 4 partidos previos con dato.

**Ventanas.** Desarrollo 2019/20–2022/23 (solo para mirar). Confirmación **una sola vez**: 2023/24 en adelante.

**Criterio, por mercado (córners, remates, a puerta).** Pasa si, en confirmación:
1. la mejora media de log loss (las tres líneas) frente a la climatología tiene IC95% > 0 (bootstrap pareado por fecha);
2. el ECE (10 tramos, las tres líneas juntas) es ≤ 0,03.

Si pasa, la página muestra esas probabilidades en la Previa (descriptivas: no entran en ningún pick). Si no pasa, no se
muestran. En los dos casos se documenta aquí y en `FACTORES.md`.

**Limitación conocida.** No hay histórico de cuotas de casas para córners y remates, así que **no se puede comparar con
el mercado**: solo con la climatología. La página lo dirá.

## Resultados

(pendiente; una sola ejecución con `python -m kalshi_nba.lineas`)
