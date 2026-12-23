# -*- coding: utf-8 -*-
"""Plano de lunas de la azotea: una sola hoja A3 con la planta (1/75) y cuatro detalles.

    python3 plano_lunas.py   ->  salida_lunas/Plano_Lunas_Azotea_A3.pdf

Las medidas salen del plano a mano del propietario (diciembre 2026).  Para corregir una medida basta
cambiarla en el bloque DATOS y volver a ejecutar.  Coordenadas de la hoja en mm, origen arriba a la
izquierda; coordenadas de la planta en metros, x hacia el Este e y hacia el Sur desde la esquina NO.
"""
import math
import os

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "salida_lunas")

# --------------------------------------------------------------------------- DATOS (metros)
ANCHO_NORTE = 6.49
# De Norte a Sur: v = vano con lunas, c = columna
ESTE = [("v", 1.00), ("c", 0.29), ("v", 3.31), ("c", 0.25), ("v", 4.97), ("c", 0.29), ("v", 4.21), ("c", 0.30)]
OESTE = [("v", 1.00), ("c", 0.30), ("v", 3.51), ("c", 0.29), ("v", 4.78)]
VANO_OESTE_4 = 1.35                 # entre la columna de 0.50 y el muro ya construido
COL_OESTE_ANCHO = 0.50
SUR_VANO, SUR_COLUMNA = 4.15, 0.33
# Alturas libres medidas (parte superior del parapeto -> parte inferior de la vigueta)
ALT_ESTE = [1.27, 1.31, 1.32, 1.44, 1.44, 1.63, 1.65, 1.81]      # una por cada borde de vano, de N a S
ALT_SUR = [1.81, 1.81]
ALT_NORTE_VIGUETA, ALT_NORTE_CALAMINA = 1.27, 1.73
# El plano a mano no trae alturas del lado Oeste: se toman las de la columna de enfrente (lado Este);
# la ultima (muro construido) se interpola con la misma pendiente.
ALT_OESTE = [1.27, 1.31, 1.32, 1.44, 1.44, 1.63, 1.65, 1.70]
VIGUETA_ESTE, VIGUETA_SUR, CORREA = 0.42, 0.45, 0.05
TUBO_DESDE_COLUMNA = 0.90           # posicion aproximada (fotos): al Sur de la 1.a columna Este
# Solo para dibujar (no se acotan)
T = 0.15                            # espesor de parapeto
RETIRO_SO = 0.35                    # retiro del muro Oeste a partir de la columna de 0.50
FONDO_COL = 0.30

ESCALA = 75
LARGO = sum(v for _, v in ESTE)

# --------------------------------------------------------------------------- estilo
NEGRO, GRIS, GRIS_CL = HexColor("#1B1C1F"), HexColor("#60646C"), HexColor("#B4B8BF")
AZUL, AZUL_CL = HexColor("#1467A8"), HexColor("#D2E8F6")
ROJO = HexColor("#C4161C")
VIOLETA, VIOLETA_CL = HexColor("#6F2F96"), HexColor("#E5D6F0")
ACERO, VINILO = HexColor("#7C2A22"), HexColor("#F7E6B8")
BLANCO, CONCRETO = HexColor("#FFFFFF"), HexColor("#ECEBE7")
ALU, FIJA_CL, ABRE_CL, OSCURO = (HexColor(q) for q in ("#5C626B", "#EFF2F5", "#CDE5F5", "#3B3E45"))    # aluminio, luna fija, luna que se abre, letra F
MM = 72 / 25.4
F, FB = "LS", "LSB"
RUTA_F = "/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf"


def num(v, unidad=True):
    return ("%.2f" % v).replace(".", ",") + (" m" if unidad else "")


