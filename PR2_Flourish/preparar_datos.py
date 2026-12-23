"""
PR2 Visualización de datos (UOC M2.859) - Sarah Abdelkrim
Preparación de datos: trabajadores extranjeros en España (noviembre 2026).

Fuentes:
  - Seguridad Social (TGSS, PX-Web): afiliados medios, extranjeros y totales.
  - INE, Estadística Continua de Población (tabla 59591): población a 1-10-2026.

Entrada:  raw/pr2_datos_segsocial.txt, raw/pr2_datos_ine.txt
Salida:   out/*.csv (listos para Flourish)
"""
import re
import unicodedata
from pathlib import Path

import pandas as pd

RAW, OUT = Path("datos_originales"), Path("salida")
OUT.mkdir(exist_ok=True)


# ---------------------------------------------------------------- lectura
def leer_segsocial(path):
    bloques = path.read_text(encoding="utf-8").split("\n#")
    dic = {}
    for linea in bloques[0].split("\n")[1:]:
        k, v = linea.split("\t", 1)
        dic[k] = v.strip()
    tablas = {}
    for b in bloques[1:]:
        lineas = b.split("\n")
        filas = []
        for l in lineas[1:]:
            if not l:
                continue
            p = l.split(",")
            val = p[-1]
            etiquetas = [dic[x] for x in p[:-1]]
            # "P. ADMINISTRACIÓN PÚBLICA Y DEFENSA; SEGURIDAD SOCIAL..." venía partida en dos
            if "SEGURIDAD SOCIAL OBLIGATORIA" in etiquetas:
                i = etiquetas.index("SEGURIDAD SOCIAL OBLIGATORIA")
                etiquetas[i - 1] += "; SEGURIDAD SOCIAL OBLIGATORIA"
                del etiquetas[i]
            filas.append(etiquetas + [float(val) if val not in ("", "..") else None])
        tablas[lineas[0]] = filas
    return tablas


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)


def codigo(etq):
    m = re.match(r"^(\d+)\.\s*(.*)$", etq)
    return (int(m.group(1)), m.group(2)) if m else (0, etq)


T = leer_segsocial(RAW / "pr2_datos_segsocial.txt")

# ------------------------------------------------- 1. provincias y nombres
ine = pd.read_csv(RAW / "pr2_datos_ine.txt", sep="|")
# nombres oficiales del INE ↔ código de provincia (a partir de la tabla de afiliados totales)
nombres_tot = {}
for f in T["tot"]:
    c, n = codigo(f[1])
    nombres_tot[c] = n
alias = {norm(n): c for c, n in nombres_tot.items()}
alias.update({"totalnacional": 0})
ine["cod"] = ine["provincia"].map(lambda n: alias.get(norm(n)))
assert ine["cod"].notna().all(), ine.loc[ine["cod"].isna(), "provincia"].unique()
ine["cod"] = ine["cod"].astype(int)
nombre = ine.drop_duplicates("cod").set_index("cod")["provincia"].to_dict()

CCAA = {  # código INE de provincia -> comunidad autónoma
    4: "Andalucía", 11: "Andalucía", 14: "Andalucía", 18: "Andalucía", 21: "Andalucía",
    23: "Andalucía", 29: "Andalucía", 41: "Andalucía", 22: "Aragón", 44: "Aragón",
    50: "Aragón", 33: "Asturias", 7: "Illes Balears", 35: "Canarias", 38: "Canarias",
    39: "Cantabria", 2: "Castilla-La Mancha", 13: "Castilla-La Mancha", 16: "Castilla-La Mancha",
    19: "Castilla-La Mancha", 45: "Castilla-La Mancha", 5: "Castilla y León", 9: "Castilla y León",
    24: "Castilla y León", 34: "Castilla y León", 37: "Castilla y León", 40: "Castilla y León",
    42: "Castilla y León", 47: "Castilla y León", 49: "Castilla y León", 8: "Cataluña",
    17: "Cataluña", 25: "Cataluña", 43: "Cataluña", 3: "C. Valenciana", 12: "C. Valenciana",
    46: "C. Valenciana", 6: "Extremadura", 10: "Extremadura", 15: "Galicia", 27: "Galicia",
    32: "Galicia", 36: "Galicia", 28: "Madrid", 30: "Murcia", 31: "Navarra", 1: "País Vasco",
    20: "País Vasco", 48: "País Vasco", 26: "La Rioja", 51: "Ceuta", 52: "Melilla",
}

