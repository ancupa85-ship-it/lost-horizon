"""Lanza un guion de Python en el editor abierto (ejecución remota), espera a que acabe y enseña lo que deja.
Guarda y repone las partidas de Saved/SaveGames: casi todo lo que abre un PIE escribe puntos de control o el parte.

uso: py guion.py <var> <tmax_s> <ruta.py> [--set nombre=<json>]... [--sin-partidas] [--pie-ok]
  <var>       nombre de la variable de builtins en la que el guion deja su estado (un dict con «estado», que acaba en
              «terminado...» o «error...»; lo demás del dict se enseña al final). «-» si el guion no deja nada: no se espera.
  --set       pone builtins.<nombre> antes de lanzar (el valor, en JSON: listas, números, cadenas entre comillas)
  --pie-ok    no se niega a lanzar si ya hay un PIE en marcha
Cada orden abre su propia conexión: el PIE corta las conexiones largas.
"""
import sys, time, json, os, glob, shutil
sys.path.insert(0, os.path.join('C:' + os.sep, 'Users', 'ancup', 'Epic Games', 'UE_5.8', 'Engine', 'Plugins', 'Experimental', 'PythonScriptPlugin', 'Content', 'Python'))
import remote_execution as R
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ventana   # minimizado, el editor va a 3 fps: las capturas tardan diez veces mas y los recorridos miden mal

SAVES = os.path.join('C:' + os.sep, 'PruebaLumen', 'PruebaLumen', 'Saved', 'SaveGames')
BACK = os.path.join('C:' + os.sep, 'LostHorizon', 'savegames_backup', 'run_guion')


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


def mostrar(res):
    for o in res.get('output', []):
        s = o.get('output', '').rstrip()
        if s:
            print(s.encode('ascii', 'replace').decode())
    if not res.get('success'):
        print('FALLO:', str(res.get('result')).encode('ascii', 'replace').decode())


def ev(expr, intentos=3):
    res = una(expr, R.MODE_EVAL_STATEMENT, intentos=intentos)
    if not res.get('success'):
        return None
    try:
        return json.loads(eval(res['result']))
    except Exception:
        return None


def main():
    args = sys.argv[1:]
    pon, resto, i = [], [], 0
    while i < len(args):
        if args[i] == '--set':
            pon.append(args[i + 1]); i += 2
        else:
            resto.append(args[i]); i += 1
    sin_partidas = '--sin-partidas' in resto
    pie_ok = '--pie-ok' in resto
    resto = [a for a in resto if a not in ('--sin-partidas', '--pie-ok')]
    var, tmax, ruta = resto[0], float(resto[1]), resto[2].replace('\\', '/')
    if not pie_ok:
        pie = una("str(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world())", R.MODE_EVAL_STATEMENT)
        if not pie.get('success'):
            print('no puedo preguntar al editor:', pie.get('result')); return 2
        if 'None' not in str(pie.get('result')):
            print('HAY UN PIE EN MARCHA: no lanzo nada (%s)' % pie.get('result')); return 3
    vent = ventana.asegurar()
    if vent != 'a la vista':
        print('ventana del editor: %s (minimizada va a 3 fps; queda detras de las demas, sin el foco)' % vent, flush=True)
    if not sin_partidas:
        os.makedirs(BACK, exist_ok=True)
        for f in glob.glob(os.path.join(BACK, '*.sav')):
            os.remove(f)
        for f in glob.glob(os.path.join(SAVES, '*.sav')):
            shutil.copy2(f, BACK)
    pre = "import builtins, json\n"
    if var != '-':
        pre += "if hasattr(builtins, %r): delattr(builtins, %r)\n" % (var, var)
    for p in pon:
        k, v = p.split('=', 1)
        pre += "setattr(builtins, %r, json.loads(%r))\n" % (k, v)
    mostrar(una(pre, R.MODE_EXEC_FILE))
    mostrar(una(ruta, R.MODE_EXEC_FILE))
    rc = 0
    if var != '-':
        t0, ult, fin = time.time(), None, False
        EST = ("__import__('json').dumps((lambda d: {'estado': str(d.get('estado')), 'paso': str(d.get('paso', d.get('prueba', '')))})"
               "(getattr(__import__('builtins'), %r, {})))" % var)
        while time.time() - t0 < tmax:
            time.sleep(5)
            if ventana.asegurar() == 'restaurada':
                print('%5.0fs la ventana del editor estaba minimizada (3 fps): restaurada, sin traerla al frente' % (time.time() - t0), flush=True)
            v = ev(EST, intentos=2)
            if not v:
                continue
            if v != ult:
                print(('%5.0fs %s' % (time.time() - t0, v)).encode('ascii', 'replace').decode(), flush=True)
                ult = v
            if str(v.get('estado', '')).startswith(('terminado', 'error')):
                fin = True
                rc = 0 if v['estado'].startswith('terminado') else 1
                break
        if not fin:
            print('TIEMPO AGOTADO'); rc = 4
        TODO = ("__import__('json').dumps({k: (v if isinstance(v, (int, float, str, bool, list, dict, type(None))) else str(v)) for k, v in "
                "getattr(__import__('builtins'), %r, {}).items() if k not in ('gen', 'h', 'espera')}, default=str)" % var)
        d = ev(TODO) or {}
        for k, v in d.items():
            if isinstance(v, list):
                print('%s:' % k)
                for x in v:
                    print(('   %s' % (x,)).encode('ascii', 'replace').decode())
            else:
                print(('%s: %s' % (k, v)).encode('ascii', 'replace').decode())
    if not sin_partidas:
        time.sleep(1)
        for f in glob.glob(os.path.join(BACK, '*.sav')):
            shutil.copy2(f, SAVES)
        print('partidas repuestas')
    return rc


if __name__ == '__main__':
    sys.exit(main())
