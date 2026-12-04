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

## Bloque 2, hecho (04-12-2026): la jefatura como desenlace

Código: `unreal/Source/Tarsis/TarsisJefatura.cpp`. Textos, puntos y datos, en `mision1.json`.

**Enfoques abiertos que se miraron** (solo la idea): los guiones con variables y condiciones de
[SUDS](https://github.com/sinbad/SUDS) (MIT) y de [ink](https://github.com/inkle/ink) (MIT), que ya se compararon en la
guía de puzles con ampliar `mision1.json`. Se mantiene lo elegido entonces: frases en `mision1.json`, condiciones sobre
las banderas de la misión y prueba desde `pruebas.py`. Para lo que hace ceder a Alarcón, los requisitos por cualidades
de StoryletManager (MIT).

**Alarcón tiene cuerpo.** Está de pie ante su escritorio (el de la pared oeste, con el flexo), de espaldas al despacho
y a la puerta, con capote y capucha: no se le ve la cara. No es un guardia: ni ve ni oye ni patrulla. Es la malla y la
postura de reposo de Ibarra (`AlarconLooksLike`), como Vidal en el calabozo, con un bloque que no se ve para que no se
le atraviese y una luz cálida sobre la mesa que no cuenta para el sigilo. Cuando sale a mirar la antena, el despacho
queda vacío; si vuelve contigo dentro, te encuentra.

La nota con la clave ya no está en la alfombra del centro: está sobre su escritorio, junto al plano. Si hay dos cosas a
mano, la E coge antes la que se coge una vez (el plano) que la que se relee (la nota).

**El encuentro.** Entrar de pie lo empieza. Agachado y sin linterna no te oye hasta que te acercas a 3,3 m: se puede
cruzar hasta el teclado del archivo. Lo que dice y lo que puedes contestar depende de tres cosas:

| De qué depende | Qué cambia |
|---|---|
| Cómo has entrado (`JefEntry`) | **llave** (la de Ibarra o la de repuesto): pregunta quién eres. **papeles** (te abrió él): te toma por un oficial de Rota y te abre el archivo si se lo pides. **rehén**: negocia y lo abre; la base queda en guardia y la alarma llega al soltarlo. **antena** (vuelve y estás dentro): se queda entre tú y la puerta. **fuerza** (base en alerta): no hay conversación, da la alarma. |
| Lo que has comprobado de lo de abajo (`AlephTruth`, 0 a 5) | Con 3 pruebas cede: teclea la clave él mismo, abre el archivo y no da la alarma. Con 1 o 2 no basta, pero no llama a nadie y dice cuántas faltan. Sin ninguna, descuelga el teléfono. |
| Lo que llevas hecho esta noche | Con muertos le hace falta una prueba más (dos más con tres muertos o más). Su primera frase cambia si nadie te ha visto o si has matado. |

Siempre se puede callar (con la llave, eso es alarma) o entregarse (final SÉNECA). Después se le puede volver a hablar
con la E, por si traes más pruebas. La alarma tarda 5 s (`JefAlarmDelay`): base en guardia y los dos guardias más
cercanos corriendo a la jefatura.

**Las cinco pruebas** (ficha nueva «Lo de abajo» en el mapa mental, cada una con su «te permite»):

| Prueba | Dónde se comprueba |
|---|---|
| `abajo_raciones` | El parte de raciones de la cocina. |
| `abajo_difuntos` | El libro de difuntos de la capilla. |
| `abajo_fichas` | Las fichas médicas de la enfermería. |
| `abajo_camara` | La cámara fría de la enfermería. |
| `alarcon_traslados` | Las fichas (firma el jefe de la base) o el propio expediente. |

**El expediente LH-07.** Al cogerlo pasa a ser un objeto del selector, ya en la mano: el clic lo abre, como una hoja
mecanografiada (la misma hoja del parte). Dice que el sujeto LH-07 eres tú y remite a ALEPH-07. Lo que entiendes
depende de las pruebas:

- Con 0 o 1: un nombre que no te dice nada, y dónde buscar.
- Con 2 o 3: es algo que tienen abajo y a lo que bajan gente.
- Con 4 (`AlephNeed`): todo. ALEPH-07 es la Fuente, y el dato queda comprobado: **la verdad completa**.

Si compruebas algo nuevo con el expediente ya leído, vuelves a él solo.

**Menú de pruebas (F1).** Objetos: expediente y bidón. Datos: «comprobar las cinco pruebas de lo de abajo». Escena
«jefatura»: ante la puerta, con la llave y tres pruebas.

**Pruebas.** `prueba_jefatura` (42 comprobaciones): el cuerpo y hacia dónde mira, las cinco entradas, ceder con tres
pruebas, el expediente en sus tres niveles y entregarse.

## Bloque 3, hecho (04-12-2026): el parte decide el final

Código: `unreal/Source/Tarsis/TarsisFinales.cpp` (`ETarsisEnding`, `DecideEnding`, `EndBy`, `BuildReport`). Todos los
textos están en `mision1.json` (`final_*`, `inf_*`, `cons_*`).

| Final | Vía 1 | Vía 2 | Qué le pasa a la Fuente |
|---|---|---|---|
| **EL MAR** | El portillo de la marisma, con Ramos. | El bote de la brecha del muro norte, donde empezaste. | Sigue como estaba. |
| **EL INCENDIO** | El bidón de junto al generador. | El bidón del desguace. | Se queda sola, sin que nadie lo decidiera. |
| **SÉNECA** | La emisora de transmisiones: «Aquí LH-07. Vengan a por mí.» | Decírselo a Alarcón en la jefatura. | Sigue como estaba. |
| **NÍNIVE** | A pie por el control, con la verdad completa. | En la caja del camión, con la verdad completa. | Queda libre a propósito. |
| **LA CARRETERA DE ROTA** | A pie por el control, sin la verdad completa. | En el camión, sin la verdad completa. | Sigue como estaba. |

Cómo se decide, por orden (`DecideEnding`):

1. Entregarse es SÉNECA.
2. Por la carretera con la verdad completa es NÍNIVE, aunque arda el archivo (la tarjeta lo dice).
3. Con el archivo quemado, salgas por donde salgas, EL INCENDIO.
4. Por el agua, EL MAR.
5. Lo que queda, LA CARRETERA DE ROTA.

Para irte hace falta el expediente o haber quemado el archivo (`CanLeave`).

**Quemar el archivo.** Con el bidón y la puerta blindada abierta, dentro del archivo: E y 4 s rociando. Si el
expediente seguía en su mesa, arde con lo demás. Hay cuatro luces que tiemblan y, a los 8 s, la central da la voz: base
en guardia cinco minutos y los tres guardias más cercanos van a la jefatura. Suena `fuego` si existe; si no, la lluvia
con el tono bajado.

**La emisora.** Con la red viva, la E abre tres opciones: dejarla muda (lo de antes), llamar y entregarte, o dejarla.

**Cómo acaba la noche** (`EndBy`):

1. La cinemática de la salida, si la hay (la carretera o la marisma), con el nombre del final.
2. A los 6 s (`EndCardWait`), la tarjeta del final: el nombre en grande, lo que pasa según la vía y lo que llevas
   hecho, lo que le pasa a la Fuente, la voz de Laura Sorolla en 2026 y los números de la noche.
3. Con la E o el clic, el parte del día siguiente. Resume la noche (rehenes, heridos, muertos, derribados, moral de la
   tropa, datos y pruebas), dice lo que cambia la próxima noche y anuncia el final.

El parte se guarda en `TarsisParte` con el final (`Ending`, `EndingId`, `EndVia`), las pruebas, si leíste el expediente,
si ardió el archivo y lo que hizo Alarcón, para «Ricino».

**Menú de pruebas (F1).** Cinco escenas, una por final: `final_mar`, `final_incendio`, `final_seneca`, `final_ninive` y
`final_rota`.

**Pruebas.** Cinco familias, una por final (cada final acaba la partida): `prueba_final_mar` (con la tabla entera de
`DecideEnding`), `prueba_final_incendio`, `prueba_final_seneca`, `prueba_final_ninive` y `prueba_final_rota`. 116
comprobaciones. SÉNECA ante Alarcón se prueba al final de `prueba_jefatura`.

**Cierre de los bloques 2 y 3 (04-12, por la mañana, tras el reinicio del PC).**

- El fuego ya no son solo luces: lenguas de brasa sobre las estanterías, los archivadores, la mesa y el reguero, que
  prenden una tras otra, y bocanadas de humo que salen por el tejado con un resplandor naranja encima. Es provisional
  (esferas con `M_Ascua` y `M_Humo`): se rehace en la tanda de físicas y experiencia visual.
- Con la noche acabada, el HUD de juego ya no asoma detrás de la tarjeta del final ni del parte.
- Pruebas de las familias afectadas (papeles, jefatura y los cinco finales): **199 de 199**.
- Capturas en `C:\LostHorizon\capturas-pcnuevo\actos_b1_*`, `actos_b2_*` y `actos_b3_*` (las toma
  `tools/unreal/visual_finales.py`).
- `tools/unreal/remoto/`: los guiones con que se maneja el editor desde fuera (abrir, compilar, pasar pruebas, lanzar
  un guion y esperar, y el registro de la tarjeta gráfica). Guardan y reponen las partidas de `Saved/SaveGames`.


## Bloque 4, hecho (04-12-2026): la caja grande de cobertura

**Qué había.** Las 29 casillas `c` del plano llevaban la caja de `tools/blender/modelos.py`: un bloque de 1,8 x 1,8 x 1,3 m
con un marco liso y un travesaño en diagonal, que es el que se veía dentado.

**De Fab, no.** La idea era un paquete gratuito de Fab, pero instalarlo pide la ventana de Fab del editor (no se puede
hacer por código) y sus archivos no pueden ir a git. En el proyecto ya había cajas de Megascans y de Poly Haven, todas
pequeñas (de 26 a 124 cm): estiradas a 1,8 m, las tablas saldrían del doble de su tamaño.

**Rehecha en Blender** (`tools/blender/caja_grande.py`, dos variantes, 3992 triángulos cada una): un cajón de embalaje
tabla a tabla.

- Tres patines y un suelo: no apoya plana, y debajo queda una rendija de sombra.
- Paredes de tablas verticales de 14 cm, cada una con su bisel y un pelo más metida o más salida que la de al lado.
- Listones por fuera, dos en horizontal y tres en vertical por cara. Ninguno en diagonal.
- Tapa de tablas con tres travesaños, y cantoneras de chapa en las esquinas.
- Pintada de verde caqui, con alguna tabla repuesta sin pintar. Son cuatro instancias de `MI_madera` con otro tinte
  (`MI_caja_oliva`, `MI_caja_oliva2`, `MI_caja_madera` y `MI_caja_liston`), así que no gasta ni una textura nueva.

**En el nivel** (`tools/unreal/cajas.py`): quita las 29 cajas viejas y pone las nuevas en la carpeta «Cajas», con Nanite y
colisión de caja. Van a escala para que la colisión ocupe la casilla entera (180 x 180 x 130 cm, comprobado): la
cobertura, lo que ven los guardias y el mapa de navegación son los de antes. Giradas solo a 90 o 270 grados, porque la
textura de tablas va alineada al mundo: así las tablas de la tapa quedan siempre a favor de la veta.

**Ojo:** `montar_base.py` devuelve las cajas viejas. Después hay que pasar `cajas.py` otra vez.

**Pruebas** de las familias afectadas (guardias, perímetro, cobertura, materia, armados, relleno y paso): **173 de 173**.

**Rendimiento** (Épico con los píxeles de 1440p, editor recién abierto y a la vista; `medir.py`). Entre paréntesis, la
medida de la puesta a punto del 01-12:

| Sitio | fps medio / peor 1 % | VRAM de toda la tarjeta |
|---|---|---|
| entrada | 100,4 / 86,7 (100,0 / 85,4) | 6,9 GB |
| patio central | 82,5 / 74,7 (78,7 / 68,9) | 6,9 GB |
| barracón oeste | 83,1 / 74,5 (82,1 / 74,8) | 7,0 GB |
| portón de entrada | 99,5 / 86,3 (95,0 / 83,6) | 6,9 GB |
| portón de salida | 102,0 / 90,5 | 6,9 GB |
| hangar | 79,2 / 72,4 (76,2 / 69,4) | 7,0 GB |
| plaza de armas | 103,3 / 89,2 | 6,9 GB |
| enfermería | 84,3 / 57,6 (85,1 / 55,7) | 7,0 GB |
| camino con el camión | 92,0 / 81,0 | 7,0 GB |
| **patio con guardias andando** (7 de 17) | **82,7 / 74,1** (76,2 / 65,2) | 7,0 GB |
| patio con 3 dormidos con ragdoll | 83,2 / 73,8 | 7,0 GB |

Las cajas nuevas no cuestan: el patio con guardias sube de 76 a 83 fps respecto al 01-12, y lo achaco a medir con el
editor a la vista y sin NVIDIA Overlay ocupando memoria (entonces la tarjeta iba a 8,5 GB; ahora, a 7,0), no a las cajas.

**Capturas:** `C:\LostHorizon\capturas-pcnuevo\actos_b4_caja_antes_*` y `actos_b4_caja_nueva_*` (de día, de noche y con
linterna). `tools/unreal/foto.py` hace fotos sueltas de cualquier sitio del nivel.

## Bloque 5, hecho (04-12-2026): la build empaquetada

**Dónde está:** `C:\LostHorizon\builds\Windows\PruebaLumen.exe` (1,8 GB). Doble clic y arranca: no necesita el editor.
Es de desarrollo, así que lleva el menú de pruebas del F1. Guarda sus partidas aparte de las del editor
(`builds\Windows\PruebaLumen\Saved\SaveGames`).

**Cómo se hace:** con el editor cerrado,

    powershell -ExecutionPolicy Bypass -File tools\unreal\empaquetar.ps1

Tarda unos dos minutos cuando solo ha cambiado el código (la primera vez, bastante más). Qué se cuece lo dice
`Config\DefaultGame.ini` del proyecto: el nivel Tarsis y las carpetas que el C++ carga por su ruta en tiempo de juego
(sonidos, materiales, armas, personas, animaciones y las formas básicas del motor).

**Lo que hubo que arreglar para que cociera y se viera bien:**

- Dos mezclas de animación (`BS_mover_peris` y `BS_mover_ramos`) tenían la muestra de correr un pelo fuera del eje, y
  la cocción falla con un solo error de carga. `tools/unreal/mezclas_limite.py` sube el máximo del eje un 2 % en las
  seis mezclas, y `animaciones.py` ya las crea así.
- La herramienta de Epic se cae si su salida va por una tubería de PowerShell sin consola: `empaquetar.ps1` la lanza
  con `cmd` y la salida a un archivo.
- **Se dibujaba a 1707 x 960** en la pantalla de 2560 x 1440 (Windows está al 150 %) y se veía estirada. En
  `Config\DefaultEngine.ini` del proyecto: `[/Script/Engine.UserInterfaceSettings] bAllowHighDPIInGameMode=True`. Ahora
  trabaja en los píxeles de verdad. (Los archivos de `Config` no están en el repositorio: este cambio vive en el
  proyecto, con copia en `DefaultEngine.ini.bak_20261204_dpi`.)
- En la build no hay nombres de editor (las etiquetas de los actores): lo que el juego busque en el nivel tiene que
  ir por etiqueta de actor (`trasto`, `colgante`, `polillas`...) o por nombre de malla, no por el nombre que se ve en
  el editor.

**Medida sin editor** (`PruebaLumen.exe -TarsisMedir -TarsisCalidad=N -fullscreen`; se coloca sola en cinco sitios, mide
8 s en cada uno, escribe `Saved\Medidas\medida_<fecha>.txt` y se cierra). Pantalla completa a 2560 x 1440, RTX 5070:

| Sitio | Épico: fps medio / peor 1 % | VRAM | Media: fps medio / peor 1 % | VRAM |
|---|---|---|---|---|
| entrada | 113,1 / 100,4 | 5,8 GB | 198,5 / 159,0 | 3,6 GB |
| patio central | 90,7 / 84,5 | 6,0 GB | 205,2 / 165,3 | 3,7 GB |
| barracón oeste | 93,7 / 86,5 | 6,0 GB | 201,9 / 158,7 | 3,7 GB |
| hangar | 89,0 / 83,2 | 6,0 GB | 197,9 / 155,8 | 3,7 GB |
| patio central con guardias andando | 89,1 / 82,3 | 6,0 GB | 201,4 / 163,6 | 3,7 GB |

La columna de Épico es de la build de las 20:07, la última, ya con el bote, los juncos y todo lo de la tanda de
físicas; la de Media, de la de las 16:03. La VRAM es la de toda la tarjeta. Sin el editor abierto son 1,5 GB menos
que midiendo dentro de él, y entre un 5 y un 10 % más de fotogramas. En Épico a 1440p el peor 1 % no baja de 82 fps
en ningún sitio.

Lo que **no** se ha probado en la build: jugar la misión entera con las manos. La medida carga el nivel, recorre cinco
sitios y pone a los guardias a andar, y el registro confirma que encuentra los 50 trastos, las 8 lámparas, las 36
polillas y las 104 matas de juncos; el recorrido automático de la misión se pasa en el editor, no en la build.
