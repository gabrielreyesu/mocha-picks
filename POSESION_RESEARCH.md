# Posesión y pases que acaban en tiro en el modelo propio (idea 24, parte ESPN; issue #97)

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 02/12/2026)

**Contexto.**
- Las estadísticas de football-data (córners, faltas, tarjetas y goles al descanso) repiten lo que ya dicen los tiros
  (`ESTADISTICAS_RESEARCH.md`).
- La **posesión** mide algo distinto: el estilo y el control del partido.
- Los **pases que acaban en tiro** (*shotAssists*) miden la calidad de la creación.
- ESPN publica las dos cosas en sus resúmenes mensuales de cada liga.
- El xG (Understat) queda para cuando esa web vuelva; hoy muestra un aviso de mantenimiento.

**Datos.**
- Resúmenes mensuales de ESPN (`scoreboard`) de Premier, LaLiga, Serie A, Bundesliga y Ligue 1 desde 2016/17, con caché
  en `data/espn_stats/`.
- **Unión con football-data:**
  - Los nombres de equipo se emparejan por votación: misma liga, fecha y marcador, y partido único ese día. Hacen falta
    al menos 3 coincidencias.
  - El partido se une por liga, fecha (hora de París) y equipos.
- Si los dos equipos marcan menos de 90% de posesión sumada, el partido no tiene dato (ESPN pone 0 cuando falta).

**Variables (fijadas, una sola variante).** Misma receta que los tiros:
- promedio exponencial con media vida de 8 partidos;
- solo días anteriores;
- 50% hacia la media de la liga al cambiar de temporada;
- valor inicial: la media de la liga.

Cada variable es (a favor − en contra del local) − (a favor − en contra del visitante):
1. `poss_diff`: posesión (%).
2. `sa_diff`: pases que acaban en tiro.

Un partido sin dato no actualiza.

**Comparación principal.** `Soccer1X2` con `NUM_1X2 + tiros + las 2` frente a `Soccer1X2` con `NUM_1X2 + tiros` (los
tiros ya están en sombra), con el walk-forward por temporada de `kalshi_soccer`.

**Ventanas.** Desarrollo 2021/22–2023/24 (solo para mirar). Confirmación **una sola vez**: 2024/25 en adelante.

**Cobertura mínima.** Si menos del 80% de los partidos de confirmación tiene dato de ESPN unido, no se evalúa y se
informa como «sin datos suficientes».

**Criterio.**
- Pasa si, en confirmación, el IC95% de la mejora de log loss (bootstrap pareado por fecha) es > 0 y el ECE no empeora
  más de 0,005. Si pasa, entra **solo en sombra**. Para llegar a producción hacen falta n ≥ 300 en sombra y la
  autorización del dueño.
- **Brecha** con las casas en confirmación: casas, modelo, modelo + tiros y modelo + tiros + las 2.
- Descriptivo:
  - modelo + las 2 sin tiros frente al modelo;
  - casas recalibradas + tiros + las 2 frente a casas recalibradas + tiros;
  - Brier, acierto y cobertura por temporada.

Si no pasa, se documenta como resultado negativo en `FACTORES.md`.

## Resultados

Una sola ejecución (02/12/2026), `python -m kalshi_soccer.posesion`.

**Datos.**
- 635 meses descargados de ESPN; 165 equipos emparejados con football-data.
- Cobertura por temporada: 2016/17 79%, desde 2017/18 entre 90% y 100%.
- Confirmación: 98–100%, por encima del mínimo del 80%.

| Comparación | Ventana | n | Mejora log loss | IC95% por fecha |
|---|---|---|---|---|
| Modelo + tiros + las 2 frente a modelo + tiros | Desarrollo | 5.404 | +0,0002 | [−0,0003; +0,0007] |
| **Modelo + tiros + las 2 frente a modelo + tiros** | **Confirmación** | 4.100 | **−0,0000** | [−0,0007; +0,0007] ❌ |
| (descriptivo) modelo + las 2, sin tiros, frente al modelo | Desarrollo | 5.404 | +0,0044 | [+0,0020; +0,0068] |
| (descriptivo) modelo + las 2, sin tiros, frente al modelo | Confirmación | 4.100 | +0,0063 | [+0,0032; +0,0091] |
| (descriptivo) casas + tiros + las 2 frente a casas + tiros | Confirmación | 4.100 | +0,0002 | [−0,0003; +0,0007] |

Confirmación (2024/25 en adelante):

| Modelo | Log loss | Brier | ECE | Acierto |
|---|---|---|---|---|
| Casas (sin margen) | **0,9671** | — | — | — |
| Modelo | 0,9899 | 0,590 | 0,012 | 52,4% |
| Modelo + las 2 | 0,9836 | 0,586 | 0,012 | 53,0% |
| Modelo + tiros (en sombra) | 0,9830 | 0,585 | 0,014 | 53,4% |
| Modelo + tiros + las 2 | 0,9830 | 0,585 | 0,011 | 53,2% |

**Brecha con las casas:** modelo 0,0227 → modelo + tiros 0,0158 → modelo + tiros + las 2 0,0158 (no cambia).

**Conclusión (resultado negativo).**
- Solas, la posesión y los pases que acaban en tiro mejoran el modelo casi tanto como los tiros: +0,0063 frente a
  +0,0069.
- Encima de los tiros no añaden nada: la mejora es exactamente cero. Miden lo mismo, qué equipo domina.
- La calibración mejora un poco (ECE 0,014 → 0,011), pero eso no basta según el criterio.
- Frente a las casas tampoco aportan.
- **No entran en sombra.**

**Lectura.** Ya son tres fuentes de estadísticas de partido (tiros; córners, faltas y tarjetas; posesión y creación)
que dicen lo mismo. El dominio del juego ya está medido. Lo que queda de la idea 24 es de otra naturaleza:
- **xG** (calidad de las ocasiones), cuando Understat vuelva;
- **quién juega** (onces con calidad de jugador).
