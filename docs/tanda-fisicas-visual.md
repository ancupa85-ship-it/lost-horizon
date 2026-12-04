# Tanda de físicas y experiencia visual (04-12-2026)

Encargo de Andres: «documéntate antes de actuar para inspirarte con otros juegos en cuanto a físicas y experiencia
visual, copia lo que puedas». La documentación previa está en dos informes con sus fuentes, que son la base de esta
tanda y de las siguientes:

- [`docs/investigacion-fisicas.md`](investigacion-fisicas.md): 18 técnicas de Half-Life 2, Splinter Cell: Chaos Theory,
  The Last of Us, Hitman, Metal Gear, Uncharted 4 y Jedi: Fallen Order, con cómo se hacen en UE 5.8 y qué código abierto
  hay (y con qué licencia).
- [`docs/investigacion-visual.md`](investigacion-visual.md): 20 técnicas de noche, lluvia y atmósfera (ToyShop,
  Remember Me, MGSV, RDR2, The Last of Us Part II, Alien: Isolation).

Aquí va lo que se ha hecho con ello: qué se ha copiado, de dónde, cómo ha quedado en el juego y cómo se prueba.

## Qué se ha copiado y de dónde

| Qué hay ahora en el juego | De dónde sale la idea | Qué se ha copiado exactamente |
|---|---|---|
| **Trastos que suenan.** Latas, cacharros, cubos, aceiteras, termos, bidones y botas son objetos físicos. Si los pisas o les das, se mueven y suenan, y el guardia de cerca va a mirar. Agachado no suenan. | Half-Life 2 (SDK público de Valve: [`physics.cpp`](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/server/physics.cpp), [`vphysics_sound.h`](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/shared/vphysics_sound.h)) | Las **reglas y las cifras**, no el código (su licencia no deja reutilizarlo): por debajo de una velocidad de choque no suena; el volumen crece con el cuadrado de la velocidad; el mismo objeto no repite antes de una pausa; y el ruido «para la IA» es una lista aparte del sonido (aquí, `HearNoise` con un radio que sale del volumen). |
| **La piedra contra un cubo llama más que la piedra sola**, y una bala tira la lata en la que da. | Half-Life 2 (las latas del primer nivel); The Last of Us Part II (botellas y ladrillos como distracción) | La idea de que el decorado suelto es un instrumento del sigilo: lo tiras a propósito o te delata por descuido. |
| **El ruido de alrededor tapa el tuyo.** Junto al camión en marcha o al generador encendido, tus pasos y lo que tires se oyen a menos distancia; el medidor de ruido lo enseña. | Splinter Cell: Chaos Theory (medidor de ruido ambiente: solo te oyen si haces más ruido que el entorno) | La regla. Aquí es un factor por cercanía a lo que ruge (0,4 junto al camión en marcha, 0,6 junto al generador), no una medida de decibelios. El camión deja de ser solo un peligro: mientras pasa, se puede correr a su lado. |
| **Lámparas colgantes que se balancean.** Las siete luces de techo de los cuartos cuelgan de su cable; una puerta que se abre al lado, un disparo o el tiro del incendio las mueven, y las sombras del cuarto se mueven con ellas. La pantalla de chapa da sombra hacia arriba: la luz cae en un charco y el techo queda a oscuras. | Splinter Cell: Chaos Theory (luces como parte del sigilo); guía de Epic de [componentes de física](https://dev.epicgames.com/documentation/en-us/unreal-engine/physics-components-in-unreal-engine?application_version=5.8) (objetos colgantes con restricción) | El efecto, no el método. Epic lo hace con una restricción física y una malla simulada; aquí es un **péndulo calculado** (una suma por fotograma): no puede descolgarse ni ponerse a vibrar, no gasta nada cuando está quieta y la luz solo rehace sus sombras mientras se mueve. |
| **El farol de la obra se mece con el viento.** Es lo primero que se ve al empezar: cuelga del andamio de la brecha, lo mueven las rachas y, como ahora dibuja sombra, la del andamio se mece en el muro. | Las lámparas de arriba, con la etiqueta `viento` | Rachas cada 5 a 13 s que lo apartan hasta unos 12 grados; se amortigua solo. |
| **Polillas en las farolas.** Cuatro por farola encendida (y en el farol de la obra), de noche y sin lluvia, dando vueltas cerradas y nerviosas a la luz. | Propuesta del informe visual (insectos en farolas; el tutorial de Epic de partículas en suspensión) | No son partículas ni brillan solas: son esferitas claras de 2 cm que enciende la propia farola, movidas con dos giros sumados y un temblor. Solo cerca de la cámara. |
| **Juncos que se mecen y se apartan.** Las cien matas de la marisma se mecen con el viento (una ola que cruza la marisma) y, cuando pasas entre ellas, se vencen hacia fuera y rozan. | Uncharted 4 ([The Technical Art of Uncharted 4](https://www.advances.realtimerendering.com/other/2016/naughty_dog/NaughtyDog_TechArt_Final.pdf)): vegetación que se aparta del personaje | La idea. Naughty Dog dobla los vértices en el material según dónde está el personaje; aquí, sin tocar el material, se inclina la mata entera desde el pie, que es lo que hace un manojo de tallos secos. Solo se mueven las que están cerca de la cámara. |
| **El bote en el que llegas.** Varado a tu derecha nada más empezar, con sus remos dentro y juncos alrededor. El final «EL MAR por el bote» y el aviso «VOLVER AL BOTE» hablaban de un bote que no existía en el nivel. | Coherencia de la misión (no es copia) | Modelado con Blender por guion (`tools/blender/bote.py`): casco de tablas con su grueso, regala, cuadernas, bancadas, remos y un cabo adujado. 3.500 triángulos. |
| **Puertas que giran.** La de la jefatura (dos hojas), la blindada del archivo (despacio: pesa) y la del botiquín giran sobre su bisagra y se quedan abiertas; antes el bloque desaparecía. | Half-Life 2 ([`props.cpp`](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/server/props.cpp)); plugin abierto [Interactive Door Framework](https://github.com/LoreArk/UE-InteractiveDoorFramework) (MIT), leído para comparar | Solo el giro. La bisagra física (empujón suave o portazo) se descartó hoy, como ya avisaba el informe: las puertas simuladas pillan cápsulas y cuerpos y tocan la navegación de los guardias. Es un giro animado, sin colisión una vez abierta (lo mismo que hacía el bloque al desaparecer). |
| **Incendio rehecho.** Llamas que miran a la cámara y respiran, humo que llena el techo del archivo y sale en columna por el tejado, iluminado por el resplandor, y chispas que suben y se apagan. Antes eran esferas brillantes. | ToyShop (ATI, 2006) y The Last of Us Part II (partículas que reciben luz de la escena, [Kovalovs 2020](https://history.siggraph.org/wp-content/uploads/2022/08/2020-Talks-Kovalovs_Volumetric-Effects-of-The-Last-of-Us-Part-Two.pdf)) | El humo usa el modo de iluminación «Volumetric NonDirectional» del motor: solo se ve donde le da luz, así que de noche es una columna encendida por debajo. Las formas (lengua de fuego, bocanada) son ruido procedural en un nodo Custom, sin texturas. |
| **Cámara de cine.** Exposición local (sujeta los charcos de luz sin aclarar las sombras), grano repartido por tonos (más en sombras), aberración cromática solo en los bordes, viñeta y destellos de lente con umbral alto. | Alien: Isolation (grano y lente de los 70), MGSV ([estudio de Courrèges](https://www.adriancourreges.com/blog/2017/12/15/mgs-v-graphics-study/)), doc de Epic de [exposición](https://dev.epicgames.com/documentation/en-us/unreal-engine/auto-exposure-in-unreal-engine?application_version=5.8) | Los parámetros: Highlight Contrast 0,78 y Shadow Contrast 1; grano 0,14 con 1 / 0,8 / 0,33 en sombras, medios y altas; aberración 0,42 a partir del 58 % del radio; destellos con umbral 14. |
| **Bancos de niebla baja en la marisma.** Diez, por fuera del muro: se ven desde donde empieza la misión y al salir por el portillo o por el bote. | Local Fog Volumes del motor ([doc de 5.8](https://dev.epicgames.com/documentation/en-us/unreal-engine/local-fog-volumes-in-unreal-engine?application_version=5.8)); el mismo diseño tienen Godot y Bevy | El componente del motor tal cual, colocado por `tools/unreal/visual_niebla.py`. Solo fuera de la base: dentro estorbarían para leer a los guardias. La niebla volumétrica del nivel está apagada, así que les da la luna y el cielo, no las farolas. |
| **El camión ya no se queda parado para siempre.** Si tiene a un guardia delante, el guardia se aparta al arcén; si es un cuerpo (o alguien que no puede moverse), a los 22 s el conductor lo rodea. | Hallado por el recorrido automático de la misión (dos guardias de charla en el camino) | No es copia: es un fallo de la misión arreglado. Va aquí porque es física del mundo. |

## Código abierto comparado antes de escribir

Regla del proyecto: antes de un sistema nuevo se comparan dos o tres proyectos abiertos y solo se copia código MIT, BSD
o Apache (nada de GPL: el destino es Steam). El detalle está en la sección 4 de `investigacion-fisicas.md`. Resumen de
lo que se miró para esta tanda:

| Sistema | Proyectos mirados | Licencia | Qué se tomó |
|---|---|---|---|
| Objetos que suenan y avisan a la IA | [Source SDK 2013](https://github.com/ValveSoftware/source-sdk-2013) (Valve); [Sonant](https://github.com/gregorik/Sonant); StealthGameUdemy de Tom Looman | Valve: «Source 1 SDK License», **no reutilizable**; Sonant: MIT; Looman: sin licencia, no se copia | De Valve, reglas y cifras. De Sonant, la idea de deducir el material por el nombre (aquí, por el nombre de la malla). Código propio. |
| Lámparas colgantes | Plugin CableComponent del motor; [ProceduralRopePlugin](https://github.com/ifaneds/ProceduralRopePlugin) (cuerda calculada, no simulada) | Motor / MIT | La idea de ProceduralRopePlugin de calcular en vez de simular. Nada de código: péndulo propio de veinte líneas. No hay ningún repositorio abierto de lámparas colgantes. |
| Puertas | [Interactive Door Framework](https://github.com/LoreArk/UE-InteractiveDoorFramework); DungeonEscape (puerta cinemática); Source SDK | MIT / BSD-3 / propia de Valve | Nada de código: giro cinemático como el de DungeonEscape. Del primero queda leído cómo distingue empujón suave y fuerte, para cuando toque la bisagra física. |

## Cómo está hecho (para tocarlo)

- `unreal/Source/Tarsis/TarsisMundoFisico.cpp`: puertas, trastos, lámparas y la máscara de ruido. Parte de
  `ATarsisDirector`, como todo.
- `tools/unreal/fisicas_mundo.py`: prepara el nivel. Marca con la etiqueta `trasto` (y pone movibles) los objetos
  pequeños del atrezo y añade seis donde de verdad se pasa (tres en el pasillo del barracón, tres al pie del muro por
  dentro, pasada la brecha). Marca con `colgante` las siete luces de techo y el farol de la obra (este, con `viento`
  y con sombra), y con `polillas` las farolas. Se puede volver a pasar.
- `tools/blender/bote.py` y `tools/unreal/bote.py`: modelan el bote, lo importan y lo colocan (antes que
  `fisicas_mundo.py`, que marca también las matas de juncos nuevas).
- `tools/sonido/generar_fisicas.py`: el gemido de la blindada al girar (`blindada_giro`) y el roce de los juncos
  (`junco_roce_1..3`), sintetizados con numpy como los demás. Se importan con `tools/unreal/sonidos.py`.
- `tools/unreal/visual_fuego.py`: los materiales `M_Llama`, `M_HumoFuego` y `M_Chispa`.
- `tools/unreal/visual_cine.py`: los ajustes de cámara en el volumen de posproceso «Exposicion».
- El fuego en sí (dónde prende, cómo crece) está en `TarsisFinales.cpp`.

Lo que se puede afinar sin compilar (propiedades del director, categoría «Tarsis|Fisicas»):

| Propiedad | Valor | Qué es |
|---|---|---|
| `TrastoKickMinSpeed` | 215 cm/s | A qué velocidad tiene que ir quien pisa el objeto para que suene. Agachado se va a 200 como mucho: no suena. |
| `TrastoMinSpeed`, `TrastoFullSpeed` | 150 y 650 cm/s | Choques de verdad (cae, rueda contra la pared): por debajo de la primera no suena; a la segunda, a todo volumen. |
| `TrastoMetalRadius`, `TrastoWoodRadius` | 13 y 8,5 m | A qué distancia lo oye un guardia a todo volumen (se reduce con la raíz del volumen). |
| `TrastoBlameSeconds` | 4 s | Cuánto tiempo los golpes de algo que has movido tú cuentan como ruido tuyo. |
| `LampDamping`, `LampGust`, `LampGustEvery` | 0,32, 0,7, 9 s | Amortiguación del balanceo; fuerza y cadencia de las rachas (solo lámparas con la etiqueta `viento`). |
| `bLampShadeShadow`, `LampShadeGap`, `LampShadeRadius` | sí, 10,5 cm, 24 cm | La pantalla da sombra hacia arriba; cuánto queda la bombilla por debajo de su boca y el radio de la boca. |
| `MaskTruck`, `MaskTruckRadius` | 0,4 a menos de 15 m | Cuánto tapa el camión en marcha. |
| `MaskGenerator`, `MaskGeneratorRadius` | 0,6 a menos de 9 m | Cuánto tapa el generador con corriente. |
| `TruckPatience` | 22 s | Lo que espera el camión antes de rodear a quien tiene delante. |
| `MothsPerLamp`, `MothRange` | 4, 32 m | Polillas por farola y a qué distancia de la cámara dejan de dibujarse. |
| `ReedSway`, `ReedBend`, `ReedTouch`, `ReedRange` | 2,4°, 24°, 1,5 m, 42 m | Cuánto mece el viento una mata, cuánto se aparta a tu paso, desde qué distancia y a cuánto de la cámara se quedan quietas. |
| `bTrastosRule`, `bSwingLampsRule`, `bDoorSwingRule`, `bMaskRule`, `bMothsRule`, `bReedsRule` | sí | Apagan cada cosa por separado. |

## Decisiones

- **Quién ha hecho el ruido.** Un objeto que mueve un guardia al pasar suena, pero no alarma a los demás: es un ruido
  de los suyos. Solo cuenta como tuyo lo que has pisado, apedreado o tiroteado tú en los últimos cuatro segundos.
- **Agachado no suena.** Es la misma regla que los pasos: agachado no te oyen. Así el jugador no tiene que aprender
  una excepción.
- **El empuje del motor, apagado.** El de serie de `CharacterMovement` da el mismo impulso andando agachado que
  corriendo (una lata salía a 8 m/s). Ahora el objeto sale a la velocidad del que lo pisa, según lo que pese: una lata
  va por delante de ti, un bidón apenas se aparta.
- **Dormidos hasta que algo los toca.** No gastan, y no tiemblan si el atrezo se montó un poco hundido en el suelo.
- **Las pruebas de antes los apagan.** `_limpieza` deja los trastos en su sitio, quietos y sin colisión (como el
  atrezo que eran) fuera de `prueba_fisicas`. El juego de verdad, con todo encendido, lo recorre
  `tools/unreal/recorrido.py`.
- **Las lámparas de dentro no tienen viento.** Solo se mueven si algo las mueve. Una lámpara quieta no obliga a
  rehacer sombras.
- **La bombilla, a más de 10 cm de la pantalla.** Con la bombilla a 5 cm, la pantalla quedaba por dentro del plano
  cercano con el que el motor dibuja la sombra de una luz puntual y la luz se escapaba hacia el techo en un manchón.
  A 10,5 cm y con la boca de 24 cm de radio, la pantalla deja en el techo su sombra redonda y la luz cae en un charco.
- **Llamas translúcidas, no aditivas.** Sumadas a una pared ya encendida por el fuego no se distinguían, y la que
  tenías pegada a la cara echaba un velo naranja por toda la pantalla. Ahora tapan lo que tienen detrás y la que está
  a menos de un metro y medio de la cámara se aclara.
- **Los consejos esperan.** Al añadir consejos nuevos («LO HAN OÍDO», «EL RUIDO TE TAPA») se vio que un consejo podía
  pisar un cartel recién salido. Ahora espera a que acabe, como los apuntes del mapa mental.

## Cómo se prueba

- `prueba_fisicas` de `tools/unreal/pruebas.py` (30 comprobaciones): agachado mueves la lata pero no suena; de pie
  suena y el guardia de cerca va a mirar; lo que tira otro no es ruido tuyo; la piedra contra el cubo; con la regla
  apagada cada cosa vuelve a su sitio; la puerta de la jefatura gira y no estorba; la blindada gira despacio; siete
  lámparas, un golpe de aire las balancea y se paran solas; un guardia de recado en el camino se aparta al arcén y el
  camión sigue; con un cuerpo en el camino espera y lo rodea; junto al generador el medidor de ruido baja; polillas
  junto a una farola encendida; una mata de juncos se aparta cuando estás pegado a ella, roza al pasar y se levanta
  al alejarte; y hay un bote varado junto a donde empiezas que no estorba donde apareces. Se monta en el pasillo
  del barracón, con el jugador oculto (en la marisma lejana donde aparcan las pruebas no hay suelo de verdad).

      py tools/unreal/remoto/pruebas_run.py 600 fisicas

- El recorrido de la misión (`tools/unreal/recorrido.py`) juega las nueve rutas con todo encendido: es la prueba de
  que las físicas no rompen nada del camino.
- Baterías completas del día (`pruebas_run.py 3900 todas`, unos 43 minutos cada una): 1443 de 1449 a media tarde
  (seis fallos: cuatro de pruebas mal medidas y dos de la prueba nueva, todos cerrados), 1460 de 1461 a las 18:55
  (la lata que sonaba al apartarla agachado, corregido) y **1466 de 1467 a las 20:04, con la versión final**: el
  único fallo, un guardia que debía recoger un fusil del suelo en 30 segundos, pasa al repetir su familia sola (24
  de 24): es una prueba que depende de por dónde ande el guardia.
  Y la última, a las 21:05, sobre la versión que se queda (con el arreglo de los dos sonidos que faltaban): **1466
  de 1466**.
- A mano, lo primero: ver «Qué probar primero» en [`docs/recorrido-mision1.md`](recorrido-mision1.md).

## Rendimiento

Mismo método que esta mañana (`tools/unreal/medir.py`: Épico con los píxeles de 1440p, editor recién abierto). Entre
paréntesis, la medida de antes de la tanda (bloque 4 de «Que tus actos cuenten»):

| Sitio | fps medio / peor 1 % | VRAM de toda la tarjeta |
|---|---|---|
| **donde empieza la misión** (juncos, farol de la obra, polillas y bote a la vista) | **106,6 / 87,0** (sitio nuevo) | 7,8 GB |
| entrada | 103,3 / 84,8 (100,4 / 86,7) | 7,2 GB |
| patio central | 85,2 / 78,9 (82,5 / 74,7) | 7,2 GB |
| barracón oeste | 86,2 / 79,9 (83,1 / 74,5) | 7,3 GB |
| hangar | 80,8 / 75,4 (79,2 / 72,4) | 7,3 GB |
| enfermería | 87,2 / 79,9 (84,3 / 57,6) | 7,4 GB |
| camino con el camión | 96,0 / 85,9 (92,0 / 81,0) | 7,4 GB |
| **patio con guardias andando** (7 de 17) | **86,2 / 77,4** (82,7 / 74,1) | 7,4 GB |
| patio con 3 dormidos con ragdoll | 86,4 / 76,4 (83,2 / 73,8) | 7,4 GB |

Lo nuevo no cuesta fotogramas: los trastos duermen hasta que algo los toca, las lámparas solo rehacen sus sombras
mientras se mueven y las polillas solo existen cerca de la cámara. La memoria de vídeo sube unos 0,3 GB con el editor
abierto. La medida de la build sin editor está en el bloque 5 de `docs/tanda-que-tus-actos-cuenten.md`.

## Capturas

En `C:\LostHorizon\capturas-pcnuevo\` (no van al repositorio), con el prefijo `tanda_fis_`:

| Captura | Qué enseña |
|---|---|
| `fis_inicio` | Donde empieza la misión, con la cámara nueva: el farol de la obra y el muro. |
| `bote_dia`, `bote_de_cerca_luz`, `bote_inicio` | El bote varado junto a donde empiezas, de día, a la luz de la linterna y tal como asoma al empezar. |
| `juncos_dia` | Las matas de juncos de la marisma, de día. |
| `vis_farol_obra_cerca`, `vis_polillas_farola_cerca` | El farol de la obra con su pantalla y sus polillas; una farola del patio con las suyas. |
| `fis_brecha_trastos_luz` | El cubo y la lata de dentro del muro, pasada la brecha; por la brecha se ve la niebla de fuera. |
| `fis_pasillo_luz` | La lata del pasillo del barracón, a la luz de la linterna. |
| `fis_jefatura_dentro` | Las dos hojas de la puerta de la jefatura abiertas, vistas desde el despacho. |
| `fis_jefatura_lampara` | La lámpara del despacho balanceándose, con la sombra inclinada en las paredes. |
| `fis_archivo_puerta` | El archivo visto desde el despacho con la blindada abierta: la lámpara y su charco de luz. |
| `lamp_final`, `lamp_gap14_sala` | El despacho con la pantalla definitiva: sombra redonda en el techo. |
| `b3_incendio_archivo`, `b3_incendio_archivadores` | El archivo ardiendo, por dentro. |
| `b3_incendio_desde_el_patio`, `b3_incendio_de_lejos` | La columna de humo encendida por debajo, desde fuera. |
| `vis_niebla_inicio_izq`, `cine_foco_torre` | La marisma y una torre de noche: luna con halo, bruma baja. |

## Lo que queda apuntado para otra tanda

Del informe de físicas: el ragdoll con motores según la velocidad (ALS, MIT), el tranquilizante con retardo, cables
Verlet entre postes y la bisagra física de las puertas. Del informe visual: la lluvia que solo se
ve donde hay luz, las ondas en los charcos, la humedad según la porosidad y los gobos de los focos de torre. La niebla
volumétrica del nivel sigue apagada: encenderla haría que las farolas y los focos cortaran los bancos de niebla, pero
hay que medir lo que cuesta antes.
