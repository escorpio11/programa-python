"""
Presupuesto referencial por etapas y flujo del alquiler de la 1.ª etapa (soles, con IGV, puesto en Mendoza).

Metrados desde la geometría (`diseno_er.py`) y el predimensionamiento (`estructura_er.py`); precios
del sondeo de noviembre de 2026 usado en los anteproyectos anteriores (validar con cotizaciones).
Salida: salida/Presupuesto_y_Alquiler_Estacionamiento_Recreo.xlsx (con fórmulas).
"""
from __future__ import annotations

import os
from dataclasses import dataclass

from shapely.ops import unary_union

import diseno_er as de
import estructura_er as ee

GG_UTILIDAD = 0.12
IMPREVISTOS = 0.08


def metrados():
    pav = de.INTERIOR.difference(unary_union([de.LENA, de.GARAJE])).area
    cols = de.columnas()
    n_per = sum(1 for c in cols if c[2] in ("muro", "garaje"))
    n_isla = sum(1 for c in cols if c[2] == "isla") + len(de.columnas_isla_interiores())
    vol_zap = n_per * ee.ZAP["perimetro"] ** 2 * 0.5 + n_isla * ee.ZAP["isla"] ** 2 * 0.6 + \
        (n_per + n_isla) * 0.4 * 0.4 * 1.0
    kg = {f[0]: f[3] for f in ee.METRADO}
    kg_isla = sum(v for k, v in kg.items() if "isla" in k.lower())
    kg_naves = ee.ACERO_KG - kg_isla * 1.08
    area_naves = de.TECHO_R1.area + de.TECHO_R2.area
    frentes = 30.0 + 20.0 - sum(float(abs(sum((p1 - p0) ** 2) ** 0.5)) for _, p0, p1, _, _ in de.vanos(1))
    return dict(terreno=de.LOTE.area, pav=pav, vol_zap=vol_zap, exc=vol_zap * 2.2, n_per=n_per, n_isla=n_isla,
                kg_naves=kg_naves, kg_isla=kg_isla * 1.08, area_naves=area_naves, area_isla=de.TECHO_ISLA.area,
                frentes=frentes, plazas=len(de.PLAZAS_1), rest1=de.RESTAURANTE.area, rest2=de.PISO2_REST.area)