# ------------------------------------- 2. afiliados por provincia y sector
SECC_CORTO = {
    "A": "Agricultura y pesca", "B": "Ind. extractivas", "C": "Industria manufacturera",
    "D": "Energía", "E": "Agua y residuos", "F": "Construcción", "G": "Comercio",
    "H": "Transporte y almacenamiento", "I": "Hostelería", "J": "Edición y medios",
    "K": "Telecom. e informática", "L": "Finanzas y seguros", "M": "Inmobiliarias",
    "N": "Act. profesionales y técnicas", "O": "Act. administrativas", "P": "Administración pública",
    "Q": "Educación", "R": "Sanidad y servicios sociales", "S": "Arte y ocio",
    "T": "Otros servicios", "U": "Hogares (empleo doméstico)", "V": "Org. extraterritoriales",
}


def seccion(etq):
    if etq.startswith(("TOTAL", "TODAS")):
        return "TOTAL"
    return etq.split(".")[0].strip()


ext = pd.DataFrame(
    [(codigo(f[1])[0], seccion(f[2]), "noUE" if f[4] == "NO UNION" else "total", f[5]) for f in T["ext"]],
    columns=["cod", "secc", "origen", "afil"],
).pivot_table(index=["cod", "secc"], columns="origen", values="afil").reset_index()
ext.columns.name = None
ext = ext.rename(columns={"total": "ext", "noUE": "ext_noUE"})
ext["ext_UE"] = ext["ext"] - ext["ext_noUE"]

tot = pd.DataFrame(
    [(codigo(f[1])[0], seccion(f[3]), f[4]) for f in T["tot"]], columns=["cod", "secc", "total"]
)
ps = ext.merge(tot, on=["cod", "secc"], how="left")
ps["pct_ext"] = 100 * ps["ext"] / ps["total"]

# --------------------------------------------------- 3. sexo por provincia
extsex = pd.DataFrame(
    [(codigo(f[1])[0], f[2], f[3], f[5]) for f in T["extsex"]], columns=["cod", "regimen", "sexo", "afil"]
)
totsex = pd.DataFrame([(codigo(f[1])[0], f[3], f[4]) for f in T["totsex"]], columns=["cod", "sexo", "afil"])

# ------------------------------------------------------------ indicadores
# 3a. por provincia (todos los regímenes para tasas sobre población)
e_all = extsex[extsex.regimen == "TOTAL REGIMEN"].pivot_table(index="cod", columns="sexo", values="afil")
e_all.columns = ["ext_mujeres", "ext_total", "ext_hombres"] if list(e_all.columns) == ["Mujer", "TOTAL SEXO", "Varón"] else e_all.columns
e_all = e_all.rename(columns={"Mujer": "ext_mujeres", "TOTAL SEXO": "ext_total", "Varón": "ext_hombres"})
t_all = totsex.pivot_table(index="cod", columns="sexo", values="afil").rename(
    columns={"Mujer": "tot_mujeres", "Total Sexo": "tot_total", "Varón": "tot_hombres"}
)
pob = ine.pivot_table(index="cod", columns=["nacionalidad", "sexo"], values="poblacion_15_64")
prov = e_all.join(t_all)
prov["pob_ext_15_64"] = pob[("Extranjera", "Total")]
prov["pob_ext_15_64_muj"] = pob[("Extranjera", "Mujeres")]
prov["pob_esp_15_64"] = pob[("Española", "Total")]
prov["pob_total"] = ine[(ine.nacionalidad == "Total") & (ine.sexo == "Total")].set_index("cod")["poblacion_total"]
prov["pob_ext_total"] = ine[(ine.nacionalidad == "Extranjera") & (ine.sexo == "Total")].set_index("cod")["poblacion_total"]