class Hoja:
    """Lienzo en milímetros con el origen arriba a la izquierda."""

    def __init__(self, ruta, w=420, h=297):
        pdfmetrics.registerFont(TTFont(F, RUTA_F % "Regular"))
        pdfmetrics.registerFont(TTFont(FB, RUTA_F % "Bold"))
        self.w, self.h = w, h
        self.c = canvas.Canvas(ruta, pagesize=(w * MM, h * MM), initialFontName=F)
        self.c.setTitle("Plano de lunas - Azotea")
        self.c.setAuthor("")
        self.c.setSubject("Cerramiento con lunas de la azotea, Huambo")

    def p(self, x, y):
        return x * MM, (self.h - y) * MM

    def _ruta(self, pts, cerrada):
        r = self.c.beginPath()
        r.moveTo(*self.p(*pts[0]))
        for q in pts[1:]:
            r.lineTo(*self.p(*q))
        if cerrada:
            r.close()
        return r

    def poli(self, pts, color=NEGRO, g=0.25, relleno=None, cerrada=False, guion=None, punta=0):
        c = self.c
        c.saveState()
        c.setLineWidth(g * MM)
        c.setLineCap(punta)
        c.setLineJoin(1)
        if guion:
            c.setDash([a * MM for a in guion])
        if color is not None:
            c.setStrokeColor(color)
        if relleno is not None:
            c.setFillColor(relleno)
        c.drawPath(self._ruta(pts, cerrada), stroke=int(color is not None), fill=int(relleno is not None))
        c.restoreState()

    def linea(self, x0, y0, x1, y1, **k):
        self.poli([(x0, y0), (x1, y1)], **k)

    def rect(self, x0, y0, x1, y1, **k):
        self.poli([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], cerrada=True, **k)

    def elipse(self, x, y, rx, ry, color=NEGRO, g=0.25, relleno=None, guion=None):
        c = self.c
        c.saveState()
        c.setLineWidth(g * MM)
        if guion:
            c.setDash([a * MM for a in guion])
        if color is not None:
            c.setStrokeColor(color)
        if relleno is not None:
            c.setFillColor(relleno)
        X, Y = self.p(x, y)
        c.ellipse(X - rx * MM, Y - ry * MM, X + rx * MM, Y + ry * MM, stroke=int(color is not None), fill=int(relleno is not None))
        c.restoreState()

    def achurado(self, pts, sep=1.25, color=NEGRO, g=0.16, borde=0.5, fondo=CONCRETO):
        """Polígono con líneas a 45 grados: elemento ya construido."""
        c = self.c
        self.poli(pts, color=None, relleno=fondo, cerrada=True)
        c.saveState()
        c.clipPath(self._ruta(pts, True), stroke=0, fill=0)
        x0, x1 = min(q[0] for q in pts), max(q[0] for q in pts)
        y0, y1 = min(q[1] for q in pts), max(q[1] for q in pts)
        d = sep * math.sqrt(2)
        k = math.floor((x0 + y0) / d) * d
        while k < x1 + y1:
            self.linea(k - y1, y1, k - y0, y0, color=color, g=g)
            k += d
        c.restoreState()
        if borde:
            self.poli(pts, color=color, g=borde, cerrada=True)

    def ancho(self, s, t, negrita=False):
        return pdfmetrics.stringWidth(s, FB if negrita else F, t)

    def texto(self, s, x, y, t=3.2, negrita=False, color=NEGRO, al="c", rot=0, fondo=None, inter=1.28):
        """Texto centrado en vertical sobre y.  t = cuerpo de letra en mm; al: i, c, d."""
        c = self.c
        lineas = s.split("\n")
        fuente = FB if negrita else F
        c.saveState()
        c.translate(*self.p(x, y))
        c.rotate(rot)
        alto = (len(lineas) - 1) * t * inter
        anchos = [self.ancho(q, t, negrita) for q in lineas]
        if fondo is not None:
            w = max(anchos)
            ini = {"i": 0, "c": -w / 2, "d": -w}[al]
            c.setFillColor(fondo)
            c.rect((ini - 0.8) * MM, (-alto / 2 - t * 0.36 - 0.9) * MM, (w + 1.6) * MM, (alto + t * 0.72 + 1.8) * MM, stroke=0, fill=1)
        c.setFillColor(color)
        c.setFont(fuente, t * MM)
        for i, (q, w) in enumerate(zip(lineas, anchos)):
            ini = {"i": 0, "c": -w / 2, "d": -w}[al]
            c.drawString(ini * MM, (alto / 2 - i * t * inter - t * 0.358) * MM, q)
        c.restoreState()

    def partir(self, txt, ancho, t, negrita=False):
        """Reparte un párrafo en líneas que caben en el ancho dado."""
        lineas, act = [], ""
        for pal in txt.split():
            if act and self.ancho(act + " " + pal, t, negrita) > ancho:
                lineas.append(act)
                act = pal
            else:
                act = (act + " " + pal).strip()
        return lineas + [act]

    def lista(self, x, y, ancho, items, t=3.1, inter=1.27, sep=1.7):
        """Lista numerada con y como borde superior; devuelve el borde inferior."""
        for i, txt in enumerate(items, 1):
            lineas = self.partir(txt, ancho - 5, t)
            alto = len(lineas) * t * inter
            self.texto("%d." % i, x, y + t * inter / 2, t=t, al="i", negrita=True)
            self.texto("\n".join(lineas), x + 5, y + alto / 2, t=t, al="i", inter=inter)
            y += alto + sep
        return y - sep

    def texto_mixto(self, partes, x, y, t=3.3, color=NEGRO, rot=0):
        """Una línea centrada con trozos [(texto, negrita), ...]."""
        c = self.c
        c.saveState()
        c.translate(*self.p(x, y))
        c.rotate(rot)
        c.setFillColor(color)
        ini = -sum(self.ancho(q, t, n) for q, n in partes) / 2
        for q, n in partes:
            c.setFont(FB if n else F, t * MM)
            c.drawString(ini * MM, -t * 0.358 * MM, q)
            ini += self.ancho(q, t, n)
        c.restoreState()

    def flecha(self, pts, color=NEGRO, g=0.25, tam=2.2, llena=True, halo=False):
        """Línea (una o más tramos) con punta en el último punto."""
        (xa, ya), (xb, yb) = pts[-2], pts[-1]
        a = math.atan2(yb - ya, xb - xa)
        base = (xb - tam * 0.85 * math.cos(a), yb - tam * 0.85 * math.sin(a))
        if halo:
            self.poli(pts[:-1] + [base], color=BLANCO, g=g + 0.9)
        self.poli(pts[:-1] + [base], color=color, g=g)
        ala = [(xb - tam * math.cos(a + s * 0.36), yb - tam * math.sin(a + s * 0.36)) for s in (-1, 1)]
        self.poli([(xb, yb), ala[0], ala[1]], color=color, g=0.15, relleno=color if llena else BLANCO, cerrada=True)

    def onda(self, x0, x1, y, amp=0.9, paso=7.0, **k):
        n = max(8, int((x1 - x0) / 0.5))
        self.poli([(x0 + (x1 - x0) * i / n, y - amp * math.sin(2 * math.pi * (x1 - x0) * i / n / paso)) for i in range(n + 1)], **k)

    # ---- cotas
    def _tic(self, x, y, color):
        self.linea(x - 0.9, y + 0.9, x + 0.9, y - 0.9, color=color, g=0.4)

    def cota_h(self, x0, x1, y, txt=None, t=3.4, dy=-2.5, color=NEGRO, x_txt=None, al="c", negrita=False):
        self.linea(x0 - 1.2, y, x1 + 1.2, y, color=color, g=0.15)
        self._tic(x0, y, color)
        self._tic(x1, y, color)
        if txt:
            self.texto(txt, (x0 + x1) / 2 if x_txt is None else x_txt, y + dy, t=t, color=color, al=al, negrita=negrita)

    def cota_v(self, y0, y1, x, txt=None, t=3.4, dx=2.0, color=NEGRO, rot=0, negrita=False):
        self.linea(x, y0 - 1.2, x, y1 + 1.2, color=color, g=0.15)
        self._tic(x, y0, color)
        self._tic(x, y1, color)
        if txt:
            corta = not rot and abs(y1 - y0) < 4.6
            self.texto(txt, x + dx, (y0 + y1) / 2 - (0.3 if corta else 0), t=min(t, 3.1) if corta else t, color=color,
                       al="c" if rot else ("i" if dx > 0 else "d"), rot=rot, negrita=negrita)

    def altura(self, x, y, txt, medida=True, rx=8.1, ry=3.9):
        """Altura libre dentro de un círculo (como en el plano a mano)."""
        self.elipse(x, y, rx, ry, color=ROJO, g=0.45, relleno=BLANCO, guion=None if medida else (1.3, 0.8))
        self.texto(txt, x, y, t=3.6, negrita=True)

    def titulo(self, x, y, n, txt, sub=None):
        if n:
            self.elipse(x + 3.8, y, 3.8, 3.8, color=None, relleno=NEGRO)
            self.texto(str(n), x + 3.8, y, t=4.6, negrita=True, color=BLANCO)
            x += 10
        self.texto(txt, x, y - (1.7 if sub else 0), t=4.0, negrita=True, al="i")
        if sub:
            self.texto(sub, x, y + 2.7, t=3.0, color=GRIS, al="i")


