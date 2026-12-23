"""
Estacionamiento techado con restaurante recreo central (2 etapas), lote del Jr. Rodríguez de Mendoza.

Etapa 1: playa de estacionamiento 100 % techada para alquilar (combis tipo Toyota Hiace,
camionetas pick-up tipo Toyota Hilux, autos, motos), con circulación en un solo sentido:
ingreso por la calle lateral (V-1) y salida al Jr. Rodríguez de Mendoza (V-2).

La isla central (zona de recreo) nunca tiene estacionamiento: en la etapa 1 es jardín reservado,
con las columnas de su borde ya construidas (sostienen el techo de la playa y luego el restaurante);
en la etapa 2 se levanta allí el restaurante recreo de 2 pisos, sin ascensor.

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


def numerar(filas):
    n = 1
    for fila in filas:
        for p in fila:
            p.codigo = f"{n:02d}"
            n += 1


# solo filas perimetrales: la isla central (recreo) queda libre de vehículos en ambas etapas
PLAZAS_1 = FILA_A + FILA_B
numerar([FILA_A, FILA_B])
PLAZAS_2 = PLAZAS_1


def plazas(etapa):
    return PLAZAS_1 if etapa == 1 else PLAZAS_2


# motos (1.00 × 2.20 m aprox.), GLP (2.ª etapa) y servicios de la playa
_s_fin_A = FILA_A[-1].s1
MOTOS_ESQ = [DC.rect(0.80, 1.70, 0.20, 2.40), DC.rect(1.70, 2.55, 0.20, 2.40)]          # esquina D
MOTOS_LENA = [DC.rect(5.15 + 0.95 * k, 6.10 + 0.95 * k, 3.80, 6.00) for k in range(4)]  # frente a la leña
MOTOS_FONDO = [DC.rect(_s_fin_A + 0.25, _s_fin_A + 1.20, 0.20, 2.40),
               DC.rect(_s_fin_A + 1.20, _s_fin_A + 2.15, 0.20, 2.40)]
MOTOS_1 = MOTOS_ESQ + MOTOS_LENA + MOTOS_FONDO
MOTOS_2 = MOTOS_LENA + MOTOS_FONDO                      # la esquina D pasa a caseta de GLP
GLP = DC.rect(0.80, 2.55, 0.20, 2.40)

# garita de control y SS.HH. en la punta aguda de la isla, junto a la salida (solo 1.ª etapa)
GARITA = box(10.05, 13.85, 11.85, 15.45).intersection(ISLA.buffer(-0.05))
SSHH = box(10.05, 15.65, 11.85, 17.15).intersection(ISLA.buffer(-0.05))

# --------------------------------------------------------------------------
# Vanos en los frentes
# --------------------------------------------------------------------------
def punto_AB(dist_desde_B):
    return BA.punto(dist_desde_B)


V1_D = (D_PAS[0] + 0.5, D_PAS[1] - 0.5)              # ingreso vehicular en la calle lateral (6.00 m), d desde D
_v_lo, _v_hi = D_PAS[0] + 1.0, D_PAS[1] - 0.15
V2_B = (_v_lo / math.sin(math.radians(g.ANGULOS["B"])), _v_hi / math.sin(math.radians(g.ANGULOS["B"])))
P1_B = (17.6, 19.0)                                   # puerta del restaurante al Jr. Rodríguez de Mendoza (2.ª etapa)
P3_D = (D_EXT[0] + 3.0, D_EXT[0] + 4.2)               # puerta peatonal en la calle lateral (1.20 m)


def vanos(etapa=1):
    """(código, p0, p1, tipo, rótulo) en (u, v)."""
    out = [
        ("V-1", DA.punto(V1_D[0]), DA.punto(V1_D[1]), "porton2", "INGRESO VEHICULAR"),
        ("V-2", punto_AB(V2_B[0]), punto_AB(V2_B[1]), "porton2",
         "SALIDA VEHICULAR\nY PEATONAL" if etapa == 1 else "SALIDA VEHICULAR"),
        ("P-2", DA.punto(P3_D[0]), DA.punto(P3_D[1]), "puerta", "PEATONAL"),
    ]
    if etapa == 2:
        out.insert(2, ("P-1", punto_AB(P1_B[0]), punto_AB(P1_B[1]), "puerta", "RESTAURANTE"))
        out.append(("P-3", DA.punto(14.4), DA.punto(16.4), "porton2", "RESTAURANTE"))
    return out


# --------------------------------------------------------------------------
# Techos y estructura metálica
# --------------------------------------------------------------------------
TECHO_BAJO, PENDIENTE = 3.70, 0.10                 # borde bajo de las naves (junto a los muros) y pendiente
CORDON_INF = GALIBO + 0.10                         # cordón inferior de tijerales a +3.10 (gálibo 3.00 m)
NPT2 = 3.60                                        # 2.º piso del restaurante (etapa 2)
ALERO_ISLA, CUMBRERA_ISLA = 6.90, 8.20             # techo del restaurante (etapa 2)
D_COL_MURO = 0.40                                  # eje de columnas junto a los muros colindantes
D_COL_ISLA = D_PAS[1] + 0.35                       # 13.50: el dado de 0.55 m queda dentro de la isla
COL_LADO = 0.20
DADO = {"muro": 0.40, "isla": 0.55, "garaje": 0.40}


def altura_techo(dist_muro):
    """Cota de la cara superior del cordón superior a una distancia del muro (eje de columnas = 0.40)."""
    return TECHO_BAJO + PENDIENTE * (dist_muro - D_COL_MURO)


def _cruce(d_val, v_val):
    """Punto (u, v) con distancia d_val al lindero C-D y v = v_val."""
    u = (np.dot(np.array([0.0, v_val]) - DC.p0, DC.n) - d_val) / -DC.n[0]
    u = float((d_val - (v_val - DC.p0[1]) * DC.n[1]) / DC.n[0] + DC.p0[0])
    return np.array([u, v_val])


COL_ESQ = _cruce(D_COL_ISLA, D_COL_ISLA)            # esquina de la isla (cruce de las dos líneas de columnas)
COL_GARAJE = np.array([29.25, 5.80])               # junto a la esquina del garaje (no estorba el portón)
S_ESQ, _ = a_dc(COL_ESQ)
S_VT1_FIN, D_VT1_FIN = a_dc(COL_GARAJE)
COL_AB = np.array([3.75, 5.65])                    # junto al cerco del jirón (dado de 0.40 dentro del lote)


def en_vt1(s=None, u=None):
    """Punto de la viga VT-1 (de COL_ESQ a COL_GARAJE) cortado por la línea de un pórtico."""
    a, b = COL_ESQ, COL_GARAJE
    if s is not None:
        sa, sb = a_dc(a)[0], a_dc(b)[0]
        k = (s - sa) / (sb - sa)
    else:
        k = (u - a[0]) / (b[0] - a[0])
    return a + (b - a) * k


@dataclass
class Portico:
    nombre: str
    nave: str            # R1 (paralela a C-D) | R2 (paralela a B-C)
    tipo: str            # tipo de tijeral
    p0: np.ndarray       # columna del lado del muro (o del voladizo)
    p1: np.ndarray       # apoyo lejano (columna de la isla, VT-1 o columna)
    col0: str
    col1: str
    voladizo: float = 0.0   # voladizo hacia el muro (m), sobre el almacén de leña

    @property
    def L(self):
        return float(np.linalg.norm(self.p1 - self.p0))

    def dist_muro(self, p):
        """Distancia al lindero (C-D para R1, B-C para R2) de un punto del pórtico."""
        return a_dc(p)[1] if self.nave == "R1" else float(p[1])


PORTICOS = [
    Portico("P-1", "R1", "TJ-1", SD(0.45, D_COL_MURO), SD(0.45, D_COL_ISLA), "C1", "IA1"),
    Portico("P-2", "R1", "TJ-2", SD(4.85, 3.85), SD(4.85, D_COL_ISLA), "C2", "IA2", voladizo=3.60),
    Portico("P-3", "R1", "TJ-1", SD(9.45, D_COL_MURO), SD(9.45, D_COL_ISLA), "C3", "IA3"),
    Portico("P-4", "R1", "TJ-3", SD(15.80, D_COL_MURO), en_vt1(s=15.80), "C4", "VT-1"),
    Portico("P-5", "R1", "TJ-4", SD(21.20, D_COL_MURO), en_vt1(s=21.20), "C5", "VT-1"),
    Portico("P-6", "R2", "TJ-5", np.array([3.75, D_COL_MURO]), COL_AB.copy(), "B1", "A1"),
    Portico("P-7", "R2", "TJ-1", np.array([9.75, D_COL_MURO]), np.array([9.75, D_COL_ISLA]), "B2", "IB2"),
    Portico("P-8", "R2", "TJ-1", np.array([15.75, D_COL_MURO]), np.array([15.75, D_COL_ISLA]), "B3", "IB3"),
    Portico("P-9", "R2", "TJ-1", np.array([21.15, D_COL_MURO]), np.array([21.15, D_COL_ISLA]), "B4", "IB4"),
    Portico("P-10", "R2", "TJ-4", np.array([26.55, D_COL_MURO]), en_vt1(u=26.55), "B5", "VT-1"),
    Portico("P-11", "R2", "TJ-5", np.array([29.25, D_COL_MURO]), COL_GARAJE.copy(), "B6", "G1"),
]

COLUMNAS = [
    ("C1", SD(0.45, D_COL_MURO), "muro"), ("C2", SD(4.85, 3.85), "muro"), ("C3", SD(9.45, D_COL_MURO), "muro"),
    ("C4", SD(15.80, D_COL_MURO), "muro"), ("C5", SD(21.20, D_COL_MURO), "muro"),
    ("B1", np.array([3.75, D_COL_MURO]), "muro"), ("B2", np.array([9.75, D_COL_MURO]), "muro"),
    ("B3", np.array([15.75, D_COL_MURO]), "muro"), ("B4", np.array([21.15, D_COL_MURO]), "muro"),
    ("B5", np.array([26.55, D_COL_MURO]), "muro"), ("B6", np.array([29.25, D_COL_MURO]), "muro"),
    ("A1", COL_AB.copy(), "muro"), ("G1", COL_GARAJE.copy(), "garaje"),
    ("IA1", SD(0.45, D_COL_ISLA), "isla"), ("IA2", SD(4.85, D_COL_ISLA), "isla"), ("IA3", SD(9.45, D_COL_ISLA), "isla"),
    ("IE", COL_ESQ.copy(), "isla"),
    ("IB2", np.array([9.75, D_COL_ISLA]), "isla"), ("IB3", np.array([15.75, D_COL_ISLA]), "isla"),
    ("IB4", np.array([21.15, D_COL_ISLA]), "isla"),
]
_COLS = {n: np.asarray(c, float) for n, c, _ in COLUMNAS}
ANG_R1 = math.degrees(math.atan2(DC.n[1], DC.n[0])) % 90.0          # ≈ 10.3°: caras paralelas a C-D
_NAVE_COL = {n: ("R1" if (n.startswith("C") or n.startswith("IA")) else "R2") for n, _, _ in COLUMNAS}


def ang_col(nombre):
    return ANG_R1 if _NAVE_COL[nombre] == "R1" else 0.0


def cuadrado(nombre, lado):
    """Cuadrado (columna o dado) centrado en la columna y alineado con su nave."""
    from shapely import affinity as _af
    c = _COLS[nombre]
    q = box(c[0] - lado / 2, c[1] - lado / 2, c[0] + lado / 2, c[1] + lado / 2)
    return _af.rotate(q, ang_col(nombre), origin=tuple(c))
# vigas: VT-1 (transferencia en la esquina del giro) y VB-1 (borde sobre el portón V-2)
VIGAS = {"VT-1": (_COLS["IE"], _COLS["G1"]), "VB-1": (_COLS["A1"], _COLS["IB2"])}
# vigas de amarre en la cabeza de las columnas (líneas de muro y de la isla)
AMARRES = [["C1", "C3", "C4", "C5"], ["B1", "B2", "B3", "B4", "B5", "B6"],
           ["IA1", "IA2", "IA3", "IE", "IB4", "IB3", "IB2"]]
# arriostres verticales en X (paños entre columnas) y de techo (paños entre pórticos)
ARRIOSTRES_V = [("C3", "C4"), ("B2", "B3"), ("B4", "B5"), ("IA2", "IA3"), ("IB3", "IB4")]
ARRIOSTRES_T = [("P-3", "P-4"), ("P-7", "P-8"), ("P-9", "P-10")]


def col(nombre):
    return _COLS[nombre]


def columnas():
    """(nombre, (u, v), tipo): 'muro' (perímetro), 'isla' (borde de la isla, listas para 2 pisos), 'garaje'."""
    return [(n, tuple(float(x) for x in c), t) for n, c, t in COLUMNAS]


def columnas_isla_interiores():
    """Sin columnas dentro de la isla en la 1.ª etapa (las del restaurante se agregan en la 2.ª)."""
    return []


def portico(nombre):
    return next(p for p in PORTICOS if p.nombre == nombre)


# polígonos de los techos (proyección en planta): naves R1 y R2 separadas por la viga VT-1
_esq = tuple(COL_ESQ)
_borde_isla = D_COL_ISLA + 0.10
TECHO_R1 = Polygon([tuple(SD(-0.5, -0.5)), tuple(SD(23.8, -0.5)), tuple(COL_GARAJE), _esq,
                    tuple(SD(-0.5, _borde_isla))]).intersection(LOTE)
TECHO_R2 = Polygon([(-2, -0.5), (COL_GARAJE[0] + 0.1, -0.5), tuple(COL_GARAJE), _esq,
                    (_esq[0] - 30, _borde_isla)]).intersection(LOTE).difference(TECHO_R1)
TECHO_ISLA = ISLA.buffer(0.60, join_style=2).intersection(LOTE.buffer(-0.05, join_style=2))   # 2.ª etapa
CUBIERTO = unary_union([TECHO_R1, TECHO_R2, GARAJE, LENA])
SEP_CORREAS = 1.09                                  # en planta (≈ un panel de tijeral)


def correas():
    """Ejes de correas (nave, LineString) paralelos a los muros, recortados por cada nave."""
    out = []
    for nave, techo, borde in (("R1", TECHO_R1, DC), ("R2", TECHO_R2, BC)):
        d = D_COL_MURO
        while d <= D_COL_ISLA + 0.05:
            ln = LineString([tuple(borde.punto(-10, d)), tuple(borde.punto(borde.largo + 10, d))]).intersection(
                techo.buffer(-0.02))
            for g_ in getattr(ln, "geoms", [ln]):
                if g_.length > 0.5:
                    out.append((nave, g_))
            d += SEP_CORREAS
    return out


# --------------------------------------------------------------------------
# Restaurante recreo (2.ª etapa) sobre la isla - sin ascensor
# --------------------------------------------------------------------------
RETIRO_FRENTE = 1.00
_retiro = unary_union([LineString([A, B]).buffer(MURO + RETIRO_FRENTE, cap_style=2),
                       LineString([D, A]).buffer(MURO + RETIRO_FRENTE, cap_style=2)])
RESTAURANTE = ISLA.difference(_retiro).buffer(0)
PISO2_REST = ISLA                                   # el 2.º piso llega al límite de propiedad (porche abajo)
JARDIN = ISLA.difference(unary_union([GARITA, SSHH]).buffer(0.6))      # 1.ª etapa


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
        z("SS.HH.\n(INCL. ACCESIBLE)", 7.6, 11.0, D_PAS[1], 17.6, "sshh")
        z("ESCALERA", s_ini, 5.6, 17.6, 20.2, "circ")
        z("DEP.", 5.6, 7.6, 17.6, 19.4, "servicio")
        z("CAJA Y\nBARRA", 7.6, 11.0, 17.6, 19.6, "servicio")
        z("INGRESO\nACCESIBLE", 11.0, 14.2, D_PAS[1], 16.0, "circ")
    else:
        z("BAR", s_ini, 7.6, D_PAS[1], 16.6, "servicio")
        z("SS.HH.", 7.6, 11.0, D_PAS[1], 17.6, "sshh")
        z("ESCALERA", 1.10, 5.6, 17.6, 20.2, "circ")
        z("DEP.", 5.6, 7.6, 17.6, 19.4, "servicio")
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
    for p in PLAZAS_1:
        if not INTERIOR.buffer(1e-6).contains(p.poly):
            prob.append(f"plaza {p.codigo}{p.fila} sale del lote")
        if p.poly.intersection(unary_union([LENA, GARAJE])).area > 1e-4:
            prob.append(f"plaza {p.codigo}{p.fila} invade leña o garaje")
        if p.poly.intersection(ISLA).area > 1e-4:
            prob.append(f"plaza {p.codigo} dentro de la isla de recreo")
    for i, a in enumerate(PLAZAS_1):
        for b in PLAZAS_1[i + 1:]:
            if a.poly.intersection(b.poly).area > 1e-4:
                prob.append(f"plazas {a.codigo} y {b.codigo} se superponen")
        if a.poly.intersection(PASILLOS).area > 1e-3:
            prob.append(f"plaza {a.codigo} invade el pasillo")
    motos = MOTOS_1
    for m in motos:
        if not INTERIOR.buffer(1e-6).contains(m) or m.intersection(PASILLOS).area > 1e-3:
            prob.append("moto fuera de lugar")
        if m.intersection(unary_union([LENA, GARAJE] + [p.poly for p in PLAZAS_1])).area > 1e-3:
            prob.append("moto superpuesta")
    for nom, c, tipo in columnas():
        q = cuadrado(nom, COL_LADO)
        dado = cuadrado(nom, DADO[tipo])
        if dado.intersection(PASILLOS).area > 1e-4:
            prob.append(f"columna {nom} (dado) en el pasillo")
        for p in PLAZAS_1:
            if q.intersection(p.poly).area > 0.045:
                prob.append(f"columna {nom} dentro de la plaza {p.codigo}")
        for m in motos:
            if dado.intersection(m).area > 1e-3:
                prob.append(f"columna {nom} sobre una moto")
        if not INTERIOR.buffer(0.02).contains(dado):
            prob.append(f"columna {nom}: el dado sale del lote")
        if dado.intersection(unary_union([LENA, GARAJE, GARITA, SSHH])).area > 1e-4:
            prob.append(f"columna {nom}: el dado invade leña, garaje o garita")
    for pt_ in PORTICOS:
        for extremo in (pt_.p0, pt_.p1):
            if not LOTE.contains(Point(extremo)):
                prob.append(f"pórtico {pt_.nombre} fuera del lote")
    sin_techo = unary_union([p.poly for p in PLAZAS_1] + [PASILLOS]).difference(CUBIERTO.buffer(0.02))
    if sin_techo.area > 0.5:
        prob.append(f"{sin_techo.area:.1f} m² de plazas o pasillos sin techo")
    luces = []
    for nave in ("R1", "R2"):
        ps = [p for p in PORTICOS if p.nave == nave]
        key = (lambda p: a_dc(p.p0)[0]) if nave == "R1" else (lambda p: p.p0[0])
        xs = sorted(key(p) for p in ps)
        luces += [b - a for a, b in zip(xs, xs[1:])]
    if max(luces) > 6.55:
        prob.append(f"luz de correas {max(luces):.2f} m > 6.50 m")
    if GARITA.area < 2.5:
        prob.append("garita muy pequeña")
    return prob


def resumen(etapa):
    pl = plazas(etapa)
    cuenta = {t: sum(1 for p in pl if p.tipo == t) for t in ("combi", "pickup", "accesible")}
    return dict(total=len(pl), **cuenta, motos=len(MOTOS_1 if etapa == 1 else MOTOS_2))


if __name__ == "__main__":
    print("isla", round(ISLA.area, 1), "restaurante (huella)", round(RESTAURANTE.area, 1), "esquina", COL_ESQ)
    for e in (1, 2):
        print("etapa", e, resumen(e))
    print("A", [(p.codigo, p.tipo, round(p.s0, 2), round(p.s1, 2)) for p in FILA_A])
    print("B", [(p.codigo, p.tipo, round(p.s0, 2), round(p.s1, 2)) for p in FILA_B])
    print("cols", [(n, tuple(round(x, 2) for x in c)) for n, c, t in columnas()])
    for p in PORTICOS:
        print(p.nombre, p.tipo, p.col0, p.col1, "L =", round(p.L, 2), "voladizo", p.voladizo,
              "h1 =", round(altura_techo(p.dist_muro(p.p1)), 2))
    print("VT-1", round(float(np.linalg.norm(VIGAS['VT-1'][1] - VIGAS['VT-1'][0])), 2),
          "VB-1", round(float(np.linalg.norm(VIGAS['VB-1'][1] - VIGAS['VB-1'][0])), 2))
    print("techos", round(TECHO_R1.area, 1), round(TECHO_R2.area, 1), "correas ml",
          round(sum(l.length for _, l in correas()), 1))
    print("problemas:", verificar() or "ninguno")
