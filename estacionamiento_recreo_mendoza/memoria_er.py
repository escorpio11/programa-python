"""
Memoria descriptiva (PDF A4): estacionamiento techado (etapa 1) y restaurante recreo central (etapa 2).
Las cifras se leen de los módulos del proyecto.
"""
from __future__ import annotations

import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(1, os.path.join(AQUI, "..", "estacionamiento_rodriguez_mendoza"))

from PIL import Image as PILImage  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402
from reportlab.platypus import (Image, KeepTogether, PageBreak, SimpleDocTemplate, Spacer, Table,  # noqa: E402
                                TableStyle)

import diseno_er as de  # noqa: E402
import estructura_er as ee  # noqa: E402
import presupuesto_er as pr  # noqa: E402
from informe import AZUL, FONDO, GRIS, P, S, bullets, st, tabla  # noqa: E402

TITULO = "Estacionamiento techado y restaurante recreo - Jr. Rodríguez de Mendoza, Mendoza (Amazonas)"


def _pie(canvas, doc):
    canvas.saveState()
    canvas.setFont("Lib", 7.5)
    canvas.setFillColor(GRIS)
    canvas.drawString(18 * mm, 10 * mm, TITULO)
    canvas.drawRightString(192 * mm, 10 * mm, f"Pág. {doc.page}")
    canvas.restoreState()


def _recorte(png, destino, caja_mm, ancho_px=1500):
    im = PILImage.open(png)
    W, H = im.size
    kx, ky = W / 420.0, H / 297.0
    x0, y0, x1, y1 = caja_mm
    im = im.crop((int(x0 * kx), int(H - y1 * ky), int(x1 * kx), int(H - y0 * ky)))
    im = im.resize((ancho_px, int(im.size[1] * ancho_px / im.size[0])))
    im.save(destino)
    return destino


def _img(ruta, ancho_mm):
    w, h = PILImage.open(ruta).size
    return Image(ruta, width=ancho_mm * mm, height=ancho_mm * mm * h / w)


def _kpis(items, W):
    t = Table([[P(v, "kpi_v") for v, _ in items], [P(l, "kpi_l") for _, l in items]],
              colWidths=[W / len(items) * mm] * len(items))
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), FONDO), ("BOX", (0, 0), (-1, -1), 0.6, AZUL),
                           ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.white),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def _tabla_tubos():
    filas = [["Elemento", "Tubo ASTM A500 (barras de 6.00 m)", "Uso"]]
    U = ee.USO
    filas.append(["Tijerales TJ-1 a TJ-5: cordones", ee.SECS["CS"].txt.replace("Tubo cuadrado ", ""),
                  f"{max(U['CS'], U['CI']) * 100:.0f} %"])
    filas.append(["Tijerales: montantes y diagonales", ee.SECS["M"].txt.replace("Tubo cuadrado ", ""),
                  f"{max(U['M'], U['D']) * 100:.0f} %"])
    filas.append([f"Correas @ {ee.CORREA['sep']:.2f} m", ee.CORREA["sec"].txt.replace("Tubo rectangular ", ""),
                  f"{ee.CORREA['ratio'] * 100:.0f} %"])
    for tp, sn, cs in ee.tipos_columna():
        filas.append([f"Columnas {tp} ({len(cs)})", ee.CATALOGO[sn].txt.replace("Tubo cuadrado ", ""),
                      f"{(U['COL_I'] if tp == 'CI-1' else U['COL_M']) * 100:.0f} %" + (" (58 % con el restaurante)"
                                                                                      if tp == "CI-1" else "")])
    filas.append(["Viga de celosía VT-1 (h 1.50 m): cordones / alma",
                  f"{ee.CATALOGO[ee.VT1['cordon']].txt.replace('Tubo cuadrado ', '')} / "
                  f"{ee.CATALOGO[ee.VT1['alma']].txt.replace('Tubo cuadrado ', '').split(' (')[0]}",
                  f"{ee.VT1['ratio'] * 100:.0f} %"])
    filas.append(["Viga de celosía VB-1 (h 0.80 m): cordones / alma",
                  f"{ee.CATALOGO[ee.VB1['cordon']].txt.replace('Tubo cuadrado ', '')} / "
                  f"{ee.CATALOGO[ee.VB1['alma']].txt.replace('Tubo cuadrado ', '').split(' (')[0]}",
                  f"{ee.VB1['ratio'] * 100:.0f} %"])
    filas.append(["Vigas de amarre VA-1 (cabeza de columnas)", ee.AMARRE.txt.replace("Tubo cuadrado ", ""), "-"])
    filas.append(["Arriostres en X (AV verticales y AT de techo)", 'varilla lisa Ø 5/8" A36 con templador',
                  f"{ee.ARRIOSTRE['ratio'] * 100:.0f} %"])
    filas.append(["Riostras del cordón inferior (cada 3 paneles)", 'ángulo L 1½"×1½"×1/8"', "-"])
    return filas


