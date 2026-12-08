# Audio libre: grabaciones de verdad en vez de sintetizadas (tanda de audio, 07-12-2026)

Hasta esta tanda **todo** el sonido de Tarsis salía de `tools/sonido/generar_*.py` (ruido filtrado y senos con numpy).
Aquí se cambian 31 de esos sonidos por grabaciones y se añade uno nuevo, el mar. Gasto: cero. Sin GPU.

## De dónde salen

**Freesound, solo licencia Creative Commons 0** (dominio público: se puede usar, cambiar y repartir sin pedir permiso
ni citar; aun así, abajo va la tabla con autor y enlace de cada una). Como el repositorio es público, CC0 es lo único
que se puede subir sin dudas.

Lo que se baja es la **escucha previa de alta calidad** de Freesound (ogg a 44,1 kHz), no el fichero original: el
original pide iniciar sesión con una cuenta. Para ambiente y efectos de un prototipo sobra; si un día se quiere el
original, es el mismo número de Freesound y basta volver a montar.

**Sonniss GDC 2026: siete sonidos, solo en el PC de Andres** (07-12-2026).

- Son 7,47 GB en cinco zip (`Sonniss.com-GDC2026-GameAudioBundle1of5.zip` … `5of5.zip`, de gdc.sonniss.com), bajados
  desde el navegador con la página abierta por Andres. Están en `C:\LostHorizon\sonniss`.
- Su licencia deja usarlos en juegos sin citar, pero **no deja repartir los ficheros**. El repositorio es público, así
  que de Sonniss aquí solo hay nombres de pista y cortes (`tools/sonido/audio_sonniss.json`), nunca audio. En el
  repositorio sigue la grabación CC0 de Freesound; quien lo clone tiene el juego completo con ella.
- `audio_libre.py montar-sonniss` saca cada pista del zip, la trata con las mismas reglas (corte, bucle, nivel del
  sintetizado) y la deja en `C:\LostHorizon\sonniss\montados` con el nombre del sonido del juego.
  `tools/unreal/sonidos.py` importa el wav de esa carpeta por encima del de `assets/unreal/sonidos` cuando existe.
- `audio_libre.py escucha-sonniss` hace `C:\LostHorizon\audio-libre\escucha_sonniss.html`: sintetizado, Freesound y
  Sonniss, uno al lado del otro.

| Sonido del juego | Pista de Sonniss | De quién | Tramo |
|---|---|---|---|
| `mar` | WATRWave_Soft Waves Cliffs (Rocky Coast of Norway) | Just Sound Effects | 100–160 s, bucle |
| `fuego` | 24 Campfire, Dropping Fresh Pine Branches in Fire (Campfire - Bonfire FX) | Ivo Vicic | 14–50 s, bucle, chasquidos redondeados a −9 dB |
| `generador` | BOATMotr_Diesel Engine Boat Idle Steady Rpm (Public Spaces) | Epic Stock Media | 11–25 s, bucle |
| `puerta_blindada` | DOORMetl_StairWellDoor01 (USA Hotel) | InMotionAudio | 0–1,3 s (la apertura) |
| `ladrido` | ANMLDog_Dog Barks, Multiple, Indoors (Dog Vocalisations Vol. 1) | 344 Audio | el primer ladrido |
| `papel` | PAPRMisc_Antique Books Slow Page Turns 6 (Antique Books) | 344 Audio | una hoja, 6,6–7,9 s |
| `candado` | METLMvmt_Tinkering Antique Lock (Antique Small Metals) | 344 Audio | el chasquido final, 3,25–3,75 s |

Miradas y **descartadas**: los grillos de bosque (el espectrograma enseña cantos de pájaro todo el rato, y en Tarsis es
noche cerrada), el zumbido de bombilla (es un soplido ancho, no el zumbido de un fluorescente), y los vientos (uno es de
chimenea, otro sintetizado y los otros dos traen chapas o tráfico). Esos siguen con la grabación de Freesound.
Como todo lo demás, están elegidas **sin oírlas**, por nombre, medidas y espectrograma: Andres las juzga en la hoja.

## Cómo se hace

