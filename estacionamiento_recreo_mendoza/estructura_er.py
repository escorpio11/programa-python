"""
Estructura metálica del estacionamiento (1.ª etapa) - cálculo y metrado según el RNE del Perú.

Sistema: pórticos de tijerales a una agua (tubos de acero ASTM A500 de fabricación nacional, barras de 6 m)
alineados con las líneas de plazas, apoyados en columnas de tubo cuadrado empotradas en dados y zapatas de
concreto; correas de tubo rectangular; cobertura TR-4. Las columnas del borde de la isla se dimensionan
desde ya para el restaurante de 2 pisos (2.ª etapa).

Normas: E.020 Cargas, E.030 Diseño sismorresistente, E.090 Estructuras metálicas (LRFD: φc = 0.85,
φb = φt = 0.90), E.060 Concreto armado, E.050 Suelos y cimentaciones.

Cada pórtico se resuelve como pórtico plano (método de rigidez, nudos rígidos, bases empotradas) para
carga muerta, viva de techo, viento (presión y succión) y sismo, con las combinaciones de la E.090.
Unidades: kN, m, MPa.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

import diseno_er as de

E_ACERO = 200000.0         # MPa
FY = 250.0                 # MPa: tubos ASTM A500 Gr. A/B (se adopta el valor de la A36, del lado seguro)
FY_PL = 250.0              # planchas ASTM A36
FU_ANCLA = 400.0           # pernos de anclaje ASTM F1554 Gr. 36 / barras A36
KG_M3 = 7850.0
PHI_C, PHI_B, PHI_T = 0.85, 0.90, 0.90


# --------------------------------------------------------------------------
# Catálogo de tubos (barras de 6.00 m)
# --------------------------------------------------------------------------
PULG = {40: '1½"', 50: '2"', 75: '3"', 100: '4"', 150: '6"', 200: '8"'}


@dataclass
class Seccion:
    nombre: str
    b: float               # ancho (mm), horizontal
    h: float               # peralte (mm), vertical
    t: float               # espesor (mm)
    importado: bool = False

    @property
    def A(self):
        return 2 * self.t * (self.b + self.h - 2 * self.t)

    @property
    def Ix(self):
        b, h, t = self.b, self.h, self.t
        return (b * h ** 3 - (b - 2 * t) * (h - 2 * t) ** 3) / 12

    @property
    def Iy(self):
        b, h, t = self.b, self.h, self.t
        return (h * b ** 3 - (h - 2 * t) * (b - 2 * t) ** 3) / 12

    @property
    def Zx(self):
        b, h, t = self.b, self.h, self.t
        return (b * h ** 2 - (b - 2 * t) * (h - 2 * t) ** 2) / 4

    @property
    def rx(self):
        return math.sqrt(self.Ix / self.A)

    @property
    def ry(self):
        return math.sqrt(self.Iy / self.A)

    @property
    def kg_m(self):
        return self.A * 1e-6 * KG_M3

    @property
    def perimetro(self):
        return 2 * (self.b + self.h) / 1000

    @property
    def txt(self):
        forma = "cuadrado" if self.b == self.h else "rectangular"
        pul = f'{PULG.get(int(self.h), "")}×{PULG.get(int(self.b), "")}' if self.b != self.h else \
            f'{PULG.get(int(self.b), "")}×{PULG.get(int(self.b), "")}'
        return f"Tubo {forma} {int(self.h)}×{int(self.b)}×{self.t:.1f} mm ({pul})" if self.b != self.h else \
            f"Tubo {forma} {int(self.b)}×{int(self.b)}×{self.t:.1f} mm ({pul})"

    def esbeltez_pared(self):
        return max((self.b - 3 * self.t) / self.t, (self.h - 3 * self.t) / self.t)

    def phiPn(self, KL_x, KL_y):
        """Compresión E.090 (LRFD 1993). KL en m."""
        kl_r = max(KL_x * 1000 / self.rx, KL_y * 1000 / self.ry)
        lam = kl_r / math.pi * math.sqrt(FY / E_ACERO)
        Fcr = (0.658 ** (lam ** 2)) * FY if lam <= 1.5 else 0.877 / lam ** 2 * FY
        Q = 1.0
        lim = 1.40 * math.sqrt(E_ACERO / FY)
        if self.esbeltez_pared() > lim:                       # pared esbelta: reducción simplificada
            Q = lim / self.esbeltez_pared()
        return PHI_C * Q * Fcr * self.A / 1000, kl_r

    def phiTn(self):
        return PHI_T * FY * self.A / 1000

    def phiMn(self):
        return PHI_B * FY * self.Zx / 1e6


def _tc(b, t, imp=False):
    return Seccion(f"TC{b}x{t}", b, b, t, imp)


def _tr(h, b, t, imp=False):
    return Seccion(f"TR{h}x{b}x{t}", b, h, t, imp)


CATALOGO = {s.nombre: s for s in [
    _tc(40, 2.0), _tc(50, 2.0), _tc(50, 2.5), _tc(50, 3.0), _tc(75, 2.5), _tc(75, 3.0), _tc(100, 3.0),
    _tc(100, 4.0), _tc(150, 4.5, True), _tc(150, 6.0, True), _tc(200, 6.0, True),
    _tr(100, 50, 2.0), _tr(100, 50, 2.5), _tr(100, 50, 3.0), _tr(150, 50, 3.0),
]}

# --------------------------------------------------------------------------
# Cargas (E.020 / E.030)
# --------------------------------------------------------------------------
Q_COB = 0.05               # kPa: calamina TR-4 aluzinc prepintada 0.40 mm, tornillos y traslúcidas
Q_INST = 0.05              # kPa: luminarias, canaletas y varios
LR = 0.30                  # kPa: techo con cobertura liviana (E.020)
V_VIENTO = 75.0            # km/h: mínimo de la E.020 (h < 10 m)
Q_VIENTO = 0.005 * V_VIENTO ** 2 * 9.81 / 1000           # kPa (0.276)
C_SUCCION, C_PRESION, C_LATERAL = 1.20, 0.80, 1.50       # techo abierto (cobertizo) a una agua
W_UP = C_SUCCION * Q_VIENTO
W_DOWN = C_PRESION * Q_VIENTO
SISMO = dict(Z=0.35, U=1.0, C=2.5, S=1.15, R=3.0)        # zona 3 (verificar), edif. común, suelo S2 (EMS)
ZUCS_R = SISMO["Z"] * SISMO["U"] * SISMO["C"] * SISMO["S"] / SISMO["R"]
DERIVA_MAX = 0.010         # E.030, acero
Q_ADM = 100.0              # kPa (1.0 kg/cm²) supuesta: confirmar con el estudio de mecánica de suelos
COMBOS = {                 # E.090: D, Lr, Wd (presión), Wu (succión), E
    "1.4D": dict(D=1.4),
    "1.2D+0.5Lr": dict(D=1.2, Lr=0.5),
    "1.2D+1.6Lr+0.8W": dict(D=1.2, Lr=1.6, Wd=0.8),
    "1.2D+1.3W+0.5Lr": dict(D=1.2, Wd=1.3, Lr=0.5),
    "1.2D+1.0E": dict(D=1.2, E=1.0),
    "1.2D-1.0E": dict(D=1.2, E=-1.0),
    "0.9D+1.3W(succión)": dict(D=0.9, Wu=1.3),
    "0.9D+1.0E": dict(D=0.9, E=1.0),
    "0.9D-1.0E": dict(D=0.9, E=-1.0),
}
PANEL = de.SEP_CORREAS     # paneles de tijeral = separación de correas en planta
ALT_DADO = 0.50            # la placa base queda a +0.50 sobre un dado de concreto (protección)


# --------------------------------------------------------------------------
# Pórtico plano: método de rigidez
# --------------------------------------------------------------------------
@dataclass
class Elem:
    i: int
    j: int
    grupo: str             # CS, CI, M, D, COL_M (columna muro), COL_I (isla)
    sec: Seccion = None
    col: str = ""          # nombre de la columna (solo columnas)


@dataclass
class Modelo:
    nodos: list = field(default_factory=list)
    elems: list = field(default_factory=list)
    apoyos: dict = field(default_factory=dict)          # nodo -> (ux, uy, rz) restringidos

    def nodo(self, x, y):
        for k, (a, b) in enumerate(self.nodos):
            if abs(a - x) < 1e-6 and abs(b - y) < 1e-6:
                return k
        self.nodos.append((x, y))
        return len(self.nodos) - 1

    def elem(self, i, j, grupo, col=""):
        self.elems.append(Elem(i, j, grupo, col=col))

    def largo(self, e):
        (xi, yi), (xj, yj) = self.nodos[e.i], self.nodos[e.j]
        return math.hypot(xj - xi, yj - yi)

    def resolver(self, cargas):
        n = len(self.nodos)
        K = np.zeros((3 * n, 3 * n))
        F = np.zeros(3 * n)
        Es = E_ACERO * 1000.0                             # kN/m²
        mats = []
        for e in self.elems:
            (xi, yi), (xj, yj) = self.nodos[e.i], self.nodos[e.j]
            L = math.hypot(xj - xi, yj - yi)
            c, s = (xj - xi) / L, (yj - yi) / L
            A, I = e.sec.A * 1e-6, e.sec.Ix * 1e-12
            k = np.zeros((6, 6))
            ea, ei = Es * A / L, Es * I
            k[0, 0] = k[3, 3] = ea
            k[0, 3] = k[3, 0] = -ea
            k[1, 1] = k[4, 4] = 12 * ei / L ** 3
            k[1, 4] = k[4, 1] = -12 * ei / L ** 3
            k[1, 2] = k[2, 1] = k[1, 5] = k[5, 1] = 6 * ei / L ** 2
            k[4, 2] = k[2, 4] = k[4, 5] = k[5, 4] = -6 * ei / L ** 2
            k[2, 2] = k[5, 5] = 4 * ei / L
            k[2, 5] = k[5, 2] = 2 * ei / L
            T = np.zeros((6, 6))
            T[0, 0] = T[1, 1] = T[3, 3] = T[4, 4] = c
            T[0, 1] = T[3, 4] = s
            T[1, 0] = T[4, 3] = -s
            T[2, 2] = T[5, 5] = 1.0
            dofs = [3 * e.i, 3 * e.i + 1, 3 * e.i + 2, 3 * e.j, 3 * e.j + 1, 3 * e.j + 2]
            K[np.ix_(dofs, dofs)] += T.T @ k @ T
            mats.append((k, T, dofs))
        for nd, (fx, fy, m) in cargas.items():
            F[3 * nd:3 * nd + 3] += (fx, fy, m)
        fijos = [3 * nd + q for nd, r in self.apoyos.items() for q in range(3) if r[q]]
        libres = [q for q in range(3 * n) if q not in fijos]
        u = np.zeros(3 * n)
        u[libres] = np.linalg.solve(K[np.ix_(libres, libres)], F[libres])
        fuerzas = []
        for (k, T, dofs) in mats:
            f = k @ T @ u[dofs]
            fuerzas.append(dict(N=float(f[3]), M=float(max(abs(f[2]), abs(f[5]))), V=float(abs(f[1]))))
        reac = {nd: K[3 * nd:3 * nd + 3, :] @ u - F[3 * nd:3 * nd + 3] for nd in self.apoyos}
        return u, fuerzas, reac


# --------------------------------------------------------------------------
# Geometría de cada pórtico
# --------------------------------------------------------------------------
def ancho_tributario():
    """Ancho tributario de cada pórtico (m): mitad de las luces de correas + voladizos extremos."""
    out = {}
    for nave, borde_ini, borde_fin in (("R1", 0.0, 23.8), ("R2", None, 29.40)):
        ps = [p for p in de.PORTICOS if p.nave == nave]
        pos = [de.a_dc(p.p0)[0] if nave == "R1" else float(p.p0[0]) for p in ps]
        orden = sorted(range(len(ps)), key=lambda k: pos[k])
        for idx, k in enumerate(orden):
            x = pos[k]
            izq = (x - pos[orden[idx - 1]]) / 2 if idx > 0 else (x - borde_ini if nave == "R1" else 2.0)
            der = (pos[orden[idx + 1]] - x) / 2 if idx < len(orden) - 1 else borde_fin - x
            out[ps[k].nombre] = izq + der
    return out


B_TRIB = ancho_tributario()


def modelo_portico(p: de.Portico, secs):
    """Modelo plano: x a lo largo del tijeral desde la columna del lado del muro; y = cota."""
    m = Modelo()
    L, Lv = p.L, p.voladizo
    d0 = p.dist_muro(p.p0)

    def ytop(x):
        return de.altura_techo(d0 + x)

    n = max(2, round(L / PANEL))
    xs = [L * k / n for k in range(n + 1)]
    nv = round(Lv / PANEL) if Lv > 0 else 0
    xv = [-Lv * k / nv for k in range(nv, 0, -1)] if nv else []
    todos = xv + xs
    T = [m.nodo(x, ytop(x)) for x in todos]
    Bn = [m.nodo(x, de.CORDON_INF) for x in todos]
    k0 = len(xv)                                      # índice de x = 0
    for k in range(len(todos) - 1):
        m.elem(T[k], T[k + 1], "CS")
        m.elem(Bn[k], Bn[k + 1], "CI")
    for k in range(len(todos)):
        es_col0 = k == k0
        es_col1 = k == len(todos) - 1 and p.col1 != "VT-1"
        if not (es_col0 or es_col1):
            m.elem(Bn[k], T[k], "M")
    for k in range(len(todos) - 1):
        if k < k0:                                    # voladizo: diagonal de abajo-afuera a arriba-adentro
            m.elem(Bn[k], T[k + 1], "D")
        elif k == k0:                                 # primer panel junto a la columna: diagonal tipo cartela
            m.elem(Bn[k], T[k + 1], "D")
        elif (k - k0) < n / 2:
            m.elem(T[k], Bn[k + 1], "D")
        else:
            m.elem(Bn[k], T[k + 1], "D")
    # columnas
    g0 = "COL_M"
    base0 = m.nodo(0.0, ALT_DADO)
    m.elem(base0, Bn[k0], g0, p.col0)
    m.elem(Bn[k0], T[k0], g0, p.col0)
    m.apoyos[base0] = (True, True, True)
    if p.col1 == "VT-1":
        m.apoyos[Bn[-1]] = (False, True, False)       # apoyo simple en VT-1 (conservador para las columnas)
    else:
        g1 = "COL_I" if p.col1.startswith("I") else "COL_M"
        base1 = m.nodo(L, ALT_DADO)
        m.elem(base1, Bn[-1], g1, p.col1)
        m.elem(Bn[-1], T[-1], g1, p.col1)
        m.apoyos[base1] = (True, True, True)
    for e in m.elems:
        e.sec = secs[e.col] if e.col else secs[e.grupo]
    info = dict(T=T, B=Bn, xs=todos, k0=k0, n=n, nv=nv, base0=base0)
    return m, info


def cargas_portico(p, m, info):
    """Casos de carga (dict nodo -> (fx, fy, m)) y peso sísmico del pórtico."""
    B = B_TRIB[p.nombre]
    xs, T = info["xs"], info["T"]
    trib = []
    for k, x in enumerate(xs):
        a = (x - xs[k - 1]) / 2 if k > 0 else 0.0
        b = (xs[k + 1] - x) / 2 if k < len(xs) - 1 else 0.0
        trib.append(a + b)
    q_correas = CATALOGO[DISENO_CORREA].kg_m * 9.81e-3 / PANEL
    qD = Q_COB + Q_INST + q_correas
    casos = {c: {} for c in ("D", "Lr", "Wd", "Wu", "E")}

    def add(caso, nd, fx=0.0, fy=0.0):
        a = casos[caso].get(nd, (0.0, 0.0, 0.0))
        casos[caso][nd] = (a[0] + fx, a[1] + fy, 0.0)

    for k, nd in enumerate(T):
        add("D", nd, fy=-qD * B * trib[k])
        add("Lr", nd, fy=-LR * B * trib[k])
        add("Wd", nd, fy=-W_DOWN * B * trib[k])
        add("Wu", nd, fy=+W_UP * B * trib[k])
    peso = 0.0
    for e in m.elems:                                 # peso propio
        w = e.sec.kg_m * 9.81e-3 * m.largo(e) * 1.10   # +10 % conexiones
        add("D", e.i, fy=-w / 2)
        add("D", e.j, fy=-w / 2)
        peso += w
    largo = xs[-1] - xs[0]
    P_sis = (qD + 0.25 * LR) * B * largo + peso
    V = ZUCS_R * P_sis
    prof = (de.altura_techo(p.dist_muro(p.p0)) - de.CORDON_INF + de.altura_techo(p.dist_muro(p.p1)) -
            de.CORDON_INF) / 2
    Wh = C_LATERAL * Q_VIENTO * (prof + 0.30) * B
    tops = [T[info["k0"]], T[-1]]
    for nd in tops:
        add("E", nd, fx=V / 2)
        add("Wd", nd, fx=Wh / 2)
        add("Wu", nd, fx=Wh / 2)
    return casos, dict(P_sis=P_sis, V=V, Wh=Wh, qD=qD, B=B)


# --------------------------------------------------------------------------
# Análisis, envolventes y verificación
# --------------------------------------------------------------------------
GRUPOS_TIJ = ("CS", "CI", "M", "D")
OPCIONES = {
    "CS": ["TC75x2.5", "TC75x3.0", "TC100x3.0", "TC100x4.0"],
    "CI": ["TC75x2.5", "TC75x3.0", "TC100x3.0", "TC100x4.0"],
    "M": ["TC40x2.0", "TC50x2.0", "TC50x2.5", "TC50x3.0"],
    "D": ["TC40x2.0", "TC50x2.0", "TC50x2.5", "TC50x3.0"],
    "COL_M": ["TC100x4.0", "TC150x4.5", "TC150x6.0"],     # un solo tubo de 4" en el perímetro (compra simple)
    "COL_I": ["TC200x6.0"],
}
DISENO_CORREA = "TR100x50x3.0"
RIOSTRA_CI = 3             # riostras del cordón inferior cada 3 paneles (fuera del plano)


LIMITE = 0.90              # uso máximo admitido (margen para excentricidades de nudos soldados)


def analizar(p, secs, extra=None):
    m, info = modelo_portico(p, secs)
    casos, datos = cargas_portico(p, m, info)
    res = {c: m.resolver(cargas) for c, cargas in casos.items()}
    # deriva por sismo (columna más alta del pórtico)
    u_E = res["E"][0]
    top = info["T"][-1] if p.col1 != "VT-1" else info["T"][info["k0"]]
    h_col = m.nodos[top][1] - ALT_DADO
    delta = abs(u_E[3 * top])
    deriva = 0.85 * SISMO["R"] * delta / h_col
    # flechas en servicio (D + Lr): tramo y voladizo
    u_s = res["D"][0] + res["Lr"][0]
    B = info["B"]
    k0 = info["k0"]
    flecha_tramo = max(abs(u_s[3 * nd + 1]) for nd in B[k0:]) * 1000
    flecha_vol = max((abs(u_s[3 * nd + 1]) for nd in B[:k0]), default=0.0) * 1000
    env = []
    extra = extra or {}
    for k, e in enumerate(m.elems):
        r = dict(Nt=0.0, Nc=0.0, M=0.0, combos={})
        for cn, fac in COMBOS.items():
            N = sum(f * res[c][1][k]["N"] for c, f in fac.items())
            Mv = sum(f * res[c][1][k]["M"] for c, f in fac.items())   # conservador: suma de |M|
            if e.col and e.col in extra:
                N -= extra[e.col].get(cn, 0.0)                         # carga de VT-1 / VB-1 (compresión)
            if e.grupo.startswith("COL") and any(c in fac for c in ("E", "Wd", "Wu")):
                Mv *= B2_APROX
            r["Nt"] = max(r["Nt"], N)
            r["Nc"] = max(r["Nc"], -N)
            if Mv > r["M"]:
                r["M"] = Mv
            r["combos"][cn] = (N, Mv)
        env.append(r)
    reac = {}
    for cn, fac in COMBOS.items():
        reac[cn] = {nd: sum(f * res[c][2][nd] for c, f in fac.items()) for nd in m.apoyos}
    return dict(m=m, info=info, env=env, datos=datos, deriva=deriva, delta=delta, h_col=h_col, res=res,
                reac=reac, flecha_tramo=flecha_tramo, flecha_vol=flecha_vol)


B2_APROX = 1.10            # amplificación P-Δ de momentos de columnas (verificada abajo con la deriva)


def verificar_elem(m, e, r, info):
    L = m.largo(e)
    s = e.sec
    if e.grupo == "CS":
        KLx, KLy = L, L                               # correas en cada nudo
    elif e.grupo == "CI":
        KLx, KLy = L, L * RIOSTRA_CI
    elif e.grupo in ("M", "D"):
        KLx = KLy = L
    else:                                             # columnas: K = 2.0 en el plano, 1.0 fuera (arriostradas)
        KLx, KLy = 2.0 * _alto_col(m, e), 1.0 * _alto_col(m, e)
    phiPn, klr = s.phiPn(KLx, KLy)
    phiTn, phiMn = s.phiTn(), s.phiMn()
    peor = 0.0
    for cn, (N, Mv) in r["combos"].items():
        if N >= 0:
            ratio = N / phiTn + (8 / 9 * Mv / phiMn if e.grupo.startswith("COL") else 0.0)
        else:
            Pu = -N
            if e.grupo.startswith("COL"):
                ratio = Pu / phiPn + 8 / 9 * Mv / phiMn if Pu / phiPn >= 0.2 else Pu / (2 * phiPn) + Mv / phiMn
            else:
                ratio = Pu / phiPn
        peor = max(peor, ratio)
    return dict(ratio=peor, klr=klr, phiPn=phiPn, phiTn=phiTn, phiMn=phiMn)


def _alto_col(m, e):
    """Altura total de la columna (de la placa base al cordón superior)."""
    x = m.nodos[e.i][0]
    ys = [m.nodos[q.j][1] for q in m.elems if q.col == e.col and abs(m.nodos[q.i][0] - x) < 1e-6]
    return max(ys) - ALT_DADO


def _cargas_vigas(resultados):
    """Cargas últimas de VT-1 y VB-1 sobre sus columnas, por combinación (regla de la palanca)."""
    a, b = de.VIGAS["VT-1"]
    L = float(np.linalg.norm(b - a))
    extra = {"G1": {}, "IE": {}, "A1": {}, "IB2": {}}
    for cn, fac in COMBOS.items():
        wD, wL = 0.25 * 1.5, LR * 1.5                  # correas de la esquina que apoyan en VT-1
        w = fac.get("D", 0) * wD + fac.get("Lr", 0) * wL
        RG, RE = w * L / 2, w * L / 2
        for p in de.PORTICOS:
            if p.col1 != "VT-1":
                continue
            r = resultados[p.nombre]
            nd = r["info"]["B"][-1]
            R = r["reac"][cn][nd][1]                     # reacción hacia arriba = carga hacia abajo en VT-1
            k = float(np.linalg.norm(p.p1 - a)) / L
            RG += R * k
            RE += R * (1 - k)
        extra["G1"][cn], extra["IE"][cn] = RG, RE
        a2, b2 = de.VIGAS["VB-1"]
        L2 = float(np.linalg.norm(b2 - a2))
        w2 = (fac.get("D", 0) * 0.25 + fac.get("Lr", 0) * LR - fac.get("Wu", 0) * W_UP) * 2.6
        extra["A1"][cn] = extra["IB2"][cn] = w2 * L2 / 2
    return extra


def dimensionar():
    """Tubo más liviano que cumple (uso ≤ LIMITE, kl/r ≤ 200 en compresión) para cada grupo de tijeral y cada
    columna; la deriva sísmica se controla subiendo las columnas del pórtico."""
    eleccion = {g: OPCIONES[g][0] for g in GRUPOS_TIJ}
    for n, _, t in de.columnas():
        eleccion[n] = OPCIONES["COL_I" if t == "isla" else "COL_M"][0]
    extra = {}
    for _ in range(15):
        cambio = False
        secs = {g: CATALOGO[x] for g, x in eleccion.items()}
        peores = {g: 0.0 for g in eleccion}
        resultados = {}
        for p in de.PORTICOS:
            a = analizar(p, secs, extra)
            resultados[p.nombre] = a
            for e, r in zip(a["m"].elems, a["env"]):
                v = verificar_elem(a["m"], e, r, a["info"])
                lim = 300 if r["Nc"] < 1e-3 else 200
                ratio = v["ratio"] if v["klr"] <= lim else 9.9
                clave = e.col or e.grupo
                peores[clave] = max(peores[clave], ratio)
            if a["deriva"] > DERIVA_MAX:
                for c in (p.col0, p.col1):
                    if c in peores:
                        peores[c] = max(peores[c], 9.9)
        extra = _cargas_vigas(resultados)
        for g, val in peores.items():
            if val > LIMITE:
                ops = OPCIONES[g] if g in OPCIONES else OPCIONES["COL_I" if g.startswith("I") else "COL_M"]
                idx = ops.index(eleccion[g])
                if idx + 1 < len(ops):
                    eleccion[g] = ops[idx + 1]
                    cambio = True
        if not cambio:
            break
    return eleccion, peores, resultados, extra


ELECCION, USO, RESULTADOS, EXTRA = dimensionar()
SECS = {g: CATALOGO[n] for g, n in ELECCION.items()}
TIPOS_COL = {}             # tipo de columna -> (sección, [columnas])
for _n, _c, _t in de.columnas():
    _s = SECS[_n] if _n in SECS else CATALOGO[OPCIONES["COL_I"][0]]
    TIPOS_COL.setdefault(_s.nombre, []).append(_n)
COL_TIPO = {}
for _k, (_sn, _cols) in enumerate(sorted(TIPOS_COL.items(), key=lambda kv: CATALOGO[kv[0]].kg_m)):
    for _n in _cols:
        COL_TIPO[_n] = f"CM-{_k + 1}" if not _n.startswith("I") else "CI-1"
SECS["COL_M"] = max((SECS[n] for n, _, t in de.columnas() if t != "isla"), key=lambda q: q.kg_m)
SECS["COL_I"] = CATALOGO[OPCIONES["COL_I"][0]]
USO["COL_M"] = max(USO[n] for n, _, t in de.columnas() if t != "isla" and n in USO)
USO["COL_I"] = max(USO.get(n, 0.0) for n, _, t in de.columnas() if t == "isla")


def tipos_columna():
    """[(tipo, sección, [columnas])] ordenado: CM-1, CM-2, ..., CI-1."""
    grupos = {}
    for n, _, t in de.columnas():
        grupos.setdefault((COL_TIPO[n], SECS[n].nombre), []).append(n)
    return [(tp, sn, cs) for (tp, sn), cs in sorted(grupos.items(), key=lambda kv: (kv[0][0][:2] == "CI", kv[0][0]))]


def columna_ie():
    """Columna de la esquina de la isla (IE): carga de VT-1 + amarres (etapa 1)."""
    s = SECS["IE"]
    Pu = max(EXTRA["IE"].values()) + 6.0
    phiPn, _ = s.phiPn(2.0 * (de.altura_techo(de.D_COL_ISLA) - ALT_DADO), de.altura_techo(de.D_COL_ISLA) - ALT_DADO)
    return dict(Pu=Pu, ratio=Pu / phiPn)


# --------------------------------------------------------------------------
# Correas, vigas VT-1 y VB-1, amarres, arriostres
# --------------------------------------------------------------------------
def correa():
    s = CATALOGO[DISENO_CORREA]
    luz = max(_luces_correas())
    qD = Q_COB + Q_INST + s.kg_m * 9.81e-3 / PANEL
    wu = (1.2 * qD + 1.6 * LR + 0.8 * W_DOWN) * PANEL
    wup = (0.9 * qD - 1.3 * W_UP) * PANEL
    Mu = max(wu, abs(wup)) * luz ** 2 / 8
    pend = math.atan(de.PENDIENTE)
    Mx, My = Mu * math.cos(pend), Mu * math.sin(pend)
    phiMx = s.phiMn()
    phiMy = PHI_B * FY * ((s.h * s.b ** 2 - (s.h - 2 * s.t) * (s.b - 2 * s.t) ** 2) / 4) / 1e6
    ratio = Mx / phiMx + My / phiMy
    flecha = 5 * (LR * PANEL) * (luz * 1000) ** 4 / (384 * E_ACERO * s.Ix)
    Lv = 3.35
    Mv = max(wu, abs(wup)) * Lv ** 2 / 2
    return dict(sec=s, luz=luz, Mu=Mu, ratio=ratio, flecha=flecha, lim=luz * 1000 / 180, sep=PANEL,
                voladizo_max=Lv, ratio_vol=Mv / phiMx)


def _luces_correas():
    out = []
    for nave in ("R1", "R2"):
        ps = [p for p in de.PORTICOS if p.nave == nave]
        xs = sorted(de.a_dc(p.p0)[0] if nave == "R1" else float(p.p0[0]) for p in ps)
        out += [b - a for a, b in zip(xs, xs[1:])]
    return out


def reacciones_vt1():
    """Reacciones últimas máximas (hacia abajo) de los tijerales que apoyan en VT-1."""
    out = []
    for p in de.PORTICOS:
        if p.col1 != "VT-1":
            continue
        a = RESULTADOS[p.nombre]
        nd = a["info"]["B"][-1]
        Ru = max(a["reac"][cn][nd][1] for cn in COMBOS)
        k = float(np.linalg.norm(p.p1 - de.VIGAS["VT-1"][0]))
        out.append((p.nombre, k, Ru))
    return out


def viga_celosia(L, cargas_pt, w_unif, h, secs_cordon, secs_alma, n=None):
    """Viga de celosía simplemente apoyada (Warren con montantes). Cargas en kN (últimas)."""
    n = n or max(4, round(L / 1.05))
    m = Modelo()
    xs = [L * k / n for k in range(n + 1)]
    T = [m.nodo(x, h) for x in xs]
    Bn = [m.nodo(x, 0.0) for x in xs]
    for k in range(n):
        m.elem(T[k], T[k + 1], "CS")
        m.elem(Bn[k], Bn[k + 1], "CI")
        m.elem(Bn[k], T[k + 1], "D") if k % 2 == 0 else m.elem(T[k], Bn[k + 1], "D")
    for k in range(n + 1):
        m.elem(Bn[k], T[k], "M")
    for e in m.elems:
        e.sec = secs_cordon if e.grupo in ("CS", "CI") else secs_alma
    m.apoyos[Bn[0]] = (True, True, False)
    m.apoyos[Bn[-1]] = (False, True, False)
    cargas = {}
    for k, x in enumerate(xs):
        a = (x - xs[k - 1]) / 2 if k else 0.0
        b = (xs[k + 1] - x) / 2 if k < n else 0.0
        cargas[T[k]] = (0.0, -w_unif * (a + b), 0.0)
    for x, P in cargas_pt:
        k = min(range(n + 1), key=lambda q: abs(xs[q] - x))
        f = cargas[T[k]]
        cargas[T[k]] = (0.0, f[1] - P, 0.0)
    u, fz, reac = m.resolver(cargas)
    peor = 0.0
    det = {}
    for e, f in zip(m.elems, fz):
        Lm = m.largo(e)
        KLy = Lm * (3 if e.grupo == "CI" else 1)
        phiPn, klr = e.sec.phiPn(Lm, KLy)
        r = (f["N"] / e.sec.phiTn()) if f["N"] >= 0 else (-f["N"] / phiPn)
        det[e.grupo] = max(det.get(e.grupo, 0.0), r)
        peor = max(peor, r)
    flecha = max(abs(u[3 * q + 1]) for q in Bn) * 1000
    return dict(m=m, ratio=peor, det=det, flecha=flecha, n=n, h=h, L=L,
                R=max(abs(reac[Bn[0]][1]), abs(reac[Bn[-1]][1])))


def vt1():
    a, b = de.VIGAS["VT-1"]
    L = float(np.linalg.norm(b - a))
    pts = [(k, R) for _, k, R in reacciones_vt1()]
    wu = (1.2 * 0.25 + 1.6 * LR) * 1.5                 # correas de la esquina que apoyan en la viga
    for cord, alma in (("TC75x2.5", "TC40x2.0"), ("TC75x3.0", "TC50x2.0"), ("TC100x3.0", "TC50x2.5"),
                       ("TC100x4.0", "TC50x3.0")):
        r = viga_celosia(L, pts, wu, H_VT1, CATALOGO[cord], CATALOGO[alma])
        if r["ratio"] <= LIMITE and r["flecha"] <= L * 1000 / 360:
            break
    r.update(cordon=cord, alma=alma)
    return r


def vb1():
    a, b = de.VIGAS["VB-1"]
    L = float(np.linalg.norm(b - a))
    wu = (1.2 * 0.25 + 1.6 * LR) * 2.6                 # extremos de correas de la nave R2 junto al jirón
    for cord, alma in (("TC75x2.5", "TC40x2.0"), ("TC75x3.0", "TC50x2.0"), ("TC100x3.0", "TC50x2.5")):
        r = viga_celosia(L, [], wu, H_VB1, CATALOGO[cord], CATALOGO[alma])
        if r["ratio"] <= LIMITE and r["flecha"] <= L * 1000 / 300:
            break
    r.update(cordon=cord, alma=alma)
    return r


H_VT1 = 1.50               # peralte mínimo de VT-1 (cordón inferior a +3.10, superior siguiendo la nave R1)
H_VB1 = 0.80               # VB-1: cordones paralelos siguiendo la pendiente de la nave R2
CORREA = correa()
VT1 = vt1()
VB1 = vb1()
AMARRE = CATALOGO["TC100x3.0"]
VARILLA_ARRIOSTRE = 15.9   # mm (5/8")


def arriostre():
    """Arriostre en X: fuerza sísmica longitudinal de la nave más pesada repartida en 2 paños por línea."""
    P = sum(RESULTADOS[p.nombre]["datos"]["P_sis"] for p in de.PORTICOS if p.nave == "R2")
    V = ZUCS_R * P
    F_paño = V / 4                                      # 2 líneas × 2 paños
    ang = math.atan2(3.0, 6.0)
    T = F_paño / math.cos(ang)
    Ab = math.pi * VARILLA_ARRIOSTRE ** 2 / 4
    phiTn = 0.75 * 0.75 * FU_ANCLA * Ab / 1000
    return dict(V=V, T=T, phiTn=phiTn, ratio=T / phiTn)


ARRIOSTRE = arriostre()


# --------------------------------------------------------------------------
# Columnas de la isla en la 2.ª etapa, placas base, pernos y zapatas
# --------------------------------------------------------------------------
D_LOSA, ACABADOS, TABIQUES, L_REST = 2.40, 1.00, 1.00, 4.00    # losa colaborante e = 0.11 m (kPa)
D_TECHO_REST, LR_REST = 0.35, 0.30
A_TRIB_REST = 15.0         # m² de entrepiso y de techo por columna del borde (2.ª etapa)


def columna_isla_etapa2():
    s = SECS["COL_I"]
    R_park = max(max(-a["reac"][cn][nd][1] for cn in COMBOS for nd in a["m"].apoyos
                     if a["m"].nodos[nd][0] > 1.0) for a in RESULTADOS.values()
                 if any(a["m"].nodos[nd][0] > 1.0 for nd in a["m"].apoyos))
    Pu = A_TRIB_REST * (1.2 * (D_LOSA + ACABADOS + TABIQUES) + 1.6 * L_REST) + \
        A_TRIB_REST * (1.2 * D_TECHO_REST + 1.6 * LR_REST) + R_park
    Mu = 0.05 * Pu * 0.5 + 25.0                         # excentricidad de vigas + sismo del restaurante (estimado)
    phiPn, klr = s.phiPn(1.2 * de.NPT2, 1.0 * de.NPT2)
    ratio = Pu / phiPn + 8 / 9 * Mu / s.phiMn()
    P_serv = A_TRIB_REST * (D_LOSA + ACABADOS + TABIQUES + L_REST + D_TECHO_REST + LR_REST) + R_park / 1.45
    return dict(sec=s, Pu=Pu, Mu=Mu, phiPn=phiPn, ratio=ratio, P_serv=P_serv)


COL_ISLA_E2 = columna_isla_etapa2()


def bases():
    """Esfuerzos de diseño en las bases de columnas (máximos de todos los pórticos)."""
    out = {"COL_M": dict(Pu=0.0, Mu=0.0, Tu=0.0, Ps=0.0, Ms=0.0), "COL_I": dict(Pu=0.0, Mu=0.0, Tu=0.0, Ps=0.0, Ms=0.0)}
    for a in RESULTADOS.values():
        m = a["m"]
        for nd in m.apoyos:
            g = None
            for e in m.elems:
                if e.i == nd and e.grupo.startswith("COL"):
                    g = e.grupo
            if g is None:
                continue
            for cn in COMBOS:
                R = a["reac"][cn][nd]
                out[g]["Pu"] = max(out[g]["Pu"], R[1])
                out[g]["Tu"] = max(out[g]["Tu"], -R[1])
                out[g]["Mu"] = max(out[g]["Mu"], abs(R[2]))
            Rs = a["res"]["D"][2][nd] + a["res"]["Lr"][2][nd]
            out[g]["Ps"] = max(out[g]["Ps"], Rs[1])
            Re = a["res"]["D"][2][nd] + a["res"]["E"][2][nd] / 1.25
            out[g]["Ms"] = max(out[g]["Ms"], abs(Re[2]))
    return out


BASES = bases()


def placa_base(g):
    b = BASES[g]
    if g == "COL_M":
        N, B_, t_pl, d_perno, n_t, brazo, L_anc = 300, 300, 12.7, 15.9, 2, 0.220, 0.50
    else:
        N, B_, t_pl, d_perno, n_t, brazo, L_anc = 400, 400, 19.0, 19.05, 2, 0.300, 0.60
    Mu, Pu, Tu = b["Mu"], b["Pu"], b["Tu"]
    T_perno = max(Mu / brazo - 0.0, 0.0) / n_t + Tu / 4
    Ab = math.pi * d_perno ** 2 / 4
    phiRn = 0.75 * 0.75 * FU_ANCLA * Ab / 1000
    fp = Pu * 1000 / (N * B_) + 6 * Mu * 1e6 / (B_ * N ** 2)                 # MPa
    sec = SECS[g]
    mvol = (N - 0.95 * sec.b) / 2
    t_req = mvol * math.sqrt(2 * fp / (0.9 * FY_PL))
    return dict(N=N, B=B_, t=t_pl, t_req=t_req, perno=d_perno, n=4, T=T_perno, phiRn=phiRn,
                ratio=T_perno / phiRn, L_anc=L_anc, fp=fp, phi_aplast=0.6 * 0.85 * 21.0 * 1.5)


PLACAS = {g: placa_base(g) for g in ("COL_M", "COL_I")}


ZAP_TIPOS = {
    "Z-1": dict(B=1.00, L=1.40, h=0.50, Df=1.20, dado=0.40,
                acero='Ø 1/2" @ 0.20 m en ambos sentidos (malla inferior), recubrimiento 7.5 cm',
                acero_dado='4 Ø 5/8" + 4 Ø 1/2", estribos Ø 3/8": 1 @ 0.05, 5 @ 0.10, resto @ 0.20 m',
                uso="columnas junto a cercos, leña y esquinas (excéntrica: no invade al vecino)"),
    "Z-2": dict(B=1.50, L=1.50, h=0.60, Df=1.50, dado=0.55,
                acero='Ø 5/8" @ 0.15 m en ambos sentidos (malla inferior), recubrimiento 7.5 cm',
                acero_dado='8 Ø 3/4", estribos Ø 3/8": 1 @ 0.05, 8 @ 0.10, resto @ 0.15 m',
                uso="columnas del borde de la isla (dimensionada para el restaurante de 2 pisos)"),
    "Z-3": dict(B=1.40, L=1.40, h=0.50, Df=1.20, dado=0.40,
                acero='Ø 1/2" @ 0.175 m en ambos sentidos (malla inferior), recubrimiento 7.5 cm',
                acero_dado='8 Ø 5/8", estribos Ø 3/8": 1 @ 0.05, 5 @ 0.10, resto @ 0.20 m',
                uso="columna G1 junto al garaje (recibe la viga VT-1)"),
    "Z-4": dict(B=1.50, L=1.80, h=0.60, Df=1.50, dado=0.55,
                acero='Ø 5/8" @ 0.15 m en ambos sentidos (malla inferior), recubrimiento 7.5 cm',
                acero_dado='8 Ø 3/4", estribos Ø 3/8": 1 @ 0.05, 8 @ 0.10, resto @ 0.15 m',
                uso="columna IA1 junto a la calle lateral: excéntrica, unida a la zapata de IA2 con la viga de "
                    "cimentación VC-1 (0.30 × 0.60 m, 3 Ø 3/4\" arriba y abajo, estribos Ø 3/8\" @ 0.20 m)"),
}
TIPO_ZAPATA = {n: ("Z-4" if n == "IA1" else "Z-2" if t == "isla" else ("Z-3" if n == "G1" else "Z-1"))
               for n, _, t in de.columnas()}
ZAP = {"perimetro": ZAP_TIPOS["Z-1"]["L"], "isla": ZAP_TIPOS["Z-2"]["B"], "garaje": ZAP_TIPOS["Z-3"]["B"]}


def huella_zapata(n):
    """Polígono (u, v) de la zapata: excéntrica junto a linderos, leña y garaje; centrada en el resto."""
    from shapely import affinity
    from shapely.geometry import box as _box
    c = de.col(n)
    z = ZAP_TIPOS[TIPO_ZAPATA[n]]
    s_, d_ = de.a_dc(c)
    if n == "C1":                                           # esquina D: excéntrica en dos sentidos
        return de.DC.rect(0.0, z["B"], 0.0, z["L"])
    if n in ("C3", "C4", "C5"):
        return de.DC.rect(s_ - z["B"] / 2, s_ + z["B"] / 2, 0.0, z["L"])
    if n == "C2":                                           # frente al almacén de leña: crece hacia el pasillo
        return de.DC.rect(s_ - z["B"] / 2, s_ + z["B"] / 2, d_ - 0.20, d_ - 0.20 + z["L"])
    if n.startswith("B"):
        return _box(c[0] - z["B"] / 2, 0.0, c[0] + z["B"] / 2, z["L"])
    if n == "A1":                                           # junto al cerco del jirón
        sa = float(np.dot(c - de.BA.p0, de.BA.t))
        return de.BA.rect(sa - z["B"] / 2, sa + z["B"] / 2, 0.0, z["L"])
    if n == "G1":                                           # al norte del garaje existente (no toca su cimiento)
        return _box(c[0] - z["B"] / 2, c[1] - 0.30, c[0] + z["B"] / 2, c[1] - 0.30 + z["L"])
    if n == "IA1":                                          # junto a la calle lateral
        return de.DC.rect(0.0, z["B"], d_ - z["L"] / 2, d_ + z["L"] / 2)
    q = _box(c[0] - z["B"] / 2, c[1] - z["L"] / 2, c[0] + z["B"] / 2, c[1] + z["L"] / 2)
    return affinity.rotate(q, de.ang_col(n), origin=tuple(c))


def viga_cimentacion():
    """Eje de la viga de cimentación VC-1 (IA1 -> IA2)."""
    return [(de.col(a), de.col(b)) for a, b in CONECTADAS.items()]


def _servicio_columna(n):
    """(N, M) de servicio en la base: (D + Lr) y (D + 0.8 E), el más desfavorable para el suelo."""
    out = []
    for a in RESULTADOS.values():
        m = a["m"]
        for nd in m.apoyos:
            if not any(e.i == nd and e.col == n for e in m.elems):
                continue
            for comb in (("D", "Lr"), ("D", "E")):
                R = a["res"][comb[0]][2][nd] + (0.8 if comb[1] == "E" else 1.0) * a["res"][comb[1]][2][nd]
                out.append((float(R[1]), abs(float(R[2]))))
    extra = max(EXTRA.get(n, {"x": 0.0}).values()) / 1.45 if n in EXTRA else 0.0
    if not out:
        out = [(0.0, 0.0)]
    return [(N + extra, M) for N, M in out]


CONECTADAS = {"IA1": "IA2"}   # zapata excéntrica junto a la calle lateral + viga de cimentación VC-1


def verificar_zapatas():
    """Presión máxima en el suelo (kPa) de cada zapata con su excentricidad real (flexión biaxial)."""
    gam_c, gam_s = 24.0, 18.0
    res = {}
    for n, c, t in de.columnas():
        tp = TIPO_ZAPATA[n]
        z = ZAP_TIPOS[tp]
        pol = huella_zapata(n)
        A = pol.area
        cen = np.array(pol.centroid.coords[0])
        # ejes locales de la zapata (lados del rectángulo)
        xy = np.asarray(pol.minimum_rotated_rectangle.exterior.coords)[:4]
        e1, e2 = xy[1] - xy[0], xy[2] - xy[1]
        L1, L2 = np.linalg.norm(e1), np.linalg.norm(e2)
        u1, u2 = e1 / L1, e2 / L2
        W = A * z["h"] * gam_c + A * (z["Df"] - z["h"]) * gam_s + z["dado"] ** 2 * (z["Df"] - z["h"] + ALT_DADO) * gam_c
        casos = _servicio_columna(n)
        if t == "isla":
            casos.append((COL_ISLA_E2["P_serv"], 0.0))           # restaurante (2.ª etapa)
        qmax = 0.0
        if n in CONECTADAS:                                      # viga de cimentación: presión casi uniforme
            casos = [(max(N for N, _ in casos), 0.0)]
            u1 = u2 = np.zeros(2)
        for N, M in casos:
            Nt = N + W
            ex = abs(float(np.dot(np.asarray(c) - cen, u1))) * N / Nt + M / Nt
            ey = abs(float(np.dot(np.asarray(c) - cen, u2))) * N / Nt
            q = Nt / A * (1 + 6 * ex / L1 + 6 * ey / L2)
            if 6 * ex / L1 + 6 * ey / L2 > 1.0:                  # fuera del núcleo: presión triangular (aprox.)
                q = 2 * Nt / (3 * max(L2, 0.1) * max(L1 / 2 - ex, 0.05)) * (1 + 6 * ey / L2)
            qmax = max(qmax, q * (1.10 if n in CONECTADAS else 1.0))
        res[n] = dict(tipo=tp, q=qmax, ok=qmax <= Q_ADM, W=W, area=A)
    return res


Q_ZAP = verificar_zapatas()


def zapatas():
    out = {}
    for tp, z in ZAP_TIPOS.items():
        cols = [n for n in TIPO_ZAPATA if TIPO_ZAPATA[n] == tp]
        out[tp] = dict(z, n=len(cols), cols=cols, q=max(Q_ZAP[n]["q"] for n in cols))
    out["Z-2"]["P"] = out["Z-4"]["P"] = COL_ISLA_E2["P_serv"]
    return out


ZAPATAS = zapatas()


KG_VAR = {'3/8"': 0.560, '1/2"': 0.994, '5/8"': 1.552, '3/4"': 2.235}     # kg/m de acero corrugado A615
_ACERO_ZAP = {"Z-1": ('1/2"', 0.20), "Z-2": ('5/8"', 0.15), "Z-3": ('1/2"', 0.175), "Z-4": ('5/8"', 0.15)}
_ACERO_DADO = {"Z-1": [('5/8"', 4), ('1/2"', 4)], "Z-2": [('3/4"', 8)], "Z-3": [('5/8"', 8)], "Z-4": [('3/4"', 8)]}
REC_ZAP, GANCHO = 0.075, 0.20


def armadura_cimentacion():
    """Despiece de acero corrugado por diámetro (m) de zapatas, dados y VC-1."""
    ml = {k: 0.0 for k in KG_VAR}
    piezas = []
    for n, _, _ in de.columnas():
        tp = TIPO_ZAPATA[n]
        z = ZAP_TIPOS[tp]
        B, L = z["B"], z["L"]
        d, sep = _ACERO_ZAP[tp]
        n1 = int((B - 2 * REC_ZAP) / sep) + 1
        n2 = int((L - 2 * REC_ZAP) / sep) + 1
        l1 = L - 2 * REC_ZAP + 2 * GANCHO
        l2 = B - 2 * REC_ZAP + 2 * GANCHO
        ml[d] += n1 * l1 + n2 * l2
        hd = z["Df"] - z["h"] + ALT_DADO
        for dd, k in _ACERO_DADO[tp]:
            ml[dd] += k * (hd + z["h"] - REC_ZAP - 0.05 + 0.30)
        ne = int(hd / 0.15) + 3
        ml['3/8"'] += ne * (4 * (z["dado"] - 0.08) + 0.25)
        piezas.append((n, tp, d, n1, l1, n2, l2))
    for a_, b_ in viga_cimentacion():
        Lv = float(np.linalg.norm(b_ - a_)) - 1.5
        ml['3/4"'] += 6 * (Lv + 2 * 0.60)
        ml['3/8"'] += (int(Lv / 0.20) + 1) * (2 * (0.22 + 0.52) + 0.25)
    kg = {k: v * KG_VAR[k] for k, v in ml.items()}
    return dict(ml=ml, kg=kg, total=sum(kg.values()), piezas=piezas)


ARMADURA = armadura_cimentacion()


def concreto():
    """Metrado de cimentación (m³, kg de acero, m² de encofrado)."""
    v_zap = v_dado = v_sol = enc = 0.0
    kg = 0.0
    for n, _, _ in de.columnas():
        z = ZAP_TIPOS[TIPO_ZAPATA[n]]
        A = huella_zapata(n).area
        v_zap += A * z["h"]
        v_sol += A * 0.10
        hd = z["Df"] - z["h"] + ALT_DADO
        v_dado += z["dado"] ** 2 * hd
        enc += 4 * z["dado"] * hd
        kg += A * z["h"] * (55 if TIPO_ZAPATA[n] in ("Z-2", "Z-4") else 45) + z["dado"] ** 2 * hd * 160
    exc = sum((huella_zapata(n).buffer(0.30, join_style=2).area) * ZAP_TIPOS[TIPO_ZAPATA[n]]["Df"]
              for n, _, _ in de.columnas())
    for a, b in viga_cimentacion():                         # VC-1 0.30 × 0.60
        Lv = float(np.linalg.norm(b - a)) - 1.5
        v_zap += 0.30 * 0.60 * Lv
        kg += 0.30 * 0.60 * Lv * 130
        enc += 2 * 0.60 * Lv
        exc += 0.90 * 1.10 * Lv
    kg = ARMADURA["total"] * 1.05                           # despiece + 5 % de traslapes y desperdicio
    return dict(zapatas=v_zap, dados=v_dado, solado=v_sol, encofrado=enc, acero_kg=kg, excavacion=exc)


CONCRETO = concreto()


# --------------------------------------------------------------------------
# Metrado y lista de materiales
# --------------------------------------------------------------------------
def diagonales_techo(pa, pb):
    """Diagonales (en planta) del arriostre de techo en X entre dos pórticos, en paños de ≈45°."""
    A_, B_ = de.portico(pa), de.portico(pb)
    sep = float(np.linalg.norm(A_.p0 - B_.p0))
    L = min(A_.L, B_.L)
    k = max(1, round(L / sep))
    out = []
    for i in range(k):
        a0 = A_.p0 + (A_.p1 - A_.p0) * (i / k) * (L / A_.L)
        a1 = A_.p0 + (A_.p1 - A_.p0) * ((i + 1) / k) * (L / A_.L)
        b0 = B_.p0 + (B_.p1 - B_.p0) * (i / k) * (L / B_.L)
        b1 = B_.p0 + (B_.p1 - B_.p0) * ((i + 1) / k) * (L / B_.L)
        out += [(a0, b1), (a1, b0)]
    return out


def _barras(ml):
    return math.ceil(ml * 1.05 / 6.0)


def metrado_detallado():
    """Piezas por tipo de tubo (ml), planchas, pernos, varillas, pintura, cobertura y accesorios."""
    ml = {}

    def add(sec, L):
        ml[sec.nombre] = ml.get(sec.nombre, 0.0) + L

    tij = {}
    for p in de.PORTICOS:
        a = RESULTADOS[p.nombre]
        m = a["m"]
        for e in m.elems:
            L = m.largo(e)
            add(e.sec, L)
            if not e.grupo.startswith("COL"):
                tij[p.tipo] = tij.get(p.tipo, set()) | {p.nombre}
    # columna IE (esquina, solo VT-1), prolongación de amarres
    alt_isla = de.altura_techo(de.D_COL_ISLA) - ALT_DADO
    add(SECS["COL_I"], alt_isla)
    # correas
    L_corr = sum(l.length for _, l in de.correas()) * 1.03
    add(CORREA["sec"], L_corr)
    # VT-1 y VB-1
    for viga in (VT1, VB1):
        for e in viga["m"].elems:
            add(CATALOGO[viga["cordon"]] if e.grupo in ("CS", "CI") else CATALOGO[viga["alma"]], viga["m"].largo(e))
    # vigas de amarre
    L_am = 0.0
    for linea in de.AMARRES:
        pts = [de.col(n) for n in linea]
        L_am += sum(float(np.linalg.norm(b - a)) for a, b in zip(pts, pts[1:]))
    add(AMARRE, L_am)
    # riostras del cordón inferior (ángulos) y arriostres de varilla
    n_riostras = sum(max(1, a["info"]["n"] // RIOSTRA_CI) for a in RESULTADOS.values())
    L_ang = n_riostras * 2 * 1.25
    L_var = 0.0
    for c0, c1 in de.ARRIOSTRES_V:
        Lb = float(np.linalg.norm(de.col(c1) - de.col(c0)))
        L_var += 2 * math.hypot(Lb, 3.0)
    for p0, p1 in de.ARRIOSTRES_T:
        for q0, q1 in diagonales_techo(p0, p1):
            L_var += float(np.linalg.norm(np.asarray(q1) - np.asarray(q0)))
    kg_tubos = {k: v * CATALOGO[k].kg_m for k, v in ml.items()}
    # planchas (kg): bases, cartelas, conexiones tijeral-columna, empalmes
    n_m = sum(1 for _, _, t in de.columnas() if t != "isla")
    n_i = sum(1 for _, _, t in de.columnas() if t == "isla")
    pm, pi = PLACAS["COL_M"], PLACAS["COL_I"]
    kg_pl = n_m * (pm["N"] * pm["B"] * pm["t"] * 1e-9 * KG_M3 + 2 * 0.15 * 0.15 * 0.0095 * KG_M3)
    kg_pl += n_i * (pi["N"] * pi["B"] * pi["t"] * 1e-9 * KG_M3 + 4 * 0.20 * 0.15 * 0.0095 * KG_M3 +
                    0.25 * 0.25 * 0.0127 * KG_M3)                    # tapa con agujeros para el empalme
    kg_pl += len(de.PORTICOS) * 2 * 2 * 0.20 * 0.25 * 0.0095 * KG_M3      # cartelas de unión tijeral-columna
    kg_pl += 2 * 6 * 0.20 * 0.20 * 0.0095 * KG_M3                          # apoyos en VT-1 y VB-1
    kg_ang = L_ang * 2.42                                                  # L 1½"×1½"×1/8"
    kg_var = L_var * 1.56                                                  # Ø 5/8"
    n_col = n_m + n_i
    pernos_anc = {"Ø 5/8\" × 0.50 m (F1554 Gr. 36), con tuerca y arandela": n_m * 4,
                  "Ø 3/4\" × 0.60 m (F1554 Gr. 36), con tuerca y arandela": n_i * 4}
    pernos_con = len(de.PORTICOS) * 2 * 4 + 6 * 4                         # A325 Ø 5/8" × 2"
    templadores = len(de.ARRIOSTRES_V) * 2 + sum(len(diagonales_techo(a, b)) for a, b in de.ARRIOSTRES_T)
    kg_estr = sum(kg_tubos.values()) + kg_pl + kg_ang + kg_var
    area_pint = sum(v * CATALOGO[k].perimetro for k, v in ml.items()) + kg_pl / KG_M3 / 0.0095 * 2 + L_ang * 0.076
    # cobertura y accesorios
    area_techo = (de.TECHO_R1.area + de.TECHO_R2.area) * math.sqrt(1 + de.PENDIENTE ** 2)
    area_cob = area_techo * 1.10                                           # traslapes
    canaleta = 23.8 + 29.4
    bajantes = sum(1 for n, _, t in de.columnas() if n[0] in "CB") * (de.TECHO_BAJO + 0.3)
    return dict(ml=ml, kg_tubos=kg_tubos, kg_pl=kg_pl, kg_ang=kg_ang, L_ang=L_ang, kg_var=kg_var, L_var=L_var,
                pernos_anc=pernos_anc, pernos_con=pernos_con, templadores=templadores, kg_estr=kg_estr,
                area_pint=area_pint, area_techo=area_techo, area_cob=area_cob, canaleta=canaleta,
                bajantes=bajantes, n_col=n_col, n_m=n_m, n_i=n_i, L_corr=L_corr, L_am=L_am, tij=tij,
                n_riostras=n_riostras)


MET = metrado_detallado()
ACERO_KG = MET["kg_estr"]

# precios referenciales (S/ con IGV, puesto en Mendoza; validar con 3 cotizaciones)
PRECIO = dict(tubo_nac=5.40, tubo_imp=6.30, plancha=5.20, angulo=5.00, varilla=4.60,   # S/ por kg de material
              fab_montaje=4.80,                                                      # S/ por kg (taller + montaje)
              pintura_m2=14.0, perno58=9.0, perno34=16.0, perno_a325=4.5, templador=18.0,
              soldadura_kg=22.0, tr4_m2=38.0, canaleta_ml=85.0, bajante_ml=28.0, cumbrera_ml=35.0)


def lista_materiales():
    M = MET
    filas = []
    for nombre, L in sorted(M["ml"].items(), key=lambda kv: -CATALOGO[kv[0]].b):
        s = CATALOGO[nombre]
        kg = L * s.kg_m
        pu = PRECIO["tubo_imp"] if s.importado else PRECIO["tubo_nac"]
        filas.append(("Tubos", s.txt + (" - importado (Lima)" if s.importado else ""), "barra 6 m", _barras(L),
                      round(kg * 1.05, 1), pu * s.kg_m * 6.0, "ASTM A500"))
    filas.append(("Planchas", "Planchas base, cartelas, tapas y conexiones (A36: 1/2\", 3/4\", 3/8\")", "kg",
                  round(M["kg_pl"] * 1.10, 0), round(M["kg_pl"] * 1.10, 1), PRECIO["plancha"], "ASTM A36"))
    filas.append(("Perfiles", "Ángulo L 1½\"×1½\"×1/8\" (riostras del cordón inferior)", "barra 6 m",
                  _barras(M["L_ang"]), round(M["kg_ang"] * 1.05, 1), PRECIO["angulo"] * 2.42 * 6, "ASTM A36"))
    filas.append(("Perfiles", "Varilla lisa Ø 5/8\" roscada en extremos (arriostres en X)", "barra 6 m",
                  _barras(M["L_var"]), round(M["kg_var"] * 1.05, 1), PRECIO["varilla"] * 1.56 * 6, "ASTM A36"))
    for txt, n in M["pernos_anc"].items():
        filas.append(("Pernos", "Perno de anclaje " + txt, "und", n, 0.0,
                      PRECIO["perno58"] if "5/8" in txt else PRECIO["perno34"], "ASTM F1554"))
    filas.append(("Pernos", "Perno A325 Ø 5/8\" × 2\" con tuerca y arandela (uniones de obra)", "und",
                  M["pernos_con"], 0.0, PRECIO["perno_a325"], "ASTM A325"))
    filas.append(("Pernos", "Templador (tensor) Ø 5/8\" para arriostres", "und", M["templadores"], 0.0,
                  PRECIO["templador"], "-"))
    kg_sold = 0.025 * M["kg_estr"]
    filas.append(("Soldadura", "Electrodo E7018 Ø 1/8\" (estructural) y E6011 (raíz)", "kg", round(kg_sold, 0), 0.0,
                  PRECIO["soldadura_kg"], "AWS A5.1"))
    gal_base = M["area_pint"] * 2 / 18.0
    gal_acab = M["area_pint"] * 1 / 20.0
    filas.append(("Pintura", "Base epóxica anticorrosiva (2 capas, 3 mils c/u)", "galón", math.ceil(gal_base), 0.0,
                  95.0, "SSPC"))
    filas.append(("Pintura", "Esmalte poliuretano de acabado (1 capa, 2 mils)", "galón", math.ceil(gal_acab), 0.0,
                  110.0, "SSPC"))
    filas.append(("Pintura", "Diluyente epóxico y lijas / escobillado SSPC-SP3", "glb", 1, 0.0, 450.0, "-"))
    n_pl = math.ceil(M["area_cob"] / 1.00 / 7.0)
    filas.append(("Cobertura", "Calamina TR-4 aluzinc prepintada e = 0.40 mm (ancho útil 1.00 m), a medida", "m²",
                  round(M["area_cob"] * 0.875, 0), 0.0, PRECIO["tr4_m2"], "-"))
    filas.append(("Cobertura", "Plancha traslúcida TR-4 de policarbonato (1 de cada 8)", "m²",
                  round(M["area_cob"] * 0.125, 0), 0.0, 55.0, "-"))
    filas.append(("Cobertura", "Tornillo autoperforante 1/4\"-14 × 2½\" con arandela de neopreno", "und",
                  math.ceil(M["area_cob"] * 6), 0.0, 0.55, "-"))
    filas.append(("Cobertura", "Tapajuntas / cumbrera de plancha prepintada (borde alto y escalón en VT-1)", "ml",
                  round(13.5 * 2 + 9.5 + 20.0, 0), 0.0, PRECIO["cumbrera_ml"], "-"))
    filas.append(("Drenaje", "Canaleta de plancha galvanizada e = 0.6 mm (desarrollo 0.80 m) con soportes", "ml",
                  round(M["canaleta"], 0), 0.0, PRECIO["canaleta_ml"], "-"))
    filas.append(("Drenaje", "Bajante PVC SAP Ø 4\" con abrazaderas y codos", "ml", round(M["bajantes"], 0), 0.0,
                  PRECIO["bajante_ml"], "NTP 399.003"))
    return filas, n_pl


LISTA, N_PLANCHAS = lista_materiales()


def costo_estructura():
    """Costo referencial de la estructura metálica + cobertura (S/ con IGV)."""
    mat = sum(f[3] * f[5] for f in LISTA)
    mano = PRECIO["fab_montaje"] * ACERO_KG
    pint = PRECIO["pintura_m2"] * MET["area_pint"]
    cob_inst = 9.0 * MET["area_cob"]
    return dict(materiales=mat, mano_obra=mano, pintura_mo=pint, cobertura_mo=cob_inst,
                total=mat + mano + pint + cob_inst)


COSTO = costo_estructura()


# --------------------------------------------------------------------------
# Resúmenes para láminas y memoria
# --------------------------------------------------------------------------
def nombre(g):
    return SECS[g].txt


def resumen():
    t = SECS
    c = CORREA
    d_max = max(a["deriva"] for a in RESULTADOS.values())
    return [
        ("Cargas (E.020)", f"muerta {Q_COB + Q_INST:.2f} kPa + peso propio; viva de techo {LR:.2f} kPa; viento "
                           f"{V_VIENTO:.0f} km/h: succión {W_UP:.2f} kPa, presión {W_DOWN:.2f} kPa"),
        ("Sismo (E.030)", f"Z = {SISMO['Z']:.2f} (zona 3, verificar), U = 1.0, C = 2.5, S = {SISMO['S']:.2f} (S2), "
                          f"R = {SISMO['R']:.0f}: ZUCS/R = {ZUCS_R:.3f}"),
        ("Tijerales", f"cordones {t['CS'].txt} (uso {USO['CS'] * 100:.0f} % / {USO['CI'] * 100:.0f} %); montantes "
                      f"{t['M'].txt}; diagonales {t['D'].txt}"),
        ("Correas", f"{c['sec'].txt} @ {c['sep']:.2f} m, luz ≤ {c['luz']:.2f} m (uso {c['ratio'] * 100:.0f} %, "
                    f"flecha {c['flecha']:.0f} ≤ {c['lim']:.0f} mm)"),
        ("Columnas junto a muros", "; ".join(f"{tp} {CATALOGO[sn].txt} ({', '.join(cs)})" for tp, sn, cs in tipos_columna()
                                             if tp.startswith("CM")) + f" - empotradas (uso máx. {USO['COL_M'] * 100:.0f} %)"),
        ("Columnas de la isla", f"{t['COL_I'].txt}: etapa 1 uso {USO['COL_I'] * 100:.0f} %; con el restaurante "
                                f"Pu = {COL_ISLA_E2['Pu']:.0f} kN (uso {COL_ISLA_E2['ratio'] * 100:.0f} %)"),
        ("Viga VT-1", f"celosía h ≥ {H_VT1:.2f} m, cordones {CATALOGO[VT1['cordon']].txt}, alma "
                      f"{CATALOGO[VT1['alma']].txt} (uso {VT1['ratio'] * 100:.0f} %)"),
        ("Viga VB-1", f"celosía h = {H_VB1:.2f} m, cordones {CATALOGO[VB1['cordon']].txt} (uso {VB1['ratio'] * 100:.0f} %)"),
        ("Deriva sísmica", f"{d_max:.4f} ≤ {DERIVA_MAX:.3f} (E.030)"),
        ("Arriostres", f"varilla lisa Ø 5/8\" con templador (uso {ARRIOSTRE['ratio'] * 100:.0f} %)"),
        ("Zapatas", f"Z-1 {ZAPATAS['Z-1']['B']:.2f}×{ZAPATAS['Z-1']['L']:.2f} excéntrica; Z-2 "
                    f"{ZAPATAS['Z-2']['B']:.2f}×{ZAPATAS['Z-2']['B']:.2f} (isla, 2 pisos); Z-3 "
                    f"{ZAPATAS['Z-3']['B']:.2f}×{ZAPATAS['Z-3']['L']:.2f}; Z-4 "
                    f"{ZAPATAS['Z-4']['B']:.2f}×{ZAPATAS['Z-4']['L']:.2f} + VC-1; q máx. "
                    f"{max(z['q'] for z in ZAPATAS.values()) / 100:.2f} kg/cm² (adm. supuesta {Q_ADM / 100:.1f})"),
        ("Acero estructural", f"{ACERO_KG:,.0f} kg ({ACERO_KG / (de.TECHO_R1.area + de.TECHO_R2.area):.1f} kg/m² de techo)"),
    ]


def metrado():
    """Compatibilidad: (descripción, cantidad, unidad, kg) por elemento."""
    M = MET
    filas = []
    kg_tij = 0.0
    kg_col_m = kg_col_i = 0.0
    for p in de.PORTICOS:
        a = RESULTADOS[p.nombre]
        for e in a["m"].elems:
            kg = a["m"].largo(e) * e.sec.kg_m
            if e.grupo == "COL_M":
                kg_col_m += kg
            elif e.grupo == "COL_I":
                kg_col_i += kg
            else:
                kg_tij += kg
    kg_col_i += (de.altura_techo(de.D_COL_ISLA) - ALT_DADO) * SECS["COL_I"].kg_m
    filas.append((f"Tijerales TJ-1 a TJ-5 ({len(de.PORTICOS)} pórticos)", len(de.PORTICOS), "und", kg_tij))
    filas.append((f"Columnas junto a muros {SECS['COL_M'].txt.replace('Tubo cuadrado ', '')}", M["n_m"], "und",
                  kg_col_m))
    filas.append((f"Columnas de la isla {SECS['COL_I'].txt.replace('Tubo cuadrado ', '')}", M["n_i"], "und", kg_col_i))
    filas.append((f"Correas {CORREA['sec'].txt.replace('Tubo rectangular ', '')}", round(M["L_corr"]), "ml",
                  M["L_corr"] * CORREA["sec"].kg_m))
    kg_vt = sum(VT1["m"].largo(e) * (CATALOGO[VT1["cordon"]] if e.grupo in ("CS", "CI") else
                                     CATALOGO[VT1["alma"]]).kg_m for e in VT1["m"].elems)
    kg_vb = sum(VB1["m"].largo(e) * (CATALOGO[VB1["cordon"]] if e.grupo in ("CS", "CI") else
                                     CATALOGO[VB1["alma"]]).kg_m for e in VB1["m"].elems)
    filas.append(("Vigas de celosía VT-1 y VB-1", 2, "und", kg_vt + kg_vb))
    filas.append((f"Vigas de amarre {AMARRE.txt.replace('Tubo cuadrado ', '')}", round(M["L_am"]), "ml",
                  M["L_am"] * AMARRE.kg_m))
    filas.append(("Arriostres Ø 5/8\" y riostras L 1½\"", 1, "glb", M["kg_var"] + M["kg_ang"]))
    filas.append(("Planchas base, cartelas y conexiones", 1, "glb", M["kg_pl"]))
    return filas


METRADO = metrado()
SEP_TIJ = 6.00             # separación máxima de pórticos (compatibilidad con textos)


if __name__ == "__main__":
    print("Elección:", ELECCION)
    print("Uso:", {k: round(v, 2) for k, v in USO.items()})
    for p in de.PORTICOS:
        a = RESULTADOS[p.nombre]
        print(p.nombre, p.tipo, f"L={p.L:.2f} B={a['datos']['B']:.2f} V={a['datos']['V']:.1f} kN "
              f"Wh={a['datos']['Wh']:.1f} deriva={a['deriva']:.4f} δ={a['delta'] * 1000:.1f} mm h={a['h_col']:.2f}")
        g = {}
        for e, r in zip(a["m"].elems, a["env"]):
            gg = g.setdefault(e.grupo, [0, 0, 0])
            gg[0] = max(gg[0], r["Nt"])
            gg[1] = max(gg[1], r["Nc"])
            gg[2] = max(gg[2], r["M"])
        print("   ", {k: tuple(round(x, 1) for x in v) for k, v in g.items()})
    print("Correa", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in CORREA.items() if k != "sec"})
    print("VT-1", VT1["cordon"], VT1["alma"], round(VT1["ratio"], 2), round(VT1["flecha"], 1), "mm", reacciones_vt1())
    print("VB-1", VB1["cordon"], VB1["alma"], round(VB1["ratio"], 2), round(VB1["flecha"], 1), "mm")
    print("Arriostre", {k: round(v, 2) for k, v in ARRIOSTRE.items()})
    print("Col isla E2", {k: (round(v, 1) if isinstance(v, float) else v) for k, v in COL_ISLA_E2.items() if k != "sec"})
    print("Bases", {g: {k: round(v, 1) for k, v in b.items()} for g, b in BASES.items()})
    print("Placas", {g: {k: (round(v, 2) if isinstance(v, float) else v) for k, v in p.items()} for g, p in PLACAS.items()})
    print("Zapatas", {k: (z["n"], round(z["q"], 1)) for k, z in ZAPATAS.items()})
    print("q por columna", {n: (r["tipo"], round(r["q"], 1)) for n, r in Q_ZAP.items()})
    print("Concreto", {k: round(v, 2) for k, v in CONCRETO.items()})
    for k, v in resumen():
        print(f"{k:24s} {v}")
    print("kg por tubo", {k: round(v) for k, v in MET["kg_tubos"].items()})
    print("ACERO", round(ACERO_KG), "kg; área pintura", round(MET["area_pint"]), "m²; cobertura", round(MET["area_cob"]), "m²")
    for f in LISTA:
        print(f)
    print("COSTO", {k: round(v) for k, v in COSTO.items()})
