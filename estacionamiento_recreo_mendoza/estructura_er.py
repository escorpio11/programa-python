"""
Predimensionamiento de la estructura metálica (LRFD, RNE E.020 / E.030 / E.090) y metrado de acero.

- Naves perimetrales R1 y R2: tijerales a una agua de tubo LAC cada 3.00 m sobre vigas de borde W,
  columnas HSS empotradas en zapatas aisladas; correas C; cobertura termoacústica.
- Viga de transferencia VT-1 en la esquina del giro.
- Isla central: columnas HSS y zapatas dimensionadas desde la etapa 1 para el restaurante de 2 pisos
  (entrepiso de losa colaborante en la etapa 2) y techo a dos aguas definitivo.
"""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import LineString

import diseno_er as de

# --------------------------------------------------------------------------
# Cargas (kPa)
# --------------------------------------------------------------------------
D_COB = 0.12          # cobertura termoacústica
D_ESTR = 0.18         # correas, tijerales y arriostres
LR = 0.30             # techo liviano (E.020)
VIENTO = 0.35         # succión de diseño en techos abiertos (V = 75 km/h, C ≈ 1.2)
WU = 1.2 * (D_COB + D_ESTR) + 1.6 * LR
WU_SUCCION = 0.9 * (D_COB + D_ESTR) - 1.3 * VIENTO
SEP_TIJ = 3.00        # separación de tijerales
SEP_CORREAS = 1.10
LUZ_TIJ = de.D_PAS[1] + 0.25 - de.D_COL_MURO       # ≈ 13.0 m entre ejes de vigas de borde
FY_LAC, FY_W, FY_HSS = 250.0, 345.0, 317.0
Q_ADM = 100.0         # kPa (1.0 kg/cm²) supuesta: confirmar con estudio de mecánica de suelos
# restaurante (etapa 2) sobre la isla
D_LOSA, TABIQUES, L_REST = 3.55, 0.50, 4.00
D_TECHO_ISLA, LR_ISLA = 0.40, 0.30


def tijeral():
    w = WU * SEP_TIJ
    Mu = w * LUZ_TIJ ** 2 / 8
    h_med = (de.TECHO_BAJO - de.CORDON_INF + (de.TECHO_BAJO + de.PENDIENTE * LUZ_TIJ - de.CORDON_INF)) / 2
    F = Mu / max(h_med * 0.85, 0.5)                # fuerza en cordones (kN)
    A_cordon = 864.0                                # tubo LAC 100 × 50 × 3 mm
    r_min = 20.0
    lam = 1000.0 / r_min
    Fe = math.pi ** 2 * 200000 / lam ** 2
    Fcr = (0.658 ** (FY_LAC / Fe)) * FY_LAC
    phiPn = 0.9 * Fcr * A_cordon / 1000
    R = w * LUZ_TIJ / 2
    return dict(Mu=Mu, F=F, phiPn=phiPn, ratio=F / phiPn, R=R, h_med=h_med,
                cordon="tubo LAC 100 × 50 × 3 mm", diagonal="tubo LAC 50 × 50 × 2 mm")


def correa():
    w = WU * SEP_CORREAS
    Mu = w * SEP_TIJ ** 2 / 8
    Sx = 8.5e3                                      # C 100 × 50 × 15 × 2.0 mm (mm³)
    phiMn = 0.9 * FY_LAC * Sx / 1e6
    return dict(Mu=Mu, phiMn=phiMn, ratio=Mu / phiMn, seccion="C 100 × 50 × 15 × 2.0 mm")


def viga_borde(L=6.9):
    w = tijeral()["R"] / SEP_TIJ                    # reacciones de tijerales repartidas
    Mu = w * L ** 2 / 8
    phiMn = 0.9 * FY_W * 223e3 / 1e6               # W8x15 (Zx = 13.6 in³)
    flecha = 5 * (w / 1.45) * (L * 1000) ** 4 / (384 * 200000 * 48.0 * 25.4 ** 4)   # Ix = 48 in⁴
    return dict(Mu=Mu, phiMn=phiMn, ratio=Mu / phiMn, flecha=flecha, lim=L * 1000 / 240, seccion="W8x15")


