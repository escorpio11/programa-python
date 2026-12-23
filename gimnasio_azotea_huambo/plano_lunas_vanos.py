# -*- coding: utf-8 -*-
"""Medidas de las lunas de cada vano: una hoja A3 con la vista de los cuatro lados (1/40).

    python3 plano_lunas_vanos.py   ->  salida_lunas/Plano_Lunas_Medidas_por_Vano_A3.pdf

Los anchos de vano y las alturas libres se leen de plano_lunas.py (plano a mano del propietario).
Aquí solo se decide el reparto: alto de la parte baja, número de hojas y cuáles corren.
Todas las vistas son desde adentro, de izquierda a derecha; los vanos se numeran girando a la derecha.
"""
import math
import os
from decimal import ROUND_HALF_UP, Decimal

import plano_lunas as P
from plano_lunas import (ACERO, AZUL, AZUL_CL, BLANCO, CONCRETO, GRIS, GRIS_CL, NEGRO, ROJO, SALIDA, VINILO, VIOLETA,
                         VIOLETA_CL, Hoja)
from reportlab.lib.colors import HexColor

# --------------------------------------------------------------------------- DATOS DEL REPARTO
ALTO_BAJO = 0.95                    # alto de fijas y corredizas: el mismo en todos los vanos (m)
REPARTO = {                         # F = fija, C = corrediza; vistas desde adentro, de izquierda a derecha
    "N1": "FCCFFCCF",
    "E1": "FC", "E2": "FCCF", "E3": "FCCF", "E4": "FCCF",
    "S1": "FCCF",
    "O1": "FC", "O2": "FCCF", "O3": "FCCF", "O4": "CF",
}
ESPEJO = ("O2", "O3")               # los dos vanos intermedios del lado Oeste
TUBO = "E2"                         # vano con la salida de tubo a prever (sale por la primera hoja, que es fija)

ESCALA = 40
K = 1000 / ESCALA                   # mm de papel por metro
BANDA, PARAPETO = 4.5, 5.8          # franja de vigueta y de parapeto que se dibuja (mm de papel)
FIJA_CL, BAT_CL, BAT_VI = HexColor("#EDEEF0"), HexColor("#EEF6FC"), HexColor("#F5EFFA")
GRIS_OSC = HexColor("#3B3E45")


def cm(v):
    """Redondeo al centímetro (0.585 -> 0,59) con coma decimal."""
    return str(Decimal(str(round(v, 6))).quantize(Decimal("0.01"), ROUND_HALF_UP)).replace(".", ",")


def mm(v):
    """Ancho de hoja al milímetro (así las hojas suman el vano); sin tercer decimal si es cero."""
    t = str(Decimal(str(round(v, 6))).quantize(Decimal("0.001"), ROUND_HALF_UP)).replace(".", ",")
    return t[:-1] if t.endswith("0") else t


# --------------------------------------------------------------------------- vanos
def vano(cod, ancho, hi, hd, medidas=(True, True)):
    return dict(tipo="vano", cod=cod, w=ancho, hi=hi, hd=hd, med=medidas, hojas=REPARTO[cod], espejo=cod in ESPEJO)


def macizo(ancho):
    return dict(tipo="macizo", w=ancho)


def lados():
    """Los cuatro lados vistos desde adentro."""
    ev, ec = ([w for t, w in P.ESTE if t == q] for q in "vc")
    ov, oc = ([w for t, w in P.OESTE if t == q] for q in "vc")
    a, b, no = P.ALT_ESTE, P.ALT_OESTE, (False, False)
    este = [vano("E1", ev[0], a[0], a[1]), macizo(ec[0]), vano("E2", ev[1], a[2], a[3]), macizo(ec[1]),
            vano("E3", ev[2], a[4], a[5]), macizo(ec[2]), vano("E4", ev[3], a[6], a[7]), macizo(ec[3])]
    oeste = [macizo(0.25), vano("O1", P.VANO_OESTE_4, b[7], b[6], no), macizo(P.FONDO_COL), vano("O2", ov[2], b[5], b[4], no),
             macizo(oc[1]), vano("O3", ov[1], b[3], b[2], no), macizo(oc[0]), vano("O4", ov[0], b[1], b[0], (False, True))]
    norte = [vano("N1", P.ANCHO_NORTE, P.ALT_NORTE_VIGUETA, P.ALT_NORTE_VIGUETA)]
    sur = [macizo(P.SUR_COLUMNA), vano("S1", P.SUR_VANO, *P.ALT_SUR), macizo(0.15)]
    out = dict(norte=norte, este=este, sur=sur, oeste=oeste)
    for tramos in out.values():                      # alto de la vigueta sobre columnas y muros
        for i, e in enumerate(tramos):
            if e["tipo"] == "macizo":
                izq = tramos[i - 1] if i else None
                der = tramos[i + 1] if i + 1 < len(tramos) else None
                e["hi"] = izq["hd"] if izq else der["hi"]
                e["hd"] = der["hi"] if der else izq["hd"]
    return out


