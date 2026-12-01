# ¿Qué tan bien calificadas están las películas más votadas?

Tablero en Streamlit que consulta la API de **The Movie Database (TMDB)** y analiza las 400 películas con más votos: cómo se reparten sus calificaciones, qué géneros salen mejor, si tener más votos implica mejor nota y cómo ha cambiado la calificación por década.

**App publicada:** https://AQUI-VA-TU-LIGA.streamlit.app

Trabajo de la materia Herramientas de Visualización (UPQ).

## Qué muestra

- **Filtros** en la barra lateral: año de estreno, género principal y mínimo de votos.
- **Indicadores:** películas en el filtro, calificación mediana, cuántas tienen 8 o más y votos por película.
- **Cuatro gráficas:**
  | Gráfica | Pregunta que responde |
  |---|---|
  | Histograma de calificaciones | Distribución: ¿cómo se reparten las calificaciones? |
  | Barras por género | Comparación: ¿qué género tiene mejor calificación? |
  | Dispersión votos vs. calificación | Relación: ¿más votos significa mejor nota? |
  | Línea por década | Evolución: ¿cómo cambió la calificación con el tiempo? |

## Cómo correrlo en tu equipo

1. Crea una cuenta gratis en [TMDB](https://www.themoviedb.org/signup). En *Settings → API* pide una llave y copia el **API Read Access Token** (el largo que empieza con `eyJ`).
2. Clona el repositorio e instala las dependencias:
   ```bash
   git clone https://github.com/Alejandro-Jimenez-Reyes/tablero.git
   cd tablero
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Copia `secrets.toml.ejemplo` a `.streamlit/secrets.toml` y pon tu token:
   ```toml
   tmdb_token = "AQUI_VA_TU_TOKEN"
   ```
4. Ejecuta:
   ```bash
   streamlit run app.py
   ```

## Sobre el token

El token **no está en este repositorio**. En local vive en `.streamlit/secrets.toml`, que está en el `.gitignore`. En Streamlit Cloud se configura en *Settings → Secrets*. El código lo lee igual en ambos lados con `st.secrets["tmdb_token"]`.

## Datos

This product uses the TMDB API but is not endorsed or certified by TMDB.
