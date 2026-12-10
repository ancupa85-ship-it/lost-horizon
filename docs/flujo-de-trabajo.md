# Flujo de trabajo: cómo se repasa una tanda sin que el repaso se coma la tanda

El juego ha crecido (82 familias de pruebas, unas 1.790 comprobaciones) y repasarlo entero después de cada cambio ya no
tiene sentido: la batería entera en el editor con ventana tarda 49 minutos y ocupa la gráfica. Desde la tanda «El
prólogo completo» el repaso se hace así.

## Lo que se ha medido (PC de Andres, 7-12-2026)

| Qué | Antes | Ahora |
|---|---|---|
| Batería entera (todas las familias) | 49 min (2.951 s), en el editor con ventana y con la gráfica | **7,3 min (438 s)** en tres editores sombra a la vez, **sin gráfica**; 17,9 min con una sola sombra |
| Repaso típico de una tanda (prólogo: 5 familias, 130 comprobaciones) | **237 s**: 28 s de abrir el editor con ventana y 209 s de pruebas, con la gráfica | **135 s**: 29 s de abrir la sombra y 106 s de pruebas; sin gráfica y sin tocar las partidas |
| Volcar `mision1.json` al nivel | abrir el editor con ventana, volcar, cerrar y reabrir | `repaso.py --mision`: una sombra lo vuelca y guarda en unos 40 s |
| Build empaquetada | 82 s (ya cuece solo lo cambiado) | igual: no hacía falta tocarla |

Resultado de la batería en sombras: 1.756 de 1.757 pasan y 34 quedan «sin mirar» (son de imagen, sonido o tiempo
real, ver abajo). La que falló (`humano`) pasa sola: era inestable con tres sombras a la vez, y ahora eso lo detecta
el propio repaso.

## Las piezas

### El editor sombra (`tools/unreal/remoto/sombra.py`)

El mismo editor, sin ventana, sin gráfica (`-nullrhi`), sin sonido y con el reloj a paso fijo (60 pasos por segundo
de juego, tan deprisa como dé el procesador). Cada sombra gasta unos 7 GB de memoria y nada de tarjeta: se puede
usar **mientras Andres juega**. Tiene su propia carpeta `Saved` (`-saveddirsuffix=sombraN`), así que no toca sus
partidas. Caben tres a la vez.

    py tools/unreal/remoto/sombra.py abrir 3 | cerrar | estado

No pueden estar abiertas a la vez que el editor con ventana (comparten binarios y contenido): `ciclo.py` y
`abrir_editor.ps1` las cierran antes de compilar o de abrir.

### El selector (`tools/unreal/remoto/repaso.py`)

    py tools/unreal/remoto/repaso.py              lo cambiado desde el último repaso que pasó entero
    py tools/unreal/remoto/repaso.py --lista      solo dice qué pasaría y por qué
    py tools/unreal/remoto/repaso.py prologo mus  esas familias
    py tools/unreal/remoto/repaso.py --todas      la batería entera
    py tools/unreal/remoto/repaso.py --ventana    en el editor con ventana, lo que la sombra dejó sin mirar
    py tools/unreal/remoto/repaso.py --mision     vuelca mision1.json en el nivel desde una sombra

Lee `git diff` y elige familias:

- de cada `.cpp` cambiado saca qué funciones se han tocado y busca qué pruebas las llaman (el mapa no se escribe a
  mano: sale de leer `pruebas.py` y las fuentes);
- si lo tocado es de dentro (un `Tick`, una función que ninguna prueba llama), pasan las pruebas que usan algo de
  ese archivo, las que se llaman como él y las apuntadas en `EXTRA`;
- una función troncal (la usan más de 20 pruebas) no elige «todas», sino un muestrario de lo básico (`NUCLEO`);
- `mision1.json`: las pruebas que nombran las claves tocadas; `pruebas.py`: las pruebas tocadas y las que usan los
  ayudantes tocados;
- lo que no es lógica (montajes de Python, arte, sonido) no pasa pruebas: lo lista como «A OJO».