prov["pct_ext_afiliados"] = 100 * prov.ext_total / prov.tot_total
prov["pct_ext_poblacion"] = 100 * prov.pob_ext_total / prov.pob_total
prov["tasa_afil_ext"] = 100 * prov.ext_total / prov.pob_ext_15_64
esp_afil = prov.tot_total - prov.ext_total
prov["tasa_afil_esp"] = 100 * esp_afil / prov.pob_esp_15_64
prov["brecha_tasa"] = prov.tasa_afil_ext - prov.tasa_afil_esp
prov["pct_mujeres_ext"] = 100 * prov.ext_mujeres / prov.ext_total
prov["pct_mujeres_tot"] = 100 * prov.tot_mujeres / prov.tot_total
prov["tasa_afil_ext_muj"] = 100 * prov.ext_mujeres / prov.pob_ext_15_64_muj
prov["tasa_afil_ext_hom"] = 100 * prov.ext_hombres / (prov.pob_ext_15_64 - prov.pob_ext_15_64_muj)
# Peso de los sistemas especiales Agrario y Hogar entre los afiliados extranjeros de cada provincia.
# (La tabla por sección CNAE excluye estos sistemas, así que el perfil agrario se mide aquí.)
reg_prov = extsex[extsex.sexo == "TOTAL SEXO"].pivot_table(index="cod", columns="regimen", values="afil")
prov["pct_agrario_ext"] = 100 * reg_prov["SISTEMA ESPECIAL AGRARIO"] / reg_prov["TOTAL REGIMEN"]
prov["pct_hogar_ext"] = 100 * reg_prov["SISTEMA ESPECIAL EMPLEADOS HOGAR"] / reg_prov["TOTAL REGIMEN"]
prov["perfil"] = prov["pct_agrario_ext"].map(
    lambda x: "Agraria (20 % o más en el Sistema Agrario)" if x >= 20 else "Resto de provincias")
noue = ps[ps.secc == "TOTAL"].set_index("cod")
prov["pct_noUE"] = 100 * noue.ext_noUE / noue.ext

# Sector con mayor coeficiente de especialización (LQ) de extranjeros en cada provincia
lq = ps[(ps.secc != "TOTAL")].copy()
tot_prov = ps[ps.secc == "TOTAL"].set_index("cod")["ext"]
nac = ps[ps.cod == 0].set_index("secc")["ext"]
lq["cuota_prov"] = lq["ext"] / lq["cod"].map(tot_prov)
lq["cuota_nac"] = lq["secc"].map(nac) / nac["TOTAL"]
lq["LQ"] = lq["cuota_prov"] / lq["cuota_nac"]
lq = lq[(lq.cod != 0) & (lq.ext >= 500) & ~lq.secc.isin(["V", "B", "D"])]
top_lq = lq.loc[lq.groupby("cod")["LQ"].idxmax()].set_index("cod")
prov["sector_especializado"] = top_lq["secc"].map(SECC_CORTO)
prov["LQ_sector"] = top_lq["LQ"]

prov = prov.reset_index()
prov.insert(1, "provincia", prov.cod.map(nombre))
prov.insert(2, "ccaa", prov.cod.map(CCAA))

# ----------------------------------------------------- 4. sectores (España)
sec = ps[(ps.cod == 0) & (ps.secc != "TOTAL")].copy()
sec["sector"] = sec.secc.map(SECC_CORTO)
sec["pct_ext"] = 100 * sec.ext / sec.total
sec["pct_ext_UE"] = 100 * sec.ext_UE / sec.total
sec["pct_ext_noUE"] = 100 * sec.ext_noUE / sec.total
sec["cuota_sobre_ext"] = 100 * sec.ext / nac["TOTAL"]
sec = sec[sec.secc != "V"]
sec["grupo"] = "Sección CNAE (RG y RETA)"

