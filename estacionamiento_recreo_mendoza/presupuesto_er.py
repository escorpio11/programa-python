"""
Presupuesto referencial por etapas y flujo del alquiler de la 1.ª etapa (soles, con IGV, puesto en Mendoza).

Metrados desde la geometría (`diseno_er.py`) y el cálculo de la estructura (`estructura_er.py`: lista de
materiales en barras de 6 m, cimentación y costo de fabricación y montaje). Precios del sondeo de noviembre de
2026 usado en los anteproyectos anteriores: validarlos con 3 cotizaciones de talleres metalmecánicos.
Salida: salida/Presupuesto_y_Alquiler_Estacionamiento_Recreo.xlsx (con fórmulas).
"""
from __future__ import annotations

import os
from collections import Counter
from dataclasses import dataclass

from shapely.ops import unary_union

import diseno_er as de
import estructura_er as ee

GG_UTILIDAD = 0.12
IMPREVISTOS = 0.08
EXPEDIENTE = {"etapa1": 12000.0, "etapa2": 18000.0}

# precios unitarios de cimentación (S/ con IGV, material + mano de obra)
PU_CIM = dict(excavacion=40.0, relleno=30.0, eliminacion=25.0, solado_m2=38.0, concreto_zap=500.0,
              concreto_dado=540.0, encofrado=45.0, acero=6.50)


def _lista(cat):
    return sum(f[3] * f[5] for f in ee.LISTA if f[0] in cat)


def metrados():
    pav = de.INTERIOR.difference(unary_union([de.LENA, de.GARAJE, de.ISLA])).area
    cols = de.columnas()
    tipos = Counter(p.tipo for p in de.PLAZAS_1)
    C = ee.CONCRETO
    relleno = max(0.0, C["excavacion"] - C["zapatas"] - C["solado"] - C["dados"] * 0.8)
    frentes = 30.0 + 20.0 - sum(float(((p1 - p0) ** 2).sum() ** 0.5) for _, p0, p1, _, _ in de.vanos(1))
    return dict(terreno=de.LOTE.area, pav=pav, jardin=de.JARDIN.area, n_col=len(cols),
                n_isla=sum(1 for c in cols if c[2] == "isla"), plazas=len(de.PLAZAS_1), tipos=tipos,
                motos=len(de.MOTOS_1), frentes=frentes, area_techo=de.TECHO_R1.area + de.TECHO_R2.area,
                relleno=relleno, rest1=de.RESTAURANTE.area, rest2=de.PISO2_REST.area, techo_rest=de.TECHO_ISLA.area)


def preparacion_isla():
    """Sobrecosto de la 1.ª etapa por dejar la isla lista para el restaurante de 2 pisos.

    Columnas CI-1 (200×200×6) en vez de CM-2 (150×150×4.5) y zapatas Z-2/Z-4 en vez de una zapata de
    1.20 × 1.20 × 0.50 m con dado de 0.40 m, que bastaría para el techo del estacionamiento solo."""
    n = sum(1 for _, _, t in de.columnas() if t == "isla")
    h = de.altura_techo(de.D_COL_ISLA) - ee.ALT_DADO
    dkg = (ee.SECS["COL_I"].kg_m - ee.CATALOGO["TC150x4.5"].kg_m) * h * n
    acero = dkg * (ee.PRECIO["tubo_imp"] + ee.PRECIO["fab_montaje"])
    v_real = 0.0
    for c, _, t in de.columnas():
        if t != "isla":
            continue
        z = ee.ZAP_TIPOS[ee.TIPO_ZAPATA[c]]
        v_real += ee.huella_zapata(c).area * z["h"] + z["dado"] ** 2 * (z["Df"] - z["h"] + ee.ALT_DADO)
    v_min = n * (1.20 * 1.20 * 0.50 + 0.40 ** 2 * (1.20 - 0.50 + ee.ALT_DADO))
    cim = (v_real - v_min) * (PU_CIM["concreto_zap"] + 75 * PU_CIM["acero"] + 2.0 * PU_CIM["excavacion"])
    return dict(kg=dkg, acero=acero, m3=v_real - v_min, cimentacion=cim, total=acero + cim)


