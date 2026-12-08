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

## Estado (07-12-2026, tanda «El prólogo completo»)

Montadas en Unreal **las once escenas**, de la tarjeta de 2026 a la tarjeta de 2026. La escena está en
`unreal/Source/Tarsis/TarsisPrologo.cpp` y el mus en `TarsisMus.cpp`; los textos, en `assets/unreal/mision1.json`
(claves `pro_*`; `tools/unreal/textos_pro.py --poner` los saca de las fuentes).

**Cómo se entra.** En el juego empaquetado, la primera vez que se arranca (mientras no exista la partida
`TarsisPrologo`) se empieza por el prólogo; al acabarlo o saltarlo se carga la misión 1 como siempre. Para volver a
verlo: F1 → ESCENAS → «PRÓLOGO». En el editor no arranca solo (las pruebas y las capturas abren la misión).
**Saltarlo:** en la primera tarjeta, la tecla de interrogar (T). Saltado no deja nada en la misión.

**Cómo se juega.** Eres de la casa: nadie te da el alto, no hay barra de luz ni alerta ni arma. Teclas: moverse,
agacharse, correr, la E, la linterna y la T (leer a escondidas). El reloj del objetivo marca la hora de aquella noche y
la rosa de rumbos, adónde toca ir.

| Escena | Estado | Lo que hay |
|---|---|---|
| 1. 2026, Sorolla | montada (borrador de imagen) | Tarjeta de texto a pantalla completa. Sorolla se lee; la frase de Julián se oye, con su voz de viejo. |
| 2. 22:00, el correo | montada | Siete cartas en mano en el barracón oeste; cada uno contesta con su gesto y su frase. Lobato pregunta por la suya (retenida) y hay que mentirle. El sobre sin remite del cabo Vidal se puede leer con la T: si alguien te tiene delante a menos de 12 m, queda apuntado que te vieron. |
| 3. 22:40, el mus | montada | **El minijuego entero**, ver «El mus» más abajo: tres manos con Peris de pareja contra Moya y Carmona, con sus señas. Al acabar, Moya paga a Carmona el puesto 4 (`carmona_vende`). |
| 4. 23:40, transmisiones | montada | El télex «PUESTO 4. 03:00», Moya lo quema (una luz que tiembla en el cenicero). Si te quedas diez segundos a solas, rescatas «...QUE NO VUELVA NADIE». El radiotelegrafista lleva los cascos puestos. |
| 5. 01:00, el relevo | montada | Café al pie de las cuatro torres: «Alto. ¿Santo?» → «Jonás»; el centinela devuelve «Tarsis». La tercera que sirvas devuelve «Tarifa»: si pasas, te lo afea. Vega, en la NE, comenta lo del puesto 4. |
| 6. 01:30, J. Vidal | montada | En el portillo; te lee los labios. Prometes los destellos o no. |
| 7. 03:02, el apagón | montada | Tres destellos con la linterna (o ninguno: pasa lo mismo). Se va la luz de toda la base y lo del portillo **solo se oye** (subtítulos y sonidos de serie; los chapuzones son provisionales). Moya vuelve con la linterna: si su haz te da fuera de tu litera, lo sabe. Dieciocho minutos de reloj en dos y medio. |
| 8. 03:20, el bulto | montada | Ver «El bulto» más abajo: el seguimiento de Moya e Ibarra hasta la trampilla del hangar, LH-06 mirando y el «tú estabas en tu litera» de Ibarra. |
| 9. 03:38, el recuento | montada | Si no estás en la litera cuando Ibarra llega a contar, faltas. Si te pilló con el bulto y estás, te lo recuerda: «En su litera, Ramos. Toda la noche.» |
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
| Ibarra te pilló siguiendo el bulto | Ibarra vigila a Ramos: su ronda se desvía para pasar junto a la de Ramos y se para allí cinco segundos | hecho; es mi lectura de «vigila» |

Los dos datos nuevos cuentan en el total del cuaderno: quien salte el prólogo no puede llegar al cien por cien.

### El mus (escena 3)

Mus de ocho reyes a tres manos, tú con Peris contra Moya y Carmona. No hay descartes: se reparte y se juegan los
cuatro lances (grande, chica, pares, juego o punto). En cada lance te toca hablar: **paso, envido u órdago**, y si
envidan ellos, **quiero, no quiero o dos más**. Las cartas de los demás no se ven hasta el recuento.

Lo que enseña es a **leer a la gente**. Los soldados no tienen cara: lo que se ve es hacia dónde vuelven la cabeza.
Por eso Peris, tu pareja, está enfrente (Moya a tu derecha y Carmona a tu izquierda).