# --------------------------------------------------------------------------- piezas repetidas
def vigueta(h, x0, x1, y_sup, y_inf, n):
    """Vigueta metálica (esquema): dos cordones, montantes y diagonales."""
    for y in (y_sup, y_inf):
        h.linea(x0, y, x1, y, color=ACERO, g=0.75)
    paso = (x1 - x0) / n
    for i in range(n + 1):
        h.linea(x0 + i * paso, y_sup, x0 + i * paso, y_inf, color=ACERO, g=0.4)
        if i < n:
            h.linea(x0 + i * paso, y_inf, x0 + (i + 1) * paso, y_sup, color=ACERO, g=0.4)


def gota(h, x, y, r=1.0):
    pts = []
    for i in range(25):
        a = math.pi * (0.18 + 1.64 * i / 24) - math.pi / 2
        pts.append((x + r * math.cos(a), y + r * math.sin(a)))
    h.poli([(x, y - 2.35 * r)] + pts, color=None, relleno=AZUL, cerrada=True)


# --------------------------------------------------------------------------- planta
def planta(h, x0, y0):
    k = 1000 / ESCALA
    X, Y = (lambda x: x0 + x * k), (lambda y: y0 + y * k)
    R = lambda a, b, c, d: [(X(a), Y(b)), (X(c), Y(b)), (X(c), Y(d)), (X(a), Y(d))]
    A = ANCHO_NORTE
    xe, xo = X(A), X(0)

    def acum(tramos):
        y, out = 0.0, []
        for tipo, v in tramos:
            out.append((tipo, y, y + v))
            y += v
        return out

    est, oes = acum(ESTE), acum(OESTE)
    y_col = oes[-1][2]                              # columna de 0.50
    y_v4 = y_col + FONDO_COL
    y_muro = y_v4 + VANO_OESTE_4
    x_vano_s = A - SUR_COLUMNA - SUR_VANO           # inicio del vano Sur

    # -- lunas (franja sobre el parapeto + eje de la luna)
    def luna(r, horizontal, espejo=False):
        cl, co = (VIOLETA_CL, VIOLETA) if espejo else (AZUL_CL, AZUL)
        h.poli(R(*r), color=NEGRO, g=0.22, relleno=cl, cerrada=True)
        if horizontal:
            m = Y((r[1] + r[3]) / 2)
            h.linea(X(r[0]), m, X(r[2]), m, color=co, g=0.75)
        else:
            m = X((r[0] + r[2]) / 2)
            h.linea(m, Y(r[1]), m, Y(r[3]), color=co, g=1.0 if espejo else 0.75)
            if espejo:                               # símbolo de espejo: rayitas por la cara de atrás (exterior)
                y, fin = Y(r[1]) + 1.3, Y(r[3]) - (7.4 if abs(r[3] - y_col) < 1e-6 else 0.4)
                while y < fin:
                    h.linea(m, y, m - 1.9, y + 1.4, color=co, g=0.3)
                    y += 2.1

    luna((0, 0, A, T), True)                                                   # Norte
    for tipo, a, b in est:
        if tipo == "v":
            luna((A - T, max(a, T), A, b), False)
    for i, (tipo, a, b) in enumerate(oes):
        if tipo == "v":
            luna((0, max(a, T), T, b), False, espejo=i in (2, 4))
    luna((RETIRO_SO, y_v4, RETIRO_SO + T, y_muro), False)
    luna((x_vano_s, LARGO - T, A - SUR_COLUMNA, LARGO), True)                  # Sur

    # -- ya construido
    for i, (tipo, a, b) in enumerate(est):
        if tipo == "c":
            ultimo = i == len(est) - 1
            h.achurado(R(A - (SUR_COLUMNA if ultimo else FONDO_COL), a, A, b))
    for tipo, a, b in oes:
        if tipo == "c":
            h.achurado(R(0, a, FONDO_COL, b))
    h.achurado(R(0, y_col, COL_OESTE_ANCHO, y_v4))
    r = RETIRO_SO                                                              # muro en L + columna SO
    h.achurado([(X(r), Y(y_muro)), (X(r + T), Y(y_muro)), (X(r + T), Y(LARGO - 0.30)), (X(r + 0.30), Y(LARGO - 0.30)),
                (X(r + 0.30), Y(LARGO - T)), (X(x_vano_s), Y(LARGO - T)), (X(x_vano_s), Y(LARGO)), (X(r), Y(LARGO))])

    h.poli(R(r, LARGO - 0.30, r + 0.30, LARGO), color=NEGRO, g=0.35, cerrada=True)

    # -- cotas y alturas del lado Este
    xc = xe + 6.8
    bordes = [0.0] + [b for _, _, b in est]
    cy = [-1.6, est[0][2] * k - 3.3, est[1][2] * k + 3.4, est[2][2] * k - 3.4, est[3][2] * k + 3.4,
          est[4][2] * k - 3.2, est[5][2] * k + 3.4, est[6][2] * k]
    for (tipo, a, b) in est:
        h.cota_v(Y(a), Y(b), xc, num(b - a), dx=2.2)
    for yb, alt, dy in zip(bordes, ALT_ESTE, cy):
        h.poli([(xe + 1.2, Y(yb)), (xc + 14.2, Y(yb)), (xc + 18.4, y0 + dy)], color=GRIS, g=0.15, guion=(1.4, 0.9))
        h.altura(xc + 26.0, y0 + dy, num(alt))
    h.linea(xe + 1.2, Y(LARGO), xc + 1.2, Y(LARGO), color=GRIS, g=0.15)

    # -- cotas y alturas del lado Oeste
    xw = xo - 6.8
    for (tipo, a, b) in oes:
        h.cota_v(Y(a), Y(b), xw, num(b - a), dx=-2.2)
    h.cota_v(Y(y_v4), Y(y_muro), xw, num(VANO_OESTE_4), dx=-2.2)
    bw = [0.0] + [b for _, _, b in oes] + [y_v4, y_muro]
    cw = [-1.6, oes[0][2] * k - 3.3, oes[1][2] * k + 3.4, oes[2][2] * k - 3.4, oes[3][2] * k + 3.4,
          y_col * k - 3.2, y_v4 * k + 3.4, y_muro * k]
    for i, (yb, alt, dy) in enumerate(zip(bw, ALT_OESTE, cw)):
        ini = X(RETIRO_SO) if i == 7 else xo
        h.poli([(ini - 1.2, Y(yb)), (xw - 14.2, Y(yb)), (xw - 18.4, y0 + dy)], color=GRIS, g=0.15, guion=(1.4, 0.9))
        h.altura(xw - 26.0, y0 + dy, num(alt) if i == 0 else num(alt, False) + " *", medida=i == 0)
    # ancho de la columna de 0.50 (por dentro, como en el plano a mano)
    yq = Y(y_col) - 4.2
    for x in (0, COL_OESTE_ANCHO):
        h.linea(X(x), yq - 1.2, X(x), Y(y_col) - 0.6, color=GRIS, g=0.15)
    h.cota_h(X(0), X(COL_OESTE_ANCHO), yq, num(COL_OESTE_ANCHO), dy=0, x_txt=X(COL_OESTE_ANCHO) + 2.4, al="i")

    # -- lado Norte
    yn = y0 - 7.0
    for x in (xo, xe):
        h.linea(x, y0 - 1.0, x, yn - 1.4, color=GRIS, g=0.15)
    h.cota_h(xo, xe, yn, num(ANCHO_NORTE))
    # -- lado Sur
    ys = Y(LARGO) + 7.2
    xs = [X(x_vano_s), X(A - SUR_COLUMNA), xe]
    for i, x in enumerate(xs):
        h.linea(x, Y(LARGO) + 1.0, x, ys + (5.2 if i < 2 else 1.4), color=GRIS, g=0.15, guion=(1.4, 0.9) if i < 2 else None)
    h.cota_h(xs[0], xs[1], ys, num(SUR_VANO))
    h.cota_h(xs[1], xs[2], ys, num(SUR_COLUMNA), dy=0, x_txt=xe + 2.6, al="i")
    for x, alt in zip(xs, ALT_SUR):
        h.altura(x, ys + 9.0, num(alt))

    # -- rótulos de los lados
    cx = (xo + xe) / 2
    h.texto("LADO NORTE (FRONTAL)", cx, y0 - 21.0, t=4.4, negrita=True)
    h.texto("ver detalle 4", cx, y0 - 15.8, t=3.1, color=GRIS)
    h.texto("LADO SUR", cx, ys + 19.6, t=4.4, negrita=True)
    h.texto("LADO ESTE", xc + 28.0, Y(6.45), t=4.4, negrita=True)
    h.texto("LADO OESTE", xw - 26.0, Y(6.45), t=4.4, negrita=True)

    def recuadro(x, y, w, a, titulo, valor, pie=None):
        h.rect(x - w / 2, y - a / 2, x + w / 2, y + a / 2, color=ACERO, g=0.3, relleno=BLANCO)
        lineas = [(titulo, 2.9, False, NEGRO), (valor, 3.8, True, ACERO)] + ([(pie, 2.9, False, GRIS)] if pie else [])
        pas = a / (len(lineas) + 0.35)
        for i, (s, t, ne, co) in enumerate(lineas):
            h.texto(s, x, y - a / 2 + pas * (i + 0.68), t=t, negrita=ne, color=co)

    recuadro(xc + 28.0, Y(7.42), 26.0, 16.5, "Altura de vigueta", num(VIGUETA_ESTE), "ver detalle 3")
    recuadro((xs[0] + xs[1]) / 2, ys + 9.0, 27.5, 11.0, "Altura de vigueta", num(VIGUETA_SUR))

    # -- textos en el interior
    v2, v3 = Y((oes[2][1] + oes[2][2]) / 2), Y((oes[4][1] + oes[4][2]) / 2)
    ym = (v2 + v3) / 2 - 3
    tx = X(0) + 14
    h.poli([(tx + 2, ym - 7.0), (tx + 2, v2), (X(T) + 1.0, v2)], color=VIOLETA, g=0.3)
    h.flecha([(tx + 2, ym - 7.0), (tx + 2, v2), (X(T) + 0.8, v2)], color=VIOLETA, g=0.3, tam=2.6)
    h.flecha([(tx + 2, ym + 7.0), (tx + 2, v3), (X(T) + 0.8, v3)], color=VIOLETA, g=0.3, tam=2.6)
    h.texto("LUNA TIPO ESPEJO", tx, ym - 3.6, t=4.0, negrita=True, color=VIOLETA, al="i")
    h.texto("en estos 2 vanos, reflejando\nhacia el interior", tx, ym + 2.6, t=3.3, color=VIOLETA, al="i")

    yt = Y(est[1][2] + TUBO_DESDE_COLUMNA)
    xt = X(A - T) - 1.1
    h.elipse(xt, yt, 0.95, 0.95, color=NEGRO, g=0.4, relleno=GRIS_CL)
    h.texto("Salida de tubo\na prever", xt - 10.5, yt, t=3.3, al="d")
    h.flecha([(xt - 9.6, yt), (xt - 1.6, yt)], g=0.25, tam=2.0)

    ya, xa = Y(12.55), X(RETIRO_SO + T)
    h.texto("Parte achurada: ya está\nconstruida, no lleva lunas", xa + 10.0, ya, t=3.3, al="i")
    h.flecha([(xa + 9.0, ya), (xa + 0.6, ya)], g=0.25, tam=2.0)
    h.texto("INTERIOR", X(4.1), Y(9.1), t=4.6, color=GRIS_CL, negrita=True)

    # -- norte
    nx, ny = xo - 32.0, y0 - 13.5
    h.elipse(nx, ny, 6.2, 6.2, color=NEGRO, g=0.25)
    h.poli([(nx, ny - 7.6), (nx - 2.5, ny + 4.4), (nx, ny + 2.4)], color=NEGRO, g=0.2, relleno=NEGRO, cerrada=True)
    h.poli([(nx, ny - 7.6), (nx + 2.5, ny + 4.4), (nx, ny + 2.4)], color=NEGRO, g=0.2, relleno=BLANCO, cerrada=True)
    h.texto("N", nx, ny - 10.2, t=4.4, negrita=True)

    h.texto("PLANTA - UBICACIÓN DE LUNAS", cx, ys + 29.6, t=4.6, negrita=True)
    h.texto("Escala 1/%d" % ESCALA, cx, ys + 35.0, t=3.3)


