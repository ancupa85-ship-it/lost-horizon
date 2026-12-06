# Revisión visual en bucle

Idea de Andres (06-12-2026): «subagentes para revisar la calidad visual en loop». La vio para Three.js; aquí va para
Unreal. Un guion saca capturas del juego desde **cámaras fijas**, un revisor que no ha visto nada del proyecto las juzga
con una **lista fija**, propone ajustes, se aplican y se vuelve a capturar, hasta que la lista pasa o hasta **cuatro
vueltas**. Lo que antes era «lo miro yo y me parece bien» pasa a tener un segundo par de ojos que no sabe lo que yo
esperaba ver, y el antes y el después quedan guardados.

- El guion: `tools/unreal/revision_visual.py` (la lista, las escenas, las capturas, las medidas y las cuentas del bucle).
- Las capturas y los papeles de cada vuelta: `C:\LostHorizon\capturas-pcnuevo`, con el prefijo de la escena (`clamor_`).

## Cómo va una vuelta

| Paso | Orden | Qué deja |
|---|---|---|
| 1. Capturar | `py tools/unreal/revision_visual.py captura <N>` | `clamor_vN_<plano>_<momento>.png` y `clamor_vN_manifiesto.json` |
| 2. Medir | (lo hace `captura` al acabar; suelto: `medir <N>`) | brillo, negro, quemado y rojo de cada toma, y las guías |
| 3. Encargo | `py tools/unreal/revision_visual.py encargo <N>` | `clamor_vN_encargo.md`: todo lo que necesita el revisor |
| 4. Revisar | un subagente nuevo lee el encargo y las capturas | `clamor_vN_veredicto.json` |
| 5. Veredicto | `py tools/unreal/revision_visual.py veredicto <N>` | pasa o no pasa, y `clamor_v(N+1)_ajustes.json` |
| 6. Otra vuelta | `captura <N+1>` (lee esos ajustes) | … |
| Al acabar | `hoja 1 <N>` y `fijar <N>` | `clamor_antes_despues_<toma>.png`, mosaicos, y los valores en `mision1.json` |

`estado` dice en qué va cada vuelta. `lista` imprime la lista. Todas las órdenes admiten `--escena <nombre>`.

**La captura.** El guion abre un PIE, deja a los guardias quietos y al jugador invisible para ellos, esconde la interfaz
y el cuerpo del jugador (la cámara es la suya, en primera persona, sin brazos), lo pone en cada plano y dispara el
suceso. Al acercarse a cada momento frena el tiempo de juego (a 0,05) y, para capturar, casi lo para (0,003): así todas
las tomas de un momento son del mismo instante aunque se saquen desde cinco sitios, y Lumen y la niebla tienen tiempo de
asentarse tras cada salto. Espera a que cada fichero esté escrito antes de moverse. Apunta en el manifiesto el segundo
exacto del suceso, las luces encendidas y reventadas, las candelas de la luz roja y la niebla de cada toma.

**Las cámaras son fijas.** Cada plano tiene su sitio y su punto de mira escritos en el guion. La primera vuelta comprueba
que en el sitio se puede estar y que desde él se ve lo previsto (trazas contra el nivel); si no, busca el sitio válido
más cercano y lo apunta. Las vueltas siguientes usan **los mismos sitios que la primera**: el antes y el después se
comparan píxel con píxel. (`--recolocar` los vuelve a buscar.)

**El revisor.** Un subagente nuevo en cada vuelta, sin memoria de las anteriores y sin saber qué se cambió: juzga lo que
ve. Se le da solo el encargo, que lleva la intención de la escena, la tabla de capturas con lo que tendría que verse en
cada una, la lista, las guías numéricas, los parámetros que puede mover con sus límites y el formato del veredicto. Se
lanza así (texto literal para la herramienta de agentes; cambia la ruta):

> Lee `C:\LostHorizon\capturas-pcnuevo\clamor_vN_encargo.md` y cúmplelo al pie de la letra. Abre todas las capturas
> que cita antes de juzgar. Escribe el veredicto en el fichero que dice el encargo y nada más: no toques ningún otro
> fichero. Contesta con cinco líneas como mucho.

**Las cuentas del bucle** las hace el guion, no el revisor:

- La vuelta **pasa** cuando todos los criterios que obligan están en `true`. Un `null` («no se puede juzgar con estas
  capturas») no es un aprobado: hay que arreglar el encuadre.
