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
  fuera, camino de la brecha). Marca con `colgante` las siete luces de techo. Se puede volver a pasar.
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
| `LampDamping`, `LampGust`, `LampGustEvery` | 0,32, 0,22, 9 s | Amortiguación del balanceo; fuerza y cadencia de las rachas (solo lámparas con la etiqueta `viento`). |
| `bLampShadeShadow`, `LampShadeGap` | sí, 5 cm | La pantalla da sombra hacia arriba; cuánto asoma la bombilla por debajo. |
| `MaskTruck`, `MaskTruckRadius` | 0,4 a menos de 15 m | Cuánto tapa el camión en marcha. |
| `MaskGenerator`, `MaskGeneratorRadius` | 0,6 a menos de 9 m | Cuánto tapa el generador con corriente. |
| `TruckPatience` | 22 s | Lo que espera el camión antes de rodear a quien tiene delante. |
| `bTrastosRule`, `bSwingLampsRule`, `bDoorSwingRule`, `bMaskRule` | sí | Apagan cada cosa por separado. |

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