# --------------------------------------------------------------------------- detalles
def detalle_1(h, x, y):
    """Diseño típico del vano: una luna fija y una que se abre, sobre estructura de aluminio."""
    h.titulo(x + 3, y + 7.5, 1, "DISEÑO DE LAS LUNAS", "para todos los vanos, medidas en el plano L-02")
    cl, a = x + 29.0, 6.6                            # columna izquierda y su ancho
    v0, v1 = cl + a, cl + a + 56.0
    cr = v1 + a
    y_cal, y_sup, y_inf = y + 20.6, y + 25.0, y + 39.0
    y_tra, y_par, y_piso = y_inf + 12.2, y_inf + 48.0, y_inf + 69.0
    # zona de viguetas
    h.rect(cl, y_cal, cr, y_inf, color=None, relleno=VINILO)
    h.onda(cl - 1.5, cr + 1.5, y_cal, color=NEGRO, g=0.4)
    for q in (cl + 0.8, (cl + cr) / 2 - 1.3, cr - 3.4):
        h.rect(q, y_sup - 3.0, q + 2.6, y_sup - 0.4, color=ACERO, g=0.35, relleno=BLANCO)
    vigueta(h, cl, cr, y_sup, y_inf, 6)
    # parapeto y columnas
    h.achurado([(v0, y_par), (v1, y_par), (v1, y_piso), (v0, y_piso)], sep=2.0, borde=0.35)
    for q in (cl, v1):
        h.achurado([(q, y_inf + 0.4), (q + a, y_inf + 0.4), (q + a, y_piso), (q, y_piso)], sep=1.6)
    h.linea(cl - 3, y_piso, cr + 3, y_piso, g=0.5)
    # lunas: arriba fija y batiente, abajo fija y corrediza, intercaladas; lo gris es la estructura
    n = 4
    p = (v1 - v0) / n
    h.rect(v0, y_inf + 0.4, v1, y_par, color=None, relleno=ALU)
    ym = (y_tra + y_par) / 2 - 3
    for i in range(n):
        abre = i % 2 == 1
        mi, md = (0.3, 0.7) if abre else (1.4 if i == 0 else 0.7, 0.3)
        md = 1.4 if i == n - 1 else md
        xa, xb = v0 + i * p + mi, v0 + (i + 1) * p - md
        cx, cy = (xa + xb) / 2, (y_inf + y_tra) / 2 + 0.4
        co = AZUL if abre else OSCURO
        for a0, a1 in ((y_inf + 1.8, y_tra - 0.7), (y_tra + 0.7, y_par - 1.4)):
            h.rect(xa, a0, xb, a1, color=None, relleno=ABRE_CL if abre else FIJA_CL)
        h.texto("B" if abre else "F", cx - (2.6 if abre else 0), cy, t=4.2, negrita=True, color=co)
        h.texto("C" if abre else "F", cx, ym - (3.4 if abre else 0), t=5.0, negrita=True, color=co)
        if abre:
            arco = [(cx + 2.4 + 1.9 * math.cos(t), cy - 0.2 + 2.1 * math.sin(t)) for t in [math.radians(-80 + 150 * j / 14) for j in range(15)]]
            h.flecha(arco[:-1] + [(cx + 1.5, cy + 2.2)], color=AZUL, g=0.4, tam=1.7)
            h.flecha([(cx + 3.8, ym + 2.6), (cx - 3.8, ym + 2.6)], color=AZUL, g=0.5, tam=2.8)
    h.linea(v0, y_par, v1, y_par, color=NEGRO, g=0.9)
    h.texto("Parapeto existente", (v0 + v1) / 2, (y_par + y_piso) / 2, t=3.3, fondo=BLANCO)
    # rótulos a la izquierda, con flecha (como en el bosquejo)
    tx = x + 3.2
    for txt, yy, xf, yf, neg, co in (
            ("Viguetas:\nrecubrir en\nvinílico", y_sup + 6.4, cl + 2.2, y_sup + 6.4, False, NEGRO),
            ("ARRIBA\nF fija\nB batiente", y_inf + 7.0, v0 + 3.4, y_inf + 7.0, True, AZUL),
            ("ABAJO\nF fija\nC corrediza", y_tra + 10.6, v0 + 3.4, y_tra + 10.6, True, AZUL),
            ("Estructura\nde aluminio", y_par - 12.4, v0 + 0.7, y_par - 12.4, False, NEGRO),
            ("Protección\ngota de agua\n(detalle 2)", y_par + 0.2, v0 + 2.6, y_par, False, NEGRO)):
        h.texto(txt, tx, yy, t=3.1, negrita=neg, color=co, al="i")
        w = max(h.ancho(q, 3.1, neg) for q in txt.split("\n"))
        h.flecha([(tx + w + 1.0, yf), (xf, yf)], color=co, g=0.3, tam=2.2, halo=yf > y_inf)
    # cotas
    xd = cr + 4.4
    for q in (y_cal, y_sup, y_inf, y_par):
        h.linea(cr + 0.8 if q != y_par else cr + 0.8, q, xd + 1.2, q, color=GRIS, g=0.15)
    h.cota_v(y_cal, y_sup, xd, num(CORREA), dx=1.8, t=3.2)
    h.cota_v(y_sup, y_inf, xd, num(VIGUETA_ESTE), dx=1.8, t=3.2)
    h.cota_v(y_inf, y_par, xd, None, color=ROJO)
    h.texto("altura libre (ver planta)", xd + 3.2, (y_inf + y_par) / 2, t=3.1, color=ROJO, rot=90)
    yb = y_piso + 5.2
    h.cota_h(v0, v1, yb, "ancho del vano, dividido en lunas de unos 60 cm", t=3.1, dy=3.2)


