"""Cierra el editor de PruebaLumen (si no hay PIE), opcionalmente copia las fuentes y compila, y lo vuelve a abrir.
uso: py ciclo.py [--build <log>] [--mision] [--no-abrir]
  --build <log>  copia unreal/Source/Tarsis al proyecto y lanza Build.bat (salida en <log>)
  --mision       antes de cerrar, pasa tools/unreal/mision.py (vuelca mision1.json y guarda el nivel)
"""
import sys, time, subprocess, os, glob, shutil
sys.path.insert(0, r'C:\Users\ancup\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python')
import remote_execution as R

REPO = r'C:\LostHorizon\lh-gasp'
PROY = r'C:\PruebaLumen\PruebaLumen'
UE = r'C:\Users\ancup\Epic Games\UE_5.8'


def una(code, mode, intentos=4):
    err = None
    for _ in range(intentos):
        r = R.RemoteExecution()
        try:
            r.start()
            for _ in range(24):
                if r.remote_nodes:
                    break
                time.sleep(0.25)
            if not r.remote_nodes:
                raise RuntimeError('sin editor')
            r.open_command_connection(r.remote_nodes[0]['node_id'])
            return r.run_command(code, unattended=True, exec_mode=mode)
        except Exception as e:
            err = e
            time.sleep(2)
        finally:
            try:
                r.stop()
            except Exception:
                pass
    return {'success': False, 'result': 'sin conexion: %s' % err, 'output': []}


def vivo():
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq UnrealEditor.exe', '/NH'], capture_output=True, text=True).stdout
    return 'UnrealEditor.exe' in out


def esperar_listo(tmax=480.0):
    t0 = time.time()
    while time.time() - t0 < tmax:
        res = una("str(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name())", R.MODE_EVAL_STATEMENT, intentos=1)
        if res.get('success') and 'Tarsis' in str(res.get('result')):
            print('editor listo en %.0f s' % (time.time() - t0), flush=True)
            return True
        time.sleep(5)
    print('EL EDITOR NO CONTESTA tras %.0f s' % tmax, flush=True)
    return False


args = sys.argv[1:]
# las sombras (sombra.py) tienen cogidos los binarios y el contenido: fuera antes de compilar o de abrir el editor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sombra
sombra.cerrar()
if vivo():
    res = una("str(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world())", R.MODE_EVAL_STATEMENT)
    if not res.get('success'):
        print('no puedo preguntar al editor:', res.get('result')); sys.exit(2)
    if 'None' not in str(res.get('result')):
        print('HAY UN PIE EN MARCHA: no cierro el editor (%s)' % res.get('result')); sys.exit(3)
    if '--mision' in args:
        res = una(os.path.join(REPO, 'tools', 'unreal', 'mision.py').replace('\\', '/'), R.MODE_EXEC_FILE)
        for o in res.get('output', []):
            print(o.get('output', '').rstrip().encode('ascii', 'replace').decode())
        if not res.get('success'):
            print('mision.py ha fallado:', res.get('result')); sys.exit(4)
        time.sleep(2)
    sucio = una("str([p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()] + [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()])", R.MODE_EVAL_STATEMENT)
    print('sin guardar:', sucio.get('result'), flush=True)
    una("import unreal\nunreal.SystemLibrary.quit_editor()", R.MODE_EXEC_FILE, intentos=1)
    t0 = time.time()
    while vivo() and time.time() - t0 < 120:
        time.sleep(2)
    if vivo():
        print('EL EDITOR NO SE CIERRA (puede haber un cuadro abierto)'); sys.exit(5)
    print('editor cerrado en %.0f s' % (time.time() - t0), flush=True)
    time.sleep(3)

if '--build' in args:
    log = args[args.index('--build') + 1]
    src = os.path.join(REPO, 'unreal', 'Source', 'Tarsis')
    dst = os.path.join(PROY, 'Source', 'PruebaLumen', 'Tarsis')
    n = 0
    for f in glob.glob(os.path.join(src, '*')):
        if f.endswith(('.cpp', '.h', '.inl')):
            shutil.copy2(f, dst); n += 1
    print('fuentes copiadas:', n, flush=True)
    t0 = time.time()
    with open(log, 'w', encoding='utf-8', errors='replace') as fh:
        rc = subprocess.run([os.path.join(UE, 'Engine', 'Build', 'BatchFiles', 'Build.bat'), 'PruebaLumenEditor', 'Win64', 'Development',
                             '-Project=' + os.path.join(PROY, 'PruebaLumen.uproject'), '-WaitMutex', '-NoHotReloadFromIDE'], stdout=fh, stderr=subprocess.STDOUT).returncode
    print('Build.bat: %d (%.0f s)' % (rc, time.time() - t0), flush=True)
    txt = open(log, encoding='utf-8', errors='replace').read()
    for ln in txt.splitlines():
        if ' error ' in ln or 'error C' in ln or 'error LNK' in ln or 'Result:' in ln:
            print(ln[:400])
    if rc != 0:
        sys.exit(6)

if '--no-abrir' not in args:
    out = subprocess.run(['powershell', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(REPO, 'tools', 'unreal', 'abrir_editor.ps1')], capture_output=True, text=True).stdout
    print(out.strip(), flush=True)
    if not esperar_listo():
        sys.exit(7)
