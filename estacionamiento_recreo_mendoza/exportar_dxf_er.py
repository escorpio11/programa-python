"""Planta general (ambas etapas, por capas) en DXF R2010, metros, coordenadas (u, v) con origen en B."""
from __future__ import annotations

import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import ezdxf  # noqa: E402
import numpy as np  # noqa: E402
from ezdxf.enums import TextEntityAlignment  # noqa: E402
from shapely.geometry import Point  # noqa: E402

import diseno_er as de  # noqa: E402
import estructura_er as ee  # noqa: E402

CAPAS = {"A-LIMITE": 7, "A-CERCO": 8, "A-VANOS": 3, "A-EXISTENTE": 9, "A-PASILLO": 8, "A-PLAZAS-E1": 5,
         "A-PLAZAS-E2": 4, "A-MOTOS": 30, "A-ISLA": 1, "A-RESTAURANTE-E2": 6, "A-TEXTOS": 7, "T-TECHOS": 5,
         "E-COLUMNAS": 1, "E-ZAPATAS": 8, "E-VIGAS": 6, "E-PORTICOS": 5, "E-CORREAS": 9, "E-ARRIOSTRES": 6,
         "A-JARDIN-E1": 3}


def _pl(msp, geom, capa):
    for g_ in getattr(geom, "geoms", [geom]):
        if g_.geom_type == "Polygon" and not g_.is_empty:
            msp.add_lwpolyline([tuple(map(float, c)) for c in g_.exterior.coords], close=True, dxfattribs={"layer": capa})


def _tx(msp, p, t, h, capa="A-TEXTOS"):
    e = msp.add_text(t, height=h, dxfattribs={"layer": capa})
    e.set_placement((float(p[0]), float(p[1])), align=TextEntityAlignment.MIDDLE_CENTER)


def exportar(ruta):
    doc = ezdxf.new("R2010", setup=True)
    doc.header["$INSUNITS"] = 6
    for n, c in CAPAS.items():
        doc.layers.add(n, color=c)
    msp = doc.modelspace()
    _pl(msp, de.LOTE, "A-LIMITE")
    _pl(msp, de.INTERIOR, "A-CERCO")
    for cod, p0, p1, tipo, txt in de.vanos(2):
        msp.add_line(tuple(map(float, p0)), tuple(map(float, p1)), dxfattribs={"layer": "A-VANOS"})
        _tx(msp, (p0 + p1) / 2, cod, 0.4, "A-VANOS")
    for pol, t in ((de.LENA, "LEÑA (EXISTENTE)"), (de.GARAJE, "GARAJE (EXISTENTE)")):
        _pl(msp, pol, "A-EXISTENTE")
        _tx(msp, pol.centroid.coords[0], t, 0.35, "A-EXISTENTE")
    _pl(msp, de.PASILLOS, "A-PASILLO")
    _pl(msp, de.ISLA, "A-ISLA")
    for p in de.PLAZAS_1:
        capa = "A-PLAZAS-E2" if p in de.PLAZAS_2 else "A-PLAZAS-E1"
        _pl(msp, p.poly, capa)
        _tx(msp, p.poly.centroid.coords[0], f"{p.codigo} {p.tipo.upper()}", 0.3, capa)
    for m in de.MOTOS_1:
        _pl(msp, m, "A-MOTOS")
    for n, pol, u in de.ambientes_restaurante(1):
        _pl(msp, pol, "A-RESTAURANTE-E2")
        if n:
            _tx(msp, pol.representative_point().coords[0], n.replace("\n", " "), 0.3, "A-RESTAURANTE-E2")
    _pl(msp, de.JARDIN, "A-JARDIN-E1")
    _tx(msp, de.JARDIN.representative_point().coords[0], "ISLA DE RECREO - JARDIN (E1) / RESTAURANTE (E2)", 0.35,
        "A-JARDIN-E1")
    for pol, t in ((de.GARITA, "GARITA"), (de.SSHH, "SS.HH.")):
        _pl(msp, pol, "A-ISLA")
        _tx(msp, pol.centroid.coords[0], t, 0.25, "A-ISLA")
    for t in (de.TECHO_R1, de.TECHO_R2, de.TECHO_ISLA):
        _pl(msp, t, "T-TECHOS")
    for p in de.PORTICOS:
        msp.add_line(tuple(map(float, p.p0)), tuple(map(float, p.p1)), dxfattribs={"layer": "E-PORTICOS"})
        _tx(msp, p.p0 + (p.p1 - p.p0) * 0.5, f"{p.nombre} {p.tipo}", 0.3, "E-PORTICOS")
    for nv, l in de.correas():
        msp.add_lwpolyline([tuple(map(float, c)) for c in l.coords], dxfattribs={"layer": "E-CORREAS"})
    for nom, (a, b) in de.VIGAS.items():
        pa, pb = [de.col(x) if isinstance(x, str) else np.asarray(x, float) for x in (a, b)]
        msp.add_line(tuple(map(float, pa)), tuple(map(float, pb)), dxfattribs={"layer": "E-VIGAS"})
        _tx(msp, (pa + pb) / 2, nom, 0.35, "E-VIGAS")
    for linea in de.AMARRES:
        msp.add_lwpolyline([tuple(map(float, de.col(n))) for n in linea], dxfattribs={"layer": "E-VIGAS"})
    for c0, c1 in de.ARRIOSTRES_V:
        msp.add_line(tuple(map(float, de.col(c0))), tuple(map(float, de.col(c1))), dxfattribs={"layer": "E-ARRIOSTRES"})
    for pa, pb in de.ARRIOSTRES_T:
        for q0, q1 in ee.diagonales_techo(pa, pb):
            msp.add_line(tuple(map(float, q0)), tuple(map(float, q1)), dxfattribs={"layer": "E-ARRIOSTRES"})
    for nom, c, tipo in de.columnas():
        _pl(msp, de.cuadrado(nom, ee.SECS[nom].b / 1000), "E-COLUMNAS")
        _pl(msp, ee.huella_zapata(nom), "E-ZAPATAS")
        _tx(msp, (c[0], c[1] + 0.55), f"{nom} {ee.COL_TIPO[nom]} {ee.TIPO_ZAPATA[nom]}", 0.22, "E-COLUMNAS")
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    doc.saveas(ruta)
    return ruta


if __name__ == "__main__":
    print(exportar(os.path.join(AQUI, "salida", "Estacionamiento_Recreo_planta.dxf")))