# Los sistemas especiales Agrario y Empleados de Hogar no están en la tabla por sección
# (solo RG y RETA). Se añaden como dos filas propias, con sus totales por régimen.
regtot = pd.read_csv(RAW / "totales_regimen_202611.csv").set_index("regimen")
ext_reg = extsex[(extsex.cod == 0) & (extsex.sexo == "TOTAL SEXO")].set_index("regimen")["afil"]
extra = []
for etiqueta, r_ext, r_tot in [
    ("Agricultura: Sistema Especial Agrario", "SISTEMA ESPECIAL AGRARIO", "SISTEMA ESPECIAL AGRARIO"),
    ("Empleo doméstico: Sistema Especial de Hogar", "SISTEMA ESPECIAL EMPLEADOS HOGAR", "SISTEMA ESPECIAL EMPLEADOS HOGAR"),
]:
    e, t = ext_reg[r_ext], regtot.loc[r_tot, "total"]
    extra.append({"secc": "SE", "sector": etiqueta, "ext": e, "total": t, "pct_ext": 100 * e / t,
                  "cuota_sobre_ext": 100 * e / ext_reg["TOTAL REGIMEN"], "grupo": "Sistema especial (RG)"})
sec = pd.concat([sec, pd.DataFrame(extra)], ignore_index=True).sort_values("pct_ext", ascending=False)

# ------------------------------------------------- 5. nacionalidad y sexo
pais = pd.DataFrame([(f[1], f[3], f[4]) for f in T["pais"]], columns=["pais", "sexo", "afil"])
pais = pais.pivot_table(index="pais", columns="sexo", values="afil").rename(
    columns={"Mujer": "mujeres", "TOTAL SEXO": "total", "Varón": "hombres"}
).reset_index()
pais["pais"] = pais["pais"].map(lambda s: codigo(s)[1])
pais = pais[~pais.pais.isin(["TOTAL", "España", "NO CONSTA"])]
pais["pct_mujeres"] = 100 * pais.mujeres / pais.total
pais = pais.sort_values("total", ascending=False)
total_ext_pais = pais.total.sum()
pais["cuota"] = 100 * pais.total / total_ext_pais

# ------------------------------------------------------- 6. régimen y sexo
reg = extsex[extsex.cod == 0].pivot_table(index="regimen", columns="sexo", values="afil").rename(
    columns={"Mujer": "mujeres", "TOTAL SEXO": "total", "Varón": "hombres"}
).reset_index()
reg["pct_mujeres"] = 100 * reg.mujeres / reg.total
reg = reg[reg.total >= 1000]  # se quitan regímenes residuales (Mar c. propia, Minería)
NOMBRE_REG = {"TOTAL REGIMEN": "Total", "RÉGIMEN GENERAL": "Régimen General (resto)",
              "SISTEMA ESPECIAL AGRARIO": "Sistema Especial Agrario",
              "SISTEMA ESPECIAL EMPLEADOS HOGAR": "Sistema Especial Hogar",
              "RÉGIMEN ESPECIAL TRABAJADORES AUTÓNOMOS(NO SETA)": "Autónomos",
              "RÉGIMEN ESPECIAL TRABAJADORES AUTÓNOMOS(SETA)": "Autónomos agrarios (SETA)",
              "RÉGIMEN ESPECIAL DEL MAR(CUENTA AJENA)": "Régimen del Mar"}
reg["regimen"] = reg["regimen"].map(NOMBRE_REG).fillna(reg["regimen"])
reg = reg.sort_values("pct_mujeres", ascending=False)

# ------------------------------------------------------- 7. serie mensual
def serie(nombre_tabla, col_sexo):
    s = pd.DataFrame([(f[0], f[col_sexo], f[-1]) for f in T[nombre_tabla]], columns=["mes", "sexo", "afil"])
    return s.pivot_table(index="mes", columns="sexo", values="afil")

