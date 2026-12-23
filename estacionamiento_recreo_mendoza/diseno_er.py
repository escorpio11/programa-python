"""
Estacionamiento techado con restaurante recreo central (2 etapas), lote del Jr. Rodríguez de Mendoza.

Etapa 1: playa de estacionamiento 100 % techada para alquilar (combis tipo Toyota Hiace,
camionetas pick-up tipo Toyota Hilux, autos, motos), con circulación en un solo sentido:
ingreso por la calle lateral (V-1) y salida al Jr. Rodríguez de Mendoza (V-2).

Etapa 2: la isla central, que en la etapa 1 tiene plazas bajo un techo alto definitivo, se
convierte en el restaurante recreo de 2 pisos; las filas perimetrales siguen techadas y los
clientes caminan del auto al restaurante sin mojarse.

Se conservan el almacén de leña y el garaje del propietario (estructuras existentes).

Marcos (metros):
- (u, v): origen en B, u a lo largo de B→C (lindero de 40 m), v hacia el lote.
- DC: s a lo largo de D→C desde D, d desde el lindero C-D hacia el interior.
"""
from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "estacionamiento_rodriguez_mendoza"))
import geometria as g  # noqa: E402

LOTE = g.LOTE
A, B, C, D = g.A, g.B, g.C, g.D
DC, BC, DA, BA = g.DC, g.BC, g.DA, g.BA
MURO = 0.15
INTERIOR = LOTE.buffer(-MURO, join_style=2)

# --------------------------------------------------------------------------
# Vehículos de diseño (RNE A.010 y fichas técnicas)
# --------------------------------------------------------------------------
VEHICULOS = {
    "combi": dict(nombre="Combi tipo Toyota Hiace / Nissan Urvan", largo=5.38, ancho=1.88, alto=2.30,
                  alto_parrilla=2.85, radio_giro=5.4),
    "pickup": dict(nombre="Camioneta pick-up tipo Toyota Hilux doble cabina", largo=5.33, ancho=1.86, alto=1.82,
                   alto_parrilla=2.20, radio_giro=6.4),
    "auto": dict(nombre="Auto / SUV mediano", largo=4.70, ancho=1.85, alto=1.75, alto_parrilla=2.0, radio_giro=5.6),
}
ANCHO = {"combi": 3.00, "pickup": 2.70, "accesible": 3.80}
PROF_EXT = 6.00            # filas perimetrales: entran combis de 5.4 m
PROF_INT = 5.70            # filas de la isla: pick-ups y autos
PASILLO = 7.00             # pasillo de un solo sentido, holgado para pick-ups de 6.4 m de radio de giro
GALIBO = 3.00              # altura libre mínima bajo la estructura (combis con parrilla)
CHAFLAN = 1.20             # chaflán de la esquina interior de la isla (giro de 90° en el pasillo)

D_EXT = (MURO, MURO + PROF_EXT)                 # 0.15 - 6.15
D_PAS = (D_EXT[1], D_EXT[1] + PASILLO)          # 6.15 - 13.15
D_INT = (D_PAS[1], D_PAS[1] + PROF_INT)         # 13.15 - 18.85


def a_dc(p):
    p = np.asarray(p, float)
    return float(np.dot(p - DC.p0, DC.t)), float(np.dot(p - DC.p0, DC.n))


def SD(s, d):
    return DC.punto(s, d)


def banda(borde, d0, d1, extra=60.0):
    return borde.rect(-extra, borde.largo + extra, d0, d1).intersection(LOTE)


# --------------------------------------------------------------------------
# Estructuras existentes (croquis del propietario)
# --------------------------------------------------------------------------
LENA = DC.rect(2.6, 9.2, MURO, 3.6)
GARAJE = box(29.45, MURO, 41.0, 5.50).intersection(INTERIOR)

# --------------------------------------------------------------------------
# Isla central y pasillos
# --------------------------------------------------------------------------
_bandas = unary_union([banda(DC, -1, D_PAS[1]), banda(BC, -1, D_PAS[1])])
_isla0 = INTERIOR.difference(_bandas)
ESQ_ISLA = np.array([24.2, 13.15])
for _p in _isla0.exterior.coords:                # esquina interior exacta (cruce de los bordes de pasillo)
    if abs(_p[1] - D_PAS[1]) < 0.05 and _p[0] > 20:
        ESQ_ISLA = np.array(_p)
