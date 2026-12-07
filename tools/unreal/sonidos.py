"""Importa los sonidos de assets/unreal/sonidos/*.wav en /Game/Tarsis/Sonidos (Python del editor).

Los genera tools/sonido/generar_sonidos.py (y las voces de los guardias, voz_*, tools/sonido/generar_voces.py, solo en
Windows). Los de ambiente y la música se marcan en bucle. Los usa ATarsisDirector (pasos según el suelo, piedra, dardo,
puertas, teclado, objetos, viento, lluvia, grillos, voces...) cargándolos por su ruta.
"""
import os
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'assets', 'unreal', 'sonidos')
# Solo en el PC de Andres: los sonidos montados con el lote de Sonniss (tools/sonido/audio_libre.py montar-sonniss). Su
# licencia no deja repartirlos, así que no están en el repositorio; si la carpeta existe, el wav de ahí con el mismo
# nombre se importa en lugar del de assets/unreal/sonidos.
SONNISS = 'C:/LostHorizon/sonniss/montados'
DEST = '/Game/Tarsis/Sonidos'
# Los tres últimos son los que ambiente.py coloca en el nivel: si al reimportar perdieran el bucle, la gotera, la radio
# y el fluorescente sonarían una vez y callarían hasta volver a ejecutar ambiente.py.
BUCLES = ('viento', 'lluvia', 'generador', 'musica_base', 'musica_tension', 'musica_alerta', 'grillos', 'rumor', 'mar',
          'fluorescente', 'radio_barracon', 'gotera', 'camion_motor', 'camion_caja', 'fuego')

def importar(solo=None):
    """solo: lista de nombres (sin .wav) para importar solo esos; sin ella, todos (builtins._sonidos_solo vale igual)."""
    tareas = []
    for f in sorted(os.listdir(CARPETA)):
        if not f.endswith('.wav'):
            continue
        if solo and f[:-4] not in solo:
            continue
        t = unreal.AssetImportTask()
        propio = os.path.join(SONNISS, f)
        t.set_editor_property('filename', propio if os.path.exists(propio) else os.path.join(CARPETA, f))
        t.set_editor_property('destination_path', DEST)
        t.set_editor_property('automated', True)
        t.set_editor_property('replace_existing', True)
        t.set_editor_property('save', True)
        tareas.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tareas)
    for n in BUCLES:
        if solo and n not in solo:
            continue
        w = unreal.EditorAssetLibrary.load_asset(DEST + '/' + n)
        if w:
            w.set_editor_property('looping', True)
            unreal.EditorAssetLibrary.save_loaded_asset(w, False)
    unreal.log('[Tarsis] sonidos importados: %d' % len(tareas))

if __name__ == '__main__':
    import builtins
    importar(getattr(builtins, '_sonidos_solo', None))