def detalle_2(h, x, y, w):
    """Protección o cobertura 'gota de agua' sobre el parapeto (sección esquemática)."""
    h.titulo(x + 3, y + 7.5, 2, "PROTECCIÓN GOTA DE AGUA", "sobre el parapeto (detalle típico)")
    e0, e1 = x + 37.0, x + 61.0                      # caras exterior e interior del parapeto
    yt, yb = y + 65.0, y + 105.0
    ys = yt - 2.6                                    # cara de apoyo de la cobertura
    xf0, xf1 = e0 + 8.8, e0 + 16.4                   # base de la luna
    xv = e0 - 6.6                                    # borde del vuelo
    yv = ys + 3.9
    # parapeto
    h.achurado([(e0, yt), (e1, yt), (e1, yb), (e0, yb)], sep=2.0, borde=0)
    h.poli([(e0, yb), (e0, yt), (e1, yt), (e1, yb)], g=0.5)
    h.onda(e0 - 2, e1 + 2, yb, amp=1.0, paso=9, color=NEGRO, g=0.25)
    h.poli([(e0, yt), (e0, ys + 2.55), (xf0, ys), (e1, ys), (e1, yt)], color=None, relleno=GRIS_CL, cerrada=True)
    h.texto("Parapeto\nexistente", (e0 + e1) / 2, (yt + yb) / 2 + 2, t=3.3, fondo=BLANCO)
    # luna
    xm = (xf0 + xf1) / 2
    yl = y + 27.0
    h.rect(xm - 1.0, yl, xm + 1.0, ys - 4.6, color=None, relleno=AZUL_CL)
    for q in (-1.0, 1.0):
        h.linea(xm + q, yl, xm + q, ys - 4.6, color=AZUL, g=0.45)
    h.onda(xm - 3.4, xm + 3.4, yl, amp=0.7, paso=6.8, color=AZUL, g=0.25)
    h.rect(xf0, ys - 5.0, xf1, ys - 0.45, color=AZUL, g=0.45, relleno=BLANCO)
    # cobertura
    h.poli([(e1 + 0.65, yt + 3.6), (e1 + 0.65, ys), (xf0, ys), (xv, yv), (xv, yv + 4.6), (xv - 1.7, yv + 6.3)], color=NEGRO, g=1.0, punta=1)
    # agua
    for i, (gx, gy) in enumerate(((x + 10, y + 27), (x + 19, y + 31), (x + 28, y + 27.5), (x + 14.5, y + 37), (x + 24, y + 40), (x + 33, y + 36.5))):
        gota(h, gx, gy, 0.85)
    for gy in (0, 7.5, 15):
        gota(h, xv - 1.8, yv + 11.5 + gy, 1.05)
    h.flecha([(xv - 1.8, yv + 29.0), (xv - 1.8, yv + 34.5)], color=AZUL, g=0.4, tam=2.4)
    h.flecha([(xf0 - 0.6, ys - 2.0), (e0 - 1.0, ys + 0.45)], color=AZUL, g=0.4, tam=2.3)
    # rótulos
    h.texto("EXTERIOR", x + 19.5, y + 19.6, t=3.6, negrita=True, color=GRIS)
    h.texto("INTERIOR", x + 72.0, y + 19.6, t=3.6, negrita=True, color=GRIS)
    h.texto("Luna", e1 + 7.0, y + 38.0, t=3.3, al="i", color=AZUL)
    h.flecha([(e1 + 6.0, y + 38.0), (xm + 1.8, y + 38.0)], color=AZUL, g=0.25, tam=2.0)
    h.texto("Cobertura\nsobre el\nparapeto", e1 + 7.0, ys - 8.0, t=3.3, al="i")
    h.flecha([(e1 + 6.0, ys - 8.0), (e1 - 1.6, ys - 0.9)], g=0.25, tam=2.0)
    h.texto("Pendiente\nhacia afuera", x + 4, ys - 9.8, t=3.3, al="i")
    h.flecha([(x + 19.0, ys - 5.6), (xv + 1.6, yv - 1.2)], g=0.25, tam=2.0)
    h.texto("Borde con\ngotero", x + 4, yv + 4.4, t=3.3, al="i")
    h.flecha([(x + 19.6, yv + 4.4), (xv - 1.7, yv + 5.0)], g=0.25, tam=2.0)
    h.texto("El agua cae\nlibre, no\ndesliza por\nel parapeto", x + 4, yv + 24.0, t=3.3, al="i", color=AZUL)
    # vuelo
    yq = yb + 5.6
    h.linea(xv, yv + 6.4, xv, yq + 1.4, color=GRIS, g=0.15, guion=(1.4, 0.9))
    h.linea(e0, yb + 1.8, e0, yq + 1.4, color=GRIS, g=0.15)
    h.cota_h(xv, e0, yq, "vuelo mínimo 3 cm", dy=0, x_txt=e0 + 3.0, al="i", t=3.2)


