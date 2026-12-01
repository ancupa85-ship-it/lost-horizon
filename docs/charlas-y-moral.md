# Tanda «Charlas y moral + arte» (01-12-2026)

## Ocho charlas nuevas y lo que abre cada dato

Están en `assets/unreal/mision1.json` (`charlas`, `datos` y `textos`), y el código está en
`unreal/Source/Tarsis/TarsisMoral.cpp`. Los sitios de reserva de cada charla son aproximados: solo están comprobados
(los dos guardias llegan) los que la prueba «charlas» deja pasar.

| Dato | Quién lo cuenta | Lo que abre en el juego |
|---|---|---|
| `termo_ne` | Ibarra y Peris | Con el dato y somnífero, al pie de la escalera de la torre NE se echa al termo (E). A los `ThermoDelay` s (150) el centinela de la torre NE se duerme `ThermoSleep` s (240). |
| `antena_alarcon` | Ramos e Ibarra | Al cortar la antena, Alarcón sale `AlarconAwaySeconds` (180) a revisarla y deja abierta la puerta de la jefatura. Al volver la cierra, salvo que estés dentro. |
| `pase_sello` | Lobato y Carmona | Pase azul en el tablón de la sala de guardia (punto `pase_azul`, sitio sin medir). Con el dato, el sello de la garita de Sanz lo sella (E). Con uniforme y pase sellado, en el control de salida solo te miran de muy cerca (`PassFarLimit` 90 cm). |
| `moya_capilla` | Vega y Ramos | De 02:00 a 02:10 (segundos de misión 1800 a 2400), Moya deja su ronda y reza en la capilla. |
| `foco_so` | Lobato y Carmona | El foco de la torre SO se apaga `SpotFailSeconds` (4 s) cada `SpotFailEvery` (38 s). |
| `vidal_grito` | Peris y Moya | Con el dato, en la puerta del calabozo, golpearla (E): Vidal grita y los de la sala de guardia van a mirar `VidalEmptySeconds` (40 s). |
| `cubos_trampilla` | Moya y Vega | Desde las 02:00 y durante `HatchSeconds` (300 s), la trampilla del hangar está abierta. Por ella sales junto a la cocina (`HatchExit`, sin medir). |
| `lobato_disparo` | Lobato y Carmona | Con el dato, Lobato se rinde siempre si le apuntas de cerca. |

## Oído y confirmado

Una charla deja el dato **oído** (bandera `dato_<id>`). El dato pasa a **confirmado** (`conf_<id>`) de tres maneras:

- **Viéndolo pasar:**
  - echando el somnífero al termo;
  - Alarcón saliendo;
  - Sanz dejándote pasar;
  - Moya en la capilla, a menos de 15 m;
  - el foco SO apagado, a menos de 35 m;
  - la sala de guardia vaciándose;
  - la trampilla abierta;
  - Lobato rindiéndose.
- **Leyéndolo en un papel:** un punto de la misión que pone `dato_x`.
- **Interrogando con la T:** el dato que suelta queda confirmado, y también lo que ya habías oído de ese guardia.

El mapa mental pinta lo oído en gris («~ oído, sin comprobar») y lo confirmado en blanco con «[OK] CONFIRMADO». Las dos
banderas se guardan con el punto de control.

## Moral

Enfoques que se miraron (solo licencias permisivas):

- **Elegido:** [azayrahmad/0AD-Morale-System](https://github.com/azayrahmad/0AD-morale-system) (MIT). Moral por unidad,
  que baja con lo que pasa cerca y sube despacio con calma, y con umbrales de comportamiento. Se ha tomado la idea, no el
  código.
- [Roguelike Tutorial in Rust, capítulo de IA](https://bfnightly.bracketproductions.com/chapter_57.html) (MIT): huir con
  miedo.
- [fluffyspectre/stealth-game-goap](https://awesome.ecosyste.ms/projects/github.com%2Ffluffyspectre%2Fstealth-game-goap):
  GOAP para guardias. Licencia sin confirmar, así que no se usa.
- Cataclysm, el roguelike, tiene `morale.h`, pero su licencia no está confirmada como MIT/BSD/Apache, así que tampoco se
  usa.

Cómo funciona aquí:

- **Valores:** 0 a 100 por guardia. Empieza en `morale_base` (mision1.json, `ajustes.guardias`): 70 de serie, Lobato 55,
  Carmona 60, Peris 62, Moya 80 e Ibarra 85.
- **Lo que la baja** (`MoraleShock`), a todos y más a los que están a menos de 25 m:
  - un compañero que cae (dormido, derribado o muerto) o desaparece (escondido);
  - un cuerpo encontrado;
  - la alarma;
  - un tiro cerca;
  - el apagón.
- **Lo que la sube:** 0,12 por segundo con la base tranquila, hasta su valor de partida.
- **Por debajo de 40** (`MoraleLow`):
  - va en pareja: copia la ronda del compañero más cercano, a 1,4 m, quedándose solo con los puntos con luz si quedan
    dos o más;
  - tarda 3,5 s en ir a mirar un ruido;
  - al verte de cerca (a menos de 7 m) se queda helado 2,5 s en vez de dar el alto.
- **Por debajo de 20** (`MoraleBreak`), los que pueden se rinden si les apuntas de cerca (650 cm, con el punto de mira
  encima):
  - Carmona y Peris (`surrender_rule` 1);
  - Lobato también, y con el dato de su charla siempre (`surrender_rule` 2);
  - Ibarra, Moya y los centinelas, nunca.
  - El rendido levanta las manos 45 s. Se le puede derribar o interrogar.
- **En las pruebas:** las demás pruebas apagan la moral (`morale_rule`) y las mecánicas nuevas (`charlas_rule`) para
  medir lo suyo. Las suyas son `prueba_charlas2` y `prueba_moral`.

## Arte

- **Pack exterior (OvergrownFactoryENV):** las 33 texturas que usa el nivel pasan de 1024 a 2048
  (`relleno.del_pack`, `max_tex=2048`). Las del pack que no se usan se dejan como venían, sin tope.
- **Camión del desguace:** el camión moderno con musgo ya no está. De momento hay otro coche bajo lona de Poly Haven
  (CC0), en `relleno.desguace_vehiculo`. Ni en Poly Haven ni gratis en Fab hay un vehículo militar de los 60-80 que valga;
  las opciones van en el informe.
- **Huerto** (`relleno.huerto` y `rehacer_huerto`):
  - la tierra es una sola malla con caballones y surcos de verdad, terrones y bordes que bajan;
  - coles y lechugas en roseta de hojas abiertas;
  - dos filas de tomateras con estacas de 1,2 m y cordel a 55 y 100 cm;
  - una fila recién cavada.
- **Noche:**
  - fuera el resplandor de relleno de las farolas (`cielo.py`: 0 lm; para volver, 250);
  - luz ambiente de 2,2 a 0,8;
  - luna de 0,8 a 1,1, algo más fría (`montar_base.py`, `EXPO`).
  - Solo cambia la imagen: el sigilo (`LightAt`) no cuenta ni la luz ambiente ni el relleno.