- De los ajustes que propone se aplican como mucho **4 por vuelta**, cada uno dentro de su mínimo y su máximo y sin
  moverse más que su paso por vuelta (por ejemplo, las candelas no cambian más de 4 veces de golpe).
- Si un parámetro **va y vuelve** (una vuelta lo sube y la siguiente lo baja), se queda a medio camino.
- Los ajustes se **acumulan**: cada vuelta sale con todos los aceptados hasta entonces sobre los valores de serie.
- Lo que el revisor manda a `otros` (hace falta código, arte u otro encuadre) no lo arregla un número: se arregla a
  mano entre vuelta y vuelta, y la vuelta siguiente lo vuelve a juzgar.
- A las cuatro vueltas se para, pase o no, y se dice lo que queda sin pasar.

Los ajustes de una vuelta se ponen en el director del PIE y mueren con él: **no se guarda el nivel**. Solo `fijar`
escribe los valores aceptados en `assets/unreal/mision1.json` (`ajustes.director`), y al nivel llegan con
`py tools/unreal/remoto/ciclo.py --mision`.

## La lista (fija)

Vale para cualquier escena de noche. Las tres primeras son la regla de imagen del proyecto: noche oscura con contraste
y luz con dirección, sin relleno.

| | Criterio | Qué se pide |
|---|---|---|
| N1 | Noche oscura con contraste | La noche es oscura de verdad: lo que no alumbra una luz queda en penumbra o en negro, y aun así hay algún punto que da el claro. No vale una imagen gris y plana, ni una negra entera en la que no se lee nada. |
| N2 | Luz con dirección, sin relleno | De cada luz se sabe de dónde viene: sombras con sentido, las cosas más claras del lado de la luz. No hay una claridad pareja y sin origen que aclare por igual todas las sombras. |
| M1 | Materiales y albedos creíbles | Hormigón, chapa, tierra, madera y tela se distinguen y tienen el tono que tendrían bajo esa luz (ni blanco tiza ni negro carbón, ni colores de plástico). Sin texturas estiradas, repetición evidente ni superficies lisas de un solo color. |
| F1 | Niebla | La niebla da profundidad (lo lejano pierde contraste poco a poco) y deja ver los haces de las luces. No es un velo uniforme que aplana la imagen, ni tiene escalones, bandas, cuadros o ruido que baila. |
| L1 | Lectura de la escena | En dos segundos se entiende dónde estás, qué es lo importante de la imagen y por dónde se podría ir: siluetas reconocibles y un centro de atención claro. |
| T1 | Nada que delate una prueba técnica | Nada saca del juego: mallas flotando o atravesadas, cajas sin material, luces sin origen a la vista, conos o esferas de luz con el borde duro, texto de depuración, cosas a medio cargar, costuras, sombras que faltan donde tendría que haberlas. |
| C1 | Los guardias no enseñan la cara | Ningún guardia se ve con la cara descubierta y reconocible: van embozados, de espaldas, en sombra o a contraluz. |

El revisor tiene prohibido proponer luz ambiente, luces de relleno o más exposición «para que se vea más».

### Guías numéricas

Se miden sobre cada captura (brillo de 0 a 255). Orientan al revisor, no deciden: si una dice que no, tiene que darle la
razón o explicar por qué la imagen está bien pese al número.

| | Sobre qué tomas | Qué mide |
|---|---|---|
| G1 | calma, después | noche con contraste: mediana ≤ 45, el 1 % más claro ≥ 100, quemado ≤ 2 % |
| G2 | calma, después | negros sin velo: el 5 % más oscuro ≤ 14 |
| G3 | voz | la luz sube: media ≥ 1,2 veces la de calma en el mismo plano, quemado ≤ 6 % |
| G4 | oscuro (patio, camino, lejos) | la columna se ve y no lo tapa todo: rojo entre el 1 % y el 45 % de la imagen, quemado ≤ 2 % |
| G5 | golpe, rebote | el latido: media ≤ 0,6 veces la de calma en el golpe y ≥ 1,05 veces en el rebote |

Los umbrales están puestos a ojo antes de la primera pasada; si la primera vuelta enseña que alguno no distingue lo
bueno de lo malo se corrige una vez, se apunta aquí y ya no se toca.

## Primera escena: «clamor» (el latido y el Clamor)

Lo que pidió Andres tras jugar la misión entera: «visualmente me falta algo impactante, algo que haga que esto merezca
la pena. Un evento único que te ponga la piel de gallina». El suceso está en `unreal/Source/Tarsis/TarsisClamor.cpp`.

