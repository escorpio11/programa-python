# -*- coding: utf-8 -*-
"""Hoja L-03: perfiles, vidrio y fijaciones de las lunas, verificados con la norma peruana, en una hoja A3.

    python3 plano_lunas_perfiles.py   ->  salida_lunas/Plano_Lunas_Perfiles_A3.pdf

Todos los números de las tablas salen de verificacion_lunas.py.  Aquí solo se dibuja.
En los cortes el exterior queda a la izquierda, como en el detalle 2 de la hoja L-01.
"""
import math
import os

import plano_lunas_vanos as V
import verificacion_lunas as Q
from plano_lunas import (ABRE_CL, ACERO, ALU, AZUL, AZUL_CL, BLANCO, CONCRETO, FIJA_CL, GRIS, GRIS_CL, NEGRO, OSCURO, ROJO, SALIDA, VINILO,
                         VIOLETA, Hoja)
from reportlab.lib.colors import HexColor

VERDE = HexColor("#1E7A3C")
APERTURA = 0.30                     # m, lo máximo que se abre la batiente


def dec(v, n=1):
    return (("%." + str(n) + "f") % v).replace(".", ",")


# --------------------------------------------------------------------------- piezas
def tubo(h, x0, y0, x1, y1, pared, relleno=BLANCO):
    """Sección de un tubo: exterior y hueco, con la pared a escala."""
    h.rect(x0, y0, x1, y1, color=None, relleno=ALU)
    h.rect(x0 + pared, y0 + pared, x1 - pared, y1 - pared, color=None, relleno=relleno)


def rotular(h, txt, x, y, xp, yp, t=3.0, color=NEGRO, negrita=False, dy=0.0):
    """Texto con flecha hacia (xp, yp), que sale por el lado que mira al objeto.  dy: altura de salida respecto al centro."""
    h.texto(txt, x, y, t=t, al="i", color=color, negrita=negrita, inter=1.2)
    ini = x - 0.9
    if xp > x:
        lineas = txt.split("\n")
        i = min(range(len(lineas)), key=lambda j: abs((j - (len(lineas) - 1) / 2) * t * 1.2 - dy))
        ini = x + h.ancho(lineas[i], t, negrita) + 1.0
    h.flecha([(ini, y + dy), (xp, yp)], color=color, g=0.2, tam=1.6)


