# Sombras prospectivas en las 5 grandes ligas — protocolo pre-registrado (09/12/2026)

IDEAS.md n.º 27 y 28. En el desglose por liga (`DESGLOSE_LIGAS.md`) quedaron dos señales pequeñas, en ligas
concretas, que pueden ser azar porque se eligieron mirando los datos. La única forma honesta de confirmarlas es
con **partidos futuros**. Escrito antes de registrar ningún partido.

## Pruebas
1. **`elo_liga`: Elo con K y ventaja de local propios de cada liga, solo en LaLiga, Ligue 1 y Serie A** (IDEAS 27).
   - Configuración fija, la elegida en desarrollo en `ELO_LIGA_RESEARCH.md` (no se vuelve a elegir):
     LaLiga K = 10, Ligue 1 K = 10, Serie A K = 15, Premier K = 15, Bundesliga K = 20; ventaja de local 100 en todas.
     (Se entrena con las 5 ligas, igual que en la prueba; solo se puntúan LaLiga, Ligue 1 y Serie A.)
   - Base: modelo de producción (`Soccer1X2` con el Elo común, K = 20 y ventaja 65).
   - Retrospectivo: confirmación 2024/25+ LaLiga +0,0009, Ligue 1 +0,0019, Serie A +0,0019 (ninguna con IC > 0).
2. **`posesion`: posesión y pases que acaban en tiro, solo en la Bundesliga, encima de los tiros** (IDEAS 28).
   - Base: modelo de producción + tiros (`NUM_1X2 + sot_diff + sh_diff`, la sombra de tiros de `TIROS5_RESEARCH.md`).
   - Variante: + `poss_diff` + `sa_diff` (misma receta que `kalshi_soccer/posesion.py`; estadísticas de ESPN solo de
     partidos ya jugados).
   - Retrospectivo: confirmación 2024/25+ +0,0015 [+0,0002; +0,0026] (711), desarrollo +0,0002.

## Registro (sin fugas)
- `kalshi_soccer/sombra_ligas.py`, una vez al día (`.github/workflows/ligas_shadow.yml`), después de las predicciones
  diarias de las 5 grandes.
- Partidos: los del registro de producción (`predictions/registry.csv`) de las ligas de cada prueba que empiecen en
  las próximas 36 h y aún no estén registrados en la sombra. Una sola fila por partido y prueba, hecha antes del inicio.
- Ambos modelos se entrenan con todos los partidos terminados en ese momento.
- Archivo: `predictions/ligas_shadow.csv`; puntuación 1X2 en `predictions/ligas_shadow_scoreboard.json` (log loss,
  acierto, ECE e IC95 % de la mejora por bootstrap pareado por fecha), por prueba y por liga.
- No cambia el registro, los picks ni la página.

## Criterio (evaluación final al terminar la temporada 2026/27, junio de 2027)
- Por prueba: se propone al dueño si hay **≥ 300 partidos** (`elo_liga`) o **≥ 200** (`posesion`), el IC95 % inferior
  de la mejora es > 0 y el ECE no empeora más de 0,005.
- ❌ con esos mínimos y el IC95 % superior < +0,002.
- Si no, ⚪ no concluyente: se informa y se decide con el dueño si seguir otra temporada.
- Aviso de potencia: los efectos retrospectivos son de +0,001 a +0,002; con una temporada puede no alcanzar. Por eso
  la regla de ❌ es la misma que en el resto del proyecto y no se adelanta ninguna conclusión.

## Resultados
(se irán viendo en `predictions/ligas_shadow_scoreboard.json`; la evaluación final, en junio de 2027)