_chaflan = Polygon([ESQ_ISLA, ESQ_ISLA + np.array([-CHAFLAN, 0.0]),
                    ESQ_ISLA - CHAFLAN * np.array(DC.t)]).buffer(0)
ISLA = _isla0.difference(_chaflan.buffer(0.001))
# pasillo A (paralelo a C-D) por encima de la fila B y pasillo B (paralelo a B-C) a la izquierda de la fila A
_pas_A = banda(DC, *D_PAS).intersection(banda(BC, D_EXT[1], 80))
_pas_B = banda(BC, *D_PAS).intersection(banda(DC, D_EXT[1], 80))
PASILLOS = unary_union([_pas_A, _pas_B]).intersection(INTERIOR).difference(ISLA).difference(
    unary_union([LENA, GARAJE]).buffer(0.05))

# --------------------------------------------------------------------------
# Plazas
# --------------------------------------------------------------------------
@dataclass
class Plaza:
    codigo: str
    fila: str
    tipo: str            # combi | pickup | accesible
    poly: Polygon
    borde: object
    s0: float
    s1: float
    d0: float
    d1: float
    etapas: tuple = (1, 2)

    @property
    def frente(self):
        """Punto medio del lado que da al pasillo (en u, v)."""
        return (self.borde.punto((self.s0 + self.s1) / 2, self.d1 if self.d0 < self.d1 else self.d0))


def colocar(fila, borde, d0, d1, s_ini, tipos, obst, etapas=(1, 2), s_max=1e9):
    out = []
    s = s_ini
    for tipo in tipos:
        w = ANCHO[tipo]
        while s + w <= s_max:
            r = borde.rect(s, s + w, d0, d1)
            if INTERIOR.buffer(1e-6).contains(r) and r.intersection(obst).area < 1e-4:
                break
            s += 0.05
        else:
            break
        out.append(Plaza("", fila, tipo, borde.rect(s, s + w, d0, d1), borde, s, s + w, d0, d1, etapas))
        s += w
    return out


_obst = unary_union([LENA.buffer(0.10), GARAJE.buffer(0.10)])
FILA_A = colocar("A", DC, *D_EXT, 9.30, ["accesible", "pickup", "pickup", "pickup"], _obst)
FILA_B = colocar("B", BC, *D_EXT, 3.0, ["combi"] * 4 + ["pickup"] * 5, _obst)
U_FILA_C = 11.05
FILA_C = colocar("C", BC, *D_INT, U_FILA_C, ["pickup"] * 4,
                 unary_union([_obst, banda(DC, -1, D_PAS[1])]), etapas=(1,))
_ocup_C = unary_union([p.poly for p in FILA_C]).buffer(0.05)
FILA_D = colocar("D", DC, *D_INT, 0.40, ["pickup", "pickup"],
                 unary_union([_obst, _ocup_C, banda(BC, -1, D_PAS[1])]), etapas=(1,))


def numerar(filas):
    n = 1
    for fila in filas:
        for p in fila:
            p.codigo = f"{n:02d}"
            n += 1


PLAZAS_1 = FILA_A + FILA_B + FILA_C + FILA_D
numerar([FILA_A, FILA_B, FILA_C, FILA_D])
PLAZAS_2 = FILA_A + FILA_B                       # en la 2.ª etapa la isla pasa al restaurante


def plazas(etapa):
    return PLAZAS_1 if etapa == 1 else PLAZAS_2


# motos, GLP (2.ª etapa) y servicios de la playa
_s_fin_A = FILA_A[-1].s1
MOTOS_FONDO = [DC.rect(_s_fin_A + 0.10, _s_fin_A + 1.05, 0.2, 2.4), DC.rect(_s_fin_A + 1.05, _s_fin_A + 2.0, 0.2, 2.4)]
MOTOS_1 = [DC.rect(0.35, 1.40, 0.2, 2.45), DC.rect(1.40, 2.45, 0.2, 2.45),
           DC.rect(0.35, 1.40, 2.55, 5.05), DC.rect(1.40, 2.45, 2.55, 5.05)] + MOTOS_FONDO
MOTOS_2 = MOTOS_1[2:]
GLP = DC.rect(0.35, 2.45, 0.2, 2.45)                    # caseta de GLP del restaurante (2.ª etapa)