### Planos

| Plano | Desde dónde | Sitio previsto (cm) | Mira a |
|---|---|---|---|
| patio | el patio, a la salida del archivo, a unos 42 m del hangar: donde suele pillarte | (2600, 3300) | encima del hangar (4900, 6830, 900) |
| camino | junto al camino de los portones, a unos 25 m de la fachada, con una farola delante | (2700, 5300) | la fachada (4900, 6500, 420) |
| lejos | la brecha del muro norte, por dentro, a unos 88 m: toda la base por delante | (2100, -1500) | la columna, alta (4900, 6830, 1600) |
| guardia | a 4,5 m de la espalda de un centinela posado junto al camino, a unos 17 m del hangar | centinela en (4250, 5250) | encima del hangar (4900, 6830, 700) |
| puerta | delante del portón del hangar, mirando dentro, hacia la trampilla | (4750, 5750) | la trampilla (4560, 6900, 120) |

El centinela posado es tropa sin papel propio en la misión (Carmona; si no está, Vega, Peris o Moya). Se le deja de
guardia, vuelto 35° respecto al hangar; cuando empieza el Clamor se vuelve él solo, como todos.

### Momentos y tomas (22 por vuelta)

| Momento | Segundo del suceso | Qué tendría que verse | Planos |
|---|---|---|---|
| calma | antes de nada | la noche de la base: la imagen de referencia | patio, camino, lejos, guardia, puerta |
| golpe | latido, 0,29 s | todas las luces han caído a la vez (hasta un 15 %) | patio, camino |
| rebote | latido, 0,43 s | vuelven algo pasadas (un 40 % más) | patio |
| voz | Clamor, 9,0 s | las farolas brillan con la voz, sube la niebla, asoma la columna, los guardias miran al hangar | patio, camino, guardia |
| rotura | Clamor, 12,3 s | las farolas revientan en cadena desde el hangar; las de lejos aún arden | patio, camino |
| oscuro | Clamor, 16,5 s | a oscuras; la columna roja en la niebla, los focos cruzados encima, los guardias clavados. La imagen del juego | patio, camino, lejos, guardia, puerta, y patio con la interfaz |
| vuelta | Clamor, 25,3 s | la luz vuelve a trompicones; la niebla se va | patio |
| después | acabado | la noche como antes, menos las farolas del hangar | patio, camino |

### Lo que se le pide además de la lista

| | Criterio | Qué se pide |
|---|---|---|
| E1 | La voz: las farolas suben | En «voz» las farolas y sus haces se ven claramente más fuertes que en «calma», sin quemar a blanco la imagen entera. |
| E2 | La rotura: la oscuridad avanza | En «rotura» se entiende la cadena: del lado del hangar ya está oscuro y lo demás arde pasado de vueltas. |
| E3 | La columna roja | En «oscuro» del hangar sube una columna de luz roja que se lee como luz en la niebla: con cuerpo, de bordes suaves, más intensa abajo, y visible desde «lejos» por encima de los edificios. No parece un láser, un cilindro sólido, un cono de discoteca ni una mancha plana, y no quema a blanco o a rosa. |
| E4 | La luz roja sale de la nave | En «oscuro» la luz roja sale por el portón (y las ventanas) y tiñe el suelo y lo cercano, con sombras. Se entiende que viene de dentro y de abajo, no de un punto que flota. |
| E5 | Los focos de las torres | En «oscuro» se ven haces de las torres vueltos hacia el hangar, cruzados encima (al menos dos en alguna toma). |
| E6 | A oscuras, pero se lee | En «oscuro» las farolas están apagadas y aun así se leen las siluetas contra el rojo; el centinela del plano «guardia» es una silueta quieta vuelta hacia el hangar. |
| E7 | El latido se nota | En «golpe» la imagen cae claramente respecto a «calma» (todas las luces a la vez) y en «rebote» vuelve algo pasada. Se nota, y no parece un fallo de la imagen. |
| E8 | Piel de gallina | La toma «oscuro» desde «patio» o desde «camino» es una imagen que alguien guardaría: un centro claro, escala (la columna empequeñece la base) e inquietud. Si es correcta pero sosa, no pasa. |
| I1 (no obliga) | Con la interfaz puesta | En la toma con interfaz, la radio abierta y los subtítulos no tapan la columna ni llenan la pantalla de texto. |

### Lo que el revisor puede mover

