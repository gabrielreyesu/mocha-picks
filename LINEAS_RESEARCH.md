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

Una sola ejecución de la evaluación (04/12/2026), `python -m kalshi_nba.lineas`. Un primer intento se detuvo con un
error de formato de fechas antes de calcular ningún resultado.

Comprobación previa (sin resultados): el «esperado» calculado aquí coincide con el de la página en 75 de 75 casos, con
diferencias ≤ 0,05 por el redondeo de los promedios.

| Mercado | Ventana | n | Mejora log loss frente a climatología | IC95% por fecha | ECE modelo / clima | Brier modelo / clima |
|---|---|---|---|---|---|---|
| Remates | Desarrollo | 32.161 | −0,0340 | [−0,0510; −0,0201] | 0,024 / 0,014 | 0,2241 / 0,2255 |
| **Remates** | **Confirmación** | 37.063 | **+0,0110** | [+0,0091; +0,0131] ✅ | 0,022 / 0,018 | 0,2203 / 0,2259 |
| A puerta | Desarrollo | 32.161 | −0,0048 | [−0,0084; −0,0016] | 0,023 / 0,011 | 0,2297 / 0,2292 |
| **A puerta** | **Confirmación** | 37.063 | **+0,0034** | [+0,0018; +0,0052] ✅ | 0,017 / 0,012 | 0,2303 / 0,2320 |
| Córners | Desarrollo | 32.161 | −0,0704 | [−0,0972; −0,0495] | 0,044 / 0,014 | 0,2448 / 0,2365 |
| **Córners** | **Confirmación** | 37.063 | **−0,0040** | [−0,0057; −0,0023] ❌ | 0,023 / 0,009 | 0,2379 / 0,2363 |

Por línea, en confirmación (probabilidad media prevista frente a frecuencia real):
- Remates: 22,5 → 63,9% / 67,3%; 24,5 → 52,3% / 54,5%; 26,5 → 40,9% / 41,8%.
- A puerta: 7,5 → 60,4% / 62,2%; 8,5 → 48,3% / 50,0%; 9,5 → 36,9% / 38,1%.
- Córners: 8,5 → 59,4% / 62,1%; 9,5 → 49,1% / 50,7%; 10,5 → 39,2% / 39,5%.

**Conclusión.**
- **Remates y remates a puerta pasan.** Sus probabilidades se muestran en la Previa: tarjeta «Líneas · remates»,
  descriptiva, no entra en ningún pick. Parámetros finales, ajustados con todos los datos, en
  `kalshi_nba/lineas_params.json`.
- **Córners no pasa** (resultado negativo). El esperado de córners de los dos equipos no predice mejor que la media de
  la liga: los córners dependen poco de los equipos y mucho del partido. La página no da probabilidades de córners,
  solo el valor esperado y los hábitos.

**Notas.**
- En desarrollo (2019–2023) los tres mercados son peores que la climatología. Esos años tienen muchos partidos sin
  estadísticas (60–70% con dato), así que los promedios de cada equipo son menos fiables. Desde 2024 la cobertura es
  del 81–92%.
- Las probabilidades salen algo bajas en todas las líneas (1–3 puntos). Dentro del ECE pedido, pero conviene
  recalibrar el nivel en una revisión futura.
- No hay comparación con las casas: no tenemos cuotas históricas de remates.

## Segunda prueba: recalibrar el nivel de las líneas de remates (issue #131)

### Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 04/12/2026)

**Motivo.** En la confirmación de la primera prueba, las probabilidades de remates y remates a puerta salieron 1–3
puntos bajas en todas las líneas. La hipótesis: el calibrador (a, b, r) se ajusta con **todas** las temporadas
anteriores, y las de 2018–2023 tienen poca cobertura de estadísticas y menos remates por partido.

**Mercados.** Solo los que pasaron: remates (22,5 / 24,5 / 26,5) y remates a puerta (7,5 / 8,5 / 9,5). Los córners no
se vuelven a probar.

