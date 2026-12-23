# -*- coding: utf-8 -*-
"""Hoja L-02: medidas de las lunas de cada vano, en una hoja A3.

    python3 plano_lunas_vanos.py   ->  salida_lunas/Plano_Lunas_Medidas_por_Vano_A3.pdf

Los anchos de vano y las alturas libres se leen de plano_lunas.py (plano a mano del propietario).
Aquí se decide el reparto: cada vano se divide en franjas iguales de unos 60 cm que se intercalan,
una fija (F abajo y F arriba) y una que se abre (C corrediza abajo y B batiente arriba).
Las lunas van en una estructura de aluminio con un parante cada dos franjas, para que la corrediza
pueda pasar sobre su fija vecina.  Vistas desde adentro; los vanos se numeran girando a la derecha.
"""
import math
import os
from decimal import ROUND_HALF_UP, Decimal

import plano_lunas as P
from plano_lunas import (ABRE_CL, ACERO, ALU, AZUL, BLANCO, FIJA_CL, GRIS, GRIS_CL, NEGRO, OSCURO, ROJO, SALIDA, VINILO,
                         VIOLETA, Hoja)
from reportlab.lib.colors import HexColor

# --------------------------------------------------------------------------- DATOS DEL REPARTO
ANCHO_LUNA = 0.60                   # ancho buscado; cada vano se divide en franjas iguales lo más cerca posible (m)
ALTO_BAJO = 0.95                    # alto de las lunas de abajo, igual en todos los vanos (m)
EMPIEZA_ABRE = ("E2", "O4")         # vanos cuya primera franja (a la izquierda) es la que se abre
ESPEJO = ("O2", "O3")               # los dos vanos intermedios del lado Oeste
TUBO = ("E2", 1)                    # el tubo está a unos 0.90 m de la columna: cae en la segunda franja, que va fija
ESQUINAS = {"N1": "ambas", "E1": "izq", "O4": "der"}     # esquinas del frente, donde no hay columna
PERFIL, ESQUINERO = 0.05, 0.07      # solo para dibujar: las secciones las define el vidriero

ESCALA, ESCALA_MODULO = 50, 25
K = 1000 / ESCALA                   # mm de papel por metro
BANDA, PARAPETO = 4.0, 5.0          # franjas de vigueta y parapeto que se dibujan (mm de papel)

ALU_CL = HexColor("#A9AFB8")                            # marco de la hoja que se mueve
FIJA_VI, ABRE_VI = HexColor("#F1EBF6"), HexColor("#DCCBEB")         # luna tipo espejo: fija y que se abre


def _red(v, dec):
    return str(Decimal(str(round(v, 6))).quantize(Decimal(dec), ROUND_HALF_UP)).replace(".", ",")


def cm(v):
    return _red(v, "0.01")


def mm(v):
    """Ancho al milímetro, para que las franjas sumen el vano; sin tercer decimal si es cero."""
    t = _red(v, "0.001")
    return t[:-1] if t.endswith("0") else t


# --------------------------------------------------------------------------- vanos
def vano(cod, ancho, hi, hd, medidas=(True, True)):
    n = max(2, int(ancho / ANCHO_LUNA + 0.5))
    abre = [(i % 2 == 0) == (cod in EMPIEZA_ABRE) for i in range(n)]
    assert not (cod == TUBO[0] and abre[TUBO[1]]), "el tubo tiene que salir por una franja fija"
    return dict(tipo="vano", cod=cod, w=ancho, hi=hi, hd=hd, med=medidas, n=n, abre=abre, espejo=cod in ESPEJO)


def macizo(ancho):
    return dict(tipo="macizo", w=ancho)


def lados():
    """Los cuatro lados vistos desde adentro, de izquierda a derecha."""
    ev, ec = ([w for t, w in P.ESTE if t == q] for q in "vc")
    ov, oc = ([w for t, w in P.OESTE if t == q] for q in "vc")
    a, b, no = P.ALT_ESTE, P.ALT_OESTE, (False, False)
    out = dict(
        norte=[vano("N1", P.ANCHO_NORTE, P.ALT_NORTE_VIGUETA, P.ALT_NORTE_VIGUETA)],
        este=[vano("E1", ev[0], a[0], a[1]), macizo(ec[0]), vano("E2", ev[1], a[2], a[3]), macizo(ec[1]),
              vano("E3", ev[2], a[4], a[5]), macizo(ec[2]), vano("E4", ev[3], a[6], a[7]), macizo(ec[3])],
        sur=[macizo(P.SUR_COLUMNA), vano("S1", P.SUR_VANO, *P.ALT_SUR), macizo(0.15)],
        oeste=[macizo(0.25), vano("O1", P.VANO_OESTE_4, b[7], b[6], no), macizo(P.FONDO_COL), vano("O2", ov[2], b[5], b[4], no),
               macizo(oc[1]), vano("O3", ov[1], b[3], b[2], no), macizo(oc[0]), vano("O4", ov[0], b[1], b[0], (False, True))])
    for tramos in out.values():                      # alto de la vigueta sobre columnas y muros
        for i, e in enumerate(tramos):
            if e["tipo"] == "macizo":
                izq = tramos[i - 1] if i else None
                der = tramos[i + 1] if i + 1 < len(tramos) else None
                e["hi"] = izq["hd"] if izq else der["hi"]
                e["hd"] = der["hi"] if der else izq["hd"]
    return out


