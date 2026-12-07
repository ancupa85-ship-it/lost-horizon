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
| Si no pasa a la cuarta | `fijar 4 --propuestos`, `ciclo.py --mision`, `cierre` y `hoja 1 5` | lo último propuesto, fijado sin revisar, y la foto de cierre con los valores del nivel |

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

**Ocho capturas, reducidas.** Una vuelta saca más de treinta tomas, pero el revisor abre como mucho ocho (`revisor`, en la
escena; `encargo <N> --tomas a,b,c` para elegir otras), en copias JPEG de 960 px de ancho (`clamor_vN_rev`): leer treinta
imágenes enteras en cada vuelta costaba más que todo lo demás junto. De las que no abre tiene las medidas y las guías.
En «clamor»: el plano «hilera» en calma, golpe, voz y rotura (el mismo sitio, para comparar) y «oscuro» desde plaza,
lejos, puerta y patio con interfaz. Lo que no cabe en esas ocho (la vuelta de la luz, el después) se mira a mano.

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
| G5 | golpe, rebote | el latido: el 1 % más claro ≤ 0,7 veces el de calma en el golpe y ≥ 1,08 veces en el rebote |

Los umbrales están puestos a ojo antes de la primera pasada; si la primera vuelta enseña que alguno no distingue lo
bueno de lo malo se corrige una vez, se apunta aquí y ya no se toca.

Corregida una vez, tras la primera pasada (06-12-2026): G5 medía la media de la imagen, y en una noche oscura la media
casi no se mueve aunque las farolas caigan al 15 % (10,7 → 10,2 en una toma en la que el charco de luz de la farola se
apagaba a la vista). Ahora mide el 1 % más claro, que es lo que alumbran las farolas.

## Primera escena: «clamor» (el latido y el Clamor)

Lo que pidió Andres tras jugar la misión entera: «visualmente me falta algo impactante, algo que haga que esto merezca
la pena. Un evento único que te ponga la piel de gallina». El suceso está en `unreal/Source/Tarsis/TarsisClamor.cpp`.

### Planos

| Plano | Desde dónde | Sitio previsto (cm) | Mira a |
|---|---|---|---|
| patio | el eje del portón, a unos 13 m de la fachada del hangar, de frente | (4900, 4950) | encima del hangar (4900, 6830, 900) |
| camino | junto al camino de los portones, a unos 25 m de la fachada, con una farola delante | (2700, 5300) | la fachada (4900, 6500, 420) |
| lejos | la brecha del muro norte, por dentro, a unos 88 m: toda la base por delante | (2100, -1500) | la columna, alta (4900, 6830, 1600) |
| guardia | a 4,5 m de la espalda de un centinela posado junto al camino, a unos 17 m del hangar | centinela en (4500, 5250) | encima del hangar (4900, 6830, 700) |
| puerta | delante del portón del hangar, mirando dentro, hacia la trampilla | (4750, 5750) | la trampilla (4560, 6900, 120) |

El primer sitio del plano «patio» fue la salida del archivo, (2600, 3300): la traza decía que la columna se vería, pero
una fila de contenedores tapa el hangar entero y la toma era casi negra. El segundo, el centro del patio, (4300, 3950):
se veían el portón y la columna por un hueco, pero dos contenedores a un palmo llenaban media imagen. Barrido el patio
entero con trazas, al norte de y = 4700 no hay sitio desde el que se vea el hangar sin nada delante; el plano quedó en el
eje del portón. Desde entonces cada sitio pasa además la prueba del **despeje**: quince rayos repartidos por el encuadre
(36° a cada lado, de 2° a 20° sobre el horizonte) y al menos doce tienen que llegar a 11 m sin topar con nada. El plano
«puerta» no la pasa a propósito (el marco del portón es el encuadre).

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
en una vuelta. Si el binario que ha hecho las capturas es anterior a una propiedad, el encargo la ofrece con su valor de
serie (el ajuste llega con el binario de la vuelta siguiente); si no tiene valor de serie apuntado, no la ofrece.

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
| `clamor_beam_scatter` | 1 | 0,02 | 2 | ×4 | cuánto se ven en la niebla los haces de los focos de las torres (veces lo suyo) |
| `clamor_beam_boost` | 1 | 0 | 2 | ±1 | cuánto de más brillan los focos de las torres con la voz (1 = lo previsto) |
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

