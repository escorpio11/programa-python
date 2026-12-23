"""
Lista de materiales para cotizar la estructura metálica y su cimentación con talleres de Mendoza / Chachapoyas.

Todo sale del cálculo (`estructura_er.py`): tubos en barras de 6.00 m, planchas, pernos, soldadura, pintura,
cobertura, despiece por pórtico y columna, acero corrugado por diámetro y materiales del concreto.
Salida: salida/Lista_Materiales_Estructura_Metalica.xlsx (con fórmulas).
"""
from __future__ import annotations

import math
import os
from collections import defaultdict

import numpy as np

import diseno_er as de
import estructura_er as ee

# materiales de concreto por m³ (tablas usuales en el Perú; slump 3-4", piedra de 1/2")
MEZCLA_210 = dict(cemento=9.73, arena=0.52, piedra=0.53, agua=0.186)    # bolsas 42.5 kg, m³, m³, m³
MEZCLA_SOLADO = dict(cemento=3.10, hormigon=1.10)                        # 1:12 cemento-hormigón
PRECIO_MAT = dict(cemento=34.0, arena=80.0, piedra=110.0, hormigon=70.0, acero_kg=4.90, alambre16=7.0,
                  alambre8=6.5, clavos=7.0, madera_p2=6.0)                # S/ con IGV en Mendoza (material solo)


def _tubo(nombre):
    s = ee.CATALOGO[nombre]
    return s.txt.replace("Tubo cuadrado ", "").replace("Tubo rectangular ", "")


def despiece_porticos():
    """(pórtico, tijeral, elemento, tubo, n.° piezas, long. mín., long. máx., long. total, kg)."""
    nombres = {"CS": "Cordón superior", "CI": "Cordón inferior", "M": "Montantes", "D": "Diagonales"}
    filas = []
    for p in de.PORTICOS:
        m = ee.RESULTADOS[p.nombre]["m"]
        g = defaultdict(list)
        for e in m.elems:
            if e.grupo in nombres:
                g[(e.grupo, e.sec.nombre)].append(m.largo(e))
        for (gr, sec), ls in sorted(g.items(), key=lambda kv: "CS CI M D".split().index(kv[0][0])):
            filas.append((p.nombre, p.tipo, nombres[gr], _tubo(sec), len(ls), min(ls), max(ls), sum(ls),
                          sum(ls) * ee.CATALOGO[sec].kg_m))
    return filas


def despiece_columnas():
    """(columna, tipo, tubo, longitud de +0.50 a la cabeza, placa, pernos, zapata)."""
    largo = defaultdict(float)
    for p in de.PORTICOS:
        m = ee.RESULTADOS[p.nombre]["m"]
        tramo = defaultdict(float)
        for e in m.elems:
            if e.grupo.startswith("COL"):
                tramo[e.col] += m.largo(e)
        for c, L in tramo.items():
            largo[c] = max(largo[c], L)
    filas = []
    for n, _, t in de.columnas():
        L = largo.get(n, de.altura_techo(de.D_COL_ISLA) - ee.ALT_DADO)
        g = "COL_I" if t == "isla" else "COL_M"
        pl = ee.PLACAS[g]
        perno = '4 Ø 3/4" × 0.60 m' if g == "COL_I" else '4 Ø 5/8" × 0.50 m'
        filas.append((n, ee.COL_TIPO[n], _tubo(ee.SECS[n].nombre), L,
                      f"PL {pl['B']:.0f}×{pl['N']:.0f}×{pl['t']:.1f} mm", perno, ee.TIPO_ZAPATA[n]))
    return filas