def franjas(v):
    """Una por luna de ancho: si se abre, su ancho y el alto de la luna de arriba (rectangular, por el lado más bajo)."""
    alto = [v["hi"] + (v["hd"] - v["hi"]) * i / v["n"] for i in range(v["n"] + 1)]
    return [dict(abre=q, w=v["w"] / v["n"], arriba=min(alto[i], alto[i + 1]) - ALTO_BAJO) for i, q in enumerate(v["abre"])]


def vanos():
    """Los diez vanos en orden de lectura: N1, E1..E4, S1, O1..O4."""
    L = lados()
    return [v for q in ("norte", "este", "sur", "oeste") for v in L[q] if v["tipo"] == "vano"]


# --------------------------------------------------------------------------- piezas
def giro(h, cx, cy, r, color, g=0.4):
    """Flecha curva de la batiente, como en el bosquejo."""
    arco = [(cx + r * math.cos(t), cy + 1.07 * r * math.sin(t)) for t in [math.radians(-80 + 150 * j / 14) for j in range(15)]]
    h.flecha(arco[:-1] + [(cx - 0.45 * r, cy + 1.14 * r)], color=color, g=g, tam=max(1.15, 0.72 * r))


def corre(h, cx, cy, sentido, largo, color, g=0.5, tam=2.5):
    h.flecha([(cx - sentido * largo / 2, cy), (cx + sentido * largo / 2, cy)], color=color, g=g, tam=tam)


def placa(h, x, y, txt, color=NEGRO, w=8.6, a=4.2):
    h.rect(x - w / 2, y - a / 2, x + w / 2, y + a / 2, color=BLANCO, g=0.4, relleno=color)
    h.texto(txt, x, y, t=3.3, negrita=True, color=BLANCO)


def circulo(h, x, y, v, medida):
    h.elipse(x, y, 6.4, 2.8, color=ROJO, g=0.4, relleno=BLANCO, guion=None if medida else (1.2, 0.75))
    h.texto(cm(v) + (" m" if medida else " *"), x, y, t=3.0, negrita=True)


def alto_libre(h, x, y_sup, y_inf, xc, yc, v, medida):
    """Altura libre: flecha doble entre parapeto y vigueta, con su valor en círculo encima."""
    h.linea(x, y_inf - 1, x, y_sup + 1, color=BLANCO, g=0.9)
    ym = (y_sup + y_inf) / 2
    for q in (y_sup + 0.35, y_inf - 0.4):
        h.flecha([(x, ym), (x, q)], color=ROJO, g=0.2, tam=1.6)
    h.linea(x, y_sup, x, yc + 1.5, color=ROJO, g=0.16)
    circulo(h, xc, yc, v, medida)


