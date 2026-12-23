# -*- coding: utf-8 -*-
"""Fotos de referencia para el vidriero (L-04): una hoja A4 con las cuatro fotos y el código de cada vano.

    python3 plano_lunas_fotos.py [carpeta]   ->  salida_lunas/Fotos_Lunas_Referencia_A4.pdf

La carpeta (por defecto fotos_lunas/) debe tener este.jpg, oeste.jpg, norte.jpg y sur.jpg, de 1280 x 960.
Ni las fotos ni el PDF se guardan en el repositorio, porque es público (ver .gitignore).
Los contornos son píxeles leídos de cada foto: si se cambia una foto hay que volver a leerlos.
"""
import io
import math
import os
import sys

from PIL import Image
from reportlab import rl_config
from reportlab.lib.colors import Color, HexColor
from reportlab.lib.utils import ImageReader

import plano_lunas as P
from plano_lunas import ALU, AZUL, BLANCO, GRIS, GRIS_CL, MM, NEGRO, SALIDA, VIOLETA, Hoja
from plano_lunas_vanos import ESPEJO

rl_config.useA85 = 0                                               # fotos en binario: el PDF pesa menos

# --------------------------------------------------------------------------- DATOS
FOTO_W, FOTO_H = 1280, 960
# Por vano: contorno (del cordón inferior de la vigueta al parapeto), centro del código y, si no cabe dentro,
# el punto del contorno al que se une.  Un contorno que llega al borde de la foto queda abierto: el vano sigue fuera de ella.
FOTOS = [
    {"n": 1, "archivo": "este.jpg", "titulo": "LADO ESTE", "sub": "vanos E1 a E4 (E1 se ve en la foto 3)", "aclara": 1.30,
     "vanos": {"E4": ([(424, 417), (1004, 276), (1029, 743), (410, 615)], (735, 480), None),
               "E3": ([(217, 469), (375, 429), (361, 604), (207, 573)], (290, 520), None),
               "E2": ([(151, 488), (188, 478), (174, 567), (143, 562)], (170, 385), (170, 483)),
               "N1": ([(0, 482), (127, 489), (113, 558), (0, 558)], (56, 521), None),
               "S1": ([(1280, 103), (1200, 158), (1104, 233), (1156, 799), (1280, 949)], (1212, 350), None)}},
    {"n": 2, "archivo": "oeste.jpg", "titulo": "LADO OESTE", "sub": "vanos O1 a O4, espejo en O2 y O3", "aclara": 1.0,
     "vanos": {"O1": ([(0, 386), (31, 394), (5, 627), (0, 627)], (62, 300), (17, 390)),
               "O2": ([(131, 406), (704, 446), (704, 598), (117, 609)], (418, 490), None),
               "O3": ([(742, 448), (1028, 467), (1037, 590), (743, 593)], (888, 505), None),
               "O4": ([(1079, 470), (1133, 474), (1135, 588), (1087, 588)], (1106, 385), (1106, 472)),
               "N1": ([(1280, 456), (1133, 474), (1135, 588), (1280, 602)], (1212, 530), None)}},
    {"n": 3, "archivo": "norte.jpg", "titulo": "LADO NORTE (FRONTAL)", "sub": "vano N1", "aclara": 1.0,
     "vanos": {"N1": ([(290, 499), (830, 497), (833, 605), (281, 610)], (557, 552), None),
               "E1": ([(830, 497), (851, 490), (856, 609), (833, 605)], (806, 405), (841, 493)),
               "E2": ([(892, 484), (1000, 449), (1140, 407), (1229, 380), (1267, 709), (897, 618)], (1090, 560), None),
               "O4": ([(257, 488), (290, 499), (281, 610), (249, 616)], (306, 405), (273, 493)),
               "O3": ([(0, 434), (206, 480), (197, 630), (0, 690)], (100, 540), None)},
     "nota": ("Tubo: prever salida", (1100, 806), (946, 612))},
    {"n": 4, "archivo": "sur.jpg", "titulo": "LADO SUR", "sub": "vano S1", "aclara": 1.12,
     "vanos": {"S1": ([(307, 386), (726, 419), (726, 587), (600, 589), (297, 596)], (512, 500), None),
               "E4": ([(0, 250), (258, 373), (243, 602), (0, 683)], (118, 470), None)}},
]
# Posición de la cámara: x al Este e y al Sur desde la esquina NO (m) y rumbo (grados desde el Norte).  Salen de
# ajustar la perspectiva de cada foto a las medidas del plano a mano (error medio de 5 px); el gran angular abarca 96 grados.
CAMARAS = {1: (3.76, 14.10, 53), 2: (5.27, 6.80, 282), 3: (3.56, 6.79, 4), 4: (4.68, 8.77, 196)}
APERTURA_CAMARA = 96
CONO = HexColor("#5F7A92")
CONO_CL = Color(CONO.red, CONO.green, CONO.blue, alpha=0.20)