**La mesa.** Al empezar la escena se pone en el cuerpo de guardia una mesa con cuatro taburetes, el mazo y cuatro
cartas boca abajo delante de cada uno (`MusSeat`, en `TarsisMus.cpp`; busca un sitio libre a escuadra con el cuarto y,
si no cabe en ningún lado, se juega de pie en corro como antes). Los cuatro estáis sentados: los tres soldados con el
fusil a la espalda y las manos sobre la mesa, y tú en tu taburete, en primera persona, con la cámara a la altura de un
hombre sentado y sin poder levantarte hasta que a las once y media se recoge la mesa. No hay animación de sentarse:
la postura se hace sobre la de reposo (`ATarsisGuard::Sit`: baja la cadera y dobla las piernas), y las señas y los
giros de cabeza siguen funcionando encima. Las mesas de madera que ya hay en el cuarto no se usan: son parte de la
malla de la base y tienen los taburetes de dos en dos, y al mus la pareja se sienta enfrente.
Antes de cada mano Peris te hace su seña (las del mus de siempre: morderse el labio, dos reyes; guiñar un ojo,
treinta y una; asomar la lengua, dos ases; el rótulo dice cuál hace) y **es verdad si te mira a ti mientras la
hace**. Las tres primeras manos están escritas para enseñarlo:

1. Peris lleva dos reyes y te lo dice mirándote: su grande es vuestra.
2. Peris no lleva nada y hace la seña de los reyes **mirando a la puerta**, para que la vea Moya. Si no picas,
   `mus_bien`; si envidas fiado de la seña, la nota de después te lo explica: el que miente mira a otro lado.
3. Peris lleva treinta y una, y Moya envida a grande **de farol, sin mirar la mesa**: si se lo quieres, le has visto
   el farol (`mus_farol`). Es la lección que luego vale en los interrogatorios de la misión 1.

Por el camino derecho quedáis 11 a 8 (`mus_gana`). Después se puede pedir «otra mano» (hasta dos más, repartidas al
azar) o dejarlo. Ganar o perder cambia quién paga los dos duros y una línea de la tarjeta final; `carmona_vende` se
consigue igual, porque el trato del puesto 4 se hace al recoger las cartas. El motor juega manos al azar con las
reglas de verdad (comparar grande y chica, pares, juego y punto, envite, deje y órdago) y una IA de umbrales con un
poco de farol; las manos escritas son para que la lección salga siempre. Para verlo suelto: F1 → ESCENAS →
«PRÓLOGO, 22:40». No se ha copiado código de nadie: se miraron tres proyectos libres (licencia MIT) para ver cómo
resuelven la comparación de manos, el orden de los lances y el recuento; están citados en la cabecera de
`TarsisMus.cpp`.

### El bulto (escena 8)

Empiezas en tu litera, a oscuras. Moya (delante, sin linterna: lleva las dos manos ocupadas) e Ibarra (detrás, con la
suya) cruzan el patio del portillo a la trampilla del hangar con un bulto del largo de un hombre. Puedes **taparte
con la manta** (E en la litera: pasa al recuento) o **ir detrás**.

- Ibarra se vuelve a mirar cada once segundos: los pasos se paran («[LOS PASOS SE PARAN]») y barre con la linterna
  hacia atrás. Si su haz te da, si te echas encima (a menos de tres metros) o si enciendes **tu** linterna a su vista,
  te ha visto: «Ramos. Tú estabas en tu litera.» (`ibarra_te_vio`).
- Si llegas a ver el bulto de cerca queda apuntado (`vio_bulto`). En la puerta del hangar hay alguien de pie, con
  una manta por los hombros y las orejas vendadas, mirando: LH-06 (`vio_sordo`). Si estás lo bastante cerca de la trampilla oyes a
  los dos: «Mi sargento. Ese nos está mirando.» / «El seis. Sordo como una tapia: no ha oído nada.» / «Pero ve.»
- Después Ibarra va a tu barracón a pasar el recuento: si llega antes que tú, faltas (`falto_recuento`).

Para verlo suelto: F1 → ESCENAS → «PRÓLOGO, 03:20». Lo de LH-06 (la manta, la venda, que le llamen «el seis») es
lectura mía del guion; Andres lo dio por bueno el 8-12-2026, igual que el diálogo de la trampilla.

### Las voces

Todas las frases del prólogo menos las de Sorolla (66, de catorce personajes) están dobladas a partir de la voz de
Andres, con el mismo sistema que las de los guardias: `tools/sonido/voces_prologo.py` (la tabla con quién dice qué,
y `comprobar`, que mira que la tabla y las fuentes piden lo mismo). El juego pide cada una como
`voz_<quien>_pro_<clave>`; suena donde está el que habla (las tuyas y las de Julián, sin sitio) y si falta alguna
la frase se queda en subtítulo. **Los audios no están en el repositorio ni en Drive**: se generan en el PC y se
quedan en el proyecto de Unreal.

### Los cuerpos

El cabo Vidal (brazalete rojo de cuartel, en el hombro por fuera del capote), J. Vidal (un apósito claro en cada
oreja atado por debajo de la barbilla, y el petate) y el radiotelegrafista (cascos) llevan piezas propias encima del
cuerpo de soldado, todas sin cara. Son piezas hechas con formas básicas: un borrador que se distingue de noche y a
media distancia, no un modelo. De cerca y con la linterna se nota que son cilindros.

