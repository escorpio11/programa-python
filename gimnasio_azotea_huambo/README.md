# AZOTEA GYM — gimnasio en la azotea (Huambo, Rodríguez de Mendoza, Amazonas)

Proyecto del gimnasio en la azotea techada de la casa: 13 máquinas de fuerza, recepción con
12 lockers, zona funcional y los dos baños con ducha ya construidos. Se conservan el lavadero, el
tanque elevado y los dos tragaluces (no se cubren).

## Entregables (`salida/`)

| Archivo | Contenido |
|---|---|
| `Presentacion_Azotea_Gym.pdf` | Presentación de 17 diapositivas para mostrar y convencer (vistas 3D, distribución, inversión, recuperación, plazo) |
| `Recorrido_Azotea_Gym.mp4` | Video de recorrido interior de 17 s (1280 × 720) |
| `vistas_3d/*.jpg` | 14 vistas 3D: aéreas, recepción, peso libre, sala, máquinas, lockers, noche y planta |
| `Planos_Azotea_Gym.pdf` | 9 láminas A3 (abajo); `vistas_previas/*.png` trae cada lámina como imagen |
| `Azotea_Gym_planta.dxf` | Planta por capas, en metros, para AutoCAD |
| `Presupuesto_Azotea_Gym.xlsx` | Presupuesto por partidas con fórmulas, resumen, recuperación de la inversión y cronograma |
| `Memoria_Descriptiva_Azotea_Gym.pdf` | Memoria descriptiva (criterios, acabados, instalaciones, cargas, seguridad, presupuesto) |
| `presentacion/` | Fuente de la presentación (diapositivas HTML, hoja de estilos e imágenes) |

| Lámina | Título |
|---|---|
| A-01 | Planta de distribución propuesta y relación de máquinas |
| A-02 | Cotas, circulación, evacuación y verificación de pasos libres |
| A-03 | Comparativo: plano base vs. propuesta |
| A-04 | Recepción, lockers y vestíbulo de servicios |
| A-05 | Cortes y alturas (máquinas frente al techo) |
| A-06 | Pisos, cerramiento y acabados |
| IE-01 | Iluminación, tomacorrientes y ventilación |
| E-01 | Cargas sobre la losa (coordinación con el ingeniero estructural) |
| V-01 | Verificación de medidas en obra |

## El proyecto en cifras

- Azotea techada de 98.0 m²; sala útil de 76.5 m²; máquinas 29.3 m² (38 %); aforo simultáneo de 16 personas.
- 13 máquinas del Catálogo 2026 Fitness Extreme: S/ 56,100. Accesorios de peso libre: S/ 10,460.
- Inversión referencial total con IGV: **S/ 121,294** (etapa de apertura S/ 115,033; mejoras S/ 6,260).
- Punto de equilibrio con los supuestos de partida: 32 socios (mensualidad supuesta de S/ 70).

## Planos de lunas (`salida_lunas/`)

Tres hojas A3 y una A4 con fotos para el vidriero, y una memoria de cálculo A4 para el ingeniero, versión 3.
Las medidas del plano a mano del propietario (diciembre 2026) están en el bloque DATOS de `plano_lunas.py`;
el resto las lee de ahí.

| Hoja | Archivo | Se genera con | Contenido |
|---|---|---|---|
| L-01 | `Plano_Lunas_Azotea_A3.pdf` | `python3 plano_lunas.py` | Planta 1/75 y cuatro detalles: diseño, gota de agua, vigueta Este, viguetas Norte |
| L-02 | `Plano_Lunas_Medidas_por_Vano_A3.pdf` | `python3 plano_lunas_vanos.py` | Vista 1/50 de los 10 vanos con la medida de cada luna, módulo típico de la estructura y cuadro: 118 lunas (62 fijas, 28 corredizas, 28 batientes) |
| L-03 | `Plano_Lunas_Perfiles_A3.pdf` | `python3 plano_lunas_perfiles.py` | Corte 1/10, perfiles y vidrio, fijaciones, batiente de 0.60 × 0.86 m y tablas de verificación |
| L-04 | `Fotos_Lunas_Referencia_A4.pdf` (no está en el repositorio) | `python3 plano_lunas_fotos.py` | Hoja A4 con las cuatro fotos, el contorno y el código de cada vano, y el lugar de cada toma |
| A4 | `Memoria_Calculo_Lunas_A4.pdf` | `python3 memoria_lunas.py` | Cargas, vidrio, 21 parantes, fijaciones, parapeto, techo, batiente, especificaciones y firma |