se = serie("serie_ext", 3).rename(columns={"Mujer": "ext_mujeres", "TOTAL SEXO": "ext_total", "Varón": "ext_hombres"})
st = serie("serie_tot", 3).rename(columns={"Mujer": "tot_mujeres", "Total Sexo": "tot_total", "Varón": "tot_hombres"})
ser = se.join(st).reset_index()
ser["fecha"] = pd.to_datetime(ser.mes, format="%Y%m").dt.strftime("%Y-%m")
ser["pct_ext"] = 100 * ser.ext_total / ser.tot_total
ser["pct_mujeres_ext"] = 100 * ser.ext_mujeres / ser.ext_total
ser["pct_mujeres_tot"] = 100 * ser.tot_mujeres / ser.tot_total
ser["indice_ext_2012"] = 100 * ser.ext_total / ser.ext_total.iloc[0]
ser["indice_tot_2012"] = 100 * ser.tot_total / ser.tot_total.iloc[0]

# ---------------------------------------------------------------- salida
R = lambda df, n=1: df.round(n)
R(ser[["fecha", "ext_total", "ext_mujeres", "ext_hombres", "tot_total", "pct_ext",
       "pct_mujeres_ext", "pct_mujeres_tot", "indice_ext_2012", "indice_tot_2012"]], 2).to_csv(
    OUT / "01_serie_mensual_2012_2026.csv", index=False)
R(prov[prov.cod != 0].sort_values("cod"), 2).to_csv(OUT / "02_provincias.csv", index=False)
R(sec[["secc", "sector", "grupo", "ext", "ext_UE", "ext_noUE", "total", "pct_ext", "pct_ext_UE",
       "pct_ext_noUE", "cuota_sobre_ext"]], 2).to_csv(OUT / "03_sectores_espana.csv", index=False)
R(pais.head(25)[["pais", "total", "mujeres", "hombres", "pct_mujeres", "cuota"]], 2).to_csv(
    OUT / "04_nacionalidades_top25.csv", index=False)
R(reg, 2).to_csv(OUT / "05_regimen_sexo.csv", index=False)
# matriz provincia x sector (% extranjeros) para el mapa de calor
mat = ps[(ps.cod != 0) & (ps.secc != "TOTAL") & ~ps.secc.isin(["V"])].copy()
mat["provincia"] = mat.cod.map(nombre)
mat["sector"] = mat.secc.map(SECC_CORTO)
R(mat[["cod", "provincia", "secc", "sector", "ext", "total", "pct_ext"]], 2).to_csv(
    OUT / "06_provincia_sector_largo.csv", index=False)
mat.pivot_table(index="provincia", columns="sector", values="pct_ext").round(1).reset_index().to_csv(
    OUT / "06b_provincia_sector_ancho.csv", index=False)

# ----------------------- 7b. bloque 2: país x régimen y series de 2026
def leer_bloque2(path):
    out = {}
    for b in path.read_text(encoding="utf-8").split("#")[1:]:
        lineas = b.split("\n")
        out[lineas[0]] = [l.split("|") for l in lineas[1:] if l]
    return out

B2 = leer_bloque2(RAW / "pr2_datos_segsocial_2.txt")
REG_CORTO = {"TOTAL REGIMEN": "total", "RÉGIMEN GENERAL": "general",
             "SISTEMA ESPECIAL AGRARIO": "agrario", "SISTEMA ESPECIAL EMPLEADOS HOGAR": "hogar",
             "RÉGIMEN ESPECIAL TRABAJADORES AUTÓNOMOS(NO SETA)": "autonomos",
             "RÉGIMEN ESPECIAL TRABAJADORES AUTÓNOMOS(SETA)": "autonomos"}

