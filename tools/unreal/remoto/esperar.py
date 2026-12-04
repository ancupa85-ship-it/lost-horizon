"""Espera a que el editor de PruebaLumen conteste por ejecucion remota con el nivel Tarsis cargado.
uso: py esperar.py [segundos_max]"""
import sys, time, subprocess, os
sys.path.insert(0, r'C:\Users\ancup\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python')
import remote_execution as R

tmax = float(sys.argv[1]) if len(sys.argv) > 1 else 420.0
EXPR = "str(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name())"
t0 = time.time()
ult = ''
while time.time() - t0 < tmax:
    r = R.RemoteExecution()
    try:
        r.start()
        for _ in range(20):
            if r.remote_nodes:
                break
            time.sleep(0.25)
        if r.remote_nodes:
            r.open_command_connection(r.remote_nodes[0]['node_id'])
            res = r.run_command(EXPR, unattended=True, exec_mode=R.MODE_EVAL_STATEMENT)
            ult = str(res.get('result'))
            if res.get('success') and 'Tarsis' in ult:
                print('editor listo en %.0f s: %s' % (time.time() - t0, ult))
                sys.exit(0)
    except Exception as e:
        ult = repr(e)
    finally:
        try:
            r.stop()
        except Exception:
            pass
    time.sleep(5)
print('TIEMPO AGOTADO (%.0f s): %s' % (time.time() - t0, ult))
sys.exit(1)
