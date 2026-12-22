# Calidad del aire (PM₂.₅) en Guatemala, 2025–2026

Base de datos y app web con los promedios de 24 horas de PM₂.₅ que publica el Ministerio de Ambiente y Recursos
Naturales (MARN) de Guatemala, extraídos de **85 boletines semanales en PDF** (5 de mayo de 2025 al 13 de diciembre
de 2026): 1,680 registros de 6 estaciones.

**Autor:** Rodrigo Alejandro Pellecer Godoy, Ingeniero Ambiental ·
[LinkedIn](https://www.linkedin.com/in/rodrigo-pellecer/) · [GitHub](https://github.com/rodrigopell)

**App en línea:** <https://calidad-aire-pm25-guatemala-hwrmkl5ioqnkaayoejrnh7.streamlit.app>

![Vista pública de la app: promedios mensuales y anuales por estación](docs/app.png)

## Resultados

Promedio anual disponible, es decir, el promedio de los días publicados en cada año:

| Estación | Año | Período | Días con dato | Promedio (µg/m³) | Máximo 24 h | Días sobre la OMS (15) | ¿Comparable con límite anual? |
|---|---|---|---:|---:|---:|---:|---|
| ASL | 2026 | 01/05/2026 a 13/12/2026 | 220 | 22.2 | 48.0 | 81 % | No |
| I21 | 2025 | 29/09/2025 a 31/12/2025 | 94 | 10.0 | 28.7 | 13 % | No |
| I21 | 2026 | 01/01/2026 a 22/05/2026 | 133 | 16.2 | 46.4 | 44 % | No |
| LAM | 2025 | 05/05/2025 a 31/12/2025 | 241 | 12.6 | 45.6 | 26 % | No |
| LAM | 2026 | 01/01/2026 a 13/12/2026 | 340 | 13.5 | 50.6 | 29 % | Sí |
| UM2 | 2026 | 16/02/2026 a 13/12/2026 | 293 | 12.4 | 50.6 | 26 % | Sí |
| UMV | 2026 | 16/02/2026 a 13/12/2026 | 293 | 16.4 | 54.3 | 45 % | Sí |
| URL | 2025 | 28/07/2025 a 07/12/2025 | 17 | 11.1 | 22.6 | 12 % | No |
| URL | 2026 | 14/01/2026 a 16/11/2026 | 49 | 12.4 | 42.9 | 22 % | No |

- Solo LAM, UM2 y UMV en 2026 tienen datos suficientes (75 % en al menos tres trimestres, criterio de la
  NOM-025-SSA1-2021) para compararse con un límite anual. Las tres superan los 5 µg/m³ de la OMS y los 10 µg/m³ de la NOM-025.
- Las estaciones del área metropolitana suben y bajan juntas (ρ de Spearman entre 0.87 y 0.98). Santa Lucía
  Cotzumalguapa (ASL) casi no se relaciona con ellas (ρ entre 0.02 y 0.23).
- Las estaciones cubren períodos distintos, así que sus promedios no se deben comparar directamente entre sí.

## Qué es abierto y qué requiere autorización

| Abierto en este repositorio | Con autorización |
|---|---|
| Código de extracción y de la app | Serie diaria completa |
| Promedios mensuales y anuales, correlaciones | Escalas de tiempo de una semana a todo el período |
| Muestra diaria de junio de 2026 | Descarga de datos |

La base completa se guarda aparte y no se publica aquí. Para pedir acceso, escríbeme por
[LinkedIn](https://www.linkedin.com/in/rodrigo-pellecer/).

## Fuentes y valores de referencia

| Referencia | PM₂.₅, 24 horas | PM₂.₅, anual |
|---|---|---|
| [Guías de la OMS, 2021](https://www.who.int/news-room/feature-stories/detail/what-are-the-who-air-quality-guidelines) | 15 µg/m³ (percentil 99) | 5 µg/m³ |
| [NOM-025-SSA1-2021, México](https://sidof.segob.gob.mx/notas/docFuente/5633855) | 33 µg/m³ hasta el 25/12/2025; 25 µg/m³ desde el 26/12/2025 | 10 µg/m³ |

- **Datos:** [MARN, Calidad del aire](https://marn.gob.gt/calidad-del-aire/), Laboratorio de Análisis y Calidad
  Atmosférica y Audial.
- El límite de 24 horas de la NOM-025 baja por etapas (41, 33 y 25 µg/m³ en los años 1, 3 y 5) desde su entrada en
  vigor, el 26 de diciembre de 2021. Las fechas de la tabla se calcularon a partir de esa regla.
- La NOM-025 es mexicana y se usa solo como comparación. En septiembre de 2025 Guatemala
  [elaboraba su primer reglamento de calidad del aire](https://www.unep.org/es/noticias-y-reportajes/destacado-tecnico/guatemala-avanza-hacia-una-regulacion-para-un-aire-mas).

## Limitaciones de los datos

- El MARN advierte que los valores de los boletines recientes están sujetos a validación posterior.
- Desde el boletín 67 (agosto de 2026) los promedios se publican como números enteros.
- URL usa un equipo de referencia con cerca de una muestra por semana; las demás estaciones miden de forma continua.
- El Polvo del Sahara se marca por día según el texto de cada boletín. «Sin mención» no significa que no hubo ingreso.
- Las coordenadas del mapa son aproximadas: se leyeron de los mapas de los boletines.

## Estructura

```text
app.py                          App web (Streamlit)
scripts/extraer_boletines.py    PDF del MARN -> base diaria
scripts/generar_publicos.py     Base diaria -> archivos abiertos de data/
data/                           Promedios, correlaciones y muestra diaria
tests/                          Pruebas
```

## Uso

```bash
pip install -r requirements.txt
streamlit run app.py
```

Para reconstruir la base, descarga los boletines de la página del MARN en una carpeta y ejecuta:

```bash
python scripts/extraer_boletines.py CARPETA_CON_PDF marn_pm25_diario_2025_2026.csv
python scripts/generar_publicos.py marn_pm25_diario_2025_2026.csv
```

La vista completa de la app necesita las claves de `.streamlit/secrets.toml.example`. Sin ellas, la app muestra solo
la vista pública.

## Próxima fase

Agregar meteorología (INSIVUMEH y ERA5) y analizar su relación con el PM₂.₅, en continuidad con mi tesis sobre PM₂.₅
en Quintana Roo.

## Summary in English

ETL pipeline and Streamlit app for daily PM₂.₅ data from Guatemala's Ministry of Environment (MARN), extracted from 85
weekly PDF bulletins (May 2025 to December 2026, 1,680 records, 6 stations) and compared with the WHO 2021 guidelines
and Mexico's NOM-025-SSA1-2021. Code, monthly and annual averages and a one-month daily sample are open; the full daily
series is available on request.