# --------------------------------------------------------------------------- vista de un lado
def vista(h, x0, y_par, tramos):
    Y = lambda a: y_par - a * K
    y_tra, p = Y(ALTO_BAJO), PERFIL * K
    x, pos = x0, []
    for e in tramos:
        pos.append((e, x, x + e["w"] * K))
        x += e["w"] * K
    x1 = x
    borde = [q for e, a, b in pos for q in ((a, Y(e["hi"])), (b, Y(e["hd"])))]
    h.poli(borde + [(q[0], q[1] - BANDA) for q in reversed(borde)], color=None, relleno=VINILO, cerrada=True)
    # ya construido: parapeto, columnas y muros
    h.achurado([(x0, y_par), (x1, y_par), (x1, y_par + PARAPETO), (x0, y_par + PARAPETO)], sep=1.6, borde=0)
    h.linea(x0, y_par + PARAPETO, x1, y_par + PARAPETO, g=0.2)
    for e, a, b in pos:
        if e["tipo"] == "macizo":
            h.achurado([(a, Y(e["hi"])), (b, Y(e["hd"])), (b, y_par + PARAPETO), (a, y_par + PARAPETO)], sep=1.4, borde=0.4)

    for v, a, b in pos:
        if v["tipo"] != "vano":
            continue
        co, c_fija, c_abre = (VIOLETA, FIJA_VI, ABRE_VI) if v["espejo"] else (AZUL, FIJA_CL, ABRE_CL)
        # el vano entero en aluminio; encima se pintan las lunas y lo que queda a la vista es la estructura
        h.poli([(a, y_par), (a, Y(v["hi"])), (b, Y(v["hd"])), (b, y_par)], color=ALU, g=0.2, relleno=ALU, cerrada=True)
        esq = ESQUINAS.get(v["cod"], "")
        for i, f in enumerate(franjas(v)):
            xa = a + i * f["w"] * K
            xb = xa + f["w"] * K
            for abajo in (True, False):
                fino = 0.35 if abajo else 0.6              # traslape de la corrediza / montante de arriba
                mi = (ESQUINERO * K if esq in ("izq", "ambas") else p) if i == 0 else (p if i % 2 == 0 else fino) / 2
                md = (ESQUINERO * K if esq in ("der", "ambas") else p) if i == v["n"] - 1 else (p if i % 2 else fino) / 2
                y0, y1 = (y_tra + p / 2, y_par - p) if abajo else (y_tra - f["arriba"] * K + p, y_tra - p / 2)
                h.rect(xa + mi, y0, xb - md, y1, color=None, relleno=c_abre if f["abre"] else c_fija)
                cx, cy = (xa + mi + xb - md) / 2, (y0 + y1) / 2
                letra = ("C" if abajo else "B") if f["abre"] else "F"
                cl = co if f["abre"] else OSCURO
                if not abajo:                              # letra y alto de la luna de arriba
                    t, sep = (2.7, 0.9) if f["w"] > 0.52 else (2.5, 0.6)
                    w1, w2 = h.ancho(letra, t + 0.1, True), h.ancho(cm(f["arriba"]), t)
                    xi = cx - (w1 + sep + w2) / 2
                    h.texto(letra, xi, cy, t=t + 0.1, negrita=True, color=cl, al="i")
                    h.texto(cm(f["arriba"]), xi + w1 + sep, cy, t=t, al="i")
                elif f["abre"]:
                    h.texto(letra, cx, cy - 2.4, t=4.4, negrita=True, color=cl)
                    corre(h, cx, cy + 2.8, 1 if v["abre"][0] else -1, 6.4, cl)
                elif (v["cod"], i) == TUBO:
                    h.texto(letra, cx, cy - 4.6, t=4.4, negrita=True, color=cl)
                    h.elipse(cx, cy + 0.6, 1.6, 1.6, color=NEGRO, g=0.35, relleno=BLANCO, guion=(0.8, 0.5))
                    h.texto("salida\nde tubo", cx, cy + 5.6, t=2.5, inter=1.1)
                else:
                    h.texto(letra, cx, cy, t=4.4, negrita=True, color=cl)
        # código y ancho del vano
        yc = y_par + PARAPETO + 4.4
        for q in (a, b):
            h.linea(q, y_par + PARAPETO + 0.6, q, yc + 1.2, color=GRIS, g=0.15)
        h.cota_h(a, b, yc)
        h.texto_mixto([(cm(v["w"]) + " m", True), ("  =  %d × %s" % (v["n"], mm(v["w"] / v["n"])), False)], (a + b) / 2, yc + 3.6, t=3.4)
        if v["espejo"]:
            t = "LUNA TIPO ESPEJO, refleja hacia adentro"
            w = h.ancho(t, 2.8, True)
            xp = (a + b) / 2 - (w + 11) / 2 + 4.3
            placa(h, xp, y_par + PARAPETO / 2, v["cod"], color=VIOLETA)
            h.texto(t, xp + 6.2, y_par + PARAPETO / 2, t=2.8, negrita=True, color=VIOLETA, al="i", fondo=BLANCO)
        else:
            placa(h, (a + b) / 2, y_par + PARAPETO / 2, v["cod"])

    h.poli(borde, color=ACERO, g=0.8)                      # cordón inferior de la vigueta
    v, a, b = max((q for q in pos if q[0]["tipo"] == "vano"), key=lambda q: q[2] - q[1])
    ya, yb = Y(v["hi"]), Y(v["hd"])
    h.texto("vigueta", (a + b) / 2, (ya + yb) / 2 - BANDA / 2 - 0.2, t=2.8, color=ACERO, rot=-math.degrees(math.atan2(yb - ya, b - a)))
    for i, (v, a, b) in enumerate(pos):                    # alturas libres
        if v["tipo"] != "vano":
            continue
        for lado, xb, alto, med, vecino in ((-1, a, v["hi"], v["med"][0], i - 1), (1, b, v["hd"], v["med"][1], i + 1)):
            col = pos[vecino] if 0 <= vecino < len(pos) else None
            compartida = col is not None and 0 < vecino < len(pos) - 1       # columna entre dos vanos: dos círculos
            xl = xb + lado * (1.4 if col else 2.4)
            xc = (col[1] + col[2]) / 2 - lado * 6.8 if compartida else xl
            alto_libre(h, xl, Y(alto), y_par, xc, Y(alto) - BANDA - 3.9, alto, med)
    return x0, x1


