# -*- coding: utf-8 -*-
"""Verificación de las lunas de la azotea con las normas peruanas E.020 (cargas) y E.040 (vidrio, 2025).

    python3 verificacion_lunas.py   ->  imprime cada comprobación y termina con error si algo no cumple

De aquí toman los números las hojas L-02 y L-03 y la memoria, para que todos los documentos digan lo mismo.
Los anchos y alturas vienen de los planos.  Unidades de cálculo: N y mm.
"""
import plano_lunas_vanos as V

G = 9.80665

# --------------------------------------------------------------------------- VIENTO (E.020, artículo 12)
V_BASE = 75.0                       # km/h: curva del mapa eólico (Anexo 2) en la zona de Huambo y mínimo de la norma
ALTURA = 12.0                       # m sobre la calle; el borde superior de las lunas queda por debajo
C_EXTERIOR, C_INTERIOR = 0.7, 0.8   # succión en el costado (Tabla 4) + presión interior con ventanas abiertas (Tabla 5)
P = 450                             # Pa: tabla de la E.040 inmediata superior a la presión calculada
V_RESERVA = 100.0                   # km/h: comprobación adicional, no la pide la norma


def presion(v=V_BASE, c=C_EXTERIOR + C_INTERIOR, h=ALTURA):
    """(velocidad a la altura h en km/h, presión en kgf/m2, presión en Pa)."""
    vh = max(75.0, v * (h / 10) ** 0.22)
    q = 0.005 * c * vh ** 2
    return vh, q, q * G


# --------------------------------------------------------------------------- PERFILES
E = 70000.0                         # N/mm2, el módulo que reproduce las tablas del Anexo III de la E.040
FLUENCIA, SEGURIDAD = 110.0, 1.65   # aluminio 6063-T5 (ASTM B221); factor del Aluminum Design Manual
ADMISIBLE = FLUENCIA / SEGURIDAD
FLECHA = 150                        # luz / 150: clase A de la EN 12210, la del Anexo III


class Tubo:
    """Tubo rectangular: ancho a la vista, fondo en el sentido del viento y pared, en mm."""

    def __init__(self, ancho, fondo, pared):
        self.ancho, self.fondo, self.pared = ancho, fondo, pared
        b, d = ancho - 2 * pared, fondo - 2 * pared
        self.inercia = (ancho * fondo ** 3 - b * d ** 3) / 12          # mm4
        self.modulo = self.inercia / (fondo / 2)                       # mm3
        self.peso = (ancho * fondo - b * d) * 2.7e-3                   # kg/m


TUBO = Tubo(38.1, 82.55, 2.0)       # 1 1/2" x 3 1/4": parantes, cabezal, travesaño y marco
TUBO_MINIMO = Tubo(38.1, 82.55, 1.5)
MONTANTE = Tubo(38.0, 38.0, 1.0)    # 1 1/2" x 1 1/2": entre la luna fija y la batiente de arriba
ESTABILIZADOR = 1.80                # m, separación máxima entre fijaciones del cabezal (el plano del techo pone 1.70)