Cuatro vueltas, como manda la regla, y **no pasa entera**: se queda en 11 de los 15 criterios que obligan. Lo que sí
sale del bucle es la imagen que se pedía (la toma «oscuro» desde «plaza» fue la mejor en las vueltas 2, 3 y 4, y pasa
«piel de gallina») y una lista corta y concreta de lo que falta.

| Vuelta | Pasan (de 15) | Fallan | Qué se cambió después |
|---|---|---|---|
| 1 | 5 | N1, N2, M1, F1, T1, E1, E2, E3, E4, E8 | El rojo se retiene hasta que revienta la última farola (`clamor_hold`); bombilla y halo de cada farola van con su luz; la luz roja de la nave da sombra en la niebla; rejilla de niebla más fina mientras dura; el perro huye; resplandor que queda en la trampilla; luz en la chapa del tejado; chapa «TALLER Y SUMINISTROS»; testeros de la nave cerrados; planos «hilera» y «plaza». Haces de las torres a 0,25 de dispersión, luz de la nave a 650 cd, columna a 450 000 cd |
| 2 | 10 | F1, T1, E3, E5, E7 | La columna deja de ser una banda: cuerpo en campana, núcleo que muere con la altura y tres hebras que se mecen; los focos de las torres entran en el latido y a oscuras aguantan a 0,8; las farolas vuelven de fuera hacia dentro; los focos sueltan la nave al acabar; el rótulo de pruebas no sale en la captura y la captura espera 30 fotogramas (las costuras de niebla eran suyas). Punto de mira a 12,2 m, luz de la nave a 300 cd, color (1, 0,035, 0,015) |
| 3 | 11 | T1, E3, E5, E7 | Los focos de las torres llegan hasta la nave mientras dura (su alcance se quedaba corto y los haces morían en el aire sin cruzarse); la columna asoma menos en la rotura. Columna a 300 000 cd y 4,5° de cono, latido a 0,95 de caída y 0,7 de rebote |
| 4 | 11 | F1, T1, E3, E7 (y E6 sin juzgar) | Fijado sin revisar lo último que propuso: columna a 220 000 cd, haces a 0,1, caída del latido a 0,97 |

Desde la vuelta 3 el revisor abre ocho capturas reducidas en vez de las treinta y tantas (ver «Ocho capturas»), y es
un modelo más barato que el de las dos primeras: sus veredictos son más cortos y varían más de una vuelta a otra (F1
pasó en la 3 y falló en la 4 con la misma niebla). E6 quedó sin juzgar en la 4 porque el plano «guardia» no está entre
las ocho; en la 3, con las mismas ocho, lo dio por bueno con los centinelas de «plaza».

**Lo que queda sin pasar** (para una segunda tanda, no para más vueltas de números):

- **Los haces de las torres con la voz y en la rotura** (F1, T1): al alargarlos para que se crucen sobre la nave pasaron
  a ser barras blancas de borde limpio. Fijado a 0,1 de dispersión sin ver el resultado con el revisor.
- **El charco del foco de la torre junto a una farola** (T1, en calma, no es del Clamor): una elipse blanca de borde
  duro bajo una farola de sodio; parece suya y no lo es. Pide penumbra más ancha en el foco de las torres.
- **El núcleo de la columna de cerca** (E3): desde «patio», a 13 m, vira a salmón y quema un 2 %. De lejos y desde
  «plaza» pasa.
- **El latido** (E7): en «hilera» ya cae a la mitad (225 → 116) y el rebote pasa (164 → 204); en «patio» la medida
  subió en vez de bajar (164 → 188) con todo lo demás más oscuro. Falta saber qué luz se escapa del golpe en ese plano.
