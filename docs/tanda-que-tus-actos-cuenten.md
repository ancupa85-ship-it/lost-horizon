# Tanda «Que tus actos cuenten»: plan y análisis de partida (04-12-2026)

Aprobada por Andres el 04-12-2026. Rama: `claude/project-thread-efdol4`. Reglas:
- noche oscura con contraste y rostros ocultos;
- textos en castellano, en `mision1.json` y pasando por `Tx`;
- pruebas solo de las familias afectadas;
- cerrar y reabrir el editor tras montar por Python;
- nada de GPU mientras Andres juega.

Se manda un resumen al coordinador al cerrar cada bloque.

## Estado de partida (lectura del código, 04-12)

- **Finales.** Hoy hay dos salidas, en `ATarsisDirector::Finish(bByMarsh)` (`TarsisDirector.cpp`, hacia la línea 1142):
  - control o camión (`bLeftByTruck`): «MISION CUMPLIDA»;
  - marisma con Ramos: «EL QUE NO ENTREGO».

  Las dos se puntúan igual (FANTASMA / SOMBRA / INFILTRADO / RUIDOSO). No hay enum de finales.
- **ALEPH-07** no aparece en ningún sitio. El objetivo es el «expediente LH-07» (punto `expediente` en `Cell(9,17)`,
  bandera `expediente`). Hay pistas sueltas hacia la Fuente: `fichas_medicas` (LH-04 Vidal, LH-08 en blanco),
  `camara_fria`, `libro_difuntos`, `raciones` / `cocina_raciones` («diecinueve bocas») y `alarcon_traslados`.
- **El parte.** Lo arma `ATarsisDirector::BuildReport` (`TarsisDirector.cpp`, hacia la línea 4218) y lo guarda en el
  slot `TarsisParte` (`UTarsisSave`). Sus textos están en literales del C++: hay que pasarlos a `mision1.json`.
  «LA PROXIMA NOCHE» resume las consecuencias para la misión 2.
- **Jefatura.** Casi todo está en `mision1.json` («puntos»):
  - la puerta, en la celda [4,15], pide `llave_jefatura` (la de Ibarra, o la `llave_repuesto` de Peris);
  - la nota con la clave está en `mesa_alarcon` [3,17];
  - el teclado del archivo está en `Cell(6,17)`, con `VaultCode` 0129;
  - el expediente está en [9,17];
  - el plano de la base, en (440,3420).

  Ruta alternativa: si se corta la antena, Alarcón sale unos 180 s y deja la puerta abierta (`TarsisMoral.cpp`).
  **Alarcón no existe como cuerpo:** es voz y texto, y no está en `guardias.py`. Para traerlo hay que crearlo
  en tiempo de juego, como `SpawnRelief` en `TarsisRelevo.cpp`.
- **Papeles y pase.**
  - `pase_azul` está en el tablón de la sala de guardia (5900,1450; sitio sin medir).
  - `uniforme` está en el barracón oeste (330,2270).
  - El sello `SelloLoc` está en (8300,5050).
  - `PassActive` exige pase sellado, uniforme y estar cerca del control. Entonces solo te ven a menos de 90 cm.
  - No hay impreso, firma ni escena en la que un guardia revise los papeles.
- **Charla «camion» de Lobato y Carmona.** Los sacos de `megascans.py` (-1250,5050) tapaban el sitio (-1300,4950).
  Bloque 0: se ha movido a (-1700,4900).

## Referencia: los finales de la versión web

Están en el repo `lost-horizon`, rama `origin/main`, en `src/13-endings.js` y `src/10-zones3.js`.

| Final | Cómo se llega |
|---|---|
| **SÉNECA** | Llamas por la radio de la Compañía y te entregas: «Aquí LH-07. Vengan a por mí.». |
| **EL MAR** | Huyes en bote. |
| **EL INCENDIO** | Huyes en bote después de quemar el archivo (`W.burned`). Es una variante de EL MAR. |
| **NÍNIVE** | Sales por la carretera de Rota con la verdad completa (la lista). Con el archivo quemado, el texto cambia. |
| **LA CARRETERA DE ROTA** | Sales por la carretera de Rota sin la verdad completa. |

## Bloques

0. **Hecho.** El sitio de la charla «camion» se ha movido 4 m al oeste, fuera de los sacos. `prueba_charlas` tiene que pasar.
1. **Papeles falsos.**
   - Piezas:
     - impreso en blanco: en la jefatura o el archivo, y un segundo en un sitio abierto para tener dos vías (transmisiones);
     - sello: el de Sanz, ampliado;
     - firma de Ibarra o de Alarcón, calcada a contraluz con una acción breve: con lámpara o con tu linterna, y conociendo un modelo de firma (cuadrante o traslados).
   - Resultado: el salvoconducto, que sirve en el control (igual que `PassActive`) y en la puerta de la jefatura o la sala de guardia sin llave.
   - Revisión: un guardia mosqueado y cerca te pide los papeles (escena corta, E). Lobato o alguien con moral menor de 35 deja pasar aunque falte algo. Sanz e Ibarra exigen sello y firma. El resto, dos de tres. Si fallan, alto.
   - Fichas del mapa con «te permite». Escena «papeles» en el F1. `prueba_papeles`.
2. **La jefatura como desenlace.**
   - Alarcón, creado en tiempo de juego en su mesa (`Cell(3,17)`), rostro oculto, sin ronda. Con la antena cortada hace el recado a la antena y vuelve.
   - Al entrar, un encuentro según los datos confirmados (raciones, libro de difuntos, fichas, traslados, cámara fría), la forma de entrar y el parte:
     - con papeles, te toma por oficial;
     - con rehén, negocia (abre el archivo);
     - con la antena, puerta abierta y vuelve;
     - por la fuerza, alarma.
   - El expediente LH-07 nombra a ALEPH-07, y lo que dice varía según lo que sepas (`AlephTruth` = cuántas pistas clave tienes confirmadas). `prueba_jefatura`.