def color_vano(cod):
    return VIOLETA if cod in ESPEJO else AZUL


def placa(h, x, y, txt, color, w=7.6, a=4.5):
    """Código del vano: placa de color con borde blanco para que se lea sobre la foto."""
    h.rect(x - w / 2, y - a / 2, x + w / 2, y + a / 2, color=BLANCO, g=0.35, relleno=color)
    h.texto(txt, x, y, t=3.3, negrita=True, color=BLANCO)


def marca_foto(h, x, y, n, r=2.3):
    h.elipse(x, y, r, r, color=BLANCO, g=0.3, relleno=NEGRO)
    h.texto(str(n), x, y, t=3.2, negrita=True, color=BLANCO)


# --------------------------------------------------------------------------- fotos
def imagen(ruta, aclara):
    """Abre la foto sin sus metadatos y, si hace falta, levanta las sombras para que se imprima bien."""
    im = Image.open(ruta).convert("RGB")
    if im.size != (FOTO_W, FOTO_H):
        raise SystemExit("%s mide %d x %d; los contornos son para %d x %d" % ((ruta,) + im.size + (FOTO_W, FOTO_H)))
    if aclara != 1:
        im = im.point([round(255 * (q / 255) ** (1 / aclara)) for q in range(256)] * 3)
    mem = io.BytesIO()
    im.save(mem, "JPEG", quality=92, subsampling=0)
    mem.seek(0)
    return ImageReader(mem)


def foto(h, f, x, y, w, carpeta):
    """Encabezado y foto con sus vanos; (x, y) es la esquina superior izquierda del encabezado."""
    marca_foto(h, x + 3.0, y + 3.0, f["n"], r=3.0)
    h.texto(f["titulo"], x + 7.8, y + 3.0, t=4.0, negrita=True, al="i")
    h.texto(f["sub"], x + 7.8 + h.ancho(f["titulo"], 4.0, True) + 3.0, y + 3.1, t=3.0, color=GRIS, al="i")
    y += 7.4
    k = w / FOTO_W
    alto = FOTO_H * k
    X, Y = (lambda q: x + q * k), (lambda q: y + q * k)
    h.c.drawImage(imagen(os.path.join(carpeta, f["archivo"]), f["aclara"]), x * MM, (h.h - y - alto) * MM, w * MM, alto * MM)
    h.c.saveState()
    h.c.clipPath(h._ruta([(x, y), (x + w, y), (x + w, y + alto), (x, y + alto)], True), stroke=0, fill=0)
    for halo in (True, False):                                     # primero todos los halos, luego las líneas
        for cod, (pts, _, _) in f["vanos"].items():
            abierto = any(q[0] in (0, FOTO_W) for q in pts)
            h.poli([(X(a), Y(b)) for a, b in pts], color=BLANCO if halo else color_vano(cod), g=0.95 if halo else 0.5, cerrada=not abierto)
    h.c.restoreState()
    for cod, (_, (a, b), punta) in f["vanos"].items():
        if punta:
            for color, g in ((BLANCO, 0.95), (color_vano(cod), 0.5)):
                h.linea(X(a), Y(b), X(punta[0]), Y(punta[1]), color=color, g=g)
        placa(h, X(a), Y(b), cod, color_vano(cod))
    if "nota" in f:
        txt, (a, b), (c, d) = f["nota"]
        ancho = h.ancho(txt, 2.9, True) / 2 + 1.2
        h.flecha([(max(X(c) + 1.2, X(a) - ancho + 1.5), Y(b)), (X(c), Y(d))], color=NEGRO, g=0.4, tam=2.1, halo=True)
        h.rect(X(a) - ancho, Y(b) - 2.2, X(a) + ancho, Y(b) + 2.2, color=NEGRO, g=0.25, relleno=BLANCO)
        h.texto(txt, X(a), Y(b), t=2.9, negrita=True)
    h.rect(x, y, x + w, y + alto, color=NEGRO, g=0.25)
    return y + alto