# --------------------------------------------------------------------------- TABLAS DE LA E.040 (RM 139-2025-VIVIENDA)
# Anexo III, 450 Pa: inercia mínima en cm4.  Filas: alto (m).  Columnas: ancho (m).
ANCHOS = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4)
ANEXO_III = {
    2.0: (4.84, 5.74, 6.63, 7.53, 8.18, 8.87, 9.52, 10.13, 10.83, 11.26),
    1.9: (4.14, 4.90, 5.67, 6.31, 6.93, 7.51, 8.06, 8.57, 8.96, 9.30),
    1.8: (3.50, 4.16, 4.80, 5.30, 5.82, 6.31, 6.77, 7.29, 7.34, 7.61),
    1.7: (2.94, 3.49, 4.00, 4.41, 4.78, 5.25, 5.63, 5.93, 6.19, 6.41),
    1.6: (2.44, 2.90, 3.26, 3.63, 3.94, 4.32, 4.53, 4.76, 4.96, 4.98),
    1.5: (2.00, 2.38, 2.65, 2.92, 3.20, 3.51, 3.60, 3.78, 3.81, 3.80),
    1.4: (1.62, 1.89, 2.13, 2.35, 2.57, 2.76, 2.81, 2.86, 2.87, 3.09),
    1.3: (1.29, 1.48, 1.66, 1.85, 1.99, 2.13, 2.10, 2.12, 2.30, 2.47),
    1.2: (1.00, 1.15, 1.29, 1.44, 1.51, 1.61, 1.53, 1.67, 1.81, 1.94),
    1.1: (0.76, 0.86, 0.97, 1.03, 1.12, 1.16, 1.18, 1.28, 1.39, 1.50),
    1.0: (0.55, 0.63, 0.70, 0.75, 0.78, 0.80, 0.88, 0.96, 1.04, 1.12),
    0.9: (0.39, 0.46, 0.48, 0.51, 0.53, 0.59, 0.64, 0.70, 0.76, 0.82),
    0.8: (0.27, 0.30, 0.31, 0.33, 0.37, 0.41, 0.45, 0.49, 0.53, 0.58),
    0.7: (0.17, 0.18, 0.19, 0.22, 0.25, 0.28, 0.30, 0.33, 0.36, 0.39),
    0.6: (0.10, 0.10, 0.12, 0.14, 0.16, 0.17, 0.19, 0.21, 0.23, 0.24),
    0.5: (0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.11, 0.12, 0.13, 0.14)}
# Anexo I, 450 Pa: 4 mm de vidrio primario hasta 0.80 x 1.00 m.  Tabla 03: laminado x 1.3
VIDRIO_PRIMARIO, FACTOR_LAMINADO, VIDRIO = 4.0, 1.3, 3.0 + 3.0


def inercia_norma(alto, ancho):
    """Inercia mínima (cm4) del Anexo III, con la fila y la columna inmediatas superiores."""
    fila = min(q for q in ANEXO_III if q >= alto - 1e-9)
    col = min(i for i, q in enumerate(ANCHOS) if q >= ancho - 1e-9)
    return ANEXO_III[fila][col]


# --------------------------------------------------------------------------- COMPROBACIONES
def barra(luz, tributario, tubo, p=P):
    """Barra apoyada en sus extremos con carga uniforme.  luz y tributario en m."""
    w, L = p * 1e-6 * tributario * 1000, luz * 1000
    m = w * L ** 2 / 8
    return dict(luz=luz, trib=tributario, momento=m / 1000, esfuerzo=m / tubo.modulo, flecha=5 * w * L ** 4 / (384 * E * tubo.inercia),
                limite=L / FLECHA, reaccion=w * L / 2)


def parantes(tubo=TUBO, p=P):
    """Un parante cada dos lunas: alto libre en su posición y ancho de luna que carga."""
    out = []
    for v in V.vanos():
        w = v["w"] / v["n"]
        for i in range(2, v["n"], 2):
            r = barra(v["hi"] + (v["hd"] - v["hi"]) * i / v["n"], (2 + min(2, v["n"] - i)) * w / 2, tubo, p)
            r.update(cod=v["cod"], i=i, norma=inercia_norma(r["luz"], r["trib"]))
            out.append(r)
    return out


def peor(lista, clave="esfuerzo"):
    return max(lista, key=lambda r: r[clave])


def travesanos(tubo=TUBO, p=P):
    """Travesaño de un módulo: carga de media luna de arriba y media de abajo, tomada como uniforme."""
    out = []
    for v in V.vanos():
        w = v["w"] / v["n"]
        r = barra(2 * w, max(v["hi"], v["hd"]) / 2, tubo, p)
        r["cod"] = v["cod"]
        out.append(r)
    return out


def cabezal(tubo=TUBO, p=P):
    """Cabezal entre dos fijaciones: toda la carga de un módulo puesta en un parante a media luz, que es lo peor."""
    q = peor(parantes(tubo, p), "reaccion")
    L, F = ESTABILIZADOR * 1000, q["reaccion"]
    return dict(luz=ESTABILIZADOR, momento=F * L / 4000, esfuerzo=F * L / 4 / tubo.modulo, limite=L / FLECHA,
                flecha=F * L ** 3 / (48 * E * tubo.inercia), reaccion=p * 1e-6 * q["luz"] * 1000 / 2 * L)


