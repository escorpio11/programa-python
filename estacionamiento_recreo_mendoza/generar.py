"""Regenera todo: verificación, láminas, presupuesto, lista de materiales, DXF y memoria.   python3 generar.py"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import diseno_er  # noqa: E402
import exportar_dxf_er  # noqa: E402
import laminas_er  # noqa: E402
import lista_materiales_er  # noqa: E402
import memoria_er  # noqa: E402
import presupuesto_er  # noqa: E402

prob = diseno_er.verificar()
print("verificación:", prob or "sin problemas")
if prob:
    sys.exit(1)
sal = os.path.join(AQUI, "salida")
prev = os.path.join(sal, "vistas_previas")
print(laminas_er.generar(sal, prev))
print(presupuesto_er.exportar_xlsx(os.path.join(sal, "Presupuesto_y_Alquiler_Estacionamiento_Recreo.xlsx")))
print(lista_materiales_er.exportar_xlsx(os.path.join(sal, "Lista_Materiales_Estructura_Metalica.xlsx")))
print(exportar_dxf_er.exportar(os.path.join(sal, "Estacionamiento_Recreo_planta.dxf")))
print(memoria_er.generar(os.path.join(sal, "Memoria_Estacionamiento_y_Restaurante_Recreo.pdf"), prev,
                         os.path.join(sal, "_tmp_memoria")))