# --------------------------------------------------------------------------- columna derecha
def ubicacion(h, x, y, x1):
    """Planta 1/250 con los códigos de los vanos y el lugar de cada foto."""
    h.texto("UBICACIÓN", x + 3.5, y + 5.6, t=3.9, negrita=True, al="i")
    h.texto("desde dónde se\ntomó cada foto", x + 3.5, y + 12.0, t=2.8, color=GRIS, al="i")
    nx, ny = x1 - 5.5, y + 8.6
    h.poli([(nx, ny - 4.0), (nx - 1.6, ny + 2.9), (nx, ny + 1.6)], color=NEGRO, g=0.2, relleno=NEGRO, cerrada=True)
    h.poli([(nx, ny - 4.0), (nx + 1.6, ny + 2.9), (nx, ny + 1.6)], color=NEGRO, g=0.2, relleno=BLANCO, cerrada=True)
    h.texto("N", nx - 3.8, ny - 0.4, t=3.6, negrita=True)
    k = 4.0
    A, L = P.ANCHO_NORTE, P.LARGO
    px, py = (x + x1) / 2 - A * k / 2, y + 24.0
    X, Y = (lambda q: px + q * k), (lambda q: py + q * k)

    for n, (cx, cy, rumbo) in CAMARAS.items():                     # lo que abarca cada foto
        arco = [math.radians(rumbo + APERTURA_CAMARA * (i / 24 - 0.5)) for i in range(25)]
        h.poli([(X(cx), Y(cy))] + [(X(cx) + 8.5 * math.sin(a), Y(cy) - 8.5 * math.cos(a)) for a in arco], color=CONO, g=0.2, relleno=CONO_CL,
               cerrada=True)

    def tramo(a, b, c, d, cod, dx, dy):
        h.linea(X(a), Y(b), X(c), Y(d), color=color_vano(cod), g=1.0)
        h.texto(cod, X((a + c) / 2) + dx, Y((b + d) / 2) + dy, t=3.1, negrita=True, color=color_vano(cod))

    def lado(tramos, x_eje, hacia, codigos, dx):
        q, codigos = 0.0, iter(codigos)
        for tipo, w in tramos:
            if tipo == "v":
                cod = next(codigos)
                tramo(x_eje, q, x_eje, q + w, cod, dx, 0.8 if q == 0 else 0)
            else:
                h.rect(X(x_eje - 0.08 * hacia), Y(q), X(x_eje + 0.36 * hacia), Y(q + w), color=None, relleno=NEGRO)
            q += w
        return q

    tramo(0, 0, A, 0, "N1", 0, -3.0)
    lado(P.ESTE, A, -1, ("E1", "E2", "E3", "E4"), 4.3)
    q = lado(P.OESTE, 0, 1, ("O4", "O3", "O2"), -4.3)
    h.rect(X(-0.08), Y(q), X(P.COL_OESTE_ANCHO), Y(q + P.FONDO_COL), color=None, relleno=NEGRO)
    q += P.FONDO_COL
    r = P.RETIRO_SO + 0.1
    tramo(r, q, r, q + P.VANO_OESTE_4, "O1", -4.3 - r * k, 0)
    q += P.VANO_OESTE_4
    xs = A - P.SUR_COLUMNA - P.SUR_VANO
    h.poli([(X(r), Y(q)), (X(r), Y(L)), (X(xs), Y(L))], color=NEGRO, g=1.2)
    tramo(xs, L, A - P.SUR_COLUMNA, L, "S1", 0, 3.4)
    for q in (0, A):                                               # esquinas del frente, sin columna
        h.rect(X(q) - 0.9, Y(0) - 0.9, X(q) + 0.9, Y(0) + 0.9, color=BLANCO, g=0.2, relleno=ALU)
    for n, (cx, cy, _) in CAMARAS.items():
        marca_foto(h, X(cx), Y(cy), n)
    return Y(L) + 6.5