# O3. Perfiles por nacionalidad: feminización, autoempleo y peso de hogar/agrario
pr = pd.DataFrame(B2["pais_regimen"], columns=["mes", "pais", "regimen", "sexo", "afil"])
pr["afil"] = pd.to_numeric(pr["afil"], errors="coerce").fillna(0)
pr["pais"] = pr["pais"].map(lambda s: codigo(s)[1])
pr["reg"] = pr["regimen"].map(REG_CORTO).fillna("otros")
pr = pr[~pr.pais.isin(["TOTAL", "España", "NO CONSTA"])]
tt = pr[pr.sexo == "TOTAL SEXO"].pivot_table(index="pais", columns="reg", values="afil", aggfunc="sum")
mu = pr[(pr.sexo == "Mujer") & (pr.reg == "total")].set_index("pais")["afil"]
perf = pd.DataFrame({
    "afiliados": tt["total"],
    "pct_mujeres": 100 * mu / tt["total"],
    "tasa_autoempleo": 100 * tt["autonomos"] / tt["total"],
    "pct_hogar": 100 * tt["hogar"] / tt["total"],
    "pct_agrario": 100 * tt["agrario"] / tt["total"],
}).sort_values("afiliados", ascending=False)
CONT = {  # continente de las 40 nacionalidades con más afiliados
    "Marruecos": "África", "Senegal": "África", "Malí": "África", "Argelia": "África", "Gambia": "África",
    "Nigeria": "África", "Guinea": "África", "Ghana": "África", "Mauritania": "África",
    "Colombia": "América", "Venezuela": "América", "Perú": "América", "Honduras": "América",
    "Ecuador": "América", "Paraguay": "América", "Argentina": "América", "Brasil": "América",
    "Cuba": "América", "Nicaragua": "América", "Bolivia": "América", "República Dominicana": "América",
    "México": "América", "Chile": "América", "Uruguay": "América", "El Salvador": "América",
    "Guatemala": "América", "Estados Unidos de América": "América",
    "Rumania": "Europa (UE)", "Italia": "Europa (UE)", "Portugal": "Europa (UE)", "Francia": "Europa (UE)",
    "Alemania": "Europa (UE)", "Bulgaria": "Europa (UE)", "Polonia": "Europa (UE)", "Países Bajos": "Europa (UE)",
    "Bélgica": "Europa (UE)", "Irlanda": "Europa (UE)",
    "Reino Unido": "Europa (no UE)", "Ucrania": "Europa (no UE)", "Rusia, (la) Federación de": "Europa (no UE)",
    "Georgia": "Europa (no UE)", "Albania": "Europa (no UE)",
    "China": "Asia", "Pakistán": "Asia", "India": "Asia", "Filipinas": "Asia", "Bangladesh": "Asia", "Nepal": "Asia",
}
perf = perf.head(40).reset_index()
perf["pais"] = perf["pais"].replace({
    "Rusia, (la) Federación de": "Rusia", "Estados Unidos de América (los)": "EE. UU.",
    "Bolivia (Estado Plurinacional de)": "Bolivia", "Filipinas (las)": "Filipinas",
    "Dominicana, (la) República": "R. Dominicana", "Países Bajos (los)": "Países Bajos",
    "Gambia (la)": "Gambia", "Bangladés": "Bangladesh"})
CONT.update({"Rusia": "Europa (no UE)", "EE. UU.": "América", "R. Dominicana": "América"})
perf["continente"] = perf["pais"].map(CONT).fillna("Otros")

# O4. Dinámica de 2026: crecimiento ene→nov por provincia y por sección (RG y RETA)
mp = pd.DataFrame([(r[0], codigo(r[1])[0], float(r[-1])) for r in B2["mes_provincia"]], columns=["mes", "cod", "afil"])
mp = mp.pivot_table(index="cod", columns="mes", values="afil")
creci_prov = pd.DataFrame({"provincia": mp.index.map(lambda c: nombre.get(c, "España")),
                           "ene_2026": mp["202601"], "nov_2026": mp["202611"],
                           "max_mes": mp.max(axis=1), "min_mes": mp.min(axis=1)})
creci_prov["crec_ene_nov_pct"] = 100 * (creci_prov.nov_2026 / creci_prov.ene_2026 - 1)
creci_prov["ccaa"] = creci_prov.index.map(lambda c: CCAA.get(c, "España"))
msec = pd.DataFrame([(r[0], seccion(";".join(r[2:-3])), float(r[-1])) for r in B2["mes_seccion"]],
                    columns=["mes", "secc", "afil"]).pivot_table(index="secc", columns="mes", values="afil")