Reparte las familias entre las sombras para que tarden parecido (se acuerda de lo que tardó cada prueba la última
vez) y, **si algo falla con varias sombras a la vez, lo vuelve a pasar solo**: si entonces pasa lo da por
INESTABLE, no por fallo, y lo apunta en `registros/repaso_inestables.txt`.

### «Sin mirar»

La sombra no pinta ni suena. Las comprobaciones que necesitan imagen, sonido o tiempo real están apuntadas en
`SOLO_VENTANA` (`pruebas.py`), por familia y principio del nombre: en la sombra no cuentan ni como pasa ni como
fallo, quedan en `registros/repaso_pendientes.json`, y `repaso.py --ventana` las pasa en el editor con ventana
cuando toque abrirlo (para mirar el arte, o en el cierre). Hoy son unas 35 de 1.790.

## Las reglas

1. **Durante la tanda, solo lo afectado.** `repaso.py` después de cada bloque; nada de batería entera.
2. **La batería entera, al cerrar cada 3 o 4 tandas**, y mejor de noche: `repaso.py --todas` (7 minutos en tres
   sombras) y luego `repaso.py --ventana` para lo que quedó sin mirar.
3. **Rutas y revisor visual, solo donde hay cambios**: la ruta de la zona tocada y **8 capturas como mucho**. El
   resto del juego no se vuelve a fotografiar.
4. **La build empaquetada, al final de la tanda o cuando Andres vaya a jugar.** Tarda 82 segundos porque ya solo
   cuece lo que ha cambiado; no hay que hacerla después de cada bloque.
5. **Los montajes por Python, juntos**: se agrupan todos los de un bloque y el editor se cierra y se reabre una sola
   vez (la regla de cerrar y reabrir antes de probar o capturar sigue en pie). `mision1.json` ya no necesita el
   editor con ventana.
6. **La gráfica no se toca si Andres está jugando.** Con las sombras, la lógica se puede repasar igual; lo que
   necesita ventana (capturas, sonido, «sin mirar») espera.
7. **Informes cortos**: qué se ha hecho, qué falla y qué tiene que mirar Andres. Los detalles, en los documentos.

## El repaso típico: antes y después

Medido con las cinco familias del prólogo de esta tanda (`datos`, `prologo`, `prologo_mision`, `mus`, `bulto`):

| | Antes | Ahora |
|---|---|---|
| Dónde | editor con ventana, con la gráfica | una sombra, sin gráfica |
| Abrir | 28 s | 29 s |
| Pasar las pruebas | 209 s (134 comprobaciones) | 106 s (130; 4 quedan «sin mirar») |
| Total | 237 s | 135 s |
| Partidas de Andres | se apartan y se reponen | no se tocan |

En el repaso típico la ganancia es de algo menos de la mitad del tiempo; lo que de verdad cambia es que no usa la
gráfica (se puede pasar con Andres jugando) y que la batería entera baja de 49 minutos a 7. Las 4 comprobaciones
que la sombra no mira (voces y mesa del mus) se pasan con ventana cuando se abre para las fotos.

## Medidas de referencia antes de cambiar la memoria virtual (08-12-2026)

Andres ha puesto el archivo de paginación de Windows a tamaño fijo (C:, de 16384 a 32768 MB); entra en vigor al
reiniciar. Esto es lo medido **antes**, con la paginación automática, para comparar en la tanda siguiente. El PC
tiene 32 GB de memoria; el archivo de paginación tenía 13,8 GB asignados, así que Windows dejaba comprometer hasta
45,8 GB. Con el cambio ese límite pasa a estar entre 48 y 64 GB.

**Tiempos** (tanda «Pulir», registros `ciclo_pulir*.txt`, `repaso_pulir*.txt`, `empaquetar_pulir.txt`):