def alto_abajo(h, x, y_par, xp):
    """Cota del alto de las lunas de abajo en un extremo de la vista (xp = borde del vano)."""
    s = 1 if x > xp else -1
    y_tra = y_par - ALTO_BAJO * K
    for q in (y_par, y_tra):
        h.linea(xp + s * 0.6, q, x + s * 1.2, q, color=GRIS, g=0.15)
    h.cota_v(y_tra, y_par, x, cm(ALTO_BAJO), t=3.1, dx=s * 2.5, rot=90)


def encabezado(h, x, y, nombre, aviso=None):
    h.texto(nombre, x, y, t=4.6, negrita=True, al="i")
    w = h.ancho(nombre, 4.6, True) + 3.0
    h.texto("visto desde adentro", x + w, y + 0.3, t=3.1, color=GRIS, al="i")
    if aviso:
        h.texto(aviso, x + w + h.ancho("visto desde adentro", 3.1) + 7.0, y + 0.3, t=3.1, color=ROJO, negrita=True, al="i")


# --------------------------------------------------------------------------- croquis, leyenda y cuadro
def ubicacion(h, x, y):
    h.texto("UBICACIÓN", x + 4, y + 6.6, t=3.7, negrita=True, al="i")
    k = 3.15
    px, py = x + 14.0, y + 18.0
    X, Yp = (lambda q: px + q * k), (lambda q: py + q * k)
    A, L = P.ANCHO_NORTE, P.LARGO

    def tramo(a, b, c, d, cod, dx, dy):
        co = VIOLETA if cod in ESPEJO else AZUL
        h.linea(X(a), Yp(b), X(c), Yp(d), color=co, g=0.9)
        h.texto(cod, X((a + c) / 2) + dx, Yp((b + d) / 2) + dy, t=3.0, negrita=True, color=co)

    tramo(0, 0, A, 0, "N1", 0, -3.0)
    q, i = 0.0, 1
    for t, w in P.ESTE:
        if t == "v":
            tramo(A, q, A, q + w, "E%d" % i, 4.4, 0.8 if i == 1 else 0)
            i += 1
        else:
            h.rect(X(A - 0.36), Yp(q), X(A + 0.08), Yp(q + w), color=None, relleno=NEGRO)
        q += w
    q, i = 0.0, 4
    for t, w in P.OESTE:
        if t == "v":
            tramo(0, q, 0, q + w, "O%d" % i, -4.4, 0.8 if i == 4 else 0)
            i -= 1
        else:
            h.rect(X(-0.08), Yp(q), X(0.36), Yp(q + w), color=None, relleno=NEGRO)
        q += w
    h.rect(X(-0.08), Yp(q), X(P.COL_OESTE_ANCHO), Yp(q + P.FONDO_COL), color=None, relleno=NEGRO)
    q += P.FONDO_COL
    r = P.RETIRO_SO + 0.1
    tramo(r, q, r, q + P.VANO_OESTE_4, "O1", -4.4 - r * k, 0)
    q += P.VANO_OESTE_4
    xs = A - P.SUR_COLUMNA - P.SUR_VANO
    h.poli([(X(r), Yp(q)), (X(r), Yp(L)), (X(xs), Yp(L))], color=NEGRO, g=1.1)
    tramo(xs, L, A - P.SUR_COLUMNA, L, "S1", 0, 3.3)
    for q in (0, A):                                       # parantes de esquina
        h.rect(X(q) - 0.95, Yp(0) - 0.95, X(q) + 0.95, Yp(0) + 0.95, color=BLANCO, g=0.2, relleno=ALU)
    cx, cy = X(A / 2), Yp(6.2)
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        h.flecha([(cx + dx * 1.5, cy + dy * 1.5), (cx + dx * 5.8, cy + dy * 5.8)], color=GRIS, g=0.28, tam=1.8)
    h.elipse(cx, cy, 1.0, 1.0, color=None, relleno=GRIS)
    h.texto("se mira\ndesde\nadentro", cx, Yp(10.9), t=2.6, color=GRIS)
    nx, ny = x + 42.5, y + 8.4
    h.poli([(nx, ny - 4.0), (nx - 1.6, ny + 2.9), (nx, ny + 1.6)], color=NEGRO, g=0.2, relleno=NEGRO, cerrada=True)
    h.poli([(nx, ny - 4.0), (nx + 1.6, ny + 2.9), (nx, ny + 1.6)], color=NEGRO, g=0.2, relleno=BLANCO, cerrada=True)
    h.texto("N", nx - 3.8, ny - 0.4, t=3.6, negrita=True)


