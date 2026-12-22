import sys
from datetime import date
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
from extraer_boletines import limite_nom, lunes_del_boletin, polvo_sahara  # noqa: E402
from generar_publicos import percentil_99  # noqa: E402


def test_fechas_de_boletin():
    assert lunes_del_boletin(35) == lunes_del_boletin(36) == date(2025, 12, 29)
    assert lunes_del_boletin(85) == date(2026, 12, 7)


def test_limite_nom_por_etapas():
    assert limite_nom(date(2025, 12, 25)) == 33
    assert limite_nom(date(2025, 12, 26)) == 25


def test_polvo_sahara_por_dia():
    assert polvo_sahara(date(2025, 7, 28)) == "Sí"      # boletín 13, lunes
    assert polvo_sahara(date(2025, 7, 30)) == "No"      # boletín 13, miércoles exceptuado
    assert polvo_sahara(date(2026, 1, 15)) == "Sin mención"


def test_percentil_99_por_rango():
    s = pd.Series(range(1, 341))
    assert percentil_99(s[:100]) == 100
    assert percentil_99(s) == 337


def test_no_hay_base_completa_en_el_repositorio():
    muestra = pd.read_csv(RAIZ / "data" / "muestra_diaria_2026-06.csv", encoding="utf-8-sig")
    assert muestra["Fecha"].str.startswith("2026-06").all()
    for f in (RAIZ / "data").glob("*.csv"):
        assert len(pd.read_csv(f)) < 200, f.name