def partidas():
    m = metrados()
    C, M = ee.CONCRETO, ee.MET
    o, q = "obra", "equipo"
    e1 = [
        ("01 OBRAS PRELIMINARES Y PAVIMENTO", [
            ("Limpieza, trazo y nivelación del terreno", "m²", m["terreno"], 3.5, o),
            ("Pavimento de concreto f'c 210 kg/cm², e = 0.15 m, con juntas (pasillos y plazas)", "m²", m["pav"], 95, o),
            ("Red pluvial de piso: canaletas con rejilla, buzón y descarga a la vía", "glb", 1, 9500, o),
        ]),
        ("02 CIMENTACIÓN DE LA ESTRUCTURA METÁLICA", [
            ("Excavación manual de zapatas y viga VC-1 (terreno normal)", "m³", C["excavacion"],
             PU_CIM["excavacion"], o),
            ("Solado de concreto f'c 100 kg/cm², e = 0.10 m", "m²", C["solado"] / 0.10, PU_CIM["solado_m2"], o),
            ("Concreto f'c 210 kg/cm² en zapatas Z-1 a Z-4 y viga de cimentación VC-1", "m³", C["zapatas"],
             PU_CIM["concreto_zap"], o),
            ("Concreto f'c 210 kg/cm² en dados (pedestales) hasta +0.50 m", "m³", C["dados"], PU_CIM["concreto_dado"], o),
            ("Encofrado y desencofrado de dados y VC-1", "m²", C["encofrado"], PU_CIM["encofrado"], o),
            ("Acero corrugado ASTM A615 Gr. 60, habilitado y colocado", "kg", C["acero_kg"], PU_CIM["acero"], o),
            ("Relleno compactado con material propio", "m³", m["relleno"], PU_CIM["relleno"], o),
            ("Eliminación de material excedente", "m³", C["excavacion"] - m["relleno"], PU_CIM["eliminacion"], o),
        ]),
        ("03 ESTRUCTURA METÁLICA (ver Lista_Materiales_Estructura_Metalica.xlsx)", [
            ("Tubos ASTM A500, planchas A36, ángulos y varillas (suministro)", "glb", 1,
             round(_lista(("Tubos", "Planchas", "Perfiles")), 2), o),
            ("Pernos de anclaje F1554, pernos A325 y templadores", "glb", 1, round(_lista(("Pernos",)), 2), o),
            ("Soldadura E7018 / E6011 y consumibles", "glb", 1, round(_lista(("Soldadura",)), 2), o),
            ("Pintura: base epóxica (2 capas) y esmalte poliuretano (materiales)", "glb", 1,
             round(_lista(("Pintura",)), 2), o),
            ("Fabricación en taller, transporte y montaje (andamios y tecle)", "kg", ee.ACERO_KG,
             ee.PRECIO["fab_montaje"], o),
            ("Limpieza mecánica SSPC-SP3 y aplicación de pintura", "m²", M["area_pint"], ee.PRECIO["pintura_m2"], o),
        ]),
        ("04 COBERTURA Y DRENAJE DEL TECHO", [
            ("Calamina TR-4 aluzinc prepintada 0.40 mm, traslúcidas, tornillos y tapajuntas (suministro)", "glb", 1,
             round(_lista(("Cobertura",)), 2), o),
            ("Instalación de la cobertura", "m²", M["area_cob"], 9.0, o),
            ("Canaletas galvanizadas y bajantes PVC Ø 4\" (suministro e instalación)", "glb", 1,
             round(_lista(("Drenaje",)), 2), o),
        ]),
        ("05 CERCOS, PORTONES, GARITA Y JARDÍN", [
            ("Cerco de los frentes (muro de albañilería tarrajeado y reja metálica, h = 2.40 m)", "ml", m["frentes"], 420, o),
            ("Portones vehiculares V-1 y V-2 de 2 hojas (6.00 × 2.40 m, V-2 con puerta peatonal)", "m²",
             2 * 6.0 * 2.4, 600, o),
            ("Puerta peatonal P-2", "und", 1, 1300, o),
            ("Garita de control y SS.HH. (albañilería, techo, acabados y aparatos)", "m²",
             de.GARITA.area + de.SSHH.area, 2200, o),
            ("Jardín de la isla de recreo: tierra de chacra, césped, árboles, sardinel y senderos", "m²", m["jardin"],
             45, o),
        ]),
        ("06 INSTALACIONES Y SEGURIDAD", [
            ("Instalaciones eléctricas: tablero, alumbrado LED de plazas y pasillos, tomacorrientes", "m²",
             m["pav"], 26, o),
            ("Agua y desagüe de la garita y SS.HH.", "glb", 1, 3500, o),
            ("CCTV (6 cámaras con grabador), luces de emergencia, extintores y señalización", "glb", 1, 6500, q),
        ]),
        ("07 SEÑALIZACIÓN DEL ESTACIONAMIENTO", [
            ("Pintura de tráfico: plazas, numeración, flechas, pasos peatonales y símbolo accesible", "glb", 1, 3200, o),
            ("Topes de llantas prefabricados (a 0.90 m del muro)", "und", m["plazas"], 85, o),
            ("Protectores de dados y columnas (pintura amarilla y negra + guardacantos)", "und", m["n_col"], 60, o),
        ]),
    ]
    e2 = [
        ("08 ESTRUCTURA DEL RESTAURANTE", [
            ("Retiro del jardín y nivelación de la isla", "glb", 1, 1500, o),
            ("Prolongación de las columnas CI-1 sobre el empalme empernado (+3.60 a +6.90 m)", "und", m["n_isla"],
             1800, o),
            ("Entrepiso: vigas y viguetas de acero sobre las columnas CI-1 + losa colaborante", "m²", m["rest2"], 760, o),
            ("Techo propio del restaurante a dos aguas: tijerales, correas y cobertura termoacústica", "m²",
             m["techo_rest"], 320, o),
            ("Escalera metálica en U (2 tramos) con pasos de plancha estriada y baranda", "glb", 1, 22000, o),
            ("Ingreso accesible del 1.er piso: rampa, pasamanos y piso podotáctil", "glb", 1, 2500, o),
        ]),
        ("09 CERRAMIENTOS Y ACABADOS", [
            ("Fachadas: mamparas de vidrio templado y muros de albañilería (2 pisos)", "m²", 2 * 46 * 3.2, 260, o),
            ("Tabiques interiores de drywall (cocina, SS.HH., depósitos)", "m²", 95, 85, o),
            ("Porcelanato en salones, cocina y SS.HH.", "m²", m["rest1"] + m["rest2"], 150, o),
            ("Cielo raso del 1.er piso y enchapes de cocina y SS.HH.", "m²", m["rest1"] + 60, 95, o),
            ("Baranda de vidrio laminado de la terraza (2.º piso)", "ml", 22, 950, o),
            ("Puertas interiores y de servicio (incl. SS.HH. accesible del 1.er piso)", "und", 10, 700, o),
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
    for nombre, caps in (("etapa1", e1), ("etapa2", e2)):
        exp = EXPEDIENTE[nombre]
        obra = sum(c * pu for _, it in caps for _, _, c, pu, t in it if t == "obra")
        eqp = sum(c * pu for _, it in caps for _, _, c, pu, t in it if t == "equipo")
        gg = obra * GG_UTILIDAD
        imp = (obra + eqp + gg + exp) * IMPREVISTOS
        out[nombre] = dict(obra=obra, equipo=eqp, gg=gg, expediente=exp, imprevistos=imp,
                           total=obra + eqp + gg + exp + imp,
                           capitulos=[(c, sum(x * pu for _, _, x, pu, _ in it)) for c, it in caps])
    k = (1 + GG_UTILIDAD) * (1 + IMPREVISTOS)
    out["preparacion_isla"] = preparacion_isla()["total"] * k
    caps1 = dict(out["etapa1"]["capitulos"])
    est = sum(v for c, v in caps1.items() if c.startswith(("02", "03", "04")))
    out["estructura_techo"] = est * k              # cimentación + estructura + cobertura, con GG e imprevistos
    out["estructura_directo"] = est
    return out


def variante_sin_preparar():
    """1.ª etapa sin preparar la isla: columnas CM-2 y zapatas pequeñas en el borde de la isla.

    Ahorra hoy, pero en la 2.ª etapa el restaurante necesitaría su propia estructura (columnas y zapatas
    nuevas dentro de la isla, separadas de las del estacionamiento): se estima 1.8 veces lo ahorrado."""
    r = resumen()
    ahorro = r["preparacion_isla"]
    return dict(total=r["etapa1"]["total"] - ahorro, ahorro=ahorro, sobrecosto_e2=1.8 * ahorro)


# --------------------------------------------------------------------------
# Alquiler de la 1.ª etapa (13 plazas: 4 combis, 8 pick-ups, 1 accesible; 8 motos)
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
    Escenario("Pesimista", 3, 150.0, 6, 110.0, 3, 4.0, 4, 35.0),
    Escenario("Base", 4, 180.0, 7, 130.0, 5, 5.0, 6, 40.0),
    Escenario("Optimista", 4, 200.0, 8, 150.0, 4, 6.0, 8, 45.0),
]
PERSONAL_ANUAL = 1130.0 * (1.09 + 1 / 24) * 12       # un guardián-cobrador (RMV, verificar la vigente)
OPEX_FIJO = {"Energía (alumbrado LED nocturno)": 2400.0, "Agua y desagüe": 420.0, "Predial y arbitrios": 1200.0,
             "Seguro multirriesgo y RC": 2200.0, "Tributos (Nuevo RUS)": 600.0, "CCTV, internet y útiles": 1500.0,
             "Jardín de la isla (riego y poda)": 600.0}
MANT = 0.008             # mantenimiento anual (% de la inversión de la 1.ª etapa): repintado, tornillos, canaletas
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
    m = metrados()
    wb = Workbook()
    fino = Side(style="thin", color="999999")
    borde = Border(left=fino, right=fino, top=fino, bottom=fino)
    neg, gris, azul = Font(bold=True), PatternFill("solid", fgColor="E6E6E6"), PatternFill("solid", fgColor="DCE6F1")
    soles = '#,##0.00'

    def hoja(ws, titulo, caps, exp):
        ws.append([titulo]); ws["A1"].font = Font(bold=True, size=13)
        ws.append(["Precios referenciales con IGV puestos en Mendoza (Amazonas, Perú); metrados del anteproyecto."])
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
        d_ = tot("Expediente técnico (arquitectura y estructuras firmadas por CIP), licencia y trámites", f"={exp}")
        e_ = tot(f"Imprevistos ({IMPREVISTOS:.0%})", f"=(F{a}+F{b}+F{c_}+F{d_})*{IMPREVISTOS}")
        t_ = tot("TOTAL REFERENCIAL (S/ con IGV)", f"=F{a}+F{b}+F{c_}+F{d_}+F{e_}", True)
        for rr in range(4, fila):
            for col in range(1, 8):
                ws.cell(row=rr, column=col).border = borde
                ws.cell(row=rr, column=col).alignment = Alignment(vertical="center", wrap_text=col == 2)
        for i, w in enumerate([8, 84, 7, 11, 12, 15, 15], start=1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A5"
        return t_

    ws1 = wb.active
    ws1.title = "Etapa 1"
    t1 = hoja(ws1, f"1.ª ETAPA - ESTACIONAMIENTO 100 % TECHADO ({m['plazas']} PLAZAS + {m['motos']} MOTOS) E ISLA "
                   f"DE RECREO (JARDÍN)", e1, EXPEDIENTE["etapa1"])
    ws2 = wb.create_sheet("Etapa 2")
    t2 = hoja(ws2, "2.ª ETAPA - RESTAURANTE RECREO DE 2 PISOS SOBRE LA ISLA (SIN ASCENSOR)", e2, EXPEDIENTE["etapa2"])

    # --- alquiler (fórmulas vivas)
    wa = wb.create_sheet("Alquiler etapa 1")
    wa.append([f"ALQUILER DE LA 1.ª ETAPA - {m['plazas']} plazas ({m['tipos']['combi']} combis, "
               f"{m['tipos']['pickup']} pick-ups, {m['tipos']['accesible']} accesible) y {m['motos']} motos - "
               f"supuestos editables (celdas amarillas)"])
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
    wa.append(["Gastos anuales: guardián, energía, seguro, predial, tributos, jardín (S/)"] + [round(opex_fijo, 0)] * 3)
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
    wa.column_dimensions["A"].width = 62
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
    ws.append(["Inversión 1.ª etapa (estacionamiento techado + jardín)", f"='Etapa 1'!F{t1}"])
    ws.append(["   de la cual, cimentación + estructura metálica + cobertura (con GG e imprevistos)",
               round(r["estructura_techo"], 0)])
    ws.append(["   de la cual, preparación de la isla para el restaurante (columnas CI-1 y zapatas Z-2/Z-4)",
               round(r["preparacion_isla"], 0)])
    ws.append(["Inversión 2.ª etapa (restaurante recreo, sin ascensor)", f"='Etapa 2'!F{t2}"])
    ws.append(["TOTAL DEL PROYECTO", "=B5+B8"])
    for row in ws.iter_rows(min_row=5, max_row=ws.max_row):
        row[1].number_format = '#,##0'
    ws.append([])
    ws.append(["Acero estructural (kg)", round(ee.ACERO_KG, 0)])
    ws.append(["Techo de las naves R1 y R2 (m² en planta)", round(m["area_techo"], 1)])
    ws.append(["Costo de cimentación + estructura + cobertura por m² de techo (S/ / m², directo)",
               round(r["estructura_directo"] / m["area_techo"], 0)])
    ws.column_dimensions["A"].width = 88
    ws.column_dimensions["B"].width = 18
    sup = wb.create_sheet("Supuestos")
    for t in ["Precios referenciales con IGV y flete a Mendoza (sondeo de noviembre de 2026); validar con 3 cotizaciones.",
              "Estructura: cálculo de estructura_er.py (E.020, E.030, E.090 LRFD); capacidad portante supuesta 1.0 kg/cm².",
              "Tubos 150×150 y 200×200 mm: se compran en Lima (importados) y se trasladan a Mendoza.",
              "Alquiler: tarifas y ocupación supuestas para Mendoza; ajustarlas con un sondeo de cocheras locales.",
              "No incluye terreno, conexiones domiciliarias, capital de trabajo ni el menaje del restaurante.",
              "El almacén de leña y el garaje existentes se conservan sin intervención.",
              "La isla central no tiene estacionamiento: es jardín en la 1.ª etapa y restaurante en la 2.ª.",
              "El restaurante no tiene ascensor: el 1.er piso concentra el ingreso accesible, el SS.HH. accesible y "
              "todo el servicio; el 2.º piso (terraza) se sube por escalera. Confirmar con la municipalidad (A.120)."]:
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
            print(f"   {c:70s} {val:12,.0f}")
    print("estructura+cimentación+cobertura", f"{r['estructura_techo']:,.0f}", "directo", f"{r['estructura_directo']:,.0f}")
    print("preparación de la isla", f"{r['preparacion_isla']:,.0f}", preparacion_isla())
    va = variante_sin_preparar()
    print("variante sin preparar", {k: round(v) for k, v in va.items()})
    for cp in (True, False):
        for e in ESCENARIOS:
            i = indicadores(e, r["etapa1"]["total"], cp)
            print("con guardián" if cp else "sin guardián", e.nombre,
                  {k: (round(v, 3) if isinstance(v, float) else v) for k, v in i.items()})
    print(exportar_xlsx(os.path.join(de.AQUI, "salida", "Presupuesto_y_Alquiler_Estacionamiento_Recreo.xlsx")))