creci_sec = pd.DataFrame({"sector": msec.index.map(lambda s: SECC_CORTO.get(s, "Total")),
                          "ene_2026": msec["202601"], "nov_2026": msec["202611"]})
creci_sec["crec_ene_nov_pct"] = 100 * (creci_sec.nov_2026 / creci_sec.ene_2026 - 1)
creci_sec["aumento"] = creci_sec.nov_2026 - creci_sec.ene_2026
creci_sec = creci_sec.drop(index=["V"], errors="ignore").sort_values("aumento", ascending=False)

R(perf, 2).to_csv(OUT / "08_perfiles_nacionalidad_top40.csv", index=False)
R(creci_prov.sort_values("crec_ene_nov_pct", ascending=False).reset_index(), 2).to_csv(
    OUT / "09_crecimiento_2026_provincias.csv", index=False)
R(creci_sec.reset_index(), 2).to_csv(OUT / "10_crecimiento_2026_sectores.csv", index=False)

# --------------------------- 8. GeoJSON enriquecido (dato semiestructurado)
# Geometrías: provincias de España (Code for Germany, "click_that_hood", licencia MIT).
# Se añaden los indicadores como propiedades de cada provincia y se redondean
# las coordenadas a 3 decimales (~100 m) para aligerar el fichero.
import json

geo = json.loads((RAW / "spain-provinces.geojson").read_text(encoding="utf-8"))
campos = ["provincia", "ccaa", "ext_total", "tot_total", "pct_ext_afiliados", "pct_ext_poblacion",
          "tasa_afil_ext", "tasa_afil_esp", "brecha_tasa", "pct_mujeres_ext", "pct_mujeres_tot",
          "pct_noUE", "sector_especializado", "LQ_sector"]
ind = prov.set_index("cod")[campos].round(2)


def redondear(c):
    return [redondear(x) for x in c] if isinstance(c[0], list) else [round(c[0], 3), round(c[1], 3)]


def desplazar(c, dx, dy):
    return [desplazar(x, dx, dy) for x in c] if isinstance(c[0], list) else [c[0] + dx, c[1] + dy]


for f in geo["features"]:
    cod = int(f["properties"]["cod_prov"])
    # Canarias (35 y 38) se acercan a la península como recuadro (práctica habitual en mapas de España)
    if cod in (35, 38):
        f["geometry"]["coordinates"] = desplazar(f["geometry"]["coordinates"], 5.5, 6.8)
    props = {"cod_prov": cod}
    props.update({k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)) for k, v in ind.loc[cod].items()})
    f["properties"] = props
    f["geometry"]["coordinates"] = redondear(f["geometry"]["coordinates"])
(OUT / "07_provincias_indicadores.geojson").write_text(json.dumps(geo, ensure_ascii=False), encoding="utf-8")

# resumen para el guion
n = prov[prov.cod == 0].iloc[0]
print(f"Afiliados extranjeros (todos los regímenes, nov-26): {n.ext_total:,.0f} de {n.tot_total:,.0f} = {n.pct_ext_afiliados:.1f} %")
print(f"Población extranjera: {n.pct_ext_poblacion:.1f} % | tasa afiliación ext {n.tasa_afil_ext:.1f} % vs esp {n.tasa_afil_esp:.1f} %")
print(f"Mujeres: {n.pct_mujeres_ext:.1f} % de afiliados extranjeros vs {n.pct_mujeres_tot:.1f} % del total")
print(f"Serie: ext x{ser.indice_ext_2012.iloc[-1]/100:.2f} desde ene-2012; total x{ser.indice_tot_2012.iloc[-1]/100:.2f}")
print(f"Crecimiento ene→nov 2026 (RG y RETA): {creci_prov.loc[0, 'crec_ene_nov_pct']:.1f} %")
print("Ficheros:", sorted(p.name for p in OUT.glob("*.csv")))
