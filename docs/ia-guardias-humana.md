# Tanda «IA de guardias más humana» (09-12-2026)

Lo que pidió Andrés el 5-12, después de jugar la misión entera: que los guardias **duden, se avisen por radio, se
cubran entre ellos y se retiren**, cada uno con su carácter; y que la detección y el combate dejen de mezclarse. Hasta
aquí tenían las voces y las reacciones de «Persona real» 4 (el respingo, el alto del centinela, el parte por radio, el
registro). Esto va encima.

Código: `unreal/Source/Tarsis/TarsisCaracter.cpp` (y los enganches en `TarsisGuard.cpp`, `TarsisDirector.cpp`,
`TarsisHumano.cpp`, `TarsisArmas.cpp`). Regla: `ATarsisDirector::bCharRule` (`char_rule`). Con ella apagada, lo de antes.

## El carácter de cada soldado

Tres números de 0 a 1 por guardia, en `assets/unreal/mision1.json` (`ajustes > guardias`). Los escribe
`tools/unreal/datos_caracter.py`.

| Guardia | Valor (`courage`) | Celo (`diligence`) | Veteranía (`experience`) | Cómo es |
|---|---|---|---|---|
| Ibarra | 0,90 | 0,90 | 0,95 | El sargento: lo comprueba todo, da parte de todo y no retrocede. |
| Moya | 0,80 | 0,60 | 0,80 | El cabo: veterano y tranquilo. |
| Vega | 0,65 | 0,70 | 0,60 | De pueblo, no se altera; cumple. |
| Sanz | 0,50 | 0,95 | 0,50 | El del reglamento: todo por radio, pero a lo oscuro no entra solo. |
| Peris | 0,40 | 0,50 | 0,40 | Joven y nervioso: pregunta antes de ir. |
| Carmona | 0,35 | 0,35 | 0,45 | Si hay algo, que lo vea otro. |
| Lobato | 0,10 | 0,10 | 0,60 | Ni ve ni quiere ver; el primero en irse. |
| Ramos | 0,30 | 0,80 | 0,05 | El recluta: cumple, pero pregunta (esa noche no es de la guardia). |

Lo que sale de esos números:

| Qué | De dónde sale |
|---|---|
| Cuánto se queda mirando antes de decidir (`StareFor`) | De 1,5 s (celo 0) a 3,2 s (celo 1); el veterano, un 15 % menos y el recluta un 15 % más. Escamado (te vio y te perdió, la base en guardia, acaba de conformarse una vez), casi la mitad. |
| Si se encoge de hombros (`ShrugBelow`) | Si ya no ve nada y la sospecha no pasó de 0,80 (celo 0) a 0,42 (celo 1). Nunca dos veces seguidas en un minuto. |
| Si pregunta antes al compañero (`AsksFirst`) | Valor por debajo de 0,45 o veteranía por debajo de 0,2. |
| Si avisa a la central de que va a mirar (`ReportsChecks`) | Celo de 0,6 o más. |
| Si entra solo a lo oscuro (`EntersDarkAlone`) | Valor de 0,6 o más. |
| El miedo (`FearOf`) | Ver «El miedo» más abajo. |

## 1. La duda

Ver algo raro ya no es echar a andar hacia allí. Al pasar a sospecha (`Suspicious`) el guardia:

1. **Se para y mira**, con la mano de visera (gesto `otear`), lo que le toque por su carácter.
2. **Decide**:
   - si ha sido poca cosa y ya no ve nada, **se encoge de hombros** (gesto `hombros`, «Bah. Sombras.») y sigue. La
     segunda vez en un minuto ya no se conforma;
   - el cobarde y el nervioso **se lo preguntan al compañero** libre más cercano («Vega, ¿tú ves algo por ahí?»: de
     cerca lo señala, de lejos por radio). El otro se para, mira y contesta a los 2,8 s (`AskSeconds`). Si te ve donde
     le dicen, lo confirma y **van los dos**; si no, «yo no veo nada» y el que preguntó se queda tranquilo (salvo que lo
     tuviera muy claro: sospecha de 0,75 o más);
   - los demás **van a comprobarlo**: hasta el sitio, aunque por el camino se les pase la sospecha, y allí miran a un
     lado y a otro antes de dejarlo.

Con un **ruido tuyo** (una piedra, tus pasos) van todos tras pararse un segundo y medio, menos el más perezoso
(celo por debajo de 0,3: Lobato), que la primera vez ni se mueve («habrá sido el viento») y la segunda sí. Una orden
(la radio, un tiro, un cuerpo) no se piensa.

## 2. La radio

- El que cumple **lo dice antes de ir**: «Central, Ibarra. Compruebo un movimiento. Dos minutos.» La central le da el
  recibido y **espera su «sin novedad»** (`CheckInSeconds`, 45 s más lo que tarde en llegar).
- Si vuelve, lo da («Central, nada. Sigo la ronda.» / «Enterado, Ibarra.»).
- **Si no lo da** porque lo has tumbado: la central pregunta por él («Ibarra, aquí Central. ¿Novedades?»). Si estás
  junto a él, su radio la tienes tú y puedes contestar (lo de la tanda 28). Si no contesta en `CheckInAnswer` (7 s),
  **manda al más cercano** a donde dijo que iba y la base queda en guardia.