def leyenda(h, x, y):
    h.texto("LEYENDA", x + 4, y + 6.6, t=3.7, negrita=True, al="i")
    xs, xt, w = x + 4, x + 20.0, 12.8
    for i, (letra, t) in enumerate((("F", "Fija"), ("C", "Corrediza"), ("B", "Batiente"))):
        q = y + 14.6 + i * 7.6
        h.rect(xs, q - 2.8, xs + w, q + 2.8, color=ALU, g=0.7, relleno=ABRE_CL if i else FIJA_CL)
        h.texto(letra, xs + (w / 2 if not i else 3.8), q, t=3.8, negrita=True, color=AZUL if i else OSCURO)
        if letra == "C":
            corre(h, xs + 8.6, q, -1, 5.2, AZUL)
        if letra == "B":
            giro(h, xs + 8.2, q, 1.7, AZUL)
        h.texto(t, xt, q, t=3.2, al="i")
    q = y + 38.4
    h.rect(xs, q - 0.7, xs + w, q + 0.7, color=None, relleno=ALU)
    h.texto("Estructura\nde aluminio", xt, q, t=3.2, al="i", inter=1.2)
    q += 12.0
    circulo(h, xs + 6.4, q, 1.27, True)
    h.texto("Altura libre, del\nparapeto a la\nvigueta", xt, q, t=3.0, al="i", inter=1.2)
    q += 14.4
    circulo(h, xs + 6.4, q, 1.31, False)
    h.texto("Altura sin medir:\nse tomó la del\nlado Este", xt, q, t=3.0, al="i", inter=1.2)


def cuadro(h, x, y, x1):
    """Resumen de lunas por vano."""
    V = vanos()
    c0, ct = 44.0, 27.0
    cw = (x1 - x - c0 - ct) / len(V)
    xs = [x, x + c0] + [x + c0 + cw * (i + 1) for i in range(len(V))] + [x1]
    alto, enc = 6.0, 7.5
    F = [v["abre"].count(False) for v in V]
    A = [v["abre"].count(True) for v in V]

    def rango(v):
        q = sorted(cm(f["arriba"]) for f in franjas(v))
        return (q[0] if q[0] == q[-1] else "%s a %s" % (q[0], q[-1])) + ("" if all(v["med"]) else " *")

    filas = [("Ancho del vano (m)", [cm(v["w"]) for v in V], cm(sum(v["w"] for v in V))),
             ("Lunas a lo ancho", ["%d de %s" % (v["n"], mm(v["w"] / v["n"])) for v in V], "%d" % sum(v["n"] for v in V)),
             ("Abajo, alto %s" % cm(ALTO_BAJO), ["%d F + %d C" % q for q in zip(F, A)], "%d F + %d C" % (sum(F), sum(A))),
             ("Arriba", ["%d F + %d B" % q for q in zip(F, A)], "%d F + %d B" % (sum(F), sum(A))),
             ("Arriba, alto (m)", [rango(v) for v in V], ""),
             ("Total de lunas", ["%d" % (2 * v["n"]) for v in V], "%d" % (2 * sum(v["n"] for v in V)))]
    h.rect(x, y, x1, y + enc, color=None, relleno=NEGRO)
    for i, v in enumerate(V):
        if v["espejo"]:
            h.rect(xs[i + 1], y, xs[i + 2], y + enc, color=None, relleno=VIOLETA)
        h.texto(v["cod"] + (" espejo" if v["espejo"] else ""), (xs[i + 1] + xs[i + 2]) / 2, y + enc / 2, t=3.5, negrita=True, color=BLANCO)
    h.texto("CUADRO DE LUNAS", x + 4, y + enc / 2, t=3.7, negrita=True, color=BLANCO, al="i")
    h.texto("TOTAL", (xs[-2] + xs[-1]) / 2, y + enc / 2, t=3.5, negrita=True, color=BLANCO)
    h.rect(xs[-2], y + enc, x1, y + enc + alto * len(filas), color=None, relleno=HexColor("#EFEFEC"))
    for j, (nom, vals, tot) in enumerate(filas):
        yc = y + enc + alto * (j + 0.5)
        if j:
            h.linea(x, yc - alto / 2, x1, yc - alto / 2, color=GRIS_CL, g=0.15)
        h.texto(nom, x + 4, yc, t=3.2, negrita=True, al="i")
        for i, t in enumerate(vals):
            h.texto(t, (xs[i + 1] + xs[i + 2]) / 2, yc, t=3.1, negrita=j == len(filas) - 1)
        h.texto(tot, (xs[-2] + xs[-1]) / 2, yc, t=3.2, negrita=True)
    for q in xs[1:-1]:
        h.linea(q, y + enc, q, y + enc + alto * len(filas), color=GRIS_CL, g=0.15)
    return y + enc + alto * len(filas)