# garita de control y SS.HH. en la punta aguda de la isla, junto a la salida (1.ª etapa)
GARITA = box(8.55, 13.45, 10.35, 15.15).intersection(ISLA.buffer(-0.05))
SSHH = box(9.2, 15.35, 10.85, 17.45).intersection(ISLA.buffer(-0.05))

# --------------------------------------------------------------------------
# Vanos en los frentes
# --------------------------------------------------------------------------
def punto_AB(dist_desde_B):
    return BA.punto(dist_desde_B)


V1_D = (D_PAS[0] + 0.5, D_PAS[1] - 0.5)              # ingreso vehicular en la calle lateral (6.00 m), d desde D
_v_lo, _v_hi = D_PAS[0] + 1.0, D_PAS[1] - 0.15
V2_B = (_v_lo / math.sin(math.radians(g.ANGULOS["B"])), _v_hi / math.sin(math.radians(g.ANGULOS["B"])))
P1_B = (17.6, 19.0)                                   # puerta peatonal al Jr. Rodríguez de Mendoza (1.40 m), desde B
P3_D = (D_EXT[0] + 3.0, D_EXT[0] + 4.2)               # puerta peatonal en la calle lateral (1.20 m), junto a motos


def vanos(etapa=1):
    """(código, p0, p1, tipo, rótulo) en (u, v)."""
    out = [
        ("V-1", DA.punto(V1_D[0]), DA.punto(V1_D[1]), "porton2", "INGRESO VEHICULAR"),
        ("V-2", punto_AB(V2_B[0]), punto_AB(V2_B[1]), "porton2", "SALIDA VEHICULAR"),
        ("P-1", punto_AB(P1_B[0]), punto_AB(P1_B[1]), "puerta", "PEATONAL" if etapa == 1 else "RESTAURANTE"),
        ("P-2", DA.punto(P3_D[0]), DA.punto(P3_D[1]), "puerta", "PEATONAL"),
    ]
    if etapa == 2:
        out.append(("P-3", DA.punto(14.4), DA.punto(16.4), "porton2", "RESTAURANTE"))
    return out


# --------------------------------------------------------------------------
# Techos y estructura
# --------------------------------------------------------------------------
TECHO_BAJO, PENDIENTE = 3.45, 0.10                 # alero de las naves perimetrales y pendiente (10 %)
CORDON_INF = GALIBO + 0.10                         # cordón inferior de tijerales (gálibo 3.00 m + 0.10)
NPT2 = 3.60                                        # 2.º piso del restaurante (etapa 2)
ALERO_ISLA, CUMBRERA_ISLA = 6.90, 8.20             # techo de la isla (definitivo desde la etapa 1)

# Tijerales a una agua sobre vigas de borde (las columnas van en las líneas divisorias de plazas):
#  - nave R1: tijerales perpendiculares a C-D, del muro de fondo al borde de la isla (d = 13.40) y, pasada la
#    esquina de la isla, a la viga de transferencia VT-1 (de la esquina de la isla a la esquina del garaje);
#  - nave R2: tijerales perpendiculares a B-C, del muro colindante al borde de la isla (v = 13.40) y a VT-1.
S_ESQ, _d_esq = a_dc(ESQ_ISLA)
COL_GARAJE = np.array([29.30, 5.80])               # columna junto a la esquina del garaje (no estorba el portón)
S_VT1_FIN, D_VT1_FIN = a_dc(COL_GARAJE)
D_COL_ISLA = D_PAS[1] + 0.25                        # cara de la columna a 0.15 m del pasillo
D_COL_MURO = MURO + 0.25
COL_LADO = 0.20
S_COL_MURO_CD = [0.45, 2.50, FILA_A[0].s0, FILA_A[1].s1, FILA_A[3].s1, min(S_VT1_FIN, _s_fin_A + 2.0)]
S_COL_ISLA_A = [0.27, FILA_D[-1].s1, 10.0, S_ESQ]
_lineas_B = sorted({round(p.s0, 3) for p in FILA_B} | {round(p.s1, 3) for p in FILA_B})
U_COL_MURO_BC = [_lineas_B[0], _lineas_B[2], _lineas_B[4], _lineas_B[6], _lineas_B[8], COL_GARAJE[0]]
_lineas_C = sorted({round(p.s0, 3) for p in FILA_C} | {round(p.s1, 3) for p in FILA_C})
U_COL_ISLA_B = [8.10, _lineas_C[1], _lineas_C[3], float(ESQ_ISLA[0])]