`tools/sonido/audio_libre.py` busca, mide, baja y monta. Qué grabación va en cada sonido y cómo se trata está en
`tools/sonido/audio_libre.json`. Cada sonido se escribe **con el mismo nombre** en `assets/unreal/sonidos`, así que el
juego lo usa sin tocar el código; `tools/unreal/sonidos.py` lo importa.

    python tools/sonido/audio_libre.py buscar "crickets night" --dur 20 180
    python tools/sonido/audio_libre.py ficha 751470        (licencia, descripción, etiquetas)
    python tools/sonido/audio_libre.py mirar 751470        (la baja, la mide y saca el espectrograma)
    python tools/sonido/audio_libre.py montar              (escribe los wav del manifiesto)
    python tools/sonido/audio_libre.py escucha             (página para oír antes y después)
    python tools/sonido/audio_libre.py tabla               (la tabla de abajo)

(En este PC, con `C:\Users\ancup\ia-local\whisper-venv\Scripts\python.exe`, que tiene numpy. Hace falta ffmpeg.)

Lo que hace con cada grabación:

- **Recorte.** De cada una se toma el tramo limpio. La lluvia tenía golpes sueltos de ciudad en el primer medio minuto:
  se usa del segundo 41 al 69, que no tiene ninguno. El viento repetía un tramo de 62 s: se usa una sola vuelta.
- **Bucle.** Los de ambiente funden el final con el principio (de 0,15 a 3 s, a igual potencia) para que no se note la
  costura. Los que no son bucle se cortan en el instante más callado cerca del principio y del final, con fundido.
- **Pasos.** De cada grabación de alguien andando se sacan tres pisadas sueltas (las de madera son las de bota militar
  de un fichero con siete calzados).
- **Limpieza.** Paso alto donde hay rumor grave que no pinta nada (grillos, lluvia, viento, mar, fuego). No ha hecho
  falta DeepFilterNet ni Demucs: las elegidas ya venían limpias, y esas dos herramientas son para voz y para música.
- **Nivel.** Cada sonido queda al nivel del sintetizado que sustituye (el nivel medio en los de ambiente, el pico en
  los golpes), para no descuadrar la mezcla ni lo que el juego hace con el volumen.

Los generadores ya no pisan una grabación: `generar_sonidos.py`, `generar_fuego.py` y `generar_clamor.py` se saltan los
sonidos del manifiesto. Para volver a los sintetizados: `--sintetizados` al generador, o quitar el sonido del manifiesto.

## El mar

Sonido nuevo, `mar`: orilla de noche en Almería. Va en el nivel como `Son_Mar`, fuera del muro norte (2100, −5400),
donde el bote y los juncos: se oye al llegar y se va perdiendo al entrar en la base (alcance 70 m, volumen 0,5).
`tools/unreal/ambiente.py` lo coloca con los demás.

## Qué grabación va en cada sonido

