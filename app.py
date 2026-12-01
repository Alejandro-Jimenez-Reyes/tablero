"""
Tablero · Películas más votadas en TMDB — Herramientas de Visualización (UPQ)
API: TMDB (The Movie Database) — https://developer.themoviedb.org/docs/getting-started

El token NO va en el código. Se lee de st.secrets["tmdb_token"]:
  - En tu equipo:        .streamlit/secrets.toml   (no se sube a GitHub)
  - En Streamlit Cloud:  Settings > Secrets         (misma línea)

Ejecutar en local:  streamlit run app.py
"""

import time

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Películas más votadas · TMDB", layout="wide")

# ------------------------------------------------------------------ Configuración
URL = "https://api.themoviedb.org/3/discover/movie"
PAGINAS = 20            # 20 películas por página -> 400 registros crudos

# Paleta del curso
GRIS = "#B9C3D1"        # contexto
AZUL = "#1C4C9A"        # lo que se destaca

GENEROS = {
    28: "Acción", 12: "Aventura", 16: "Animación", 35: "Comedia", 80: "Crimen",
    99: "Documental", 18: "Drama", 10751: "Familia", 14: "Fantasía", 36: "Historia",
    27: "Terror", 10402: "Música", 9648: "Misterio", 10749: "Romance",
    878: "Ciencia ficción", 10770: "Película de TV", 53: "Suspense",
    10752: "Bélica", 37: "Western",
}

MENSAJES_ESTADO = {
    400: "La petición está mal hecha (400). Revisa los parámetros.",
    401: "TMDB rechazó el token (401): es inválido, está incompleto o tiene espacios. "
         "Revisa el valor en Secrets.",
    404: "El endpoint no existe (404). Revisa la URL.",
    422: "Algún parámetro tiene un valor no válido (422).",
    429: "Se superó el límite de peticiones de TMDB (429). Espera unos segundos y recarga.",
}


class ErrorAPI(Exception):
    """Error al consultar la API, con un mensaje listo para mostrar."""


# ------------------------------------------------------------------ 1. Token desde st.secrets
def leer_token():
    try:
        token = str(st.secrets["tmdb_token"]).strip()
    except Exception:
        st.error(
            "No encontré el token de TMDB.\n\n"
            "- **En tu equipo:** crea `.streamlit/secrets.toml` con la línea "
            "`tmdb_token = \"tu-token\"`.\n"
            "- **En Streamlit Cloud:** abre *Settings → Secrets* de la app y pega esa misma línea."
        )
        st.stop()
    if len(token) < 100 or " " in token or not token.startswith("eyJ"):
        st.error(
            f"El token configurado no parece el *API Read Access Token* de TMDB "
            f"(tiene {len(token)} caracteres). Ese token es largo y empieza con `eyJ`; "
            "no uses la API Key corta de 32 caracteres."
        )
        st.stop()
    return token


# ------------------------------------------------------------------ 2. Consulta con caché
@st.cache_data(ttl=60 * 60 * 24, show_spinner="Consultando TMDB…")
def descargar(_token, paginas=PAGINAS):
    """Descarga las páginas de TMDB. El guion bajo en _token evita que Streamlit
    lo use como llave del caché. Si algo falla se lanza ErrorAPI y NO se guarda en caché."""
    cabeceras = {"Authorization": f"Bearer {_token}", "accept": "application/json"}
    resultado = []
    for n in range(1, paginas + 1):
        params = {"sort_by": "vote_count.desc", "include_adult": "false",
                  "language": "es-MX", "page": n}
        try:
            r = requests.get(URL, headers=cabeceras, params=params, timeout=30)
        except requests.RequestException:
            raise ErrorAPI("No pude conectarme con TMDB (falla de red o tiempo agotado). "
                           "Intenta de nuevo en un momento.") from None
        if r.status_code != 200:
            raise ErrorAPI(MENSAJES_ESTADO.get(
                r.status_code, f"TMDB respondió con un código inesperado: {r.status_code}."))
        if "json" not in (r.headers.get("Content-Type") or ""):
            raise ErrorAPI("TMDB respondió algo que no es JSON.")
        try:
            datos = r.json()
        except ValueError:
            raise ErrorAPI("La respuesta de TMDB no se pudo leer como JSON.") from None
        if not isinstance(datos, dict) or "results" not in datos:
            raise ErrorAPI("La respuesta de TMDB no trae la lista de películas ('results').")
        resultado.append(datos)
        time.sleep(0.2)
    return resultado