# --------------------------------------------------------------------------- módulo típico
def modulo(h, x, y):
    """Dos lunas entre parantes: cómo se arma la estructura de aluminio."""
    m = 1000 / ESCALA_MODULO
    h.texto("MÓDULO TÍPICO", x + 4, y + 6.8, t=4.4, negrita=True, al="i")
    h.texto("dos lunas de unos 60 cm entre parantes, escala 1/%d" % ESCALA_MODULO, x + 4, y + 12.0, t=3.1, color=GRIS, al="i")
    xa = x + 14.0
    xb, xm = xa + 2 * ANCHO_LUNA * m, xa + ANCHO_LUNA * m
    y_vig = y + 25.0
    y_tra = y_vig + 0.46 * m
    y_par = y_tra + ALTO_BAJO * m
    p = PERFIL * m
    h.rect(xa - p / 2 - 1.5, y_vig - 6.0, xb + p / 2 + 1.5, y_vig, color=None, relleno=VINILO)
    h.linea(xa - p / 2 - 1.5, y_vig, xb + p / 2 + 1.5, y_vig, color=ACERO, g=1.1)
    h.achurado([(xa - p / 2 - 1.5, y_par), (xb + p / 2 + 1.5, y_par), (xb + p / 2 + 1.5, y_par + 6.5), (xa - p / 2 - 1.5, y_par + 6.5)], sep=1.7, borde=0)
    h.linea(xa - p / 2 - 1.5, y_par, xb + p / 2 + 1.5, y_par, g=0.5)
    y0 = y_vig + 0.55
    h.rect(xa - p / 2, y0, xb + p / 2, y_par, color=None, relleno=ALU)

    def luna(x0, x1, ya, yb, abre, titulo, letra, dibujo=None):
        h.rect(x0, ya, x1, yb, color=None, relleno=ABRE_CL if abre else FIJA_CL)
        if abre:                                           # marco propio de la hoja que se mueve
            h.rect(x0 + 0.55, ya + 0.55, x1 - 0.55, yb - 0.55, color=ALU_CL, g=1.1)
        cx, cy = (x0 + x1) / 2, (ya + yb) / 2
        co = AZUL if abre else OSCURO
        dy = 2.4 if dibujo else 0
        h.texto(letra, cx, cy - 2.6 - dy, t=6.0, negrita=True, color=co)
        h.texto(titulo, cx, cy + 2.6 - dy, t=3.0, negrita=True, color=co)
        if dibujo:
            dibujo(cx, cy + 6.4 - dy, co)

    luna(xa + p / 2, xm - 0.6, y0 + p, y_tra - p / 2, False, "FIJA", "F")
    luna(xm + 0.6, xb - p / 2, y0 + p, y_tra - p / 2, True, "BATIENTE", "B")
    giro(h, xb - 6.4, y_vig + 0.23 * m - 1.6, 1.9, AZUL)
    luna(xa + p / 2, xm - 0.35, y_tra + p / 2, y_par - p, False, "FIJA", "F")
    luna(xm + 0.35, xb - p / 2, y_tra + p / 2, y_par - p, True, "CORREDIZA", "C", lambda cx, cy, co: corre(h, cx, cy + 1.6, -1, 11.0, co, g=0.6, tam=3.2))
    for q in (xa, xb):                                     # fijaciones arriba y abajo de cada parante
        for yq in (y0 + 1.1, y_par - 1.1):
            h.elipse(q, yq, 0.42, 0.42, color=None, relleno=BLANCO)
    # rótulos a la derecha
    xt, xf = xb + 7.0, xb + p / 2
    for txt, yt, xp, yp, co in (("Vigueta", y_vig - 3.0, xf + 1.7, y_vig - 3.0, ACERO), ("Marco de\naluminio", y_vig + 5.0, xf - 0.4, y0 + 1.0, NEGRO),
                                ("Travesaño\nde aluminio", y_tra - 0.4, xf - 0.4, y_tra, NEGRO),
                                ("Parante\nde aluminio,\nuno cada\n2 lunas", y_tra + 17.0, xf - 0.4, y_tra + 17.0, NEGRO),
                                ("Parapeto", y_par + 3.2, xf + 1.7, y_par + 3.2, NEGRO)):
        h.texto(txt, xt, yt, t=3.0, al="i", color=co, inter=1.2)
        h.flecha([(xt - 0.8, yt), (xp, yp)], color=co, g=0.2, tam=1.6)
    # cotas
    xc = xa - 6.0
    for q in (y_vig, y_tra, y_par):
        h.linea(xa - p / 2 - 0.6, q, xc - 1.2, q, color=GRIS, g=0.15)
    h.cota_v(y_vig, y_tra, xc, "0,32 a 0,86", t=2.9, dx=-2.6, rot=90)
    h.cota_v(y_tra, y_par, xc, cm(ALTO_BAJO), t=3.3, dx=-2.6, rot=90)
    yc = y_par + 11.0
    for q in (xa, xm, xb):
        h.linea(q, y_par + 7.1, q, yc + 1.2, color=GRIS, g=0.15)
    h.cota_h(xa, xm, yc, "≈ 0,60 m", t=3.3, dy=3.4)
    h.cota_h(xm, xb, yc, "≈ 0,60 m", t=3.3, dy=3.4)
    # corte visto desde arriba
    yq = yc + 17.6
    h.texto("Visto desde arriba", x + 4, yq - 9.0, t=3.1, negrita=True, al="i")
    for q in (xa, xb):
        h.rect(q - p / 2, yq - 3.0, q + p / 2, yq + 3.0, color=None, relleno=ALU)
    for x0, x1, dy, co in ((xa + p / 2, xm + 1.4, -1.5, OSCURO), (xm - 1.4, xb - p / 2, 1.5, AZUL)):
        h.linea(x0, yq + dy, x1, yq + dy, color=co, g=0.7)
        for q in (x0 + 0.7, x1 - 0.7):
            h.rect(q - 0.7, yq + dy - 0.9, q + 0.7, yq + dy + 0.9, color=None, relleno=ALU_CL if co == AZUL else ALU)
    corre(h, xm + 12.0, yq + 4.9, -1, 9.0, AZUL, g=0.4, tam=2.2)
    h.texto("fija", (xa + xm) / 2, yq - 4.4, t=2.9, color=OSCURO)
    h.texto("corrediza", xm + 12.0, yq - 1.6, t=2.9, color=AZUL)
    h.texto("afuera", xb + 4.0, yq - 2.2, t=2.8, color=GRIS, al="i")
    h.texto("adentro", xb + 4.0, yq + 2.6, t=2.8, color=GRIS, al="i")


