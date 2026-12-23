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
from reportlab.platypus import Image, PageBreak, SimpleDocTemplate, Spacer, Table, TableStyle  # noqa: E402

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


def generar(ruta_pdf, previas, tmp):
    os.makedirs(tmp, exist_ok=True)
    r = pr.resumen()
    e1, e2 = r["etapa1"], r["etapa2"]
    va = pr.variante_austera()
    r1, r2 = de.resumen(1), de.resumen(2)
    sal = sum(p.area for piso in (1, 2) for n, p, u in de.ambientes_restaurante(piso) if u == "salon")
    area_rest = de.RESTAURANTE.area + de.PISO2_REST.area
    f01 = _recorte(os.path.join(previas, "A-01.png"), os.path.join(tmp, "m01.png"), (10, 28, 318, 287))
    f02 = _recorte(os.path.join(previas, "A-02.png"), os.path.join(tmp, "m02.png"), (10, 28, 318, 287))
    f03 = _recorte(os.path.join(previas, "A-03.png"), os.path.join(tmp, "m03.png"), (10, 14, 318, 287))
    f04 = _recorte(os.path.join(previas, "A-04.png"), os.path.join(tmp, "m04.png"), (10, 14, 318, 287))
    doc = SimpleDocTemplate(ruta_pdf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=16 * mm, title="Estacionamiento techado y restaurante recreo",
                            author="Anteproyecto")
    W = 174
    E = [Spacer(1, 8 * mm), P("ESTACIONAMIENTO TECHADO Y RESTAURANTE RECREO", "title"), Spacer(1, 3 * mm),
         P("Memoria descriptiva del anteproyecto en 2 etapas", "subtitle"),
         P("Jr. Rodríguez de Mendoza esquina calle lateral - Mendoza (San Nicolás), Rodríguez de Mendoza, Amazonas",
           "subtitle"), P("Diciembre 2026", "subtitle"), Spacer(1, 5 * mm),
         _kpis([(f"{r1['total']}", "plazas techadas (etapa 1)"), (f"{r1['combi']}", "para combis"),
                (f"{de.GALIBO:.2f} m", "altura libre"), (f"S/ {e1['total'] / 1e3:,.0f} mil", "inversión etapa 1"),
                (f"S/ {e2['total'] / 1e3:,.0f} mil", "restaurante (etapa 2)")], W),
         Spacer(1, 5 * mm), _img(f01, W), P("Planta general de la 1.ª etapa (lámina A-01).", "caption"), PageBreak()]

    E.append(P("1. Resumen", "h1"))
    E += bullets([
        f"<b>Etapa 1</b>: playa de estacionamiento <b>100 % techada</b> para alquilar: {r1['total']} plazas "
        f"({r1['combi']} para combis tipo Toyota Hiace, {r1['pickup']} para camionetas pick-up tipo Toyota Hilux, SUV y "
        f"autos, {r1['accesible']} accesible) y {r1['motos']} plazas de motos. Los clientes suben y bajan del vehículo "
        "bajo techo y caminan bajo techo hasta la calle.",
        f"<b>Altura libre de {de.GALIBO:.2f} m</b> bajo toda la estructura: entra una combi con parrilla y carga "
        "(2.85 m).",
        "<b>Circulación en un solo sentido</b> con pasillo de 7.00 m: se entra por la calle lateral (V-1) y se sale al "
        "Jr. Rodríguez de Mendoza (V-2), donde está la garita de control.",
        f"<b>Etapa 2</b>: la isla central, que desde la etapa 1 tiene su techo alto, columnas y zapatas definitivos, se "
        f"convierte en un <b>restaurante recreo de 2 pisos</b> ({area_rest:.0f} m² cerrados, unas "
        f"{sal / 1.5:.0f} personas sentadas); quedan {r2['total']} plazas techadas para los clientes.",
        "Se conservan el <b>almacén de leña</b> (que abastecerá el horno del restaurante) y el <b>garaje del "
        "propietario</b>.",
        f"Inversión referencial con IGV: etapa 1 {S(e1['total'])} y etapa 2 {S(e2['total'])}.",
        "Láminas: A-01 planta etapa 1, A-02 planta etapa 2, A-03 techos y corte, A-04 restaurante, E-01 estructura "
        "y cimentación.",
    ])

    E.append(P("2. Vehículos de diseño y dimensiones", "h1"))
    v = de.VEHICULOS
    E.append(tabla([["Elemento", "Medida", "Criterio"],
                    ["Combi (Toyota Hiace / Nissan Urvan)", f"{v['combi']['largo']:.2f} × {v['combi']['ancho']:.2f} × "
                     f"{v['combi']['alto']:.2f} m", "2.85 m de alto con parrilla"],
                    ["Pick-up Toyota Hilux doble cabina", f"{v['pickup']['largo']:.2f} × {v['pickup']['ancho']:.2f} × "
                     f"{v['pickup']['alto']:.2f} m", f"radio de giro {v['pickup']['radio_giro']:.1f} m"],
                    ["Plaza para combi", "3.00 × 6.00 m", "puerta corrediza lateral abierta"],
                    ["Plaza para pick-up, SUV o auto", "2.70 × 6.00 m (perímetro) / 2.70 × 5.70 m (isla)",
                     "RNE A.010: mínimo 2.50 × 5.00 m"],
                    ["Plaza accesible", "3.80 × 6.00 m", "RNE A.120, franja de 1.20 m"],
                    ["Pasillo de un solo sentido", "7.00 m", "maniobra de pick-ups y combis"],
                    ["Altura libre bajo tijerales", f"{de.GALIBO:.2f} m", "mínimo del RNE: 2.10 m"]],
                   [62, 62, 50]))

    E.append(P("3. Primera etapa: estacionamiento techado", "h1"))
    E += bullets([
        "Fila A (junto al lindero del fondo): plaza accesible y 3 pick-ups, frente a la isla; al final, 2 motos.",
        "Fila B (junto al lindero colindante de 40 m): 4 combis y 5 pick-ups, con 6.00 m de fondo.",
        "Isla central: 6 plazas de pick-up (filas C y D), garita de control y SS.HH. junto a la salida.",
        "Motos: 4 plazas en la esquina de la calle lateral (en la etapa 2 se convierte en caseta de GLP).",
        "Peatones: pasos pintados sobre los pasillos y rutas techadas hasta las puertas P-1 (jirón) y P-2 (calle "
        "lateral).",
        "Pavimento de concreto de 15 cm con pendiente a canaletas de piso; alumbrado LED, cámaras y extintores.",
    ])
    E.append(P("4. Techo: sin lluvia sobre los clientes", "h1"))
    E.append(P(
        f"Dos naves de tijerales a una agua (R1 y R2) cubren todas las plazas y los pasillos: el cordón inferior va "
        f"horizontal a +{de.CORDON_INF:.2f} m (gálibo {de.GALIBO:.2f} m) y la cubierta termoacústica sube del 3.45 m "
        "junto a los muros colindantes al 4.75 m en el borde de la isla (pendiente 10 %). El agua va a canaletas junto a "
        "los muros y baja por las columnas a la red pluvial. La isla central tiene un techo alto a dos aguas (alero "
        f"+{de.ALERO_ISLA:.2f} m) que se construye una sola vez: cubre las plazas de la isla en la etapa 1 y será el "
        "techo del restaurante en la etapa 2. En la esquina del giro, una viga de transferencia (VT-1) evita poner "
        "columnas en el pasillo."))
    E += [_img(f03, W * 0.95), P("Planta de techos y corte con combi y pick-up (lámina A-03).", "caption")]

    E.append(PageBreak())
    E.append(P("5. Segunda etapa: restaurante recreo central", "h1"))
    E.append(P(
        "El restaurante ocupa la isla central, en la esquina de las dos calles, rodeado por el estacionamiento techado. "
        "Se construye bajo el techo existente: se agregan el entrepiso de losa colaborante (sobre las columnas que "
        "quedaron listas en la etapa 1), las fachadas de vidrio y albañilería, la cocina y las instalaciones. El 1.er "
        "piso se retira 1.00 m de las calles y forma un porche techado bajo el 2.º piso."))
    filas = [["Piso", "Ambiente", "m²"]]
    for piso in (1, 2):
        for n, p, u in de.ambientes_restaurante(piso):
            if n:
                filas.append(["1.er piso" if piso == 1 else "2.º piso", n.replace("\n", " "), f"{p.area:.1f}"])
    E.append(tabla(filas, [24, 120, 30], alinear_der=(2,)))
    E.append(Spacer(1, 2 * mm))
    E += bullets([
        "Cocina con horno pollero a leña, parrilla y freidora bajo campana; la leña llega del almacén existente "
        "cruzando el pasillo A.",
        "Ingresos: P-1 (jirón), P-3 (calle lateral), desde el estacionamiento (pasillo B) e ingreso accesible frente a "
        "la plaza accesible 01.",
        "Ascensor de 2 paradas y SS.HH. accesible en cada piso (A.120); salón-terraza con bar en el 2.º piso, con "
        "vista a la esquina.",
    ])
    E += [_img(f04, W * 0.95), P("Restaurante recreo: plantas esquemáticas y corte (lámina A-04).", "caption")]

    E.append(P("6. Estructura (predimensionamiento)", "h1"))
    E.append(tabla([["Elemento", "Resultado"]] + [[k, v] for k, v in ee.resumen()], [40, 134]))
    E.append(P("Predimensionamiento de anteproyecto: requiere estudio de mecánica de suelos y cálculo estructural "
               "firmado por ingeniero colegiado.", "small"))

    E.append(PageBreak())
    E.append(P("7. Presupuesto referencial por etapas", "h1"))
    for etq, d in (("1.ª etapa: estacionamiento techado", e1), ("2.ª etapa: restaurante recreo", e2)):
        filas = [["Capítulo", "S/"]] + [[c[3:].capitalize(), f"{val:,.0f}"] for c, val in d["capitulos"]]
        filas += [["Gastos generales, utilidad, expediente e imprevistos",
                   f"{d['gg'] + d['expediente'] + d['imprevistos']:,.0f}"], [f"TOTAL {etq.upper()}", f"{d['total']:,.0f}"]]
        E.append(P(etq.capitalize(), "h2"))
        E.append(tabla(filas, [130, 44], negrita_ultima=True, alinear_der=(1,)))
    E.append(P(f"De la 1.ª etapa, unos {S(r['preparacion_isla'])} corresponden a dejar la isla lista para el "
               "restaurante (columnas y zapatas de 2 pisos y techo alto definitivo).", "small"))

    E.append(P("8. Alquiler de la primera etapa", "h1"))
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
    E.append(P(
        f"Escenario base: {base.combis} combis a S/ {base.tarifa_combi:.0f} al mes, {base.abonados} camionetas o autos "
        f"a S/ {base.tarifa_abono:.0f}, {base.tickets_dia:.0f} tickets diarios de S/ {base.ticket:.0f} y "
        f"{base.motos} motos a S/ {base.tarifa_moto:.0f}. Con un guardián pagado, el alquiler solo no recupera la "
        "inversión completa de la etapa 1 en un plazo razonable; administrado por el propietario, el escenario base "
        "se recupera en unos 15 años."))
    E += bullets([
        f"<b>Variante austera de la etapa 1</b> (techo de la isla bajo, sin preparar los 2 pisos, y cobertura de "
        f"aluzinc): unos {S(va['total'])}; la etapa 2 costaría unos {S(va['sobrecosto_e2'])} más porque habría que "
        "rehacer el techo de la isla.",
        "Las tarifas son supuestas: un sondeo de cocheras y del número de combis y camionetas que buscan dónde "
        "guardar el vehículo en Mendoza es el dato que más mueve el resultado (hoja 'Alquiler etapa 1' del Excel).",
        "El valor del estacionamiento crece con la etapa 2: da al restaurante plazas techadas propias, algo escaso en "
        "un recreo de la zona.",
    ])

    E.append(P("9. Normativa y próximos pasos", "h1"))
    E += bullets([
        "RNE A.010 y A.070 (estacionamientos y comercio), A.120 (accesibilidad), A.130 (seguridad), E.020, E.030 y "
        "E.090 (cargas, sismo y acero); licencia de edificación e ITSE.",
        "Levantamiento topográfico, certificado de parámetros urbanísticos (retiros y estacionamientos exigidos) y "
        "estudio de mecánica de suelos.",
        "Cotizaciones locales de estructura metálica, cobertura y pavimento; sondeo de tarifas de cocheras.",
        "Proyecto de especialidades de la etapa 1 con la isla preparada (o la variante austera, según la decisión).",
    ])
    doc.build(E, onFirstPage=_pie, onLaterPages=_pie)
    return ruta_pdf


if __name__ == "__main__":
    sal = os.path.join(AQUI, "salida")
    print(generar(os.path.join(sal, "Memoria_Estacionamiento_y_Restaurante_Recreo.pdf"),
                  os.path.join(sal, "vistas_previas"), os.path.join(sal, "_tmp_memoria")))
