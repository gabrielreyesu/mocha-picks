# ClubElo en las copas europeas — protocolo pre-registrado (04/12/2026)

## Pregunta
¿El rating público de **ClubElo** (clubelo.com, Elo diario de los clubes europeos con 80 años de historia y todas las
ligas UEFA) añade información a nuestro modelo de copas europeas (grupo `clubes`: Champions, Europa League y
Conference)? Es la fuente n.º 1 de la lista del dueño para «ratings» y su punto fuerte es justo nuestra debilidad:
comparar equipos de ligas distintas que casi nunca se cruzan.

## Datos
- ClubElo: `http://api.clubelo.com/AAAA-MM-DD` (CSV con todos los clubes y su Elo en esa fecha). Solo HTTP: esta
  sesión no llega, así que la prueba corre en un flujo de GitHub (`.github/workflows/clubelo_research.yml`, rama
  `research/clubelo`) y el resultado se lee en su registro. No se publican los datos de ClubElo en este repositorio.
- **Sin fugas:** para un partido del día D se usa la foto de ClubElo del día **D − 1**.
- Partidos: los de `load_group("clubes")` con `target` (UCL/UEL/UECL) desde 2020-07-01, terminados a los 90' (prórroga
  y penaltis = empate, como el 1X2).
- Nombres ESPN → ClubElo: normalización (sin tildes ni siglas tipo FC/SC/AFC), igualdad o inclusión de palabras, parecido
  ≥ 0,85, preferencia por el país de la liga en la que juega el equipo, y una lista de alias escrita a mano. Se imprime la
  tabla completa de emparejamientos para revisarla. **Cobertura mínima: 90 % de los partidos** con los dos equipos
  emparejados; si no se llega, se arreglan los nombres antes de mirar ningún resultado del modelo.

## Diseño
- **Base:** probabilidades fuera de muestra del modelo de producción (`IntlEngine` + `walk_forward(first_year=2020,
  et_as_draw=True)`), temporadas 2020/21 en adelante.
- Encima, un **combinador** (regresión logística multinomial) entrenado solo con temporadas anteriores a la evaluada
  (ventana creciente; se evalúa desde 2021/22):
  - **B (control):** variables del modelo base, `ln(pH/pA)` y `ln(pD/(1−pD))`. Mide cuánto se gana solo por recalibrar.
  - **V (variante):** las mismas + `(Elo_local − Elo_visitante)/100` de ClubElo.
  - La comparación principal es **V frente a B**: aísla lo que aporta ClubElo. También se informa V frente al modelo sin
    combinador.
- Descriptivo: **E** = solo ClubElo (`ΔElo/100` en el combinador), y la brecha frente a las casas (cuotas de ESPN en
  caché) de base, B, V y E.
- Mismos partidos en todas las variantes (los que tienen los dos equipos emparejados).

## Evaluación
- Desarrollo: 2021/22–2023/24. **Confirmación: 2024/25 en adelante.**
- Log loss por partido, mejora media con **IC95 % por bootstrap pareado por fecha** (`paired_bootstrap`), Brier, ECE
  (probabilidad máxima, 10 tramos) y acierto. Desglose por competición (UCL, UEL, UECL) en confirmación.

## Criterio (fijado antes de ver resultados)
- ✅ **PASA** si en confirmación V mejora a B con IC95 % inferior > 0 y el ECE no empeora más de 0,005. Entonces pasa a
  **sombra** en la página (no a producción sin autorización del dueño).
- ❌ solo si hay muestra suficiente (≥ 300 partidos en confirmación), el IC95 % superior es < +0,002 **y** ninguna
  competición por separado tiene IC95 % superior ≥ +0,002 con ≥ 100 partidos.
- En cualquier otro caso: ⚪ **no concluyente**, y se repite cuando haya más partidos.
- Se informa el resultado sea cual sea.

## Resultados
_Sin resultados todavía: la fuente no responde._

**Estado 04/12/2026 — bloqueado por la fuente, no por el modelo.** Tres corridas en GitHub:
- La web `https://clubelo.com/` responde bien (HTTP 200 en 0,1 s).
- La API de datos `api.clubelo.com` **no acepta la conexión**, ni por HTTP ni por HTTPS: se agota el tiempo de conexión
  (30-60 s) en todas las peticiones.
- Desde la sesión de Claude tampoco hay acceso, porque la red de la sesión solo permite HTTPS y no incluye esa web.
- No se ha descargado ningún dato, así que el protocolo sigue intacto: no se ha visto ningún resultado.

Siguientes pasos: reintentar la API más adelante (puede ser una caída temporal o un bloqueo a servidores en la nube). Si
sigue sin responder, valorar con el dueño otra fuente de Elo de clubes con histórico. No se usará la web en HTML sin
su visto bueno.

**Reintento 09/12/2026:** igual. `api.clubelo.com` sigue sin responder desde GitHub (tiempo de espera agotado), mientras
la web `clubelo.com` responde al instante. Cinco días después ya no parece una caída temporal: lo más probable es que la
API bloquee a los servidores en la nube. Queda en manos del dueño: usar la web pública o buscar otra fuente de Elo.