def notas(h, x, y, ancho):
    h.texto("NOTAS", x + 4, y + 6.4, t=3.8, negrita=True, al="i")
    lista = ["Medidas en metros, a ejes de los perfiles. Medir en obra antes de fabricar, con la protección gota de agua ya colocada.",
             "Estructura de aluminio fijada al parapeto, a las columnas y a las viguetas. El vidriero define perfiles, vidrio y fijaciones para el viento de un tercer piso.",
             "Las dos esquinas del frente no tienen columna: llevan parante de esquina.",
             "Las lunas de arriba son rectangulares. El marco superior absorbe la pendiente del techo, unos 2 cm por luna.",
             "El tubo de E2 sale por una luna fija. Medir su posición antes de cortarla."]
    t, inter = 3.1, 1.27
    q = y + 10.6
    for i, txt in enumerate(lista, 1):
        lineas, act = [], ""
        for pal in txt.split():
            if h.ancho((act + " " + pal).strip(), t) > ancho - 12.5:
                lineas.append(act)
                act = pal
            else:
                act = (act + " " + pal).strip()
        lineas.append(act)
        alto = len(lineas) * t * inter
        h.texto("%d." % i, x + 4, q + t * inter / 2, t=t, al="i", negrita=True)
        h.texto("\n".join(lineas), x + 9, q + alto / 2, t=t, al="i", inter=inter)
        q += alto + 1.7
    return q


def aviso_film(h, x, y, x1, y1):
    h.rect(x, y, x1, y1, color=None, relleno=ROJO)
    cx = (x + x1) / 2
    h.texto("TODAS LAS LUNAS LLEVAN\nFILM ANTIRRUPTURA", cx, y + (y1 - y) * 0.36, t=5.2, negrita=True, color=BLANCO, inter=1.18)
    h.texto("Si una luna se rompe, los pedazos quedan\npegados al film y no caen sobre las personas.", cx, y + (y1 - y) * 0.78, t=3.3, color=BLANCO)