def montante():
    """Montante corto entre dos lunas de arriba: el caso que más inercia pide."""
    q = [(inercia_norma(max(f["arriba"] for f in V.franjas(v)), v["w"] / v["n"]), v["cod"]) for v in V.vanos()]
    return max(q)[0]


def traslape():
    """Encuentro de la corrediza con su fija (nudo central de la Figura 11)."""
    return max(inercia_norma(V.ALTO_BAJO, v["w"] / v["n"]) for v in V.vanos())


def batiente():
    """La batiente más grande: S1.  Medidas a ejes, por el lado seguro."""
    ancho, alto = max(((f["w"], f["arriba"]) for v in V.vanos() for f in V.franjas(v) if f["abre"]), key=lambda q: q[0] * q[1])
    area = ancho * alto
    peso = area * (VIDRIO * 2.5 + 0.4) + 2 * (ancho + alto) * 0.8      # vidrio + lámina + perfil de la hoja
    return dict(ancho=ancho, alto=alto, peso=peso, viento=P * area / G, inercia=inercia_norma(alto, ancho))


def comprobaciones():
    """[(qué se comprueba, exigido, obtenido, unidad, cumple)] - obtenido None: lo acredita el proveedor."""
    s, t, c = peor(parantes()), peor(travesanos()), cabezal()
    norma = peor(parantes(), "norma")["norma"]
    i = lambda q: q.inercia / 1e4
    return [("vidrio laminado, espesor", VIDRIO_PRIMARIO * FACTOR_LAMINADO, VIDRIO, "mm", VIDRIO >= VIDRIO_PRIMARIO * FACTOR_LAMINADO),
            ("parante, inercia", norma, i(TUBO), "cm4", i(TUBO) >= norma),
            ("parante, flecha", s["limite"], s["flecha"], "mm", s["flecha"] <= s["limite"]),
            ("parante, esfuerzo", ADMISIBLE, s["esfuerzo"], "MPa", s["esfuerzo"] <= ADMISIBLE),
            ("cabezal, flecha", c["limite"], c["flecha"], "mm", c["flecha"] <= c["limite"]),
            ("cabezal, esfuerzo", ADMISIBLE, c["esfuerzo"], "MPa", c["esfuerzo"] <= ADMISIBLE),
            ("travesaño, flecha", t["limite"], t["flecha"], "mm", t["flecha"] <= t["limite"]),
            ("travesaño, esfuerzo", ADMISIBLE, t["esfuerzo"], "MPa", t["esfuerzo"] <= ADMISIBLE),
            ("montante de arriba, inercia", montante(), i(MONTANTE), "cm4", i(MONTANTE) >= montante()),
            ("traslape de la corrediza, inercia", traslape(), None, "cm4", None)]


# --------------------------------------------------------------------------- LO EXISTENTE: SISMO, PARAPETO Y ESTABILIZADOR
# E.030 (RM 183-2026): Huambo, Rodríguez de Mendoza, es zona 2.  Suelo S3 y albañilería confinada, por el lado seguro
Z, U, S, C, R0, C1 = 0.25, 1.0, 1.4, 2.5, 3.0, 3.0
PESO_LUNAS = 25.0                   # kgf/m2, vidrio y aluminio
PARAPETO_ALTO, PARAPETO_ESPESOR, ALBANILERIA = 1.00, 0.15, 1800.0      # m, m (supuesto), kgf/m3
VIGUETA = 0.42                      # m, zona de vigueta que se recubre en vinílico
HOLGURA_VIDRIO = 5.0                # mm libres en todo el borde del vidrio, dentro de su marco
ANCLAJE = 100.0                     # kgf que debe resistir cada anclaje; van dos por parante


def aceleraciones():
    """Fi/Pi en la azotea y en el techo liviano (E.030, artículo 57.2), con dos losas iguales por debajo."""
    corte = Z * U * C * S / R0
    return 2 * corte * 2 / 3, 2 * corte * 2.9 / 3


def sismo():
    """Fuerza sísmica sobre las lunas en kgf/m2, por 0,8 para esfuerzos admisibles.

    Van apoyadas en la azotea y en el techo: se promedian las dos aceleraciones (artículo 57.4)."""
    return 0.8 * sum(aceleraciones()) / 2 * C1 * PESO_LUNAS


