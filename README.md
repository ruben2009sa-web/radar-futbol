# Radar Fútbol

App para el móvil con probabilidades de fútbol (Premier, La Liga, Bundesliga, Serie A, Ligue 1, Champions, Championship, Eredivisie y Primeira) que se actualiza y se mide sola. No necesita Claude, ni un servidor tuyo, ni el móvil encendido.

## Qué hace
- `engine/engine.py` (solo Python estándar) baja los partidos de [football-data.org](https://www.football-data.org), ajusta un modelo de goles de Poisson por liga, se prueba contra los partidos ya jugados, aprende su propia calibración y congela las predicciones antes de cada partido para comprobarlas después.
- Un workflow de GitHub Actions lo ejecuta dos veces al día y publica la app en GitHub Pages.
- `docs/` es la app (se instala en el móvil como una app normal).

## Qué aprende solo

- Cada ejecución recalcula la fuerza de cada equipo y ajusta la calibración con los resultados reales.
- Además entrena un **modelo propio** (Elo, forma, goles, descanso). Lo prueba contra el Poisson en partidos que no vio al entrenar y **solo lo usa si lo supera**. Lo ves en la pestaña Historial.
- Necesita al menos 150 partidos jugados; con una temporada en curso los tendrá en pocas semanas.

## Puesta en marcha (unos 5 minutos, una sola vez)
1. Regístrate gratis en https://www.football-data.org/client/register. Te llega un token por email.
2. En este repositorio: **Settings → Secrets and variables → Actions → New repository secret**. Nombre: `FOOTBALL_DATA_TOKEN`. Valor: tu token.
3. **Settings → Actions → General → Workflow permissions**: marca *Read and write permissions* y guarda.
4. **Settings → Pages → Build and deployment → Source**: elige *GitHub Actions*.
5. Pestaña **Actions → Actualizar datos → Run workflow**. Tarda un par de minutos.
6. Abre `https://TU_USUARIO.github.io/NOMBRE_DEL_REPO/` en Chrome del móvil y elige **Instalar app** en el menú de los tres puntos.

## Límites
- El plan gratis de football-data.org no trae córners, lesiones, noticias ni cuotas, y los marcadores llegan con retraso.
- GitHub pausa los workflows programados si el repositorio pasa 60 días sin actividad. Si pasa, entra en Actions y pulsa *Enable*.
- Ningún modelo asegura ganar dinero: las casas de apuestas cobran margen y usan modelos muy buenos.

## Opcional: bajas, córners y cuotas de Winamax

Cada una es gratis, se activa con un secreto más en GitHub (Settings → Secrets and variables → Actions → New repository secret) y se puede dejar sin configurar: la app funciona igual.

- **`API_FOOTBALL_KEY`** (bajas y córners): regístrate en api-football.com (plan Free, 100 peticiones al día) y copia la clave del panel. El motor usa unas 45 por ejecución. Los córners se van completando poco a poco porque cada partido cuesta una petición. Comprueba en la pestaña Info que el estado pone «ok»; si pone un error de plan o de temporada, el plan gratis no cubre la temporada en curso y no hay nada que hacer.
- **`ODDS_API_KEY`** (cuotas de Winamax): regístrate en the-odds-api.com (plan Starter gratis, 500 créditos al mes). Son cuotas de Winamax Francia, se descargan una vez al día (unos 2 créditos por liga con partidos en los próximos 3 días) y se detiene sola si quedan pocos créditos.

La pestaña Info muestra el estado de cada fuente. En Historial, la «simulación de las apuestas con valor» va guardando las cuotas antes de cada partido y calcula qué habría pasado apostando 1 € a cada pick con ventaja.

Probado solo con respuestas simuladas: la primera ejecución real puede necesitar algún ajuste de nombres de equipos.
