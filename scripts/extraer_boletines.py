"""
ETL: PM2.5 diario (promedio de 24 h) desde los boletines semanales del MARN Guatemala.

Fuente: https://marn.gob.gt/calidad-del-aire/
Autor: Rodrigo Alejandro Pellecer Godoy (https://github.com/rodrigopell)

Uso:
    python scripts/extraer_boletines.py CARPETA_CON_PDF SALIDA.csv
"""
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import pdfplumber

DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
         "Septiembre", "Octubre", "Noviembre", "Diciembre"]
CONTINUAS = {"LAM", "I21", "UM2", "UMV", "ASL"}

OMS_24H = 15.0

# NOM-025-SSA1-2021 (México), Tabla 1: el límite de 24 h baja por etapas desde su
# entrada en vigor, el 26/12/2021. Año 1: 41, Año 3: 33, Año 5: 25 µg/m³.
NOM_ETAPAS = [(date(2025, 12, 26), 25.0), (date(2023, 12, 26), 33.0), (date(2021, 12, 26), 41.0)]

# Días con ingreso de Polvo del Sahara según el texto de cada boletín (0 = lunes).
# Lista vacía: el boletín afirma que no hubo ingreso. Boletín ausente: no lo menciona.
TODA = list(range(7))
SAHARA = {
    4: [4, 5], 5: [4, 5], 8: [0, 1, 2], 9: [3, 4, 5], 10: [1, 2, 4, 5, 6], 11: TODA,
    12: [0, 1, 2, 3, 4], 13: [0, 1, 3, 4, 5, 6], 14: TODA, 15: [0, 1, 2, 4, 5, 6],
    16: [0, 1, 2, 5, 6], 17: [0, 1, 2, 3], 18: [2, 3, 4, 5, 6], 19: [], 20: [], 21: [4],
    22: [], 23: [], 24: [], 56: TODA, 58: [5, 6], 59: [6], 61: [5, 6], 62: [0, 1, 5, 6],
    63: [0, 1, 2, 6], 64: [0, 1, 4, 5, 6], 65: TODA, 66: [0, 1, 2, 5, 6],
    67: [0, 1, 4, 5, 6], 68: [0, 1, 4, 5, 6], 69: TODA, 70: [4, 5, 6], 71: [2, 6],
    72: TODA, 73: [0, 1, 2, 3, 4],
}


def lunes_del_boletin(n: int) -> date:
    """El 35 (29-31 dic 2025) y el 36 (1-4 ene 2026) comparten la misma semana."""
    if n <= 35:
        return date(2025, 5, 5) + timedelta(weeks=n - 1)
    return date(2025, 12, 29) + timedelta(weeks=n - 36)


def limite_nom(f: date) -> float:
    return next(v for desde, v in NOM_ETAPAS if f >= desde)


def polvo_sahara(f: date) -> str:
    lunes = f - timedelta(days=f.weekday())
    n = (lunes - date(2025, 5, 5)).days // 7 + 1
    if lunes >= date(2025, 12, 29):
        n = (lunes - date(2025, 12, 29)).days // 7 + 36
    if n not in SAHARA:
        return "Sin mención"
    return "Sí" if f.weekday() in SAHARA[n] else "No"


def numero(s: str):
    s = s.replace(",", ".")
    return float(s) if re.fullmatch(r"\d+(\.\d+)?", s) else None


def registro(f: date, estacion: str, valor: float, boletin: int) -> dict:
    limite = limite_nom(f)
    return {
        "Fecha": f.isoformat(), "Anio": f.year, "Mes_Num": f.month, "Mes": MESES[f.month - 1],
        "Semana_ISO": f.isocalendar()[1], "Dia_Semana": DIAS[f.weekday()], "Boletin_No": boletin,
        "Departamento": "Escuintla" if estacion == "ASL" else "Guatemala", "Estacion": estacion,
        "Tipo_Monitoreo": "Referencia (1 muestra por semana)" if estacion == "URL" else "Continuo",
        "PM25_ug_m3": valor,
        "Excede_OMS_24h": "Sí" if valor > OMS_24H else "No",
        "Limite_NOM025_24h": limite,
        "Excede_NOM025_24h": "Sí" if valor > limite else "No",
        "Polvo_Sahara": polvo_sahara(f),
    }


def leer_boletin(ruta: Path, n: int) -> list[dict]:
    lunes, filas = lunes_del_boletin(n), []
    with pdfplumber.open(ruta) as pdf:
        # La fecha impresa debe coincidir con la calculada a partir del número de boletín.
        texto = re.sub(r"\s+", " ", pdf.pages[0].extract_text() or "")
        m = re.search(r"semana del (\d{1,2}) ", texto)
        primer_dia = date(2026, 1, 1) if n == 36 else lunes
        if not m or int(m.group(1)) != primer_dia.day:
            raise ValueError(f"Boletín {n}: la fecha impresa no coincide con {primer_dia}")

        tablas = [[(c or "").replace("\n", " ").strip() for c in fila]
                  for pagina in pdf.pages for t in pagina.extract_tables() for fila in t]

    asl = [f for f in tablas if len(f) >= 9 and f[1] == "ASL"]
    for fila in tablas:
        if len(fila) >= 9 and fila[1] in CONTINUAS:
            # El boletín 54 trae dos tablas de ASL; la primera es del 1 al 3 de mayo.
            base = lunes - timedelta(weeks=1) if len(asl) == 2 and fila is asl[0] else lunes
            for i, celda in enumerate(fila[2:9]):
                if (v := numero(celda)) is not None:
                    filas.append(registro(base + timedelta(days=i), fila[1], v, n))
        else:
            # Solo la tabla de URL trae fechas. Con dos muestras, la segunda fila llega sin
            # el nombre de la estación (celda combinada), así que se identifica por la fecha.
            fecha = next((c for c in fila if re.fullmatch(r"\d{1,2}/\d{2}/\d{4}", c)), None)
            valor = next((v for c in fila if (v := numero(c)) is not None), None)
            if fecha and valor is not None:
                filas.append(registro(datetime.strptime(fecha, "%d/%m/%Y").date(), "URL", valor, n))
    return filas


def extraer(carpeta: Path) -> pd.DataFrame:
    por_numero = {}
    for ruta in sorted(carpeta.rglob("*.pdf")):
        if m := re.match(r"(\d+)-", ruta.name):
            por_numero.setdefault(int(m.group(1)), ruta)
    if not por_numero:
        raise SystemExit(f"No hay boletines PDF en {carpeta}")
    if faltan := sorted(set(range(1, max(por_numero) + 1)) - set(por_numero)):
        print("Aviso, faltan los boletines:", faltan)

    numeros = sorted(por_numero)
    with ProcessPoolExecutor() as procesos:
        lotes = procesos.map(leer_boletin, [por_numero[n] for n in numeros], numeros)
        df = pd.DataFrame([r for lote in lotes for r in lote])
    choques = df.groupby(["Fecha", "Estacion"])["PM25_ug_m3"].nunique()
    if (choques > 1).any():
        raise ValueError(f"Valores distintos para una misma fecha y estación:\n{choques[choques > 1]}")
    return (df.drop_duplicates(["Fecha", "Estacion"])
              .sort_values(["Fecha", "Estacion"]).reset_index(drop=True))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base = extraer(Path(sys.argv[1]))
    destino = Path(sys.argv[2])
    destino.parent.mkdir(parents=True, exist_ok=True)
    base.to_csv(destino, index=False, encoding="utf-8-sig")
    print(f"{len(base)} registros guardados en {destino}")