def partidas():
    m = metrados()
    o, q = "obra", "equipo"
    e1 = [
        ("01 OBRAS PRELIMINARES Y PAVIMENTO", [
            ("Limpieza, trazo y nivelación", "m²", m["terreno"], 3.5, o),
            ("Pavimento de concreto f'c 210, e = 0.15 m, con juntas (combis y camionetas)", "m²", m["pav"], 95, o),
            ("Red pluvial: canaletas de piso, buzones y descarga a la vía", "glb", 1, 9500, o),
        ]),
        ("02 CIMENTACIÓN", [
            ("Excavación y relleno de zapatas", "m³", m["exc"], 45, o),
            ("Zapatas y pedestales de concreto armado (perímetro y la isla para 2 pisos)", "m³", m["vol_zap"], 1150, o),
        ]),
        ("03 ESTRUCTURA METÁLICA", [
            ("Naves R1 y R2: tijerales, correas, vigas de borde, VT-1 y columnas (fabricado, pintado y montado)",
             "kg", m["kg_naves"], 11.8, o),
            ("Isla central: columnas HSS para 2 pisos y techo a dos aguas definitivo", "kg", m["kg_isla"], 12.2, o),
        ]),
        ("04 COBERTURAS", [
            ("Cobertura termoacústica TR-4 con poliuretano (naves R1 y R2)", "m²", m["area_naves"], 75, o),
            ("Cobertura termoacústica del techo alto de la isla", "m²", m["area_isla"], 75, o),
            ("Canaletas de acero galvanizado y bajantes de PVC Ø 4\"", "ml", 75, 110, o),
        ]),
        ("05 CERCOS, PORTONES Y CASETAS", [
            ("Cerco de los frentes (muro de albañilería tarrajeado y reja metálica, h = 2.40 m)", "ml", m["frentes"], 420, o),
            ("Portones vehiculares V-1 y V-2 de 2 hojas (6.00 × 2.40 m)", "m²", 2 * 6.0 * 2.4, 600, o),
            ("Puertas peatonales P-1 y P-2", "und", 2, 1300, o),
            ("Garita de control y SS.HH. (albañilería, techo, acabados y aparatos)", "m²",
             de.GARITA.area + de.SSHH.area, 2200, o),
        ]),
        ("06 INSTALACIONES Y SEGURIDAD", [
            ("Instalaciones eléctricas: tablero, alumbrado LED de plazas y pasillos, tomacorrientes", "m²", m["pav"], 26, o),
            ("Agua y desagüe de la garita y SS.HH.", "glb", 1, 3500, o),
            ("CCTV (6 cámaras con grabador), luces de emergencia, extintores y señalización", "glb", 1, 6500, q),
        ]),
        ("07 SEÑALIZACIÓN DEL ESTACIONAMIENTO", [
            ("Pintura de tráfico: plazas, numeración, flechas, pasos peatonales y símbolo accesible", "glb", 1, 3800, o),
            ("Topes de llantas prefabricados", "und", m["plazas"], 85, o),
            ("Protectores de columnas (pintura amarilla y negra + guardacantos)", "und", m["n_per"] + m["n_isla"], 60, o),
        ]),
    ]
    e2 = [
        ("08 ESTRUCTURA DEL RESTAURANTE", [
            ("Entrepiso: vigas y viguetas W sobre las columnas existentes + losa colaborante", "m²", m["rest2"], 760, o),
            ("Escalera metálica en U (2 tramos)", "glb", 1, 22000, o),
            ("Ascensor de 2 paradas (cabina 1.20 × 1.40 m)", "und", 1, 60000, q),
        ]),
        ("09 CERRAMIENTOS Y ACABADOS", [
            ("Fachadas: mamparas de vidrio templado y muros de albañilería (2 pisos)", "m²", 2 * 46 * 3.2, 260, o),
            ("Tabiques interiores de drywall (cocina, SS.HH., depósitos)", "m²", 95, 85, o),
            ("Porcelanato en salones, cocina y SS.HH.", "m²", m["rest1"] + m["rest2"], 150, o),
            ("Cielo raso del 1.er piso y enchapes de cocina y SS.HH.", "m²", m["rest1"] + 60, 95, o),
            ("Baranda de vidrio laminado de la terraza (2.º piso)", "ml", 22, 950, o),
            ("Puertas interiores y de servicio", "und", 10, 700, o),
        ]),
        ("10 INSTALACIONES DEL RESTAURANTE", [
            ("Instalaciones eléctricas", "m²", m["rest1"] + m["rest2"], 120, o),
            ("Instalaciones sanitarias (incl. trampa de grasas)", "m²", m["rest1"] + m["rest2"], 95, o),
            ("Red de GLP con caseta, regulador y detector", "glb", 1, 9000, o),
            ("Seguridad: extintores PQS y K, detectores, luces de emergencia, señalización", "glb", 1, 5000, o),
            ("Sonido ambiental y para música en vivo", "glb", 1, 7000, q),
        ]),
        ("11 EQUIPAMIENTO DE COCINA Y BAR", [
            ("Horno pollero a leña de 40-48 pollos con chimenea", "und", 1, 17000, q),
            ("Parrilla a carbón y freidora industrial", "glb", 1, 6500, q),
            ("Campana extractora con filtros, ducto y extractor", "glb", 1, 12000, q),
            ("Cámara de conservación y conservadoras", "glb", 1, 18000, q),
            ("Mesas de acero inoxidable y lavaderos", "glb", 1, 9500, q),
            ("Barra del bar (2.º piso) y contrabarra", "ml", 6.6, 2200, q),
        ]),
        ("12 MOBILIARIO", [
            ("Juegos de mesa de 4 con sillas", "jgo", 33, 1000, q),
            ("Taburetes de barra", "und", 8, 250, q),
        ]),
    ]
    return e1, e2


