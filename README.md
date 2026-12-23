# Los que sostienen: trabajadores extranjeros en España (2026)

Práctica de **M2.859 Visualización de datos** (UOC), Parte II.
Autora: **Sarah Abdelkrim Abdelkrim**.

**Visualización publicada:** https://public.flourish.studio/story/3888519/

Una Flourish Story de 9 diapositivas que responde a la pregunta: *¿cómo condicionan el género, el territorio y la nacionalidad el lugar que ocupan los trabajadores extranjeros en España?*

## Contenido del repositorio

Todos los ficheros están en la carpeta [`PR2_Flourish/`](PR2_Flourish/).

| Fichero | Descripción | Gráfico |
| --- | --- | --- |
| `preparar_datos.py` | Script de Python (pandas) que limpia los datos originales y calcula los indicadores | — |
| `01_serie_mensual_2012_2026.csv` | Serie mensual de afiliados extranjeros y totales, índice enero de 2012 = 100 | G1 |
| `02_provincias.csv` | Indicadores por provincia: % de extranjeros, tasa de afiliación, brecha, % de mujeres, peso del sistema agrario | G3 |
| `03_sectores_espana.csv` | % de extranjeros por sección CNAE-2025 y sistemas especiales Agrario y Hogar | G4 |
| `04_nacionalidades_top25.csv` | Las 25 nacionalidades con más afiliados, por sexo | — |
| `05_regimen_sexo.csv` | % de mujeres entre los afiliados extranjeros por régimen | G5 |
| `06_provincia_sector_largo.csv`, `06b_provincia_sector_ancho.csv` | % de extranjeros por provincia y sector | — |
| `07_provincias_indicadores.geojson` | GeoJSON propio: geometría de las provincias con los indicadores como propiedades (Canarias recolocada) | G2 |
| `08_perfiles_nacionalidad_top40.csv` | Perfil de las 40 nacionalidades principales: % de mujeres, % de autónomos, % en empleo doméstico y agrario | G6 |
| `09_crecimiento_2026_provincias.csv`, `10_crecimiento_2026_sectores.csv` | Crecimiento de la afiliación extranjera de enero a noviembre de 2026 | G7 |
| `datos_originales/` | Datos tal como se extrajeron de las fuentes | — |

## Reproducir los datos

Requiere Python 3 y pandas.

```
pip install pandas
cd PR2_Flourish
python preparar_datos.py
```

Los ficheros se generan en la carpeta `PR2_Flourish/salida/`.

## Fuentes

- **Seguridad Social (TGSS)**, bases PX-Web de afiliados en alta laboral (afiliación media). Tablas de extranjeros 2m, 3m y 5m25, y del total 03m y 04m25. Noviembre de 2026. https://w6.seg-social.es/PXWeb/pxweb/es/
- **INE**, Estadística Continua de Población, tabla 59591: población por provincia, sexo, edad y nacionalidad a 1 de octubre de 2026. https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/59591
- **Geometría de las provincias:** Code for Germany, *click_that_hood* (licencia MIT). https://github.com/codeforgermany/click_that_hood

Los datos de la Seguridad Social y del INE son información pública reutilizable citando la fuente.

## Licencia

El código de este repositorio se publica con licencia MIT (ver `LICENSE`).