def detalle_3(h, x, y):
    h.titulo(x + 3, y + 7.5, 3, "VIGUETA - LADO ESTE", "esquema")
    x0, x1 = x + 7.0, x + 82.0
    y_cal, y_sup = y + 34.0, y + 39.6
    y_inf = y_sup + 23.0
    yl = y_inf + 20.0
    h.rect(x0, y_cal, x1, y_inf, color=None, relleno=VINILO)
    h.rect(x0, y_inf, x1, yl, color=None, relleno=AZUL_CL)
    for i in range(5):
        h.linea(x0 + i * (x1 - x0) / 4, y_inf, x0 + i * (x1 - x0) / 4, yl, color=AZUL, g=0.4)
    h.onda(x0, x1, yl, amp=0.9, paso=12.5, color=AZUL, g=0.25)
    h.onda(x0 - 2, x1 + 2, y_cal, amp=1.1, paso=9.0, color=NEGRO, g=0.45)
    for q in (x0 + 0.6, x1 - 4.4):
        h.rect(q, y_sup - 4.2, q + 3.8, y_sup - 0.4, color=ACERO, g=0.4, relleno=BLANCO)
    vigueta(h, x0, x1, y_sup, y_inf, 5)
    h.texto("Lunas hasta la parte inferior de la vigueta", (x0 + x1) / 2, y_inf + 9.4, t=3.1, color=AZUL, fondo=AZUL_CL)
    # rótulos
    h.texto("Calamina", x0 + 13, y + 24.0, t=3.3)
    h.flecha([(x0 + 13, y + 26.6), (x0 + 13, y_cal - 1.6)], g=0.25, tam=2.0)
    h.texto("Zona de vigueta: recubrir en vinílico", x0 + 50, y + 24.0, t=3.3)
    h.flecha([(x0 + 50, y + 26.6), (x0 + 50, y_sup + 6.5)], g=0.25, tam=2.0)
    # cotas
    xd = x1 + 5.0
    for q in (y_cal, y_sup, y_inf):
        h.linea(x1 + 0.8, q, xd + 1.2, q, color=GRIS, g=0.15)
    h.cota_v(y_cal, y_sup, xd, num(CORREA), dx=1.8)
    h.cota_v(y_sup, y_inf, xd, num(VIGUETA_ESTE), dx=1.8, negrita=True)
    h.texto("En el lado Sur la altura de la vigueta es " + num(VIGUETA_SUR) + ".", x + 7.0, yl + 9.5, t=3.3, al="i")


