"""Lanza un guion en el editor abierto por ejecución remota y espera a que su estado (builtins.<var>['estado']) termine.
uso: py ue_run.py <var|-> <timeout_s> <ruta.py> [args...]
     py ue_run.py --eval "<expresión>"   /   py ue_run.py --exec "<código>"
Cada orden abre su propia conexión (el PIE corta las conexiones largas).
"""
import sys, time, json
sys.path.insert(0, r'C:\Users\ancup\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python')
import remote_execution as R


def una(code, mode, intentos=6):
    for k in range(intentos):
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
    return {'success': False, 'result': 'sin conexión: %s' % err, 'output': []}


def mostrar(res):
    for o in res.get('output', []):
        s = o.get('output', '').rstrip()
        if s:
            print(s)
    if not res.get('success'):
        print('FALLO:', res.get('result'))


if sys.argv[1] == '--eval':
    res = una(sys.argv[2], R.MODE_EVAL_STATEMENT); mostrar(res); print(res.get('result'))
elif sys.argv[1] == '--exec':
    mostrar(una(sys.argv[2], R.MODE_EXEC_FILE))
else:
    var, tmax = sys.argv[1], float(sys.argv[2])
    cmd = ' '.join('"%s"' % a if ' ' in a else a for a in sys.argv[3:])
    if var != '-':
        mostrar(una('import builtins\nif hasattr(builtins, %r): delattr(builtins, %r)' % (var, var), R.MODE_EXEC_FILE))
    mostrar(una(cmd, R.MODE_EXEC_FILE))
    if var == '-':
        sys.exit(0)
    t0, ult = time.time(), None
    expr = ("__import__('json').dumps((lambda d: {'estado': str(d.get('estado')), 'prueba': str(d.get('prueba', ''))})"
            "(getattr(__import__('builtins'), %r, {})))" % var)
    while time.time() - t0 < tmax:
        time.sleep(10)
        res = una(expr, R.MODE_EVAL_STATEMENT, intentos=2)
        try:
            v = json.loads(eval(res['result']))
        except Exception:
            continue
        if v != ult:
            print('%5.0fs %s' % (time.time() - t0, v), flush=True)
            ult = v
        if v.get('estado', '').startswith(('terminado', 'error')):
            break
    else:
        print('TIEMPO AGOTADO')