Las fotos de la casa y la hoja L-04 no se suben porque el repositorio es público. Para regenerarla, poner
`este.jpg`, `oeste.jpg`, `norte.jpg` y `sur.jpg` (1280 × 960) en `fotos_lunas/`.

### Verificación con la norma peruana (`verificacion_lunas.py`)

Se ejecuta sola, imprime cada comprobación y termina con error si algo no cumple. L-03 y la memoria toman
de ahí sus números.

- **Viento (E.020)**: 75 km/h, 78 km/h a 12 m, C = 0.7 + 0.8 con ventanas abiertas: 46 kgf/m² (448 Pa). Se usa
  la tabla de 450 Pa de la E.040. El sismo de la E.030 de 2026 da menos (29 kgf/m²).
- **Estructura**: tubo de aluminio 6063-T5 de 38 × 82 × 2 mm (1½″ × 3¼″). El parante más exigido (S1) pide
  8.6 cm⁴ y tiene 40.9; trabaja a 22 de 67 MPa. Con 100 km/h llega a 39.
- **Vidrio**: laminado 3 + 3 mm en todas las lunas. Reemplaza al film: la E.040 (art. 3.18) no acepta láminas
  adheridas en vidrio primario o templado.
- **Batiente de 0.60 × 0.86 m**: factible como proyectante (gira arriba, abre hacia afuera, 30 cm como máximo).
- **Condiciones que no se pueden comprobar desde los planos**: columnetas cada 2.50 m y solera de concreto en el
  parapeto, un estabilizador del techo en cada horquilla, anclaje de las cerchas (cerrar la azotea aumenta el
  empuje hacia arriba), ficha de la Serie 25 y firma de un ingeniero civil colegiado.

### Reparto

Se cambia en DATOS DEL REPARTO de `plano_lunas_vanos.py`:

- **Lunas de unos 60 cm** (a pedido del propietario, por el viento en tercer piso): cada vano se divide en
  franjas iguales, lo más cerca posible de 0.60 m. Quedan entre 0.50 y 0.675 m a ejes de perfil.
- **Intercaladas**: una franja fija abajo y arriba, y la siguiente con corrediza abajo y batiente arriba.
  En las dos esquinas del frente la luna es siempre fija.
- **Estructura de aluminio**: marco en todo el vano, travesaño a 0.95 m y un parante cada dos lunas (unos
  1.20 m). En la parte baja no puede haber parante en cada luna: la corrediza pasa sobre su fija vecina.
- **Parte baja a 0.95 m en todos los vanos** (propuesta: el bosquejo no daba esta altura). Las lunas de
  arriba miden de 0.32 a 0.86 m, según la pendiente del techo.
- La salida de tubo del vano E2 va por una luna fija.

Pendiente de medir o recibir:

- **Alturas del lado Oeste**: se tomaron las del lado Este y van con asterisco. Medirlas antes de fabricar.
- **Detalle gota de agua**: el de L-01 es uno típico; falta el croquis del propietario (llegó repetido el del
  diseño de las lunas). Su espesor resta altura libre.
- **Tubo del vano E2**: según las fotos mide unos 12 cm de diámetro y está a 1.10 m ± 0.10 de la columna, por dentro
  del parapeto y frente a un parante. Medirlo y prever un codo para sacarlo por la luna fija de al lado.
- **Columnetas del parapeto**: en las fotos se ven en E2, E3 y E4, con tramos de unos 2.50 m o menos. En N1 y S1 no se ven.
- **Calamina roja del lado Oeste**: tapa O1 a O4. Si no se retira, las batientes de ese lado no pueden abrir.

## Versión B — con zona de cardio (`salida_B/`)

Variante que añade **2 cintas de correr (Trotadora TTX18) y 2 bicicletas (Spinning FX18)** sin
retirar ninguna de las 13 máquinas: 17 equipos, ocupación 45 % (la versión A tiene 38 %).

- **Cardio en la esquina del lado mercado**, frente a un ventanal: es donde el techo es más alto
  (2.73 m; un corredor de 1.85 m tiene 0.53 m libres), la cinta 1 queda sobre la viga del eje 6 y
  los baños están a un paso. Detrás de las cintas queda 1.00 m de zona de seguridad marcada en el
  piso y, después, 1.20 m de paso a los baños.
