"""Genera la base de datos de grupos y páginas de Facebook de la alcaldía Miguel Hidalgo.

Entrada:  datos_grupos.csv  (registros encontrados)
Salida:   base_grupos_facebook_miguel_hidalgo.xlsx  y  base_grupos_facebook_miguel_hidalgo.csv

Uso:  python3 generar_base.py
"""
import csv
import re
from collections import Counter
from pathlib import Path
from urllib.parse import quote

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

AQUI = Path(__file__).parent
ENTRADA = AQUI / "datos_grupos.csv"
SALIDA_XLSX = AQUI / "base_grupos_facebook_miguel_hidalgo.xlsx"
SALIDA_CSV = AQUI / "base_grupos_facebook_miguel_hidalgo.csv"

# Colonias de la alcaldía Miguel Hidalgo (incluye secciones y ampliaciones más usadas).
COLONIAS = [
    "10 de Abril", "Agricultura", "Ahuehuetes Anáhuac", "América", "Ampliación Daniel Garza",
    "Ampliación Granada", "Ampliación Popo", "Ampliación Torre Blanca", "Anáhuac I Sección",
    "Anáhuac II Sección", "Anzures", "Argentina Antigua", "Argentina Poniente",
    "Bosque de Chapultepec", "Bosques de las Lomas", "Chapultepec Morales", "Cuauhtémoc Pensil",
    "Daniel Garza", "Deportivo Pensil", "Dos Lagos", "Escandón I Sección", "Escandón II Sección",
    "Francisco I. Madero", "Granada", "Huasteca", "Huichapan", "Ignacio Manuel Altamirano",
    "Irrigación", "Lago Norte", "Lago Sur", "Legaria", "Lomas Altas", "Lomas de Bezares",
    "Lomas de Chapultepec", "Lomas de Reforma", "Lomas de Sotelo", "Lomas Hermosa",
    "Lomas Virreyes", "Los Manzanos", "Manuel Ávila Camacho", "Mariano Escobedo",
    "Modelo Pensil", "Molino del Rey", "Nextitla", "Nueva Anzures", "Observatorio",
    "Pensil Norte", "Pensil San Juanico", "Pensil Sur", "Peralitos", "Periodista",
    "Plutarco Elías Calles", "Polanco I Sección", "Polanco II Sección", "Polanco III Sección",
    "Polanco IV Sección", "Polanco V Sección", "Popo", "Popotla", "Real de las Lomas",
    "Reforma Pensil", "Reforma Social", "San Diego Ocoyoacac", "San Joaquín", "San Juanico",
    "San Lorenzo Tlaltenango", "San Miguel Chapultepec I Sección",
    "San Miguel Chapultepec II Sección", "Santo Tomás", "Tacuba", "Tacubaya", "Tlaxpana",
    "Torre Blanca", "Un Hogar para Nosotros", "Ventura Pérez de Alva", "Verónica Anzures",
]

GENERALES = [
    "Miguel Hidalgo CDMX vecinos", "Alcaldía Miguel Hidalgo", "Miguel Hidalgo compra venta",
    "Miguel Hidalgo empleos", "Miguel Hidalgo emprendedores", "Miguel Hidalgo mascotas perdidas",
    "Miguel Hidalgo seguridad vecinal", "Miguel Hidalgo servicios oficios",
]

ORDEN_CATEGORIA = {"Vecinal": 0, "Comercio / servicios": 1, "Cultural": 2, "Institucional": 3}
ORDEN_ALCANCE = {"General alcaldía": 0, "Varias colonias": 1, "Colonia": 2}

AZUL = PatternFill("solid", fgColor="1F4E78")
VERDE = PatternFill("solid", fgColor="E2EFDA")
AMARILLO = PatternFill("solid", fgColor="FFF2CC")
GRIS = PatternFill("solid", fgColor="EDEDED")
BLANCO = Font(color="FFFFFF", bold=True)
LINK = Font(color="0563C1", underline="single")


def busqueda_grupos(texto):
    return "https://www.facebook.com/search/groups/?q=" + quote(texto)


def busqueda_paginas(texto):
    return "https://www.facebook.com/search/pages/?q=" + quote(texto)


def encabezado(ws, columnas, anchos):
    ws.append(columnas)
    for i, ancho in enumerate(anchos, 1):
        c = ws.cell(row=1, column=i)
        c.fill, c.font = AZUL, BLANCO
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(i)].width = ancho
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(columnas))}1"


def poner_link(celda, url, texto=None):
    if url.startswith("http"):
        celda.hyperlink = url
        celda.value = texto or url
        celda.font = LINK