3. **El parte decide el final.**
   - `enum ETarsisEnding { Mar, Incendio, Seneca, Ninive, CarreteraRota }`, con dos vías por final:
     - Mar: marisma con Ramos, o camión;
     - Incendio: quemar el archivo con gasolina (bidón del desguace o del generador; si no hay objeto, añadirlo) y salir;
     - Séneca: entregarse por la radio de transmisiones (`EmisoraLoc`) o rendirse ante Alarcón;
     - Nínive: salir por el control con ALEPH-07 confirmado (verdad completa) y el expediente;
     - Carretera de Rota: lo mismo, sin la verdad completa.
   - Los textos de `BuildReport` pasan a `mision1.json`. El parte resume rehenes, heridos, muertos, moral y datos, y anuncia el final. La puntuación de sigilo se queda.
   - Se guarda el final en `TarsisParte` para «Ricino».
   - Escenas del F1 para cada final. `prueba_finales`.
4. **Arte.**
   - Caja militar grande de cobertura sin dentado: de Fab gratis (la sesión ya está iniciada) o, si no, rehecha en Blender.
   - Volver a medir «patio con guardias» con el editor visible.
5. **Build empaquetada.**
   - Desarrollo, Windows, con F1, en `C:\LostHorizon\builds\`.
   - Medir VRAM y fps en 3 o 4 sitios.
   - Que Andres pueda lanzarla con doble clic.

Cierre: capturas de la jefatura y de las pantallas de final, commit y push, y dejar el editor abierto.

## Bloque 1, hecho (04-12-2026): papeles falsos

Código: `unreal/Source/Tarsis/TarsisPapeles.cpp`. Textos, puntos, datos y la charla, en `mision1.json`.

**Enfoques abiertos que se miraron** (solo la idea; no se copia código):

- Inspección de documentos por reglas, como en los clones de «Papers, Please». Ninguno de los que salen tiene una
  licencia MIT, BSD o Apache confirmada, así que no se usa nada de ellos.
- [azayrahmad/0AD-Morale-System](https://github.com/azayrahmad/0AD-morale-system) (MIT), que ya usamos: la moral del
  guardia afloja la revisión.
- Narrativa por cualidades y requisitos ([dmasad/StoryletManager](https://github.com/dmasad/StoryletManager), MIT):
  cada guardia pide un nivel y tú llevas otro. Se queda en banderas de la misión, sin biblioteca nueva.

**Las tres piezas del salvoconducto**

| Pieza | Dónde | Cómo |
|---|---|---|
| Impreso en blanco | Transmisiones, sobre la caja de madera (sitio abierto). Otro en la jefatura, sobre el baúl de junto a la puerta. | E. Bandera `impreso`. |
| Sello | El de caucho de la garita de Sanz (`SelloLoc`), el mismo del pase azul. | E con el impreso en la mano; no pide saber nada. Bandera `impreso_sellado`. |
| Firma | Se calca a contraluz sobre un papel que la lleve y que ya hayas leído: el cuadrante de relevos (Ibarra), las fichas de la enfermería o la nota de la mesa de Alarcón (Alarcón). | E y 5 s quieto (`PapersTraceSeconds`), con tu linterna encendida o una lámpara que te dé de lleno (`PapersTraceLight` 0,42). Banderas `impreso_firmado` y `firma_ibarra` o `firma_alarcon`. |

Con las tres, bandera `salvoconducto`. El HUD dice lo que llevas encima de la tira del objeto.

**La revisión.** Con el capote puesto y algún papel, el guardia que se mosquea al verte ya no pasa a la alerta: da el
alto y pide papeles. Tienes 10 s (`PapersAnswerSeconds`) para acercarte andando a menos de 3 m y enseñarlos con la E;
los lee 2,6 s y decide:

| Quién | Qué pide |
|---|---|
| Lobato (`papers_rule` 0) y cualquiera con la moral por debajo de 35 | Le vale cualquier papel. |
| Vega, Moya, Peris, Ramos, Carmona (`papers_rule` 1) | Dos cosas de tres. |
| Sanz e Ibarra (`papers_rule` 2) | Impreso, sello y firma. Ibarra, además, conoce su firma: con la suya calcada no cuela. |

- Si pasa, ese guardia no vuelve a pararte mientras lleves el capote y no haya alarma.
- Si falla, si no te acercas a tiempo o si echas a correr, alerta de verdad.
- El pase azul cuenta como papel: sin sellar 1, sellado 2, y en el control de salida 3.

**Lo que abre el salvoconducto completo**

- El control de salida, igual que el pase azul sellado (`PassActive`).
- La puerta de la jefatura sin la llave: llamas (E) y Alarcón abre. Con la firma de Alarcón calcada no abre, la base
  queda en guardia y ese papel deja de valer ahí.

**Mapa mental.** Ficha nueva «Papeles» con cuatro datos y su «te permite»: `papel_impreso`, `papel_firma`,
`papel_puertas` y `papel_revision`. Tres se oyen en la charla nueva «papeles» (Ramos pregunta a Ibarra, en el sitio
medido de la charla de la antena) y se comprueban haciéndolo; el de la firma lo recuerda Cuttlas al coger el impreso.

**Menú de pruebas (F1).** Objetos nuevos: impreso en blanco y salvoconducto completo. Escena «papeles»: de uniforme,
con impreso y sello, Vega te da el alto.

**Pruebas.** `prueba_papeles` (39 comprobaciones). Con las familias afectadas (datos, charlas, charlas2, depuración,
mapa por pestañas y rehén): 202 de 202.

