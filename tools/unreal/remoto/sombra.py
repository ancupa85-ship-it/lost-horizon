"""El «editor sombra»: el editor de Unreal sin ventana, sin gráfica y sin sonido, para pasar pruebas de lógica deprisa.

    py tools/unreal/remoto/sombra.py abrir [n]    abre n sombras (1 si no se dice) y espera a que contesten
    py tools/unreal/remoto/sombra.py cerrar       las cierra todas
    py tools/unreal/remoto/sombra.py estado       cuántas hay y si contestan

Qué es: UnrealEditor-Cmd.exe con -nullrhi (no toca la tarjeta gráfica: se puede usar mientras Andres juega), -nosound,
el reloj a paso fijo (-UseFixedTimeStep: el juego corre tan deprisa como dé el procesador, no a tiempo real) y su propia
carpeta de guardado (Saved_sombraN: no toca las partidas de Andres). Arranca en unos 50 s y ocupa unos 7 GB de memoria
cada una. La sombra N escucha la ejecución remota de Python en el puerto 6767+N (conexion.py, LH_EDITOR=sombraN).

Lo que NO vale en la sombra: nada que haya que ver u oír (capturas, luz medida en pantalla, lo que suena). Esas pruebas
están apuntadas en repaso.py y se pasan en el editor de siempre.

Regla: la sombra y el editor con ventana no conviven. Los dos dejan cogidos los archivos del contenido que tienen
cargados, y con la sombra abierta el editor con ventana no podría guardar el nivel. Por eso «abrir» se niega si el
editor con ventana está abierto, y ciclo.py y abrir_editor.ps1 cierran las sombras antes de abrirlo.
"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

UE = os.environ.get('LH_UE', r'C:\Users\ancup\Epic Games\UE_5.8')
PROY = os.environ.get('LH_PROYECTO', r'C:\PruebaLumen\PruebaLumen')
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
REGISTROS = r'C:\LostHorizon\registros'
MAPA = '/Game/Tarsis/Mapas/Tarsis'
MAXIMO = 4          # a 7 GB cada una, en este PC (31 GB) no caben más con holgura


def _ps(orden, tmax=60):
    return subprocess.run(['powershell', '-NoProfile', '-Command', orden], capture_output=True, text=True, timeout=tmax).stdout.strip()


def vivas():
    """{n: pid} de las sombras abiertas (se reconocen por su carpeta de guardado en la línea de órdenes)."""
    out = _ps("Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor-Cmd.exe'\" | ForEach-Object { '{0}|{1}' -f $_.ProcessId, $_.CommandLine }")
    v = {}
    for ln in out.splitlines():
        pid, _, cmd = ln.partition('|')
        if '-saveddirsuffix=sombra' in cmd:
            v[int(cmd.split('-saveddirsuffix=sombra')[1].split()[0].strip('"'))] = int(pid)
    return v


def editor_con_ventana():
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq UnrealEditor.exe', '/NH'], capture_output=True, text=True).stdout
    return 'UnrealEditor.exe' in out


def _contesta(n):
    import conexion
    r = conexion.una("str(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name())",
                     conexion.R.MODE_EVAL_STATEMENT, intentos=1, busca=12, editor='sombra%d' % n)
    return bool(r.get('success')) and 'Tarsis' in str(r.get('result'))


def abrir(n=1, tmax=240.0):
    """Deja abiertas y contestando las sombras 0..n-1. Devuelve las que contestan."""
    n = max(1, min(int(n), MAXIMO))
    if editor_con_ventana():
        print('El editor con ventana está abierto: no abro la sombra (no conviven; ciérralo con ciclo.py --no-abrir).')
        return []
    ya = vivas()
    faltan = [i for i in range(n) if i not in ya]
    if faltan:
        # ZenServer listo antes de lanzar nada: si no, el editor se queda en un cuadro de espera que aquí nadie ve
        print(_ps("& '%s' -SoloZen" % os.path.join(REPO, 'tools', 'unreal', 'abrir_editor.ps1'), tmax=240), flush=True)
        os.makedirs(REGISTROS, exist_ok=True)
    for i in faltan:
        args = ['"%s"' % os.path.join(PROY, 'PruebaLumen.uproject'), MAPA, '-nullrhi', '-nosound', '-unattended', '-nosplash', '-nopause',
                '-saveddirsuffix=sombra%d' % i] + ([] if os.environ.get('LH_SOMBRA_REAL') else ['-UseFixedTimeStep', '-FPS=60']) + [
                '"-ini:Engine:[/Script/PythonScriptPlugin.PythonScriptPluginSettings]:RemoteExecutionMulticastGroupEndpoint=239.0.0.1:%d"' % (6767 + i),
                '-abslog=%s' % os.path.join(REGISTROS, 'sombra%d.log' % i)]
        args = [x for x in args if x]
        lista = ','.join("'%s'" % a.replace("'", "''") for a in args)
        _ps("Start-Process -WindowStyle Hidden -FilePath '%s' -ArgumentList %s" % (os.path.join(UE, 'Engine', 'Binaries', 'Win64', 'UnrealEditor-Cmd.exe'), lista))
    t0, listas = time.time(), []
    while time.time() - t0 < tmax:
        listas = [i for i in range(n) if _contesta(i)]
        if len(listas) == n:
            break
        if faltan and not set(faltan) & set(vivas()) - set(listas) and time.time() - t0 > 20:
            break       # alguna se ha caído al arrancar: no se espera más
        time.sleep(3)
    print('sombras listas: %s de %d en %.0f s' % (listas, n, time.time() - t0), flush=True)
    return listas


def cerrar(tmax=60.0):
    import conexion
    v = vivas()
    for i in v:
        conexion.una("import unreal\nw = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\n"
                     "if w: unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()\n"
                     "unreal.SystemLibrary.quit_editor()", intentos=1, busca=12, editor='sombra%d' % i)
    t0 = time.time()
    while vivas() and time.time() - t0 < tmax:
        time.sleep(2)
    for i, pid in vivas().items():      # la que no se ha ido por las buenas (no guarda nada: no se pierde nada)
        subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True)
    if v:
        print('sombras cerradas: %s (%.0f s)' % (sorted(v), time.time() - t0), flush=True)
    return sorted(v)


if __name__ == '__main__':
    orden = sys.argv[1] if len(sys.argv) > 1 else 'estado'
    if orden == 'abrir':
        sys.exit(0 if abrir(sys.argv[2] if len(sys.argv) > 2 else 1) else 1)
    elif orden == 'cerrar':
        cerrar()
    else:
        v = vivas()
        print('sombras abiertas: %s' % ({i: ('contesta' if _contesta(i) else 'no contesta') for i in sorted(v)} or 'ninguna'))
        print('editor con ventana: %s' % ('abierto' if editor_con_ventana() else 'cerrado'))