- **El cielo con la voz** (F1): un gris casi parejo; pediría niebla con gradiente de altura.

Los valores fijados están en `assets/unreal/mision1.json` (`ajustes.director`). Las hojas de antes y después
(`clamor_antes_despues_<toma>.png`) comparan la vuelta 1 con la foto de cierre (`cierre`: las mismas tomas con los
valores del nivel, sin revisor).

## Segundo uso: los remates del Clamor (06-12-2026, tanda «La noche antes»)

Escena `clamor2`: las mismas tomas y los mismos sitios que `clamor`, con **dos vueltas como máximo** y las ocho
capturas reducidas de siempre. Se atacaban los cinco puntos que quedaron sin pasar. **Tampoco pasa entera**, y el
revisor de la segunda vuelta fue más duro que el de la primera con imágenes casi iguales (10 de 16 y luego 7 de 16).
Las guías, que son medidas y no opinión, quedan en 28 de 35.

| Punto | Qué se hizo | Cómo queda |
|---|---|---|
| Penumbra de los focos de las torres (charco de borde duro) | El cono interior del foco pasa a ser la cuarta parte del exterior (`ATarsisGuard::GBeamInner`). El ángulo con el que el centinela **detecta** no se toca | Vuelta 1: T1 pasa. Vuelta 2: el revisor vuelve a ver una elipse dura, pero bajo una **farola** (no es el foco de la torre) y reflejos de lente en el cielo. Queda para arte |
| Núcleo de la columna | Ganancia del núcleo y de las hebras a 1,1 (`clamor_core_gain`, `clamor_shaft_gain`), dispersión de la columna a 11 | De cerca, vuelta 1: «de bordes suaves y más intensa abajo». En la 2, desde «patio», «banda casi pareja». Subir más el núcleo (1,4) quema el 3 % de la imagen: se deja en 1,1 |
| La luz del patio que no entraba en el latido | Las luces de las casetas de las torres entran en el latido (eran las únicas que no caían) y el haz de los focos cae con el cuadrado del golpe; la luna y el cielo bajan también (`LatidoSkyDip` 0,6) | Todas las luces de verdad caen al 6 % (`tools/unreal/sonda_latido.py`: solo quedan las linternas de dos guardias y el flexo de Alarcón). La medida de «patio» sigue en 128 frente a 163: lo que no cae es **una bombilla emisiva** colgada dentro del hangar y lo que alumbra. Pendiente |
| Cielo con niebla que pese abajo | Probado con caída por altura (`ClamorFogFalloff` 2): dibujaba una banda horizontal en el cielo y debilitaba la columna de lejos | **Descartado a la primera**, como estaba mandado: el valor vuelve a 1 (el mecanismo se queda, apagado) |
| Haces de las torres con la voz | Dispersión de los haces a 0,25 y niebla volumétrica hasta 240 m mientras dura | Con la voz y en la rotura los haces se leen bien (E1 y E2 pasan en las dos vueltas). A oscuras solo se ve claro uno de los dos (E5 falla) |

Además, el rebote del latido sube a 1,0 (`latido_over`). Lo último que propuso el revisor (luz roja de la nave a 1 200
cd, haces a 0,6, núcleo a 1,8) se probó a medias en una foto de cierre sin revisor y quemaba: **no se ha fijado**.

La herramienta gana tres cosas: una escena puede tomar los sitios de otra (`planos_de`), puede tener su propio tope de
vueltas (`vueltas`) y, en las tomas del latido, la exposición se queda quieta mientras el tiempo está parado (antes el
ojo se adaptaba entre el golpe y la foto).

**Sigue sin pasar** (para arte, no para más vueltas de números): la bombilla emisiva del hangar en el golpe del
latido (E7), el segundo haz de torre a oscuras (E5), la luz roja de la nave derramándose por el suelo del patio (E4),
el cielo parejo con la voz (F1) y las cuatro tomas «después», que son oscuras a propósito (las farolas del hangar no
vuelven) y la guía de contraste las marca.