def despiece_otros():
    """Correas, vigas de celosía, amarres y arriostres: (elemento, tubo, n.° piezas, long. total, kg)."""
    filas = []
    for nave in ("R1", "R2"):
        ls = [l.length for nv, l in de.correas() if nv == nave]
        filas.append((f"Correas de la nave {nave} (@ {ee.CORREA['sep']:.2f} m, líneas continuas empalmadas sobre "
                      f"los tijerales)", _tubo(ee.CORREA["sec"].nombre),
                      len(ls), sum(ls) * 1.03, sum(ls) * 1.03 * ee.CORREA["sec"].kg_m))
    for nom, v in (("VT-1", ee.VT1), ("VB-1", ee.VB1)):
        m = v["m"]
        for grupo, sec in (("cordones", v["cordon"]), ("montantes y diagonales", v["alma"])):
            ls = [m.largo(e) for e in m.elems if (e.grupo in ("CS", "CI")) == (grupo == "cordones")]
            filas.append((f"Viga {nom}: {grupo}", _tubo(sec), len(ls), sum(ls), sum(ls) * ee.CATALOGO[sec].kg_m))
    filas.append(("Vigas de amarre VA-1 en la cabeza de columnas", _tubo(ee.AMARRE.nombre),
                  sum(len(lin) - 1 for lin in de.AMARRES), ee.MET["L_am"], ee.MET["L_am"] * ee.AMARRE.kg_m))
    filas.append(('Riostras del cordón inferior (L 1½"×1½"×1/8")', "ángulo", ee.MET["n_riostras"] * 2,
                  ee.MET["L_ang"], ee.MET["kg_ang"]))
    n_av = 2 * len(de.ARRIOSTRES_V)
    n_at = sum(len(ee.diagonales_techo(a, b)) for a, b in de.ARRIOSTRES_T)
    filas.append((f'Arriostres en X de varilla Ø 5/8" ({n_av} verticales AV + {n_at} de techo AT)', "varilla",
                  n_av + n_at, ee.MET["L_var"], ee.MET["kg_var"]))
    return filas


def cimentacion():
    C, A = ee.CONCRETO, ee.ARMADURA
    v210 = C["zapatas"] + C["dados"]
    filas = []
    for k in ("cemento", "arena", "piedra"):
        q = v210 * MEZCLA_210[k] * 1.05
        filas.append(("Concreto f'c 210 (zapatas, dados y VC-1)", {"cemento": "Cemento Portland tipo I (bolsa 42.5 kg)",
                      "arena": "Arena gruesa", "piedra": "Piedra chancada 1/2\""}[k],
                      "bolsa" if k == "cemento" else "m³", math.ceil(q) if k == "cemento" else round(q, 2),
                      PRECIO_MAT[k]))
    filas.append(("Solado f'c 100 (1:12)", "Cemento Portland tipo I (bolsa 42.5 kg)", "bolsa",
                  math.ceil(C["solado"] * MEZCLA_SOLADO["cemento"] * 1.05), PRECIO_MAT["cemento"]))
    filas.append(("Solado f'c 100 (1:12)", "Hormigón", "m³", round(C["solado"] * MEZCLA_SOLADO["hormigon"] * 1.05, 2),
                  PRECIO_MAT["hormigon"]))
    for d in ('3/8"', '1/2"', '5/8"', '3/4"'):
        ml = A["ml"][d] * 1.05
        filas.append(("Acero corrugado ASTM A615 Gr. 60", f"Varilla Ø {d} × 9.00 m", "varilla", math.ceil(ml / 9.0),
                      round(ee.KG_VAR[d] * 9.0 * PRECIO_MAT["acero_kg"], 2)))
    filas.append(("Acero corrugado ASTM A615 Gr. 60", "Alambre negro recocido N.° 16 (amarres)", "kg",
                  math.ceil(A["total"] * 0.03), PRECIO_MAT["alambre16"]))
    filas.append(("Encofrado de dados y VC-1", "Madera tornillo (con 3 usos)", "p²", math.ceil(C["encofrado"] * 2.5),
                  PRECIO_MAT["madera_p2"]))
    filas.append(("Encofrado de dados y VC-1", "Alambre negro N.° 8", "kg", math.ceil(C["encofrado"] * 0.10),
                  PRECIO_MAT["alambre8"]))
    filas.append(("Encofrado de dados y VC-1", "Clavos de 2\" a 3\"", "kg", math.ceil(C["encofrado"] * 0.15),
                  PRECIO_MAT["clavos"]))
    return filas