def rotulo(h, x, y, x1, y1):
    h.rect(x, y, x1, y + 15.5, color=None, relleno=NEGRO)
    cx = (x + x1) / 2
    h.texto("MEDIDAS DE LUNAS", cx, y + 5.8, t=5.6, negrita=True, color=BLANCO)
    h.texto("Cerramiento de la azotea, tercer piso", cx, y + 11.6, t=3.2, color=BLANCO)
    xm = x + 60.0
    h.linea(xm, y + 15.5, xm, y1, g=0.2)
    h.texto("Jr. San Miguel, Huambo\nVistas a escala 1/%d en hoja A3\nPlanta y otros detalles: plano L-01\nDiciembre 2026" % ESCALA,
            x + 4, y + 15.5 + (y1 - y - 15.5) / 2, t=3.0, al="i", inter=1.45)
    ym = (y + 15.5 + y1) / 2
    h.texto("L-02", (xm + x1) / 2, ym - 3.0, t=7.2, negrita=True)
    h.texto("Versión 2", (xm + x1) / 2, ym + 4.4, t=3.2)


def generar():
    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, "Plano_Lunas_Medidas_por_Vano_A3.pdf")
    h = Hoja(ruta)
    h.c.setTitle("Medidas de lunas por vano - Azotea")
    L = lados()
    x0, y0, x1, y1 = 10.0, 10.0, 410.0, 287.0
    xd, xc, xn = 322.0, 273.0, 164.0                 # columna derecha; croquis y leyenda; división Norte / Sur
    yf1, yf2, yf3 = 82.0, 161.0, 243.5               # Este / Oeste / Norte y Sur / cuadro
    yn, yv, yr = 134.0, 209.0, 243.5                 # módulo / notas / film / rótulo
    piso = 18.0
    bajo = PARAPETO / 2

    yp = yf1 - piso
    a, b = vista(h, 24.5, yp, L["este"])
    encabezado(h, x0 + 4, y0 + 7.4, "LADO ESTE")
    alto_abajo(h, a - 6.6, yp, a)
    h.texto("NORTE", a - 2.0, yp + bajo, t=2.7, negrita=True, color=GRIS, al="d")
    h.texto("SUR", b - 2.4, yp + PARAPETO + 8.0, t=2.7, negrita=True, color=GRIS)

    yp = yf2 - piso
    a, b = vista(h, 20.5, yp, L["oeste"])
    encabezado(h, x0 + 4, yf1 + 7.4, "LADO OESTE", "Alturas con * sin medir: medirlas antes de fabricar.")
    alto_abajo(h, b + 6.6, yp, b)
    h.texto("SUR", a - 1.6, yp + bajo, t=2.7, negrita=True, color=GRIS, al="d")
    h.texto("NORTE", b + 2.0, yp + bajo, t=2.7, negrita=True, color=GRIS, al="i")

    yp = yf3 - piso
    a, b = vista(h, 23.6, yp, L["norte"])
    encabezado(h, x0 + 4, yf2 + 7.4, "LADO NORTE (FRONTAL)")
    alto_abajo(h, a - 6.6, yp, a)
    h.texto("OESTE", a - 2.0, yp + bajo, t=2.7, negrita=True, color=GRIS, al="d")
    h.texto("ESTE", b + 1.8, yp + bajo, t=2.7, negrita=True, color=GRIS, al="i")
    a, b = vista(h, 173.4, yp, L["sur"])
    encabezado(h, xn + 4, yf2 + 7.4, "LADO SUR")
    alto_abajo(h, a - 3.8, yp, a + P.SUR_COLUMNA * K)
    h.texto("ESTE", a + 2.6, yp + PARAPETO + 8.0, t=2.7, negrita=True, color=GRIS)

    cuadro(h, x0, yf3, xd)
    ubicacion(h, xc, yf1)
    leyenda(h, xc, yf2)
    modulo(h, xd, y0)
    notas(h, xd, yn, x1 - xd)
    aviso_film(h, xd, yv, x1, yr)
    rotulo(h, xd, yr, x1, y1)
    for q in ((x0, yf1, xd, yf1), (x0, yf2, xd, yf2), (x0, yf3, xd, yf3), (xd, y0, xd, y1), (xc, yf1, xc, yf3), (xn, yf2, xn, yf3),
              (xd, yn, x1, yn)):
        h.linea(*q, g=0.35)
    h.rect(x0, y0, x1, y1, g=0.7)
    h.c.showPage()
    h.c.save()
    return ruta


if __name__ == "__main__":
    print(generar())