def hojas(v):
    """Medidas de cada hoja: ancho y alto izquierdo/derecho de la batiente que va encima."""
    n = len(v["hojas"])
    alto = [v["hi"] + (v["hd"] - v["hi"]) * i / n - ALTO_BAJO for i in range(n + 1)]
    return [dict(tipo=t, w=v["w"] / n, bi=alto[i], bd=alto[i + 1]) for i, t in enumerate(v["hojas"])]


def cuenta(tramos):
    s = "".join(v["hojas"] for v in tramos if v["tipo"] == "vano")
    return s.count("F"), s.count("C"), len(s)


# --------------------------------------------------------------------------- piezas
def giro(h, cx, cy, r, color):
    """Flecha curva de la batiente, como en el bosquejo.  Ocupa 2,2 r de alto."""
    arco = [(cx + r * math.cos(t), cy + 1.07 * r * math.sin(t)) for t in [math.radians(-80 + 150 * j / 14) for j in range(15)]]
    h.flecha(arco[:-1] + [(cx - 0.45 * r, cy + 1.14 * r)], color=color, g=0.35, tam=max(1.15, 0.72 * r))


def alto_en_linea(h, x, y0, y1, txt, fondo, t=2.7):
    """Alto de la batiente escrito sobre la línea que la divide de la siguiente (como una cota)."""
    y, w = (y0 + y1) / 2, h.ancho(txt, t) / 2 + 0.45
    h.rect(x - 1.2, y - w, x + 1.2, y + w, color=None, relleno=fondo)
    h.texto(txt, x, y, t=t, rot=90)


def corre(h, cx, cy, sentido, largo, color):
    h.flecha([(cx - sentido * largo / 2, cy), (cx + sentido * largo / 2, cy)], color=color, g=0.55, tam=2.9)


def placa(h, x, y, txt, color=NEGRO, w=9.0, a=4.6):
    h.rect(x - w / 2, y - a / 2, x + w / 2, y + a / 2, color=BLANCO, g=0.4, relleno=color)
    h.texto(txt, x, y, t=3.5, negrita=True, color=BLANCO)


def circulo(h, x, y, v, medida):
    h.elipse(x, y, 6.5, 2.9, color=ROJO, g=0.4, relleno=BLANCO, guion=None if medida else (1.2, 0.75))
    h.texto(cm(v) + (" m" if medida else " *"), x, y, t=3.0, negrita=True)


def alto_libre(h, x, y_sup, y_inf, xc, yc, v, medida):
    """Altura libre: flecha doble roja entre parapeto y vigueta, con su valor en círculo encima."""
    h.linea(x, y_inf - 1, x, y_sup + 1, color=BLANCO, g=1.0)
    ym = (y_sup + y_inf) / 2
    for q in (y_sup + 0.35, y_inf - 0.45):
        h.flecha([(x, ym), (x, q)], color=ROJO, g=0.22, tam=1.7)
    h.linea(x, y_sup, x, yc + 1.5, color=ROJO, g=0.18)
    circulo(h, xc, yc, v, medida)