- **Peso libre reunido**: el press plano pasa al centro de la sala este, junto al mancuernero y los
  bancos. Las dominadas pasan al muro del fondo (sobre la viga del eje 2) y el hip thrust vuelve
  casi a su sitio del plano base. Prensa, crossover, extensión, aductor, mancuernero y bancos no se
  mueven.
- **Lo que se cede**: se elimina la zona funcional de grass, el mostrador baja de 1.50 a 1.20 m y
  varios pasos quedan en el mínimo (0.45 a 1.10 m).
- **Inversión referencial con IGV: S/ 148,062** (máquinas S/ 80,300). Punto de equilibrio: 34 socios.
- **Verificaciones adicionales**: potencia eléctrica contratada (las dos cintas suman unos 4.4 kW y
  cada una lleva circuito propio) y efecto dinámico de las cintas sobre la losa.

Mismos entregables que la versión A, con sufijo `_B`. Se regenera con
`GYM_VERSION=B python3 generar.py`, `GYM_VERSION=B node render.mjs`,
`GYM_VERSION=B node render_video.mjs` y `GYM_VERSION=B node presentacion_pdf.mjs`.

## Decisiones de diseño (versión A)

- **Recepción** junto a la llegada de la escalera: mostrador de 1.50 m, panel de marca
  retroiluminado y 12 lockers espalda con espalda. El muro del tragaluz E se cierra con
  policarbonato opal hasta 2.40 m: da luz natural sin tapar el tragaluz.
- **Sala este** (peso libre, tren superior, tren inferior, crossover): conserva la ubicación del
  plano de distribución, con las máquinas pesadas sobre las vigas de los ejes.
- **Sala oeste**: press plano, hip thrust y dominadas se reubican para liberar el frente de los
  baños construidos, el lavadero y el hall de recepción (pasos de 1.10 m o más).
- **Lavadero y tanque**: se mantienen; una celosía de listones los oculta desde la sala.
- **Zona funcional** de grass sintético al centro de la sala este.

## Antes de ejecutar

0. **Ajustar las versiones A y B a las medidas de diciembre 2026.** El lado Este mide 14.62 m, igual
   que el plano base, y ambas versiones están dibujadas con 14.97 m: sobran 0.35 m. Además, el techo
   baja más de lo previsto hacia el Norte: con parapeto de 1.00 m quedan unos 5 cm libres sobre el
   crossover (2.30 m) y, en la versión B, unos 10 cm sobre las dominadas.
1. **Medir con wincha** (lámina V-01). El baño construido mide 3.70 m interiores y el plano base
   3.35 m; el plano de techo acota luces mayores (4.73 / 4.87 / 3.52 / 1.26 m). El modelo respeta
   la medida de obra del baño y desplaza 0.35 m lo que queda a su derecha (largo 14.97 m).
2. **Evaluación estructural** de losa y vigas por ingeniero civil colegiado: la Norma E.020 pide
   400 kgf/m² para gimnasios.
3. **Altura bajo la cercha del eje 2**: el crossover mide 2.30 m; confirmar 2.35 m o más.
4. Confirmar si ya existe cerramiento sobre el parapeto (se descuenta del presupuesto) y cotizar el
   flete a Huambo. Los precios que no son de catálogo son referenciales.

## Código

| Módulo | Qué hace |
|---|---|
| `diseno.py` | Geometría única (existente + propuesta), máquinas, verificación de pasos y alturas, escena 3D |
| `laminas.py` | Las 9 láminas A3 y los metrados |
| `presupuesto.py` | Partidas, totales, recuperación y cronograma → Excel |
| `memoria.py` | Memoria descriptiva → PDF |
| `exportar_dxf.py` | Planta → DXF |
| `generar.py` | Regenera planos, presupuesto, DXF y memoria: `python3 generar.py` |
| `render3d/web/` | Modelo three.js (`gym.js`, `maquinas.js`, `escena.json`) |
| `render3d/render.mjs` | Vistas 3D: `cd render3d && npm install && node render.mjs ../salida/vistas_3d 1920 1080` |
| `render3d/render_video.mjs` | Video de recorrido: `node render_video.mjs` |
| `render3d/presentacion_pdf.mjs` | PDF de la presentación: `node presentacion_pdf.mjs` |

Requiere Python 3 con `matplotlib`, `openpyxl`, `reportlab`, `ezdxf`, `pillow`, y Node con `playwright`.