**Variantes (fijadas).** Mismo «esperado» μ y la misma binomial negativa; solo cambia con qué datos se ajusta el calibrador.
- **A (actual):** a, b, r con todas las temporadas anteriores a la evaluada.
- **B (reciente):** a, b, r solo con la temporada anterior a la evaluada.
- **C (reciente + nivel de la liga):** B, más un desplazamiento por competición. δ = media de (real − μ'B) en los
  partidos de esa competición de los 365 días previos al partido (al menos 50); si no hay 50, δ = 0. Media final
  μ'B + δ.

**Ventanas.**
- **Desarrollo:** temporada 2024/25. Solo sirve para elegir entre B y C: gana la de menor log loss medio (las tres
  líneas y los dos mercados juntos).
- **Confirmación (una sola vez):** 2025/26 y 2026/27 hasta hoy. La variante elegida se compara con A.
- **Aviso honesto:** la confirmación se solapa con la de la primera prueba, donde ya se vio que A queda baja en
  conjunto. Lo que no se ha visto es cómo rinden B y C.

**Criterio, por mercado.** La variante elegida sustituye a A si, en confirmación:
1. la mejora de log loss frente a A tiene IC95% > 0 (bootstrap pareado por fecha);
2. su ECE (10 tramos, las tres líneas juntas) no es mayor que el de A;
3. sigue mejor que la climatología (IC95% > 0).

**Si pasa.**
- **B:** los parámetros de producción se ajustan con la última temporada completa (2025/26) y se reajustan cada verano.
- **C:** además, la página calcula δ de cada competición con los partidos de ESPN que ya descarga.

**Si no pasa,** sigue A y se documenta el resultado negativo aquí y en `FACTORES.md`.

### Resultados (una sola ejecución, 04/12/2026, `python -m kalshi_nba.lineas_nivel`)

**Elección en desarrollo (2024/25).** Log loss medio de los dos mercados: B 0,63182, **C 0,63101**. Se elige **C**.

**Confirmación (2025/26 y 2026/27 hasta hoy, 16.732 partidos).** Log loss (menos es mejor) y ECE:

| Mercado | A (actual) | C (reciente + liga) | Climatología | Mejora de C frente a A | Resultado |
|---|---|---|---|---|---|
| **Remates** | 0,62986 · ECE 0,041 | **0,62841 · ECE 0,026** | 0,63988 | **+0,0015 [+0,0001; +0,0028]** | ✅ pasa |
| Remates a puerta | 0,65798 · ECE 0,027 | 0,65688 · ECE 0,025 | 0,65813 | +0,0011 [−0,0003; +0,0027] | ❌ no pasa |

Remates, además, sigue claramente mejor que la climatología: +0,0115 [+0,0083; +0,0146].

Probabilidad media prevista frente a frecuencia real (confirmación):
- **Remates:**
  - 22,5 → A 65,3%, C 67,3%, real 70,2%;
  - 24,5 → A 53,5%, C 55,1%, real 57,7%;
  - 26,5 → A 41,9%, C 42,8%, real 44,9%.
- **A puerta:**
  - 7,5 → A 60,9%, C 61,7%, real 63,9%;
  - 8,5 → A 48,7%, C 49,5%, real 51,5%;
  - 9,5 → A 37,2%, C 38,0%, real 39,3%.

**Conclusión.**
- **Remates: se activa C.**
  - El calibrador se ajusta con la última temporada completa (2025/26: a 1,466, b 0,952, r 69,1;
    `python -m kalshi_nba.lineas_nivel params 2025`, reajustar cada verano).
  - La página suma a cada partido el δ de su competición. `lineas.deltas_actuales`: últimos 365 días, al menos 50
    partidos; por ejemplo, Premier League +0,3 remates.
  - Reduce el sesgo a la mitad, pero sigue algo bajo (1–3 puntos): en 2025/26 se remata más que nunca, y los
    365 días previos van por detrás de esa tendencia.
- **Remates a puerta: sigue A** (resultado negativo de la segunda prueba).
  - **Aviso importante:** en 2025/26 y 2026/27, A ya **no supera a la climatología** (0,65798 frente a 0,65813; en la
    primera prueba, con 2023/24 incluido, sí la superaba).
  - Se sigue mostrando porque pasó su prueba pre-registrada, pero queda marcada para revisar. Si en la próxima
    revisión sigue sin batir a la media de la liga, se retira de la página.
- **Selecciones:** las líneas solo se validaron con clubes. Desde ahora la página no las muestra en partidos de
  selecciones (antes sí, por error).