def columnas():
    """Columnas: (nombre, (u, v), tipo): 'muro' (perímetro), 'isla' (borde de la isla, 2 pisos), 'garaje'."""
    cols = []
    for k, s_ in enumerate(S_COL_MURO_CD):
        cols.append((f"C{k + 1}", tuple(SD(s_, D_COL_MURO)), "muro"))
    for k, u in enumerate(U_COL_MURO_BC):
        cols.append((f"B{k + 1}", (u, D_COL_MURO), "muro"))
    for k, s_ in enumerate(S_COL_ISLA_A[:-1]):
        cols.append((f"IA{k + 1}", tuple(SD(s_, D_COL_ISLA)), "isla"))
    for k, u in enumerate(U_COL_ISLA_B[:-1]):
        cols.append((f"IB{k + 1}", (u, D_PAS[1] + 0.25), "isla"))
    esq = ESQ_ISLA + np.array([-0.30, 0.30])
    cols.append(("IE", tuple(esq), "isla"))
    cols.append(("G1", tuple(COL_GARAJE), "garaje"))
    return cols


def columnas_isla_interiores():
    """Columnas interiores de la isla (grilla del restaurante de 2 pisos), en el fondo de las filas C y D."""
    cols = [(u, D_INT[1] + 0.25) for u in U_COL_ISLA_B[1:3]]
    cols += [tuple(SD(s_, D_INT[1] + 0.25)) for s_ in S_COL_ISLA_A[:2]]
    return [c for c in cols if ISLA.buffer(-0.15).contains(Point(c))]


# polígonos de los techos (proyección en planta)
_esq = tuple(ESQ_ISLA)
TECHO_R1 = Polygon([tuple(SD(-0.5, -0.5)), tuple(SD(S_VT1_FIN + 0.3, -0.5)), tuple(COL_GARAJE), _esq,
                    tuple(SD(-0.5, D_PAS[1] + 0.2))]).intersection(LOTE)
TECHO_R2 = Polygon([(-2, -0.5), (COL_GARAJE[0] + 0.1, -0.5), tuple(COL_GARAJE), _esq,
                    (_esq[0] - 30, D_PAS[1] + 0.2)]).intersection(LOTE).difference(TECHO_R1)
TECHO_ISLA = ISLA.buffer(0.60, join_style=2).intersection(LOTE.buffer(-0.05, join_style=2))
CUBIERTO = unary_union([TECHO_R1, TECHO_R2, TECHO_ISLA, GARAJE, LENA])

# --------------------------------------------------------------------------
# Restaurante recreo (2.ª etapa) sobre la isla
# --------------------------------------------------------------------------
RETIRO_FRENTE = 1.00
_retiro = unary_union([LineString([A, B]).buffer(MURO + RETIRO_FRENTE, cap_style=2),
                       LineString([D, A]).buffer(MURO + RETIRO_FRENTE, cap_style=2)])
RESTAURANTE = ISLA.difference(_retiro).buffer(0)
PISO2_REST = ISLA                                   # el 2.º piso llega al límite de propiedad (porche abajo)


def ambientes_restaurante(piso):
    """Zonificación esquemática del restaurante (nombre, polígono, uso) en el marco D-C."""
    base = RESTAURANTE if piso == 1 else PISO2_REST
    s_ini = 1.10 if piso == 1 else 0.30
    zonas = []

    def z(nombre, s0, s1, d0, d1, uso):
        pol = DC.rect(s0, s1, d0, d1).intersection(base)
        if not pol.is_empty and pol.area > 0.3:
            zonas.append((nombre, pol, uso))
        return pol

    if piso == 1:
        z("COCINA\n(HORNO A LEÑA\nY PARRILLA)", s_ini, 7.6, D_PAS[1], 17.6, "cocina")
        z("SS.HH.", 7.6, 11.0, D_PAS[1], 17.6, "sshh")
        z("ESCALERA", s_ini, 5.6, 17.6, 20.2, "circ")
        z("ASC.", 5.6, 7.3, 17.6, 19.4, "circ")
        z("CAJA Y\nBARRA", 7.6, 11.0, 17.6, 19.6, "servicio")
        z("INGRESO\nACCESIBLE", 11.0, 14.2, D_PAS[1], 16.0, "circ")
    else:
        z("BAR", s_ini, 7.6, D_PAS[1], 16.6, "servicio")
        z("SS.HH.", 7.6, 11.0, D_PAS[1], 17.6, "sshh")
        z("ESCALERA", 1.10, 5.6, 17.6, 20.2, "circ")
        z("ASC.", 5.6, 7.3, 17.6, 19.4, "circ")
    ocupado = unary_union([pol for _, pol, _ in zonas])
    resto = base.difference(ocupado)
    partes = sorted(getattr(resto, "geoms", [resto]), key=lambda q: -q.area)
    zonas.append(("SALÓN" if piso == 1 else "SALÓN - TERRAZA", partes[0], "salon"))
    for q in partes[1:]:
        if q.area > 0.5:
            zonas.append(("", q, "salon"))
    return zonas