| Sonido del juego | Grabación | Autor | Freesound | Licencia |
|---|---|---|---|---|
| `grillos` | Crickets chirping at Night 003 | Borgory | [751470](https://freesound.org/people/Borgory/sounds/751470/) | CC0 1.0 |
| `viento` | Wind at night | David_0109 | [750028](https://freesound.org/people/David_0109/sounds/750028/) | CC0 1.0 |
| `lluvia` | steady rain in the city.wav | roofusj | [217236](https://freesound.org/people/roofusj/sounds/217236/) | CC0 1.0 |
| `fuego` | Crackling Fire | samarobryn | [414767](https://freesound.org/people/samarobryn/sounds/414767/) | CC0 1.0 |
| `generador` | Diesel Power Generator.flac | qubodup | [189896](https://freesound.org/people/qubodup/sounds/189896/) | CC0 1.0 |
| `fluorescente` | Flickering Fluorescent Light with Background Hum (Seamless Loop, 44100 Hz Mono) | kentspublicdomain | [777053](https://freesound.org/people/kentspublicdomain/sounds/777053/) | CC0 1.0 |
| `gotera` | Water dripping mono clean | xkeril | [609772](https://freesound.org/people/xkeril/sounds/609772/) | CC0 1.0 |
| `mar` | AMB_Ext_Seaside_WavesWater_ESP.wav | foongaz | [253287](https://freesound.org/people/foongaz/sounds/253287/) | CC0 1.0 |
| `camion_motor` | Diesel Truck Idling Front.wav | ibirdfilm | [128160](https://freesound.org/people/ibirdfilm/sounds/128160/) | CC0 1.0 |
| `paso_grava_1` | Footsteps outdoors gravel.wav | jedg | [505831](https://freesound.org/people/jedg/sounds/505831/) | CC0 1.0 |
| `paso_grava_2` | Footsteps outdoors gravel.wav | jedg | [505831](https://freesound.org/people/jedg/sounds/505831/) | CC0 1.0 |
| `paso_grava_3` | Footsteps outdoors gravel.wav | jedg | [505831](https://freesound.org/people/jedg/sounds/505831/) | CC0 1.0 |
| `paso_cemento_1` | Footsteps on concrete | florianreichelt | [459964](https://freesound.org/people/florianreichelt/sounds/459964/) | CC0 1.0 |
| `paso_cemento_2` | Footsteps on concrete | florianreichelt | [459964](https://freesound.org/people/florianreichelt/sounds/459964/) | CC0 1.0 |
| `paso_cemento_3` | Footsteps on concrete | florianreichelt | [459964](https://freesound.org/people/florianreichelt/sounds/459964/) | CC0 1.0 |
| `paso_hierba_1` | Hiking Boot Footsteps on Grass | Fission9 | [521587](https://freesound.org/people/Fission9/sounds/521587/) | CC0 1.0 |
| `paso_hierba_2` | Hiking Boot Footsteps on Grass | Fission9 | [521587](https://freesound.org/people/Fission9/sounds/521587/) | CC0 1.0 |
| `paso_hierba_3` | Hiking Boot Footsteps on Grass | Fission9 | [521587](https://freesound.org/people/Fission9/sounds/521587/) | CC0 1.0 |
| `paso_madera_1` | Footsteps_Wood_Walk_Mono.wav | Nox_Sound | [543685](https://freesound.org/people/Nox_Sound/sounds/543685/) | CC0 1.0 |
| `paso_madera_2` | Footsteps_Wood_Walk_Mono.wav | Nox_Sound | [543685](https://freesound.org/people/Nox_Sound/sounds/543685/) | CC0 1.0 |
| `paso_madera_3` | Footsteps_Wood_Walk_Mono.wav | Nox_Sound | [543685](https://freesound.org/people/Nox_Sound/sounds/543685/) | CC0 1.0 |
| `ladrido` | Single Dog Bark | kwahmah_02 | [277058](https://freesound.org/people/kwahmah_02/sounds/277058/) | CC0 1.0 |
| `grunido` | 25 low growl | annieroze | [733320](https://freesound.org/people/annieroze/sounds/733320/) | CC0 1.0 |
| `aullido` | 22_Lobo_aullando.wav | JoseAgudelo | [472402](https://freesound.org/people/JoseAgudelo/sounds/472402/) | CC0 1.0 |
| `puerta_madera` | squeaky wooden door solid close.wav | CastIronCarousel | [216879](https://freesound.org/people/CastIronCarousel/sounds/216879/) | CC0 1.0 |
| `puerta_blindada` | door metal big heavy close kinda slam thud echo offmic.wav | kyles | [406197](https://freesound.org/people/kyles/sounds/406197/) | CC0 1.0 |
| `porton` | gate big rusty metal door garage open heavy creak rattle.flac | kyles | [637583](https://freesound.org/people/kyles/sounds/637583/) | CC0 1.0 |
| `candado` | Padlock Closing | Rudmer_Rotteveel | [536413](https://freesound.org/people/Rudmer_Rotteveel/sounds/536413/) | CC0 1.0 |
| `llaves` | Keys jingling | Lightnessko | [390324](https://freesound.org/people/Lightnessko/sounds/390324/) | CC0 1.0 |
| `papel` | Paper Rustle | BenjaminNelan | [353125](https://freesound.org/people/BenjaminNelan/sounds/353125/) | CC0 1.0 |
| `disparo` | gun lee enfield 303 rifle fire shot loud badass crispy.wav | kyles | [450852](https://freesound.org/people/kyles/sounds/450852/) | CC0 1.0 |
| `claxon` | Truck Horn | danlucaz | [513741](https://freesound.org/people/danlucaz/sounds/513741/) | CC0 1.0 |

## Lo que falta saber

- **Están elegidas sin oírlas**: por descripción, valoración, descargas y medidas (nivel por tramos, picos sueltos,
  reparto por bandas). Hay que escucharlas. La página `C:\LostHorizon\audio-libre\escucha.html` pone cada sonido antes
  y después, con los bucles repitiéndose. Lo que no guste vuelve al sintetizado o se cambia por otra grabación.
- Lo más dudoso a ciegas: el **ladrido** (corto, de perro sin raza indicada, y el del juego es un perro guardián), el
  **aullido** (valorado con 3,5 sobre 5) y el **disparo** (un Lee-Enfield, no un CETME).
- Siguen sintetizados: los pasos sobre metal (las grabaciones encontradas no dejan separar pisadas), reja, barrera,
  taquilla, golpes, impactos, la radio, la música, el Clamor y el latido.
- La prueba de voz de Sanz va aparte, abajo.

## Prueba de voz: Sanz con Chatterbox Multilingual

Una sola frase, como estaba pedido: «Le tengo localizado. Salga y enseñe el pase.» (`voz_seque_sanz_2`). **Es una
prueba: no sustituye ninguna voz del juego.**

- **Chatterbox Multilingual** (Resemble AI, licencia MIT, gratis) instalado en un entorno aparte,
  `C:\LostHorizon\audio-libre\chatterbox-venv` (Python 3.11 con `uv`; el Python del sistema no se toca). Hubo que
  añadir `setuptools<81`: sin él no carga la marca de agua que el modelo pone a todo lo que genera.
- **Va en CPU**: el torch que instala no habla con la RTX 5070, y así la gráfica queda libre. No hace falta más: cargar
  el modelo y generar la frase tarda unos 20 s por toma.
- Dos tomas en `C:\LostHorizon\audio-libre\voz\`: `sanz_chatterbox_1.wav` (como viene) y `sanz_chatterbox_2.wav` (más
  seca y pausada). Con la voz que trae el modelo, sin muestra de referencia.
- Comprobación a ciegas: Whisper las transcribe como «Me tengo localizado, salga y enseña el pase» (la 1) y «Le tengo
  localizado. Salga y enseña el pase» (la 2). Se entienden; la 2 es la más fiel.
- Para oírlas junto a la voz de ahora: al final de la página `escucha.html`.
- Para que Sanz tenga **voz propia** hace falta una muestra de 5 a 10 s de alguien que dé su permiso
  (`audio_prompt_path` en `tools/sonido/prueba_voz_chatterbox.py`). Con eso, generar las 126 frases de los guardias
  serían unos 40 minutos de CPU.
- **Kokoro-82M** no se ha probado: Chatterbox ha funcionado a la primera en español y Kokoro no clona voces.

## El doblaje: una voz de base y un reparto (hecho con la voz de Andres)

Andres presta su voz como base. `tools/sonido/doblaje.py` saca de ella una voz distinta para cada guardia, como haría
un doblador, y no la misma voz con un filtro:

1. De la grabación de base hace una **muestra por personaje**, cambiándole por separado el tamaño de la voz
   (formantes), la altura y el ritmo con Rubber Band (ffmpeg). El sargento Ibarra, más grande y grave; Ramos, que
   tiene diecinueve años, más pequeño y agudo.
2. **Chatterbox clona esa muestra** y dice la frase con ella: la voz la rehace entera el modelo, así que suena a otra
   persona y no a la base estirada.
3. Cada uno lleva su manera de decir (emoción, paso, variación de Chatterbox) y un retoque final de color y ritmo.
4. Recorte de silencios y filtro de radio en las frases por radio, los mismos de `generar_voces.py`.

El reparto (`REPARTO` en el guion) tiene los diez: Ibarra, Moya, Peris, Vega, Ramos, el centinela, Lobato, Sanz,
Carmona y la central. Probado con la voz que trae el modelo: una frase de cada uno, todas se entienden (Whisper las
transcribe bien) y las muestras van de 130 Hz (el centinela) a 168 Hz (Ramos) sobre una base de 147 Hz.

    PY=C:\LostHorizon\audio-libre\chatterbox-venv\Scripts\python.exe
    $PY tools/sonido/doblaje.py prueba sanz ibarra ramos    (tres frases de cada uno)
    $PY tools/sonido/doblaje.py todo --al-juego             (todas, y a assets/unreal/sonidos)
    $PY tools/sonido/doblaje.py todo --seguir               (sigue donde se quedó)
    $PY tools/sonido/doblaje.py al-juego                    (copia lo hecho a assets/unreal/sonidos)
    $PY tools/sonido/doblaje.py hoja                        (C:\LostHorizon\audio-libre\doblaje.html)

Las grabaciones de Andres se buscan en `C:\LostHorizon\voz-andres` (también en `C:\LostHorizon\audio-libre\voz`).
Cada una se sube hasta que la voz ande por −20 dB, se limpia de fondo con **DeepFilterNet** (gratis, en
`C:\LostHorizon\audio-libre\dfn-venv`) y se recorta; luego se ordenan por brillo (cuánto queda entre 1 y 6 kHz) y se
pegan las buenas, la mejor delante, hasta once segundos, porque Chatterbox solo mira los diez primeros.
**Son suyas y solo para esto: no van a git ni a Drive.** Nada entra en el juego hasta que él oiga a Sanz y a dos más
y dé el visto bueno. Lo que el sistema no cambia es el acento: es el que le salga al modelo con la muestra.

**Primeras grabaciones (07-12-2026): muy bajas.** Tres tomas de la Grabadora de Windows con el micrófono del PC
(Realtek, el único que hay, al 95 % y sin silenciar): la voz a −67, −66 y −45 dB, y las dos primeras casi sin agudos.
Subidas y limpias dan una base de solo 6,1 s (tomas 3 y 2; la 1 se descarta por apagada). Con ella se han hecho Sanz,
Ibarra y Ramos, tres frases cada uno: se entienden, pero el parecido con Andres es el que dan seis segundos malos.
Hace falta una grabación mejor (el móvil, 15–20 s seguidos, a un palmo de la boca) antes de las 126 frases.

**Con el móvil, y el doblaje entero (07-12-2026).** Tres notas de voz del móvil (la voz a unos −27 dB) dan una base de
11 s. Andres oyó a Sanz, Ibarra y Ramos con ella («Están bien, mucho mejor que antes») y se ha hecho todo: **359
frases**, las 39 de cada uno de los nueve guardias (sus 14 propias y las 25 comunes: si solo se cambiaran las propias,
cada soldado hablaría con dos voces) y las 8 de la central. Una hora de CPU.

- **Tomas que se repiten solas.** Chatterbox a veces arrastra una frase, le cuelga una cola o dice dos veces las cortas
  («Lo he perdido. Lo he perdido.»). Cada toma se mide contra lo que debería durar esa frase y, si se sale, se repite
  con otra semilla (hasta cuatro; las dos últimas, más pegadas al texto).
- **Repaso sin oído: `tools/sonido/doblaje_repaso.py`.** Whisper transcribe las 359 y se compara con el texto. Las que
  no se parecen o duran el doble se borran (`--borrar`) y `doblaje.py todo --seguir` las vuelve a decir con otra
  `DOBLAJE_SEMILLA`. En tres vueltas se rehicieron 34; las cuatro que seguían dichas dos veces se cortaron donde acaba
  la primera (`--cortar`, con el instante de cada palabra que da Whisper). Al final, las 359 pasan el repaso.
- **Dónde están.** Los wav, en `C:\LostHorizon\audio-libre\voz\doblaje` y en `assets/unreal/sonidos/voz_*.wav` (que
  git no mira en este PC), e importados en el proyecto de Unreal con los mismos nombres y niveles que las de antes.
  **No van a git ni a Drive.** Las voces del sistema que había están guardadas en
  `C:\LostHorizon\voces_backup\sapi_20261207` (wav y uasset) por si hay que volver atrás; también se rehacen con
  `generar_voces.py`.
- El repaso dice que se entienden, no que gusten: eso lo juzga Andres en `C:\LostHorizon\audio-libre\doblaje.html`
  (de cada guardia, sus frases propias, al lado de la voz de antes).

## La música de la noche (tanda «Pulir», 08-12-2026)

La música eran tres capas sintetizadas (`musica_base`, `_tension`, `_alerta`). Ahora la noche tiene **cuatro temas**, y
el que toca entra fundiendo mientras los demás se van:

| Tema | Cuándo suena |
|---|---|
| `musica_noche` | la noche entera, en el prólogo y en la misión (sustituye a la capa base) |
| `musica_apagon` | mientras la base está sin luz |
| `musica_clamor` | mientras ella clama (con el latido solo calla todo) |
| `musica_amanecer` | el parte de las 07:10, al final del prólogo |

Las capas de tensión y de alerta siguen encima, como antes. Las dos tarjetas de 2026 van sin música.

**Dos juegos de ficheros.** En el repositorio están los temas sintetizados del apagón, el Clamor y el amanecer
(`tools/sonido/generar_musica.py`; el de la noche, sin tema propio, es la capa base de siempre). En el PC de Andres
están además cuatro piezas de **Kevin MacLeod (incompetech.com), licencia Creative Commons Atribución 4.0**, que el
juego prefiere cuando existen: se llaman `musica_<tema>_cc`. Son música provisional, elegida para escucharla.

| Tema | Suena | Pieza | Autor | Página | Licencia |
|---|---|---|---|---|---|
| `musica_noche_cc` | Tensión de ambiente | Long Note Three | Kevin MacLeod | [USUAN1100424](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100424) | CC BY 4.0 |
| `musica_apagon_cc` | El apagón | The Dread | Kevin MacLeod | [USUAN1100048](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100048) | CC BY 4.0 |
| `musica_clamor_cc` | El Clamor | Land of the Dead | Kevin MacLeod | [USUAN1100179](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100179) | CC BY 4.0 |
| `musica_amanecer_cc` | El amanecer del parte | Loss | Kevin MacLeod | [USUAN1100171](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100171) | CC BY 4.0 |

Las otras candidatas bajadas, por si se prefieren: «Lost Time» (noche), «Stay the Course» (apagón), «Unseen Horrors»
(Clamor) y «Earnest» (amanecer). Se cambia la elegida en `tools/sonido/musica_libre.json` y se vuelve a montar.

**El crédito.** CC BY obliga a citar al autor. El juego lo hace en el menú de pausa, debajo de la ayuda de teclas, con el texto
`creditos_musica` de `mision1.json` (lo escribe `musica_libre.py creditos`); solo sale si hay puesta alguna pieza
`_cc`. El texto que pide el autor:

    "Long Note Three", "The Dread", "Land of the Dead", "Loss"
    Kevin MacLeod (incompetech.com)
    Licensed under Creative Commons: By Attribution 4.0 License
    http://creativecommons.org/licenses/by/4.0/

**Antes de publicar.** MacLeod pide a quien saque un juego que se vaya a emitir en YouTube que le escriba, para que
su música no dispare reclamaciones automáticas a quien lo emita. Está pendiente; no hace falta para probar.

**Dónde están y cómo se hacen.** Los MP3 (56 MB) y los wav montados (130 MB) están solo en
`C:\LostHorizon\audio-libre\musica`: no van a git por tamaño, aunque la licencia dejaría repartirlos citando.
Quien clone el repositorio oye los temas sintetizados.

    python tools/sonido/musica_libre.py descargar      (baja los ocho MP3 de incompetech.com)
    python tools/sonido/musica_libre.py montar         (recorta silencios, hace el bucle y nivela: musica_<tema>_cc.wav)
    python tools/sonido/musica_libre.py escucha        (página para oírlas: C:\LostHorizon\audio-libre\musica\escucha.html)
    python tools/sonido/musica_libre.py creditos       (escribe el crédito en mision1.json y saca la tabla de arriba)

`tools/unreal/sonidos.py` importa también los wav de `musica\montadas` cuando la carpeta existe. MusicGen se miró y se
descartó: sus pesos son de licencia no comercial.