def resumen():
    e1, e2 = partidas()
    out = {}
    for nombre, caps, exp in (("etapa1", e1, 12000.0), ("etapa2", e2, 18000.0)):
        obra = sum(c * pu for _, it in caps for _, _, c, pu, t in it if t == "obra")
        eqp = sum(c * pu for _, it in caps for _, _, c, pu, t in it if t == "equipo")
        gg = obra * GG_UTILIDAD
        imp = (obra + eqp + gg + exp) * IMPREVISTOS
        out[nombre] = dict(obra=obra, equipo=eqp, gg=gg, expediente=exp, imprevistos=imp,
                           total=obra + eqp + gg + exp + imp,
                           capitulos=[(c, sum(x * pu for _, _, x, pu, _ in it)) for c, it in caps])
    # parte de la 1.ª etapa que prepara la 2.ª (isla: acero, cobertura y zapatas de 2 pisos)
    m = metrados()
    prep = m["kg_isla"] * 12.2 + m["area_isla"] * 75 + m["n_isla"] * ee.ZAP["isla"] ** 2 * 0.6 * 1150
    out["preparacion_isla"] = prep * (1 + GG_UTILIDAD) * (1 + IMPREVISTOS)
    return out


def variante_austera():
    """1.ª etapa austera: techo de la isla bajo (sin preparar los 2 pisos) y cobertura de aluzinc."""
    r = resumen()
    m = metrados()
    ahorro_isla = 0.55 * r["preparacion_isla"]
    ahorro_cob = (75 - 38) * (m["area_naves"] + m["area_isla"]) * (1 + GG_UTILIDAD) * (1 + IMPREVISTOS)
    sobrecosto_e2 = 0.45 * r["preparacion_isla"]            # en la 2.ª etapa se rehace el techo de la isla
    return dict(total=r["etapa1"]["total"] - ahorro_isla - ahorro_cob, ahorro_isla=ahorro_isla,
                ahorro_cob=ahorro_cob, sobrecosto_e2=sobrecosto_e2)


# --------------------------------------------------------------------------
# Alquiler de la 1.ª etapa
# --------------------------------------------------------------------------
@dataclass
class Escenario:
    nombre: str
    combis: int
    tarifa_combi: float
    abonados: int            # pick-ups, SUV y autos con abono mensual
    tarifa_abono: float
    tickets_dia: float       # rotación diaria en las plazas libres
    ticket: float
    motos: int
    tarifa_moto: float


ESCENARIOS = [
    Escenario("Pesimista", 3, 150.0, 9, 110.0, 6, 4.0, 4, 35.0),
    Escenario("Base", 4, 180.0, 11, 130.0, 10, 5.0, 6, 40.0),
    Escenario("Optimista", 4, 200.0, 14, 150.0, 8, 6.0, 6, 45.0),
]
PERSONAL_ANUAL = 1130.0 * (1.09 + 1 / 24) * 12       # un guardián-cobrador (RMV, verificar la vigente)
OPEX_FIJO = {"Energía (alumbrado LED nocturno)": 2400.0, "Agua y desagüe": 420.0, "Predial y arbitrios": 1200.0,
             "Seguro multirriesgo y RC": 2200.0, "Tributos (Nuevo RUS)": 600.0, "CCTV, internet y útiles": 1500.0}
MANT = 0.008             # mantenimiento anual (% de la inversión de la 1.ª etapa)
RAMPA = [0.65, 0.90]
TASA = 0.10
HORIZONTE = 15


