"""
Láminas de estructuras (A3) del estacionamiento - 1.ª etapa.

    E-01  Planta de estructura y cimentación
    E-02  Pórticos y tijerales (elevaciones)
    E-03  Vigas VT-1 / VB-1, amarres y arriostres (elevaciones)
    E-04  Detalles de uniones, especificaciones técnicas y cuadro de perfiles

Todo sale de diseno_er (geometría) y estructura_er (cálculo y metrado).
"""
from __future__ import annotations

import math
import os
import textwrap

import numpy as np
from matplotlib.patches import Polygon as MplPolygon
from shapely.geometry import LineString, Point, Polygon, box

import laminas_er as la
import diseno_er as de
import estructura_er as ee
import dibujo as dib
from dibujo import AZUL, GRIS, GRIS_CLARO, LW, ROJO, VERDE, Hoja, Vista, pt

P2 = la.P2
MORADO = "#7b1fa2"
AZUL_T = "#1565c0"
F_CONC = "#d5d5d5"


def _sec_corta(nombre):
    s = ee.CATALOGO[nombre]
    return f"{int(s.h)}×{int(s.b)}×{s.t:.1f}"


def _nivel(v: Vista, x, z, txt, h=1.2):
    q = v.T((x, z))
    v.ax.add_patch(MplPolygon([q, q + np.array([-1.0, 1.2]), q + np.array([1.0, 1.2])], closed=True, fc="white",
                              ec="k", lw=LW["fino"], zorder=9))
    v.ax.text(q[0] + 1.5, q[1] + 1.3, txt, fontsize=pt(h), va="bottom", zorder=9)


# ==========================================================================
# E-01  Planta de estructura y cimentación
# ==========================================================================
def _x_arriostre(v: Vista, a, b, etiqueta, h=1.0):
    """Símbolo de arriostre vertical en X en planta, en el centro del paño a-b."""
    a, b = P2(a), P2(b)
    m = (a + b) / 2
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0]])
    for s_ in (1, -1):
        v.linea([m - d * 0.9 - n * 0.35 * s_, m + d * 0.9 + n * 0.35 * s_], lw="medio", color=MORADO, z=7)
    v.texto(m + n * 0.95, etiqueta, h=h, color=MORADO, z=9, weight="bold")