# --------------------------------------------------------------------------- vista de un lado
def vista(h, x0, y_par, tramos):
    Y = lambda a: y_par - a * K
    y_tra = Y(ALTO_BAJO)
    x, pos = x0, []
    for e in tramos:
        pos.append((e, x, x + e["w"] * K))
        x += e["w"] * K
    x1 = x

    # -- vigueta (límite superior de las lunas)
    borde = [q for e, a, b in pos for q in ((a, Y(e["hi"])), (b, Y(e["hd"])))]
    h.poli(borde + [(q[0], q[1] - BANDA) for q in reversed(borde)], color=None, relleno=VINILO, cerrada=True)
    # -- lo ya construido: parapeto, columnas y muros
    h.achurado([(x0, y_par), (x1, y_par), (x1, y_par + PARAPETO), (x0, y_par + PARAPETO)], sep=1.7, borde=0)
    h.linea(x0, y_par + PARAPETO, x1, y_par + PARAPETO, g=0.2)
    for e, a, b in pos:
        if e["tipo"] == "macizo":
            h.achurado([(a, Y(e["hi"])), (b, Y(e["hd"])), (b, y_par + PARAPETO), (a, y_par + PARAPETO)], sep=1.5, borde=0.45)

    for i, (v, a, b) in enumerate(pos):
        if v["tipo"] != "vano":
            continue
        co, cl, cb = (VIOLETA, VIOLETA_CL, BAT_VI) if v["espejo"] else (AZUL, AZUL_CL, BAT_CL)
        lista = hojas(v)
        angosta = lista[0]["w"] * K < 18
        recta = abs(v["hi"] - v["hd"]) < 1e-9
        baja = (min(v["hi"], v["hd"]) - ALTO_BAJO) * K < 11      # batientes de poca altura
        pendientes = []
        q0 = a
        for j, o in enumerate(lista):
            q1 = q0 + o["w"] * K
            cx = (q0 + q1) / 2
            ys0, ys1 = y_tra - o["bi"] * K, y_tra - o["bd"] * K
            # batiente
            h.poli([(q0, y_tra), (q1, y_tra), (q1, ys1), (q0, ys0)], color=co, g=0.35, relleno=cb, cerrada=True)
            alto_m = y_tra - (ys0 + ys1) / 2
            txt = "%s × %s" % (mm(o["w"]), cm(o["bi"])) if recta else mm(o["w"])
            if baja and not angosta:                      # flecha y ancho uno al lado del otro
                r, t = 1.5, 2.7 if recta else 2.8
                w = h.ancho(txt, t)
                xg = cx - (1.45 * r + 1.0 + w) / 2 + (0.8 if j == 0 and not recta else -0.8 if j == len(lista) - 1 and not recta else 0)
                giro(h, xg + 0.45 * r, y_tra - alto_m / 2, r, co)
                h.texto(txt, xg + 1.45 * r + 1.0 + w / 2, y_tra - alto_m / 2, t=t)
            else:                                         # flecha encima y ancho debajo
                r = 1.3 if baja else 2.6
                yt = y_tra - (1.95 if baja else 2.6)
                dx = 0 if not angosta else 0.9 if j == 0 else -0.9
                h.texto(txt, cx + dx, yt, t=2.6 if angosta else 2.9)
                giro(h, cx + dx - 0.25 * r, (y_tra - alto_m + yt - 1.4) / 2, r, co)
            if not recta:
                pendientes.append((q0 + 2.0 if j == 0 else q0, ys0, o["bi"], cb))
                if j == len(lista) - 1:
                    pendientes.append((q1 - 1.9, ys1, o["bd"], cb))
            # parte baja
            fija = o["tipo"] == "F"
            h.rect(q0, y_tra, q1, y_par, color=co, g=0.35, relleno=FIJA_CL if fija else cl)
            medida = "%s × %s" % (mm(o["w"]), cm(ALTO_BAJO))
            if not fija:
                izq = j > 0 and v["hojas"][j - 1] == "F"         # corre hacia la fija vecina
                corre(h, cx, y_tra + 4.0, -1 if izq else 1, min(9.0, o["w"] * K - 4), co)
            if angosta:
                ym = (y_tra + y_par) / 2 + (0 if fija else 2.6)
                h.texto("%s\n%s" % ("FIJA" if fija else "CORREDIZA", medida), cx, ym, t=2.75, rot=90, inter=1.5,
                        color=GRIS_OSC if fija else co, negrita=True)
            else:
                sube = 5.4 if v["cod"] == TUBO and j == 0 else 0
                h.texto("FIJA" if fija else "CORREDIZA", cx, y_tra + 10.6 - sube, t=3.1 if fija else 2.85, negrita=True,
                        color=GRIS_OSC if fija else co)
                h.texto(medida, cx, y_tra + 15.6 - sube, t=3.1)
                if sube:
                    h.elipse(q1 - 3.6, y_tra + 17.8, 1.9, 1.9, color=NEGRO, g=0.4, relleno=BLANCO, guion=(0.9, 0.55))
                    h.texto("salida\nde tubo", q1 - 6.6, y_tra + 17.8, t=2.8, al="d", inter=1.2)
            q0 = q1
        # marco del vano y unión de los dos juegos de hojas del lado Norte
        h.poli([(a, y_par), (a, Y(v["hi"])), (b, Y(v["hd"])), (b, y_par)], color=co, g=0.6, cerrada=True)
        h.linea(a, y_tra, b, y_tra, color=co, g=0.6)
        if len(lista) == 8:
            h.linea((a + b) / 2, Y(v["hi"]), (a + b) / 2, y_par, color=co, g=0.9)
        for xl, ys, alto, fondo in pendientes:
            alto_en_linea(h, xl, y_tra, ys, cm(alto), fondo)
        # código y ancho del vano
        yc = y_par + PARAPETO + 4.6
        for q in (a, b):
            h.linea(q, y_par + PARAPETO + 0.6, q, yc + 1.3, color=GRIS, g=0.15)
        h.cota_h(a, b, yc, cm(v["w"]) + " m", t=3.6, dy=3.4, negrita=True)
        if v["espejo"]:
            t = "LUNA TIPO ESPEJO, refleja hacia adentro"
            w = h.ancho(t, 3.0, True)
            xp = (a + b) / 2 - (w + 11.5) / 2 + 4.5
            placa(h, xp, y_par + PARAPETO / 2, v["cod"], color=VIOLETA)
            h.texto(t, xp + 6.6, y_par + PARAPETO / 2, t=3.0, negrita=True, color=VIOLETA, al="i", fondo=BLANCO)
        else:
            placa(h, (a + b) / 2, y_par + PARAPETO / 2, v["cod"])
            if b - a > 95:
                h.texto("parapeto", (a + b) / 2 + 12.5, y_par + PARAPETO / 2, t=2.9, al="i", fondo=BLANCO)

    # -- vigueta: cordón inferior por encima de las lunas
    h.poli(borde, color=ACERO, g=0.9)
    v, a, b = max((q for q in pos if q[0]["tipo"] == "vano"), key=lambda q: q[2] - q[1])
    ya, yb = Y(v["hi"]), Y(v["hd"])
    h.texto("vigueta", (a + b) / 2, (ya + yb) / 2 - BANDA / 2 - 0.2, t=2.9, color=ACERO, rot=-math.degrees(math.atan2(yb - ya, b - a)))
    # -- alturas libres
    for i, (v, a, b) in enumerate(pos):
        if v["tipo"] != "vano":
            continue
        for lado, xb, alto, med, vecino in ((-1, a, v["hi"], v["med"][0], i - 1), (1, b, v["hd"], v["med"][1], i + 1)):
            compartida = 0 < vecino < len(pos) - 1       # columna entre dos vanos: dos círculos, uno a cada lado
            col = pos[vecino] if 0 <= vecino < len(pos) else None
            xl = xb + lado * (1.5 if col else 2.4)
            xc = (col[1] + col[2]) / 2 - lado * 6.9 if compartida else xl
            y_sup = Y(alto)
            h_banda = min(Y(alto), Y(v["hi"] if lado < 0 else v["hd"])) - BANDA
            alto_libre(h, xl, y_sup, y_par, xc, h_banda - 4.0, alto, med)
    return x0, x1, y_tra