## Tercer uso: los remates de arte del Clamor (07-12-2026, tanda «El prólogo completo»)

Escena `clamor3`: los sitios de `clamor`, **dos vueltas como máximo** y ocho capturas para el revisor (patio en calma,
golpe, voz y oscuro; hilera en la rotura; plaza, camino y lejos a oscuras). Se atacaban tres cosas que quedaron «para
arte»: los haces de las torres como barras blancas, la bombilla del hangar que no caía con el latido y la luz roja que
no salía al patio ni al cielo. **Pasa 12 de 16** en la segunda vuelta (9 en la primera); las guías, 31 de 35 (las
cuatro que faltan son las tomas «después», oscuras a propósito).

| Punto | Qué se hizo | Cómo queda |
|---|---|---|
| Bombilla del hangar en el golpe | No era la bombilla (ya se tapaba) sino lo que tiene a un palmo: el cable, la pantalla, el puente grúa. Las bombillas que no revientan caen con el cuadrado del golpe, y la bola de las lámparas colgantes sigue a su luz | En «patio» el golpe deja la nave a oscuras con un punto de luz. E7 pasa |
| Lo que seguía encendido en el golpe | Las linternas de mano (las de los guardias y la tuya) entran en el latido: caen al cuadrado y al volver se pasan como las farolas | El 1 % más claro del golpe pasa de 128 a 15 (calma 164); el rebote, de 171 a 197. **Decisión de diseño sin confirmar por Andres**: son dos líneas en `LatidoTick` (`LatidoTorchK`) |
| Haces de las torres | Apuntan a la columna a 22 m de alto (`clamor_beam_aim_z`), no al tejado, y llegan solo un 24 % más allá de ella (`clamor_beam_reach`; antes un 30 % y seis metros más, que cruzaban la imagen). Dispersión a 0,4 | Suben en diagonal desde cada torre y se juntan en la columna. Ya no son barras. E5 **sigue sin pasar**: el revisor pide dos haces de torres distintas cruzándose encima, y de lejos van casi horizontales (las torres son bajas). Propone apuntar a 28 m y alargar a 1,4: no se ha probado (alargarlos es volver hacia las barras) |
| Luz roja en el patio | Tres cosas: un foco rojo dentro de la nave que mira al patio por el portón, con sombras (`clamor_spill`); otro muy alto sobre la nave que mira al suelo, lo que alumbra la columna (`clamor_wash`), porque el del portón llega rasante y casi no tiñe el suelo; y el aire, que brilla un poco con su color (`ClamorAir`). La de dentro de la nave baja a 220 cd | Suelo rojo con las sombras de los centinelas y de los edificios, cielo granate. E4 y E8 pasan; el interior de la nave ya no se quema (1,8 %, antes 2,1) |

**Las bandas rectas de la niebla eran de la herramienta, no del juego.** La captura (1280 × 720) es más ancha que el
visor del editor: las dos franjas que el visor no enseña salían sin historial de niebla, más claras, con el borde
recto. En la vuelta 1 el revisor suspendió por eso la niebla y «nada que delate una prueba técnica». Ahora, mientras se
captura, la niebla no usa historial en ningún sitio (`r.VolumetricFog.HistoryWeight 0`, con 16 muestras por celda) y al
acabar vuelve a lo suyo. En la vuelta 2 pasan las dos.

**Sigue sin pasar**: el cruce de los haces (E5, arriba) y la rotura en el plano «hilera» (E2): la toma es igual que en
el segundo uso, donde pasó; las farolas lejanas se ven pequeñas y pide otro encuadre. E6 y la interfaz no entraban en
las ocho y se miraron a mano: el centinela está quieto y vuelto al hangar, y el subtítulo se lee.

De paso, una prueba mal escrita: `get_editor_property` de una estructura (el color de la niebla) devuelve algo que
sigue vivo, y compararlo luego con el valor nuevo daba siempre igual. Se guarda el número.