| Qué | Medida |
|---|---|
| Compilar tras tocar `TarsisDirector.h` (lo recompila casi todo) | 31 a 39 s (cinco veces: 39, 32, 31, 34, 32) |
| Compilar tras tocar un solo `.cpp` | 8 y 11 s |
| Abrir el editor con ventana hasta que contesta | 21 a 31 s (cinco veces: 21, 21, 23, 31, 25) |
| Abrir una sombra / tres a la vez | 20 a 24 s / 23 a 27 s |
| Batería completa, tres sombras | 1831 comprobaciones en 379 s y en 386 s |
| Comprobaciones con ventana (`repaso.py --ventana`) | 329 en 327 s |
| Cocinado (4962 paquetes) | 55,8 s |
| Empaquetado entero (compilar, cocinar, empaquetar y copiar) | 113 s; los cuatro anteriores: 84, 82, 113 y 100 s |

**Memoria** (`tools/unreal/remoto/memoria.py` apunta cada 5 s la memoria física usada y la comprometida):

| Momento | Física usada (pico) | Comprometida (pico) |
|---|---|---|
| Sin Unreal abierto (lo demás del PC) | 12,0 GB | 21,0 GB |
| Editor con ventana jugando una ruta | 24,4 GB | 38,5 GB |
| Batería completa con tres sombras | 31,0 GB de 32,0 | 41,7 GB de 45,8 (el 91 % del límite) |
| Empaquetado | 22,0 GB | 38,8 GB |

- El editor con ventana ocupa él solo 15,5 GB (9,4 en memoria física); cada sombra, entre 5,5 y 7 GB. El cocinado
  dice de sí mismo 7,9 GB de pico (8,8 en el empaquetado anterior).
- Del archivo de paginación se ha usado como mucho 1,2 GB de los 13,8 desde el último arranque (4-12-2026).
- La batería con tres sombras es lo único que roza los dos techos a la vez: la memoria física (97 %) y el límite de
  comprometida (91 %).

**Cuelgues y errores de memoria: ninguno.** Hay siete informes en `Saved/Crashes` del 6 al 8 de diciembre y todos
son avisos del motor que no paran el editor («Ensure»: seis de `NavigationSystem.h:293` y uno de
`GPUScene.cpp:706`), ninguno marcado como falta de memoria. En los registros no sale «out of memory». Dos cosas
sueltas, sin causa conocida: una vez (08-12) el editor con ventana no contestó en 480 s al abrirlo `ciclo.py` tras
compilar, y relanzado con `abrir_editor.ps1` abrió en 21 s; y una comprobación de la batería (`humano`) falló con las
tres sombras a la vez y pasó sola.

**Qué mirar después del reinicio** (lo mismo, con las mismas órdenes): los tiempos de la tabla, los dos picos de la
batería con tres sombras y si se repiten el editor que no contesta o la comprobación inestable. Como del archivo de
paginación apenas se usaba un gigabyte, lo esperable es que los tiempos no cambien y que la ganancia, si la hay,
esté en el margen: poder pasar la batería con tres sombras, o con cuatro, sin acercarse al límite. Esto último es
una suposición, no una medida.

    py tools/unreal/remoto/memoria.py C:/LostHorizon/registros/memoria.csv     (para al crear memoria.csv.fin)

## Las mismas medidas después del reinicio (09-12-2026)

Reiniciado el 09-12-2026 a las 05:53. El archivo de paginación ya es fijo (16384 MB de mínimo, 32768 de máximo) y
Windows deja comprometer 47,3 GB (antes 45,8), con margen para crecer hasta unos 64. Medido con las mismas órdenes
(registros `memoria_tras.csv`, `memoria_tras_fases.txt`, `build_tras*.txt`, `repaso_tras.txt`, `empaquetar_tras*.txt`).

| Qué | Antes | Después |
|---|---|---|
| Compilar tras tocar `TarsisDirector.h` | 31 a 39 s | 38 s |
| Compilar tras tocar un solo `.cpp` | 8 y 11 s | 5 s |
| Abrir el editor con ventana, recién arrancado el PC | (sin medir) | 57 s |
| Abrir el editor con ventana, ya abierto antes | 21 a 31 s | 22, 23 y 24 s |
| Batería completa, tres sombras | 1831 en 379 y 386 s | 1831 de 1831 en 416 s |
| Empaquetado entero | 82 a 113 s | 80 s |
| Empaquetado con las tres sombras aún abiertas | (nunca se hizo) | 284 s, termina bien |