def cadena_vertical(h, x, y_par, bat, xp):
    """Alto de la parte baja y de la batiente en un extremo de la vista (xp = borde del vano)."""
    y_tra = y_par - ALTO_BAJO * K
    y_sup = y_tra - bat * K
    s = 1 if x > xp else -1
    for q in (y_par, y_tra, y_sup):
        h.linea(xp + s * 0.8, q, x + s * 1.2, q, color=GRIS, g=0.15)
    h.cota_v(y_tra, y_par, x, cm(ALTO_BAJO), t=3.1, dx=s * 2.6, rot=90)
    h.cota_v(y_sup, y_tra, x, cm(bat), t=3.1, dx=s * 2.6, rot=90)


def encabezado(h, x, y, nombre, tramos, aviso=None):
    f, c, b = cuenta(tramos)
    h.texto(nombre, x, y, t=4.8, negrita=True, al="i")
    w = h.ancho(nombre, 4.8, True)
    h.texto("visto desde adentro", x + w + 3.2, y + 0.3, t=3.2, color=GRIS, al="i")
    h.texto("Abajo: %d fijas y %d corredizas. Arriba: %d batientes." % (f, c, b), x, y + 5.6, t=3.2, al="i")
    if aviso:
        w2 = h.ancho("Abajo: %d fijas y %d corredizas. Arriba: %d batientes." % (f, c, b), 3.2)
        h.texto(aviso, x + w2 + 5.0, y + 5.6, t=3.2, color=ROJO, negrita=True, al="i")


