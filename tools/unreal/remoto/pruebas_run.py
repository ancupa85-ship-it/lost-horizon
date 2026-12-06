"""Pasa familias de pruebas de Tarsis en el editor abierto y ensena el resultado.
uso: py pruebas_run.py <tmax_s> <prueba> [prueba ...]     (nombre de una prueba de cada familia; «todas» para todas)
Guarda y repone las partidas de Saved/SaveGames (las pruebas escriben puntos de control y el parte)."""
import sys, time, json, os, glob, shutil
sys.path.insert(0, r'C:\Users\ancup\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python')
import remote_execution as R
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ventana   # minimizado, el editor va a 3 fps y las pruebas miden mal

SAVES = r'C:\PruebaLumen\PruebaLumen\Saved\SaveGames'
BACK = os.path.join('C:' + os.sep, 'LostHorizon', 'savegames_backup', 'run')


def una(code, mode, intentos=6):
    err = None
    for _ in range(intentos):
        r = R.RemoteExecution()
        try:
            r.start()
            for _ in range(40):
                if r.remote_nodes:
                    break
                time.sleep(0.25)
            if not r.remote_nodes:
                raise RuntimeError('sin editor')
            r.open_command_connection(r.remote_nodes[0]['node_id'])
            return r.run_command(code, unattended=True, exec_mode=mode)
        except Exception as e:
            err = e
            time.sleep(3)
        finally:
            try:
                r.stop()
            except Exception:
                pass
    return {'success': False, 'result': 'sin conexion: %s' % err, 'output': []}


def ev(expr, intentos=3):
    res = una(expr, R.MODE_EVAL_STATEMENT, intentos=intentos)
    if not res.get('success'):
        return None
    try:
        return json.loads(eval(res['result']))
    except Exception:
        return None


tmax = float(sys.argv[1])
solo = sys.argv[2:]
pie = una("str(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world())", R.MODE_EVAL_STATEMENT)
if 'None' not in str(pie.get('result')):
    print('HAY UN PIE EN MARCHA: no lanzo pruebas (%s)' % pie.get('result')); sys.exit(3)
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
res = una('C:/LostHorizon/lh-gasp/tools/unreal/pruebas.py', R.MODE_EXEC_FILE)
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
    time.sleep(8)
    if ventana.asegurar() == 'restaurada':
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
RES = "__import__('json').dumps([[r[0], r[1], bool(r[2]), str(r[3])[:300]] for r in getattr(__import__('builtins'), '_tarsis_pruebas', {}).get('resultados', [])])"
r = ev(RES) or []
ok = sum(1 for x in r if x[2])
print('---- %d de %d pasan' % (ok, len(r)))
for x in r:
    if not x[2]:
        print(('FALLA  %-14s %s  [%s]' % (x[0], x[1], x[3])).encode('ascii', 'replace').decode())
if '-v' in os.environ.get('LH_VERBOSO', ''):
    for x in r:
        print(('%s  %-14s %s' % ('ok ' if x[2] else 'NO ', x[0], x[1])).encode('ascii', 'replace').decode())
# las partidas, como estaban
time.sleep(1)
for f in glob.glob(os.path.join(BACK, '*.sav')):
    shutil.copy2(f, SAVES)
print('partidas repuestas')
