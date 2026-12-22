"""Calidad del aire (PM2.5) en Guatemala. Vista pública y vista completa con autorización."""
import hmac
import io
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

DATOS = Path(__file__).parent / "data"
OMS_24H, OMS_ANUAL, NOM_ANUAL = 15, 5, 10

COLORES = {"LAM": "#1B4332", "I21": "#D97706", "UM2": "#7C3AED",
           "UMV": "#0EA5E9", "ASL": "#DC2626", "URL": "#64748B"}
UNIDAD = "PM₂.₅ (µg/m³)"

# Ubicación aproximada, leída de los mapas del boletín 54 del MARN (error de unos 500 m).
ESTACIONES = pd.DataFrame(
    [("LAM", "Laboratorio de Calidad del Agua, Calzada Roosevelt", "Vecindario", 14.627, -90.577),
     ("I21", "INTECAP zona 21", "Vecindario", 14.545, -90.536),
     ("UM2", "Universidad Mariano Gálvez, zona 2", "Micro", 14.642, -90.512),
     ("UMV", "Universidad Mariano Gálvez, Villa Nueva", "Vecindario", 14.503, -90.615),
     ("ASL", "Municipalidad de Santa Lucía Cotzumalguapa, Escuintla", "Vecindario", 14.331, -91.025),
     ("URL", "Universidad Rafael Landívar (equipo de referencia)", "Vecindario", 14.596, -90.486)],
    columns=["Estacion", "Nombre", "Escala", "Lat", "Lon"])

st.set_page_config(page_title="PM2.5 en Guatemala", page_icon="🌫️", layout="wide")


def secreto(nombre: str):
    try:
        return st.secrets.get(nombre)
    except FileNotFoundError:
        return None


@st.cache_data
def publico(nombre: str) -> pd.DataFrame:
    return pd.read_csv(DATOS / nombre, encoding="utf-8-sig")


@st.cache_data(ttl=3600, show_spinner="Cargando la base completa…")
def base_completa() -> pd.DataFrame:
    """La base diaria vive en un repositorio privado; aquí solo se lee con un token."""
    r = requests.get(
        f"https://api.github.com/repos/{st.secrets['DATA_REPO']}/contents/{st.secrets['DATA_FILE']}",
        headers={"Authorization": f"Bearer {st.secrets['DATA_TOKEN']}",
                 "Accept": "application/vnd.github.raw+json"}, timeout=20)
    r.raise_for_status()
    return pd.read_csv(io.StringIO(r.content.decode("utf-8-sig")), parse_dates=["Fecha"])


def mostrar(fig: go.Figure, alto: int = 430, derecha: int = 10) -> None:
    fig.update_layout(height=alto, margin=dict(l=10, r=derecha, t=30, b=10), legend_title_text="",
                      legend=dict(orientation="h", y=1.02, yanchor="bottom"))
    st.plotly_chart(fig, width="stretch")


def linea_oms(fig: go.Figure) -> None:
    fig.add_hline(y=OMS_24H, line_dash="dash", line_color="#DC2626", annotation_text="OMS 24 h (15)",
                  annotation_position="top left")


# ---------------------------------------------------------------- Barra lateral
with st.sidebar:
    st.header("Estaciones")
    elegidas = st.multiselect("Estaciones", list(COLORES), default=list(COLORES),
                              label_visibility="collapsed")
    st.divider()
    st.header("Acceso completo")
    if st.session_state.get("autorizado"):
        st.success("Acceso autorizado")
        if st.button("Cerrar sesión"):
            st.session_state.clear()
            st.rerun()
    elif secreto("APP_PASSWORD"):
        with st.form("acceso"):
            clave = st.text_input("Contraseña", type="password")
            if st.form_submit_button("Entrar"):
                if hmac.compare_digest(clave.encode(), str(secreto("APP_PASSWORD")).encode()):
                    st.session_state["autorizado"] = True
                    st.rerun()
                st.error("Contraseña incorrecta")
        st.caption("Pide acceso por [LinkedIn](https://www.linkedin.com/in/rodrigo-pellecer/).")
    else:
        st.caption("La serie diaria completa se comparte con autorización. "
                   "Pide acceso por [LinkedIn](https://www.linkedin.com/in/rodrigo-pellecer/).")
    st.divider()
    st.caption("Rodrigo Alejandro Pellecer Godoy · [GitHub](https://github.com/rodrigopell)")

# ---------------------------------------------------------------- Encabezado
st.title("Calidad del aire en Guatemala: PM₂.₅")
st.markdown("Promedios de 24 horas de la red del MARN, de mayo de 2025 a diciembre de 2026, "
            "extraídos de 85 boletines semanales.")
if not elegidas:
    st.info("Elige al menos una estación en la barra lateral.")
    st.stop()