def extremos(h, x0, x1, y_par, izq, der):
    y = y_par + PARAPETO / 2
    h.texto(izq, x0 - 2.0, y, t=2.8, negrita=True, color=GRIS, al="d")
    h.texto(der, x1 + 2.0, y, t=2.8, negrita=True, color=GRIS, al="i")


# --------------------------------------------------------------------------- columna derecha
def ubicacion(h, x, y):
    """Croquis de la planta con el código de cada vano."""
    h.texto("UBICACIÓN DE LOS VANOS", x + 4, y + 6.0, t=3.8, negrita=True, al="i")
    k = 3.3
    px, py = x + 13.0, y + 15.0
    X, Yp = (lambda q: px + q * k), (lambda q: py + q * k)
    A, L, T = P.ANCHO_NORTE, P.LARGO, 0.15
    h.rect(X(0), Yp(0), X(A), Yp(L), color=None, relleno=BLANCO)

    def tramo(a, b, c, d, cod, dx, dy):
        co = VIOLETA if cod in ESPEJO else AZUL
        h.linea(X(a), Yp(b), X(c), Yp(d), color=co, g=1.0)
        h.texto(cod, X((a + c) / 2) + dx, Yp((b + d) / 2) + dy, t=3.1, negrita=True, color=co)

    tramo(0, 0, A, 0, "N1", 0, -3.0)
    q, i = 0.0, 1
    for t, w in P.ESTE:
        if t == "v":
            tramo(A, q, A, q + w, "E%d" % i, 4.6, 0)
            i += 1
        else:
            h.rect(X(A - 0.36), Yp(q), X(A + 0.08), Yp(q + w), color=None, relleno=NEGRO)
        q += w
    q, i = 0.0, 4
    for t, w in P.OESTE:
        if t == "v":
            tramo(0, q, 0, q + w, "O%d" % i, -4.6, 0)
            i -= 1
        else:
            h.rect(X(-0.08), Yp(q), X(0.36), Yp(q + w), color=None, relleno=NEGRO)
        q += w
    h.rect(X(-0.08), Yp(q), X(P.COL_OESTE_ANCHO), Yp(q + P.FONDO_COL), color=None, relleno=NEGRO)
    q += P.FONDO_COL
    r = P.RETIRO_SO + 0.1
    tramo(r, q, r, q + P.VANO_OESTE_4, "O1", -4.6 - r * k, 0)
    q += P.VANO_OESTE_4
    xs = A - P.SUR_COLUMNA - P.SUR_VANO
    h.poli([(X(r), Yp(q)), (X(r), Yp(L)), (X(xs), Yp(L))], color=NEGRO, g=1.2)
    tramo(xs, L, A - P.SUR_COLUMNA, L, "S1", 0, 3.4)
    # desde dónde se mira
    cx, cy = X(A / 2), Yp(6.6)
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        h.flecha([(cx + dx * 1.6, cy + dy * 1.6), (cx + dx * 6.4, cy + dy * 6.4)], color=GRIS, g=0.3, tam=1.9)
    h.elipse(cx, cy, 1.1, 1.1, color=None, relleno=GRIS)
    h.texto("se mira\ndesde\nadentro", cx, Yp(11.2), t=2.8, color=GRIS)
    # norte
    nx, ny = x + 50.0, y + 18.0
    h.poli([(nx, ny - 4.6), (nx - 1.9, ny + 3.4), (nx, ny + 1.9)], color=NEGRO, g=0.2, relleno=NEGRO, cerrada=True)
    h.poli([(nx, ny - 4.6), (nx + 1.9, ny + 3.4), (nx, ny + 1.9)], color=NEGRO, g=0.2, relleno=BLANCO, cerrada=True)
    h.texto("N", nx + 4.6, ny - 0.6, t=4.0, negrita=True)
    # total de lunas
    f = c = b = 0
    for tr in lados().values():
        a1, a2, a3 = cuenta(tr)
        f, c, b = f + a1, c + a2, b + a3
    tx = x + 46.5
    h.texto("TOTAL", tx, y + 30.0, t=3.4, negrita=True, al="i")
    for i, (n, t) in enumerate(((f, "fijas"), (c, "corredizas"), (b, "batientes"))):
        yq = y + 37.0 + i * 7.6
        h.texto(str(n), tx, yq, t=5.6, negrita=True, color=GRIS_OSC if i == 0 else AZUL, al="i")
        h.texto(t, tx + 8.2, yq + 0.5, t=3.2, al="i")
    h.linea(tx, y + 57.2, x + 73.0, y + 57.2, color=GRIS, g=0.2)
    h.texto("%d lunas" % (f + c + b), tx, y + 61.0, t=3.4, al="i", negrita=True)