def ingreso_mensual(e: Escenario):
    return e.combis * e.tarifa_combi + e.abonados * e.tarifa_abono + e.tickets_dia * e.ticket * 30 + \
        e.motos * e.tarifa_moto


def flujo(e: Escenario, inversion, con_personal=True):
    filas, acum = [], -inversion
    opex = (PERSONAL_ANUAL if con_personal else 0.0) + sum(OPEX_FIJO.values()) + MANT * inversion
    for t in range(1, HORIZONTE + 1):
        f = RAMPA[t - 1] if t <= len(RAMPA) else 1.0
        ing = ingreso_mensual(e) * 12 * f * 1.03 ** (t - 1)
        op = opex * 1.03 ** (t - 1)
        neto = ing - op
        acum += neto
        filas.append(dict(anio=t, ingresos=ing, opex=op, neto=neto, acum=acum))
    return filas


def indicadores(e: Escenario, inversion, con_personal=True):
    fl = flujo(e, inversion, con_personal)
    van = -inversion + sum(f["neto"] / (1 + TASA) ** f["anio"] for f in fl)
    rec = next((f["anio"] for f in fl if f["acum"] >= 0), None)
    if rec is None and fl[-1]["neto"] > 0:                   # extrapolación con el neto del último año
        rec = HORIZONTE + (-fl[-1]["acum"]) / fl[-1]["neto"]
    neto_estable = fl[2]["neto"]
    return dict(ingreso_mes=ingreso_mensual(e), neto_anio3=neto_estable, van=van, recupero=rec,
                rendimiento=neto_estable / inversion)