def lamina_E01(pdf, png_dir):
    h = Hoja("E-01", "PLANTA DE ESTRUCTURA Y CIMENTACIÓN", "ESTRUCTURAS", "1/150", 5, la.TOTAL,
             subtitulo="1.ª ETAPA - PÓRTICOS, COLUMNAS, ZAPATAS Y ARRIOSTRES")
    v = h.vista(la.X0, la.Y0, la.ESC, la.ORIGEN)
    anillo = de.LOTE.difference(de.INTERIOR)
    v.poly(anillo, fc="#9e9e9e", ec="none", z=1)
    v.poly(de.LOTE, fc="none", ec="k", lw="grueso", z=5)
    v.poly(de.ISLA, fc="#fbeee9", ec=ROJO, lw="fino", z=1.2)
    v.texto((17.0, 21.4), "ISLA DE RECREO\n(sin estacionamiento)", h=1.3, color=ROJO, weight="bold", z=9,
            linespacing=1.0)
    for pol in (de.LENA, de.GARAJE):
        v.poly(pol, fc=la.F_EXIST, ec="k", lw="fino", z=1.5, hatch="xx", hatch_color="#b9b2a6")
    for p in de.PLAZAS_1:
        v.poly(p.poly, fc="none", ec=GRIS_CLARO, lw="fino", z=1.6)
        v.texto(np.array(p.poly.centroid.coords[0]), p.codigo, h=1.0, color=GRIS_CLARO, z=1.7)
    # zapatas y viga de cimentación
    for n, c, t in de.columnas():
        pol = ee.huella_zapata(n)
        v.poly(pol, fc="#f5f5f5", ec="k", lw="fino", ls=(0, (4, 2)), z=2)
    for a, b in ee.viga_cimentacion():
        v.linea([a, b], lw="mgrueso", color="#8d6e63", ls=(0, (5, 2)), z=2.2)
        m = (P2(a) + P2(b)) / 2
        v.texto(m + np.array([-1.2, 0.0]), "VC-1", h=1.1, color="#6d4c41", weight="bold", z=9,
                ang=la.ANG_DC + 90)
    la.dibujar_estructura_planta(v, correas=True, etiquetas=True, h=1.3)
    for a, b in de.ARRIOSTRES_V:
        _x_arriostre(v, de.col(a), de.col(b), "AV")
    for pa, pb in de.ARRIOSTRES_T:
        diag = ee.diagonales_techo(pa, pb)
        for q0, q1 in diag:
            v.linea([q0, q1], lw="fino", color=MORADO, ls=(0, (2, 1.5)), z=4.7)
        q0, q1 = diag[0]
        v.texto((P2(q0) + P2(q1)) / 2, "AT", h=1.0, color=MORADO, weight="bold", z=9,
                bbox=dict(fc="white", ec="none", pad=0.2, alpha=0.8))
    for n, c, t in de.columnas():
        col = ROJO if t == "isla" else "k"
        v.poly(de.cuadrado(n, 0.32 if t == "isla" else 0.24), fc=col, ec=col, lw="fino", z=8)
        q = P2(c)
        off = np.array([0.0, 0.95]) if q[1] < 2 else np.array([0.0, -1.0]) if t != "isla" else np.array([0.0, 1.0])
        if n in ("C1", "C3", "C4", "C5"):
            off = 1.25 * np.array(de.DC.n) + 1.0 * np.array(de.DC.t)
        if n == "C2":
            off = np.array([0.9, 0.6])
        v.texto(q + off, f"{n}\n{ee.COL_TIPO[n]}", h=0.95, color=col, weight="bold", z=9, linespacing=0.95)
        zc = np.array(ee.huella_zapata(n).centroid.coords[0])
        if n not in ("IE",):
            v.texto(zc + (zc - q) * 0.0 + np.array([0.0, -0.55 if t != "isla" else -0.62]), ee.TIPO_ZAPATA[n],
                    h=0.85, color="#555555", z=8.5)
    la.marca_norte(v)
    v.escala_grafica((215, 20), metros=10, paso=2)
    h.titulo_vista(80, 23, "PLANTA DE ESTRUCTURA Y CIMENTACIÓN", "ESC. 1/150")
    # ---- franja derecha
    x = h.x_franja + 2.5
    filas = []
    for tp, sn, cols in ee.tipos_columna():
        s_ = ee.CATALOGO[sn]
        filas.append([tp, s_.txt.replace("Tubo cuadrado ", ""), ", ".join(cols), f"{len(cols)}"])
    yb = h.tabla(x, 281, ["COLUMNA", "TUBO ASTM A500", "UBICACIÓN", "N.º"], filas, [13, 30, 37, 6], h_fila=3.8,
                 h_txt=1.15, alinear=["l", "l", "l", "r"])
    filas = []
    for tp, z in ee.ZAPATAS.items():
        filas.append([tp, f"{z['B']:.2f}×{z['L']:.2f}×{z['h']:.2f}", f"{z['Df']:.2f}", f"{z['dado']:.2f}",
                      f"{z['n']}", f"{z['q'] / 100:.2f}"])
    yb = h.tabla(x, yb - 5, ["ZAPATA", "B×L×h (m)", "Df", "DADO", "N.º", "q kg/cm²"], filas, [12, 24, 10, 12, 8, 20],
                 h_fila=3.7, h_txt=1.15, alinear=["l", "c", "c", "c", "r", "r"])
    leyenda = [("linea", "#1565c0", "Pórtico (tijeral) P1 a P11"), ("linea", MORADO, "Vigas de celosía VT-1 y VB-1"),
               ("linea", "k", "Viga de amarre VA-1 (tubo 100×100×3.0)"), ("linea", "#9fb6cf", "Correas 100×50×3.0"),
               ("dash", "k", "Zapata (líneas de trazo)")]
    yy = yb - 5
    for tipo, col, txt in leyenda:
        if tipo == "linea":
            h.ax.plot([x, x + 7], [yy, yy], color=col, lw=LW["grueso"])
        else:
            h.ax.plot([x, x + 7], [yy, yy], color=col, lw=LW["fino"], ls=(0, (4, 2)))
        h.texto(x + 9, yy, txt, h=1.2, va="center")
        yy -= 3.2
    h.texto(x, yy, "AV: arriostre vertical en X (varilla Ø 5/8\" con templador)", h=1.15, va="center", color=MORADO)
    yy -= 2.9
    h.texto(x, yy, "AT: arriostre de techo en X entre pórticos (varilla Ø 5/8\")", h=1.15, va="center", color=MORADO)
    yy -= 2.9
    notas = [
        "1. Concreto f'c = 210 kg/cm² en zapatas, dados y viga VC-1; solado de 0.10 m f'c = 100 kg/cm². Acero ASTM A615 Gr. 60.",
        f"2. Capacidad portante supuesta {ee.Q_ADM / 100:.1f} kg/cm² a {ee.ZAP_TIPOS['Z-1']['Df']:.2f} m: confirmar con estudio de mecánica de suelos (E.050) antes de vaciar.",
        "3. Zapatas junto a cercos, leña y garaje son excéntricas (no invaden al vecino ni cimientos existentes). IA1 se une a IA2 con la viga VC-1.",
        "4. Columnas rojas (CI-1) y zapatas Z-2/Z-4 dimensionadas para el restaurante de 2 pisos de la 2.ª etapa.",
        "5. Dados de concreto 0.50 m sobre el piso: protegen las columnas del golpe de vehículos. Topes de llanta en todas las plazas.",
    ]
    h.notas(yy - 2.5, "NOTAS", notas, h=1.25, ancho_chars=70)
    h.guardar(pdf, os.path.join(png_dir, "E-01.png") if png_dir else None)


# ==========================================================================
# E-02  Pórticos y tijerales
# ==========================================================================
def _elev_portico(h: Hoja, nombre, x0, y0, escala, detalle=False):
    """Elevación de un pórtico (sin cimentación) con cotas y rótulos."""
    p = de.portico(nombre)
    a = ee.RESULTADOS[nombre]
    m = a["m"]
    xs = [m.nodos[nd][0] for nd in a["info"]["T"]]
    x_min, x_max = min(xs), max(xs)
    v = h.vista(x0, y0, escala, (x_min - 0.6, -0.4))
    v.linea([(x_min - 0.6, 0.0), (x_max + 0.6, 0.0)], lw="medio", z=4)
    v.poly(box(x_min - 0.6, -0.4, x_max + 0.6, 0.0), fc="#efe8da", ec="none", z=1, hatch="..", hatch_color="#c8b99a")
    la._dibujar_portico_elev(v, nombre, 0.0, lw_c="grueso", lw_a="medio" if detalle else "fino")
    # dados
    for col, x in ((p.col0, 0.0), (p.col1, p.L)):
        if col == "VT-1":
            continue
        d = ee.ZAP_TIPOS[ee.TIPO_ZAPATA[col]]["dado"]
        v.poly(box(x - d / 2, -0.4, x + d / 2, ee.ALT_DADO), fc=F_CONC, ec="k", lw="fino", z=4.5, hatch="..",
               hatch_color="#8c8c8c")
    if p.col1 == "VT-1":
        top = de.altura_techo(p.dist_muro(p.p1))
        v.poly(box(p.L - 0.06, de.CORDON_INF - 0.06, p.L + 0.06, top + 0.06), fc="#e1bee7", ec=MORADO,
               lw="fino", z=4.6)
        v.texto((p.L - 0.25, de.CORDON_INF - 0.5), "montante de VT-1\n(apoyo empernado)", h=1.0, color=MORADO,
                ha="right", z=8, linespacing=1.0)
    # cotas
    n = a["info"]["n"]
    v.cota((0.0, -0.3), (p.L, -0.3), offset_mm=3, lado=-1, h=1.25,
           texto=f"LUZ {p.L:.2f} m = {n} paneles de {p.L / n:.3f}")
    if p.voladizo:
        v.cota((-p.voladizo, -0.3), (0.0, -0.3), offset_mm=3, lado=-1, h=1.25, texto=f"VOLADIZO {p.voladizo:.2f}")
    t0, t1 = de.altura_techo(p.dist_muro(p.p0)), de.altura_techo(p.dist_muro(p.p1))
    v.cota((0.0, de.CORDON_INF), (0.0, t0), offset_mm=4, lado=1, h=1.1, texto=f"{t0 - de.CORDON_INF:.2f}")
    v.cota((p.L, de.CORDON_INF), (p.L, t1), offset_mm=4, lado=-1, h=1.1, texto=f"{t1 - de.CORDON_INF:.2f}")
    for z_, txt in ((t1, f"+{t1:.2f}"), (de.CORDON_INF, "+3.10"), (0.0, "±0.00")):
        _nivel(v, x_max + 0.25, z_, txt, h=1.1)
    if p.voladizo or detalle:
        _nivel(v, x_min - 0.35, t0, f"+{t0:.2f}", h=1.1)
    return v, p, a