def main():
    registros = list(csv.DictReader(ENTRADA.open(encoding="utf-8")))
    registros.sort(key=lambda r: (ORDEN_CATEGORIA.get(r["categoria"], 9),
                                  ORDEN_ALCANCE.get(r["alcance"], 9),
                                  r["colonia"].lower(), r["nombre"].lower()))
    for i, r in enumerate(registros, 1):
        r["id"] = f"MH-{i:03d}"
        r["prioridad"] = "Alta (vecinal)" if r["categoria"] == "Vecinal" else "Media"

    campos = ["id", "nombre", "tipo", "categoria", "prioridad", "alcance", "colonia",
              "miembros_seguidores", "privacidad", "enlace", "verificacion", "notas"]
    with SALIDA_CSV.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows({k: r[k] for k in campos} for r in registros)

    wb = Workbook()

    # Hoja 1: base
    ws = wb.active
    ws.title = "Base de grupos"
    encabezado(ws, ["ID", "Nombre del grupo / página", "Tipo", "Categoría", "Prioridad",
                    "Alcance", "Colonia", "Miembros / seguidores", "Público / cerrado",
                    "Enlace", "Verificación", "Notas"],
               [9, 42, 20, 18, 14, 16, 28, 18, 18, 50, 22, 60])
    for r in registros:
        ws.append([r[k] for k in campos])
        fila = ws.max_row
        poner_link(ws.cell(row=fila, column=10), r["enlace"])
        relleno = VERDE if r["categoria"] == "Vecinal" else (GRIS if r["categoria"] == "Institucional" else None)
        if r["enlace"] == "NO LOCALIZADO":
            relleno = AMARILLO
        if relleno:
            for col in range(1, 10):
                ws.cell(row=fila, column=col).fill = relleno
        for col in (2, 7, 12):
            ws.cell(row=fila, column=col).alignment = Alignment(wrap_text=True, vertical="top")

    # Hoja 2: búsqueda por colonia (para completar el mapeo dentro de Facebook)
    con_registro = Counter()
    for r in registros:
        for parte in r["colonia"].replace("(", "/").replace(")", "").split("/"):
            con_registro[parte.strip().lower()] += 1

    ws2 = wb.create_sheet("Búsqueda por colonia")
    encabezado(ws2, ["Colonia", "Registros ya en la base", "Buscar grupos: vecinos",
                     "Buscar grupos: compra-venta", "Buscar páginas: colonia",
                     "Grupos encontrados (llenar)", "Miembros (llenar)", "Público / privado (llenar)"],
               [32, 14, 34, 34, 34, 40, 16, 20])
    for col in COLONIAS:
        base = re.sub(r" [IV]+ Sección$", "", col)
        n = con_registro[col.lower()] + (con_registro[base.lower()] if base != col else 0)
        ws2.append([col, n])
        fila = ws2.max_row
        poner_link(ws2.cell(row=fila, column=3), busqueda_grupos(f"vecinos {col}"), f"vecinos {col}")
        poner_link(ws2.cell(row=fila, column=4), busqueda_grupos(f"{base} compra venta"), f"{base} compra venta")
        poner_link(ws2.cell(row=fila, column=5), busqueda_paginas(f"colonia {col} Miguel Hidalgo"), f"colonia {col}")
        if n == 0:
            ws2.cell(row=fila, column=2).fill = AMARILLO
    ws2.append([])
    ws2.append(["BÚSQUEDAS GENERALES DE LA ALCALDÍA"])
    ws2.cell(row=ws2.max_row, column=1).font = Font(bold=True)
    for texto in GENERALES:
        ws2.append([texto])
        poner_link(ws2.cell(row=ws2.max_row, column=3), busqueda_grupos(texto), texto)

    # Hoja 3: resumen
    ws3 = wb.create_sheet("Resumen")
    ws3.column_dimensions["A"].width = 40
    ws3.column_dimensions["B"].width = 12
    ws3.append(["Resumen del mapeo", ""])
    ws3["A1"].font = Font(bold=True, size=14)
    ws3.append(["Registros totales", len(registros)])
    for titulo, campo in (("Por categoría", "categoria"), ("Por tipo", "tipo"),
                          ("Por alcance", "alcance"), ("Por verificación", "verificacion")):
        ws3.append([])
        ws3.append([titulo])
        ws3.cell(row=ws3.max_row, column=1).font = Font(bold=True)
        for k, v in Counter(r[campo] for r in registros).most_common():
            ws3.append([k, v])
    ws3.append([])
    sin = [c for c in COLONIAS if ws2.cell(row=COLONIAS.index(c) + 2, column=2).value == 0]
    ws3.append([f"Colonias sin ningún registro todavía: {len(sin)} de {len(COLONIAS)}"])
    ws3.cell(row=ws3.max_row, column=1).font = Font(bold=True)
    ws3.append([", ".join(sin)])
    ws3.cell(row=ws3.max_row, column=1).alignment = Alignment(wrap_text=True)
    ws3.append([])
    for linea in (
        "Notas de método:",
        "- Facebook no permite ver grupos sin sesión y su búsqueda interna no está indexada en buscadores;",
        "  por eso casi todo lo localizado son PÁGINAS (siempre públicas) y no GRUPOS.",
        "- 'Miembros / seguidores' solo aparece cuando el buscador lo mostró; N/D = no disponible.",
        "- 'Confirmado por buscador' = el resultado describía la colonia de Miguel Hidalgo.",
        "  'Por verificar' = coincide el nombre pero hay que abrirlo para confirmar.",
        "- La hoja 'Búsqueda por colonia' trae ligas directas a la búsqueda de grupos de Facebook",
        "  (requiere sesión iniciada) para completar miembros y privacidad a mano.",
    ):
        ws3.append([linea])

    wb.save(SALIDA_XLSX)
    print(f"{len(registros)} registros -> {SALIDA_XLSX.name}, {SALIDA_CSV.name}")
    print(f"Colonias sin registro: {len(sin)} de {len(COLONIAS)}")


if __name__ == "__main__":
    main()
