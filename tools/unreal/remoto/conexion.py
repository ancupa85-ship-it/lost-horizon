"""La conexión con el editor por la ejecución remota de Python, para los guiones de esta carpeta.

Hay dos clases de editor y cada uno escucha en su puerto:
  - el de siempre, con ventana, donde se monta y se mira (puerto 6766);
  - las «sombras» (sombra.py): el mismo editor sin ventana, sin gráfica y sin sonido, con el reloj a paso fijo, que
    solo sirven para pasar pruebas de lógica deprisa y no tocan la tarjeta ni las partidas de Andres. La sombra N
    escucha en el puerto 6767+N.
A cuál se habla lo dice el argumento «editor» ('sombra0', 'sombra1'...) o, si no se da, la variable LH_EDITOR
(«sombra» a secas es la 0); sin nada, el editor con ventana."""
import os, sys, time
sys.path.insert(0, r'C:\Users\ancup\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python')
import remote_execution as R

PUERTO_SOMBRA = 6767


def cual(editor=None):
    """El número de sombra a la que se habla, o None si es el editor con ventana."""
    e = editor if editor is not None else os.environ.get('LH_EDITOR', '')
    if not e.startswith('sombra'):
        return None
    return int(e[6:] or 0)


def es_sombra():
    return cual() is not None


def _config(editor=None):
    c = R.RemoteExecutionConfig()
    n = cual(editor)
    if n is not None:
        c.multicast_group_endpoint = ('239.0.0.1', PUERTO_SOMBRA + n)
        c.command_endpoint = ('127.0.0.1', 6787 + n)      # otro puerto de órdenes: así se habla con varias a la vez
    return c


def una(code, mode=None, intentos=6, espera=3.0, busca=40, editor=None):
    """Una orden al editor, con su propia conexión (el PIE corta las largas). Devuelve el dict de remote_execution."""
    mode = mode or R.MODE_EXEC_FILE
    err = None
    for _ in range(intentos):
        r = R.RemoteExecution(_config(editor))
        try:
            r.start()
            for _ in range(busca):
                if r.remote_nodes:
                    break
                time.sleep(0.25)
            if not r.remote_nodes:
                raise RuntimeError('sin editor')
            r.open_command_connection(r.remote_nodes[0]['node_id'])
            return r.run_command(code, unattended=True, exec_mode=mode)
        except Exception as e:
            err = e
            time.sleep(espera)
        finally:
            try:
                r.stop()
            except Exception:
                pass
    return {'success': False, 'result': 'sin conexion: %s' % err, 'output': []}


def evaluar(expr, intentos=3, editor=None):
    """El valor de una expresión del editor que devuelve un json en texto; None si no contesta."""
    import json
    res = una(expr, R.MODE_EVAL_STATEMENT, intentos=intentos, editor=editor)
    if not res.get('success'):
        return None
    try:
        return json.loads(eval(res['result']))
    except Exception:
        return None
