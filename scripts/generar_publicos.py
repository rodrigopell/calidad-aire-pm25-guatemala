"""
Genera los archivos abiertos (data/) a partir de la base diaria completa, que es privada.

Uso:
    python scripts/generar_publicos.py BASE_COMPLETA.csv
"""
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import spearmanr

DATOS = Path(__file__).resolve().parent.parent / "data"
MES_MUESTRA = "2026-06"
CONTINUAS = ["LAM", "I21", "UM2", "UMV", "ASL"]


def percentil_99(valores: pd.Series) -> float:
    """NOM-025-SSA1-2021, 4.2.3.3: 1.er valor más alto con n<=100, 2.º con n<=200, etc."""
    return valores.sort_values(ascending=False).iloc[(len(valores) - 1) // 100]


def resumen_anual(df: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for (est, anio), g in df.groupby(["Estacion", "Anio"]):
        # Suficiencia (NOM-025, 4.2.2): 75 % de muestras en al menos tres trimestres.
        # URL toma una muestra cada 6 días aproximadamente, no diaria.
        cada = 6 if est == "URL" else 1
        validos = 0
        for q, gq in g.groupby(g["Fecha"].dt.quarter):
            inicio, fin = pd.Period(f"{anio}Q{q}").start_time, pd.Period(f"{anio}Q{q}").end_time
            esperadas = ((fin - inicio).days + 1) / cada
            validos += len(gq) / esperadas >= 0.75
        suficiente = validos >= 3
        v = g["PM25_ug_m3"]
        filas.append({
            "Estacion": est, "Anio": anio,
            "Desde": g["Fecha"].min().date(), "Hasta": g["Fecha"].max().date(),
            "Dias_con_dato": len(g), "Trimestres_suficientes": validos,
            "Comparable_con_limite_anual": "Sí" if suficiente else "No",
            "Promedio_anual_disponible": round(v.mean(), 2), "Maximo_24h": v.max(),
            "Percentil_99": percentil_99(v) if suficiente else None,
            "Pct_dias_sobre_OMS_24h": round((g["Excede_OMS_24h"] == "Sí").mean() * 100, 1),
            "Pct_dias_sobre_NOM025_24h": round((g["Excede_NOM025_24h"] == "Sí").mean() * 100, 1),
        })
    return pd.DataFrame(filas)


def correlaciones(df: pd.DataFrame) -> pd.DataFrame:
    ancho = df.pivot(index="Fecha", columns="Estacion", values="PM25_ug_m3")
    filas = []
    for i, a in enumerate(CONTINUAS):
        for b in CONTINUAS[i + 1:]:
            par = ancho[[a, b]].dropna()
            if len(par) < 10:
                continue
            rho, p = spearmanr(par[a], par[b])
            filas.append({"Estacion_A": a, "Estacion_B": b, "Rho": round(rho, 3),
                          "p_valor": float(f"{p:.2e}"), "Dias_en_comun": len(par)})
    return pd.DataFrame(filas)


def main(ruta: str) -> None:
    df = pd.read_csv(ruta, encoding="utf-8-sig", parse_dates=["Fecha"])
    DATOS.mkdir(exist_ok=True)
    mensual = (df.assign(Periodo=df["Fecha"].dt.strftime("%Y-%m"))
                 .groupby(["Periodo", "Estacion"])["PM25_ug_m3"]
                 .agg(Dias_con_dato="count", Promedio="mean", Maximo_24h="max").round(2).reset_index())
    muestra = df[df["Fecha"].dt.strftime("%Y-%m") == MES_MUESTRA]
    for nombre, tabla in {
        "promedio_mensual": mensual, "promedio_anual_disponible": resumen_anual(df),
        "correlacion_spearman": correlaciones(df), f"muestra_diaria_{MES_MUESTRA}": muestra,
    }.items():
        tabla.to_csv(DATOS / f"{nombre}.csv", index=False, encoding="utf-8-sig")
        print(f"{nombre}: {len(tabla)} filas")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