def parapeto(columnetas=None):
    """Tracción por flexión en el parapeto por su propio sismo, en kgf/cm2; la E.070 (29.8) admite 1,5.

    La fuerza es la de la E.030 de 2026, mayor que la de la fórmula 29.6 de la E.070."""
    w = 0.8 * max(aceleraciones()[0], Z * U) * C1 * ALBANILERIA * PARAPETO_ESPESOR
    if columnetas is None:
        m = 0.5                                                        # volado
    else:                                                              # cuatro bordes, Tabla 12 entre b/a = 2 y 3
        m = 0.1017 + (0.118 - 0.1017) * min(1, max(0, columnetas / PARAPETO_ALTO - 2))
    return 6 * m * w * PARAPETO_ALTO ** 2 / PARAPETO_ESPESOR ** 2 / 1e4


def arriostre(columnetas=2.5):
    """Acero (cm2) que piden en cada cara la solera y la columneta de 15 cm para el sismo del parapeto y de las lunas."""
    w = 0.8 * max(aceleraciones()[0], Z * U) * C1 * ALBANILERIA * PARAPETO_ESPESOR
    empuje = w * PARAPETO_ALTO / 2 + max(sismo(), presion()[1]) * max(V.P.ALT_SUR) / 2      # kgf por metro, arriba del parapeto
    acero = lambda m: m / 0.8 * 100 / (0.9 * 4200 * 0.9 * 11)          # momento de servicio en kgf.m, peralte útil de 11 cm
    return empuje, acero(empuje * columnetas ** 2 / 8), acero(empuje * columnetas * PARAPETO_ALTO)


def deriva():
    """(movimiento lateral en la altura de una luna de abajo, el que admite la holgura del vidrio), en mm."""
    h, b = V.ALTO_BAJO * 1000, max(v["w"] / v["n"] for v in V.vanos()) * 1000
    return 0.007 * h, 2 * HOLGURA_VIDRIO * (1 + h / b)


def techo():
    """Empuje del viento hacia arriba en kgf/m2 (E.020, techos de 15 grados o menos): ventanas cerradas y abiertas."""
    return presion(c=0.7 + 0.3)[1], presion(c=0.7 + 0.8)[1]


ALA_HORQUILLA = 50.0                # mm; el cabezal queda entre 15 y 53 mm bajo la vigueta y el ojo del perno, entre 21 y 46


def horquilla(p=P):
    """Platina de 3/16 x 10 cm: cada ala es un volado cargado a 35 mm.  Esfuerzo y admisible del acero A36, en kgf/cm2."""
    f = cabezal(p=p)["reaccion"] / G
    return f, f * 3.5 / (10 * 0.476 ** 2 / 6), 0.6 * 2530


def tornillos():
    """Unión de dos tubos con 4 tornillos n. 10 (4,8 mm) en pared de 2 mm: fuerza admisible en kgf (ADM, factor 3)."""
    return 4 * 2 * 150 * 4.8 * TUBO.pared / 3 / G


BRAZOS = ((0.30, "6 a 8"), (0.40, "10"), (0.55, "12"), (0.65, "16"), (0.90, "20"))     # alto real de la hoja (m) y brazo (pulgadas)


def brazos():
    """Batientes agrupadas por el brazo que les corresponde: {brazo: [alto a ejes, ...]}."""
    menos = TUBO.ancho / 2000 + TUBO.ancho / 1000 + V.HOLGURA          # medio travesaño, cabezal y holgura
    out = {}
    for v in V.vanos():
        for f in V.franjas(v):
            if f["abre"]:
                out.setdefault(next(b for tope, b in BRAZOS if f["arriba"] - menos <= tope), []).append(f["arriba"])
    return out


