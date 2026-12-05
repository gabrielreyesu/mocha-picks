# NFL: eficiencia por jugada de nflverse (EPA, éxito, CPOE, pérdidas, presión)

## Protocolo pre-registrado (escrito y subido ANTES de ver resultados, 04/12/2026)

**Contexto.** Es la primera fuente nueva del plan del dueño (`FUENTES.md`, n.º 40–42). El modelo NFL usa Elo, forma
por puntos, descanso y viajes. Las métricas por jugada miden la calidad con menos ruido que el marcador:
- **EPA** (puntos esperados añadidos por jugada);
- **tasa de éxito**;
- **CPOE** (precisión del QB por encima de lo esperado);
- **pérdidas de balón**;
- **presión** (sacks y golpes al QB por intento de pase).

En NBA, la eficiencia por posesión no aportó encima del Elo (`EFICIENCIA_RESEARCH.md`). En NFL hay muchos menos
partidos y el marcador es más ruidoso, así que podría ser distinto.

**Datos.**
- nflverse, datos abiertos: jugada a jugada 2015–2026 (`play_by_play_<año>.csv.gz`) y calendario (`games.csv`).
- El calendario trae el id de ESPN: emparejados el **100%** de los 3.195 partidos terminados de ESPN (comprobado
  antes de evaluar; es solo una cuenta de datos).
- Jugadas válidas: `pass == 1` o `rush == 1`, con EPA conocido.

**Variables por equipo y partido.**
- Ataque: EPA por jugada, tasa de éxito, CPOE medio (pases con CPOE) y pérdidas (intercepciones + fumbles perdidos)
  por partido.
- Defensa: lo mismo concedido, más la presión = (sacks + golpes al QB) / intentos de pase del rival.

**Promedio (fijo, sin elegir).**
- Exponencial, con media vida de 6 partidos.
- Solo con partidos de días anteriores: los del día se incorporan después de generar las variables de ese día.
- Al empezar cada temporada, 50% hacia la media de la liga.
- Sin historial: la media de la liga.

**Diferencias local − visitante.**
- `epa_diff` = (EPA ataque − EPA concedido) local − ídem visitante;
- `sr_diff` igual con la tasa de éxito;
- `cpoe_diff` = CPOE local − CPOE visitante;
- `to_diff` = (pérdidas forzadas − cometidas) local − ídem visitante;
- `press_diff` = presión generada local − presión generada visitante.

**Variantes (la elección se hace en desarrollo, como en `EFICIENCIA_RESEARCH.md`).**
- **A** `epa_diff`;
- **B** A + `sr_diff`;
- **C** B + `cpoe_diff` + `to_diff` + `press_diff`.

**Evaluación.** `kalshi_lineup.evaluate` (el mismo marco que viajes y eficiencia):
- modelo NFL de producción (`LEAGUE_FEATURES["nfl"]`) frente al mismo + variante;
- walk-forward por temporada desde 2019, con `min_train` 1000;
- **desarrollo** hasta 2023 (se elige la variante con mayor mejora media);
- **confirmación** desde 2024, **una sola vez** (unos 737 partidos).

**Criterios.**
1. **Frente al modelo:** pasa si el IC95% de la mejora de log loss es > 0, el Brier no empeora y el ECE no empeora más
   de 0,005. Si pasa: sombra, y producción solo con autorización del dueño.
2. **Frente al mercado** (cierre recalibrado + variante frente al cierre recalibrado): solo informativo.
3. **Regla de «no aporta»** (`CLAUDE.md`): ❌ solo si el extremo superior del IC95% en confirmación es < +0,002. Si no
   pasa y el extremo superior es ≥ +0,002, queda ⚪ no concluyente y se repite con la temporada 2026 completa.
4. **Brecha:** se informa el log loss del modelo con y sin la variante frente al mercado, en los mismos partidos.

**Uso en la página aunque no entre en el modelo.** Si la prueba sale negativa, las métricas por jugada se muestran
igualmente en la Previa de NFL como información (EPA por jugada y tasa de éxito de cada equipo y sus puestos), igual
que se hizo con los remates.

## Resultados

Una sola ejecución (04/12/2026), `python -m kalshi_lineup.nfl_epa`. Cobertura: 3.195 de 3.195 partidos terminados.

| Ventana | Variante | n | Mejora log loss | IC95% | ECE base → variante |
|---|---|---|---|---|---|
| Desarrollo 2019–2023 | A (EPA) | 1.390 | −0,0004 | [−0,0016; +0,0008] | — |
| Desarrollo 2019–2023 | **B (EPA + éxito)**, elegida | 1.390 | +0,0006 | [−0,0023; +0,0033] | — |
| Desarrollo 2019–2023 | C (todo) | 1.390 | +0,0006 | [−0,0035; +0,0045] | — |
| **Confirmación 2024+** | **B** | 737 | **+0,0011** | **[−0,0026; +0,0052]** | 0,045 → 0,041 |

- Brier: +0,0004 [−0,0013; +0,0023]. Acierto: 65,8% → 65,0%.
- **Frente al mercado** (cierre recalibrado + B, n = 452): −0,0010 [−0,0026; +0,0005]. No añade nada.
- **Brecha con el mercado** (2.126 partidos con cuota de cierre): modelo 0,6348, con EPA 0,6341, mercado 0,6090.
  Baja muy poco (de 0,0259 a 0,0251).

**Veredicto: ⚪ no concluyente.**
- La mejora es positiva, pero el IC95% incluye el 0.
- Con la regla del dueño no puede marcarse ❌, porque el extremo superior (+0,0052) es mayor que +0,002.

La NFL tiene pocos partidos por temporada. Se repetirá, sin cambiar nada, al terminar la temporada 2026 (unos
1.000 partidos de confirmación). Producción no cambia.

**Para la página.** Como dice el protocolo, el EPA por jugada y la tasa de éxito de cada equipo se mostrarán en la
Previa de NFL como información. Para eso, un bot debe descargar nflverse cada semana (paso siguiente).