def detalle_4(h, x, y):
    h.titulo(x + 3, y + 7.5, 4, "VIGUETAS - LADO NORTE", "vista frontal, esquema")
    x0, x1 = x + 17.5, x + 87.5
    e = 29.5                                         # mm por metro (solo este esquema)
    y_cal = y + 28.5
    y_par = y_cal + ALT_NORTE_CALAMINA * e
    y_vig = y_par - ALT_NORTE_VIGUETA * e
    y_piso = y_par + 10.0
    h.rect(x0, y_cal, x1, y_vig, color=None, relleno=VINILO)
    h.rect(x0, y_vig, x1, y_par, color=AZUL, g=0.4, relleno=AZUL_CL)
    h.achurado([(x0, y_par), (x1, y_par), (x1, y_piso), (x0, y_piso)], sep=2.0, borde=0)
    h.poli([(x0, y_piso), (x0, y_par), (x1, y_par), (x1, y_piso)], g=0.5)
    h.onda(x0, x1, y_piso, amp=0.8, paso=11.66, color=NEGRO, g=0.25)
    h.linea(x0, y_par, x1, y_par, g=0.9)
    h.onda(x0 - 2, x1 + 2, y_cal, amp=1.1, paso=9.0, color=NEGRO, g=0.45)
    vig = [x0 + 1.0 + i * (x1 - x0 - 2.0) / 4 for i in range(5)]
    for q in vig:
        h.rect(q - 1.0, y_cal + 1.6, q + 1.0, y_vig, color=ACERO, g=0.3, relleno=ACERO)
    # rótulos
    cx = (x0 + x1) / 2
    yv = y_vig + 9.0
    h.texto("Viguetas", cx, yv, t=3.3, color=ACERO, negrita=True)
    for i, dx in ((0, -9.0), (1, -5.0), (2, 0), (3, 5.0), (4, 9.0)):
        h.flecha([(cx + dx, yv - (2.4 if abs(dx) < 8 else 0.6)), (vig[i] + (0.6 if i < 2 else -0.6 if i > 2 else 0), y_vig + 0.9)], color=ACERO, g=0.22, tam=1.9)
    h.texto("LUNAS", cx, y_vig + 21.0, t=4.0, negrita=True, color=AZUL)
    h.texto("sobre estructura de aluminio\n(detalle 1)", cx, y_vig + 28.6, t=3.1, color=AZUL)
    h.texto("Entre viguetas: recubrir en vinílico", cx, y + 19.4, t=3.3)
    h.flecha([(vig[1] + 8.5, y + 21.8), (vig[1] + 8.5, y_cal + 5.6)], g=0.25, tam=2.0)
    h.texto("Parapeto existente", cx, y_par + 5.0, t=3.2, fondo=BLANCO)
    # cotas
    xl, xr = x0 - 6.0, x1 + 5.6
    for q in (y_cal, y_par):
        h.linea(xl - 1.2, q, x0 - 2.4 if q == y_cal else x0 - 0.8, q, color=GRIS, g=0.15)
    for q in (y_vig, y_par):
        h.linea(x1 + 0.8, q, xr + 1.2, q, color=GRIS, g=0.15)
    h.cota_v(y_cal, y_par, xl)
    h.texto_mixto([(num(ALT_NORTE_CALAMINA), True), (" hasta la calamina", False)], xl - 2.9, (y_cal + y_par) / 2, rot=90)
    h.cota_v(y_vig, y_par, xr, color=ROJO)
    h.texto_mixto([(num(ALT_NORTE_VIGUETA), True), (" hasta la vigueta", False)], xr + 3.1, (y_vig + y_par) / 2, rot=90, color=ROJO)
    h.cota_h(x0, x1, y_piso + 4.8, num(ANCHO_NORTE), dy=3.3)