def girado(pts, cx, cy, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def tabla(h, x, y, anchos, cab, filas, alto=5.6, enc=8.4, t=3.0):
    """Tabla con cabecera negra.  Una celda es un texto o (texto, negrita, color)."""
    xs = [x]
    for w in anchos:
        xs.append(xs[-1] + w)
    h.rect(x, y, xs[-1], y + enc, color=None, relleno=NEGRO)
    for i, s in enumerate(cab):
        if i == 0:
            h.texto(s, xs[0] + 4, y + enc / 2, t=t, negrita=True, color=BLANCO, al="i", inter=1.12)
        else:
            h.texto(s, (xs[i] + xs[i + 1]) / 2, y + enc / 2, t=t, negrita=True, color=BLANCO, inter=1.12)
    y += enc
    for j, fila in enumerate(filas):
        yc = y + alto * (j + 0.5)
        if j:
            h.linea(x, yc - alto / 2, xs[-1], yc - alto / 2, color=GRIS_CL, g=0.15)
        for i, celda in enumerate(fila):
            s, ne, co = celda if isinstance(celda, tuple) else (celda, i == 0, NEGRO)
            if i == 0:
                h.texto(s, xs[0] + 4, yc, t=t, negrita=ne, color=co, al="i")
            else:
                h.texto(s, (xs[i] + xs[i + 1]) / 2, yc, t=t, negrita=ne, color=co)
    fin = y + alto * len(filas)
    for q in xs[1:-1]:
        h.linea(q, y, q, fin, color=GRIS_CL, g=0.15)
    return fin


CUMPLE = ("CUMPLE", True, VERDE)


# --------------------------------------------------------------------------- 1. corte
def corte(h, x, y):
    """Corte del vano más alto a escala 1/10, por el encuentro de la corrediza con la fija."""
    h.titulo(x + 3, y + 7.5, 1, "CORTE DEL VANO MÁS ALTO", "lado Sur y extremo Sur del Este, escala 1/10")
    k = 0.1                                                    # mm de papel por mm real
    ye, yp = x + 51.0, y + 248.0                               # cara exterior y borde superior del parapeto
    X, Y = (lambda a: ye + a * k), (lambda a: yp - a * k)
    alto = max(V.P.ALT_SUR) * 1000
    tra, arriba = V.ALTO_BAJO * 1000, alto - V.HOLGURA * 1000  # eje del travesaño y borde superior del cabezal
    f0, f1, a = 50.0, 50.0 + Q.TUBO.fondo, Q.TUBO.ancho        # el tubo, de frente a fondo, y su alto echado

    # zona de vigueta: cordones, estabilizador, correa, calamina y vinílico
    cx, cord, sup = (f0 + f1) / 2, 20.0, alto + 420
    h.rect(X(f0 - 6), Y(sup + 50), X(f0 + 6), Y(arriba + 2), color=None, relleno=VINILO)
    for b in (alto, sup - cord):
        h.rect(X(cx - 10), Y(b + cord), X(cx + 10), Y(b), color=ACERO, g=0.3, relleno=BLANCO)
    h.rect(X(cx - 5), Y(sup - cord), X(cx + 5), Y(alto + cord), color=None, relleno=ACERO)
    h.poli([(X(cx + 10), Y(alto + 10)), (X(cx + 385), Y(sup - 4))], color=ACERO, g=0.9)
    h.rect(X(f0 - 40), Y(sup + 50), X(cx + 440), Y(sup), color=ACERO, g=0.3, relleno=BLANCO)
    h.onda(X(f0 - 90), X(cx + 470), Y(sup + 62), amp=0.6, paso=5.0, color=NEGRO, g=0.4)

    for a0, a1, b0, b1 in ((f0 - 7, f1 + 7, alto - 5, alto), (f0 - 7, f0 - 1.5, alto - Q.ALA_HORQUILLA, alto),
                           (f1 + 1.5, f1 + 7, alto - Q.ALA_HORQUILLA, alto)):
        h.rect(X(a0), Y(b1), X(a1), Y(b0), color=None, relleno=ACERO)                              # horquilla

    # parapeto con su solera de concreto y la protección gota de agua
    h.achurado([(X(0), Y(0)), (X(150), Y(0)), (X(150), Y(-250)), (X(0), Y(-250))], sep=1.7, borde=0)
    h.rect(X(0), Y(0), X(150), Y(-100), color=None, relleno=CONCRETO)
    h.poli([(X(0), Y(-250)), (X(0), Y(0)), (X(150), Y(0)), (X(150), Y(-250))], g=0.45)
    h.linea(X(0), Y(-100), X(150), Y(-100), g=0.25)
    h.onda(X(-15), X(165), Y(-250), amp=0.7, paso=6.0, color=NEGRO, g=0.25)
    h.poli([(X(156), Y(-30)), (X(156), Y(3)), (X(f0), Y(3)), (X(-30), Y(-20)), (X(-30), Y(-48)), (X(-38), Y(-58))], color=NEGRO, g=0.7, punta=1)

    # estructura: marco de abajo, parante detrás, travesaño y cabezal
    h.rect(X(f0), Y(arriba - a), X(f1), Y(a + 5), color=None, relleno=GRIS_CL)
    pared = Q.TUBO.pared * k * 1.7                             # algo más gruesa para que se vea
    for b in (5.0, tra - a / 2, arriba - a):
        tubo(h, X(f0), Y(b + a), X(f1), Y(b), pared)
    # abajo: rieles, fija afuera y corrediza adentro
    r0, r1 = 62.0, 121.0
    for b0, b1 in ((5 + a, 5 + a + 24), (tra - a / 2 - 24, tra - a / 2)):
        h.rect(X(r0), Y(b1), X(r1), Y(b0), color=ALU, g=0.2, relleno=BLANCO)
    for q, cl, co in ((78.0, FIJA_CL, OSCURO), (105.0, ABRE_CL, AZUL)):
        b0, b1 = 5 + a + 8, tra - a / 2 - 8
        h.rect(X(q - 3.2), Y(b1 - 30), X(q + 3.2), Y(b0 + 30), color=co, g=0.18, relleno=cl)
        for c0, c1 in ((b0, b0 + 48), (b1 - 48, b1)):
            h.rect(X(q - 11), Y(c1), X(q + 11), Y(c0), color=None, relleno=co)
    # arriba: marco y batiente, cerrada y abierta
    m0, m1 = tra + a / 2, arriba - a
    for b0, b1 in ((m0, m0 + 22), (m1 - 22, m1)):
        h.rect(X(f0 + 2), Y(b1), X(f0 + 44), Y(b0), color=ALU, g=0.2, relleno=BLANCO)
    qb, b0, b1 = f0 + 14, m0 + 14, m1 - 12
    ang = math.asin(APERTURA * 1000 / (b1 - b0))
    vid = [(X(qb - 3.2), Y(b1 - 20)), (X(qb + 3.2), Y(b1 - 20)), (X(qb + 3.2), Y(b0 + 20)), (X(qb - 3.2), Y(b0 + 20))]
    marcos = [[(X(qb - 14), Y(c1)), (X(qb + 14), Y(c1)), (X(qb + 14), Y(c0)), (X(qb - 14), Y(c0))] for c0, c1 in ((b0, b0 + 45), (b1 - 45, b1))]
    gx, gy = X(qb), Y(b1 - 6)
    h.poli(girado(vid, gx, gy, ang), color=AZUL, g=0.18, relleno=ABRE_CL, cerrada=True, guion=(1.1, 0.7))
    for p in marcos:
        h.poli(girado(p, gx, gy, ang), color=AZUL, g=0.25, relleno=BLANCO, cerrada=True, guion=(1.1, 0.7))
    h.poli(vid, color=AZUL, g=0.18, relleno=ABRE_CL, cerrada=True)
    for p in marcos:
        h.poli(p, color=None, relleno=AZUL, cerrada=True)
    # recorrido y medida de la apertura
    r = (b1 - b0 - 6) * k
    arco = [(gx - (r + 2.2) * math.sin(ang * j / 12), gy + (r + 2.2) * math.cos(ang * j / 12)) for j in range(1, 12)]
    h.flecha(arco, color=AZUL, g=0.3, tam=2.0)
    xo = gx - r * math.sin(ang)
    yc = gy + r + 6.6
    h.linea(xo, gy + r * math.cos(ang) + 1.0, xo, yc + 1.2, color=GRIS, g=0.15)
    h.linea(gx, gy + r + 3.0, gx, yc + 1.2, color=GRIS, g=0.15)
    h.cota_h(xo, gx, yc, "máximo 30 cm", t=3.0, dy=3.0, color=AZUL)

    # alturas
    xc = x + 14.0
    for q in (0, tra, alto):
        h.linea(X(f0) - (1.0 if q else 13.0), Y(q), xc - 1.2, Y(q), color=GRIS, g=0.15)
    h.cota_v(Y(tra), Y(0), xc, V.cm(V.ALTO_BAJO), t=3.3, dx=-2.8, rot=90)
    h.cota_v(Y(alto), Y(tra), xc, V.cm(alto / 1000 - V.ALTO_BAJO), t=3.3, dx=-2.8, rot=90)
    h.texto("EXTERIOR", x + 32.0, Y(620), t=3.4, negrita=True, color=GRIS_CL)
    h.texto("INTERIOR", X(380), Y(620), t=3.4, negrita=True, color=GRIS_CL)

    # rótulos
    xt = X(150) + 9.0
    rotular(h, "Zona de vigueta:\nvinílico", x + 6, Y(sup - 120), X(f0 - 6), Y(sup - 120) - 1.8, dy=-1.8)
    h.texto("Estabilizador\nexistente", X(cx + 300), Y(alto + 90), t=3.0, al="i", inter=1.2, color=ACERO)
    h.flecha([(X(cx + 293), Y(alto + 120)), (X(cx + 185), Y(alto + 172))], color=ACERO, g=0.2, tam=1.6)
    for txt, b, qx, qy, co, ne in (
            ("Cabezal, fijado a\nla vigueta: detalle A", arriba - 60, X(f1 + 7), Y(arriba - a / 2), NEGRO, True),
            ("Batiente Serie 42:\ngira arriba y abre\nhacia afuera", 1430, X(qb + 3), Y(1430), AZUL, False),
            ("Travesaño", tra, X(f1), Y(tra), NEGRO, True),
            ("Parante, detrás", 800, X(f1), Y(800), NEGRO, True),
            ("Corrediza Serie 25,\nadentro, con tope\nantidescarrilamiento", 430, X(108.5), Y(430), AZUL, False),
            ("Fija Serie 25,\nafuera", 260, X(81.5), Y(260), OSCURO, False),
            ("Marco, anclado al\nparapeto: detalle B", 80, X(f1), Y(24), NEGRO, True),
            ("Parapeto existente", -160, X(150), Y(-160), NEGRO, False)):
        rotular(h, txt, xt, Y(b), qx, qy, color=co, negrita=ne)
    rotular(h, "Protección\ngota de agua", x + 6, Y(-130), X(-36), Y(-50), dy=-1.8)


# --------------------------------------------------------------------------- 2. perfiles y vidrio
def perfiles(h, x, y, x1):
    h.titulo(x + 3, y + 7.5, 2, "PERFILES Y VIDRIO", "medidas en mm, tubos a escala 1/2, aluminio 6063-T5")
    yb = y + 63.5                                              # línea de base de los dibujos
    k = 0.5
    # tubo de la estructura
    a, f, e = Q.TUBO.ancho * k, Q.TUBO.fondo * k, Q.TUBO.pared * k
    xa = x + 17.0
    tubo(h, xa, yb - f, xa + a, yb, e)
    h.cota_h(xa, xa + a, yb - f - 3.0, "38", t=3.2)
    h.cota_v(yb - f, yb, xa - 3.6, "82", t=3.2, dx=-2.4, rot=90)
    rotular(h, "2 mm", xa + a + 4.5, yb - f * 0.5, xa + a - e / 2, yb - f * 0.5, t=3.2)
    cx = xa + a / 2 + 3
    h.texto("ESTRUCTURA", cx, yb + 6.4, t=3.4, negrita=True)
    h.texto("Tubo 1½″ × 3¼″\nparantes, cabezal,\ntravesaño y marco", cx, yb + 15.4, t=3.0, inter=1.25)
    # montante
    a = Q.MONTANTE.ancho * k
    xm = x + 63.0
    tubo(h, xm, yb - a, xm + a, yb, max(0.5, Q.MONTANTE.pared * k))
    h.cota_h(xm, xm + a, yb - a - 3.0, "38", t=3.2)
    rotular(h, "1 mm", xm + a + 4.5, yb - a / 2, xm + a - 0.2, yb - a / 2, t=3.2)
    cx = xm + a / 2 + 2
    h.texto("MONTANTE", cx, yb + 6.4, t=3.4, negrita=True)
    h.texto("Tubo 1½″ × 1½″\nentre la fija y la\nbatiente de arriba", cx, yb + 15.4, t=3.0, inter=1.25)
    # vidrio, ampliado
    xv, y0 = x + 107.0, y + 27.0
    for q0, q1, cl in ((0, 4.6, AZUL_CL), (4.6, 5.8, ROJO), (5.8, 10.4, AZUL_CL)):
        h.rect(xv + q0, y0, xv + q1, yb, color=None, relleno=cl)
    h.poli([(xv, y0), (xv, yb), (xv + 10.4, yb), (xv + 10.4, y0)], color=AZUL, g=0.3)
    h.onda(xv - 1, xv + 11.4, y0, amp=0.7, paso=6.2, color=AZUL, g=0.25)
    h.cota_h(xv, xv + 10.4, y0 - 3.4, "6", t=3.2)
    for q, s in ((2.3, "3"), (8.1, "3")):
        h.texto(s, xv + q, yb - 5.0, t=3.4, negrita=True, color=AZUL)
    rotular(h, "lámina\nPVB que\nretiene los\npedazos", xv + 16.0, y0 + 17.0, xv + 5.8, y0 + 17.0, t=3.0, color=ROJO)
    cx = xv + 9.0
    h.texto("VIDRIO", cx, yb + 6.4, t=3.4, negrita=True)
    h.texto("Laminado 3 + 3 mm\nen todas las lunas,\nsin film adherido\n(O2 y O3 con espejo)", cx, yb + 17.3, t=3.0, inter=1.25)


# --------------------------------------------------------------------------- 3. fijaciones
def fijaciones(h, x, y, x1):
    h.titulo(x + 3, y + 7.5, 3, "FIJACIONES", "cortes a escala 1/5, exterior a la izquierda")
    k = 0.2
    a, f, e = Q.TUBO.ancho, Q.TUBO.fondo, 0.55
    # ---- A: cabezal a la vigueta
    xm = x + 21.0                                              # eje del tubo
    yv = y + 45.0                                              # cara inferior de la vigueta
    X, Y = (lambda q: xm + q * k), (lambda q: yv + q * k)      # q hacia la derecha y hacia abajo
    h.texto("A", x + 5.4, y + 21.0, t=5.2, negrita=True)
    h.texto("cabezal a la vigueta", x + 10.4, y + 21.2, t=3.1, al="i", color=GRIS)
    h.poli([(X(6), Y(-24)), (X(72), Y(-90))], color=ACERO, g=1.7)
    h.rect(X(-5), Y(-90), X(5), Y(-20), color=None, relleno=ACERO)
    h.rect(X(-10), Y(-20), X(10), Y(0), color=ACERO, g=0.45, relleno=BLANCO)
    tubo(h, X(-f / 2), Y(15), X(f / 2), Y(15 + a), e)
    i, g = f / 2 + 1.5, 5.0                                    # horquilla: luz interior y espesor
    al = Q.ALA_HORQUILLA
    h.poli([(X(-i - g), Y(al)), (X(-i - g), Y(0)), (X(i + g), Y(0)), (X(i + g), Y(al)), (X(i), Y(al)), (X(i), Y(g)), (X(-i), Y(g)), (X(-i), Y(al))],
           color=None, relleno=ACERO, cerrada=True)
    for s in (-1, 1):                                          # soldadura
        h.poli([(X(s * 10), Y(0)), (X(s * 16), Y(0)), (X(s * 10), Y(-6))], color=None, relleno=NEGRO, cerrada=True)
    h.rect(X(-i - g - 3), Y(30), X(i + g + 3), Y(38), color=NEGRO, g=0.2, relleno=BLANCO)
    for s in (-1, 1):
        q = s * (i + g + 1)
        h.rect(X(min(q, q + s * 7)), Y(27), X(max(q, q + s * 7)), Y(41), color=None, relleno=NEGRO)
    h.rect(X(-f / 2 + 2), Y(15 + a), X(-f / 2 + 44), Y(15 + a + 22), color=ALU, g=0.25, relleno=BLANCO)
    h.rect(X(-f / 2 + 12.8), Y(15 + a + 22), X(-f / 2 + 19.2), Y(15 + a + 78), color=AZUL, g=0.2, relleno=ABRE_CL)
    h.rect(X(-f / 2 + 4), Y(15 + a + 14), X(-f / 2 + 30), Y(15 + a + 50), color=None, relleno=AZUL)
    h.onda(X(-f / 2 + 2), X(-f / 2 + 30), Y(15 + a + 78), amp=0.5, paso=2.8, color=AZUL, g=0.2)
    xt = X(i + g + 7) + 5.0
    rotular(h, "Vigueta, en cada\nestabilizador: cada\n1,80 m o menos", xt, Y(-52), X(10), Y(-10), color=ACERO, dy=2.0)
    rotular(h, "Horquilla en U: platina\nde acero 3/16″, alas de\n5 cm y 10 cm de largo,\nsoldada y pintada", xt, Y(20), X(i + g), Y(12), color=ACERO, dy=-1.4)
    rotular(h, "Perno inoxidable 5/16″\npasante, en ojo vertical\nde 25 mm en la horquilla", xt, Y(96), X(i + g + 8), Y(36), dy=-3.4)
    h.texto("15 mm libres: el techo\nsube y baja, las lunas no", x + 4.0, Y(150), t=3.0, al="i", color=ROJO, negrita=True, inter=1.2)
    h.flecha([(x + 6.6, Y(150) - 4.0), (x + 6.6, Y(9)), (X(-f / 2 - 12), Y(9))], color=ROJO, g=0.2, tam=1.6)

    # ---- B: marco al parapeto
    xs = x + 83.0
    yt = y + 58.0                                              # borde superior del parapeto
    X, Y = (lambda q: xs + q * k), (lambda q: yt - q * k)      # q desde la cara exterior y hacia arriba
    h.texto("B", xs - 2.0, y + 21.0, t=5.2, negrita=True)
    h.texto("marco al parapeto", xs + 3.0, y + 21.2, t=3.1, al="i", color=GRIS)
    h.achurado([(X(0), Y(0)), (X(150), Y(0)), (X(150), Y(-150)), (X(0), Y(-150))], sep=1.8, borde=0)
    h.rect(X(0), Y(0), X(150), Y(-100), color=None, relleno=CONCRETO)
    h.poli([(X(0), Y(-150)), (X(0), Y(0)), (X(150), Y(0)), (X(150), Y(-150))], g=0.5)
    h.linea(X(0), Y(-100), X(150), Y(-100), g=0.3)
    for q in (35, 115):
        h.elipse(X(q), Y(-55), 1.0, 1.0, color=None, relleno=NEGRO)
    h.onda(X(-10), X(160), Y(-150), amp=0.7, paso=6.8, color=NEGRO, g=0.25)
    h.poli([(X(157), Y(-28)), (X(157), Y(2.5)), (X(50), Y(2.5)), (X(-30), Y(-18)), (X(-30), Y(-42)), (X(-38), Y(-51))], color=NEGRO, g=0.75, punta=1)
    c0, c1, b = 50.0, 50.0 + f, 6.0
    tubo(h, X(c0), Y(b + a), X(c1), Y(b), e)
    h.rect(X(80), Y(b + a + 0.6), X(103), Y(b + a - 3.6), color=None, relleno=BLANCO)               # agujero para entrar con la llave
    for s, q in ((-1, c0), (1, c1)):                           # silicona
        h.poli([(X(q), Y(b + 8)), (X(q + s * 9), Y(3)), (X(q), Y(3))], color=None, relleno=VIOLETA, cerrada=True)
    h.rect(X(87), Y(b + 8), X(96), Y(-66), color=None, relleno=NEGRO)                              # anclaje
    h.rect(X(82), Y(b + 13), X(101), Y(b + 5), color=None, relleno=NEGRO)
    h.poli([(X(87), Y(-52)), (X(84), Y(-66)), (X(99), Y(-66)), (X(96), Y(-52))], color=None, relleno=NEGRO, cerrada=True)
    r0, r1, t0 = 62.0, 121.0, b + a
    h.poli([(X(r0), Y(t0 + 24)), (X(r0), Y(t0)), (X(r1), Y(t0)), (X(r1), Y(t0 + 24))], color=ALU, g=0.5)
    for q, cl, co in ((78.0, FIJA_CL, OSCURO), (105.0, ABRE_CL, AZUL)):
        h.rect(X(q - 3.2), Y(t0 + 95), X(q + 3.2), Y(t0 + 50), color=co, g=0.2, relleno=cl)
        h.rect(X(q - 11), Y(t0 + 58), X(q + 11), Y(t0 + 8), color=None, relleno=co)
    h.onda(X(r0 + 4), X(r1 - 4), Y(t0 + 95), amp=0.5, paso=4.0, color=GRIS, g=0.2)
    xt = X(157) + 5.0
    rotular(h, "Fija y corrediza\nSerie 25", xt, Y(t0 + 70), X(116), Y(t0 + 40), color=AZUL)
    rotular(h, "Marco", xt, Y(b + a / 2 + 4), X(c1), Y(b + a / 2 + 4), negrita=True)
    rotular(h, "Silicona\nneutra", xt, Y(-14), X(c1 + 5), Y(5), color=VIOLETA, dy=-1.4)
    rotular(h, "Solera de\nconcreto", xt, Y(-72), X(150), Y(-72))
    h.texto("Anclajes 3/8″ × 3″ inoxidables o\ngalvanizados en caliente, para %.0f kgf\no más: uno a cada lado del parante\ny cada 60 cm" % Q.ANCLAJE, xs - 4.0, y + 98.6, t=3.0, al="i", inter=1.2, negrita=True)
    h.flecha([(xs - 5.4, y + 93.2), (xs - 5.4, Y(-66) + 1.0), (X(84), Y(-60))], g=0.2, tam=1.6)


# --------------------------------------------------------------------------- 4. batiente
def batiente(h, x, y, x1):
    h.titulo(x + 3, y + 7.5, 4, "BATIENTE DE 0,60 × 0,86 m: ES FACTIBLE", "si gira arriba y abre hacia afuera; hoja a escala 1/20")
    b = Q.batiente()
    k = 1000 / 20.0
    w, a = b["ancho"] * k, b["alto"] * k
    p = Q.TUBO.ancho / 20.0
    # vista de frente
    xa, ya = x + 18.0, y + 26.0
    h.rect(xa - p / 2, ya, xa + w + p / 2, ya + a, color=None, relleno=ALU)
    vx0, vy0, vx1, vy1 = xa + p / 2, ya + p, xa + w - p / 2, ya + a - p / 2
    h.rect(vx0, vy0, vx1, vy1, color=None, relleno=ABRE_CL)
    h.rect(vx0 + 0.8, vy0 + 0.8, vx1 - 0.8, vy1 - 0.8, color=AZUL, g=1.6)
    h.rect((vx0 + vx1) / 2 - 3.2, vy1 - 2.4, (vx0 + vx1) / 2 + 3.2, vy1 - 0.8, color=NEGRO, g=0.2, relleno=BLANCO)
    h.texto("B", (vx0 + vx1) / 2, (vy0 + vy1) / 2 - 2.0, t=6.0, negrita=True, color=AZUL)
    h.texto("10 kg", (vx0 + vx1) / 2, (vy0 + vy1) / 2 + 4.6, t=3.2, color=AZUL)
    h.cota_h(xa, xa + w, ya + a + 4.0, "0,60", t=3.3, dy=3.0)
    h.cota_v(ya, ya + a, xa - 5.0, V.cm(b["alto"]), t=3.3, dx=-2.6, rot=90)
    h.texto("de frente", xa + w / 2, ya - 3.4, t=3.0, color=GRIS)
    # vista de lado, abierta
    xl, r = x + 74.0, a - 1.5 * p
    ang = math.asin(APERTURA * k / r)
    gx, gy = xl, ya + p
    h.rect(xl - 0.6, ya, xl + 3.5, ya + p, color=None, relleno=ALU)
    h.rect(xl - 0.6, ya + a - p / 2, xl + 3.5, ya + a + p / 2, color=None, relleno=ALU)
    h.linea(gx, gy, gx, gy + r, color=GRIS, g=0.2, guion=(1.2, 0.8))
    x2, y2 = gx - r * math.sin(ang), gy + r * math.cos(ang)
    h.linea(gx, gy, x2, y2, color=AZUL, g=1.5)
    h.linea(gx + 0.6, gy + r * 0.46, gx - 0.42 * r * math.sin(ang), gy + 0.42 * r * math.cos(ang), color=NEGRO, g=0.6)      # brazo
    h.elipse(gx + 0.6, gy + r * 0.46, 0.6, 0.6, color=None, relleno=NEGRO)
    h.linea(gx + 1.0, ya + a - p / 2 - 1.0, x2, y2, color=ROJO, g=0.35, guion=(0.9, 0.6))                                 # cable
    yc = ya + a + 4.0
    h.linea(x2, y2 + 0.8, x2, yc + 1.2, color=GRIS, g=0.15)
    h.linea(gx, ya + a + p / 2 + 0.6, gx, yc + 1.2, color=GRIS, g=0.15)
    h.cota_h(x2, gx, yc, "máx. 0,30", t=3.3, dy=3.0)
    h.texto("de lado", xl - 4.0, ya - 3.4, t=3.0, color=GRIS)
    xt = xl + 8.5
    rotular(h, "Gira arriba", xt, ya + 3.0, gx + 3.7, ya + p * 0.6)
    rotular(h, "Dos brazos de\nacero inoxidable\nde 20″, uno por\nlado, para 20 kg\no más cada par", xt, ya + 17.0, gx + 1.4, gy + r * 0.46)
    rotular(h, "Cable de\nseguridad", xt, ya + 34.5, gx - 3.4, ya + a - p / 2 - 0.7, color=ROJO)
    # comprobación
    xk = x + 113.0
    for i, (s, v) in enumerate((("Límite Serie 42", "1,00 × 1,30 m"), ("Área que usa", "%.0f %%" % (100 * b["ancho"] * b["alto"] / 1.3)),
                                ("Empuje del viento", "%.0f kgf" % b["viento"]), ("Altura de la manija", "≈ 2,00 m del piso"))):
        h.texto(s, xk, ya + 1.0 + i * 11.4, t=2.9, al="i", color=GRIS)
        h.texto(v, xk, ya + 5.2 + i * 11.4, t=3.3, al="i", negrita=True)
    # condiciones
    yk = ya + a + 13.2
    h.lista(x + 4, yk, x1 - x - 8, [
        "No hacerla de giro lateral: el viento la golpea y entra la lluvia.",
        "Cerrarlas cuando sople viento fuerte: también protege el techo.",
        "Al abrir sale 30 cm: comprobar que no invada el terreno vecino.",
        "Las bajas del frente (0,32 a 0,34) dejan solo unos 25 cm libres: brazos de 6″ a 8″."], t=3.1, sep=1.1)


# --------------------------------------------------------------------------- tablas
def resumen(h, x, y, x1):
    """Qué pide la norma y qué tiene cada pieza."""
    c = {q[0]: q for q in Q.comprobaciones()}
    v = lambda n, d=1: (dec(c[n][1], d), dec(c[n][2], d))
    filas = []
    for nom, clave, u, d, norma in (
            ("Vidrio, espesor", "vidrio laminado, espesor", "mm", 1, "E.040"),
            ("Parante, inercia", "parante, inercia", "cm⁴", 1, "E.040"),
            ("Parante, flecha", "parante, flecha", "mm", 1, "E.040"),
            ("Parante, esfuerzo", "parante, esfuerzo", "MPa", 0, "ADM"),
            ("Cabezal, esfuerzo", "cabezal, esfuerzo", "MPa", 0, "ADM"),
            ("Travesaño, esfuerzo", "travesaño, esfuerzo", "MPa", 0, "ADM"),
            ("Montante, inercia", "montante de arriba, inercia", "cm⁴", 1, "E.040")):
        p, t = v(clave, d)
        minimo = clave.startswith("vidrio") or "inercia" in clave
        assert c[clave][4]
        filas.append([nom, ("mín. " if minimo else "máx. ") + p + " " + u, t + " " + u, norma, CUMPLE])
    tr = c["traslape de la corrediza, inercia"]
    filas.append(["Traslape corrediza", "mín. " + dec(tr[1], 1) + " cm⁴", "según ficha", "E.040", ("PEDIR FICHA", True, ROJO)])
    R = Q.presion(Q.V_RESERVA)[2]
    e = Q.peor(Q.parantes(p=R))["esfuerzo"]
    assert e <= Q.ADMISIBLE
    filas.append(["Parante a %.0f km/h" % Q.V_RESERVA, "máx. %s MPa" % dec(Q.ADMISIBLE, 0), dec(e, 0) + " MPa", "reserva", CUMPLE])
    vh, q, pa = Q.presion()
    h.texto("VERIFICACIÓN CON LA NORMA PERUANA", x + 4, y + 6.4, t=4.0, negrita=True, al="i")
    h.texto("Viento E.020: 75 km/h en Huambo, %.0f km/h a 12 m de altura. Presión de %.0f kgf/m²\n(tabla de %d Pa de la E.040), con ventanas abiertas. ADM: manual de diseño en aluminio." % (
        vh, q, Q.P), x + 4, y + 13.8, t=3.0, al="i", inter=1.3, color=OSCURO)
    w = x1 - x
    anchos = [38.0, 31.0, 26.0, 20.0]
    return tabla(h, x, y + 20.0, anchos + [w - sum(anchos)], ["Pieza", "Pide", "Tiene", "Norma", "Resultado"], filas, alto=5.4, enc=6.2)


def por_vano(h, x, y, x1):
    """Parantes de cada vano: lo que pide el Anexo III de la E.040 frente al tubo elegido."""
    h.texto("PARANTES POR VANO", x + 4, y + 6.4, t=4.0, negrita=True, al="i")
    h.texto("inercia mínima de la E.040, Anexo III; el tubo tiene %s cm⁴" % dec(Q.TUBO.inercia / 1e4, 1),
            x + 4 + h.ancho("PARANTES POR VANO", 4.0, True) + 3.5, y + 6.6, t=3.0, al="i", color=GRIS)
    R = Q.parantes()
    filas = []
    for v in V.vanos():
        r = [q for q in R if q["cod"] == v["cod"]]
        if r:
            u = Q.peor(r, "norma")
            f = Q.peor(r, "flecha")
            filas.append([v["cod"], "%d" % len(r), V.cm(max(q["luz"] for q in r)), V.cm(max(q["trib"] for q in r)), dec(u["norma"], 1) + " cm⁴",
                          "%s de %s mm" % (dec(f["flecha"], 1), dec(f["limite"], 0)), CUMPLE])
    w = x1 - x
    anchos = [15.0, 17.5, 16.5, 25.0, 22.0, 25.0]
    fin = tabla(h, x, y + 10.4, anchos + [w - sum(anchos)], ["Vano", "Parantes", "Alto (m)", "Entre ejes (m)", "Inercia mín.", "Flecha", "Resultado"], filas, alto=5.1, enc=6.4)
    h.texto("E1, O1 y O4 tienen dos lunas y no llevan parante intermedio.", x + 4, fin + 4.0, t=3.0, al="i", color=OSCURO)
    return fin


def ubicacion(h, x, y, x1):
    """Dónde van las fijaciones: vano Sur visto desde adentro, escala 1/75."""
    v = next(q for q in V.vanos() if q["cod"] == "S1")
    k, alto = 1000 / 75.0, v["hi"]
    h.texto("DÓNDE VAN LAS FIJACIONES", x + 4, y + 6.4, t=4.0, negrita=True, al="i")
    h.texto("ejemplo: vano S1, escala 1/75", x + 4 + h.ancho("DÓNDE VAN LAS FIJACIONES", 4.0, True) + 3.5, y + 6.6, t=3.0, al="i", color=GRIS)
    xa, yv = x + 9.0, y + 14.5
    xb, yp = xa + v["w"] * k, yv + alto * k
    p, w = max(0.7, V.PERFIL * k), v["w"] / v["n"] * k
    h.rect(xa - 3.6, yv - 2.2, xb + 3.6, yv, color=None, relleno=VINILO)
    h.linea(xa - 3.6, yv, xb + 3.6, yv, color=ACERO, g=0.7)
    for a0, a1 in ((xa - 3.6, xa), (xb, xb + 3.6)):
        h.achurado([(a0, yv + 0.3), (a1, yv + 0.3), (a1, yp + 3.4), (a0, yp + 3.4)], sep=1.3, borde=0)
    h.achurado([(xa, yp), (xb, yp), (xb, yp + 3.4), (xa, yp + 3.4)], sep=1.3, borde=0)
    h.rect(xa, yv + 0.5, xb, yp, color=None, relleno=ALU)
    yt = yp - V.ALTO_BAJO * k
    for i, abre in enumerate(v["abre"]):
        a0 = xa + i * w + (p if i == 0 else p / 2 if i % 2 == 0 else 0.25)
        a1 = xa + (i + 1) * w - (p if i == v["n"] - 1 else p / 2 if i % 2 else 0.25)
        for b0, b1 in ((yv + 0.5 + p, yt - p / 2), (yt + p / 2, yp - p)):
            h.rect(a0, b0, a1, b1, color=None, relleno=ABRE_CL if abre else FIJA_CL)
    # horquillas (en cada estabilizador de la vigueta), anclajes y fijación de las jambas
    n = math.ceil(v["w"] / Q.ESTABILIZADOR)
    for i in range(n + 1):
        q = xa + 1.6 + (xb - xa - 3.2) * i / n
        h.rect(q - 1.5, yv - 0.9, q + 1.5, yv + 1.6, color=BLANCO, g=0.2, relleno=ACERO)
    ejes = [xa + i * w for i in range(2, v["n"], 2)]
    puntos = [q + s * 1.7 for q in ejes for s in (-1, 1)] + [xa + 1.7, xb - 1.7] + [xa + i * w for i in range(1, v["n"], 2)]
    for q in puntos:
        h.elipse(q, yp - 0.1, 0.75, 0.75, color=BLANCO, g=0.2, relleno=NEGRO)
    for i in range(4):
        for q in (xa, xb):
            h.elipse(q, yp - 1.8 - i * (yp - yv - 4.4) / 3, 0.75, 0.75, color=BLANCO, g=0.2, relleno=AZUL)
    # explicación
    xt = xb + 11.0
    for i, (tipo, a, b) in enumerate((("A", "Horquilla en cada estabilizador", "de la vigueta, 1,80 m o menos"),
                                      ("B", "Anclaje a cada lado del parante", "y cada 60 cm"),
                                      ("J", "Jamba a la columna cada 50 cm,", "con el mismo anclaje"))):
        q = yv + 2.0 + i * 9.6
        if tipo == "A":
            h.rect(xt - 1.5, q - 1.2, xt + 1.5, q + 1.3, color=None, relleno=ACERO)
        else:
            h.elipse(xt, q, 1.1, 1.1, color=None, relleno=NEGRO if tipo == "B" else AZUL)
        h.texto(a + "\n" + b, xt + 4.0, q + 1.8, t=3.0, al="i", inter=1.2)


def notas(h, x, y, x1):
    h.texto("ESPECIFICACIONES", x + 4, y + 6.0, t=3.8, negrita=True, al="i")
    h.lista(x + 4, y + 10.2, (x1 - x) / 2 - 7, [
        "Aluminio anodizado (10 µm o más) o pintado (50 µm o más).",
        "Tubos unidos con ángulo de 3 mm y 4 tornillos inoxidables n.º 10. No soldar.",
        "En N1 el marco pasa de 6 m: empalmar sobre un parante, con junta de 5 mm.",
        "Vidrio sobre calzos de neopreno, con %.0f mm libres en todo el borde." % Q.HOLGURA_VIDRIO], t=3.0, sep=1.2)
    xm = (x + x1) / 2 + 1.0
    h.texto("ANTES DE FABRICAR", xm, y + 6.0, t=3.8, negrita=True, al="i", color=ROJO)
    h.lista(xm, y + 10.2, (x1 - x) / 2 - 4, [
        "Parapeto: debe tener columnetas cada 2,50 m o menos y solera de concreto.",
        "Techo: un estabilizador en cada horquilla y cerchas bien ancladas. Cerrar la azotea aumenta el empuje hacia arriba.",
        "Proveedor: ficha de las Series 25 y 42 y certificado del vidrio laminado.",
        "Un ingeniero civil colegiado revisa y firma."], t=3.0, sep=1.2)


def rotulo(h, x, y, x1, y1):
    xm, xr = x + 62.0, x1 - 30.0
    h.rect(x, y, xm, y1, color=None, relleno=NEGRO)
    cy = (y + y1) / 2
    h.texto("PERFILES Y FIJACIONES", (x + xm) / 2, cy - 4.4, t=4.7, negrita=True, color=BLANCO)
    h.texto("Lunas de la azotea, tercer piso", (x + xm) / 2, cy + 1.6, t=3.0, color=BLANCO)
    h.texto("Jr. San Miguel, Huambo", (x + xm) / 2, cy + 6.0, t=3.0, color=BLANCO)
    h.linea(xr, y, xr, y1, g=0.2)
    h.texto("Revisión del ingeniero civil", xm + 3.5, y + 4.6, t=2.9, al="i", color=GRIS)
    h.linea(xm + 3.5, y1 - 7.4, xr - 3.5, y1 - 7.4, g=0.2)
    h.texto("firma y CIP", xm + 3.5, y1 - 4.2, t=2.8, al="i", color=GRIS)
    h.texto("L-03", (xr + x1) / 2, cy - 4.0, t=7.0, negrita=True)
    h.texto("Versión 3\nDiciembre 2026", (xr + x1) / 2, cy + 4.0, t=2.9, inter=1.3)


def generar():
    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, "Plano_Lunas_Perfiles_A3.pdf")
    h = Hoja(ruta)
    h.c.setTitle("Perfiles, vidrio y fijaciones de las lunas - Azotea")
    x0, y0, x1, y1 = 10.0, 10.0, 410.0, 287.0
    xa, xb = 122.0, 268.0                            # corte / perfiles y fijaciones / batiente y tablas
    y2, y3 = 100.0, 210.0                            # columna central
    y4, y5, y6, y7 = 114.0, 174.0, 218.2, 268.0      # columna derecha
    corte(h, x0, y0)
    perfiles(h, xa, y0, xb)
    fijaciones(h, xa, y2, xb)
    resumen(h, xa, y3, xb)
    batiente(h, xb, y0, x1)
    por_vano(h, xb, y4, x1)
    ubicacion(h, xb, y5, x1)
    notas(h, xb, y6, x1)
    rotulo(h, xb, y7, x1, y1)
    for q in ((xa, y0, xa, y1), (xb, y0, xb, y1), (xa, y2, xb, y2), (xa, y3, xb, y3), (xb, y4, x1, y4), (xb, y5, x1, y5), (xb, y6, x1, y6),
              (xb, y7, x1, y7)):
        h.linea(*q, g=0.35)
    h.rect(x0, y0, x1, y1, g=0.7)
    h.c.showPage()
    h.c.save()
    return ruta


if __name__ == "__main__":
    print(generar())