mensual = publico("promedio_mensual.csv").query("Estacion in @elegidas")
anual = publico("promedio_anual_disponible.csv").query("Estacion in @elegidas")

tabs = st.tabs(["Promedios", "Serie diaria", "Relación entre estaciones", "Mapa", "Método y fuentes"])

with tabs[0]:
    st.subheader("Promedio mensual")
    fig = px.line(mensual, x="Periodo", y="Promedio", color="Estacion", markers=True,
                  color_discrete_map=COLORES, hover_data=["Dias_con_dato", "Maximo_24h"],
                  labels={"Promedio": UNIDAD, "Periodo": "", "Dias_con_dato": "Días con dato",
                          "Maximo_24h": "Máximo de 24 h"})
    fig.update_xaxes(type="category", categoryorder="category ascending")
    mostrar(fig)
    st.caption("Los valores guía son para 24 horas o para un año, así que no se trazan sobre promedios "
               "mensuales. URL aporta una muestra por semana, no un dato diario.")

    st.subheader("Promedio anual disponible")
    fig = px.bar(anual.assign(Anio=anual["Anio"].astype(str)), x="Estacion", y="Promedio_anual_disponible",
                 color="Anio", barmode="group", text_auto=".1f",
                 category_orders={"Anio": ["2025", "2026"], "Estacion": list(COLORES)},
                 color_discrete_map={"2025": "#94A3B8", "2026": "#1B4332"},
                 labels={"Promedio_anual_disponible": UNIDAD, "Estacion": ""})
    # Los nombres van al margen derecho para no quedar encima de las barras.
    for y, color, texto in [(OMS_ANUAL, "#DC2626", "OMS anual (5)"), (NOM_ANUAL, "#7C3AED", "NOM-025 anual (10)")]:
        fig.add_hline(y=y, line_dash="dot", line_color=color)
        fig.add_annotation(x=1, y=y, xref="paper", xanchor="left", text=texto, font_color=color, showarrow=False)
    mostrar(fig, 380, derecha=130)
    st.caption("Es el promedio de los días publicados, no siempre el de un año completo. Solo es comparable "
               "con un límite anual si hay al menos 75 % de datos en tres trimestres (criterio de la NOM-025).")
    st.dataframe(anual.rename(columns=lambda c: c.replace("_", " ").replace("Pct dias", "% de días")
                              .replace("NOM025", "NOM-025")), hide_index=True, width="stretch")

with tabs[1]:
    if st.session_state.get("autorizado"):
        try:
            diario = base_completa()
        except (KeyError, FileNotFoundError, requests.RequestException):
            st.error("No se pudo leer la base completa. Revisa DATA_REPO, DATA_FILE y DATA_TOKEN en Secrets.")
            st.stop()
        fin_max = diario["Fecha"].max()
        c1, c2 = st.columns([3, 1])
        ventanas = {"1 semana": 7, "2 semanas": 14, "1 mes": 30, "3 meses": 90, "1 año": 365, "Todo": None}
        ventana = c1.radio("Escala de tiempo", list(ventanas), index=5, horizontal=True)
        fin = pd.Timestamp(c2.date_input("Hasta", fin_max, min_value=diario["Fecha"].min(), max_value=fin_max))
        inicio = diario["Fecha"].min() if ventanas[ventana] is None else fin - pd.Timedelta(days=ventanas[ventana] - 1)
        vista = diario[diario["Estacion"].isin(elegidas) & diario["Fecha"].between(inicio, fin)]
    else:
        st.info("Muestra abierta: junio de 2026. La serie completa y las descargas requieren autorización.")
        vista = publico("muestra_diaria_2026-06.csv").query("Estacion in @elegidas")
        vista = vista.assign(Fecha=pd.to_datetime(vista["Fecha"]))
        inicio, fin = vista["Fecha"].min(), vista["Fecha"].max()

    if vista.empty:
        st.warning("No hay datos para esta selección.")
    else:
        v = vista["PM25_ug_m3"]
        k = st.columns(4)
        k[0].metric("Promedio", f"{v.mean():.1f} µg/m³")
        k[1].metric("Máximo de 24 h", f"{v.max():.1f} µg/m³")
        k[2].metric("Registros sobre la OMS (15)", f"{(vista['Excede_OMS_24h'] == 'Sí').mean():.0%}")
        k[3].metric("Registros sobre la NOM-025", f"{(vista['Excede_NOM025_24h'] == 'Sí').mean():.0%}")
        # Se reindexa por día para que los huecos sin dato no aparezcan unidos por una línea.
        fig = go.Figure()
        for est, g in vista.groupby("Estacion"):
            s = g.set_index("Fecha")
            if est != "URL":
                s = s.reindex(pd.date_range(s.index.min(), s.index.max()))
            fig.add_scatter(x=s.index, y=s["PM25_ug_m3"], name=est, line_color=COLORES[est],
                            mode="markers" if est == "URL" else "lines+markers", marker_size=5,
                            customdata=s[["Polvo_Sahara"]], hovertemplate="%{y} µg/m³ · Sahara: %{customdata[0]}")
        linea_oms(fig)
        nom = (vista[["Fecha", "Limite_NOM025_24h"]].drop_duplicates().sort_values("Fecha"))
        fig.add_scatter(x=nom["Fecha"], y=nom["Limite_NOM025_24h"], name="NOM-025 24 h", mode="lines",
                        line=dict(color="#7C3AED", dash="dashdot", shape="hv"), hoverinfo="skip")
        fig.update_layout(hovermode="x unified", yaxis_title=UNIDAD, xaxis_tickformat="%d/%m/%y")
        mostrar(fig, 470)
        if st.session_state.get("autorizado"):
            st.download_button("Descargar esta selección (CSV)", vista.to_csv(index=False).encode("utf-8-sig"),
                               f"pm25_{inicio:%Y%m%d}_{fin:%Y%m%d}.csv", "text/csv")

