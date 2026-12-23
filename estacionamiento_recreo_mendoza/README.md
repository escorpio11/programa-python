# Estacionamiento techado y restaurante recreo central — Jr. Rodríguez de Mendoza

Anteproyecto en **2 etapas** sobre el lote de 820 m² de la esquina del Jr. Rodríguez de
Mendoza con la calle lateral (Mendoza, Amazonas). Se conservan el almacén de leña y el
garaje del propietario.

- **Etapa 1 — estacionamiento 100 % techado para alquilar**: 19 plazas (4 para combis
  tipo Toyota Hiace de 3.00 × 6.00 m, 14 para pick-ups tipo Toyota Hilux / SUV / autos de
  2.70 × 6.00 o 5.70 m, 1 accesible de 3.80 × 6.00 m) y 6 de motos. Pasillo de 7.00 m en
  un solo sentido (ingreso por la calle lateral, salida al jirón), **altura libre de
  3.00 m** (combi con parrilla y carga), garita y SS.HH. Los clientes bajan del vehículo y
  caminan hasta la calle bajo techo.
- **Etapa 2 — restaurante recreo central de 2 pisos** en la isla del estacionamiento (en
  la esquina de las dos calles), construido bajo el techo alto y sobre las columnas que
  quedan listas en la etapa 1: cocina con horno pollero a leña, salón, salón-terraza con
  bar, ascensor y SS.HH. accesibles (≈ 284 m² cerrados, ≈ 100 personas sentadas). Quedan
  13 plazas techadas.

## Entregables (`salida/`)

| Archivo | Contenido |
|---|---|
| `Planos_Estacionamiento_y_Restaurante_Recreo.pdf` | A-01 planta etapa 1 · A-02 planta etapa 2 · A-03 techos y corte (gálibo 3.00 m) · A-04 restaurante (esquema) · E-01 estructura y cimentación |
| `Memoria_Estacionamiento_y_Restaurante_Recreo.pdf` | Memoria descriptiva (6 páginas), presupuesto y alquiler |
| `Presupuesto_y_Alquiler_Estacionamiento_Recreo.xlsx` | Presupuesto por etapas con fórmulas y flujo del alquiler (tarifas editables) |
| `Estacionamiento_Recreo_planta.dxf` | Planta por capas para AutoCAD (m, origen en B) |
| `vistas_previas/*.png` | Imagen de cada lámina |

## Cifras principales (referenciales, con IGV)

| Concepto | S/ |
|---|---|
| Etapa 1: estacionamiento techado | ≈ 600 000 (≈ 185 000 de ello deja la isla lista para el restaurante) |
| Etapa 1 austera (techo de isla bajo, cobertura aluzinc) | ≈ 464 000 (la etapa 2 sube ≈ 83 000) |
| Etapa 2: restaurante recreo | ≈ 680 000 |
| Alquiler, escenario base | ≈ 3 900 al mes; recupero ≈ 15 años administrado por el propietario |

## Código

`diseno_er.py` (geometría y verificación) · `estructura_er.py` (predimensionamiento y
metrado) · `laminas_er.py` (láminas) · `presupuesto_er.py` (presupuesto y alquiler) ·
`memoria_er.py` · `exportar_dxf_er.py` · `generar.py` (regenera todo: `python3 generar.py`).
Reutiliza el marco de dibujo de `../estacionamiento_rodriguez_mendoza/` y utilidades de
`../polleria_campestre_mendoza/`.

## Advertencias

Anteproyecto: medidas del lote tomadas de imagen satelital, capacidad portante supuesta
(1.0 kg/cm²), precios y tarifas referenciales. Antes de construir: topografía,
parámetros urbanísticos (retiros), estudio de suelos, proyecto firmado y licencia.