def viga_transferencia():
    L = float(np.linalg.norm(de.COL_GARAJE - (de.ESQ_ISLA + np.array([-0.3, 0.3]))))
    w = 2 * tijeral()["R"] / SEP_TIJ                # recibe tijerales de R1 y R2
    Mu = w * L ** 2 / 8
    phiMn = 0.9 * FY_W * 659e3 / 1e6               # W14x26 (Zx = 40.2 in³)
    return dict(L=L, Mu=Mu, phiMn=phiMn, ratio=Mu / phiMn, R=w * L / 2, seccion="W14x26")


def columna_perimetro():
    H = de.TECHO_BAJO
    Pu = tijeral()["R"] * 2.0
    W_trib = (D_COB + D_ESTR) * 6.0 * 6.5
    V = 0.187 * W_trib + VIENTO * 0.6 * 6.0 * 0.5   # sismo (coef. del lado seguro) o viento en el canto
    Mu = V * H
    phiMn = 0.9 * FY_HSS * 11.2 * 25.4 ** 3 / 1e6 * 1.0   # HSS 6x6x1/4 (Z ≈ 11.2 in³ ×... aprox.)
    return dict(Pu=Pu, Mu=Mu, phiMn=phiMn, ratio=Pu / 600 + 8 / 9 * Mu / phiMn, seccion="HSS 6x6x1/4", H=H)


def columna_isla():
    A_trib = 6.0 * 5.7
    Pu = A_trib * (1.2 * (D_LOSA + TABIQUES) + 1.6 * L_REST) + A_trib * (1.2 * D_TECHO_ISLA + 1.6 * LR_ISLA)
    Pu += tijeral()["R"] * 2
    phiPn = 1118.0                                  # HSS 8x8x1/4, KL = 3.6 m (cálculo de la pollería)
    return dict(Pu=Pu, phiPn=phiPn, ratio=Pu / phiPn, seccion="HSS 8x8x1/4", A_trib=A_trib)


def zapata(P_serv, M=0.0):
    A_req = P_serv * 1.10 / Q_ADM
    lado = max(1.20, math.ceil(math.sqrt(A_req) * 10) / 10)
    if M:
        while P_serv / lado ** 2 + 6 * M / lado ** 3 > Q_ADM:
            lado += 0.1
    return round(lado, 2)


TIJERAL = tijeral()
CORREA = correa()
VIGA_BORDE = viga_borde()
VT1 = viga_transferencia()
COL_PER = columna_perimetro()
COL_ISLA = columna_isla()
P_PER = TIJERAL["R"] * 2 / 1.45
P_ISLA = COL_ISLA["Pu"] / 1.45
ZAP = {"perimetro": zapata(P_PER + 8.0, M=COL_PER["Mu"] / 1.45), "isla": zapata(P_ISLA + 12.0),
       "garaje": zapata(VT1["R"] / 1.45 + 8.0, M=COL_PER["Mu"] / 1.45)}


# --------------------------------------------------------------------------
# Metrado de acero (kg)
# --------------------------------------------------------------------------
def n_tijerales():
    s0, s1 = de.S_COL_ISLA_A[0], de.S_VT1_FIN
    nR1 = int(math.floor((s1 - s0) / SEP_TIJ)) + 1
    u0, u1 = de.U_R2_EXTREMO if hasattr(de, "U_R2_EXTREMO") else 4.3, de.COL_GARAJE[0]
    nR2 = int(math.floor((u1 - u0) / SEP_TIJ)) + 1
    return nR1, nR2