def leyenda(h, x, y):
    x += 3.5
    for i, txt in enumerate(("Vano con lunas:\ndel parapeto a\nla vigueta", "Vano con luna\ntipo espejo", "Mismo código que\nen los planos", "Lugar y número\nde la foto")):
        yc = y + (6.4, 18.4, 29.4, 40.4)[i]
        if i < 2:
            h.rect(x, yc - 2.4, x + 8.0, yc + 2.4, color=(AZUL, VIOLETA)[i], g=0.6)
        elif i == 2:
            placa(h, x + 4.0, yc, "E4", AZUL)
        else:
            marca_foto(h, x + 4.0, yc, 1)
        h.texto(txt, x + 11.0, yc, t=2.9, al="i", inter=1.2)


def rotulo(h, x, y, x1, y1):
    xc = (x + x1) / 2
    h.rect(x, y, x1, y + 20.0, color=None, relleno=NEGRO)
    h.texto("FOTOS DE\nREFERENCIA", xc, y + 7.4, t=4.7, negrita=True, color=BLANCO, inter=1.15)
    h.texto("Lunas de la azotea", xc, y + 16.2, t=3.0, color=BLANCO)
    h.texto("Jr. San Miguel, Huambo\nMedidas: L-01 y L-02\nPerfiles: L-03", x + 3.5, y + 27.4, t=2.9, al="i", inter=1.42)
    h.linea(x, y + 35.2, x1, y + 35.2, g=0.2)
    ym = (y + 35.2 + y1) / 2
    h.texto("Diciembre\n2026", x + 3.5, ym, t=2.9, al="i", inter=1.3)
    h.texto("L-04", x1 - 3.5, ym, t=6.6, negrita=True, al="d")


def generar(carpeta):
    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, "Fotos_Lunas_Referencia_A4.pdf")
    h = Hoja(ruta, 297, 210)
    h.c.setTitle("Fotos de referencia de los vanos - Azotea")
    x0, y0, x1, y1 = 8.0, 8.0, 289.0, 202.0
    xd = 245.0                                                     # columna derecha
    xm, ym = (x0 + xd) / 2, (y0 + y1) / 2
    margen = 3.0
    w = xm - x0 - 2 * margen
    for i, f in enumerate(FOTOS):
        fin = foto(h, f, (x0, xm)[i % 2] + margen, (y0, ym)[i // 2] + 2.4, w, carpeta)
        assert fin <= (ym, y1)[i // 2] - 1.5, "la foto no cabe: %.1f" % fin
    y = ubicacion(h, xd, y0, x1)
    y_rot = y1 - 47.0
    h.linea(xd, y, x1, y, g=0.2)
    leyenda(h, xd, y + 2.0)
    rotulo(h, xd, y_rot, x1, y1)
    for q in ((xd, y0, xd, y1), (xm, y0, xm, y1), (x0, ym, xd, ym)):
        h.linea(*q, g=0.3, color=NEGRO if q[0] == xd else GRIS_CL)
    h.rect(x0, y0, x1, y1, g=0.7)
    h.c.showPage()
    h.c.save()
    return ruta


if __name__ == "__main__":
    print(generar(sys.argv[1] if len(sys.argv) > 1 else os.path.join(P.AQUI, "fotos_lunas")))