- Dos avisos de dos guardias distintos en menos de `PairOrderWindow` (150 s): la central manda **rondas en pareja**.
- **Sin radio** (emisora muda o antena cortada) no hay nada de eso: en una alerta, el que iba a dar el parte lo
  intenta, no le da señal y **sale corriendo a buscar al compañero libre más cercano**. Si llega, van los dos a donde te
  vieron. **Si lo paras por el camino, nadie se entera.** El valiente que te tiene encañonado él solo no se va.

## 3. Los compañeros

- El compañero **contesta** al que pregunta (arriba).
- **A lo oscuro no se entra solo** si no se tiene valor para ello. Oscuro es: donde falta una farola (lo de la tanda
  28), un interior sin luz, o un sitio marcado a mano (`ExtraDarkSpots`). El que no entra se planta en el borde con la
  linterna («Ahí dentro no entro yo solo») y llama al libre más cercano, que entra él; le alumbra el sitio hasta que
  el otro acaba de mirar, y si al otro le sale alguien, va con él. Ibarra, Moya y Vega entran solos
  (también con un ruido donde falta la farola, que antes esperaban todos).
- **Tras un susto, de dos en dos** un rato (`PairMemorySeconds`, 240 s): el que te vio y te perdió se junta con el
  libre que tenga más a mano; el de menos galones va detrás del otro, a un paso y a un lado. Si el de delante va a
  mirar algo, el otro le cubre («Entra tú. Yo te cubro.»); si al de delante le sale alguien, va con él. La ronda del
  que sigue queda sin cubrir: es un hueco para ti.

## 4. El miedo y la retirada

`FearOf` va de 0 a 1 y se recalcula dos veces por segundo:

| Suma | Cuánto |
|---|---|
| Poco valor | hasta 0,50 |
| Moral baja (por debajo de 60) | hasta 0,35 |
| Golpes de esta noche (derribado, desarmado) | 0,12 cada uno, hasta tres |
| Desarmado | hasta 0,25 (el valiente, casi nada) |
| La alerta ya va a tiros o a golpes | 0,10 |
| Solo (nadie de los suyos a 15 m) | +0,15; con uno al lado −0,12, con dos −0,24 |

Con 0,70 o más (`FearRetreat`), en alerta, y solo cuando la cosa va en serio (ha habido tiros o golpes, lo has
desarmado o tiene la moral baja), **no carga contra ti**:

- **retrocede hacia el compañero más cercano** («¡Yo me voy! ¡Que venga otro!»). Al llegar, si el otro no sabía nada,
  se lo dice y vuelven los dos. No vuelve a retirarse en 40 s. Si no hay por dónde llegar (una valla), lo deja y hace
  frente;
- **sin nadie a quien ir, se esconde** donde no se le vea desde donde estabas. Aguanta 25 s y sale a mirar;
- **si lo acorralas allí** (a menos de 4,5 m y sin nada por medio, aunque le llegues por la espalda), **se rinde** (los que se rinden: Lobato, Carmona, Peris) o
  sale a por ti, que es lo que le queda.

## 5. Se les nota, sin carteles

| Lo que hace | Lo que ves |
|---|---|
| Duda | Parado, la mano de visera, el cuerpo echado adelante. |
| Se conforma | La mano sale hacia fuera y cae; ladea la cabeza. |
| Pregunta | Señala el sitio con el brazo (o la mano a la radio, si el otro está lejos); el otro vuelve la cabeza. |
| Avisa a la central | La mano a la radio. |
| No entra | Plantado en el borde, linterna encendida hacia lo oscuro. |
| Escamado (tras un susto, en pareja) | El fusil a la cadera en vez de bajo, y cada pocos segundos vuelve la cabeza atrás. |
| Se retira | Corre de espaldas a ti hacia los suyos; no dispara. |

El paso sospecha → búsqueda → combate → calma sigue siendo el de siempre; lo nuevo es que entre uno y otro hay una
decisión que se ve.

## Frases

16 frases nuevas (`bah`, `mirar`, `compruebo`, `sinnovedad`, `sigo`, `pregunta`, `confirmo`, `niego`, `nosolo`,
`retirada`, `avisar`, `aviso`, `juntos`, `escondido`, `cubro`, `vuelvo`), con la de todos y la propia de cada guardia
que la tiene (47 propias), y cinco de la central (`aguardo`, `enterado`, `novedades`, `nocontesta`, `parejas`). Con
tildes, para el doblaje, están en `tools/sonido/generar_voces.py` (`FRASES`, `PROPIAS`, `FRASES_CENTRAL`); el texto de
pantalla lo escribe en `mision1.json` `generar_voces.py --textos`. En «pregunta», `{0}` es el nombre del compañero: se
lee en pantalla y la voz dice «oye» (u «oiga»).