# ------------------------------------------------------------------ 3. Limpieza
@st.cache_data(show_spinner=False)
def preparar(paginas):
    filas = []
    for pagina in paginas:
        for peli in pagina["results"]:
            ids = peli.get("genre_ids") or []
            filas.append({
                "id": peli.get("id"),
                "titulo": peli.get("title"),
                "fecha_estreno": peli.get("release_date"),
                "calificacion": peli.get("vote_average"),
                "votos": peli.get("vote_count"),
                "popularidad": peli.get("popularity"),
                "idioma": peli.get("original_language"),
                "genero": GENEROS.get(ids[0], "Otro") if ids else "Sin género",
            })
    df = pd.DataFrame(filas)
    if df.empty:
        return df

    for col in ["calificacion", "votos", "popularidad"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["fecha_estreno"] = pd.to_datetime(df["fecha_estreno"], errors="coerce")

    df = df.drop_duplicates(subset=["id"])
    df = df.dropna(subset=["calificacion", "votos", "fecha_estreno"])
    df = df[(df["votos"] > 0) & (df["calificacion"] > 0)].copy()

    df["anio"] = df["fecha_estreno"].dt.year.astype(int)
    df["decada"] = (df["anio"] // 10) * 10

    # Género principal: los 5 más frecuentes y el resto agrupado -> 6 grupos
    top = df["genero"].value_counts().head(5).index
    df["grupo_genero"] = df["genero"].where(df["genero"].isin(top), "Otros")
    return df.reset_index(drop=True)


# ------------------------------------------------------------------ 4. Gráficas
def nueva_figura():
    fig, ax = plt.subplots(figsize=(7, 4.4))
    ax.spines[["top", "right"]].set_visible(False)
    return fig, ax


def mostrar(fig):
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


def grafica_distribucion(df):
    c = df["calificacion"]
    n8 = int((c >= 8).sum())
    pct = 100 * n8 / len(c)
    bins = np.arange(np.floor(c.min() * 5) / 5, c.max() + 0.2, 0.2)
    fig, ax = nueva_figura()
    ax.hist(c[c < 8], bins=bins, color=GRIS, label="Menos de 8")
    if n8:
        ax.hist(c[c >= 8], bins=bins, color=AZUL, label="8 o más")
        ax.legend(frameon=False)
    if n8:
        resto = f"solo {n8} de {len(c)} películas ({pct:.0f}%) llegan a 8 o más"
    else:
        resto = f"ninguna de las {len(c)} películas llega a 8"
    ax.set_title(f"La calificación típica es {c.median():.1f}; {resto}", fontsize=11)
    ax.set_xlabel("Calificación promedio de los usuarios (escala 0 a 10)")
    ax.set_ylabel("Número de películas")
    mostrar(fig)


def grafica_comparacion(df):
    g = df.groupby("grupo_genero")["calificacion"].agg(["median", "size"]).sort_values("median")
    fig, ax = nueva_figura()
    etiquetas = [f"{gen} (n={n})" for gen, n in zip(g.index, g["size"])]
    mejor, peor = g.index[-1], g.index[0]
    colores = [AZUL if gen == mejor else GRIS for gen in g.index]
    ax.barh(etiquetas, g["median"].values, color=colores)
    for i, v in enumerate(g["median"].values):
        ax.text(v, i, f" {v:.2f}", va="center", fontsize=9)
    ax.set_xlim(0, 10)
    if len(g) == 1:
        titulo = f"Solo hay un género en la selección: {mejor}, con mediana de {g['median'].iloc[0]:.2f}"
    else:
        dif = g["median"].iloc[-1] - g["median"].iloc[0]
        titulo = (f"{mejor} tiene la mediana más alta ({g['median'].iloc[-1]:.2f}), "
                  f"{dif:.2f} puntos arriba de {peor}")
    ax.set_title(titulo, fontsize=11)
    ax.set_xlabel("Calificación mediana (escala 0 a 10)")
    ax.set_ylabel("Género principal (número de películas)")
    mostrar(fig)


def grafica_relacion(df):
    fig, ax = nueva_figura()
    rho = df["votos"].rank().corr(df["calificacion"].rank())   # Spearman sin scipy
    if len(df) < 5 or pd.isna(rho):
        hallazgo = "Hay muy pocas películas en el filtro para medir si votos y nota se mueven juntos"
    elif abs(rho) < 0.2:
        hallazgo = f"Tener más votos casi no cambia la nota (Spearman = {rho:.2f})"
    elif rho > 0:
        hallazgo = f"Las películas con más votos tienden a tener mejor nota (Spearman = {rho:.2f})"
    else:
        hallazgo = f"Las películas con más votos tienden a tener peor nota (Spearman = {rho:.2f})"
    alta = df[df["calificacion"] >= 8]
    resto = df[df["calificacion"] < 8]
    ax.scatter(resto["votos"], resto["calificacion"], s=16, color=GRIS, label="Menos de 8")
    if len(alta):
        ax.scatter(alta["votos"], alta["calificacion"], s=22, color=AZUL, label="8 o más")
        ax.legend(frameon=False)
    ax.set_xscale("log")
    ax.set_title(hallazgo, fontsize=11)
    ax.set_xlabel("Número de votos (escala logarítmica)")
    ax.set_ylabel("Calificación promedio (escala 0 a 10)")
    mostrar(fig)


def grafica_evolucion(df):
    g = df.groupby("decada")["calificacion"].agg(["median", "size"])
    minimo = 5
    if (g["size"] >= minimo).sum() < 2:      # con filtros muy cerrados, relajar el mínimo
        minimo = 1
    g = g[g["size"] >= minimo]
    fig, ax = nueva_figura()
    etiquetas = [f"{int(d)}s" for d in g.index]
    mejor = g["median"].idxmax()
    pos = list(g.index).index(mejor)
    ax.plot(etiquetas, g["median"].values, color=GRIS, linewidth=2, marker="o")
    ax.scatter([etiquetas[pos]], [g["median"].max()], color=AZUL, s=70, zorder=3)
    ax.annotate(f"{g['median'].max():.2f}", (etiquetas[pos], g["median"].max()),
                textcoords="offset points", xytext=(8, 6), color=AZUL, fontsize=9)
    if len(g) == 1:
        titulo = f"Todas las películas del filtro son de los {int(mejor)}s (mediana {g['median'].iloc[0]:.2f})"
    elif mejor == g.index[-1]:
        titulo = (f"Las películas más recientes ({int(mejor)}s) tienen la mediana más alta "
                  f"({g['median'].max():.2f}); la más baja es de los {int(g['median'].idxmin())}s")
    else:
        ultima = g.index[-1]
        titulo = (f"Los {int(mejor)}s tienen la mediana más alta ({g['median'].max():.2f}); "
                  f"los {int(ultima)}s bajan a {g['median'].iloc[-1]:.2f}")
    ax.set_title(titulo, fontsize=11)
    nota = "5 o más películas" if minimo == 5 else "al menos 1 película"
    ax.set_xlabel(f"Década de estreno (solo décadas con {nota})")
    ax.set_ylabel("Calificación mediana (escala 0 a 10)")
    mostrar(fig)


# ------------------------------------------------------------------ 5. App
st.title("¿Qué tan bien calificadas están las películas más votadas?")
st.caption("Las 400 películas con más votos en The Movie Database (TMDB). "
           "Usa los filtros de la izquierda para acotar lo que ves.")

token = leer_token()
try:
    paginas = descargar(token)
except ErrorAPI as e:
    st.error(str(e))
    st.stop()

df = preparar(paginas)
if df.empty:
    st.error("TMDB respondió, pero después de limpiar no quedó ninguna película utilizable.")
    st.stop()

# --- Controles en la barra lateral
st.sidebar.header("Filtros")
amin, amax = int(df["anio"].min()), int(df["anio"].max())
rango = st.sidebar.slider("Año de estreno", amin, amax, (amin, amax))

grupos = sorted(g for g in df["grupo_genero"].unique() if g != "Otros")
if "Otros" in set(df["grupo_genero"]):
    grupos.append("Otros")
seleccion = st.sidebar.multiselect("Género principal", grupos, default=grupos)

tope_votos = int(df["votos"].quantile(0.9) // 1000 * 1000)
min_votos = st.sidebar.slider("Mínimo de votos", 0, max(tope_votos, 1000), 0, step=500,
                              help="Deja fuera las películas con menos votos que este número.")

f = df[df["anio"].between(*rango)
       & df["grupo_genero"].isin(seleccion)
       & (df["votos"] >= min_votos)]

if not seleccion:
    st.warning("Selecciona al menos un género en la barra lateral.")
    st.stop()
if f.empty:
    st.warning("No hay películas con esa combinación de filtros. Amplía el rango de años, "
               "agrega géneros o baja el mínimo de votos.")
    st.stop()

# --- Indicadores
c1, c2, c3, c4 = st.columns(4)
c1.metric("Películas en el filtro", f"{len(f):,}", help=f"De {len(df):,} en total")
c2.metric("Calificación mediana", f"{f['calificacion'].median():.2f}",
          delta=f"{f['calificacion'].median() - df['calificacion'].median():+.2f} vs. total")
n8 = int((f["calificacion"] >= 8).sum())
c3.metric("Con 8 o más", f"{n8}", help=f"{100 * n8 / len(f):.0f}% de las películas filtradas")
c4.metric("Votos por película (mediana)", f"{int(f['votos'].median()):,}")

# --- Gráficas
st.subheader("Cómo se reparten y cómo se comparan")
col1, col2 = st.columns(2)
with col1:
    grafica_distribucion(f)
with col2:
    grafica_comparacion(f)

st.subheader("Qué las relaciona y cómo han cambiado")
col3, col4 = st.columns(2)
with col3:
    grafica_relacion(f)
with col4:
    grafica_evolucion(f)

with st.expander("Ver los datos filtrados"):
    st.dataframe(
        f[["titulo", "anio", "grupo_genero", "calificacion", "votos"]]
        .sort_values("votos", ascending=False)
        .rename(columns={"titulo": "Título", "anio": "Año", "grupo_genero": "Género",
                         "calificacion": "Calificación", "votos": "Votos"}),
        hide_index=True,
    )

st.caption("Datos: The Movie Database (TMDB). This product uses the TMDB API "
           "but is not endorsed or certified by TMDB.")