def verificar():
    prob = []
    todas = PLAZAS_1 + PLAZAS_2
    for p in todas:
        if not INTERIOR.buffer(1e-6).contains(p.poly):
            prob.append(f"plaza {p.codigo}{p.fila} sale del lote")
        if p.poly.intersection(unary_union([LENA, GARAJE])).area > 1e-4:
            prob.append(f"plaza {p.codigo}{p.fila} invade leña o garaje")
    for etapa in (1, 2):
        pl = plazas(etapa)
        for i, a in enumerate(pl):
            for b in pl[i + 1:]:
                if a.poly.intersection(b.poly).area > 1e-4:
                    prob.append(f"plazas {a.codigo} y {b.codigo} se superponen (etapa {etapa})")
            if a.poly.intersection(PASILLOS).area > 1e-3:
                prob.append(f"plaza {a.codigo} invade el pasillo (etapa {etapa})")
    todas_cols = columnas() + [("int", c, "isla") for c in columnas_isla_interiores()]
    for nom, c, tipo in todas_cols:
        q = Point(c).buffer(COL_LADO / 2, cap_style=3)
        if q.intersection(PASILLOS).area > 1e-4:
            prob.append(f"columna {nom} en el pasillo")
        for p in PLAZAS_1:
            dentro = q.intersection(p.poly).area
            if dentro > 0.045:          # la columna puede montar sobre una línea divisoria (≤ 0.10 m por plaza)
                prob.append(f"columna {nom} dentro de la plaza {p.codigo}")
        if not LOTE.contains(Point(c)):
            prob.append(f"columna {nom} fuera del lote")
    sin_techo = unary_union([p.poly for p in PLAZAS_1] + [PASILLOS]).difference(CUBIERTO.buffer(0.02))
    if sin_techo.area > 0.5:
        prob.append(f"{sin_techo.area:.1f} m² de plazas o pasillos sin techo")
    if GARITA.area < 2.5:
        prob.append("garita muy pequeña")
    return prob


def resumen(etapa):
    pl = plazas(etapa)
    cuenta = {t: sum(1 for p in pl if p.tipo == t) for t in ("combi", "pickup", "accesible")}
    return dict(total=len(pl), **cuenta, motos=len(MOTOS_1 if etapa == 1 else MOTOS_2))


if __name__ == "__main__":
    print("isla", round(ISLA.area, 1), "restaurante (huella)", round(RESTAURANTE.area, 1), "esquina", ESQ_ISLA)
    for e in (1, 2):
        print("etapa", e, resumen(e))
    print("A", [(p.codigo, p.tipo, round(p.s0, 2), round(p.s1, 2)) for p in FILA_A])
    print("B", [(p.codigo, p.tipo, round(p.s0, 2), round(p.s1, 2)) for p in FILA_B])
    print("C", [(p.codigo, p.tipo, round(p.s0, 2), round(p.s1, 2)) for p in FILA_C])
    print("D", [(p.codigo, p.tipo, round(p.s0, 2), round(p.s1, 2)) for p in FILA_D])
    print("cols", [(n, tuple(round(x, 2) for x in c)) for n, c, t in columnas()])
    print("cols isla int", [tuple(round(x, 2) for x in c) for c in columnas_isla_interiores()])
    print("V2 desde B", [round(x, 2) for x in V2_B])
    print("problemas:", verificar() or "ninguno")