def generar(ruta_pdf, previas, tmp):
    os.makedirs(tmp, exist_ok=True)
    r = pr.resumen()
    e1, e2 = r["etapa1"], r["etapa2"]
    va = pr.variante_sin_preparar()
    r1, r2 = de.resumen(1), de.resumen(2)
    sal = sum(p.area for piso in (1, 2) for n, p, u in de.ambientes_restaurante(piso) if u == "salon")
    area_rest = de.RESTAURANTE.area + de.PISO2_REST.area
    techo = de.TECHO_R1.area + de.TECHO_R2.area
    f01 = _recorte(os.path.join(previas, "A-01.png"), os.path.join(tmp, "m01.png"), (10, 28, 318, 287))
    f03 = _recorte(os.path.join(previas, "A-03.png"), os.path.join(tmp, "m03.png"), (10, 14, 318, 287))
    f04 = _recorte(os.path.join(previas, "A-04.png"), os.path.join(tmp, "m04.png"), (10, 14, 318, 287))
    fe1 = _recorte(os.path.join(previas, "E-01.png"), os.path.join(tmp, "me1.png"), (10, 14, 318, 287))
    fe2 = _recorte(os.path.join(previas, "E-02.png"), os.path.join(tmp, "me2.png"), (10, 150, 318, 287))
    fe4 = _recorte(os.path.join(previas, "E-04.png"), os.path.join(tmp, "me4.png"), (10, 110, 318, 287))
    doc = SimpleDocTemplate(ruta_pdf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=16 * mm, title="Estacionamiento techado y restaurante recreo",
                            author="Anteproyecto")
    W = 174
    E = [Spacer(1, 8 * mm), P("ESTACIONAMIENTO TECHADO Y RESTAURANTE RECREO", "title"), Spacer(1, 3 * mm),
         P("Memoria descriptiva del anteproyecto en 2 etapas y de la estructura metálica", "subtitle"),
         P("Jr. Rodríguez de Mendoza esquina calle lateral - Mendoza (San Nicolás), Rodríguez de Mendoza, Amazonas, "
           "Perú", "subtitle"), P("Diciembre 2026", "subtitle"), Spacer(1, 5 * mm),
         _kpis([(f"{r1['total']} + {r1['motos']}", "plazas techadas + motos"), (f"{de.GALIBO:.2f} m", "altura libre"),
                (f"{ee.ACERO_KG / 1000:,.1f} t", "acero estructural"),
                (f"S/ {e1['total'] / 1e3:,.0f} mil", "inversión etapa 1"),
                (f"S/ {e2['total'] / 1e3:,.0f} mil", "restaurante (etapa 2)")], W),
         Spacer(1, 5 * mm), _img(f01, W), P("Planta general de la 1.ª etapa (lámina A-01).", "caption"), PageBreak()]

    E.append(P("1. Resumen", "h1"))
    E += bullets([
        f"<b>Etapa 1</b>: playa de estacionamiento <b>100 % techada</b> para alquilar: {r1['total']} plazas "
        f"({r1['combi']} para combis tipo Toyota Hiace, {r1['pickup']} para camionetas pick-up tipo Toyota Hilux, SUV y "
        f"autos, {r1['accesible']} accesible) y {r1['motos']} plazas de motos. Los clientes suben y bajan del vehículo "
        "bajo techo y caminan bajo techo hasta la calle.",
        "<b>La isla central de recreo no tiene estacionamiento</b> en ninguna etapa: en la 1.ª es un jardín con la "
        "garita de control y los SS.HH.; en la 2.ª se construye allí el restaurante.",
        f"<b>Altura libre de {de.GALIBO:.2f} m</b> bajo toda la estructura: entra una combi con parrilla y carga "
        "(2.85 m).",
        "<b>Circulación en un solo sentido</b> con pasillo de 7.00 m: se entra por la calle lateral (V-1) y se sale al "
        "Jr. Rodríguez de Mendoza (V-2), que tiene puerta peatonal; la garita queda junto a la salida.",
        f"<b>Estructura metálica de tubos ASTM A500</b> que se venden en el Perú en barras de 6 m: tijerales de "
        f"75×75 mm, correas de 100×50 mm y columnas de 100×100, 150×150 y 200×200 mm; "
        f"{ee.ACERO_KG:,.0f} kg en total ({ee.ACERO_KG / techo:.1f} kg/m² de techo), calculada con el RNE (E.020, "
        "E.030, E.090).",
        f"<b>Etapa 2</b>: <b>restaurante recreo de 2 pisos</b> sobre la isla ({area_rest:.0f} m² cerrados, unas "
        f"{sal / 1.5:.0f} personas sentadas), <b>sin ascensor</b>: el 1.er piso tiene el ingreso accesible, el SS.HH. "
        f"accesible y todo el servicio; la terraza del 2.º piso se sube por escalera. Siguen las {r2['total']} plazas "
        "techadas.",
        "Se conservan el <b>almacén de leña</b> (que abastecerá el horno del restaurante) y el <b>garaje del "
        "propietario</b>.",
        f"Inversión referencial con IGV: etapa 1 {S(e1['total'])} (de ellos {S(r['estructura_techo'])} en "
        f"cimentación, estructura y cobertura) y etapa 2 {S(e2['total'])}.",
        "Láminas: A-01 y A-02 plantas por etapa, A-03 techos y corte, A-04 restaurante, E-01 estructura y "
        "cimentación, E-02 pórticos y tijerales, E-03 vigas y arriostres, E-04 detalles y especificaciones.",
    ])

    E.append(P("2. Vehículos de diseño y dimensiones", "h1"))
    v = de.VEHICULOS
    E.append(tabla([["Elemento", "Medida", "Criterio"],
                    ["Combi (Toyota Hiace / Nissan Urvan)", f"{v['combi']['largo']:.2f} × {v['combi']['ancho']:.2f} × "
                     f"{v['combi']['alto']:.2f} m", "2.85 m de alto con parrilla"],
                    ["Pick-up Toyota Hilux doble cabina", f"{v['pickup']['largo']:.2f} × {v['pickup']['ancho']:.2f} × "
                     f"{v['pickup']['alto']:.2f} m", f"radio de giro {v['pickup']['radio_giro']:.1f} m"],
                    ["Plaza para combi", "3.00 × 6.00 m", "puerta corrediza lateral abierta"],
                    ["Plaza para pick-up, SUV o auto", "2.70 × 6.00 m", "RNE A.010: mínimo 2.50 × 5.00 m"],
                    ["Plaza accesible", "3.80 × 6.00 m", "RNE A.120, franja de 1.20 m"],
                    ["Pasillo de un solo sentido", "7.00 m", "maniobra de pick-ups y combis"],
                    ["Altura libre bajo tijerales", f"{de.GALIBO:.2f} m", "mínimo del RNE: 2.10 m"]],
                   [62, 62, 50]))

    E.append(P("3. Primera etapa: estacionamiento techado e isla de recreo", "h1"))
    E += bullets([
        "Fila A (junto al lindero del fondo): plaza accesible 01 y 3 pick-ups (02 a 04), frente a la isla.",
        "Fila B (junto al lindero colindante de 40 m): 4 combis (05 a 08) y 5 pick-ups (09 a 13), con 6.00 m de fondo.",
        "Motos: 2 en la esquina de la calle lateral (en la etapa 2 será la caseta de GLP), 4 frente al almacén de "
        "leña y 2 al final de la fila A.",
        f"Isla de recreo: jardín de {de.JARDIN.area:.0f} m² con árboles, garita de control y SS.HH. junto a la salida; "
        "sin plazas de estacionamiento.",
        "Peatones: pasos pintados sobre los pasillos y rutas techadas hasta la puerta peatonal del portón V-2 (jirón) "
        "y la puerta P-2 (calle lateral).",
        "Pavimento de concreto de 15 cm con pendiente a canaletas de piso; alumbrado LED, cámaras y extintores; topes "
        "de llanta a 0.90 m del muro para proteger columnas y canaletas.",
    ])
    E.append(P("4. Techo: sin lluvia sobre los clientes", "h1"))
    E.append(P(
        f"Dos naves de tijerales a una agua (R1 y R2) cubren todas las plazas, los pasillos y las motos "
        f"({techo:.0f} m²): el cordón inferior va horizontal a +{de.CORDON_INF:.2f} m (gálibo {de.GALIBO:.2f} m) y "
        f"la calamina TR-4 aluzinc prepintada de 0.40 mm sube de +{de.TECHO_BAJO:.2f} m junto a los muros colindantes "
        f"a +{de.altura_techo(de.D_COL_ISLA):.2f} m en el borde de la isla (pendiente {de.PENDIENTE:.0%}). El agua va "
        "a canaletas junto a los muros (nunca al vecino) y baja por bajantes junto a las columnas a la red pluvial. "
        "La isla queda a cielo abierto en la 1.ª etapa; el restaurante tendrá su propio techo a dos aguas. En la "
        "esquina del giro, la viga de celosía VT-1 recibe 3 tijerales y evita poner columnas en el pasillo; sobre el "
        "portón V-2, la viga VB-1 hace de dintel."))
    E += [_img(f03, W * 0.95), P("Planta de techos y corte 1-1 con combi (lámina A-03).", "caption")]

    E.append(PageBreak())
    E.append(P("5. Estructura metálica de los estacionamientos", "h1"))
    E.append(P(
        f"Sistema: {len(de.PORTICOS)} pórticos de tijeral (P-1 a P-11) a una agua, empotrados en dados de concreto, "
        "separados de 4.40 a 6.00 m, con correas continuas cada 1.09 m (en cada nudo del cordón superior), vigas de "
        "amarre en la cabeza de todas las columnas y arriostres en X de varilla con templador en 5 paños verticales y "
        "3 de techo. Las columnas del borde de la isla (CI-1, rojas en los planos) y sus zapatas ya están "
        "dimensionadas para el restaurante de 2 pisos: en la 2.ª etapa se empalman con una tapa empernada."))
    E.append(P("5.1 Perfiles a usar (todos se consiguen en el Perú)", "h2"))
    E.append(tabla(_tabla_tubos(), [72, 72, 30], alinear_der=(2,)))
    E.append(Spacer(1, 2 * mm))
    E.append(P("5.2 Criterios de cálculo (RNE)", "h2"))
    E.append(tabla([["Elemento", "Resultado"]] + [[k, v] for k, v in ee.resumen()], [40, 134]))
    E.append(P(
        "Análisis de cada pórtico como estructura plana de nudos rígidos (método de rigidez) con las combinaciones de "
        "la E.090 (LRFD): 1.4D; 1.2D+1.6Lr+0.8W; 1.2D+1.3W+0.5Lr; 1.2D±1.0E; 0.9D+1.3W (succión) y 0.9D±1.0E. "
        "Uso = demanda/capacidad; límite de diseño 90 %. Para Mendoza, la E.030-2018 indica zona 2 (Z = 0.25); se "
        "adoptó Z = 0.35 del lado seguro: confirmar con la versión vigente de la norma.", "small"))
    E += [_img(fe1, W), P("Planta de estructura y cimentación (lámina E-01).", "caption")]
    E.append(PageBreak())
    E += [_img(fe2, W), P("Pórtico típico P-7 con tijeral TJ-1 (lámina E-02).", "caption")]
    E.append(P("5.3 Uniones, cimentación y protección", "h2"))
    E += bullets([
        f"Placas base: CM-1/CM-2 PL {ee.PLACAS['COL_M']['B']:.0f}×{ee.PLACAS['COL_M']['N']:.0f}×"
        f"{ee.PLACAS['COL_M']['t']:.1f} mm con 4 pernos Ø 5/8\" × 0.50 m; CI-1 PL {ee.PLACAS['COL_I']['B']:.0f}×"
        f"{ee.PLACAS['COL_I']['N']:.0f}×{ee.PLACAS['COL_I']['t']:.0f} mm con 4 pernos Ø 3/4\" × 0.60 m (F1554 Gr. 36), "
        "cartelas de 3/8\" y grout sin contracción de 25 mm; placa a +0.50 m sobre un dado de concreto que protege la "
        "columna del golpe de los vehículos.",
        "Tijerales soldados en taller (E7018) en 2 tramos de hasta 7 m, transportables en camión, con empalme "
        "empernado en obra (planchas de 3/8\" y pernos A325 Ø 5/8\"); unión a columnas con cartelas.",
        "Zapatas de concreto f'c 210 kg/cm²: Z-1 1.00×1.40 m excéntrica junto a cercos (no invade al vecino), Z-2 "
        "1.50×1.50 m en la isla, Z-3 1.40×1.40 m en G1 y Z-4 1.50×1.80 m en IA1 unida a IA2 con la viga de "
        "cimentación VC-1; presión máxima 0.98 kg/cm² para 1.0 kg/cm² supuesto.",
        "Pintura: limpieza SSPC-SP3, 2 capas de base epóxica y 1 de esmalte poliuretano (clima húmedo y lluvioso de "
        "Mendoza); tubos sellados en los extremos.",
    ])
    E += [_img(fe4, W * 0.9), P("Detalles de placas base, nudo, empalme, zapata y arriostre (lámina E-04).", "caption")]

    E.append(PageBreak())
    E.append(P("6. Lista de materiales para cotizar", "h1"))
    filas = [["Material", "Cantidad", "S/"]]
    for f in ee.LISTA:
        if f[0] == "Tubos":
            filas.append([f[1].replace("Tubo cuadrado ", "Tubo ").replace("Tubo rectangular ", "Tubo "),
                          f"{f[3]} barras", f"{f[3] * f[5]:,.0f}"])
    otros = {}
    for f in ee.LISTA:
        if f[0] != "Tubos":
            otros[f[0]] = otros.get(f[0], 0.0) + f[3] * f[5]
    for k, val in otros.items():
        filas.append([{"Planchas": "Planchas A36", "Perfiles": "Ángulos y varillas", "Pernos": "Pernos y templadores",
                       "Soldadura": "Soldadura", "Pintura": "Pintura", "Cobertura": "Cobertura TR-4 y accesorios",
                       "Drenaje": "Canaletas y bajantes"}.get(k, k), "ver Excel", f"{val:,.0f}"])
    C = ee.COSTO
    filas.append(["Fabricación, montaje, pintura e instalación de la cobertura", f"{ee.ACERO_KG:,.0f} kg",
                  f"{C['mano_obra'] + C['pintura_mo'] + C['cobertura_mo']:,.0f}"])
    filas.append(["TOTAL ESTRUCTURA METÁLICA + COBERTURA (costo directo)", "", f"{C['total']:,.0f}"])
    E.append(tabla(filas, [112, 30, 32], negrita_ultima=True, alinear_der=(1, 2)))
    E.append(P(
        f"El archivo Lista_Materiales_Estructura_Metalica.xlsx trae el despiece por pórtico y columna, la cimentación "
        f"({ee.CONCRETO['zapatas'] + ee.CONCRETO['dados']:.1f} m³ de concreto, {ee.CONCRETO['acero_kg']:,.0f} kg de "
        "acero corrugado, cemento, arena y piedra) y las condiciones para pedir 3 cotizaciones comparables. Los tubos "
        "de 150×150 y 200×200 mm se compran en Lima.", "small"))

    E.append(PageBreak())
    E.append(P("7. Segunda etapa: restaurante recreo central (sin ascensor)", "h1"))
    E.append(P(
        "El restaurante ocupa la isla central, en la esquina de las dos calles, rodeado por el estacionamiento techado. "
        "Se apoya en las 7 columnas CI-1 que quedaron listas en la etapa 1: se prolongan sobre su empalme, se agregan "
        "el entrepiso de losa colaborante (+3.60 m), el techo propio a dos aguas, las fachadas, la cocina y las "
        "instalaciones. El 1.er piso se retira 1.00 m de las calles y forma un porche bajo el 2.º piso."))
    filas = [["Piso", "Ambiente", "m²"]]
    for piso in (1, 2):
        for n, p, u in de.ambientes_restaurante(piso):
            if n:
                filas.append(["1.er piso" if piso == 1 else "2.º piso", n.replace("\n", " "), f"{p.area:.1f}"])
    E.append(tabla(filas, [24, 120, 30], alinear_der=(2,)))
    E.append(Spacer(1, 2 * mm))
    E += bullets([
        "<b>Sin ascensor</b>: el 1.er piso concentra el ingreso accesible (frente a la plaza accesible 01), la caja y "
        "barra, el salón y el SS.HH. accesible, de modo que una persona en silla de ruedas recibe todo el servicio sin "
        "subir. El salón-terraza y el bar del 2.º piso se suben por la escalera en U. Confirmar este criterio con la "
        "municipalidad al tramitar la licencia (A.120).",
        "Cocina con horno pollero a leña, parrilla y freidora bajo campana; la leña llega del almacén existente "
        "cruzando el pasillo A.",
        "Ingresos: P-1 (jirón), P-3 (calle lateral), desde el estacionamiento e ingreso accesible.",
    ])
    E += [_img(f04, W * 0.95), P("Restaurante recreo: plantas esquemáticas y corte (lámina A-04).", "caption")]

    E.append(P("8. Presupuesto referencial por etapas", "h1"))
    for etq, d in (("1.ª etapa: estacionamiento techado e isla de recreo", e1), ("2.ª etapa: restaurante recreo", e2)):
        filas = [["Capítulo", "S/"]] + [[c[3:].split(" (")[0].capitalize(), f"{val:,.0f}"] for c, val in d["capitulos"]]
        filas += [["Gastos generales, utilidad, expediente e imprevistos",
                   f"{d['gg'] + d['expediente'] + d['imprevistos']:,.0f}"], [f"TOTAL {etq.upper()}", f"{d['total']:,.0f}"]]
        E.append(KeepTogether([P(etq.capitalize(), "h2"),
                               tabla(filas, [130, 44], negrita_ultima=True, alinear_der=(1,))]))
    E.append(P(f"De la 1.ª etapa, unos {S(r['preparacion_isla'])} corresponden a dejar la isla lista para el "
               "restaurante (columnas CI-1 en vez de CM-2 y zapatas Z-2/Z-4 en vez de zapatas pequeñas).", "small"))

    E.append(P("9. Alquiler de la primera etapa", "h1"))
    filas = [["Escenario", "Ingreso mensual", "Neto anual (año 3)", "Recupero", "Neto anual sin guardián",
              "Recupero sin guardián"]]
    for esc in pr.ESCENARIOS:
        a = pr.indicadores(esc, e1["total"], True)
        b = pr.indicadores(esc, e1["total"], False)

        def rec(x):
            return "más de 30 años" if x is None or x > 30 else f"{x:.0f} años"
        filas.append([esc.nombre, S(a["ingreso_mes"]), S(a["neto_anio3"]), rec(a["recupero"]), S(b["neto_anio3"]),
                      rec(b["recupero"])])
    E.append(tabla(filas, [24, 28, 30, 24, 36, 32], alinear_der=(1, 2, 4)))
    E.append(Spacer(1, 2 * mm))
    base = pr.ESCENARIOS[1]
    b_ = pr.indicadores(base, e1["total"], False)
    E.append(P(
        f"Escenario base: {base.combis} combis a S/ {base.tarifa_combi:.0f} al mes, {base.abonados} camionetas o autos "
        f"a S/ {base.tarifa_abono:.0f}, {base.tickets_dia:.0f} tickets diarios de S/ {base.ticket:.0f} y "
        f"{base.motos} motos a S/ {base.tarifa_moto:.0f}. Con {r1['total']} plazas (sin las de la isla), el alquiler "
        f"con un guardián pagado apenas cubre los gastos; administrado por el propietario, el escenario base deja unos "
        f"{S(b_['neto_anio3'])} al año y recupera la inversión en unos {b_['recupero']:.0f} años. La etapa 1 se "
        "justifica como base del restaurante, no como negocio de alquiler por sí sola."))
    E += bullets([
        f"<b>Variante sin preparar la isla</b> (columnas CM-2 y zapatas pequeñas en su borde): ahorra unos "
        f"{S(va['ahorro'])} hoy, pero el restaurante necesitaría su propia estructura y costaría unos "
        f"{S(va['sobrecosto_e2'])} más en la etapa 2.",
        "Las tarifas son supuestas: un sondeo de cocheras y del número de combis y camionetas que buscan dónde "
        "guardar el vehículo en Mendoza es el dato que más mueve el resultado (hoja 'Alquiler etapa 1' del Excel).",
        "Lo que más baja la inversión sin perder el techo total: cotizar la estructura con 3 talleres y el pavimento "
        "por separado, y construir el cerco de los frentes con reja y menos albañilería.",
    ])

    E.append(P("10. Normativa y próximos pasos", "h1"))
    E += bullets([
        "RNE A.010 y A.070 (estacionamientos y comercio), A.120 (accesibilidad), A.130 (seguridad), E.020, E.030, "
        "E.050, E.060 y E.090 (cargas, sismo, suelos, concreto y acero); licencia de edificación e ITSE.",
        "Levantamiento topográfico, certificado de parámetros urbanísticos (retiros y estacionamientos exigidos) y "
        "estudio de mecánica de suelos (capacidad portante supuesta 1.0 kg/cm²).",
        "Confirmar la zona sísmica de Mendoza en la E.030 vigente (aquí Z = 0.35, del lado seguro).",
        "Proyecto de estructuras firmado por un ingeniero civil colegiado (CIP) con estos planos como base; 3 "
        "cotizaciones de la estructura con la lista de materiales; sondeo de tarifas de cocheras.",
        "El techo del almacén de leña debe quedar por debajo de +3.00 m (pasa bajo el voladizo del pórtico P-2).",
    ])
    doc.build(E, onFirstPage=_pie, onLaterPages=_pie)
    return ruta_pdf


if __name__ == "__main__":
    sal = os.path.join(AQUI, "salida")
    print(generar(os.path.join(sal, "Memoria_Estacionamiento_y_Restaurante_Recreo.pdf"),
                  os.path.join(sal, "vistas_previas"), os.path.join(sal, "_tmp_memoria")))
