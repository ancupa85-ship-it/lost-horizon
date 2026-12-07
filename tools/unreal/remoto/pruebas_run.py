"""Pasa familias de pruebas de Tarsis en un editor abierto y ensena el resultado.
uso: py pruebas_run.py [--sombra[N]] [--json <archivo>] <tmax_s> <prueba> [prueba ...]
     (nombre de una prueba de cada familia; «todas» para todas)
Sin --sombra habla con el editor con ventana: guarda y repone las partidas de Saved/SaveGames (las pruebas escriben
puntos de control y el parte) y vigila que la ventana no este minimizada. Con --sombra (o --sombra1, --sombra2...) habla
con un editor sombra (sombra.py), que tiene sus propias partidas y no tiene ventana.
Con --json deja en el archivo los resultados y lo que ha tardado cada prueba (lo usa repaso.py)."""
import sys, time, json, os, glob, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
for a in list(sys.argv[1:]):
    if a.startswith('--sombra'):      # el editor sin ventana ni gráfica: pruebas de lógica, deprisa
        sys.argv.remove(a)
        os.environ['LH_EDITOR'] = a[2:]
SALIDA = None
if '--json' in sys.argv:
    i = sys.argv.index('--json')
    SALIDA = sys.argv[i + 1]
    del sys.argv[i:i + 2]
import conexion
from conexion import R, una, evaluar as ev
SOMBRA = conexion.es_sombra()
if not SOMBRA:
    import ventana   # minimizado, el editor va a 3 fps y las pruebas miden mal

SAVES = r'C:\PruebaLumen\PruebaLumen\Saved\SaveGames'
BACK = os.path.join('C:' + os.sep, 'LostHorizon', 'savegames_backup', 'run')


def dejar(datos):
    if SALIDA:
        json.dump(datos, open(SALIDA, 'w', encoding='utf-8'), ensure_ascii=False)


tmax = float(sys.argv[1])
solo = sys.argv[2:]
pie = una("str(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world())", R.MODE_EVAL_STATEMENT)
if not pie.get('success'):
    print('EL EDITOR NO CONTESTA: %s' % pie.get('result')); dejar({'error': 'sin editor', 'resultados': []}); sys.exit(2)
if 'None' not in str(pie.get('result')):
    print('HAY UN PIE EN MARCHA: no lanzo pruebas (%s)' % pie.get('result')); dejar({'error': 'pie en marcha', 'resultados': []}); sys.exit(3)
if not SOMBRA:      # la sombra no tiene ventana y guarda sus partidas en su propia carpeta (Saved_sombraN)
    vent = ventana.asegurar()
    if vent != 'a la vista':
        print('ventana del editor: %s (minimizada va a 3 fps; queda detras de las demas, sin el foco)' % vent, flush=True)
    os.makedirs(BACK, exist_ok=True)
    for f in glob.glob(os.path.join(BACK, '*.sav')):
        os.remove(f)
    for f in glob.glob(os.path.join(SAVES, '*.sav')):
        shutil.copy2(f, BACK)
pre = "import builtins\nif hasattr(builtins, '_tarsis_pruebas'): delattr(builtins, '_tarsis_pruebas')\n"
pre += "builtins._tarsis_solo = %r\n" % (None if solo == ['todas'] else solo)
una(pre, R.MODE_EXEC_FILE)
res = una(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'pruebas.py').replace('\\', '/'), R.MODE_EXEC_FILE)
for o in res.get('output', []):
    s = o.get('output', '').rstrip()
    if s:
        print(s.encode('ascii', 'replace').decode())
if not res.get('success'):
    print('FALLO al lanzar:', res.get('result'))
t0, ult = time.time(), None
EST = "__import__('json').dumps((lambda d: {'estado': str(d.get('estado')), 'prueba': str(d.get('prueba', '')), 'n': len(d.get('resultados', []))})(getattr(__import__('builtins'), '_tarsis_pruebas', {})))"
fin = False
while time.time() - t0 < tmax:
    time.sleep(2 if SOMBRA else 8)
    if not SOMBRA and ventana.asegurar() == 'restaurada':
        print('%5.0fs la ventana del editor estaba minimizada (3 fps): restaurada, sin traerla al frente' % (time.time() - t0), flush=True)
    v = ev(EST, intentos=2)
    if not v:
        continue
    k = (v.get('estado'), v.get('prueba'))
    if k != ult:
        print('%5.0fs %s' % (time.time() - t0, v), flush=True)
        ult = k
    if str(v.get('estado', '')).startswith(('terminado', 'error')):
        fin = True
        break
if not fin:
    print('TIEMPO AGOTADO')
    # que no se quede la partida abierta ni el ejecutor colgado para el siguiente
    una("import builtins, unreal\nr = getattr(builtins, '_tarsis_pruebas', {})\n"
        "if r.get('h') is not None and not str(r.get('estado', '')).startswith('terminado'):\n"
        "    unreal.unregister_slate_post_tick_callback(r['h']); r['estado'] = 'error: tiempo agotado'\n"
        "if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world():\n"
        "    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()\n", R.MODE_EXEC_FILE, intentos=2)
RES = ("__import__('json').dumps((lambda d: {'resultados': [[r[0], r[1], bool(r[2]), str(r[3])[:300]] for r in d.get('resultados', [])], "
       "'tiempos': d.get('tiempos', []), 'sin_mirar': d.get('sin_mirar', []), 'ahora': __import__('time').time()})(getattr(__import__('builtins'), '_tarsis_pruebas', {})))")
todo = ev(RES) or {}
r = todo.get('resultados', [])
# lo que ha tardado cada prueba (sin las de arranque y de textos, que se suman a la que les sigue o precede)
marcas = todo.get('tiempos', []) + [['', todo.get('ahora', 0)]]
tarda = {}
for (nombre, t), (_, t2) in zip(marcas, marcas[1:]):
    tarda[nombre] = round(tarda.get(nombre, 0.0) + t2 - t, 1)
ok = sum(1 for x in r if x[2])
sin = todo.get('sin_mirar', [])
print('---- %d de %d pasan%s' % (ok, len(r), ('; %d sin mirar (imagen, sonido o tiempo real: en el editor con ventana): %s' % (len(sin), ' '.join(sorted({x[0] for x in sin})))) if sin else ''))
for x in r:
    if not x[2]:
        print(('FALLA  %-14s %s  [%s]' % (x[0], x[1], x[3])).encode('ascii', 'replace').decode())
if '-v' in os.environ.get('LH_VERBOSO', ''):
    for x in r:
        print(('%s  %-14s %s' % ('ok ' if x[2] else 'NO ', x[0], x[1])).encode('ascii', 'replace').decode())
dejar({'resultados': r, 'sin_mirar': sin, 'tarda': tarda, 'segundos': round(time.time() - t0, 1), 'acabada': fin, 'editor': os.environ.get('LH_EDITOR', 'ventana')})
# las partidas, como estaban
if not SOMBRA:
    time.sleep(1)
    for f in glob.glob(os.path.join(BACK, '*.sav')):
        shutil.copy2(f, SAVES)
    print('partidas repuestas')
