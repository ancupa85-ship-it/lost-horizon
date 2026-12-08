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
# También solo en el PC: la música de licencia libre (CC BY) que monta tools/sonido/musica_libre.py. Son wav de 30 o
# 40 MB que no caben en el repositorio; se llaman musica_<tema>_cc y, si están, el juego los prefiere al tema
# sintetizado del mismo nombre (y pone el crédito en la pausa).
MUSICA_CC = 'C:/LostHorizon/audio-libre/musica/montadas'
DEST = '/Game/Tarsis/Sonidos'
# Los tres últimos son los que ambiente.py coloca en el nivel: si al reimportar perdieran el bucle, la gotera, la radio
# y el fluorescente sonarían una vez y callarían hasta volver a ejecutar ambiente.py.
BUCLES = ('viento', 'lluvia', 'generador', 'musica_base', 'musica_tension', 'musica_alerta', 'grillos', 'rumor', 'mar',
          'fluorescente', 'radio_barracon', 'gotera', 'camion_motor', 'camion_caja', 'fuego',
          'musica_noche', 'musica_apagon', 'musica_clamor', 'musica_amanecer',
          'musica_noche_cc', 'musica_apagon_cc', 'musica_clamor_cc', 'musica_amanecer_cc')

def importar(solo=None):
    """solo: lista de nombres (sin .wav) para importar solo esos; sin ella, todos (builtins._sonidos_solo vale igual)."""
    tareas = []
    fuentes = [(f, CARPETA) for f in sorted(os.listdir(CARPETA))]
    if os.path.isdir(MUSICA_CC):
        fuentes += [(f, MUSICA_CC) for f in sorted(os.listdir(MUSICA_CC))]
    for f, carpeta in fuentes:
        if not f.endswith('.wav'):
            continue
        if solo and f[:-4] not in solo:
            continue
        t = unreal.AssetImportTask()
        propio = os.path.join(SONNISS, f)
        t.set_editor_property('filename', propio if os.path.exists(propio) else os.path.join(carpeta, f))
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