def metrado():
    nR1, nR2 = n_tijerales()
    area_R = de.TECHO_R1.area + de.TECHO_R2.area
    L_tij = LUZ_TIJ + 0.6
    kg_tij = (2 * L_tij * 6.71 + 1.4 * L_tij * 2.95) * (nR1 + nR2)
    cols = de.columnas()
    n_per = sum(1 for c in cols if c[2] in ("muro", "garaje"))
    n_isla = sum(1 for c in cols if c[2] == "isla") + len(de.columnas_isla_interiores())
    L_bordes = (de.S_COL_MURO_CD[-1] - de.S_COL_MURO_CD[0]) + (de.U_COL_MURO_BC[-1] - de.U_COL_MURO_BC[0]) + \
        (de.S_ESQ - de.S_COL_ISLA_A[0]) + (de.ESQ_ISLA[0] - de.U_COL_ISLA_B[0])
    area_isla = de.TECHO_ISLA.area
    filas = [
        ("Tijerales a una agua (tubo LAC 100×50×3 y 50×50×2), cada 3.00 m", nR1 + nR2, "und", kg_tij),
        ("Correas C 100×50×15×2.0 mm @ 1.10 m", round(area_R / SEP_CORREAS), "ml", area_R / SEP_CORREAS * 3.2),
        ("Vigas de borde W8x15 (muros y borde de la isla)", round(L_bordes, 1), "ml", L_bordes * 22.3),
        ("Viga de transferencia VT-1 W14x26", round(VT1["L"], 1), "ml", VT1["L"] * 38.7),
        ("Columnas perimetrales HSS 6x6x1/4 (h = 3.6 m)", n_per, "und", n_per * 4.1 * 28.3),
        ("Columnas de la isla HSS 8x8x1/4 (h = 7.2 m, para 2 pisos)", n_isla, "und", n_isla * 7.6 * 38.4),
        ("Techo de la isla: vigas W8x13, correas y arriostres", round(area_isla, 1), "m²", area_isla * 17.0),
        ("Arriostres en X y tensores (naves e isla)", 1, "glb", 650.0),
    ]
    tot = sum(f[3] for f in filas)
    filas.append(("Planchas base, cartelas y pernos (8 %)", 1, "glb", 0.08 * tot))
    return filas, tot * 1.08


METRADO, ACERO_KG = metrado()


def resumen():
    t, c, vb, vt, cp, ci = TIJERAL, CORREA, VIGA_BORDE, VT1, COL_PER, COL_ISLA
    return [
        ("Cargas", f"D = {D_COB + D_ESTR:.2f} kPa, Lr = {LR:.2f} kPa, succión de viento {VIENTO:.2f} kPa; "
                   f"wu = {WU:.2f} kPa"),
        ("Tijerales", f"luz {LUZ_TIJ:.1f} m cada {SEP_TIJ:.2f} m; cordones {t['cordon']}, diagonales {t['diagonal']}; "
                      f"F = {t['F']:.0f} kN ≤ φPn = {t['phiPn']:.0f} kN"),
        ("Correas", f"{c['seccion']} @ {SEP_CORREAS:.2f} m (uso {c['ratio'] * 100:.0f} %)"),
        ("Vigas de borde", f"{vb['seccion']} en luces ≤ 6.90 m (uso {vb['ratio'] * 100:.0f} %, flecha "
                           f"{vb['flecha']:.0f} mm ≤ {vb['lim']:.0f})"),
        ("Viga VT-1", f"{vt['seccion']}, L = {vt['L']:.1f} m (uso {vt['ratio'] * 100:.0f} %)"),
        ("Columnas perimetrales", f"{cp['seccion']}, h = {cp['H']:.2f} m, empotradas (interacción {cp['ratio']:.2f})"),
        ("Columnas de la isla", f"{ci['seccion']} para 2 pisos: Pu = {ci['Pu']:.0f} kN ≤ φPn = {ci['phiPn']:.0f} kN"),
        ("Zapatas", f"perímetro {ZAP['perimetro']:.1f} m, isla {ZAP['isla']:.1f} m, VT-1 {ZAP['garaje']:.1f} m "
                    f"(q adm supuesta {Q_ADM / 100:.1f} kg/cm²)"),
        ("Acero estructural", f"{ACERO_KG:,.0f} kg"),
    ]


if __name__ == "__main__":
    for k, v in resumen():
        print(f"{k:22s} {v}")
    print(n_tijerales())
    for f in METRADO:
        print(f)