def leyenda(h, x, y):
    h.texto("LEYENDA", x + 4, y + 6.0, t=3.8, negrita=True, al="i")
    xs, xt, w = x + 4, x + 20.5, 13.0
    q = y + 13.2
    h.rect(xs, q - 2.4, xs + w, q + 2.4, color=AZUL, g=0.35, relleno=FIJA_CL)
    h.texto("Fija: no se mueve", xt, q, t=3.1, al="i")
    q += 6.7
    h.rect(xs, q - 2.4, xs + w, q + 2.4, color=AZUL, g=0.35, relleno=AZUL_CL)
    corre(h, xs + w / 2, q, 1, 8.0, AZUL)
    h.texto("Corrediza: corre según la flecha", xt, q, t=3.1, al="i")
    q += 9.2
    h.rect(xs, q - 3.2, xs + w, q + 3.2, color=AZUL, g=0.35, relleno=BAT_CL)
    giro(h, xs + w / 2 - 0.5, q - 0.1, 2.1, AZUL)
    h.texto("Batiente: todas las de arriba,\nninguna fija. Su alto va escrito\nen cada lado", xt, q, t=3.1, al="i", inter=1.2)
    q += 10.0
    circulo(h, xs + 6.5, q, 1.27, True)
    h.texto("Altura libre, del parapeto\na la vigueta", xt, q, t=3.1, al="i", inter=1.2)
    q += 8.6
    circulo(h, xs + 6.5, q, 1.31, False)
    h.texto("Altura sin medir: se tomó\nla del lado Este", xt, q, t=3.1, al="i", inter=1.2)


def notas(h, x, y):
    h.texto("NOTAS", x + 4, y + 6.0, t=3.8, negrita=True, al="i")
    lista = ["Medidas en metros. Medir en obra antes de\ncortar, con la protección gota de agua ya\ncolocada sobre el parapeto.",
             "En cada vano las hojas son iguales. Medidas\nsin descontar perfiles ni traslapes.",
             "En E2 el tubo sale por la luna fija: medir su\nposición antes de cortarla."]
    q = y + 9.6
    for i, t in enumerate(lista, 1):
        alto = (t.count("\n") + 1) * 3.0 * 1.28
        h.texto("%d." % i, x + 4, q + 1.92, t=3.0, al="i", negrita=True)
        h.texto(t, x + 8.5, q + alto / 2, t=3.0, al="i")
        q += alto + 1.8


def rotulo(h, x, y, x1, y1):
    h.rect(x, y, x1, y + 15.0, color=NEGRO, g=0.35, relleno=NEGRO)
    cx = (x + x1) / 2
    h.texto("MEDIDAS DE LUNAS", cx, y + 5.8, t=5.4, negrita=True, color=BLANCO)
    h.texto("Cerramiento de la azotea", cx, y + 11.4, t=3.2, color=BLANCO)
    xm = x + 50.0
    h.linea(xm, y + 15.0, xm, y1, g=0.2)
    h.texto("Jr. San Miguel, Huambo\nVistas: 1/%d en hoja A3\nPlanta y detalles: plano L-01\nDiciembre 2026" % ESCALA,
            x + 4, (y + 15.0 + y1) / 2, t=2.9, al="i", inter=1.42)
    h.texto("L-02", (xm + x1) / 2, (y + 15.0 + y1) / 2, t=7.4, negrita=True)


