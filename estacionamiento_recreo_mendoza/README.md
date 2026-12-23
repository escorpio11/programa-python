# Estacionamiento techado y restaurante recreo central — Jr. Rodríguez de Mendoza

Anteproyecto en **2 etapas** sobre el lote de 820 m² de la esquina del Jr. Rodríguez de
Mendoza con la calle lateral (Mendoza, Amazonas, Perú). Se conservan el almacén de leña y
el garaje del propietario.

- **Etapa 1 — estacionamiento 100 % techado para alquilar**: 13 plazas (4 para combis
  tipo Toyota Hiace de 3.00 × 6.00 m, 8 para pick-ups tipo Toyota Hilux / SUV / autos de
  2.70 × 6.00 m, 1 accesible de 3.80 × 6.00 m) y 8 de motos. Pasillo de 7.00 m en un solo
  sentido (ingreso por la calle lateral, salida al jirón), **altura libre de 3.00 m**
  (combi con parrilla y carga). Los clientes bajan del vehículo y caminan hasta la calle
  bajo techo. **La isla central de recreo no tiene estacionamiento**: es un jardín con la
  garita y los SS.HH.
- **Etapa 2 — restaurante recreo de 2 pisos** sobre la isla, apoyado en las columnas CI-1
  que quedan listas en la etapa 1, **sin ascensor**: el 1.er piso concentra el ingreso
  accesible, el SS.HH. accesible y todo el servicio; la terraza del 2.º piso se sube por
  escalera (≈ 284 m² cerrados, ≈ 100 personas sentadas).

## Estructura metálica (RNE: E.020, E.030, E.090 LRFD)

| Elemento | Perfil (tubo ASTM A500, barras de 6 m) |
|---|---|
| Tijerales TJ-1 a TJ-5 (11 pórticos) | cordones 75×75×2.5 mm · montantes y diagonales 50×50×2.0 mm |
| Correas @ 1.09 m | 100×50×3.0 mm |
| Columnas CM-1 (10) / CM-2 (3) | 100×100×4.0 mm / 150×150×4.5 mm |
| Columnas CI-1 de la isla (7) | 200×200×6.0 mm (listas para el restaurante) |
| Vigas de celosía VT-1 / VB-1 | cordones 100×100×3.0 / 75×75×2.5 mm |
| Amarres · arriostres | 100×100×3.0 mm · varilla Ø 5/8" con templador |
| Placas base · pernos | PL 300×300×12.7 y 400×400×19 mm · F1554 Gr. 36 Ø 5/8" y Ø 3/4" |
| Zapatas | Z-1 1.00×1.40 · Z-2 1.50×1.50 · Z-3 1.40×1.40 · Z-4 1.50×1.80 + viga VC-1 |

Acero estructural ≈ 10.3 t (16.8 kg/m² de techo); cobertura TR-4 aluzinc prepintada 0.40 mm.

## Entregables (`salida/`)

| Archivo | Contenido |
|---|---|
| `Planos_Estacionamiento_y_Restaurante_Recreo.pdf` | A-01/A-02 plantas por etapa · A-03 techos y corte · A-04 restaurante · E-01 estructura y cimentación · E-02 pórticos y tijerales · E-03 vigas y arriostres · E-04 detalles y especificaciones |
| `Lista_Materiales_Estructura_Metalica.xlsx` | Lista para cotizar: tubos en barras, planchas, pernos, pintura, cobertura, despiece por pórtico y columna, cimentación y condiciones de cotización |
| `Memoria_Estacionamiento_y_Restaurante_Recreo.pdf` | Memoria descriptiva y de la estructura, presupuesto y alquiler |
| `Presupuesto_y_Alquiler_Estacionamiento_Recreo.xlsx` | Presupuesto por etapas con fórmulas y flujo del alquiler (tarifas editables) |
| `Estacionamiento_Recreo_planta.dxf` | Planta por capas para AutoCAD (m, origen en B), con pórticos, correas, zapatas y arriostres |
| `vistas_previas/*.png` | Imagen de cada lámina |

## Cifras principales (referenciales, soles con IGV)

| Concepto | S/ |
|---|---|
| Etapa 1: estacionamiento techado + jardín | ≈ 445 000 |
| — de ello cimentación + estructura metálica + cobertura | ≈ 252 000 (≈ 175 000 directo solo estructura y cobertura) |
| — de ello preparación de la isla para el restaurante | ≈ 15 000 |
| Etapa 2: restaurante recreo (sin ascensor) | ≈ 703 000 |
| Alquiler, escenario base | ≈ 2 600 al mes; recupero ≈ 19 años administrado por el propietario |

## Código

`diseno_er.py` (geometría y verificación) · `estructura_er.py` (análisis de pórticos,
verificación E.090, zapatas, metrado y costo) · `laminas_er.py` + `laminas_estructura_er.py`
(láminas) · `lista_materiales_er.py` · `presupuesto_er.py` (presupuesto y alquiler) ·
`memoria_er.py` · `exportar_dxf_er.py` · `generar.py` (regenera todo: `python3 generar.py`).
Reutiliza el marco de dibujo de `../estacionamiento_rodriguez_mendoza/` y utilidades de
`../polleria_campestre_mendoza/`.

## Advertencias

Anteproyecto: medidas del lote tomadas de imagen satelital, capacidad portante supuesta
(1.0 kg/cm²), zona sísmica adoptada Z = 0.35 del lado seguro (la E.030-2018 pone a Mendoza
en zona 2), precios y tarifas referenciales. Antes de construir: topografía, parámetros
urbanísticos (retiros), estudio de suelos, proyecto de estructuras firmado por un ingeniero
colegiado (CIP) y licencia.