Las voces se hacen con `tools/sonido/doblaje.py todo --seguir --al-juego` (solo genera las que faltan). Salen de la voz
de Andrés: **se quedan en el PC**, ni a git ni a Drive.

Hechas el 09-12-2026: 117 voces (16 frases de siete guardias y cinco de la central). Como no se pueden escuchar todas,
`tools/sonido/repasar_voces.py` las transcribe con Whisper y las compara con el texto: 107 dicen justo lo escrito y las
otras diez se diferencian en un nombre propio o una palabra («Ibarra» lo oye «y barra», «cubridme» «cubrime»). A 20
que repetían el final («Voy contigo. Voy contigo.») se les cortó la cola, y seis que salieron mal dichas se repitieron
con otra semilla. Para oírlas: `C:\LostHorizon\audio-libre\doblaje_caracter.html` (`doblaje.py hoja --caracter`).

## Escenas del F1

En ESCENAS DE UN CLIC, las siete que empiezan por «GUARDIAS»:

| Escena | Qué enseña |
|---|---|
| LA DUDA: Lobato mira y se encoge de hombros | El perezoso. Repítela enseguida y la segunda vez va. |
| LA DUDA: Ibarra avisa a la central y va a comprobarlo | El parte de ida y el «sin novedad». Túmbalo antes de que vuelva y la central pregunta por él. |
| LA DUDA: Peris se lo pregunta a Vega | El compañero mira y contesta. Ponte donde miran y lo confirma. |
| NO ENTRA SOLO: Sanz ante una farola rota | Se planta en el borde con la linterna y llama a Moya, que entra por el otro lado. |
| SIN RADIO: el alto, y uno corre a dar el aviso | Vega te da el alto, no le da señal y corre a por Carmona (a veinte metros). Si lo paras, nadie se entera. |
| EL MIEDO: Lobato, solo y golpeado, se retira | Retrocede hacia Vega y vuelve con él. |
| DE DOS EN DOS: Moya y Carmona tras un susto | La pareja, el fusil a la cadera y las miradas atrás. |

En cada escena los guardias que no salen en ella se quedan quietos medio minuto donde estén, para que nadie se cruce
mientras miras. Tú apareces a siete metros, a la espalda del guardia y al descubierto: si te quedas ahí, al darse la
vuelta te ve (es lo suyo). Las siete se han pasado una a una en el editor (`registros/escenas_ia.json` apunta lo que
hace y dice cada guardia segundo a segundo).

## Prueba

`py tools/unreal/remoto/repaso.py caracter` (familia `caracter`, función `prueba_caracter` en
`tools/unreal/pruebas.py`). Las demás pruebas corren con la regla apagada.

## De dónde salen las ideas

Solo ideas; no se ha copiado código de nadie.

- **Metal Gear Solid V: Ground Zeroes / The Phantom Pain**: el guardia que dice a la central que va a comprobar algo,
  y la central que manda a alguien si no vuelve a dar parte; con las comunicaciones rotas, el aviso no sale del sitio.
- **Splinter Cell: Blacklist** (Martin Walsh, «Modeling Perception and Awareness in Tom Clancy's Splinter Cell
  Blacklist», *Game AI Pro 2*, cap. 28, gameaipro.com): no hacer caso al primer ruido pequeño y sí al segundo; el
  compañero al que se pregunta; los sitios donde hacen falta dos para entrar.
- **F.E.A.R.** (Jeff Orkin, «Three States and a Plan: The A.I. of F.E.A.R.», GDC 2006): diálogos de dos frases entre
  soldados en vez de gritos sueltos, que es lo que hace que parezcan coordinados.
- **The Last of Us** (Mark Botta, «Infected AI in The Last of Us» y Travis McIntosh, «Human Enemy AI in The Last of
  Us», *Game AI Pro 2*, caps. 33 y 34): los enemigos que se llaman por el nombre y se reparten papeles.
- **Thief** (Tom Leonard, «Building an AI Sensory System: Examining the Design of Thief: The Dark Project»,
  gamedeveloper.com): subir de nivel de alerta despacio y bajar más despacio aún; el paso intermedio que se ve.
- **Halo 2** (Damian Isla, «Handling Complexity in the Halo 2 AI», GDC 2005, gamedeveloper.com): el impulso de huir
  cuando cae el de al lado, y los «estilos» que cambian lo que hace cada tipo de soldado con el mismo árbol.
- **Hitman (2016)**: lo que sabe uno no lo saben todos hasta que se lo dice.

Proyectos de código abierto mirados (licencia comprobada): `mtrebi/AI_FPS` (MIT), `cem-akkaya/LightAwareness` (MIT) y
`crashkonijn/GOAP` (Apache-2.0). Se descartaron, por no tener licencia o no estar clara: Dagoat000/SquadAI,
tomlooman/StealthGameUdemy, CanReader/Tactix, CanReader/StealthDemo, Ttobeok/ProjectTF, eren-pekdemir/TacticalSquadAI,
josephkirk/EmotionEngine, SRombauts/UE4StealthGame, zurra/LXR y mithilkatkoria/SHADOWGRID; y MoraleBreak (de pago).