def estabilizador(p=P):
    """Tubo de acero 10x10x2 a 45 grados: fuerza con el viento y fuerza admisible a compresión, en kgf (E.090, LRFD/1,67)."""
    q = peor([r for r in parantes() if r["cod"][0] in "EO"], "luz")
    h = p * (q["luz"] + VIGUETA) / 2 * ESTABILIZADOR
    area, inercia, largo = 64.0, (10 ** 4 - 6 ** 4) / 12, 400 * 2 ** 0.5
    fe = 3.1416 ** 2 * 2e5 * inercia / area / largo ** 2
    fcr = 0.877 * fe if 250 / fe > 2.25 else 0.658 ** (250 / fe) * 250
    return h * 2 ** 0.5 / G, fcr * area / 1.67 / G


if __name__ == "__main__":
    vh, q, pa = presion()
    print("Viento E.020: %.1f km/h, %.1f kgf/m2 = %.0f Pa -> tabla de %d Pa" % (vh, q, pa, P))
    print("Viento E.040 sola: %.1f kgf/m2 = %.0f Pa" % presion(c=0.8, h=10)[1:])
    print("Tubo: I = %.1f cm4, W = %.2f cm3, %.2f kg/m; con pared de 1,5 mm I = %.1f cm4" % (
        TUBO.inercia / 1e4, TUBO.modulo / 1e3, TUBO.peso, TUBO_MINIMO.inercia / 1e4))
    for r in parantes():
        print("  %s parante %d: alto %.2f, carga %.2f m | norma %.2f cm4 | %.1f MPa | flecha %.1f de %.1f mm | apoyo %.0f kgf" % (
            r["cod"], r["i"] // 2, r["luz"], r["trib"], r["norma"], r["esfuerzo"], r["flecha"], r["limite"], r["reaccion"] / G))
    for nom, pide, tiene, u, ok in comprobaciones():
        print("%-36s pide %6.2f   tiene %s %s   %s" % (nom, pide, "  ficha" if tiene is None else "%7.2f" % tiene, u, {True: "CUMPLE", False: "NO CUMPLE", None: "acreditar"}[ok]))
    print("Cabezal: %.0f kgf por fijación cada %.2f m" % (cabezal()["reaccion"] / G, ESTABILIZADOR))
    print("Batiente mayor: %(ancho).3f x %(alto).2f m, %(peso).1f kg, viento %(viento).0f kgf, inercia %(inercia).2f cm4" % batiente())
    pr = presion(V_RESERVA)[2]
    for t in (TUBO, TUBO_MINIMO):
        print("Con viento de %.0f km/h (%.0f Pa), pared %.1f mm: parante %.0f, cabezal %.0f, travesaño %.0f MPa de %.0f" % (
            V_RESERVA, pr, t.pared, peor(parantes(t, pr))["esfuerzo"], cabezal(t, pr)["esfuerzo"], peor(travesanos(t, pr))["esfuerzo"], ADMISIBLE))
    print("Sismo sobre las lunas: %.0f kgf/m2, menor que el viento (%.0f)" % (sismo(), q))
    print("Parapeto: volado %.1f, con columnetas cada 2,5 m y solera %.1f de 1,5 kgf/cm2" % (parapeto(), parapeto(2.5)))
    print("Solera y columneta: empuje %.0f kgf/m, acero por cara %.2f y %.2f cm2 (una y dos barras de 3/8: 0,71 y 1,42)" % arriostre())
    print("Deriva 0,007: la luna se mueve %.1f mm y la holgura admite %.0f mm" % deriva())
    s, pr = peor(parantes(), "reaccion"), peor(parantes(p=pr), "reaccion")
    print("Anclajes por parante: %.0f kgf (%.0f a 100 km/h) de %.0f" % (s["reaccion"] / G, pr["reaccion"] / G, 2 * ANCLAJE))
    print("Estabilizador 10x10x2: %.0f de %.0f kgf admisibles" % estabilizador())
    print("Horquilla: %.0f kgf, %.0f de %.0f kgf/cm2.  Unión con 4 tornillos: %.0f kgf" % (horquilla() + (tornillos(),)))
    print("Techo: empuje hacia arriba de %.0f kgf/m2 con ventanas cerradas y %.0f abiertas" % techo())
    for b, q in brazos().items():
        print("  brazo de %s pulgadas: %d batientes de %.2f a %.2f m" % (b, len(q), min(q), max(q)))
    assert pa <= P and all(ok is not False for *_, ok in comprobaciones())
