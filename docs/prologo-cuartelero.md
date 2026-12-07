# Prólogo «El cuartelero»

Guion canónico del prólogo, aprobado por Andres (17-11-2026) y pasado por el coordinador el 06-12-2026. Este documento
es el guion; lo que hay montado en Unreal y lo que queda en borrador está al final, en «Estado».

## Guion

**Juegas como Julián Ramos**, cuartelero de Tarsis, desarmado. Noche del 7 al 8 de noviembre de 1983. Entre 25 y 35
minutos. Marco: en 2026 la periodista Laura Sorolla entrevista a Julián, ya viejo, en su casa de Sanlúcar.
Santo y seña de la noche: «Jonás» / «Tarsis».

1. **2026, entrada de Sorolla.** Julián: «Repartía todo. El correo, el café, las mentiras.»
2. **22:00, el correo.** En el barracón oeste reparte ocho cartas (enseña a moverse y la E). Cada soldado reacciona
   con su gesto propio (sin cara). Lobato pregunta por su carta y Julián miente. El cabo Vidal recibe un sobre sin
   remite; puzle opcional: leerlo a escondidas: «No firmes nada. El jueves te saco. J.» Si te ven leerlo, cuenta en
   contra.
3. **22:40, el mus en el cuerpo de guardia.** Julián va de pareja con Peris contra Moya y Carmona. Las señas del mus
   son el tutorial de los gestos al mentir. Moya paga a Carmona la guardia del puesto 4. Dato: `carmona_vende`.
4. **23:40, café en transmisiones.** Un télex: «PUESTO 4. 03:00». Lo queman y Moya se lo lleva. Si Julián espera,
   rescata un fragmento: «…QUE NO VUELVA NADIE». Dato: `teletipo_quemado`.
5. **01:00, el relevo.** Café a las cuatro torres con santo y seña; una torre le pone a prueba con una contraseña
   equivocada. Vega comenta que Moya hace el puesto 4.
6. **01:30, J. Vidal (sordo) en el portillo** pide tres destellos a las 3:00 para el barquero. Dar los destellos desde
   la torre SO o no darlos tiene el mismo desenlace.
7. **03:02, el apagón.** Moya quita el generador; 36 minutos de juego comprimidos en unos 5. Solo sonido: tres
   destellos, pasos, una voz que se corta, dos chapuzones. Moya mata a J. Vidal y tira su equipo y sus botas al agua.
   Moya puede buscarte con linterna.
8. **03:20, el bulto.** Moya e Ibarra llevan un bulto a la trampilla del hangar; LH-06, «el Sordo», los ve. Si Julián
   los sigue e Ibarra lo pilla: «Tú estabas en tu litera.»
9. **03:38, el recuento.** Si Julián falta, queda apuntado.
10. **Amanecer, el parte.** Alarcón dicta el parte de deserción. Julián puede quedarse el papel carbón con la firma de
    Ibarra y encuentra la medalla de J. Vidal en el barro.
11. **2026.** «Me tocó esperar veintidós días…»

## Lo que pasa a la misión 1

| En el prólogo | En la misión 1 |
|---|---|
| Leíste la carta de Vidal | Vidal confía antes en Ramos |
| Rescataste el fragmento del télex | Ramos te lo da y Roig reacciona |
| Ibarra te pilló siguiendo el bulto | Ibarra vigila a Ramos |
| Faltaste al recuento | Ramos está en la cocina (arrestado a cocina) |
| Te quedaste el papel carbón | Primer papel para falsificar |

## Piezas nuevas

Ramos jugable, minijuego de mus, escena del apagón, Sorolla en 2026, el radiotelegrafista.

## Estado (06-12-2026, tanda «La noche antes»)

Montado en Unreal **un recorte jugable**: diez de las once escenas, de la tarjeta de 2026 a la tarjeta de 2026. Todo
está en `unreal/Source/Tarsis/TarsisPrologo.cpp`; los textos, en `assets/unreal/mision1.json` (claves `pro_*`).

**Cómo se entra.** En el juego empaquetado, la primera vez que se arranca (mientras no exista la partida
`TarsisPrologo`) se empieza por el prólogo; al acabarlo o saltarlo se carga la misión 1 como siempre. Para volver a
verlo: F1 → ESCENAS → «PRÓLOGO». En el editor no arranca solo (las pruebas y las capturas abren la misión).
**Saltarlo:** en la primera tarjeta, la tecla de interrogar (T). Saltado no deja nada en la misión.

