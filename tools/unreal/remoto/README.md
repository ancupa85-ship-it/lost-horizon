# Manejar el editor desde fuera

Guiones de Python normal (no del editor) que hablan con el editor abierto de PruebaLumen por la ejecución remota
de Python de Unreal (`remote_execution.py`, del plugin PythonScriptPlugin). Sirven para trabajar una tanda entera
sin tocar el ratón. Todos se lanzan con `py` desde la raíz del repositorio.

| Guion | Qué hace |
|---|---|
| `ciclo.py [--build <log>] [--mision] [--no-abrir]` | Cierra el editor (si no hay un PIE en marcha), copia `unreal/Source/Tarsis` al proyecto y compila si se pide, y lo vuelve a abrir con `abrir_editor.ps1`. Con `--mision`, antes de cerrar vuelca `mision1.json` en el nivel y lo guarda. |
| `esperar.py [segundos]` | Espera a que el editor conteste con el nivel Tarsis cargado. |
| `ue_run.py --eval "<expr>"` / `--exec "<código>"` | Una orden suelta. |
| `guion.py <var> <tmax> <ruta.py> [--set n=<json>]...` | Lanza un guion del editor, espera a que su estado (`builtins.<var>['estado']`) acabe en «terminado» o «error» y enseña lo que deja. Guarda y repone las partidas. |
| `pruebas_run.py <tmax> <prueba>...` | Pasa las familias de `pruebas.py` que contienen esas pruebas (`todas` para la batería entera) y enseña las que fallan. Guarda y repone las partidas. |
| `gpu_log.py [horas]` | Apunta cada 15 s temperatura, uso, VRAM y consumo de la tarjeta y la memoria libre en `C:\LostHorizon\registros\gpu_log.csv`, vaciando a disco cada línea. |
| `zona.py`, `busca.py` | Solo leen: qué actores hay en una zona del nivel, o con un nombre. |

Reglas que cumplen:

- **No cierran el editor ni lanzan pruebas si hay un PIE en marcha** (puede estar jugando Andres).
- **Las partidas de `Saved/SaveGames` se copian antes y se reponen después** en `C:\LostHorizon\savegames_backup\`:
  las pruebas y las capturas escriben puntos de control y el parte del final.
- Cada orden abre su propia conexión: el PIE corta las conexiones largas.

Las rutas del PC (proyecto, motor, repositorio) van escritas al principio de cada guion.