Propiedades del director (`ATarsisDirector`, categoría «Tarsis|Clamor»), con el mínimo, el máximo y lo más que se mueven
en una vuelta. El encargo solo ofrece las que tiene el binario que está corriendo.

| Parámetro | De serie | Mínimo | Máximo | Paso por vuelta | Qué hace |
|---|---|---|---|---|---|
| `clamor_pillar_cd` | 900000 | 20000 | 4000000 | ×4 | candelas de la columna roja |
| `clamor_pillar_scatter` | 8 | 0,5 | 24 | ×3 | cuánto se ve la columna en la niebla (no cambia lo que alumbra) |
| `clamor_pillar_cone` | 3,2 | 1 | 8 | ×2 | ancho de la columna (medio ángulo del foco, grados) |
| `clamor_pillar_depth` | 6000 | 2000 | 20000 | ×2 | de cuánto por debajo del suelo nace (cm) |
| `clamor_glow_cd` | 2600 | 200 | 40000 | ×4 | candelas de la luz roja de dentro de la nave |
| `clamor_glow_radius` | 3600 | 1200 | 9000 | ×2 | hasta dónde llega la luz roja de la nave (cm) |
| `clamor_glow_height` | 70 | 5 | 250 | ±80 | a qué altura sobre la trampilla está la luz roja (cm) |
| `clamor_glow_scatter` | 3 | 0 | 12 | ×3 | cuánto se ve la luz roja de la nave en la niebla |
| `clamor_fog_density` | 1,8 | 1 | 5 | ×2 | por cuánto se multiplica la niebla mientras dura |
| `clamor_fog_scale` | 2,4 | 1 | 6 | ×2 | extinción de la niebla con luz mientras dura |
| `clamor_fog_distance` | 16000 | 6000 | 30000 | ×2 | hasta dónde llega la niebla con luz (cm) |
| `clamor_surge` | 2,4 | 1,2 | 5 | ×2 | cuánto suben las farolas con la voz (veces) |
| `clamor_over` | 4 | 1,5 | 8 | ×2 | cuánto se pasan justo antes de reventar (veces) |
| `clamor_color` | (1, 0,07, 0,03) | 0 | 1 | ±0,25 | color de su luz |
| `clamor_loc` | (4900, 6830, 620) | (4000, 6300, 300) | (5800, 7360, 2500) | ±(300, 300, 600) | a dónde miran guardias y focos; la columna sale de su x, y |
| `latido_dip` | 0,85 | 0,3 | 0,97 | ±0,25 | cuánto caen las luces en cada golpe del latido |
| `latido_over` | 0,4 | 0 | 1 | ±0,3 | cuánto se pasan al volver |

## Reglas

- **No arranca si hay un PIE en marcha** (puede estar jugando Andres): se niega `guion.py` y se niega el propio guion.
- Las partidas guardadas se copian antes y se reponen después (`guion.py`).
- No guarda el nivel. Lo único que escribe fuera de la carpeta de capturas es `mision1.json`, y solo con `fijar`.
- Mientras Andres juega no se captura: la tarjeta gráfica es suya.

## Lo que no ve

- **Son fotos.** No juzga el movimiento: el temblor de las farolas, la cadena de reventones, el parpadeo al volver la
  luz, la cámara que tiembla. Eso hay que mirarlo jugando (F1, «EL CLAMOR»).
- **El tiempo casi parado asienta la imagen** más de lo que la ve el jugador a velocidad normal: Lumen y la niebla tienen
  cientos de fotogramas para converger en cada toma. Lo que en la captura se ve limpio puede tener algo de ruido jugando.
- **No oye.** La voz, los golpes y el aullido no pasan por aquí.
- **El cuerpo del jugador no sale** (ni brazos ni arma): se juzga la escena, no la mano.

## Añadir otra escena

En `ESCENAS` del guion: `prefijo`, `titulo`, `intencion`, `momentos` (qué tendría que verse en cada uno), `planos`
(sitio, mira y qué tiene que verse desde ahí), `programa` (fases; `None` si no se dispara nada y solo se fotografía),
`criterios` propios y `parametros` que se pueden mover. Si dispara un suceso nuevo, se añade a `SUCESOS` cómo arrancarlo,
su reloj y cómo saber que sigue. La lista general y las guías G1 y G2 valen tal cual.

## Primer uso: el Clamor (06-12-2026)

Pendiente de pasar: al escribir esto Andres estaba probando el juego y la tarjeta gráfica era suya. Aquí irán las
vueltas, lo que falló en cada una, lo que se cambió y las hojas de antes y después.