**Cómo se juega.** Eres de la casa: nadie te da el alto, no hay barra de luz ni alerta ni arma. Teclas: moverse,
agacharse, correr, la E, la linterna y la T (leer a escondidas). El reloj del objetivo marca la hora de aquella noche y
la rosa de rumbos, adónde toca ir.

| Escena | Estado | Lo que hay |
|---|---|---|
| 1. 2026, Sorolla | montada (borrador de imagen) | Tarjeta de texto a pantalla completa. **Sin voz**: la voz provisional de Sorolla y Julián queda para la tanda de sonido. |
| 2. 22:00, el correo | montada | Siete cartas en mano en el barracón oeste; cada uno contesta con su gesto y su frase. Lobato pregunta por la suya (retenida) y hay que mentirle. El sobre sin remite del cabo Vidal se puede leer con la T: si alguien te tiene delante a menos de 12 m, queda apuntado que te vieron. |
| 3. 22:40, el mus | **en corto** | Escena con diálogo, gestos y una sola decisión (la seña de Peris: envidar o pasar). Moya paga a Carmona el puesto 4 (`carmona_vende`). **Falta el minijuego completo.** |
| 4. 23:40, transmisiones | montada | El télex «PUESTO 4. 03:00», Moya lo quema (una luz que tiembla en el cenicero). Si te quedas diez segundos a solas, rescatas «...QUE NO VUELVA NADIE». El radiotelegrafista es un cuerpo sin nombre (borrador). |
| 5. 01:00, el relevo | montada | Café al pie de las cuatro torres: «Alto. ¿Santo?» → «Jonás»; el centinela devuelve «Tarsis». La tercera que sirvas devuelve «Tarifa»: si pasas, te lo afea. Vega, en la NE, comenta lo del puesto 4. |
| 6. 01:30, J. Vidal | montada | En el portillo; te lee los labios. Prometes los destellos o no. |
| 7. 03:02, el apagón | montada | Tres destellos con la linterna (o ninguno: pasa lo mismo). Se va la luz de toda la base y lo del portillo **solo se oye** (subtítulos y sonidos de serie; los chapuzones son provisionales). Moya vuelve con la linterna: si su haz te da fuera de tu litera, lo sabe. 36 minutos en dos y medio. |
| 8. 03:20, el bulto | **sin montar** | El seguimiento de Moya e Ibarra hasta la trampilla, LH-06 y el «tú estabas en tu litera» de Ibarra. |
| 9. 03:38, el recuento | montada | Si no estás en la litera cuando acaba el apagón, faltas. |
| 10. Amanecer, el parte | montada | Alarcón dicta el parte de deserción; el papel carbón (quedártelo o quemarlo); la medalla en el barro del portillo (o irte a la litera). Es de día. |
| 11. 2026 | montada | Tarjeta con el resumen de lo que hiciste. |

**Lo que pasa a la misión 1** (se guarda en `TarsisPrologo` y la misión lo lee al empezar, banderas `pro_*`):

| En el prólogo | En la misión 1 | Estado |
|---|---|---|
| Leíste la carta de Vidal sin que te vieran | El cabo Vidal del calabozo ya se fía: empieza por la segunda pregunta («Ramos me dijo que vendría alguien») | hecho; es mi lectura de «Vidal confía antes en Ramos» |
| Rescataste el télex | Al aliarse, Ramos te lo da (dato `teletipo_quemado`) y Roig llama para que se lo leas (`codec_telex`) | hecho |
| Te quedaste el papel carbón | Al aliarse, Ramos te lo da: llevas encima un modelo de la firma de Ibarra para falsificar | hecho |
| Viste a Moya comprar el puesto 4 | Al aliarse, Ramos te lo cuenta (dato `carmona_vende`) | hecho |
| Faltaste al recuento | Ramos está arrestado a cocina: su ronda es la cocina | hecho |
| Ibarra te pilló siguiendo el bulto | Ibarra vigila a Ramos | **pendiente** (va con la escena 8) |

Los dos datos nuevos cuentan en el total del cuaderno: quien salte el prólogo no puede llegar al cien por cien.

**Borrador / pendiente:** el minijuego del mus; la escena 8; las voces (Sorolla, Julián y todas las frases del prólogo
van solo con subtítulo); el agua de los chapuzones; un cuerpo propio para el radiotelegrafista, el cabo Vidal y
J. Vidal (ahora llevan el de otros soldados); que los soldados estén sentados o en la litera en vez de de pie.

**Pruebas:** `prueba_prologo` (el prólogo entero por el camino derecho) y `prueba_prologo_mision` (los traspasos) en
`tools/unreal/pruebas.py`; la ruta `prologo` de `tools/unreal/recorrido.py` lo juega por el camino torcido.
