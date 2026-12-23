"""
Láminas del anteproyecto (PDF A3): estacionamiento techado + restaurante recreo central.

    A-01  Etapa 1: estacionamiento techado (combis, pick-ups, autos y motos)
    A-02  Etapa 2: restaurante recreo central y estacionamiento
    A-03  Planta de techos y cortes (gálibo de 3.00 m para combis)
    A-04  Restaurante recreo: plantas del 1.er y 2.º piso (esquema)
    E-01  Estructura metálica y cimentación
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
TOTAL = 5
ESC = 150
ORIGEN = (-3.6, -2.2)
X0, Y0 = 11.5, 34.0

F_PASILLO = "#e8e8e6"
F_COMBI = "#fbe0b8"
F_PICKUP = "#dce9f7"
F_ACC = "#bcd7f2"
F_MOTO = "#fbecc8"
F_ISLA = "#f1ece3"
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


def dibujar_columnas(v: Vista, etapa, rotulo=False):
    for nom, c, tipo in de.columnas():
        q = P2(c)
        col = ROJO if tipo == "isla" else "k"
        v.poly(Point(q).buffer(de.COL_LADO / 2, cap_style=3), fc=col, ec=col, lw="fino", z=8)
        if rotulo:
            v.texto(q + np.array([0.0, 0.55]), nom, h=1.0, z=8, color=col)
    for c in de.columnas_isla_interiores():
        v.poly(Point(c).buffer(de.COL_LADO / 2, cap_style=3), fc=ROJO, ec=ROJO, lw="fino", z=8)


def dibujar_techos(v: Vista, etapa):
    for t, col in ((de.TECHO_R1, AZUL), (de.TECHO_R2, AZUL)):
        v.poly(t, fc="none", ec=col, lw="medio", ls=(0, (6, 2)), z=6.5)
    v.poly(de.TECHO_ISLA, fc="none", ec=ROJO, lw="medio", ls=(0, (6, 2, 1, 2)), z=6.5)
    v.linea([de.ESQ_ISLA, de.COL_GARAJE], lw="grueso", color="#7b1fa2", z=6.6)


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
    for (a, b) in ((0.15, 6.15), (6.15, 13.15), (13.15, 18.85)):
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
    """Rutas peatonales techadas (verde) y pasos pintados sobre los pasillos."""
    estilo = dict(lw=0.45 * dib.MM, color=C_PEA, ls=(0, (4, 2)), z=9.2)
    p1 = de.punto_AB(sum(de.P1_B) / 2) + 0.8 * np.array(de.BA.n)
    p2 = de.DA.punto(sum(de.P3_D) / 2) + 0.8 * np.array(de.DA.n)
    if etapa == 1:
        # fila B -> paso sobre el pasillo B -> punta de la isla -> P-1
        cebra(v, (10.6, de.D_PAS[0] + 0.2), (10.6, de.D_PAS[1] - 0.1))
        v.linea([(10.6, 6.4), (10.6, 13.6), (10.6, 15.0), tuple(p1)], **estilo)
        # fila A -> paso sobre el pasillo A -> isla -> P-1 ; y motos/fila A -> P-2 por el borde del pasillo
        a0, a1 = de.SD(8.6, de.D_PAS[0] + 0.1), de.SD(8.6, de.D_PAS[1] - 0.1)
        cebra(v, a0, a1)
        v.linea([de.SD(8.6, 6.4), de.SD(8.6, 13.4), de.SD(8.0, 19.6), (14.8, 19.9), (12.2, 19.0), tuple(p1)],
                **estilo)
        v.linea([de.SD(9.0, 6.3), de.SD(2.8, 6.3), tuple(p2)], **estilo)
        v.flecha_simple(de.SD(3.2, 6.3), tuple(p2), color=C_PEA, lw="medio", cab=1.6, z=9.3)
        v.flecha_simple((11.4, 17.4), tuple(p1), color=C_PEA, lw="medio", cab=1.6, z=9.3)
    else:
        cebra(v, (16.4, de.D_PAS[0] + 0.2), (16.4, de.D_PAS[1] - 0.1))
        a0, a1 = de.SD(11.6, de.D_PAS[0] + 0.1), de.SD(11.6, de.D_PAS[1] - 0.1)
        cebra(v, a0, a1)
        for a, b in (((16.4, 6.6), (16.4, 13.3)), (de.SD(11.6, 6.6), de.SD(11.6, 13.4))):
            v.linea([a, b], **estilo)
            v.flecha_simple(P2(a) + (P2(b) - P2(a)) * 0.7, b, color=C_PEA, lw="medio", cab=1.6, z=9.3)
        for p_ in (p1, de.DA.punto(15.4) + 0.8 * np.array(de.DA.n)):
            v.texto(p_ + 1.2 * (p_ - np.array(de.ISLA.centroid.coords[0])) / np.linalg.norm(
                p_ - np.array(de.ISLA.centroid.coords[0])) * 0, "", h=1.0)


def ruta_peatonal(v: Vista, etapa):
    if etapa == 1:
        pts = [de.FILA_C[0].frente + np.array([1.0, -0.3]) * 0 + np.array([-1.0, 0.6]),
               (10.5, 18.0), tuple(de.punto_AB(sum(de.P1_B) / 2) + np.array([0.6, -0.3]))]
    else:
        pts = []
    if pts:
        v.linea([P2(p) for p in pts], lw=0.5 * dib.MM, color=C_PEA, ls=(0, (4, 2)), z=9)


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
    v.poly(de.ISLA, fc=F_ISLA, ec="k", lw="fino", z=1.2)
    dibujar_plazas(v, etapa)
    dibujar_existentes(v)
    if etapa == 1:
        for pol, txt in ((de.GARITA, "GARITA"), (de.SSHH, "SS.HH.")):
            v.poly(pol, fc=F_SERV, ec="k", lw="grueso", z=3)
            v.texto(np.array(pol.centroid.coords[0]), txt, h=1.0, z=7)
        v.texto((15.6, 21.2), "ISLA CENTRAL\nTECHO ALTO DEFINITIVO\n(FUTURO RESTAURANTE)", h=1.3, weight="bold",
                color=ROJO, linespacing=1.05, z=9, bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.85))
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
             ("dash", ROJO, "Techo alto de la isla central"),
             ("col", "k", "Columna metálica (perímetro)")]
    if etapa == 2:
        items.insert(4, ("rect", F_REST, "Restaurante recreo (2 pisos)"))
    yb = lp.leyenda(h, x, yb - 9, items, paso=3.6)
    if etapa == 1:
        notas = [
            "1. Todo el estacionamiento queda bajo techo: plazas, pasillos, motos y el camino peatonal a la puerta P-1.",
            "2. Circulación en un solo sentido: se ingresa por la calle lateral (V-1) y se sale al Jr. Rodríguez de Mendoza (V-2), con la garita junto a la salida.",
            "3. La isla central lleva desde ahora su techo alto, columnas y zapatas definitivos para el restaurante de la 2.ª etapa; mientras tanto aloja las plazas 14 a 19.",
            "4. Se conservan el almacén de leña y el garaje del propietario.",
        ]
    else:
        notas = [
            "1. El restaurante ocupa la isla central bajo el techo construido en la 1.ª etapa; las plazas 01 a 13 siguen techadas.",
            "2. Del auto al restaurante se camina siempre bajo techo; ingresos peatonales desde ambas calles (P-1 y P-3).",
            "3. La caseta de GLP reemplaza dos plazas de motos; la leña llega a la cocina cruzando el pasillo A.",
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

U_CORTE = 14.6


def lineas_tijerales():
    """Ejes de tijerales: (p0, p1) en (u, v) para las naves R1 y R2."""
    out = []
    s = de.S_COL_ISLA_A[0]
    while s <= de.S_VT1_FIN + 1e-6:
        p0 = de.SD(s, de.D_COL_MURO)
        if s <= de.S_ESQ:
            p1 = de.SD(s, de.D_COL_ISLA)
        else:                                              # apoya en VT-1
            k = (s - de.S_ESQ) / (de.S_VT1_FIN - de.S_ESQ)
            a, b = de.ESQ_ISLA + np.array([-0.3, 0.3]), de.COL_GARAJE
            p1 = a + (b - a) * k
        out.append(("R1", P2(p0), P2(p1)))
        s += ee.SEP_TIJ
    u = 4.30
    while u <= de.COL_GARAJE[0] + 1e-6:
        p0 = np.array([u, de.D_COL_MURO])
        if u <= de.ESQ_ISLA[0] - 0.3:
            v_top = de.D_PAS[1] + 0.25
            ab = de.BA.punto(0)
            v_ab = u * math.tan(math.radians(g.ANGULOS["B"])) - 0.4
            v_top = min(v_top, v_ab)
            p1 = np.array([u, v_top])
        else:
            a, b = de.ESQ_ISLA + np.array([-0.3, 0.3]), de.COL_GARAJE
            k = (u - a[0]) / (b[0] - a[0])
            p1 = a + (b - a) * k
        out.append(("R2", p0, p1))
        u += ee.SEP_TIJ
    return out


def vigas_borde():
    lin = [[de.SD(s, de.D_COL_MURO) for s in (de.S_COL_MURO_CD[0], de.S_COL_MURO_CD[-1])],
           [(u, de.D_COL_MURO) for u in (de.U_COL_MURO_BC[0], de.U_COL_MURO_BC[-1])],
           [de.SD(s, de.D_COL_ISLA) for s in (de.S_COL_ISLA_A[0], de.S_ESQ)],
           [(u, de.D_PAS[1] + 0.25) for u in (de.U_COL_ISLA_B[0], de.ESQ_ISLA[0] - 0.3)]]
    return [[P2(p) for p in l] for l in lin]


def lamina_A03(pdf, png_dir):
    h = Hoja("A-03", "PLANTA DE TECHOS Y CORTE", "ARQUITECTURA", "INDICADA", 3, TOTAL,
             subtitulo="COBERTURA TOTAL Y GÁLIBO DE 3.00 m")
    v = h.vista(22.0, 154.0, 250, (-2.0, -1.0))
    v.poly(de.LOTE, fc="white", ec="k", lw="grueso", z=1)
    for t in (de.TECHO_R1, de.TECHO_R2):
        v.poly(t, fc="#dfe9f3", ec=AZUL, lw="medio", z=2)
    v.poly(de.TECHO_ISLA, fc="#f6d8cf", ec=ROJO, lw="medio", z=3)
    v.poly(de.GARAJE, fc=F_EXIST, ec="k", lw="fino", z=1.5, hatch="xx", hatch_color="#b9b2a6")
    for nave, a, b in lineas_tijerales():
        v.linea([a, b], lw="fino", color="#5b7fa6", z=4)
    for l in vigas_borde():
        v.linea(l, lw="grueso", color="k", z=4.5)
    v.linea([de.ESQ_ISLA, de.COL_GARAJE], lw="mgrueso", color="#7b1fa2", z=4.6)
    # cumbrera de la isla (paralela a B-C) y flechas de pendiente
    x0, y0, x1, y1 = de.TECHO_ISLA.bounds
    v_cum = (de.D_PAS[1] + 25.0) / 2
    cum = LineString([(0, v_cum), (40, v_cum)]).intersection(de.TECHO_ISLA)
    if not cum.is_empty:
        v.linea(list(cum.coords), lw="medio", color=ROJO, z=5)
    for (u_, v0_, v1_) in ((17.0, v_cum - 0.6, de.D_PAS[1] - 0.3), (17.0, v_cum + 0.6, 24.6)):
        v.flecha_simple((u_, v0_), (u_, v1_), color=ROJO, lw="fino", cab=1.4, z=6)
    for pa, pb in ((de.SD(4.0, 11.5), de.SD(4.0, 2.0)), ((20.0, 11.0), (20.0, 2.0))):
        v.flecha_simple(pa, pb, color=AZUL, lw="medio", cab=1.6, z=6)
    v.texto(de.SD(9.0, 9.5), "NAVE R1 - pend. 10 %", h=1.2, ang=ANG_DC + 90, color=AZUL, weight="bold", z=7)
    v.texto((24.5, 4.0), "NAVE R2 - pend. 10 %", h=1.3, color=AZUL, weight="bold", z=7)
    v.texto((17.0, 20.9), "TECHO DE LA ISLA\n2 aguas, alero +6.90", h=1.25, color=ROJO, weight="bold", z=7,
            linespacing=1.0)
    # canaletas y bajantes
    for l in ([de.SD(0.3, 0.45), de.SD(de.S_VT1_FIN + 0.2, 0.45)], [(3.6, 0.45), (29.4, 0.45)]):
        v.linea(l, lw="grueso", color="#1565c0", ls=(0, (3, 1.5)), z=5)
    for nom, c, tipo in de.columnas():
        q = P2(c)
        v.poly(Point(q).buffer(0.2, cap_style=3), fc="k" if tipo != "isla" else ROJO, ec="k", lw="fino", z=8)
        if tipo in ("muro", "garaje"):
            v.circulo(q + np.array([0.0, 0.0]), 0.9, fc="#90caf9", ec="#1565c0", lw="fino", z=8.5)
    for c in de.columnas_isla_interiores():
        v.poly(Point(c).buffer(0.2, cap_style=3), fc=ROJO, ec="k", lw="fino", z=8)
    corte_marca(v, (U_CORTE, -1.5), (U_CORTE, 27.5), "1", lado=-1, h=2.2)
    v.norte((196, 262), g.NORTE, largo=10)
    h.titulo_vista(212, 160, "PLANTA DE TECHOS", "ESC. 1/250", ancho=52)
    _corte_1(h, 24.0, 32.0, etapa=1)
    # ---- franja derecha
    x = h.x_franja + 2.5
    filas = [["Nave R1 (fila A, pasillo A, motos, leña)", f"{de.TECHO_R1.area:.0f}", "3.45 → 4.75"],
             ["Nave R2 (fila B, pasillo B)", f"{de.TECHO_R2.area:.0f}", "3.45 → 4.75"],
             ["Techo de la isla (definitivo)", f"{de.TECHO_ISLA.area:.0f}", "6.90 → 8.20"]]
    yb = h.tabla(x, 281, ["TECHO", "m²", "ALTURA (m)"], filas, [52, 14, 20], h_fila=4.0, h_txt=1.35,
                 alinear=["l", "r", "c"])
    filas = [[k, val] for k, val in (("Gálibo libre (fondo de tijerales)", f"{de.GALIBO:.2f} m"),
                                     ("Pendiente de las naves", "10 % hacia los muros"),
                                     ("Cobertura", "termoacústica TR-4 con PU 30 mm"),
                                     ("Canaletas", "acero galv. 0.40 × 0.20 m"),
                                     ("Bajantes", "PVC Ø 4\" en cada columna"))]
    yb = h.tabla(x, yb - 7, ["CRITERIO", "VALOR"], filas, [46, 40], h_fila=3.9, h_txt=1.3, alinear=["l", "l"])
    notas = [
        "1. Las naves R1 y R2 cubren plazas y pasillos: el conductor y los pasajeros bajan del vehículo bajo techo.",
        "2. Los tijerales llevan el cordón inferior horizontal a +3.10 m, de modo que entra una combi con parrilla y carga (2.85 m) sin tocar la estructura.",
        "3. El agua de las naves va a canaletas junto a los muros colindantes y baja por las columnas a una red pluvial que descarga a la vía; el techo de la isla tiene canaletas propias.",
        "4. El techo alto de la isla se construye en la 1.ª etapa: en la 2.ª se agrega el entrepiso del restaurante sin desmontar nada.",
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


def _corte_1(h: Hoja, x0, y0, etapa=1, escala=100):
    """Corte 1-1 por u = U_CORTE (perpendicular a B-C): fila B, pasillo B, isla."""
    v = h.vista(x0, y0, escala, (-0.8, -1.6))
    v_fin = U_CORTE * math.tan(math.radians(g.ANGULOS["B"]))
    v.poly(box(-0.8, -1.6, v_fin + 1.5, 0.0), fc="#efe8da", ec="none", z=1, hatch="..", hatch_color="#c8b99a")
    v.linea([(-0.8, 0.0), (v_fin + 1.5, 0.0)], lw="grueso", z=5)
    v.poly(box(-0.15, 0.0, 0.0, 2.40), fc="#bdbdbd", ec="k", lw="fino", z=4)               # muro colindante
    v.texto((-0.45, 1.2), "MURO\nVECINO", h=1.0, ang=90, z=7, linespacing=1.0)
    # columna perimetral, tijeral y viga de borde
    c0, c1 = de.D_COL_MURO, de.D_PAS[1] + 0.25
    v.poly(box(c0 - 0.08, 0.0, c0 + 0.08, de.TECHO_BAJO), fc="#d9d9d9", ec="k", lw="fino", z=4)
    v.poly(box(c0 - 0.6, -1.5, c0 + 0.6, -0.9), fc="#cfcfcf", ec="k", lw="fino", z=3, hatch="..", hatch_color="#8c8c8c")
    top0, top1 = de.TECHO_BAJO, de.TECHO_BAJO + de.PENDIENTE * (c1 - c0)
    v.linea([(c0, de.CORDON_INF), (c1, de.CORDON_INF)], lw="medio", z=5)
    v.linea([(c0, top0), (c1, top1)], lw="medio", z=5)
    n = 8
    for i in range(n + 1):
        xa = c0 + (c1 - c0) * i / n
        ya = top0 + (top1 - top0) * i / n
        v.linea([(xa, de.CORDON_INF), (xa, ya)], lw="fino", z=5)
        if i < n:
            xb = c0 + (c1 - c0) * (i + 1) / n
            yb = top0 + (top1 - top0) * (i + 1) / n
            v.linea([(xa, de.CORDON_INF), (xb, yb)] if i % 2 == 0 else [(xa, ya), (xb, de.CORDON_INF)], lw="fino", z=5)
    v.poly(Polygon([(c0 - 0.3, top0 + 0.05), (c1 + 0.1, top1 + 0.05), (c1 + 0.1, top1 + 0.12),
                    (c0 - 0.3, top0 + 0.12)]), fc="#1f4e79", ec="none", z=5.5)
    v.poly(box(c0 - 0.55, top0 - 0.15, c0 - 0.15, top0 + 0.1), fc="#90caf9", ec="#1565c0", lw="fino", z=5.6)  # canaleta
    # columna de la isla (2 pisos) y techo alto
    ci = c1
    v.poly(box(ci - 0.10, 0.0, ci + 0.10, de.ALERO_ISLA), fc="#d9d9d9", ec="k", lw="fino", z=4)
    v.poly(box(ci - 0.95, -1.5, ci + 0.95, -0.9), fc="#cfcfcf", ec="k", lw="fino", z=3, hatch="..", hatch_color="#8c8c8c")
    c2 = de.D_INT[1] + 0.25
    v.poly(box(c2 - 0.10, 0.0, c2 + 0.10, de.ALERO_ISLA + 0.5), fc="#d9d9d9", ec="k", lw="fino", z=4)
    v.poly(box(c2 - 0.95, -1.5, c2 + 0.95, -0.9), fc="#cfcfcf", ec="k", lw="fino", z=3, hatch="..", hatch_color="#8c8c8c")
    v_cum = (de.D_PAS[1] + 25.0) / 2
    alero0, alero1 = de.D_PAS[1] - 0.6, v_fin - 0.3
    v.linea([(alero0, de.ALERO_ISLA), (v_cum, de.CUMBRERA_ISLA), (alero1, de.ALERO_ISLA)], lw="mgrueso", color=ROJO, z=6)
    v.linea([(alero0, de.ALERO_ISLA - 0.3), (alero1, de.ALERO_ISLA - 0.3)], lw="fino", z=5)
    if etapa == 1:
        v.linea([(ci, de.NPT2), (v_fin - 0.6, de.NPT2)], lw="fino", ls=(0, (6, 3)), color=GRIS, z=4)
        v.texto(((ci + v_fin) / 2, de.NPT2 + 0.3), "entrepiso del restaurante (2.ª etapa) +3.60", h=1.15,
                color=GRIS, z=7)
    # vehículos: combi en la fila B y pick-up en la fila C (de culata)
    vehs = [("combi", 0.6, 1)] + ([("pickup", de.D_INT[1] - 0.45 - 5.33, -1)] if etapa == 1 else [])
    for tipo, x_ini, sent in vehs:
        poly, cajas, ruedas = _silueta_lateral(tipo, x_ini, sent)
        v.poly(poly, fc="#f2f2f2", ec="k", lw="medio", z=6)
        for c in cajas:
            v.poly(c, fc="#e0d6c3", ec="k", lw="fino", z=6, hatch="//", hatch_color="#8c7b63")
        for r in ruedas:
            v.circulo(r, 0.33 * v.k, fc="#333333", ec="k", lw="fino", z=6.5)
    v.cota((3.5, 0.0), (3.5, de.CORDON_INF - 0.10), offset_mm=0, h=1.4, texto="3.00 libre", ext=False)
    v.cota((4.8, 0.0), (4.8, 2.85), offset_mm=0, h=1.3, texto="2.85", ext=False)
    tramos = [(0.15, 6.15, "FILA B 6.00"), (6.15, 13.15, "PASILLO 7.00")]
    tramos.append((13.15, 18.85, "FILA C 5.70") if etapa == 1 else (13.15, v_fin - 1.15, "RESTAURANTE"))
    for (a, b, t) in tramos:
        v.cota((a, -0.25), (b, -0.25), offset_mm=5, lado=-1, texto=t, h=1.3)
    for z_, txt in ((de.CUMBRERA_ISLA, "+8.20"), (de.ALERO_ISLA, "+6.90"), (top1, f"+{top1:.2f}"),
                    (top0, f"+{top0:.2f}"), (de.CORDON_INF, "+3.10"), (0.0, "±0.00")):
        q = v.T((v_fin + 1.2, z_))
        v.ax.add_patch(MplPolygon([q, q + np.array([-1.2, 1.4]), q + np.array([1.2, 1.4])], closed=True, fc="white",
                                  ec="k", lw=LW["fino"], zorder=9))
        v.ax.text(q[0] + 1.8, q[1] + 1.6, txt, fontsize=pt(1.3), va="bottom", zorder=9)
    v.texto((3.0, 4.35), "NAVE R2", h=1.3, color=AZUL, weight="bold", z=8)
    v.texto((16.0, 8.6) if etapa == 2 else (16.0, 7.9), "TECHO ALTO DE LA ISLA", h=1.3, color=ROJO, weight="bold", z=8)
    v.texto((9.6, 1.0), "PASILLO B", h=1.3, z=8)
    titulo = "CORTE 1-1 (1.ª ETAPA)" if etapa == 1 else "CORTE 1-1 (2.ª ETAPA)"
    h.titulo_vista(x0 - 4, y0 - 10, titulo, f"ESC. 1/{escala}", ancho=60)
    return v


def lamina_E01(pdf, png_dir):
    h = Hoja("E-01", "ESTRUCTURA METÁLICA Y CIMENTACIÓN", "ESTRUCTURAS", "INDICADA", 5, TOTAL,
             subtitulo="COLUMNAS, ZAPATAS, VIGAS Y TIJERALES")
    v = h.vista(X0, Y0, ESC, ORIGEN)
    v.poly(de.LOTE, fc="white", ec="k", lw="grueso", z=1)
    v.poly(de.ISLA, fc="#fbeee9", ec=ROJO, lw="fino", z=1.5)
    v.poly(de.GARAJE, fc=F_EXIST, ec="k", lw="fino", z=1.5, hatch="xx", hatch_color="#b9b2a6")
    v.poly(de.LENA, fc=F_EXIST, ec="k", lw="fino", z=1.5, hatch="xx", hatch_color="#b9b2a6")
    for p in de.PLAZAS_1:
        v.poly(p.poly, fc="none", ec=GRIS_CLARO, lw="fino", z=1.6)
    for nave, a, b in lineas_tijerales():
        v.linea([a, b], lw="fino", color="#5b7fa6", z=4)
    for l in vigas_borde():
        v.linea(l, lw="mgrueso", color="k", z=4.5)
    v.linea([de.ESQ_ISLA, de.COL_GARAJE], lw="mgrueso", color="#7b1fa2", z=4.6)
    zap = ee.ZAP
    for nom, c, tipo in de.columnas():
        q = P2(c)
        L_ = zap["isla"] if tipo == "isla" else (zap["garaje"] if tipo == "garaje" else zap["perimetro"])
        v.poly(Point(q).buffer(L_ / 2, cap_style=3), fc="none", ec="k", lw="fino", ls=(0, (4, 2)), z=5)
        v.poly(Point(q).buffer(0.12, cap_style=3), fc=ROJO if tipo == "isla" else "k", ec="k", lw="fino", z=8)
        v.texto(q + np.array([0.0, L_ / 2 + 0.45]), nom, h=1.1, z=9, weight="bold",
                color=ROJO if tipo == "isla" else "k")
    for c in de.columnas_isla_interiores():
        v.poly(Point(c).buffer(zap["isla"] / 2, cap_style=3), fc="none", ec="k", lw="fino", ls=(0, (4, 2)), z=5)
        v.poly(Point(c).buffer(0.12, cap_style=3), fc=ROJO, ec="k", lw="fino", z=8)
    v.texto((26.8, 9.0), "VT-1 W14x26", h=1.25, color="#7b1fa2", weight="bold", ang=-55, z=9)
    v.texto(de.SD(12.0, 7.5), f"TIJERALES CADA {ee.SEP_TIJ:.2f} m", h=1.2, ang=ANG_DC, color="#5b7fa6", z=9)
    v.texto((10.5, 4.5), f"TIJERALES CADA {ee.SEP_TIJ:.2f} m", h=1.2, ang=90, color="#5b7fa6", z=9)
    marca_norte(v)
    v.escala_grafica((215, 20), metros=10, paso=2)
    h.titulo_vista(80, 23, "PLANTA DE ESTRUCTURA Y CIMENTACIÓN", "ESC. 1/150")
    # ---- franja derecha
    x = h.x_franja + 2.5
    filas = [[k, val] for k, val in ee.resumen()]
    import textwrap
    y = 282
    h.texto(x, y, "PREDIMENSIONAMIENTO (LRFD)", h=2.0, weight="bold", va="top")
    y -= 5
    for k, val in filas:
        for j, linea in enumerate(textwrap.wrap(f"{k}: {val}", 68)):
            h.texto(x + (0 if j == 0 else 3), y, linea, h=1.25, va="top")
            y -= 2.6
        y -= 0.7
    filas = [[f[0][:50], f"{f[1]}", f[2], f"{f[3]:,.0f}"] for f in ee.METRADO]
    yb = h.tabla(x, y - 4, ["ELEMENTO", "CANT.", "UND", "kg"], filas, [52, 11, 9, 14], h_fila=3.6, h_txt=1.15,
                 alinear=["l", "r", "c", "r"])
    h.texto(x, yb - 2.6, f"TOTAL ACERO ESTRUCTURAL ≈ {ee.ACERO_KG:,.0f} kg", h=1.5, weight="bold")
    notas = [
        "1. Predimensionamiento de anteproyecto. Antes de construir: estudio de mecánica de suelos y cálculo estructural firmado por ingeniero colegiado.",
        "2. Columnas de la isla (rojo) y sus zapatas se dimensionan desde la 1.ª etapa para el restaurante de 2 pisos.",
        "3. Acero ASTM A36 / A572 (W), A500 (HSS y tubos LAC); pintura anticorrosiva epóxica + esmalte.",
        "4. El perfil del tijeral típico y las alturas se muestran en el corte 1-1 de la lámina A-03.",
    ]
    h.notas(yb - 7, "NOTAS", notas, h=1.3, ancho_chars=68)
    h.guardar(pdf, os.path.join(png_dir, "E-01.png") if png_dir else None)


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
    cols = [c for _, c, t in de.columnas() if t == "isla"] + de.columnas_isla_interiores()
    for c in cols:
        q = locp(c)
        v.poly(box(q[0] - 0.1, q[1] - 0.1, q[0] + 0.1, q[1] + 0.1), fc="k", ec="k", lw="fino", z=7)
    # escalera en U (2 tramos de 1.20 m) y ascensor
    for k in range(9):
        v.poly(RLd(1.25 + k * 0.28, 1.25 + (k + 1) * 0.28, 17.7, 18.9), fc="white", ec="k", lw="fino", z=6)
        v.poly(RLd(1.25 + k * 0.28, 1.25 + (k + 1) * 0.28, 19.0, 20.1), fc="white", ec="k", lw="fino", z=6)
    asc = RLd(5.7, 7.2, 17.7, 19.3)
    v.poly(asc, fc="#eef6fb", ec="k", lw="medio", z=6)
    q = np.asarray(asc.exterior.coords)[:4]
    v.linea([q[0], q[2]], lw="fino", z=6.1)
    v.linea([q[1], q[3]], lw="fino", z=6.1)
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
    v = _corte_1(h, 24.0, 29.0, etapa=2)
    # contenido del restaurante en el corte (2.ª etapa)
    ci, v_fin = de.D_PAS[1] + 0.25, U_CORTE * math.tan(math.radians(g.ANGULOS["B"]))
    v.poly(box(ci, de.NPT2 - 0.42, v_fin - 0.6, de.NPT2), fc="#bdbdbd", ec="k", lw="fino", z=6)
    v.poly(box(ci - 0.03, 0.0, ci + 0.03, de.NPT2 - 0.42), fc="#cfe6f4", ec="#4a90c2", lw="fino", z=6)
    v.poly(box(v_fin - 1.65, 0.0, v_fin - 1.59, de.NPT2 - 0.42), fc="#cfe6f4", ec="#4a90c2", lw="fino", z=6)
    v.poly(box(v_fin - 0.66, de.NPT2, v_fin - 0.6, de.NPT2 + 1.1), fc="#cfe6f4", ec="#4a90c2", lw="fino", z=6)
    for xx in np.arange(ci + 1.6, v_fin - 2.0, 2.2):
        v.poly(box(xx - 0.4, 0.72, xx + 0.4, 0.76), fc="white", ec="k", lw="fino", z=6)
        v.poly(box(xx - 0.4, de.NPT2 + 0.72, xx + 0.4, de.NPT2 + 0.76), fc="white", ec="k", lw="fino", z=6)
    for xx, zz in ((ci + 2.6, 0.0), (ci + 5.5, de.NPT2), (ci + 7.8, de.NPT2)):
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
        "1. Esquema de la 2.ª etapa: el restaurante se construye bajo el techo de la isla (1.ª etapa); se agregan entrepiso de losa colaborante, cerramientos, cocina e instalaciones.",
        "2. Cocina con horno pollero a leña, parrilla y freidora bajo campana; la leña llega del almacén existente cruzando el pasillo A.",
        "3. Ingresos: P-1 (jirón), P-3 (calle lateral), desde el estacionamiento (pasillo B) e ingreso accesible frente a la plaza 01.",
        "4. Accesibilidad: ascensor y SS.HH. accesible en cada piso (A.120). Verificar retiro municipal: el 1.er piso se retira 1.00 m de las calles (porche).",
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
               ("A-04", lambda p: lamina_A04(p, png_dir)),
               ("E-01", lambda p: lamina_E01(p, png_dir))]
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