def exportar_xlsx(ruta):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    fino = Side(style="thin", color="999999")
    borde = Border(left=fino, right=fino, top=fino, bottom=fino)
    neg, gris, azul = Font(bold=True), PatternFill("solid", fgColor="E6E6E6"), PatternFill("solid", fgColor="DCE6F1")
    amarillo = PatternFill("solid", fgColor="FFF2CC")

    def encabezado(ws, titulo, sub, cols, anchos):
        ws.append([titulo]); ws["A1"].font = Font(bold=True, size=13)
        ws.append([sub]); ws.append([])
        ws.append(cols)
        for c in ws[4]:
            c.font, c.fill, c.border = neg, gris, borde
            c.alignment = Alignment(wrap_text=True, vertical="center")
        for i, w in enumerate(anchos, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A5"

    def bordes(ws, f0, f1, ncol):
        for r in range(f0, f1 + 1):
            for c in range(1, ncol + 1):
                ws.cell(row=r, column=c).border = borde
                ws.cell(row=r, column=c).alignment = Alignment(vertical="center", wrap_text=True)

    # --- 1. lista para cotizar (estructura + cobertura)
    ws = wb.active
    ws.title = "Estructura y cobertura"
    encabezado(ws, "LISTA DE MATERIALES - ESTRUCTURA METÁLICA Y COBERTURA (1.ª ETAPA)",
               "Estacionamiento techado y restaurante recreo - Mendoza, Amazonas. Precios referenciales S/ con IGV "
               "puestos en obra (celdas amarillas: reemplazar por la cotización).",
               ["Ítem", "Grupo", "Descripción", "Norma", "Und.", "Cantidad", "Peso (kg)", "P.U. (S/)", "Parcial (S/)"],
               [6, 11, 70, 12, 10, 10, 11, 11, 14])
    fila = 5
    for i, (cat, desc, und, cant, kg, pu, norma) in enumerate(ee.LISTA, start=1):
        ws.append([i, cat, desc, norma, und, cant, kg or None, round(pu, 2), f"=F{fila}*H{fila}"])
        ws.cell(row=fila, column=8).fill = amarillo
        fila += 1
    f_mat = fila - 1
    ws.append(["", "", "Subtotal materiales", "", "", "", f"=SUM(G5:G{f_mat})", "", f"=SUM(I5:I{f_mat})"])
    f_sub = fila
    fila += 1
    mo = [("Fabricación en taller, transporte a obra y montaje (incl. andamios, tecle y equipo de soldar)", "kg",
           round(ee.ACERO_KG, 0), ee.PRECIO["fab_montaje"]),
          ("Limpieza mecánica SSPC-SP3 y aplicación de pintura (3 capas)", "m²", round(ee.MET["area_pint"], 1),
           ee.PRECIO["pintura_m2"]),
          ("Instalación de la cobertura TR-4, traslúcidas, tapajuntas y canaletas", "m²", round(ee.MET["area_cob"], 1),
           9.0)]
    for j, (desc, und, cant, pu) in enumerate(mo, start=1):
        ws.append([f"MO-{j}", "Mano de obra", desc, "-", und, cant, None, pu, f"=F{fila}*H{fila}"])
        ws.cell(row=fila, column=8).fill = amarillo
        fila += 1
    ws.append(["", "", "TOTAL ESTRUCTURA METÁLICA + COBERTURA (S/ con IGV, costo directo)", "", "", "", "", "",
               f"=I{f_sub}+SUM(I{f_sub + 1}:I{fila - 1})"])
    for c in (ws.cell(row=f_sub, column=3), ws.cell(row=fila, column=3), ws.cell(row=fila, column=9)):
        c.font = neg
    for c in range(1, 10):
        ws.cell(row=fila, column=c).fill = azul
    bordes(ws, 5, fila, 9)
    for r in range(5, fila + 1):
        ws.cell(row=r, column=7).number_format = '#,##0'
        ws.cell(row=r, column=8).number_format = '#,##0.00'
        ws.cell(row=r, column=9).number_format = '#,##0.00'
    fila += 2
    ws.cell(row=fila, column=3, value=f"Acero estructural: {ee.ACERO_KG:,.0f} kg "
                                      f"({ee.ACERO_KG / (de.TECHO_R1.area + de.TECHO_R2.area):.1f} kg/m² de techo). "
                                      f"Techo de las naves: {de.TECHO_R1.area + de.TECHO_R2.area:,.0f} m² en planta.")

    # --- 2. despiece de pórticos
    w2 = wb.create_sheet("Despiece tijerales")
    encabezado(w2, "DESPIECE DE TIJERALES POR PÓRTICO", "Longitudes entre nudos (ejes); el taller ajusta los cortes a "
               "inglete y suma 5 % de desperdicio. Tijerales en 2 tramos con empalme empernado.",
               ["Pórtico", "Tijeral", "Elemento", "Tubo ASTM A500", "N.° piezas", "Long. mín. (m)", "Long. máx. (m)",
                "Long. total (m)", "Peso (kg)"], [9, 8, 18, 30, 10, 12, 12, 13, 11])
    for f in despiece_porticos():
        w2.append([f[0], f[1], f[2], f[3], f[4], round(f[5], 3), round(f[6], 3), round(f[7], 2), round(f[8], 1)])
    n = w2.max_row
    w2.append(["TOTAL", "", "", "", f"=SUM(E5:E{n})", "", "", f"=SUM(H5:H{n})", f"=SUM(I5:I{n})"])
    for c in w2[w2.max_row]:
        c.font = neg
    bordes(w2, 5, w2.max_row, 9)

    # --- 3. columnas y otros elementos
    w3 = wb.create_sheet("Columnas y vigas")
    encabezado(w3, "COLUMNAS, VIGAS DE CELOSÍA, CORREAS, AMARRES Y ARRIOSTRES",
               "Columnas: longitud desde la placa base (+0.50 sobre el dado) hasta la cabeza.",
               ["Columna", "Tipo", "Tubo ASTM A500", "Longitud (m)", "Placa base A36", "Pernos F1554 Gr. 36",
                "Zapata"], [10, 8, 30, 12, 22, 22, 9])
    for f in despiece_columnas():
        w3.append([f[0], f[1], f[2], round(f[3], 2), f[4], f[5], f[6]])
    bordes(w3, 5, w3.max_row, 7)
    w3.append([])
    w3.append(["Elemento", "", "Tubo / perfil", "N.° piezas o líneas", "Long. total (m)", "Peso (kg)"])
    fh = w3.max_row
    for c in w3[fh]:
        c.font, c.fill = neg, gris
    for f in despiece_otros():
        w3.append([f[0], "", f[1], f[2], round(f[3], 1), round(f[4], 1)])
        w3.merge_cells(start_row=w3.max_row, start_column=1, end_row=w3.max_row, end_column=2)
    bordes(w3, fh, w3.max_row, 6)

    # --- 4. cimentación
    w4 = wb.create_sheet("Cimentación")
    C = ee.CONCRETO
    encabezado(w4, "CIMENTACIÓN - ZAPATAS, DADOS Y VIGA VC-1",
               f"Concreto f'c 210 kg/cm²: {C['zapatas'] + C['dados']:.2f} m³ (zapatas y VC-1 {C['zapatas']:.2f}, dados "
               f"{C['dados']:.2f}); solado {C['solado']:.2f} m³; excavación {C['excavacion']:.0f} m³; encofrado "
               f"{C['encofrado']:.0f} m²; acero {C['acero_kg']:,.0f} kg.",
               ["Tipo", "N.°", "B × L × h (m)", "Df (m)", "Dado (m)", "Acero de la zapata", "Acero del dado",
                "Columnas"], [7, 5, 16, 8, 9, 44, 44, 34])
    for tp, z in ee.ZAPATAS.items():
        w4.append([tp, z["n"], f"{z['B']:.2f} × {z['L']:.2f} × {z['h']:.2f}", z["Df"], f"{z['dado']:.2f} × {z['dado']:.2f}",
                   z["acero"], z["acero_dado"], ", ".join(z["cols"])])
    w4.append(["VC-1", 1, "0.30 × 0.60 (viga)", "-", "-", '3 Ø 3/4" arriba y abajo', 'estribos Ø 3/8" @ 0.20 m',
               "IA1 → IA2"])
    bordes(w4, 5, w4.max_row, 8)
    w4.append([])
    w4.append(["Partida", "", "Material", "", "Und.", "Cantidad", "P.U. (S/)", "Parcial (S/)"])
    fh = w4.max_row
    for c in w4[fh]:
        c.font, c.fill = neg, gris
    for par, mat, und, cant, pu in cimentacion():
        w4.append([par, "", mat, "", und, cant, pu, f"=F{w4.max_row + 1}*G{w4.max_row + 1}"])
        w4.merge_cells(start_row=w4.max_row, start_column=1, end_row=w4.max_row, end_column=2)
        w4.merge_cells(start_row=w4.max_row, start_column=3, end_row=w4.max_row, end_column=4)
        w4.cell(row=w4.max_row, column=7).fill = amarillo
    n = w4.max_row
    w4.append(["TOTAL MATERIALES DE CIMENTACIÓN (sin mano de obra)", "", "", "", "", "", "", f"=SUM(H{fh + 1}:H{n})"])
    w4.cell(row=w4.max_row, column=1).font = neg
    w4.cell(row=w4.max_row, column=8).font = neg
    bordes(w4, fh, w4.max_row, 8)
    for r in range(fh + 1, w4.max_row + 1):
        w4.cell(row=r, column=8).number_format = '#,##0.00'

    # --- 5. especificaciones para la cotización
    w5 = wb.create_sheet("Pedir en la cotización")
    w5.column_dimensions["A"].width = 130
    textos = [
        "CONDICIONES PARA COTIZAR CON EL TALLER METALMECÁNICO",
        "",
        "1. Tubos ASTM A500 Gr. A como mínimo (NO tubo de mueblería ASTM A513), con certificado de calidad; espesores "
        "reales verificados con vernier (2.0, 2.5, 3.0, 4.0, 4.5 y 6.0 mm).",
        "2. Tubos de 150×150×4.5 y 200×200×6.0 mm: se compran en Lima; incluir el flete hasta Mendoza.",
        "3. Planchas ASTM A36; pernos de anclaje ASTM F1554 Gr. 36 (o barra lisa A36 roscada) con tuerca, contratuerca "
        "y arandela; pernos de obra ASTM A325 Ø 5/8\".",
        "4. Soldadura: electrodo E7018 (estructural) y E6011 (raíz) o MIG ER70S-6; soldador homologado; filete igual al "
        "espesor del tubo más delgado, en todo el contorno. Tijerales soldados en taller en 2 tramos de ≤ 7 m.",
        "5. Pintura: limpieza mecánica SSPC-SP3, 2 capas de base epóxica (3 mils c/u) y 1 de esmalte poliuretano "
        "(2 mils); color a elegir. Tubos sellados en los extremos (tapas soldadas).",
        "6. Montaje: plomada de columnas ±3 mm; nivelación con tuercas y grout sin contracción bajo las placas; "
        "colocar amarres y arriostres antes de la cobertura; tensar los templadores a mano.",
        "7. Cobertura: calamina TR-4 aluzinc prepintada 0.40 mm, 1 traslúcida cada 8 planchas, tornillos "
        "autoperforantes con arandela de neopreno (5-6 por m²), canaletas de 0.6 mm y bajantes PVC Ø 4\".",
        "8. Que la cotización indique: precio por kg fabricado y montado, plazo, forma de pago, garantía (mín. 1 año "
        "para soldaduras y pintura) y si incluye andamios, grúa o tecle, transporte y cimentación.",
        "9. Comparar al menos 3 cotizaciones con esta misma lista; no cambiar perfiles sin la aprobación escrita del "
        "ingeniero estructural (CIP) que firme el proyecto.",
        "",
        "Supuestos del cálculo: E.020 (Lr 30 kgf/m², viento 75 km/h), E.030 (Z = 0.35 adoptado del lado seguro; "
        "verificar la zona de Mendoza en la E.030 vigente), E.090 LRFD; suelo q adm 1.0 kg/cm² a confirmar con el EMS.",
    ]
    for t in textos:
        w5.append([t])
        w5.cell(row=w5.max_row, column=1).alignment = Alignment(wrap_text=True, vertical="top")
    w5["A1"].font = Font(bold=True, size=13)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    wb.save(ruta)
    return ruta


if __name__ == "__main__":
    for f in despiece_porticos()[:6]:
        print(f)
    for f in despiece_columnas():
        print(f)
    for f in despiece_otros():
        print(f)
    for f in cimentacion():
        print(f)
    print(exportar_xlsx(os.path.join(de.AQUI, "salida", "Lista_Materiales_Estructura_Metalica.xlsx")))
