"""
Láminas del anteproyecto (PDF A3): estacionamiento techado + restaurante recreo central.

    A-01  Etapa 1: estacionamiento techado (combis, pick-ups, autos y motos)
    A-02  Etapa 2: restaurante recreo central y estacionamiento
    A-03  Planta de techos y corte (gálibo de 3.00 m para combis)
    A-04  Restaurante recreo: plantas del 1.er y 2.º piso (esquema, sin ascensor)
    E-01 a E-04  Estructura metálica (ver laminas_estructura_er.py)
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, Polygon as MplPolygon, Rectangle
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(1, os.path.join(AQUI, "..", "estacionamiento_rodriguez_mendoza"))
sys.path.insert(2, os.path.join(AQUI, "..", "polleria_campestre_mendoza"))

import diseno_er as de  # noqa: E402
import dibujo as dib  # noqa: E402
import planos as pl  # noqa: E402
import laminas as lp  # noqa: E402  (utilidades de dibujo de la pollería)
from dibujo import AZUL, GRIS, GRIS_CLARO, LW, ROJO, VERDE, Hoja, Vista, corte_marca, pt  # noqa: E402

dib.PROYECTO = "ESTACIONAMIENTO TECHADO Y RESTAURANTE RECREO"
dib.SUBPROYECTO = "ANTEPROYECTO EN 2 ETAPAS - ESTRUCTURA METÁLICA"
dib.FECHA = "DICIEMBRE 2026"

g = de.g
TOTAL = 8
ESC = 150
ORIGEN = (-3.6, -2.2)
X0, Y0 = 11.5, 34.0

F_PASILLO = "#e8e8e6"
F_COMBI = "#fbe0b8"
F_PICKUP = "#dce9f7"
F_ACC = "#bcd7f2"
F_MOTO = "#fbecc8"
F_ISLA = "#f1ece3"
F_JARDIN = "#dcebd2"
F_REST = "#f6d2ad"
F_EXIST = "#dcd6cc"
F_SERV = "#efe7f4"
F_TECHO = "#dfe7ef"
F_COCINA = "#fde2c8"
F_SSHH = "#e4eef8"
C_VEH = "#1f4e79"
C_PEA = "#2e7d32"
MARRON = "#8a6d3b"
ANG_DC = math.degrees(math.atan2(-de.DC.n[1], -de.DC.n[0]))      # dirección -n del marco D-C (≈ 10°)
COL_TIPO = {"combi": F_COMBI, "pickup": F_PICKUP, "accesible": F_ACC}
ETQ_TIPO = {"combi": "COMBI", "pickup": "PICK-UP", "accesible": "ACCESIBLE"}


def P2(p):
    return np.asarray(p, float)


# ==========================================================================
# Elementos comunes
# ==========================================================================
def dibujar_cercos(v: Vista, etapa):
    anillo = de.LOTE.difference(de.INTERIOR)
    v.poly(anillo, fc="#8f8f8f", ec="none", z=4)
    v.poly(de.LOTE, fc="none", ec="k", lw="grueso", z=5)
    v.poly(de.INTERIOR, fc="none", ec="k", lw="fino", z=5)
    for cod, p0, p1, tipo, _ in de.vanos(etapa):
        p0, p1 = P2(p0), P2(p1)
        hueco = LineString([p0, p1]).buffer(0.4, cap_style=2).intersection(anillo.buffer(0.02))
        v.poly(hueco, fc="white", ec="none", z=4.5)
        t, n = lp._normal_interior(p0, p1)
        w = np.linalg.norm(p1 - p0)
        q0, q1 = p0 + n * de.MURO, p1 + n * de.MURO
        if tipo == "porton2":
            for a, b in ((q0, q0 + t * w / 2), (q1, q1 - t * w / 2)):
                hoja = a + n * (w / 2)
                v.linea([a, hoja], lw="medio", z=6)
                lp._arco(v, a, w / 2, b - a, hoja - a)
        else:
            hoja = q0 + n * w
            v.linea([q0, hoja], lw="medio", z=6)
            lp._arco(v, q0, w, q1 - q0, hoja - q0)


def rotular_vanos(v: Vista, etapa, sep=2.3):
    for cod, p0, p1, tipo, txt in de.vanos(etapa):
        p0, p1 = P2(p0), P2(p1)
        t, n = lp._normal_interior(p0, p1)
        v.texto_a_lo_largo(p0 - n * sep, p1 - n * sep, cod, h=1.8, weight="bold")
        v.texto_a_lo_largo(p0 - n * (sep + 1.1), p1 - n * (sep + 1.1), txt, h=1.3)


def fondo_frente(p: de.Plaza):
    """(d del fondo, signo hacia el frente): las filas de la isla tienen el fondo en d1."""
    return (p.d1, -1.0) if p.fila in ("C", "D") else (p.d0, 1.0)


def silueta_planta(p: de.Plaza, tipo):
    """Contorno simplificado del vehículo en planta (estacionado de culata, a 0.45 m del fondo)."""
    veh = de.VEHICULOS["combi" if tipo == "combi" else "pickup"]
    L, W = veh["largo"], veh["ancho"]
    sm = (p.s0 + p.s1) / 2
    d_f, k = fondo_frente(p)
    a = d_f + k * 0.45
    pts = [(sm - W / 2, a), (sm + W / 2, a), (sm + W / 2, a + k * (L - 0.35)),
           (sm + W / 2 - 0.25, a + k * L), (sm - W / 2 + 0.25, a + k * L), (sm - W / 2, a + k * (L - 0.35))]
    return Polygon([p.borde.punto(s_, d_) for s_, d_ in pts])


def dibujar_plazas(v: Vista, etapa, siluetas=True, h=1.6):
    for p in de.plazas(etapa):
        v.poly(p.poly, fc=COL_TIPO[p.tipo], ec="k", lw="fino", z=3)
        if p.tipo == "accesible":
            v.poly(p.borde.rect(p.s0, p.s0 + 1.2, p.d0, p.d1), fc="none", ec="k", lw="fino", hatch="////",
                   hatch_color=AZUL, z=3.1)
        # tope de llantas a 1.00 m del fondo
        s_a = p.s0 + (1.6 if p.tipo == "accesible" else 0.45)
        d_f, k = fondo_frente(p)
        v.poly(p.borde.rect(s_a, p.s1 - 0.45, d_f + k * 0.85, d_f + k * 1.0), fc="#666666", ec="none", z=3.2)
        sm = (p.s0 + p.s1) / 2 + (0.6 if p.tipo == "accesible" else 0)
        ang = math.degrees(math.atan2(p.borde.n[1], p.borde.n[0]))
        if ang > 90:
            ang -= 180
        if ang < -90:
            ang += 180
        v.texto(p.borde.punto(sm, d_f + k * (de.PROF_INT if p.fila in ("C", "D") else de.PROF_EXT) - k * 0.9),
                p.codigo, h=h + 0.3, weight="bold", z=7)
        v.texto(p.borde.punto(sm, (p.d0 + p.d1) / 2 + 0.2), ETQ_TIPO[p.tipo], h=1.05, ang=ang, z=7,
                color="#333333")
        if siluetas and p.codigo in ("05", "08", "10", "16", "02"):
            v.poly(silueta_planta(p, "combi" if p.tipo == "combi" else "pickup"), fc="none", ec="#555555",
                   lw="fino", ls=(0, (3, 1.5)), z=6)
    motos = de.MOTOS_1 if etapa == 1 else de.MOTOS_2
    for i, m in enumerate(motos):
        v.poly(m, fc=F_MOTO, ec="k", lw="fino", z=3)
        v.texto(np.array(m.centroid.coords[0]), f"M{i + 1}", h=1.0, ang=ANG_DC + 90, z=7)


def dibujar_existentes(v: Vista, h=1.4):
    for poly, txt, ang in ((de.LENA, "ALMACÉN DE\nLEÑA\n(EXISTENTE)", ANG_DC + 90),
                           (de.GARAJE, "GARAJE DEL PROPIETARIO\n(EXISTENTE)", 0)):
        v.poly(poly, fc=F_EXIST, ec="k", lw="grueso", z=3, hatch="xx", hatch_color="#b9b2a6")
        v.texto(np.array(poly.centroid.coords[0]), txt, h=h, weight="bold", ang=ang, linespacing=1.0, z=7,
                bbox=dict(fc="white", ec="none", pad=0.5, alpha=0.9))


def dibujar_columnas(v: Vista, etapa, rotulo=False, lado=None):
    """Columnas orientadas con su nave (negro: perímetro; rojo: borde de la isla, listas para 2 pisos)."""
    for nom, c, tipo in de.columnas():
        q = P2(c)
        col = ROJO if tipo == "isla" else "k"
        v.poly(de.cuadrado(nom, lado or (0.30 if tipo == "isla" else 0.22)), fc=col, ec=col, lw="fino", z=8)
        if rotulo:
            v.texto(q + np.array([0.0, 0.62]), nom, h=1.0, z=8, color=col)


def dibujar_techos(v: Vista, etapa):
    for t in (de.TECHO_R1, de.TECHO_R2):
        v.poly(t, fc="none", ec=AZUL, lw="medio", ls=(0, (6, 2)), z=6.5)
    if etapa == 2:
        v.poly(de.TECHO_ISLA, fc="none", ec=ROJO, lw="medio", ls=(0, (6, 2, 1, 2)), z=6.5)
    for nombre, (a, b) in de.VIGAS.items():
        v.linea([a, b], lw="grueso", color="#7b1fa2", z=6.6)


def flechas_circulacion(v: Vista):
    dA = (de.D_PAS[0] + de.D_PAS[1]) / 2
    v.flecha(de.SD(-0.5, dA), de.SD(7.0, dA), ancho_mm=3.2)
    v.flecha(de.SD(9.0, dA), de.SD(15.0, dA), ancho_mm=3.2)
    vB = (de.D_PAS[0] + de.D_PAS[1]) / 2
    v.flecha((26.5, vB + 0.4), (20.0, vB), ancho_mm=3.2)
    v.flecha((16.0, vB), (9.0, vB), ancho_mm=3.2)
    v.flecha((7.4, vB), (3.6, vB + 1.4), ancho_mm=3.2)
    v.texto(de.SD(11.0, dA + 1.9), "UN SOLO SENTIDO", h=1.3, weight="bold", ang=ANG_DC + 90, color=C_VEH, z=9)
    v.texto((19.6, vB - 1.6), "PASILLO 7.00 m - UN SOLO SENTIDO", h=1.4, weight="bold", color=C_VEH, z=9)


def cotas(v: Vista):
    A, B, C, D = de.A, de.B, de.C, de.D
    v.cota(A, B, offset_mm=24, lado=-1, texto="30.00", h=2.0)
    v.cota(B, C, offset_mm=14, lado=-1, texto="40.00", h=2.0)
    v.cota(C, D, offset_mm=10, lado=-1, texto="30.00", h=2.0)
    v.cota(D, A, offset_mm=44, lado=-1, texto="20.00", h=2.0)
    # bandas a lo largo de B-C
    for (a, b) in ((0.15, 6.15), (6.15, 13.15)):
        v.cota((31.0 - 0.0, a) if False else (2.2, a), (2.2, b), offset_mm=0, h=1.3, ext=False, lado=1)
    # anchos de plaza en la fila B
    pB = [p for p in de.FILA_B]
    v.cota((pB[0].s0, -0.2), (pB[0].s1, -0.2), offset_mm=3.5, lado=-1, h=1.3)
    v.cota((pB[-1].s0, -0.2), (pB[-1].s1, -0.2), offset_mm=3.5, lado=-1, h=1.3)


def marca_norte(v, xy=(296, 262)):
    v.norte(xy, g.NORTE, largo=13)


def cebra(v: Vista, p0, p1, ancho=1.2, n=6):
    """Paso peatonal pintado (franjas) entre p0 y p1."""
    p0, p1 = P2(p0), P2(p1)
    t = (p1 - p0) / np.linalg.norm(p1 - p0)
    nn = np.array([-t[1], t[0]])
    L = np.linalg.norm(p1 - p0)
    k = 0.0
    while k + 0.5 <= L:
        a, b = p0 + t * k, p0 + t * (k + 0.5)
        v.poly(Polygon([a - nn * ancho / 2, b - nn * ancho / 2, b + nn * ancho / 2, a + nn * ancho / 2]),
               fc="white", ec="#9a9a9a", lw="fino", z=2.5)
        k += 1.0


def peatones(v: Vista, etapa):
    """Rutas peatonales bajo techo (verde) y pasos pintados sobre los pasillos."""
    estilo = dict(lw=0.45 * dib.MM, color=C_PEA, ls=(0, (4, 2)), z=9.2)
    p2 = de.DA.punto(sum(de.P3_D) / 2) + 0.8 * np.array(de.DA.n)
    v2 = de.punto_AB(de.V2_B[0] + 0.9) + 0.9 * np.array(de.BA.n)        # puerta peatonal del portón V-2
    if etapa == 1:
        # fila B -> por el frente de las plazas -> puerta peatonal del portón V-2
        v.linea([(28.0, 6.45), (5.0, 6.45), tuple(v2)], **estilo)
        v.flecha_simple((5.6, 6.45), tuple(v2), color=C_PEA, lw="medio", cab=1.6, z=9.3)
        # fila A y motos -> por el frente de las plazas -> puerta P-2 de la calle lateral
        v.linea([de.SD(21.0, 6.45), de.SD(2.8, 6.45), tuple(p2)], **estilo)
        v.flecha_simple(de.SD(3.2, 6.45), tuple(p2), color=C_PEA, lw="medio", cab=1.6, z=9.3)
        # paso pintado hacia la garita y los SS.HH. de la isla
        cebra(v, (12.6, de.D_PAS[0] + 0.25), (12.6, de.D_PAS[1] - 0.1))
        v.linea([(12.6, 6.45), (12.6, 13.7)], **estilo)
        v.flecha_simple((12.6, 12.0), (12.6, 13.75), color=C_PEA, lw="medio", cab=1.6, z=9.3)
    else:
        cebra(v, (16.4, de.D_PAS[0] + 0.2), (16.4, de.D_PAS[1] - 0.1))
        a0, a1 = de.SD(11.6, de.D_PAS[0] + 0.1), de.SD(11.6, de.D_PAS[1] - 0.1)
        cebra(v, a0, a1)
        for a, b in (((16.4, 6.6), (16.4, 13.3)), (de.SD(11.6, 6.6), de.SD(11.6, 13.4))):
            v.linea([a, b], **estilo)
            v.flecha_simple(P2(a) + (P2(b) - P2(a)) * 0.7, b, color=C_PEA, lw="medio", cab=1.6, z=9.3)





# ==========================================================================
# A-01 / A-02  Plantas generales
# ==========================================================================
def lamina_planta(pdf, png_dir, etapa):
    codigo = "A-01" if etapa == 1 else "A-02"
    sub = "1.ª ETAPA: ESTACIONAMIENTO TECHADO" if etapa == 1 else "2.ª ETAPA: RESTAURANTE RECREO CENTRAL"
    h = Hoja(codigo, "PLANTA GENERAL", "ARQUITECTURA", "1/150", etapa, TOTAL, subtitulo=sub)
    v = h.vista(X0, Y0, ESC, ORIGEN)
    pl.dibujar_entorno(v)
    v.poly(de.INTERIOR, fc="#f7f7f5", ec="none", z=0.5)
    v.poly(de.PASILLOS, fc=F_PASILLO, ec="none", z=1)
    v.poly(de.ISLA, fc=F_JARDIN if etapa == 1 else F_ISLA, ec="k", lw="fino", z=1.2)
    dibujar_plazas(v, etapa)
    dibujar_existentes(v)
    if etapa == 1:
        for pol, txt in ((de.GARITA, "GARITA"), (de.SSHH, "SS.HH.")):
            v.poly(pol, fc=F_SERV, ec="k", lw="grueso", z=3)
            v.texto(np.array(pol.centroid.coords[0]), txt, h=1.0, z=7)
        for c in ((14.2, 17.2), (17.6, 22.6), (19.6, 16.4), (15.0, 23.4), (20.9, 24.6), (13.2, 20.0)):
            v.circulo(c, 2.4, fc="#b9d7a8", ec="#5c8a3e", lw="fino", z=2.5)
        v.texto((17.4, 20.0), "ZONA DE RECREO - JARDÍN\nSIN ESTACIONAMIENTO\n(FUTURO RESTAURANTE)", h=1.3,
                weight="bold", color=VERDE, linespacing=1.05, z=9, bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.85))
    else:
        dibujar_restaurante_general(v)
        v.poly(de.GLP, fc="#f3c9c0", ec="k", lw="grueso", z=3)
        v.texto(np.array(de.GLP.centroid.coords[0]), "GLP", h=1.0, ang=ANG_DC + 90, z=7)
    dibujar_techos(v, etapa)
    dibujar_columnas(v, etapa)
    peatones(v, etapa)
    dibujar_cercos(v, etapa)
    rotular_vanos(v, etapa)
    flechas_circulacion(v)
    cotas(v)
    marca_norte(v)
    v.escala_grafica((215, 20), metros=10, paso=2)
    h.titulo_vista(80, 23, "PLANTA GENERAL - " + ("1.ª ETAPA" if etapa == 1 else "2.ª ETAPA"), "ESC. 1/150")

    # ---- franja derecha
    x = h.x_franja + 2.5
    r = de.resumen(etapa)
    filas = [["Combi tipo Hiace / Urvan (3.00 × 6.00 m)", f"{r['combi']}"],
             ["Pick-up tipo Hilux / SUV / auto (2.70 × 6.00 y 5.70 m)", f"{r['pickup']}"],
             ["Accesible (3.80 × 6.00 m, RNE A.120)", f"{r['accesible']}"],
             ["TOTAL PLAZAS TECHADAS", f"{r['total']}"],
             ["Motos (1.00 × 2.20 m)", f"{r['motos']}"]]
    yb = h.tabla(x, 281, ["CUADRO DE ESTACIONAMIENTOS", "CANT."], filas, [72, 14], h_fila=4.0, h_txt=1.45,
                 alinear=["l", "r"])
    veh = de.VEHICULOS
    filas_v = [[veh["combi"]["nombre"].replace("Combi tipo ", ""), f"{veh['combi']['largo']:.2f}",
                f"{veh['combi']['ancho']:.2f}", f"{veh['combi']['alto']:.2f} / {veh['combi']['alto_parrilla']:.2f}"],
               ["Toyota Hilux doble cabina", f"{veh['pickup']['largo']:.2f}", f"{veh['pickup']['ancho']:.2f}",
                f"{veh['pickup']['alto']:.2f}"]]
    yb = h.tabla(x, yb - 8, ["VEHÍCULO DE DISEÑO", "LARGO", "ANCHO", "ALTO"], filas_v, [40, 14, 14, 18],
                 h_fila=3.9, h_txt=1.3, alinear=["l", "r", "r", "r"])
    h.texto(x, yb - 2.6, f"Altura libre bajo la estructura: {de.GALIBO:.2f} m (combis con parrilla).", h=1.35,
            weight="bold")
    items = [("rect", F_COMBI, "Plaza para combi"), ("rect", F_PICKUP, "Plaza para pick-up, SUV o auto"),
             ("rect", F_ACC, "Plaza accesible"), ("rect", F_PASILLO, "Pasillo vehicular techado"),
             ("hatch", (F_EXIST, "xx"), "Estructuras existentes (se conservan)"),
             ("dash", AZUL, "Borde de techo a una agua (naves R1 y R2)"),
             ("col", "k", "Columna metálica del perímetro"),
             ("rect", ROJO, "Columna del borde de la isla (lista para 2 pisos)")]
    if etapa == 1:
        items.insert(4, ("rect", F_JARDIN, "Isla de recreo: jardín, garita y SS.HH."))
    else:
        items.insert(4, ("rect", F_REST, "Restaurante recreo (2 pisos, sin ascensor)"))
        items.insert(6, ("dash", ROJO, "Techo del restaurante (2.ª etapa)"))
    yb = lp.leyenda(h, x, yb - 9, items, paso=3.6)
    if etapa == 1:
        notas = [
            "1. La isla central es zona de recreo: no lleva estacionamiento en ninguna etapa. En la 1.ª etapa es jardín con garita y SS.HH.; en la 2.ª se levanta allí el restaurante.",
            "2. Plazas, pasillos y motos quedan bajo techo; del vehículo a la salida se camina cubierto (puerta peatonal en el portón V-2 y puerta P-2).",
            "3. Un solo sentido: ingreso por la calle lateral (V-1) y salida al Jr. Rodríguez de Mendoza (V-2), con la garita junto a la salida.",
            "4. Las columnas rojas del borde de la isla y sus zapatas se construyen desde ahora para el restaurante de 2 pisos.",
            "5. Se conservan el almacén de leña y el garaje del propietario. Topes de llanta a 0.90 m del fondo de cada plaza.",
        ]
    else:
        notas = [
            "1. El restaurante ocupa la isla central; las 13 plazas y las motos siguen techadas como en la 1.ª etapa.",
            "2. Del auto al restaurante se camina bajo techo: las naves R1 y R2 llegan al borde de la isla.",
            "3. Sin ascensor: el 1.er piso tiene el ingreso accesible, el SS.HH. accesible y la atención completa; al 2.º piso (terraza) se sube por escalera.",
            "4. La caseta de GLP reemplaza dos plazas de motos de la esquina; la leña llega a la cocina cruzando el pasillo A.",
        ]
    h.notas(yb - 2, "NOTAS", notas, h=1.4, ancho_chars=64)
    h.guardar(pdf, os.path.join(png_dir, f"{codigo}.png") if png_dir else None)


def dibujar_restaurante_general(v: Vista):
    v.poly(de.ISLA, fc="#f3e9dc", ec="none", z=1.3)
    v.poly(de.RESTAURANTE, fc=F_REST, ec="k", lw="mgrueso", z=3)
    for nombre, pol, uso in de.ambientes_restaurante(1):
        v.poly(pol, fc={"cocina": F_COCINA, "sshh": F_SSHH, "circ": "#f4f4f4"}.get(uso, F_REST), ec="k",
               lw="fino", z=3.2)
        if nombre:
            v.texto(np.array(pol.representative_point().coords[0]), nombre, h=1.15, z=7, linespacing=1.0,
                    weight="bold" if uso == "salon" else "normal")
    v.texto((16.2, 25.9), "PORCHE", h=1.0, ang=math.degrees(math.atan2(*(de.A - de.D)[::-1])) - 180, z=7)


# ==========================================================================
# A-03  Planta de techos y corte 1-1 / E-01 Estructura
# ==========================================================================
import estructura_er as ee  # noqa: E402

U_CORTE = 15.75        # corte 1-1 por el pórtico P-8








def v_fin_corte():
    ln = LineString([(U_CORTE, -1.0), (U_CORTE, 40.0)]).intersection(de.LOTE)
    return ln.bounds[3]


def dibujar_estructura_planta(v: Vista, correas=True, etiquetas=True, h=1.3):
    """Pórticos, vigas, amarres y correas en planta (1.ª etapa)."""
    if correas:
        for nave, ln in de.correas():
            v.linea(list(ln.coords), lw="fino", color="#9fb6cf", z=3.5)
    for linea in de.AMARRES:
        v.linea([de.col(n) for n in linea], lw="medio", color="k", z=4.4)
    for p in de.PORTICOS:
        a, b = P2(p.p0), P2(p.p1)
        if p.voladizo:
            a = a - (b - a) / np.linalg.norm(b - a) * p.voladizo
        v.linea([a, b], lw="grueso", color="#1565c0", z=4.5)
        if etiquetas:
            d = (b - a) / np.linalg.norm(b - a)
            v.marca_eje(a - d * 1.4, p.nombre.replace("P-", "P"), r_mm=2.3, h=1.25)
    for nombre, (a, b) in de.VIGAS.items():
        v.linea([a, b], lw="mgrueso", color="#7b1fa2", z=4.6)
        if etiquetas:
            m = (P2(a) + P2(b)) / 2
            d = P2(b) - P2(a)
            ang = math.degrees(math.atan2(d[1], d[0]))
            ang = ang - 180 if ang > 90 else (ang + 180 if ang < -90 else ang)
            v.texto(m + np.array([-d[1], d[0]]) / np.linalg.norm(d) * 0.9, nombre, h=h, color="#7b1fa2",
                    weight="bold", ang=ang, z=9)


def lamina_A03(pdf, png_dir):
    h = Hoja("A-03", "PLANTA DE TECHOS Y CORTE", "ARQUITECTURA", "INDICADA", 3, TOTAL,
             subtitulo="1.ª ETAPA: COBERTURA TOTAL Y GÁLIBO DE 3.00 m")
    v = h.vista(22.0, 154.0, 250, (-2.0, -1.0))
    v.poly(de.LOTE, fc="white", ec="k", lw="grueso", z=1)
    v.poly(de.ISLA, fc=F_JARDIN, ec="k", lw="fino", z=1.2)
    for t in (de.TECHO_R1, de.TECHO_R2):
        v.poly(t, fc="#dfe9f3", ec=AZUL, lw="medio", z=2)
    v.poly(de.GARAJE, fc=F_EXIST, ec="k", lw="fino", z=2.5, hatch="xx", hatch_color="#b9b2a6")
    dibujar_estructura_planta(v, etiquetas=False)
    for pa, pb in ((de.SD(7.0, 11.0), de.SD(7.0, 2.5)), (de.SD(18.5, 11.0), de.SD(18.5, 2.5)),
                   ((12.7, 11.5), (12.7, 2.5)), ((24.3, 9.0), (24.3, 2.5))):
        v.flecha_simple(pa, pb, color=AZUL, lw="medio", cab=1.6, z=6)
    v.texto(de.SD(12.0, 9.0), "NAVE R1 - pend. 10 %", h=1.2, ang=ANG_DC + 90, color=AZUL, weight="bold", z=7)
    v.texto((19.0, 4.2), "NAVE R2 - pend. 10 %", h=1.25, color=AZUL, weight="bold", z=7)
    v.texto((16.6, 20.6), "ISLA DE RECREO\nsin techo en la 1.ª etapa", h=1.2, color=VERDE, weight="bold", z=7,
            linespacing=1.0)
    v.texto((28.6, 10.6), "escalón R1/R2\ncon tapajuntas", h=0.95, color="#7b1fa2", z=7, linespacing=1.0)
    # canaletas y bajantes
    for l in ([de.SD(0.2, 0.28), de.SD(23.7, 0.28)], [(0.6, 0.28), (29.35, 0.28)]):
        v.linea(l, lw="mgrueso", color="#1565c0", ls=(0, (3, 1.5)), z=5)
    for nom, c, tipo in de.columnas():
        v.poly(de.cuadrado(nom, 0.35 if tipo == "isla" else 0.25), fc=ROJO if tipo == "isla" else "k", ec="k",
               lw="fino", z=8)
        if nom[0] in "CB" and nom != "C2":
            v.circulo(P2(c), 0.9, fc="#90caf9", ec="#1565c0", lw="fino", z=8.5)
    corte_marca(v, (U_CORTE, -1.5), (U_CORTE, v_fin_corte() + 1.5), "1", lado=-1, h=2.2)
    v.norte((196, 262), g.NORTE, largo=10)
    h.titulo_vista(212, 160, "PLANTA DE TECHOS", "ESC. 1/250", ancho=52)
    _corte_1(h, 22.0, 52.0, etapa=1)
    # ---- franja derecha
    x = h.x_franja + 2.5
    b0, b1 = de.TECHO_BAJO, de.altura_techo(de.D_COL_ISLA)
    filas = [["Nave R1 (fila A, pasillo A, motos, leña)", f"{de.TECHO_R1.area:.0f}", f"{b0:.2f} → {b1:.2f}"],
             ["Nave R2 (fila B, pasillo B)", f"{de.TECHO_R2.area:.0f}", f"{b0:.2f} → {b1:.2f}"],
             ["TOTAL TECHADO 1.ª ETAPA", f"{de.TECHO_R1.area + de.TECHO_R2.area:.0f}", ""]]
    yb = h.tabla(x, 281, ["TECHO", "m²", "ALTURA (m)"], filas, [52, 14, 20], h_fila=4.0, h_txt=1.35,
                 alinear=["l", "r", "c"])
    filas = [[k, val] for k, val in (("Gálibo libre bajo tijerales", f"{de.GALIBO:.2f} m (cordón inf. +3.10)"),
                                     ("Pendiente de las naves", "10 % hacia los muros"),
                                     ("Cobertura", "TR-4 aluzinc prepintada 0.40 mm"),
                                     ("Iluminación natural", "1 de cada 8 planchas traslúcida"),
                                     ("Canaletas", "plancha galv. 0.6 mm, 0.30 × 0.20 m"),
                                     ("Bajantes", "PVC SAP Ø 4\" junto a columnas"))]
    yb = h.tabla(x, yb - 7, ["CRITERIO", "VALOR"], filas, [40, 46], h_fila=3.9, h_txt=1.3, alinear=["l", "l"])
    notas = [
        "1. Las naves R1 y R2 cubren plazas, pasillos y motos: el conductor y los pasajeros bajan del vehículo bajo techo.",
        "2. Los tijerales tienen el cordón inferior horizontal a +3.10 m: entra una combi con parrilla cargada (2.85 m) sin tocar la estructura.",
        "3. El agua va a canaletas junto a los muros colindantes (nunca al vecino) y baja por bajantes junto a las columnas a la red pluvial que descarga a la calle.",
        "4. La isla queda sin techo en la 1.ª etapa (jardín); el techo propio del restaurante se construye en la 2.ª etapa.",
        "5. Estructura, perfiles y uniones: láminas E-01 a E-04.",
    ]
    h.notas(yb - 6, "NOTAS", notas, h=1.35, ancho_chars=66)
    h.guardar(pdf, os.path.join(png_dir, "A-03.png") if png_dir else None)


def _silueta_lateral(tipo, x_ini, sentido=1):
    """Perfil lateral (eje horizontal = v) de combi o pick-up, apoyado en el piso."""
    if tipo == "combi":
        L, H = 5.38, 2.30
        pts = [(0, 0.32), (0, 1.95), (0.25, H), (4.6, H), (5.15, 1.55), (L, 1.10), (L, 0.32)]
        extra = [((0.5, H), (4.3, H + 0.5))]            # parrilla y carga
    else:
        L, H = 5.33, 1.82
        pts = [(0, 0.35), (0.05, 0.95), (2.05, 0.95), (2.15, 1.78), (2.4, H), (3.55, H), (4.25, 1.15),
               (5.10, 1.05), (L, 0.85), (L, 0.40)]
        extra = []
    if sentido < 0:
        pts = [(L - a, b) for a, b in pts]
        extra = [((L - b[0], a[1]), (L - a[0], b[1])) for a, b in extra]
    poly = Polygon([(x_ini + a, b) for a, b in pts])
    cajas = [box(x_ini + a[0], a[1], x_ini + b[0], b[1]) for a, b in extra]
    ruedas = [(x_ini + (0.9 if sentido > 0 else L - 0.9), 0.33), (x_ini + (L - 1.0 if sentido > 0 else 1.0), 0.33)]
    return poly, cajas, ruedas


def _dibujar_portico_elev(v: Vista, nombre, x_ini, columnas=True, lw_c="grueso", lw_a="fino", correas=True):
    """Tijeral y columnas de un pórtico en elevación (x = distancia horizontal + x_ini, y = cota)."""
    import estructura_er as ee
    a = ee.RESULTADOS[nombre]
    m = a["m"]
    for e in m.elems:
        (xi, yi), (xj, yj) = m.nodos[e.i], m.nodos[e.j]
        if e.grupo.startswith("COL"):
            continue
        v.linea([(x_ini + xi, yi), (x_ini + xj, yj)], lw=lw_c if e.grupo in ("CS", "CI") else lw_a, z=5)
    if columnas:
        p = de.portico(nombre)
        for col, x in ((p.col0, 0.0), (p.col1, p.L)):
            if col == "VT-1":
                continue
            sec = ee.SECS[col]
            top = de.altura_techo(p.dist_muro(p.p0) + x)
            w = sec.b / 1000
            v.poly(box(x_ini + x - w / 2, ee.ALT_DADO, x_ini + x + w / 2, top + 0.04), fc="#d9d9d9", ec="k",
                   lw="fino", z=4.8)
            v.poly(box(x_ini + x - 0.15 - w / 4, ee.ALT_DADO, x_ini + x + 0.15 + w / 4, ee.ALT_DADO + 0.02),
                   fc="k", ec="k", lw="fino", z=4.9)
    if correas:
        T = a["info"]["T"]
        for nd in T:
            x, y = m.nodos[nd]
            v.poly(box(x_ini + x - 0.025, y + 0.04, x_ini + x + 0.025, y + 0.14), fc="#5b7fa6", ec="k", lw="fino", z=5.2)
    return a


def _zapata_elev(v: Vista, x_col, tipo, x_ini, x_fin):
    import estructura_er as ee
    z = ee.ZAP_TIPOS[tipo]
    y0 = -z["Df"]
    v.poly(box(x_ini - 0.05, y0 - 0.10, x_fin + 0.05, y0), fc="#e6e6e6", ec="k", lw="fino", z=3)       # solado
    v.poly(box(x_ini, y0, x_fin, y0 + z["h"]), fc="#cfcfcf", ec="k", lw="fino", z=3.2, hatch="..",
           hatch_color="#8c8c8c")
    d = z["dado"]
    v.poly(box(x_col - d / 2, y0 + z["h"], x_col + d / 2, ee.ALT_DADO), fc="#cfcfcf", ec="k", lw="fino", z=3.4,
           hatch="..", hatch_color="#8c8c8c")


def _corte_1(h: Hoja, x0, y0, etapa=1, escala=100):
    """Corte 1-1 por u = U_CORTE (pórtico P-8): fila B, pasillo B e isla."""
    import estructura_er as ee
    v = h.vista(x0, y0, escala, (-0.8, -1.7))
    v_fin = v_fin_corte()
    v.poly(box(-0.8, -1.7, v_fin + 1.2, 0.0), fc="#efe8da", ec="none", z=1, hatch="..", hatch_color="#c8b99a")
    v.linea([(-0.8, 0.0), (v_fin + 1.2, 0.0)], lw="grueso", z=5)
    for a_, b_ in ((0.0, de.MURO), (v_fin - de.MURO, v_fin)):
        v.poly(box(a_, 0.0, b_, 2.40), fc="#bdbdbd", ec="k", lw="fino", z=4)
    v.texto((-0.45, 1.2), "MURO\nCOLINDANTE", h=0.95, ang=90, z=7, linespacing=1.0)
    p = de.portico("P-8")
    c0, c1 = p.dist_muro(p.p0), p.dist_muro(p.p1)
    _dibujar_portico_elev(v, "P-8", c0)
    _zapata_elev(v, c0, ee.TIPO_ZAPATA[p.col0], 0.0, ee.ZAP_TIPOS["Z-1"]["L"])
    zi = ee.ZAP_TIPOS[ee.TIPO_ZAPATA[p.col1]]
    _zapata_elev(v, c1, ee.TIPO_ZAPATA[p.col1], c1 - zi["L"] / 2, c1 + zi["L"] / 2)
    top0, top1 = de.altura_techo(c0), de.altura_techo(c1)
    # cobertura, canaleta, amarres y bajante
    k = (top1 - top0) / (c1 - c0)
    cob = lambda x: top0 + k * (x - c0) + 0.16
    v.linea([(0.18, cob(0.18)), (c1 + 0.12, cob(c1 + 0.12))], lw="mgrueso", color=AZUL, z=5.5)
    v.poly(box(0.17, top0 - 0.17, 0.40, top0 + 0.03), fc="#90caf9", ec="#1565c0", lw="fino", z=5.6)
    v.linea([(0.55, top0 - 0.15), (0.55, 0.15)], lw="medio", color="#1565c0", ls=(0, (4, 2)), z=5.6)
    for x_, y_ in ((c0, top0), (c1, top1)):
        v.poly(box(x_ - 0.05, y_ - 0.05, x_ + 0.05, y_ + 0.05), fc="white", ec="k", lw="fino", z=5.7)
    # vehículo en la fila B
    poly, cajas, ruedas = _silueta_lateral("combi", 0.6, 1)
    v.poly(poly, fc="#f2f2f2", ec="k", lw="medio", z=6)
    for c in cajas:
        v.poly(c, fc="#e0d6c3", ec="k", lw="fino", z=6, hatch="//", hatch_color="#8c7b63")
    for r in ruedas:
        v.circulo(r, 0.33 * v.k, fc="#333333", ec="k", lw="fino", z=6.5)
    v.poly(box(0.15 + 0.85, 0.0, 0.15 + 1.0, 0.12), fc="#666666", ec="none", z=6)                  # tope de llanta
    if etapa == 1:
        for xx in (16.0, 19.5, 23.0):
            v.circulo((xx, 1.0), 0.9 * v.k, fc="#b9d7a8", ec="#5c8a3e", lw="fino", z=6)
            v.linea([(xx, 0.0), (xx, 0.4)], lw="medio", color="#6d4c41", z=6)
        v.poly(box(14.4, 0.40, 15.6, 0.45), fc="#c8a27a", ec="k", lw="fino", z=6)                     # banca
        lp._persona(v, 17.6, 0.0)
        v.linea([(c1, top1 + 0.06), (c1, top1 + 0.55)], lw="fino", ls=(0, (3, 2)), color=ROJO, z=5)
        v.texto((c1 + 0.3, top1 + 0.75), "empalme para el restaurante (2.ª etapa)", h=1.05, color=ROJO,
                ha="left", z=7)
    else:
        ci = c1
        v.poly(box(ci - 0.10, top1, ci + 0.10, de.ALERO_ISLA), fc="#eeeeee", ec="k", lw="fino", z=4.7)
        v_cum = (ci + v_fin) / 2
        v.poly(box(v_cum - 0.10, ee.ALT_DADO, v_cum + 0.10, de.CUMBRERA_ISLA), fc="#eeeeee", ec="k", lw="fino", z=4.7)
        _zapata_elev(v, v_cum, "Z-2", v_cum - 0.75, v_cum + 0.75)
        alero0, alero1 = ci - 0.6, v_fin - 0.3
        v.linea([(alero0, de.ALERO_ISLA), (v_cum, de.CUMBRERA_ISLA), (alero1, de.ALERO_ISLA)], lw="mgrueso",
                color=ROJO, z=6)
        v.linea([(ci, de.ALERO_ISLA - 0.3), (alero1, de.ALERO_ISLA - 0.3)], lw="fino", z=5)
    v.cota((3.4, 0.0), (3.4, de.CORDON_INF - 0.04), offset_mm=0, h=1.35, texto="3.06 libre", ext=False)
    v.cota((4.8, 0.0), (4.8, 2.85), offset_mm=0, h=1.25, texto="2.85", ext=False)
    tramos = [(0.15, 6.15, "FILA B 6.00"), (6.15, 13.15, "PASILLO 7.00")]
    tramos.append((13.15, v_fin - 0.15, "ISLA DE RECREO (JARDÍN)" if etapa == 1 else "RESTAURANTE"))
    for (a_, b_, t) in tramos:
        v.cota((a_, -0.25), (b_, -0.25), offset_mm=4, lado=-1, texto=t, h=1.3)
    v.cota((c0, -1.65), (c1, -1.65), offset_mm=3, lado=-1, texto=f"LUZ {c1 - c0:.2f} (P-8)", h=1.25)
    niveles = [(top1, f"+{top1:.2f}"), (top0, f"+{top0:.2f}"), (de.CORDON_INF, "+3.10"), (0.0, "±0.00")]
    if etapa == 2:
        niveles = [(de.CUMBRERA_ISLA, "+8.20"), (de.ALERO_ISLA, "+6.90"), (de.NPT2, "+3.60")] + niveles
    for z_, txt in niveles:
        q = v.T((v_fin + 0.6, z_))
        v.ax.add_patch(MplPolygon([q, q + np.array([-1.1, 1.3]), q + np.array([1.1, 1.3])], closed=True, fc="white",
                                  ec="k", lw=LW["fino"], zorder=9))
        v.ax.text(q[0] + 1.6, q[1] + 1.4, txt, fontsize=pt(1.25), va="bottom", zorder=9)
    rot = dict(h=1.1, z=8, ha="left")
    v.texto((-0.6, top0 + 0.75), f"COLUMNA {ee.COL_TIPO[p.col0]} {ee.SECS[p.col0].txt.replace('Tubo cuadrado ', '')}",
            **rot)
    v.texto((c1 + 0.3, 2.6), f"COLUMNA {ee.COL_TIPO[p.col1]}\n{ee.SECS[p.col1].txt.replace('Tubo cuadrado ', '')}",
            linespacing=1.0, color=ROJO, **rot)
    v.texto((7.4, (top0 + top1) / 2 + 0.55), f"TIJERAL {p.tipo} - COBERTURA TR-4", h=1.15, z=8, color=AZUL,
            weight="bold")
    v.texto((1.6, -1.05), "Z-1", h=1.1, z=8, weight="bold")
    v.texto((c1 + 0.95, -1.15), ee.TIPO_ZAPATA[p.col1], h=1.1, z=8, weight="bold")
    v.texto((9.6, 1.0), "PASILLO B", h=1.3, z=8)
    titulo = "CORTE 1-1 (1.ª ETAPA)" if etapa == 1 else "CORTE 1-1 (2.ª ETAPA)"
    h.titulo_vista(x0 - 4, y0 - 12, titulo, f"ESC. 1/{escala}", ancho=60)
    return v


# ==========================================================================
# A-04  Restaurante recreo (2.ª etapa): plantas esquemáticas y corte
# ==========================================================================
_n, _t, _p0 = np.array(de.DC.n), np.array(de.DC.t), np.array(de.DC.p0)
_M_LOC = [-_n[0], -_n[1], -_t[0], -_t[1], float(np.dot(_n, _p0)), float(np.dot(_t, _p0))]


def loc(geom):
    """(u, v) -> (x, y) = (-d, -s): calle lateral arriba, pasillo A a la derecha."""
    return affinity.affine_transform(geom, _M_LOC)


def locp(p):
    q = loc(Point(p))
    return np.array([q.x, q.y])


def RLd(s0, s1, d0, d1):
    return box(-d1, -s1, -d0, -s0)


def mesas_en(poly_loc, paso=2.15, margen=1.05, evitar=None):
    libre = poly_loc.buffer(-margen)
    if evitar is not None:
        libre = libre.difference(evitar)
    x0, y0, x1, y1 = libre.bounds
    out = []
    y = y1
    while y >= y0:
        x = x0
        while x <= x1:
            if libre.contains(Point(x, y)):
                out.append((x, y))
            x += paso
        y -= paso
    return out


def _mesa(v: Vista, c, lado=0.8):
    c = np.asarray(c)
    v.poly(box(c[0] - lado / 2, c[1] - lado / 2, c[0] + lado / 2, c[1] + lado / 2), fc="white", ec="k", lw="fino", z=6)
    r = lado / 2 + 0.28
    for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r)):
        q = c + np.array([dx, dy])
        v.poly(box(q[0] - 0.2, q[1] - 0.2, q[0] + 0.2, q[1] + 0.2), fc="white", ec="k", lw="fino", z=6)


def _planta_restaurante(h: Hoja, x0, y0, piso):
    v = h.vista(x0, y0, 100, (-28.6, -14.6))
    isla_l = loc(de.ISLA)
    rest_l = loc(de.RESTAURANTE)
    base = rest_l if piso == 1 else loc(de.PISO2_REST)
    if piso == 1:
        v.poly(isla_l, fc="#f2ede4", ec="k", lw="fino", z=1)                  # porche bajo el 2.º piso
    v.poly(base, fc="#fff8ef", ec="none", z=1.5)
    colores = {"cocina": F_COCINA, "sshh": F_SSHH, "circ": "#f1f1f1", "servicio": "#efe7f4", "salon": "#fff4e6"}
    salon = None
    for nombre, pol, uso in de.ambientes_restaurante(piso):
        pl_ = loc(pol)
        v.poly(pl_, fc=colores.get(uso, "white"), ec="k", lw="fino", z=2)
        if uso == "salon" and nombre:
            salon = pl_
        if nombre:
            c = np.array(pl_.representative_point().coords[0])
            v.texto(c + np.array([0, 0.25]), nombre, h=1.35, weight="bold", z=8, va="bottom", linespacing=1.0)
            v.texto(c - np.array([0, 0.05]), f"{pol.area:.1f} m²", h=1.1, z=8, va="top")
    v.poly(base, fc="none", ec="k", lw="mgrueso", z=5)
    # columnas
    cols = [c for _, c, t in de.columnas() if t == "isla"]
    for c in cols:
        q = locp(c)
        v.poly(box(q[0] - 0.1, q[1] - 0.1, q[0] + 0.1, q[1] + 0.1), fc="k", ec="k", lw="fino", z=7)
    # escalera en U (2 tramos de 1.20 m, 9 pasos de 0.28 m por tramo); sin ascensor
    for k in range(9):
        v.poly(RLd(1.25 + k * 0.28, 1.25 + (k + 1) * 0.28, 17.7, 18.9), fc="white", ec="k", lw="fino", z=6)
        v.poly(RLd(1.25 + k * 0.28, 1.25 + (k + 1) * 0.28, 19.0, 20.1), fc="white", ec="k", lw="fino", z=6)
    if piso == 1:
        # cocina: horno pollero, parrilla, campana y mesa
        for nombre, (s0, s1, d0, d1), fc in (("HP", (1.4, 2.9, 13.3, 14.4), "#e9b98d"),
                                            ("PA", (3.0, 4.1, 13.3, 14.2), "#e9b98d"),
                                            ("FR", (4.2, 4.8, 13.3, 14.1), "#e9b98d"),
                                            ("MT", (2.0, 5.6, 15.4, 16.2), "#f2f2f2"),
                                            ("LV", (5.6, 7.4, 13.3, 13.95), "white")):
            pol = RLd(s0, s1, d0, d1)
            v.poly(pol, fc=fc, ec="k", lw="fino", z=6, hatch="////" if fc == "#e9b98d" else None,
                   hatch_color="#a0703f")
            v.texto(np.array(pol.centroid.coords[0]), nombre, h=1.1, weight="bold", z=8)
        v.poly(RLd(1.3, 5.0, 13.2, 14.6), fc="none", ec="k", lw="fino", ls=(0, (4, 2)), z=6.5)
        # SS.HH.: 3 cubículos
        for k, nom in enumerate(("D", "V", "ACC.")):
            v.poly(RLd(7.7 + k * 1.1, 7.7 + (k + 1) * 1.1, 13.25, 15.4), fc="none", ec="k", lw="fino", z=6)
            v.texto(np.array(RLd(7.7 + k * 1.1, 7.7 + (k + 1) * 1.1, 13.25, 15.4).centroid.coords[0]), nom,
                    h=1.0, z=8)
        v.poly(RLd(7.8, 10.9, 17.7, 18.3), fc="#f2f2f2", ec="k", lw="fino", z=6)          # barra de caja
        evitar = unary_union([RLd(0, 12, 13.0, 20.4)]).buffer(0.3)
        for c in mesas_en(salon, evitar=evitar) if salon is not None else []:
            _mesa(v, c)
        v.texto(locp(de.punto_AB(sum(de.P1_B) / 2)) + np.array([0.9, 0.6]), "INGRESO\nP-1", h=1.15,
                weight="bold", color=C_PEA, z=8, linespacing=1.0)
        v.texto(locp(((16.0 + 22.0) / 2, 13.15)) + np.array([0.0, -0.7]), "INGRESO DESDE EL ESTACIONAMIENTO",
                h=1.15, weight="bold", color=C_PEA, z=8)
    else:
        v.poly(RLd(0.6, 7.2, 15.6, 16.2), fc="#d9b38c", ec="k", lw="fino", z=6)            # barra
        v.poly(RLd(0.5, 7.4, 13.3, 14.0), fc="#f2f2f2", ec="k", lw="fino", z=6)            # contrabarra
        for k in range(8):
            v.circulo(locp(de.SD(0.9 + k * 0.85, 16.7)), 1.6, fc="white", ec="k", lw="fino", z=6)
        for k, nom in enumerate(("D", "V", "ACC.")):
            v.poly(RLd(7.7 + k * 1.1, 7.7 + (k + 1) * 1.1, 13.25, 15.4), fc="none", ec="k", lw="fino", z=6)
        evitar = unary_union([RLd(0, 12, 13.0, 20.4)]).buffer(0.3)
        for c in mesas_en(salon, evitar=evitar) if salon is not None else []:
            _mesa(v, c)
        # baranda hacia las calles (vidrio)
        borde = LineString(list(loc(de.PISO2_REST).exterior.coords))
        for parte in (LineString([locp(de.A) + np.array([0, 0]), locp(de.A)]),):
            pass
        v.texto(locp(de.A) + np.array([2.6, -1.4]), "TERRAZA SOBRE LA\nESQUINA (VIDRIO 1.10 m)", h=1.1, z=8,
                linespacing=1.0, color=AZUL)
    titulo = "1.er PISO (NPT ±0.00)" if piso == 1 else "2.º PISO (NPT +3.60)"
    h.titulo_vista(x0 + 2, y0 - 6, titulo, "ESC. 1/100", ancho=48)
    v.norte((x0 + 132, y0 + 132), (float(np.dot(np.asarray(g.NORTE), -_n)), float(np.dot(np.asarray(g.NORTE), -_t))),
            largo=8)
    return v


def lamina_A04(pdf, png_dir):
    h = Hoja("A-04", "RESTAURANTE RECREO", "ARQUITECTURA", "INDICADA", 4, TOTAL,
             subtitulo="2.ª ETAPA: PLANTAS (ESQUEMA) Y CORTE")
    _planta_restaurante(h, 10.0, 138.0, 1)
    _planta_restaurante(h, 162.0, 138.0, 2)
    v = _corte_1(h, 22.0, 31.0, etapa=2)
    # contenido del restaurante en el corte (2.ª etapa)
    ci, v_fin = de.D_COL_ISLA, v_fin_corte()
    v.poly(box(ci, de.NPT2 - 0.30, v_fin - 0.15, de.NPT2), fc="#bdbdbd", ec="k", lw="fino", z=6)
    v.poly(box(ci + 0.12, 0.0, ci + 0.18, de.NPT2 - 0.30), fc="#cfe6f4", ec="#4a90c2", lw="fino", z=6)
    v.poly(box(v_fin - 1.21, 0.0, v_fin - 1.15, de.NPT2 - 0.30), fc="#cfe6f4", ec="#4a90c2", lw="fino", z=6)
    v.poly(box(v_fin - 0.21, de.NPT2, v_fin - 0.15, de.NPT2 + 1.1), fc="#cfe6f4", ec="#4a90c2", lw="fino", z=6)
    for xx in np.arange(ci + 1.6, v_fin - 2.0, 2.2):
        v.poly(box(xx - 0.4, 0.72, xx + 0.4, 0.76), fc="white", ec="k", lw="fino", z=6)
        v.poly(box(xx - 0.4, de.NPT2 + 0.72, xx + 0.4, de.NPT2 + 0.76), fc="white", ec="k", lw="fino", z=6)
    for xx, zz in ((ci + 2.6, 0.0), (ci + 5.5, de.NPT2), (ci + 8.8, de.NPT2)):
        lp._persona(v, xx, zz)
    v.texto((ci + 4.2, 2.4), "SALÓN (1.er piso)", h=1.3, weight="bold", z=8)
    v.texto((ci + 4.2, de.NPT2 + 2.2), "SALÓN - TERRAZA (2.º piso)", h=1.3, weight="bold", z=8)
    # ---- franja derecha
    x = h.x_franja + 2.5
    filas = []
    for piso in (1, 2):
        for nombre, pol, uso in de.ambientes_restaurante(piso):
            if nombre:
                filas.append([f"{piso}.er piso" if piso == 1 else "2.º piso", nombre.replace("\n", " "), f"{pol.area:.1f}"])
    yb = h.tabla(x, 281, ["PISO", "AMBIENTE", "m²"], filas, [16, 56, 14], h_fila=3.7, h_txt=1.25,
                 alinear=["l", "l", "r"])
    area1 = de.RESTAURANTE.area
    area2 = de.PISO2_REST.area
    sal1 = [p.area for n, p, u in de.ambientes_restaurante(1) if u == "salon"]
    sal2 = [p.area for n, p, u in de.ambientes_restaurante(2) if u == "salon"]
    filas = [["Área techada cerrada (1.er + 2.º piso)", f"{area1 + area2:.0f} m²"],
             ["Aforo en salones (1.5 m²/persona)", f"{(sum(sal1) + sum(sal2)) / 1.5:.0f} personas"],
             ["Mesas de 4 (esquema)", "≈ " + f"{int((sum(sal1) + sum(sal2)) / 4.6)}"]]
    yb = h.tabla(x, yb - 7, ["RESUMEN", ""], filas, [56, 30], h_fila=3.8, h_txt=1.3, alinear=["l", "r"])
    notas = [
        "1. Esquema de la 2.ª etapa: sobre las columnas del borde de la isla (1.ª etapa) se agregan columnas interiores, entrepiso de losa colaborante, techo propio, cerramientos, cocina e instalaciones.",
        "2. Cocina con horno pollero a leña, parrilla y freidora bajo campana; la leña llega del almacén existente cruzando el pasillo A.",
        "3. Ingresos: P-1 (jirón), P-3 (calle lateral), desde el estacionamiento (pasillo B) e ingreso accesible frente a la plaza 01.",
        "4. Sin ascensor: el 1.er piso concentra el ingreso accesible, el SS.HH. accesible y la carta completa (A.120); el 2.º piso es terraza con escalera. Verificar con la municipalidad la exigencia de accesibilidad vigente y el retiro de 1.00 m (porche).",
    ]
    h.notas(yb - 6, "NOTAS", notas, h=1.35, ancho_chars=66)
    h.guardar(pdf, os.path.join(png_dir, "A-04.png") if png_dir else None)


def generar(salida_dir, png_dir=None, solo=None):
    os.makedirs(salida_dir, exist_ok=True)
    if png_dir:
        os.makedirs(png_dir, exist_ok=True)
    ruta = os.path.join(salida_dir, "Planos_Estacionamiento_y_Restaurante_Recreo.pdf")
    laminas = [("A-01", lambda p: lamina_planta(p, png_dir, 1)),
               ("A-02", lambda p: lamina_planta(p, png_dir, 2)),
               ("A-03", lambda p: lamina_A03(p, png_dir)),
               ("A-04", lambda p: lamina_A04(p, png_dir))]
    import laminas_estructura_er as le
    laminas += [(cod, (lambda f: (lambda p: f(p, png_dir)))(fn)) for cod, fn in le.LAMINAS]
    with PdfPages(ruta) as pdf:
        for cod, fn in laminas:
            if solo and cod not in solo:
                continue
            fn(pdf)
        d = pdf.infodict()
        d["Title"] = "Estacionamiento techado y restaurante recreo - Rodríguez de Mendoza (anteproyecto)"
    return ruta


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "salida")
    png = sys.argv[2] if len(sys.argv) > 2 else os.path.join(out, "vistas_previas")
    solo = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    print(generar(out, png, solo))