def exportar_xlsx(ruta):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    e1, e2 = partidas()
    r = resumen()
    wb = Workbook()
    fino = Side(style="thin", color="999999")
    borde = Border(left=fino, right=fino, top=fino, bottom=fino)
    neg, gris, azul = Font(bold=True), PatternFill("solid", fgColor="E6E6E6"), PatternFill("solid", fgColor="DCE6F1")
    soles = '#,##0.00'

    def hoja(ws, titulo, caps, exp):
        ws.append([titulo]); ws["A1"].font = Font(bold=True, size=13)
        ws.append(["Precios referenciales con IGV puestos en Mendoza (Amazonas); metrados del anteproyecto."])
        ws.append([])
        ws.append(["Ítem", "Descripción", "Und.", "Metrado", "P.U. (S/)", "Parcial (S/)", "Tipo"])
        for c in ws[4]:
            c.font, c.fill, c.border = neg, gris, borde
        fila, f_obra, f_eq = 5, [], []
        for cap, items in caps:
            ws.cell(row=fila, column=1, value=cap.split(" ")[0]).font = neg
            ws.cell(row=fila, column=2, value=cap[3:]).font = neg
            fcap = fila
            fila += 1
            ini = fila
            for i, (d, u, x, pu, t) in enumerate(items, start=1):
                ws.cell(row=fila, column=1, value=f"{cap.split(' ')[0]}.{i:02d}")
                ws.cell(row=fila, column=2, value=d)
                ws.cell(row=fila, column=3, value=u)
                ws.cell(row=fila, column=4, value=round(x, 2)).number_format = '#,##0.00'
                ws.cell(row=fila, column=5, value=pu).number_format = soles
                ws.cell(row=fila, column=6, value=f"=D{fila}*E{fila}").number_format = soles
                ws.cell(row=fila, column=7, value="obra" if t == "obra" else "compra directa")
                (f_obra if t == "obra" else f_eq).append(fila)
                fila += 1
            c = ws.cell(row=fcap, column=6, value=f"=SUM(F{ini}:F{fila - 1})")
            c.number_format, c.font = soles, neg
            for col in range(1, 8):
                ws.cell(row=fcap, column=col).fill = azul
        fila += 1

        def tot(etq, form, bold=False):
            nonlocal fila
            ws.cell(row=fila, column=2, value=etq).font = Font(bold=bold)
            c = ws.cell(row=fila, column=6, value=form)
            c.number_format, c.font = soles, Font(bold=bold)
            fila += 1
            return fila - 1

        a = tot("Costo directo de obra", "=" + "+".join(f"F{x}" for x in f_obra))
        b = tot("Equipos y compras directas", "=" + ("+".join(f"F{x}" for x in f_eq) if f_eq else "0"))
        c_ = tot(f"Gastos generales y utilidad ({GG_UTILIDAD:.0%} de la obra)", f"=F{a}*{GG_UTILIDAD}")
        d_ = tot("Expediente técnico, licencia y trámites", f"={exp}")
        e_ = tot(f"Imprevistos ({IMPREVISTOS:.0%})", f"=(F{a}+F{b}+F{c_}+F{d_})*{IMPREVISTOS}")
        t_ = tot("TOTAL REFERENCIAL (S/ con IGV)", f"=F{a}+F{b}+F{c_}+F{d_}+F{e_}", True)
        for rr in range(4, fila):
            for col in range(1, 8):
                ws.cell(row=rr, column=col).border = borde
                ws.cell(row=rr, column=col).alignment = Alignment(vertical="center", wrap_text=col == 2)
        for i, w in enumerate([8, 80, 7, 11, 12, 15, 15], start=1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A5"
        return t_

    ws1 = wb.active
    ws1.title = "Etapa 1"
    t1 = hoja(ws1, "1.ª ETAPA - ESTACIONAMIENTO 100 % TECHADO (ISLA PREPARADA PARA EL RESTAURANTE)", e1, 12000)
    ws2 = wb.create_sheet("Etapa 2")
    t2 = hoja(ws2, "2.ª ETAPA - RESTAURANTE RECREO DE 2 PISOS SOBRE LA ISLA", e2, 18000)

    # --- alquiler (fórmulas vivas)
    wa = wb.create_sheet("Alquiler etapa 1")
    wa.append(["ALQUILER DE LA 1.ª ETAPA - supuestos editables (celdas amarillas)"])
    wa["A1"].font = Font(bold=True, size=13)
    amarillo = PatternFill("solid", fgColor="FFF2CC")
    wa.append([])
    wa.append(["Concepto", "Pesimista", "Base", "Optimista"])
    for c in wa[3]:
        c.font, c.fill = neg, gris
    campos = [("Combis con abono mensual", "combis"), ("Tarifa combi (S/ por mes)", "tarifa_combi"),
              ("Pick-ups / autos con abono", "abonados"), ("Tarifa abono (S/ por mes)", "tarifa_abono"),
              ("Tickets de rotación por día", "tickets_dia"), ("Ticket promedio (S/)", "ticket"),
              ("Motos con abono", "motos"), ("Tarifa moto (S/ por mes)", "tarifa_moto")]
    for etq, k in campos:
        wa.append([etq] + [getattr(e, k) for e in ESCENARIOS])
        for col in range(2, 5):
            wa.cell(row=wa.max_row, column=col).fill = amarillo
    f_ing = wa.max_row + 1
    wa.append(["Ingreso mensual pleno (S/)"] + [f"={c}4*{c}5+{c}6*{c}7+{c}8*{c}9*30+{c}10*{c}11" for c in "BCD"])
    wa.append(["Inversión 1.ª etapa (S/)"] + [f"='Etapa 1'!F{t1}"] * 3)
    opex_fijo = PERSONAL_ANUAL + sum(OPEX_FIJO.values())
    wa.append(["Gastos anuales: guardián, energía, seguro, predial, tributos (S/)"] + [round(opex_fijo, 0)] * 3)
    for col in range(2, 5):
        wa.cell(row=wa.max_row, column=col).fill = amarillo
    wa.append([f"Mantenimiento anual ({MANT:.1%} de la inversión)"] + [f"={c}{f_ing + 1}*{MANT}" for c in "BCD"])
    wa.append([])
    wa.append(["Año", "Neto pesimista", "Neto base", "Neto optimista", "Acumulado base"])
    for c in wa[wa.max_row]:
        c.font, c.fill = neg, gris
    f0 = wa.max_row + 1
    for t in range(1, HORIZONTE + 1):
        f = RAMPA[t - 1] if t <= len(RAMPA) else 1.0
        fila = [t] + [f"={c}{f_ing}*12*{f}*1.03^({t}-1)-({c}{f_ing + 2}+{c}{f_ing + 3})*1.03^({t}-1)" for c in "BCD"]
        fila.append(f"=-C{f_ing + 1}+SUM(C{f0}:C{f0 + t - 1})")
        wa.append(fila)
    for row in wa.iter_rows(min_row=4, max_row=wa.max_row):
        for c in row[1:]:
            c.number_format = '#,##0'
    wa.column_dimensions["A"].width = 58
    for col in "BCDE":
        wa.column_dimensions[col].width = 16

    ws = wb.create_sheet("Resumen", 0)
    ws.append(["ESTACIONAMIENTO TECHADO Y RESTAURANTE RECREO - RESUMEN"])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append(["Soles con IGV, diciembre de 2026. Ajustar tarifas en la hoja 'Alquiler etapa 1'."])
    ws.append([])
    ws.append(["Concepto", "S/"])
    for c in ws[4]:
        c.font, c.fill = neg, gris
    ws.append(["Inversión 1.ª etapa (estacionamiento techado)", f"='Etapa 1'!F{t1}"])
    ws.append(["   de la cual, preparación de la isla para el restaurante", round(r["preparacion_isla"], 0)])
    ws.append(["Inversión 2.ª etapa (restaurante recreo)", f"='Etapa 2'!F{t2}"])
    ws.append(["TOTAL DEL PROYECTO", "=B5+B7"])
    for row in ws.iter_rows(min_row=5, max_row=ws.max_row):
        row[1].number_format = '#,##0'
    ws.column_dimensions["A"].width = 60
    ws.column_dimensions["B"].width = 18
    sup = wb.create_sheet("Supuestos")
    for t in ["Precios referenciales con IGV y flete a Mendoza (sondeo de noviembre de 2026); validar con 3 cotizaciones.",
              "Acero: metrado del predimensionamiento (estructura_er.py); capacidad portante supuesta 1.0 kg/cm².",
              "Alquiler: tarifas y ocupación supuestas para Mendoza; ajustarlas con un sondeo de cocheras locales.",
              "No incluye terreno, conexiones domiciliarias, capital de trabajo ni el menaje del restaurante.",
              "El almacén de leña y el garaje existentes se conservan sin intervención."]:
        sup.append([t])
    sup.column_dimensions["A"].width = 120
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    wb.save(ruta)
    return ruta


if __name__ == "__main__":
    r = resumen()
    for k in ("etapa1", "etapa2"):
        d = r[k]
        print(k, f"TOTAL {d['total']:,.0f}  (obra {d['obra']:,.0f}, equipos {d['equipo']:,.0f})")
        for c, val in d["capitulos"]:
            print(f"   {c:58s} {val:12,.0f}")
    print("preparación de la isla", f"{r['preparacion_isla']:,.0f}")
    va = variante_austera()
    print("variante austera", {k: round(v) for k, v in va.items()})
    for inv, nom in ((r["etapa1"]["total"], "completa"), (va["total"], "austera")):
        for cp in (True, False):
            for e in ESCENARIOS:
                i = indicadores(e, inv, cp)
                print(nom, "con guardián" if cp else "sin guardián", e.nombre,
                      {k: (round(v, 3) if isinstance(v, float) else v) for k, v in i.items()})
    print(exportar_xlsx(os.path.join(de.AQUI, "salida", "Presupuesto_y_Alquiler_Estacionamiento_Recreo.xlsx")))