def generar():
    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, "Plano_Lunas_Medidas_por_Vano_A3.pdf")
    h = Hoja(ruta)
    h.c.setTitle("Medidas de lunas por vano - Azotea")
    L = lados()
    x0, y0, x1, y1 = 10.0, 10.0, 410.0, 287.0
    xd, xn = 334.0, 199.0                            # columna derecha; división Norte / Sur
    yf1, yf2, yf3 = 88.0, 177.0, 271.0
    yd1, yd2, yd3 = yf1 + 69.5, yf1 + 122.5, y1 - 33.0

    # Este
    yp = yf1 - 18.0
    a, b, _ = vista(h, 27.2, yp, L["este"])
    encabezado(h, x0 + 4, y0 + 7.0, "LADO ESTE", L["este"])
    extremos(h, a, b, yp, "NORTE", "SUR")
    cadena_vertical(h, a - 7.0, yp, P.ALT_ESTE[0] - ALTO_BAJO, a)
    cadena_vertical(h, b + 5.0, yp, P.ALT_ESTE[-1] - ALTO_BAJO, b - P.ESTE[-1][1] * K)
    # Oeste
    yp = yf2 - 18.0
    a, b, _ = vista(h, 23.0, yp, L["oeste"])
    encabezado(h, x0 + 4, yf1 + 7.0, "LADO OESTE", L["oeste"], "Alturas con * sin medir: medirlas antes de cortar las batientes.")
    extremos(h, a, b, yp, "SUR", "NORTE")
    cadena_vertical(h, b + 7.0, yp, P.ALT_OESTE[0] - ALTO_BAJO, b)
    # Norte
    yp = yf3 - 18.0
    a, b, _ = vista(h, 24.8, yp, L["norte"])
    encabezado(h, x0 + 4, yf2 + 7.0, "LADO NORTE (FRONTAL)", L["norte"])
    extremos(h, a, b, yp, "OESTE", "ESTE")
    cadena_vertical(h, a - 7.0, yp, P.ALT_NORTE_VIGUETA - ALTO_BAJO, a)
    # Sur
    a, b, _ = vista(h, 211.5, yp, L["sur"])
    encabezado(h, xn + 4, yf2 + 7.0, "LADO SUR", L["sur"])
    extremos(h, a, b, yp, "ESTE", "")
    cadena_vertical(h, a - 4.6, yp, P.ALT_SUR[0] - ALTO_BAJO, a + P.SUR_COLUMNA * K)

    # film antirruptura
    h.rect(x0, yf3, xd, y1, color=None, relleno=NEGRO)
    ym = (yf3 + y1) / 2
    h.texto("TODAS LAS LUNAS LLEVAN FILM ANTIRRUPTURA", x0 + 6, ym, t=6.0, negrita=True, color=BLANCO, al="i")
    h.texto("Si una luna se rompe, los pedazos quedan pegados\nal film y no caen sobre las personas.", xd - 6, ym, t=4.6, color=BLANCO, al="d")

    ubicacion(h, xd, yf1)
    leyenda(h, xd, yd1)
    notas(h, xd, yd2)
    rotulo(h, xd, yd3, x1, y1)
    for q in ((x0, yf1, x1, yf1), (x0, yf2, xd, yf2), (xd, yf1, xd, y1), (xd, yd1, x1, yd1), (xd, yd2, x1, yd2), (xd, yd3, x1, yd3),
              (xn, yf2, xn, yf3)):
        h.linea(*q, g=0.35)
    h.rect(x0, y0, x1, y1, g=0.7)
    h.c.showPage()
    h.c.save()
    return ruta


if __name__ == "__main__":
    print(generar())
    for nombre, tr in lados().items():
        for v in tr:
            if v["tipo"] == "vano":
                print("  %s  %s m  " % (v["cod"], cm(v["w"])) + "  ".join(
                    "%s %s×%s bat %s/%s" % (o["tipo"], mm(o["w"]), cm(ALTO_BAJO), cm(o["bi"]), cm(o["bd"])) for o in hojas(v)))
