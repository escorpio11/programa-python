# -*- coding: utf-8 -*-
"""Memoria de cálculo de las lunas de la azotea, en hojas A4, para que la revise y firme un ingeniero civil.

    python3 memoria_lunas.py   ->  salida_lunas/Memoria_Calculo_Lunas_A4.pdf

La E.040 (artículo 5.2) pide planos, memoria descriptiva, especificaciones técnicas y memoria de cálculo:
los planos son L-01, L-02 y L-03; lo demás está aquí.  Los números salen de verificacion_lunas.py.
"""
import os
import re

import plano_lunas_vanos as V
import verificacion_lunas as Q
from plano_lunas import F, FB, GRIS, GRIS_CL, NEGRO, ROJO, RUTA_F, SALIDA
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import BaseDocTemplate, Frame, KeepTogether, PageTemplate, Paragraph, Spacer, Table, TableStyle

VERDE, FONDO = HexColor("#1E7A3C"), HexColor("#EFEFEC")
ANCHO = A4[0] - 36 * mm


def dec(v, n=1):
    return (("%." + str(n) + "f") % v).replace(".", ",")


def pegar(s):
    """Espacios que no se parten entre un número y su unidad, ni dentro de una medida."""
    s = re.sub(r"(\d) (?=(?:mm|m|cm|cm⁴|cm³|kgf|kgf/m²|kgf/cm²|kg|kg/m|MPa|Pa|km/h|%|pulgadas|grados)(?:[\s.,:;)<]|$))", "\\1\u00a0", s)
    return re.sub(r"(?<=[\d″]) ([×+/]) (?=\d)", "\u00a0\\1\u00a0", s).replace("alto / 150", "alto\u00a0/\u00a0150")


def estilos():
    pdfmetrics.registerFont(TTFont(F, RUTA_F % "Regular"))
    pdfmetrics.registerFont(TTFont(FB, RUTA_F % "Bold"))
    pdfmetrics.registerFontFamily(F, normal=F, bold=FB, italic=F, boldItalic=FB)
    b = ParagraphStyle("b", fontName=F, fontSize=9.3, leading=12.5, textColor=NEGRO, spaceAfter=3.5)
    return dict(b=b, h=ParagraphStyle("h", parent=b, fontName=FB, fontSize=12, leading=15, spaceBefore=7, spaceAfter=3.5, keepWithNext=1),
                t=ParagraphStyle("t", parent=b, fontName=FB, fontSize=18, leading=22, spaceAfter=1),
                s=ParagraphStyle("s", parent=b, textColor=GRIS, spaceAfter=7),
                f=ParagraphStyle("f", parent=b, alignment=TA_CENTER, spaceBefore=4, spaceAfter=8, backColor=FONDO, borderPadding=(3, 0, 4, 0)),
                l=ParagraphStyle("l", parent=b, leftIndent=17, bulletIndent=2, spaceAfter=1.8, bulletFontName=F, bulletFontSize=9.3),
                c=ParagraphStyle("c", parent=b, fontSize=8.8, leading=11.2, spaceAfter=0),
                cb=ParagraphStyle("cb", parent=b, fontName=FB, fontSize=8.8, leading=11.2, spaceAfter=0))


class Hojas(canvas.Canvas):
    """Pie con número de página y total."""

    def __init__(self, *a, **k):
        k["initialFontName"] = F
        super().__init__(*a, **k)
        self._hojas = []

    def showPage(self):
        self._hojas.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        for i, h in enumerate(self._hojas, 1):
            self.__dict__.update(h)
            self.setStrokeColor(GRIS_CL)
            self.setLineWidth(0.5)
            self.line(18 * mm, 14 * mm, A4[0] - 18 * mm, 14 * mm)
            self.setFillColor(GRIS)
            self.setFont(F, 8.4)
            self.drawString(18 * mm, 9.6 * mm, "Lunas de la azotea, Jr. San Miguel, Huambo. Versión 3, diciembre 2026")
            self.drawRightString(A4[0] - 18 * mm, 9.6 * mm, "Memoria de cálculo, página %d de %d" % (i, len(self._hojas)))
            super().showPage()
        super().save()