with tabs[2]:
    st.subheader("Correlación de Spearman entre estaciones continuas")
    pares = publico("correlacion_spearman.csv").query("Estacion_A in @elegidas and Estacion_B in @elegidas")
    if pares.empty:
        st.info("Elige al menos dos estaciones continuas.")
    else:
        orden = [e for e in COLORES if e in set(pares["Estacion_A"]) | set(pares["Estacion_B"])]
        m = pd.DataFrame(1.0, index=orden, columns=orden)
        for p in pares.itertuples():
            m.loc[p.Estacion_A, p.Estacion_B] = m.loc[p.Estacion_B, p.Estacion_A] = p.Rho
        mostrar(px.imshow(m, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1), 420)
        st.dataframe(pares.rename(columns=lambda c: c.replace("_", " ")), hide_index=True, width="stretch",
                     column_config={"p valor": st.column_config.NumberColumn(format="scientific")})
        st.caption("Los días consecutivos no son independientes, así que los p-valores son optimistas. "
                   "I21 y ASL solo comparten 21 días.")

with tabs[3]:
    mapa = ESTACIONES[ESTACIONES["Estacion"].isin(elegidas)].merge(
        anual[anual["Anio"] == 2026][["Estacion", "Promedio_anual_disponible"]], on="Estacion", how="left")
    fig = px.scatter_map(mapa, lat="Lat", lon="Lon", color="Promedio_anual_disponible", hover_name="Nombre",
                         text="Estacion", hover_data={"Escala": True, "Lat": False, "Lon": False},
                         color_continuous_scale="YlOrRd", zoom=8.7, map_style="open-street-map",
                         center={"lat": mapa["Lat"].mean(), "lon": mapa["Lon"].mean()},
                         labels={"Promedio_anual_disponible": "Promedio 2026"})
    fig.update_traces(marker_size=18, textposition="top center", textfont=dict(size=16, color="#111827"))
    # Los puntos del mapa no admiten borde: un punto oscuro debajo hace de contorno.
    borde = go.Scattermap(lat=mapa["Lat"], lon=mapa["Lon"], mode="markers", hoverinfo="skip", showlegend=False,
                          marker=dict(size=23, color="#111827"))
    fig.add_trace(borde)
    fig.data = fig.data[::-1]
    mostrar(fig, 520)
    st.caption("Ubicación aproximada, leída de los mapas de los boletines. Color: promedio disponible de 2026.")

with tabs[4]:
    st.markdown("""
**Datos.** Boletines semanales del Laboratorio de Análisis y Calidad Atmosférica y Audial del
[MARN](https://marn.gob.gt/calidad-del-aire/). El MARN advierte que los valores de los boletines recientes están
sujetos a validación posterior y pueden cambiar.

**Valores de referencia para PM₂.₅**

| Referencia | 24 horas | Anual |
|---|---|---|
| [Guías de la OMS, 2021](https://www.who.int/news-room/feature-stories/detail/what-are-the-who-air-quality-guidelines) | 15 µg/m³ (percentil 99) | 5 µg/m³ |
| [NOM-025-SSA1-2021, México](https://sidof.segob.gob.mx/notas/docFuente/5633855) | 33 µg/m³ hasta el 25/12/2025; 25 µg/m³ desde el 26/12/2025 | 10 µg/m³ |

La NOM-025 es mexicana y se usa solo como comparación. El porcentaje de días sobre un límite es descriptivo:
no equivale a evaluar el cumplimiento de la norma.

**Limitaciones**
- La red creció con el tiempo: cada estación cubre un período distinto, así que sus promedios no son
  directamente comparables entre sí.
- Desde el boletín 67 (agosto de 2026) el MARN publica valores enteros.
- El Polvo del Sahara se marca por día según el texto del boletín. «Sin mención» no significa que no hubo ingreso.
""")
