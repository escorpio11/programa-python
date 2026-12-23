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


def generar(salida_dir, png_dir=None, solo=None):
    os.makedirs(salida_dir, exist_ok=True)
    if png_dir:
        os.makedirs(png_dir, exist_ok=True)
    ruta = os.path.join(salida_dir, "Planos_Estacionamiento_y_Restaurante_Recreo.pdf")
    laminas = [("A-01", lambda p: lamina_planta(p, png_dir, 1)),
               ("A-02", lambda p: lamina_planta(p, png_dir, 2))]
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