**LH-06 tiene su propio modelo** (`sordo`, hecho con la herramienta de vestuario: `tools/vestuario/vestir.py sordo`
y `tools/unreal/personas.py`): la cabeza vendada entera salvo los ojos, un pijama gris de enfermería y una manta de
lana a rayas por los hombros. Sin cara, como todos. Ya no es un soldado con un aro gris encima (ni el hombre metido
en un bidón que salió al probar una bata). `ProBody` usa el modelo de `/Game/Tarsis/Personas/<nombre>_<huella>` cuando
el nombre no es el de un guardia del nivel, así que otro cuerpo con modelo propio solo necesita su entrada en
`vestir.py`.

**Julián en tercera persona.** Mientras dura el prólogo el cuerpo que se ve con la cámara fuera es el de Julián Ramos
(la malla del guardia Ramos, que está escondido porque eres tú, con su IK Retargeter), no el de Cuttlas; al acabar el
prólogo vuelve el de Cuttlas (`HeroWearTick`, en `TarsisGaspHero.cpp`).

**En el prólogo nadie te da el alto, tampoco por la linterna.** Los guardias no veían a Julián, pero su linterna sí
contaba: al alumbrar a alguien de cara lo deslumbraba, y al rehacerse iba a por él con el fusil (y salía el aviso de
«te buscan donde te vieron»). Mientras no te ven (el prólogo y el «invisible» del F1) ya no cuentan ni el
deslumbrar, ni el «le has alumbrado», ni tu sombra (`TorchTick`, `NoticeShadow`). La linterna de la escena del bulto
va aparte: esa la mira el propio prólogo.

Las fotos se sacan con `tools/unreal/fotos_prologo.py`.

**Borrador / pendiente:** el agua de los chapuzones; modelos de verdad para el cabo Vidal, J. Vidal y el
radiotelegrafista; que los soldados del barracón estén sentados o en la litera en vez de de pie.

**Pruebas:** en `tools/unreal/pruebas.py`, `prueba_prologo` (el prólogo entero por el camino derecho, con el mus y el
bulto), `prueba_mus` (las reglas y una partida sin guion), `prueba_bulto` (las tres maneras de que salga mal) y
`prueba_prologo_mision` (los traspasos); la ruta `prologo` de `tools/unreal/recorrido.py` lo juega por el camino
torcido.

## Tanda «Pulir» (08-12-2026)

**Sentarse y levantarse.** En el mus nadie aparece ya sentado. Al quitarse el rótulo de las 22:40 Peris, Moya y
Carmona están de pie junto a su taburete, se sientan (cada uno a su ritmo y Carmona por el otro lado) y lo arriman a
la mesa; tú te sientas un momento después (la cámara baja). Al acabar la partida se levantan, apartan el taburete y
quedan de pie mientras la imagen se va a negro. Las animaciones son las de banco del GASP, que ya venían con el
proyecto (`Interactions/Bench`, licencia de Epic para proyectos de Unreal: nada que bajar ni que pagar):
`ATarsisGuard::Sit` pone la de llegar por detrás y sentarse desde el segundo 2,6, después el bucle de sentado, y para
levantarse la misma hacia atrás. Encima va una postura de torso (inclinado hacia la mesa, manos sobre el tablero),
porque el banco original tiene respaldo y en un taburete quedaban recostados. Si faltaran las animaciones, queda la
postura de antes. Las fotos: `fotos_prologo.py` con `--set _fotos_prologo_solo=["sentarse"]`.

**Fundidos.** Entre escenas la imagen se va a negro (algo más de medio segundo; un segundo entero hacia el amanecer y hacia 2026),
se cambia de sitio a oscuras y vuelve al quitarse el rótulo de la hora. Mientras funde no se anda ni corre el reloj
de la escena, y la E no hace nada. Del portillo (escena 5) a J. Vidal (escena 6) no hay fundido: es la misma guardia,
sin cambio de sitio. Al acabar el prólogo la pantalla se queda en negro mientras carga la misión, y la misión entra
fundiendo. El juego apunta en `ProCuts` cada cambio de sitio (tuyo o de un soldado que se esté viendo) hecho con la
imagen a la vista: la batería y la ruta `prologo` comprueban que no haya ninguno.

**LH-06 con zapatillas.** Las botas del cuerpo, con tela de paño de cuadros (`texturas.zapatilla`, opción
`zapatillas` de `vestir.py`).

**Música.** El prólogo usa los temas de la noche, el apagón (a las 03:02) y el amanecer (el parte): ver
`docs/audio-libre.md`.

**Repaso de principio a fin.** La ruta `prologo` deja todo lo dicho y rotulado en `Saved/prologo_dicho.txt`. En la
misión 1, el único cambio de sitio sin fundido era bajar por la trampilla del hangar: ahora la imagen se va a negro,
bajas y vuelve (`HatchDipTick`). Los demás (captura, calabozo, camión, punto de control) ya iban en negro.
Leyendo lo dicho salió un texto roto: el rótulo de la linterna de petaca (02:58) enseñaba «{0}» en vez de la tecla;
la batería y la ruta miran ahora que no quede ningún hueco sin rellenar. Y la ruta `camion` fallaba una de cada
tantas veces: subía al camión con la base aún en guardia, que es cuando registran la caja. Ahora espera a la calma.