# --------------------------------------------------------------------------- leyenda, notas y rótulo
def leyenda(h, x, y):
    h.texto("LEYENDA", x + 4, y + 5.6, t=3.8, negrita=True, al="i")
    xs, xt = x + 4, x + 21
    filas = ["Columna o muro ya construido: no lleva lunas", "Lunas sobre estructura de aluminio (detalle 1)", "Luna tipo espejo, refleja hacia el interior",
             "Altura libre, del parapeto a la vigueta", "Sin medir: se tomó la del lado Este"]
    for i, t in enumerate(filas):
        q = y + 12.6 + i * 7.6
        if i == 0:
            h.achurado([(xs, q - 2.2), (xs + 13, q - 2.2), (xs + 13, q + 2.2), (xs, q + 2.2)], borde=0.4)
        elif i in (1, 2):
            cl, co = ((AZUL_CL, AZUL), (VIOLETA_CL, VIOLETA))[i - 1]
            h.rect(xs, q - 1.5, xs + 13, q + 1.5, color=NEGRO, g=0.22, relleno=cl)
            h.linea(xs, q, xs + 13, q, color=co, g=0.75 if i == 1 else 1.0)
            if i == 2:
                for j in range(6):
                    h.linea(xs + 1.2 + j * 2.1, q, xs + 2.6 + j * 2.1, q - 1.9, color=co, g=0.3)
        else:
            h.elipse(xs + 6.5, q, 6.5, 2.9, color=ROJO, g=0.45, relleno=BLANCO, guion=None if i == 3 else (1.3, 0.8))
            h.texto("1,27 m" if i == 3 else "1,31 *", xs + 6.5, q, t=3.0, negrita=True)
        h.texto(t, xt, q, t=3.1, al="i")


def notas(h, x, y):
    h.texto("NOTAS", x + 4, y + 5.6, t=3.8, negrita=True, al="i")
    lista = ["Medidas en metros. Verificar en\nobra antes de fabricar.", "La zona de viguetas se recubre\nen vinílico.",
             "La protección gota de agua va\nsobre todo parapeto con lunas.", "Perfiles, vidrio y fijaciones:\nver plano L-03."]
    q = y + 13.4
    for i, t in enumerate(lista, 1):
        h.texto("%d." % i, x + 4, q - 2.0, t=3.1, al="i", negrita=True)
        h.texto(t, x + 9, q, t=3.1, al="i")
        q += 9.6


def rotulo(h, x, y, x1, y1):
    h.rect(x, y, x1, y1, g=0.35)
    h.rect(x, y, x1, y + 17.0, color=NEGRO, g=0.35, relleno=NEGRO)
    cx = (x + x1) / 2
    h.texto("PLANO DE LUNAS", cx, y + 6.6, t=5.6, negrita=True, color=BLANCO)
    h.texto("Cerramiento de la azotea", cx, y + 12.6, t=3.3, color=BLANCO)
    h.texto("Jr. San Miguel, Huambo\nRodríguez de Mendoza, Amazonas", cx, y + 23.4, t=3.0)
    yq = y + 30.0
    h.linea(x, yq, x1, yq, g=0.2)
    xm = x + (x1 - x) * 0.64
    h.linea(xm, yq, xm, y1, g=0.2)
    h.texto("Planta: 1/%d en hoja A3" % ESCALA, x + 3, yq + 5.0, t=2.9, al="i")
    h.texto("Detalles: sin escala", x + 3, yq + 10.0, t=2.9, al="i")
    h.texto("Diciembre 2026, versión 3", x + 3, yq + 15.0, t=2.9, al="i")
    h.texto("L-01", (xm + x1) / 2, (yq + y1) / 2, t=7.6, negrita=True)


def generar():
    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, "Plano_Lunas_Azotea_A3.pdf")
    h = Hoja(ruta)
    x0, y0, x1, y1 = 10, 10, 410, 287
    xd, xm1, xm2 = 206.0, 324.0, 308.0               # división planta/detalles y columnas de cada fila
    yf1, yf2 = 131.0, 236.0
    planta(h, 65.4, 41.0)
    detalle_1(h, xd, y0)
    detalle_2(h, xm1, y0, x1 - xm1)
    detalle_3(h, xd, yf1)
    detalle_4(h, xm2, yf1)
    leyenda(h, xd, yf2)
    notas(h, xd + 84.0, yf2)
    rotulo(h, 348.0, yf2, x1, y1)
    for a in ((xd, y0, xd, y1), (xd, yf1, x1, yf1), (xd, yf2, x1, yf2), (xm1, y0, xm1, yf1), (xm2, yf1, xm2, yf2)):
        h.linea(*a, g=0.35)
    h.rect(x0, y0, x1, y1, g=0.7)
    h.c.showPage()
    h.c.save()
    return ruta


if __name__ == "__main__":
    print(generar())