def lamina_E02(pdf, png_dir):
    h = Hoja("E-02", "PÓRTICOS Y TIJERALES", "ESTRUCTURAS", "INDICADA", 6, la.TOTAL,
             subtitulo="ELEVACIONES DE LOS TIJERALES TJ-1 A TJ-5")
    secs = ee.SECS
    # pórtico típico P-7 (TJ-1)
    v, p, a = _elev_portico(h, "P-7", 30.0, 184.0, 60, detalle=True)
    rot = dict(h=1.2, z=8)
    m = a["m"]
    T, B = a["info"]["T"], a["info"]["B"]
    xm = m.nodos[T[len(T) // 2]][0]
    v.texto((xm, m.nodos[T[len(T) // 2]][1] + 0.5), f"CORDÓN SUPERIOR CS: tubo {_sec_corta(ee.ELECCION['CS'])}",
            color=AZUL, weight="bold", **rot)
    v.texto((xm, de.CORDON_INF - 0.42), f"CORDÓN INFERIOR CI: tubo {_sec_corta(ee.ELECCION['CI'])}", color=AZUL,
            weight="bold", **rot)
    v.texto((2.8, 2.55), f"MONTANTES M y DIAGONALES D: tubo {_sec_corta(ee.ELECCION['M'])} / "
                         f"{_sec_corta(ee.ELECCION['D'])}", ha="left", **rot)
    v.texto((0.3, 1.8), f"COLUMNA {ee.COL_TIPO['B2']}\n{secs['B2'].txt.replace('Tubo cuadrado ', '')}", ha="left",
            linespacing=1.0, **rot)
    v.texto((p.L - 0.3, 2.6), f"COLUMNA {ee.COL_TIPO['IB2']}\n{secs['IB2'].txt.replace('Tubo cuadrado ', '')}",
            ha="right", linespacing=1.0, color=ROJO, **rot)
    v.texto((p.L / 2, 1.2), "RIOSTRA DEL CORDÓN INFERIOR (L 1½\"×1½\"×1/8\") CADA 3 PANELES, HACIA LA CORREA",
            h=1.05, color=GRIS, z=8)
    for k in range(ee.RIOSTRA_CI, len(B) - 1, ee.RIOSTRA_CI):
        x_, y_ = m.nodos[B[k]]
        v.circulo((x_, y_), 0.9, fc="white", ec=GRIS, lw="fino", z=8)
    h.titulo_vista(26.0, 175.0, "PÓRTICO TÍPICO P-7 - TIJERAL TJ-1 (P-1, P-3, P-7, P-8, P-9)", "ESC. 1/60", ancho=150)
    # TJ-2 (voladizo sobre la leña) y TJ-3 (apoyo en VT-1)
    v2, p2, _ = _elev_portico(h, "P-2", 40.0, 106.0, 100)
    v2.texto((-p2.voladizo / 2, 2.0), "ALMACÉN DE LEÑA\n(EXISTENTE, techo ≤ 3.00)", h=1.0, z=8, linespacing=1.0)
    v2.poly(box(-p2.voladizo + 0.1, 0.0, -0.3, 2.9), fc=la.F_EXIST, ec="k", lw="fino", z=3, hatch="xx",
            hatch_color="#b9b2a6")
    h.titulo_vista(24.0, 96.0, "PÓRTICO P-2 - TIJERAL TJ-2 (voladizo)", "ESC. 1/100", ancho=110)
    v3, p3, _ = _elev_portico(h, "P-4", 182.0, 106.0, 100)
    h.titulo_vista(176.0, 96.0, "PÓRTICO P-4 - TIJERAL TJ-3 (apoyo en VT-1)", "ESC. 1/100", ancho=110)
    v4, p4, _ = _elev_portico(h, "P-5", 40.0, 34.0, 100)
    h.titulo_vista(24.0, 24.0, "PÓRTICOS P-5 y P-10 - TIJERAL TJ-4 (apoyo en VT-1)", "ESC. 1/100", ancho=110)
    v5, p5, _ = _elev_portico(h, "P-6", 182.0, 34.0, 100)
    h.titulo_vista(176.0, 24.0, "PÓRTICOS P-6 y P-11 - TIJERAL TJ-5", "ESC. 1/100", ancho=90)
    # ---- franja derecha
    x = h.x_franja + 2.5
    filas = []
    for pp in de.PORTICOS:
        r = ee.RESULTADOS[pp.nombre]
        usos = []
        for e, env in zip(r["m"].elems, r["env"]):
            vv = ee.verificar_elem(r["m"], e, env, r["info"])
            usos.append(vv["ratio"])
        cols = f"{ee.COL_TIPO[pp.col0]}" + (f"/{ee.COL_TIPO[pp.col1]}" if pp.col1 in ee.COL_TIPO else "/VT-1")
        filas.append([pp.nombre, pp.tipo, f"{pp.L:.2f}", f"{ee.B_TRIB[pp.nombre]:.2f}", cols,
                      f"{max(usos) * 100:.0f} %", f"{r['flecha_tramo']:.0f}"])
    yb = h.tabla(x, 281, ["PÓRT.", "TIJERAL", "LUZ m", "TRIB. m", "COLUMNAS", "USO", "δ mm"], filas,
                 [10, 12, 11, 11, 20, 10, 12], h_fila=3.5, h_txt=1.1, alinear=["l", "l", "r", "r", "l", "r", "r"])
    filas = [[g_, ee.SECS[g_].txt.replace("Tubo cuadrado ", ""), f"{ee.USO[g_] * 100:.0f} %"]
             for g_ in ("CS", "CI", "M", "D")]
    nombres = {"CS": "Cordón superior", "CI": "Cordón inferior", "M": "Montantes", "D": "Diagonales"}
    filas = [[nombres[f[0]], f[1], f[2]] for f in filas]
    yb = h.tabla(x, yb - 5, ["ELEMENTO DEL TIJERAL", "TUBO ASTM A500", "USO"], filas, [30, 44, 12], h_fila=3.6,
                 h_txt=1.15, alinear=["l", "l", "r"])
    notas = [
        f"1. Uso = máxima relación demanda/capacidad (E.090, LRFD) con las combinaciones 1.4D; 1.2D+1.6Lr+0.8W; 1.2D+1.3W+0.5Lr; 1.2D±1.0E; 0.9D+1.3W (succión) y 0.9D±1.0E. Límite de diseño {ee.LIMITE * 100:.0f} %.",
        "2. δ = flecha en servicio (D + Lr) a centro de luz; todas menores que L/900.",
        "3. Tijerales soldados en taller en 2 tramos (≤ 7 m, transportables) con empalme empernado en obra: 2 planchas 3/8\" por cordón y 4 pernos A325 Ø 5/8\".",
        "4. Las correas apoyan en los nudos del cordón superior (paneles de ≈1.09 m). Primer panel junto a la columna con diagonal tipo cartela.",
        "5. El voladizo de P-2 pasa sobre el almacén de leña: su techo debe quedar por debajo de +3.00 m.",
        "6. Ángulo entre diagonal y cordón ≥ 30° en todos los nudos (soldadura de filete en todo el contorno).",
    ]
    h.notas(yb - 5, "NOTAS", notas, h=1.25, ancho_chars=70)
    h.guardar(pdf, os.path.join(png_dir, "E-02.png") if png_dir else None)


# ==========================================================================
# E-03  Vigas VT-1 / VB-1, amarres y arriostres
# ==========================================================================
def _elev_viga(h: Hoja, viga, x0, y0, escala, titulo, pendiente=0.0, cargas=None):
    r = ee.VT1 if viga == "VT-1" else ee.VB1
    m = r["m"]
    v = h.vista(x0, y0, escala, (-0.6, -0.5))
    for e in m.elems:
        (xi, yi), (xj, yj) = m.nodos[e.i], m.nodos[e.j]
        yi += pendiente * xi
        yj += pendiente * xj
        v.linea([(xi, yi), (xj, yj)], lw="grueso" if e.grupo in ("CS", "CI") else "fino", z=5)
    L = r["L"]
    for x_ in (0.0, L):
        v.poly(box(x_ - 0.10, -0.5, x_ + 0.10, r["h"] + pendiente * x_ + 0.15), fc="#d9d9d9", ec="k", lw="fino",
               z=4)
    v.cota((0.0, -0.3), (L, -0.3), offset_mm=3, lado=-1, h=1.2, texto=f"L = {L:.2f} m ({r['n']} paneles)")
    v.cota((L, 0.0), (L, r["h"] + pendiente * L), offset_mm=4, lado=-1, h=1.1, texto=f"{r['h']:.2f}")
    for x_, R in (cargas or []):
        y_ = r["h"] + pendiente * x_
        v.flecha_simple((x_, y_ + 1.1), (x_, y_ + 0.08), color=AZUL_T, lw="medio", cab=1.4, z=7)
        v.texto((x_, y_ + 1.35), R, h=1.0, color=AZUL_T, z=8)
    v.texto((L / 2, r["h"] + pendiente * L / 2 + 0.25),
            f"cordones {_sec_corta(r['cordon'])} - montantes y diagonales {_sec_corta(r['alma'])}", h=1.15, z=8,
            weight="bold", color=MORADO)
    h.titulo_vista(x0 - 4, y0 - 9, titulo, f"ESC. 1/{escala}", ancho=150)
    return v


def _elev_linea(h: Hoja, cols, x0, y0, escala, titulo, nave):
    """Elevación de una línea de columnas con viga de amarre y arriostres en X."""
    pts = [de.col(n) for n in cols]
    xs = [0.0]
    for a, b in zip(pts, pts[1:]):
        xs.append(xs[-1] + float(np.linalg.norm(b - a)))
    alto = {n: (de.altura_techo(de.D_COL_ISLA) if n.startswith("I") else de.TECHO_BAJO) for n in cols}
    v = h.vista(x0, y0, escala, (-1.0, -0.6))
    v.poly(box(-1.0, -0.6, xs[-1] + 1.0, 0.0), fc="#efe8da", ec="none", z=1, hatch="..", hatch_color="#c8b99a")
    v.linea([(-1.0, 0.0), (xs[-1] + 1.0, 0.0)], lw="medio", z=4)
    for n, x_ in zip(cols, xs):
        s_ = ee.SECS[n]
        w = max(s_.b / 1000, 0.12)
        v.poly(box(x_ - w / 2, ee.ALT_DADO, x_ + w / 2, alto[n]), fc="#d9d9d9", ec="k", lw="fino", z=4)
        d = ee.ZAP_TIPOS[ee.TIPO_ZAPATA[n]]["dado"]
        v.poly(box(x_ - d / 2, -0.6, x_ + d / 2, ee.ALT_DADO), fc=F_CONC, ec="k", lw="fino", z=4, hatch="..",
               hatch_color="#8c8c8c")
        v.texto((x_, alto[n] + 0.55), n, h=1.2, weight="bold", z=8, color=ROJO if n.startswith("I") else "k")
    for (a, b), (xa, xb) in zip(zip(cols, cols[1:]), zip(xs, xs[1:])):
        ya, yb = alto[a], alto[b]
        v.linea([(xa, ya - 0.05), (xb, yb - 0.05)], lw="grueso", z=5)
        if (a, b) in de.ARRIOSTRES_V or (b, a) in de.ARRIOSTRES_V:
            y0_ = ee.ALT_DADO + 0.25
            v.linea([(xa, y0_), (xb, yb - 0.25)], lw="medio", color=MORADO, z=5)
            v.linea([(xa, ya - 0.25), (xb, y0_)], lw="medio", color=MORADO, z=5)
            xm = (xa + xb) / 2
            v.circulo((xm, (y0_ + ya - 0.25) / 2), 1.0, fc="white", ec=MORADO, lw="fino", z=6)
            v.texto((xm, ya + 0.2), "AV", h=1.0, color=MORADO, weight="bold", z=8)
        v.cota((xa, -0.35), (xb, -0.35), offset_mm=3, lado=-1, h=1.1)
    h.titulo_vista(x0 - 4, y0 - 10, titulo, f"ESC. 1/{escala}", ancho=150)
    return v


def lamina_E03(pdf, png_dir):
    h = Hoja("E-03", "VIGAS, AMARRES Y ARRIOSTRES", "ESTRUCTURAS", "INDICADA", 7, la.TOTAL,
             subtitulo="VIGAS DE CELOSÍA VT-1 Y VB-1 - ELEVACIONES DE LÍNEAS DE COLUMNAS")
    cargas = [(k, f"{nom}\n{R:.0f} kN") for nom, k, R in ee.reacciones_vt1()]
    _elev_viga(h, "VT-1", 40.0, 226.0, 60, "VIGA VT-1 (IE → G1): RECIBE LOS TIJERALES DE P-4, P-5 Y P-10",
               cargas=cargas)
    _elev_viga(h, "VB-1", 40.0, 178.0, 60, "VIGA VB-1 (A1 → IB2): DINTEL SOBRE EL PORTÓN V-2, CORDONES PARALELOS AL TECHO",
               pendiente=0.10 * 0.6)
    _elev_linea(h, ["B1", "B2", "B3", "B4", "B5", "B6"], 30.0, 112.0, 100,
                "ELEVACIÓN DE LA LÍNEA B (MURO B-C) - VIGA DE AMARRE VA-1 Y ARRIOSTRES AV", "R2")
    _elev_linea(h, ["IA1", "IA2", "IA3", "IE", "IB4", "IB3", "IB2"], 30.0, 32.0, 100,
                "ELEVACIÓN DEL BORDE DE LA ISLA (IA1 → IE → IB2), DESARROLLADA", "isla")
    # ---- franja derecha
    x = h.x_franja + 2.5
    filas = [["VT-1", f"celosía h ≥ {ee.H_VT1:.2f} m", _sec_corta(ee.VT1["cordon"]), _sec_corta(ee.VT1["alma"]),
              f"{ee.VT1['ratio'] * 100:.0f} %"],
             ["VB-1", f"celosía h = {ee.H_VB1:.2f} m", _sec_corta(ee.VB1["cordon"]), _sec_corta(ee.VB1["alma"]),
              f"{ee.VB1['ratio'] * 100:.0f} %"],
             ["VA-1", "viga de amarre", _sec_corta(ee.AMARRE.nombre), "-", "-"],
             ["Correas", f"@ {ee.CORREA['sep']:.2f} m", _sec_corta(ee.DISENO_CORREA), "-",
              f"{ee.CORREA['ratio'] * 100:.0f} %"],
             ["AV / AT", "arriostres en X", "varilla Ø 5/8\"", "templador", f"{ee.ARRIOSTRE['ratio'] * 100:.0f} %"]]
    yb = h.tabla(x, 281, ["ELEMENTO", "TIPO", "CORDÓN / TUBO", "ALMA", "USO"], filas, [14, 26, 18, 16, 12],
                 h_fila=3.7, h_txt=1.1, alinear=["l", "l", "l", "l", "r"])
    notas = [
        f"1. VT-1 marca el escalón entre las naves R1 y R2: cordón inferior a +3.10 (gálibo libre) y cordón superior siguiendo la nave R1; los tijerales de P-4, P-5 y P-10 se unen a sus montantes con cartelas 3/8\" y 4 pernos A325 Ø 5/8\".",
        "2. VB-1 salva el portón V-2 (salida vehicular y peatonal); recibe los extremos de las correas de la nave R2 que vuelan hacia el jirón.",
        f"3. Viga de amarre VA-1 (tubo {_sec_corta(ee.AMARRE.nombre)}) en la cabeza de todas las columnas: arriostra fuera del plano y lleva la fuerza sísmica longitudinal a los paños arriostrados.",
        f"4. Arriostres AV y AT: varilla lisa Ø 5/8\" roscada (A36) con templador, tensados a mano después del montaje. Fuerza sísmica longitudinal de la nave R2: {ee.ARRIOSTRE['V']:.0f} kN (E.030).",
        "5. Las columnas del borde de la isla quedan con tapa empernada para empalmar en la 2.ª etapa la prolongación al techo del restaurante.",
    ]
    h.notas(yb - 6, "NOTAS", notas, h=1.25, ancho_chars=70)
    h.guardar(pdf, os.path.join(png_dir, "E-03.png") if png_dir else None)


# ==========================================================================
# E-04  Detalles, especificaciones técnicas y cuadro de perfiles
# ==========================================================================
def _det_placa(h: Hoja, x0, y0, g, titulo, col):
    """Detalle de placa base en elevación (esc. 1/20)."""
    pl_ = ee.PLACAS[g]
    sec = ee.SECS[col]
    N, t = pl_["N"] / 1000, pl_["t"] / 1000
    b = sec.b / 1000
    d = ee.ZAP_TIPOS["Z-2" if g == "COL_I" else "Z-1"]["dado"]
    v = h.vista(x0, y0, 20, (-0.32, -0.55))
    # elevación
    v.poly(box(-d / 2, -0.55, d / 2, 0.0), fc=F_CONC, ec="k", lw="fino", z=2, hatch="..", hatch_color="#8c8c8c")
    v.poly(box(-N / 2, 0.025, N / 2, 0.025 + t), fc="#9e9e9e", ec="k", lw="fino", z=4)
    v.poly(box(-N / 2 + 0.01, 0.0, N / 2 - 0.01, 0.025), fc="#e0e0e0", ec="k", lw="fino", z=3)       # grout
    v.poly(box(-b / 2, 0.025 + t, b / 2, 0.55), fc="#d9d9d9", ec="k", lw="fino", z=4)
    for s_ in (-1, 1):
        v.poly(Polygon([(s_ * b / 2, 0.025 + t), (s_ * N / 2, 0.025 + t), (s_ * b / 2, 0.025 + t + 0.15)]),
               fc="#bdbdbd", ec="k", lw="fino", z=4.5)
        xa = s_ * (N / 2 - 0.045)
        v.linea([(xa, 0.025 + t + 0.04), (xa, -pl_["L_anc"] if pl_["L_anc"] < 0.55 else -0.5)], lw="medio", z=5)
        v.poly(box(xa - 0.018, 0.025 + t, xa + 0.018, 0.025 + t + 0.02), fc="k", ec="k", lw="fino", z=5)
    v.texto((0.0, 0.62), f"{sec.txt.replace('Tubo cuadrado ', 'Tubo ')}", h=1.1, z=8)
    v.texto((N / 2 + 0.02, 0.04), f"PL {int(pl_['N'])}×{int(pl_['B'])}×{pl_['t']:.1f} A36\ngrout 25 mm", h=1.0,
            ha="left", z=8, linespacing=1.0)
    v.texto((N / 2 + 0.02, 0.22), "cartelas PL 3/8\"", h=1.0, ha="left", z=8)
    perno = '5/8"' if pl_["perno"] < 17 else '3/4"'
    v.texto((N / 2 + 0.02, -0.25), f"4 pernos Ø {perno}\nF1554 Gr.36\nL = {pl_['L_anc']:.2f} m\ncon tuerca\ny plancha", h=1.0,
            ha="left", z=8, linespacing=1.0)
    v.texto((0.0, -0.45), f"DADO {d:.2f}×{d:.2f}", h=1.0, z=8)
    h.titulo_vista(x0 - 2, y0 - 9, titulo, "ESC. 1/20", ancho=62)


def _det_nudo(h: Hoja, x0, y0):
    """Unión tijeral - columna del muro (rodilla rígida), esc. 1/20."""
    v = h.vista(x0, y0, 30, (-0.6, 2.6))
    b = ee.SECS["B2"].b / 1000
    cs = ee.SECS["CS"].b / 1000
    top0 = de.TECHO_BAJO
    v.poly(box(-b / 2, 2.6, b / 2, top0 + cs / 2), fc="#d9d9d9", ec="k", lw="fino", z=3)
    k = de.PENDIENTE
    for y_, L_ in ((de.CORDON_INF, 1.4), (top0, 1.4)):
        y1 = y_ + (k * L_ if y_ == top0 else 0)
        v.poly(Polygon([(b / 2, y_ - cs / 2), (L_, y1 - cs / 2), (L_, y1 + cs / 2), (b / 2, y_ + cs / 2)]),
               fc="#cfd8dc", ec="k", lw="fino", z=4)
    p1 = 1.09
    v.linea([(b / 2, de.CORDON_INF), (p1, top0 + k * p1)], lw="grueso", z=4.5)
    v.linea([(p1, de.CORDON_INF), (p1, top0 + k * p1)], lw="grueso", z=4.5)
    for y_ in (de.CORDON_INF, top0):
        v.poly(Polygon([(b / 2, y_ - 0.12), (b / 2 + 0.22, y_), (b / 2, y_ + 0.12)]), fc="#9e9e9e", ec="k",
               lw="fino", z=4.6)
    v.poly(box(-0.06, top0 + cs / 2, 0.06, top0 + cs / 2 + 0.008), fc="k", ec="k", z=5)
    v.poly(box(-0.35, top0 + cs / 2 + 0.01, 0.30, top0 + cs / 2 + 0.11), fc="none", ec=AZUL, lw="fino", z=5)
    v.texto((0.0, top0 + 0.32), "correa 100×50×3.0 sobre clip L 2\"×2\"×3/16\"", h=1.0, z=8, color=AZUL)
    v.texto((b / 2 + 0.25, de.CORDON_INF - 0.18), "cartelas PL 3/8\"\nfilete 4 mm E7018 todo el contorno", h=1.0,
            ha="left", z=8, linespacing=1.0)
    v.texto((-0.55, 3.2), f"columna\n{ee.COL_TIPO['B2']}", h=1.0, z=8, linespacing=1.0)
    v.texto((0.75, top0 + k * 0.75 + 0.14), "CS", h=1.0, z=8, weight="bold")
    v.texto((0.75, de.CORDON_INF - 0.14), "CI", h=1.0, z=8, weight="bold")
    v.poly(box(-0.55, top0 - 0.2, -0.12, top0), fc="#90caf9", ec=AZUL_T, lw="fino", z=5)
    v.texto((-0.34, top0 - 0.32), "canaleta", h=0.95, z=8, color=AZUL_T)
    h.titulo_vista(x0 - 2, y0 - 9, "D-3 NUDO TIJERAL - COLUMNA DEL MURO", "ESC. 1/30", ancho=62)


def _det_empalme(h: Hoja, x0, y0):
    """Columna de la isla: apoyo del tijeral y tapa para el empalme de la 2.ª etapa (esc. 1/20)."""
    v = h.vista(x0, y0, 40, (-1.25, 3.0))
    b = ee.SECS["IB2"].b / 1000
    top1 = de.altura_techo(de.D_COL_ISLA)
    v.poly(box(-b / 2, 3.0, b / 2, top1 + 0.04), fc="#d9d9d9", ec="k", lw="fino", z=3)
    v.poly(box(-0.15, top1 + 0.04, 0.15, top1 + 0.06), fc="k", ec="k", z=4)
    v.poly(box(-0.10, top1 + 0.06, 0.10, top1 + 0.55), fc="none", ec=ROJO, lw="fino", ls=(0, (3, 2)), z=4)
    v.texto((0.0, top1 + 0.68), "prolongación 2.ª etapa", h=1.0, color=ROJO, z=8)
    cs = ee.SECS["CS"].b / 1000
    k = de.PENDIENTE
    for y_ in (de.CORDON_INF, top1):
        v.poly(Polygon([(-1.2, y_ - k * 1.2 * (y_ == top1) - cs / 2), (-b / 2, y_ - cs / 2), (-b / 2, y_ + cs / 2),
                        (-1.2, y_ - k * 1.2 * (y_ == top1) + cs / 2)]), fc="#cfd8dc", ec="k", lw="fino", z=4)
    v.texto((0.2, top1 + 0.12), "tapa PL 1/2\" con 4 agujeros Ø 13/16\"", h=1.0, ha="left", z=8)
    v.texto((b / 2 + 0.05, de.CORDON_INF), "cartelas PL 3/8\" soldadas\na la cara de la columna", h=1.0, ha="left",
            z=8, linespacing=1.0)
    v.texto((0.15, 3.4), f"columna {ee.COL_TIPO['IB2']}\n{_sec_corta('TC200x6.0')}", h=1.0, z=8, color=ROJO,
            ha="left", linespacing=1.0)
    h.titulo_vista(x0 - 2, y0 - 9, "D-4 APOYO Y EMPALME EN CI-1", "ESC. 1/40", ancho=62)


def _det_zapata(h: Hoja, x0, y0):
    """Corte de la zapata excéntrica Z-1 junto al muro colindante (esc. 1/25)."""
    z = ee.ZAP_TIPOS["Z-1"]
    v = h.vista(x0, y0, 40, (-0.3, -1.45))
    v.poly(box(-0.3, -1.45, 1.8, 0.0), fc="#efe8da", ec="none", z=1, hatch="..", hatch_color="#c8b99a")
    v.poly(box(0.0, 0.0, de.MURO, 1.0), fc="#bdbdbd", ec="k", lw="fino", z=3)
    v.poly(box(-0.05, -z["Df"] - 0.10, z["L"] + 0.05, -z["Df"]), fc="#eeeeee", ec="k", lw="fino", z=2)
    v.poly(box(0.0, -z["Df"], z["L"], -z["Df"] + z["h"]), fc=F_CONC, ec="k", lw="fino", z=3)
    c = de.D_COL_MURO
    d = z["dado"]
    v.poly(box(c - d / 2, -z["Df"] + z["h"], c + d / 2, ee.ALT_DADO), fc=F_CONC, ec="k", lw="fino", z=3)
    v.poly(box(c - 0.05, ee.ALT_DADO + 0.04, c + 0.05, 1.0), fc="#d9d9d9", ec="k", lw="fino", z=4)
    v.linea([(0.075, -z["Df"] + 0.075), (z["L"] - 0.075, -z["Df"] + 0.075)], lw="medio", color=ROJO, z=5)
    for xx in np.arange(0.1, z["L"], 0.2):
        v.circulo((xx, -z["Df"] + 0.095), 0.35, fc=ROJO, ec=ROJO, lw="fino", z=5)
    for s_ in (-1, 1):
        v.linea([(c + s_ * (d / 2 - 0.05), -z["Df"] + 0.08), (c + s_ * (d / 2 - 0.05), ee.ALT_DADO - 0.05)],
                lw="medio", color=ROJO, z=5)
    v.linea([(-0.3, 0.0), (1.8, 0.0)], lw="grueso", z=5)
    v.cota((0.0, -z["Df"] - 0.2), (z["L"], -z["Df"] - 0.2), offset_mm=2, lado=-1, h=1.0)
    v.cota((1.65, -z["Df"]), (1.65, 0.0), offset_mm=0, h=1.0, ext=False, texto=f"Df {z['Df']:.2f}")
    v.cota((0.0, 0.0), (c, 0.0), offset_mm=10, lado=1, h=0.95, texto=f"{c:.2f}")
    v.texto((0.95, -z["Df"] + z["h"] + 0.12), f"Z-1 {z['B']:.2f}×{z['L']:.2f}×{z['h']:.2f}", h=1.05, z=8, weight="bold")
    v.texto((0.95, -0.35), "piso de concreto\ne = 0.10 m", h=0.95, z=8, linespacing=1.0)
    v.texto((-0.15, 0.55), "muro", h=0.95, z=8, ang=90)
    h.titulo_vista(x0 - 2, y0 - 9, "D-5 ZAPATA EXCÉNTRICA Z-1", "ESC. 1/40", ancho=62)


def _det_arriostre(h: Hoja, x0, y0):
    """Arriostre en X con templador y cartela (esquemático, esc. 1/20)."""
    v = h.vista(x0, y0, 40, (-0.3, -0.2))
    b = 0.10
    v.poly(box(-b / 2, -0.2, b / 2, 1.6), fc="#d9d9d9", ec="k", lw="fino", z=3)
    v.poly(Polygon([(b / 2, 0.0), (0.42, 0.0), (b / 2, 0.30)]), fc="#9e9e9e", ec="k", lw="fino", z=4)
    v.linea([(0.20, 0.10), (1.9, 1.15)], lw="grueso", color=MORADO, z=5)
    v.poly(Polygon([(0.95, 0.56), (1.25, 0.75), (1.22, 0.80), (0.92, 0.61)]), fc="white", ec=MORADO, lw="medio", z=6)
    v.texto((1.2, 0.48), "templador Ø 5/8\"", h=1.0, color=MORADO, ha="left", z=8)
    v.texto((0.55, 0.05), "cartela PL 3/8\" con\nagujero Ø 11/16\"", h=1.0, ha="left", z=8, linespacing=1.0)
    v.texto((1.55, 1.2), "varilla lisa Ø 5/8\" A36\nroscada, tuerca y contratuerca", h=1.0, ha="left", z=8, linespacing=1.0,
            color=MORADO)
    h.titulo_vista(x0 - 2, y0 - 9, "D-6 ARRIOSTRE EN X (AV / AT)", "ESC. 1/40", ancho=62)


def lamina_E04(pdf, png_dir):
    h = Hoja("E-04", "DETALLES Y ESPECIFICACIONES", "ESTRUCTURAS", "INDICADA", 8, la.TOTAL,
             subtitulo="UNIONES, MATERIALES (PERÚ) Y CUADRO DE PERFILES")
    _det_placa(h, 30.0, 214.0, "COL_M", "D-1 PLACA BASE CM-1 (CM-2 igual)", "B2")
    _det_placa(h, 118.0, 214.0, "COL_I", "D-2 PLACA BASE CI-1", "IB2")
    _det_nudo(h, 212.0, 214.0)
    _det_zapata(h, 30.0, 128.0)
    _det_empalme(h, 118.0, 128.0)
    _det_arriostre(h, 212.0, 128.0)
    # cuadro de perfiles para cotizar
    filas = []
    for f in ee.LISTA:
        if f[0] == "Tubos":
            filas.append([f[1].replace("Tubo ", "").replace(" - importado (Lima)", " (imp.)"), f"{f[3]}",
                          f"{f[4]:,.0f}"])
    yb = h.tabla(18.0, 102.0, ["TUBO ASTM A500 (barras de 6.00 m)", "BARRAS", "kg"], filas, [70, 14, 16],
                 h_fila=3.6, h_txt=1.1, alinear=["l", "r", "r"])
    otros = [(f[1], f"{f[3]:,.0f} {f[2]}") for f in ee.LISTA if f[0] in ("Planchas", "Perfiles", "Pernos")]
    yb2 = h.tabla(128.0, 102.0, ["PLANCHAS, PERFILES Y PERNOS", "CANTIDAD"], [[a[:70], b] for a, b in otros],
                  [100, 24], h_fila=3.6, h_txt=1.05, alinear=["l", "r"])
    yb = min(yb, yb2)
    h.texto(18.0, yb - 4.0, f"ACERO ESTRUCTURAL TOTAL ≈ {ee.ACERO_KG:,.0f} kg "
                             f"({ee.ACERO_KG / (de.TECHO_R1.area + de.TECHO_R2.area):.1f} kg/m² de techo)", h=1.35,
            weight="bold")
    # ---- franja derecha: especificaciones técnicas
    x = h.x_franja + 2.5
    espec = [
        ("NORMAS", "RNE: E.020 Cargas, E.030 Diseño sismorresistente, E.050 Suelos, E.060 Concreto armado, "
                   "E.090 Estructuras metálicas (LRFD). Soldadura AWS D1.1 / D1.3."),
        ("TUBOS", "ASTM A500 Gr. A como mínimo (no usar tubo de mueblería ASTM A513). Fy de diseño 2,530 kg/cm² "
                  "(250 MPa). Barras de 6.00 m; 150×150 y 200×200 se compran en Lima."),
        ("PLANCHAS Y PERNOS", "Planchas ASTM A36. Pernos de anclaje ASTM F1554 Gr. 36 con tuerca, arandela y plancha "
                              "de anclaje. Uniones de obra con pernos ASTM A325 Ø 5/8\" ajustados."),
        ("SOLDADURA", "Electrodo E7018 (estructural) y E6011 (raíz); en tubos de 2.0-2.5 mm, E6013 Ø 3/32\" o MIG "
                      "ER70S-6. Filete mínimo igual al espesor del tubo más delgado, en todo el contorno."),
        ("PINTURA", "Limpieza mecánica SSPC-SP3, 2 capas de base epóxica (3 mils c/u) y 1 de esmalte poliuretano "
                    "(2 mils). Retoque de soldaduras de obra. Tubos sellados en los extremos."),
        ("COBERTURA", "Calamina TR-4 aluzinc prepintada 0.40 mm (1 de cada 8 traslúcida), fijada a cada correa con "
                      "autoperforantes 1/4\"-14 × 2½\" con arandela de neopreno (5-6 por m²)."),
        ("CONCRETO", "Zapatas, dados y VC-1 f'c = 210 kg/cm²; solado f'c = 100 kg/cm². Acero ASTM A615 Gr. 60. "
                     "Recubrimiento 7.5 cm en zapatas y 4 cm en dados. Grout sin contracción bajo las placas."),
        ("CARGAS Y SISMO", f"Lr = 30 kgf/m²; viento 75 km/h (E.020); sismo Z = {ee.SISMO['Z']:.2f}, U = 1.0, "
                           f"S = {ee.SISMO['S']:.2f}, C = 2.5, R = {ee.SISMO['R']:.0f}. La E.030-2018 pone a Mendoza en "
                           "zona 2 (Z = 0.25): se usa zona 3 del lado seguro; confirmar con la E.030 vigente."),
        ("SUELO", f"q adm supuesta {ee.Q_ADM / 100:.1f} kg/cm² a 1.20-1.50 m: confirmar con EMS antes de construir."),
        ("MONTAJE", "Plomada de columnas ±3 mm; nivelar con tuercas y grout. Montar pórtico, amarres y arriostres "
                    "antes de la cobertura. Firmar el proyecto por ingeniero civil colegiado (CIP)."),
    ]
    y = 282.0
    h.texto(x, y, "ESPECIFICACIONES TÉCNICAS", h=2.0, weight="bold", va="top")
    y -= 5.0
    for tit, txt in espec:
        h.texto(x, y, tit, h=1.25, weight="bold", va="top")
        y -= 2.6
        for linea in textwrap.wrap(txt, 74):
            h.texto(x + 1.5, y, linea, h=1.15, va="top")
            y -= 2.35
        y -= 0.9
    h.guardar(pdf, os.path.join(png_dir, "E-04.png") if png_dir else None)


LAMINAS = [("E-01", lamina_E01), ("E-02", lamina_E02), ("E-03", lamina_E03), ("E-04", lamina_E04)]
