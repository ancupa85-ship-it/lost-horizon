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