| Momento | Física (pico) antes | después | Comprometida (pico) antes | después |
|---|---|---|---|---|
| Sin Unreal abierto | 12,0 GB | 11,5 GB | 21,0 GB | 18,9 GB |
| Editor con ventana jugando | 24,4 GB | 24,0 GB | 38,5 GB | 37,7 GB |
| Batería completa con tres sombras | 31,0 GB | 31,3 GB | 41,7 de 45,8 GB (91 %) | 42,6 de 47,3 GB (90 %) |
| Empaquetado | 22,0 GB | 21,0 GB | 38,8 GB | 30,5 GB |
| Empaquetado con tres sombras abiertas | — | 31,1 GB | — | **50,2 GB** (el límite subió solo de 47,3 a 51,3) |
| Batería entera en el editor con ventana | — | 25,2 GB | — | 39,9 GB |

- **Los tiempos no cambian.** Las diferencias caben en lo que varía de una vez a otra (la batería tardó 30 s más, pero
  mientras tanto se estaba trabajando en otra cosa en el mismo PC).
- **Lo que se gana es margen.** El empaquetado con las tres sombras abiertas llegó a 50,2 GB comprometidos: más que el
  límite de antes (45,8). Con la paginación fija el archivo creció solo hasta unos 20 GB, el límite subió a 51,3 y
  todo acabó bien (con 74 avisos del cocinado de que iba justo de memoria); luego volvió a sus 16 GB. Antes eso habría
  dependido de que Windows ampliara a tiempo un archivo de 13,8 GB.
- Del archivo de paginación se ha usado como mucho 0,4 GB (antes 1,2).
- **Cuelgues y errores de memoria: ninguno** desde el reinicio. Ni «out of memory» en los registros, ni informes nuevos
  en `Saved/Crashes`, ni el editor que no contesta al abrir, ni la comprobación inestable de `humano`.
- La batería pasada en el editor con ventana (25 min; se cortó a media lista, con 719 comprobaciones hechas) dio tres
  fallos, los tres de `fisicas` (las patadas a los objetos no suenan). No es de memoria: con las sombras pasa. Queda
  apuntado para mirarlo.

**Veredicto: ha merecido la pena, y se queda.** No va más deprisa; va más holgado. La batería con tres sombras sigue
rozando la memoria física (31,3 de 32 GB): eso solo lo arregla más memoria, o pasar la batería con dos sombras. No hay
razón para una cuarta sombra.

## clangd: entender el C++ sin compilar (10-12-2026)

Con el plugin clangd de Claude Code y LLVM instalado en el PC, la sesión tiene «ir a la definición», «quién usa esto»,
el tipo al pasar por encima y los errores de un fuente sin lanzar la compilación. Para que entienda Unreal necesita la
base de compilación, que hace `py tools/unreal/clangd_base.py` (con el editor cerrado). Queda en
`C:\LostHorizon\compile_commands.json`, fuera de git, y vale para todos los árboles de trabajo de esa carpeta.

- UnrealBuildTool, al generar la base, pisa las opciones de compilación guardadas del proyecto: la siguiente
  compilación recompila el módulo entero (76 s). Por eso el guion guarda aparte lo que necesita clangd y hay que
  compilar una vez después.
- Se repite al añadir un `.cpp` o tocar el `.Build.cs`. Los `.generated.h` son los de la última compilación.
- La primera vez clangd indexa los 51 fuentes: unos cinco minutos y hasta 14 GB de memoria; luego se queda en unos
  10 GB mientras la sesión lo tiene abierto. Con el editor y tres sombras la memoria física ya va justa (31 de 32 GB):
  si se nota, se cierra el proceso `clangd.exe`, que vuelve a arrancar solo cuando se le pregunta.
- Probado: definición de `ATarsisDirector` desde `TarsisCaracter.cpp`, tipos de plantilla de Unreal
  (`TActorIterator<ATarsisDirector>`) y los 19 usos de `ATarsisGuard::IsHeld` en nueve fuentes, los mismos que da grep.
- Los avisos que da son de clang; el juego se compila con MSVC, así que lo que manda sigue siendo la compilación.