def tabla(filas, anchos, extra=(), alto=None, centro=True):
    t = Table(filas, colWidths=[a * mm for a in anchos], rowHeights=alto, repeatRows=1)
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), F, 8.8), ("FONT", (0, 0), (-1, 0), FB, 8.8), ("FONT", (0, 1), (0, -1), FB, 8.8),
        ("BACKGROUND", (0, 0), (-1, 0), NEGRO), ("TEXTCOLOR", (0, 0), (-1, 0), white), ("TEXTCOLOR", (0, 1), (-1, -1), NEGRO),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4, GRIS_CL), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (1, 0), (-1, -1), "CENTER" if centro else "LEFT"), ("TOPPADDING", (0, 0), (-1, -1), 2.4), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.0),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5)] + list(extra)))
    return t


def contenido(e):
    P = lambda s, k="b": Paragraph(pegar(s), e[k])
    L = lambda items: [Paragraph(pegar(s), e["l"], bulletText="%d." % i) for i, s in enumerate(items, 1)]
    S = lambda h=3: Spacer(1, h * mm)
    vh, q, pa = Q.presion()
    R = Q.parantes()
    s, c, tr, b = Q.peor(R), Q.cabezal(), Q.peor(Q.travesanos()), Q.batiente()
    T, adm = Q.TUBO, Q.ADMISIBLE
    kgf = lambda n: n / Q.G
    pr = Q.presion(Q.V_RESERVA)[2]
    out = [P("Memoria de cálculo de las lunas de la azotea", "t"),
           P("Cerramiento del tercer piso, Jr. San Miguel, Huambo, Rodríguez de Mendoza, Amazonas. Acompaña a los planos L-01, L-02 y L-03. "
             "Es un cálculo para que lo revise y firme un ingeniero civil colegiado; sin esa firma no sustituye al expediente que pide la norma.", "s")]

    # 1
    out += [P("1. Resultado", "h"),
            P("Con el viento de la norma E.020 (%s kgf/m²), la estructura de tubo de aluminio de 38 × 82 × 2 mm, el vidrio laminado 3 + 3 y las "
              "fijaciones del plano L-03 <b>cumplen las normas E.020 y E.040</b>. La batiente de 0,60 × 0,86 m <b>es factible</b> si gira arriba "
              "y abre hacia afuera." % dec(q, 0)),
            P("El resultado depende de cuatro comprobaciones que no se pueden hacer desde los planos: que el parapeto tenga columnetas y solera de "
              "concreto, que el techo tenga un estabilizador en cada fijación y esté bien anclado, que el proveedor entregue la ficha de la Serie 25 "
              "y que se midan las alturas del lado Oeste.")]

    # 2
    normas = [["Norma", "Qué se toma de ella"],
              ["E.020 Cargas", "Viento (artículo 12) y flecha máxima de 20 mm en las piezas que sostienen vidrio (25.2)"],
              ["E.040 Vidrio, RM 139-2025", "Tipo y espesor del vidrio, inercia de los perfiles (Anexo III), anclajes y documentos"],
              ["E.030 Sismo, RM 183-2026", "Fuerza sísmica sobre vidrios y parapetos (artículo 57) y deriva (51)"],
              ["E.070 Albañilería", "Tracción admisible del parapeto (artículos 29 y 31)"],
              ["Aluminum Design Manual", "Esfuerzo admisible del aluminio, como norma complementaria (E.040, artículo 4.2)"]]
    out += [P("2. Normas usadas", "h"), tabla(normas, [48, 126], centro=False)]

    # 3
    out += [P("3. Cargas", "h"),
            P("<b>Viento.</b> La velocidad es de 75 km/h, la del mapa eólico para Huambo y también el mínimo de la norma. Se calcula a %s m sobre la "
              "calle, por encima del borde superior de las lunas." % dec(Q.ALTURA, 0)),
            P("V<sub>h</sub> = 75 × (%s / 10)<super>0,22</super> = %s km/h &nbsp;&nbsp;&nbsp;&nbsp; P = 0,005 × C × V<sub>h</sub><super>2</super> = "
              "0,005 × 1,5 × %s<super>2</super> = <b>%s kgf/m²</b> = %s Pa" % (dec(Q.ALTURA, 0), dec(vh), dec(vh), dec(q), dec(pa, 0)), "f"),
            P("C = 1,5 es el caso más desfavorable: succión de 0,7 por fuera (Tabla 4) más presión de 0,8 por dentro cuando están abiertas las ventanas "
              "del lado del viento (Tabla 5). Se usa la tabla de la E.040 inmediata superior, la de <b>%d Pa</b>. La E.040 por sí sola pediría %s Pa." % (
                  Q.P, dec(Q.presion(c=0.8, h=10)[2], 0))),
            P("<b>Sismo.</b> Zona 2 (Z = 0,25), U = 1, suelo S3 por el lado seguro, albañilería confinada (R = 3) y C<sub>1</sub> = 3, porque son piezas "
              "que pueden caer fuera del edificio. Resultan %s kgf/m² sobre las lunas (%s si se tomara U = 1,3), menos que el viento. La norma no pide sumarlos: "
              "<b>manda el viento</b>." % (dec(Q.sismo(), 0), dec(1.3 * Q.sismo(), 0)))]

    # 4
    mayor = max(V.vanos(), key=lambda v: v["w"] / v["n"])
    out += [P("4. Vidrio", "h"),
            P("La luna más grande es de %s × %s m (vano %s). Para 450 Pa, el Anexo I de la E.040 pide 4 mm de vidrio primario hasta 0,80 × 1,00 m. En "
              "laminado se multiplica por 1,3 (Tabla 03): %s mm. Se colocan 3 + 3 = 6 mm. <b>Cumple.</b>" % (
                  V.mm(mayor["w"] / mayor["n"]), V.cm(V.ALTO_BAJO), mayor["cod"], dec(Q.VIDRIO_PRIMARIO * Q.FACTOR_LAMINADO))),
            P("<b>Por qué laminado y no film.</b> El artículo 3.18 no acepta láminas adheridas para convertir un vidrio primario en vidrio de seguridad. "
              "En el laminado la lámina va por dentro y, si la luna se rompe, retiene los pedazos: es lo que se buscaba con el film. El templado solo tampoco conviene, "
              "porque al romperse cae en fragmentos desde un tercer piso."),
            P("En O2 y O3 el laminado lleva espejo que refleja hacia adentro. El vidrio reflectivo no sirve para eso: de día refleja hacia afuera, donde hay más luz.")]

    # 5
    cab = ["Vano", "Parante", "Alto (m)", "Entre\nejes (m)", "Inercia que\npide (cm⁴)", "Esfuerzo\n(MPa)", "Flecha\n(mm)", "Flecha\nmáxima (mm)", "Carga en\nel apoyo (kgf)"]
    filas, lineas, ant = [cab], [], None
    grupos = []                                            # parantes seguidos con las mismas medidas, en una sola fila
    for r in R:
        k = (r["cod"], round(r["luz"], 4), round(r["trib"], 4))
        if grupos and grupos[-1][0] == k:
            grupos[-1][1].append(r)
        else:
            grupos.append((k, [r]))
    for _, g in grupos:
        r = g[0]
        if r["cod"] != ant and ant is not None:
            lineas.append(("LINEABOVE", (0, len(filas)), (-1, len(filas)), 0.8, GRIS))
        if s in g:
            i = len(filas)
        n1, n2 = g[0]["i"] // 2, g[-1]["i"] // 2
        filas.append([r["cod"] if r["cod"] != ant else "", "%d" % n1 if n1 == n2 else "%d a %d" % (n1, n2), V.cm(r["luz"]), V.cm(r["trib"]), dec(r["norma"], 2),
                      dec(r["esfuerzo"], 1), dec(r["flecha"], 1), dec(r["limite"], 1), dec(kgf(r["reaccion"]), 0)])
        ant = r["cod"]
    lineas += [("BACKGROUND", (0, i), (-1, i), FONDO), ("FONT", (0, i), (-1, i), FB, 8.8), ("TOPPADDING", (0, 1), (-1, -1), 1.3), ("BOTTOMPADDING", (0, 1), (-1, -1), 1.9)]
    out += [P("5. Parantes", "h"),
            P("Tubo de 38,1 × 82,55 mm (1½″ × 3¼″) con pared de 2 mm, aluminio 6063-T5, con los 82 mm en el sentido del viento: inercia <b>I = %s cm⁴</b>, "
              "módulo W = %s cm³, %s kg/m. Esfuerzo admisible: 110 / 1,65 = <b>%s MPa</b>. Flecha máxima: alto / 150, y nunca más de 20 mm." % (
                  dec(T.inercia / 1e4), dec(T.modulo / 1e3, 2), dec(T.peso, 2), dec(adm))),
            P("Cada parante se apoya abajo en el parapeto y arriba en el cabezal, y recibe la carga de las lunas que tiene a cada lado, tomada como uniforme:"),
            P("w = p × ancho &nbsp;&nbsp;&nbsp;&nbsp; M = w × h<super>2</super> / 8 &nbsp;&nbsp;&nbsp;&nbsp; esfuerzo = M / W &nbsp;&nbsp;&nbsp;&nbsp; "
              "flecha = 5 × w × h<super>4</super> / (384 × E × I), con E = 70 000 MPa", "f"),
            KeepTogether([tabla(filas, [15, 17, 18, 18, 23, 19, 17, 23, 24], lineas)]), S(2),
            P("La inercia que pide la norma sale del Anexo III, tabla de 450 Pa, con la fila y la columna inmediatas superiores. El más exigido es el del vano %s: "
              "pide %s cm⁴ y el tubo tiene %s. <b>Todos cumplen.</b> Los parantes se cuentan de izquierda a derecha, mirando desde adentro; en O2 y O3 las alturas "
              "se tomaron del lado Este. E1, O1 y O4 no llevan parante intermedio." % (s["cod"], dec(s["norma"], 1), dec(T.inercia / 1e4))),
            P("Si no se consigue la pared de 2 mm, la de 1,5 mm también cumple (%s cm⁴). La de 1,1 mm no: pierde la reserva del punto 9 y sujeta mal los tornillos." % dec(
                Q.TUBO_MINIMO.inercia / 1e4))]

    # 6
    otras = [["Pieza", "Cómo se calcula", "Pide", "Tiene"],
             ["Cabezal", P("Entre dos fijaciones a %s m, con un parante de %s kgf en el centro" % (V.cm(Q.ESTABILIZADOR), dec(kgf(s["reaccion"]), 0)), "c"),
              "%s MPa\n%s mm" % (dec(adm, 0), dec(c["limite"], 0)), "%s MPa\n%s mm" % (dec(c["esfuerzo"], 0), dec(c["flecha"], 1))],
             ["Travesaño", P("El más largo, %s m (vano %s), con media luna de arriba y media de abajo" % (V.cm(tr["luz"]), tr["cod"]), "c"),
              "%s MPa\n%s mm" % (dec(adm, 0), dec(tr["limite"], 0)), "%s MPa\n%s mm" % (dec(tr["esfuerzo"], 0), dec(tr["flecha"], 1))],
             ["Montante de arriba", P("Tubo de 38 × 38 × 1 mm entre la fija y la batiente, Anexo III", "c"), dec(Q.montante(), 2) + " cm⁴", dec(Q.MONTANTE.inercia / 1e4, 2) + " cm⁴"],
             ["Traslape de la corrediza", P("Encuentro de la corrediza con su fija (nudo central de la Figura 11), Anexo III", "c"), dec(Q.traslape(), 2) + " cm⁴", "según ficha"]]
    out += [KeepTogether([P("6. Otros perfiles", "h"), tabla(otras, [40, 84, 24, 26], [("ALIGN", (1, 0), (1, 0), "LEFT")]), S(2),
                          P("El cabezal, el travesaño y el marco son del mismo tubo que los parantes, echado, para que los 82 mm queden en el sentido del viento. "
                            "La inercia del traslape depende del perfil de cada marca: el proveedor de la Serie 25 debe acreditarla.")])]

    # 7
    f, e1, e2 = Q.horquilla()
    n, nadm = Q.estabilizador()
    fij = [["Fijación", "Fuerza", "Resiste", "Detalle"],
           ["Parante al parapeto", dec(kgf(s["reaccion"]), 0) + " kgf", "%s kgf" % dec(2 * Q.ANCLAJE, 0), P("Dos anclajes de 3/8″ × 3″, de %s kgf o más cada uno" % dec(Q.ANCLAJE, 0), "c")],
           ["Horquilla del cabezal", dec(f, 0) + " kgf", "%s kgf" % dec(f * e2 / e1, 0), P("Platina de 3/16″, alas de 5 cm y 10 cm de largo; el perno de 5/16″ solo la mantiene en su sitio", "c")],
           ["Estabilizador del techo", dec(n, 0) + " kgf", "%s kgf" % dec(nadm, 0), P("Tubo existente de 10 × 10 × 2 mm a 45 grados, a compresión", "c")],
           ["Unión entre tubos", dec(kgf(s["reaccion"]), 0) + " kgf", "%s kgf" % dec(Q.tornillos(), 0), P("Cuatro tornillos inoxidables n.º 10 en pared de 2 mm", "c")]]
    mueve, admite = Q.deriva()
    out += [KeepTogether([P("7. Fijaciones", "h"), tabla(fij, [42, 22, 22, 88], [("ALIGN", (3, 0), (3, 0), "LEFT")])]), S(2)] + [KeepTogether([
                          P("La horquilla abraza el cabezal por las dos caras: sujeta las lunas contra el viento en los dos sentidos y deja que el techo suba y baje unos 15 mm sin apoyarse en ellas. "
                            "El vidrio lleva %s mm libres en todo el borde. En un sismo fuerte (deriva de 0,007) una luna de abajo se desplazaría unos %s mm y esa holgura admite unos %s." % (
                                dec(Q.HOLGURA_VIDRIO, 0), dec(mueve, 0), dec(admite, 0)))])]

    # 8
    emp, a1, a2 = Q.arriostre()
    t1, t2 = Q.techo()
    out += [P("8. Lo que ya está construido", "h"),
            P("<b>Parapeto.</b> Se supone de albañilería de 15 cm y 1,00 m de alto. Con el sismo de la E.030, un parapeto sin arriostrar llegaría a %s kgf/cm² de tracción y la E.070 "
              "admite 1,5: <b>no cumple</b>. Con columnetas cada 2,50 m y solera de concreto baja a %s: <b>cumple</b>. Hay que confirmarlo en obra. Si faltan, sirven de referencia "
              "columnetas de 15 × 25 cm con 4 fierros de 3/8″ y solera de 15 × 10 cm con 2 fierros de 3/8″, ancladas en la losa." % (dec(Q.parapeto()), dec(Q.parapeto(2.5)))),
            P("<b>Techo.</b> Al cerrar la azotea el viento también empuja el techo hacia arriba: unos %s kgf/m² con las ventanas cerradas y hasta %s con las del lado del viento abiertas. "
              "Una cobertura de calamina sobre cerchas livianas pesa solo unos 10 kgf/m². El ingeniero debe revisar el anclaje de las cerchas a las columnas con esa carga." % (dec(t1, 0), dec(t2, 0)))]

    # 9
    ps, pe = Q.peor(Q.parantes(p=pr)), Q.estabilizador(pr)
    out += [P("9. Reserva", "h"),
            P("La norma no lo pide, pero se comprobó un viento de %d km/h con ventanas abiertas (%s Pa). Parantes y cabezal llegan a %s MPa de %s; los anclajes, a %s kgf de %s; "
              "la horquilla, a %s de %s; el estabilizador, a %s de %s. El vidrio de 6 mm sigue bastando con la tabla de 800 Pa." % (
                  Q.V_RESERVA, dec(pr, 0), dec(max(ps["esfuerzo"], Q.cabezal(p=pr)["esfuerzo"]), 0), dec(adm, 0), dec(kgf(Q.peor(Q.parantes(p=pr), "reaccion")["reaccion"]), 0),
                  dec(2 * Q.ANCLAJE, 0), dec(Q.horquilla(pr)[0], 0), dec(f * e2 / e1, 0), dec(pe[0], 0), dec(pe[1], 0)))]

    # 10
    br = [["Alto de la batiente (m)", "Cantidad", "Brazo orientativo"]]
    for k, v in sorted(Q.brazos().items(), key=lambda z: min(z[1])):
        br.append([V.cm(min(v)) + " a " + V.cm(max(v)), "%d" % len(v), k + " pulgadas"])
    out += [P("10. Batiente de 0,60 × 0,86 m", "h"),
            P("Es la más alta del proyecto (vano S1). En el extremo Sur del Este (E4) las batientes miden de %s a %s m de alto. A ejes mide %s × %s m; la hoja real queda en unos 0,55 × 0,79 m." % (
                V.cm(min(f["arriba"] for v in V.vanos() if v["cod"] == "E4" for f in V.franjas(v) if f["abre"])),
                V.cm(max(f["arriba"] for v in V.vanos() if v["cod"] == "E4" for f in V.franjas(v) if f["abre"])), V.mm(b["ancho"]), V.cm(b["alto"])))]
    out += L(["<b>Tamaño:</b> la Serie 42 llega a 1,00 × 1,30 m. Esta usa el %s %% de esa área." % dec(100 * b["ancho"] * b["alto"] / 1.3, 0),
              "<b>Peso:</b> unos %s kg. Dos brazos de acero inoxidable de 20 pulgadas llevan 20 kg o más." % dec(b["peso"], 0),
              "<b>Viento con la hoja cerrada:</b> %s kgf, repartidos entre los brazos y el cierre. Los montantes que la sujetan piden %s cm⁴ y tienen %s." % (
                  dec(b["viento"], 0), dec(b["inercia"], 2), dec(Q.MONTANTE.inercia / 1e4, 2)),
              "<b>Apertura:</b> tope a 30 cm con cable de seguridad. Más abierta, el viento puede arrancarla.",
              "<b>Tipo:</b> gira arriba y abre hacia afuera (proyectante). De giro lateral no conviene: el viento la golpea y entra la lluvia.",
              "<b>Uso:</b> cerrarla con viento fuerte. Comprobar que al abrir no invada el terreno vecino."])
    out += [S(1), KeepTogether([P("Brazos para las 28 batientes. El proveedor confirma la medida con el peso real de cada hoja:"), tabla(br, [48, 24, 40])]), S(1)]

    # 11 y 12
    out += [P("11. Especificaciones", "h")]
    out += L(["Aluminio 6063-T5 o T6, anodizado de 10 µm o más, o pintado de 50 µm o más.",
              "Vidrio laminado 3 + 3 mm con lámina PVB en todas las lunas, con certificado del proveedor. Sin láminas adheridas.",
              "Lunas de abajo: Serie 25, fija afuera y corrediza adentro, con tope antidescarrilamiento. Lunas de arriba: Serie 42.",
              "Uniones con ángulo de aluminio de 3 mm y tornillos inoxidables. El aluminio no se suelda.",
              "Anclajes de acero inoxidable o galvanizado en caliente: uno a cada lado de cada parante, cada 60 cm en el marco y cada 50 cm en las jambas.",
              "Horquillas de acero A36 en cada estabilizador, a 1,80 m como máximo, con ojo vertical de 25 mm para el perno. Pintar la soldadura.",
              "En N1 el marco pasa de 6 m: empalmar sobre un parante y dejar 5 mm para la dilatación."])
    out += [KeepTogether([P("12. Antes de fabricar", "h")] + L([
        "Confirmar columnetas y solera del parapeto, y un estabilizador en cada horquilla.",
        "Medir los diez vanos con la protección gota de agua ya colocada, sobre todo las alturas del Oeste, que no están medidas.",
        "Pedir la ficha de la Serie 25 (inercia del traslape de %s cm⁴ o más), la de la Serie 42 y el certificado del vidrio." % dec(Q.traslape(), 2),
        "Entregar esta memoria y los tres planos a un ingeniero civil colegiado para su revisión y firma (E.040, artículos 5.1 y 5.2)."]) + [
        S(13), Table([["Ingeniero civil responsable", "", "CIP", "", "Fecha"]], colWidths=[84 * mm, 6 * mm, 38 * mm, 6 * mm, 40 * mm], style=TableStyle(
            [("FONT", (0, 0), (-1, -1), F, 8.8), ("TEXTCOLOR", (0, 0), (-1, -1), GRIS), ("LEFTPADDING", (0, 0), (-1, -1), 0)] +
            [("LINEABOVE", (q, 0), (q, 0), 0.7, NEGRO) for q in (0, 2, 4)]))])]
    return out


def generar():
    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, "Memoria_Calculo_Lunas_A4.pdf")
    e = estilos()
    d = BaseDocTemplate(ruta, pagesize=A4, title="Memoria de cálculo - Lunas de la azotea", author="", subject="Verificación con las normas E.020 y E.040",
                        leftMargin=18 * mm, rightMargin=18 * mm, topMargin=14 * mm, bottomMargin=17 * mm)
    d.addPageTemplates(PageTemplate(frames=[Frame(18 * mm, 17 * mm, ANCHO, A4[1] - 31 * mm, 0, 0, 0, 0)]))
    d.build(contenido(e), canvasmaker=Hojas)
    return ruta


if __name__ == "__main__":
    print(generar())
