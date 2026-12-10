# -*- coding: utf-8 -*-
r"""La base de compilación para clangd (compile_commands.json), para que entienda el C++ de Unreal del módulo Tarsis:
ir a la definición, quién llama a qué, tipos al pasar por encima y errores sin compilar.

Qué hace:
  1. Le pide a UnrealBuildTool la base (-mode=GenerateClangDatabase, PruebaLumenEditor Win64 Development).
  2. Guarda aparte, en C:\LostHorizon\clangd, las opciones de clang que UBT deja en el Intermediate del proyecto
     (PruebaLumen.Shared.rsp y Definitions.h): la siguiente compilación de verdad, que es con MSVC, las pisa.
  3. Escribe C:\LostHorizon\compile_commands.json con una entrada por cada .cpp de unreal/Source/Tarsis de ESTE árbol
     de trabajo. clangd busca ese archivo subiendo carpetas desde el fuente, así que ahí vale para todos los árboles
     de trabajo que cuelgan de C:\LostHorizon (para los fuentes de otro árbol usa las opciones del que se llame
     igual), y queda fuera de git sin tocar nada. Su índice lo guarda en C:\LostHorizon\.cache.

La primera vez clangd indexa los 51 fuentes en segundo plano: unos minutos y varios GB de memoria. Mejor con el editor
cerrado. Luego solo repasa lo que cambia.

Ojo: el paso 1 cambia las opciones guardadas en el Intermediate, y la siguiente compilación recompila el módulo entero
(un minuto largo, una vez). Por eso se lanza con el editor cerrado y, al acabar, conviene compilar:
    py tools/unreal/remoto/ciclo.py --build <registro> --no-abrir

Hay que repetirlo cuando se añade un .cpp o cambia el .Build.cs; para lo demás la base sigue valiendo. Los
.generated.h salen de la última compilación del proyecto: un UPROPERTY recién escrito no lo ve hasta compilar.

uso: py tools/unreal/clangd_base.py
"""
import glob, json, os, shutil, subprocess, sys

UE = r'C:\Users\ancup\Epic Games\UE_5.8'
PROYECTO = r'C:\PruebaLumen\PruebaLumen'
RAIZ = r'C:\LostHorizon'
APARTE = os.path.join(RAIZ, 'clangd')
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INTER = os.path.join(PROYECTO, r'Intermediate\Build\Win64\x64\UnrealEditor\Development\PruebaLumen')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if 'UnrealEditor.exe' in subprocess.run('tasklist', capture_output=True, text=True, shell=True).stdout:
        print('El editor está abierto: ciérralo antes (py tools/unreal/remoto/ciclo.py lo hace si no hay partida).')
        return 1
    os.makedirs(os.path.join(APARTE, 'ubt'), exist_ok=True)
    ubt = os.path.join(UE, r'Engine\Binaries\DotNET\UnrealBuildTool\UnrealBuildTool.exe')
    r = subprocess.run([ubt, '-mode=GenerateClangDatabase', '-project=' + os.path.join(PROYECTO, 'PruebaLumen.uproject'),
                        'PruebaLumenEditor', 'Win64', 'Development', '-OutputDir=' + os.path.join(APARTE, 'ubt')],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    open(os.path.join(APARTE, 'ubt', 'ubt.txt'), 'w', encoding='utf-8').write(r.stdout + r.stderr)
    if r.returncode != 0:
        print('UnrealBuildTool ha fallado; el registro está en', os.path.join(APARTE, 'ubt', 'ubt.txt'))
        return 1
    shutil.copyfile(os.path.join(INTER, 'Definitions.h'), os.path.join(APARTE, 'Definitions.h'))
    # sin -Werror: los avisos que solo da clang (el juego se compila con MSVC) se quedan en avisos
    opciones = [l for l in open(os.path.join(INTER, 'PruebaLumen.Shared.rsp'), encoding='utf-8') if l.strip() != '-Werror']
    open(os.path.join(APARTE, 'PruebaLumen.Shared.rsp'), 'w', encoding='utf-8').writelines(opciones)
    base = json.load(open(os.path.join(APARTE, 'ubt', 'compile_commands.json'), encoding='utf-8'))
    barra = lambda p: p.replace('\\', '/')
    orden = ('"C:/Program Files/LLVM/bin/clang-cl.exe" @"%s" /FI"%s" /nologo /TP /GR- /std:c++20 /wd5054 "%%s"'
             % (barra(os.path.join(APARTE, 'PruebaLumen.Shared.rsp')), barra(os.path.join(APARTE, 'Definitions.h'))))
    # solo los fuentes del repo: la copia del proyecto es lo mismo dos veces, y clangd gasta memoria por cada uno al
    # hacer su índice (llegó a 14 GB con los dos juegos de fuentes)
    propias = [barra(p) for p in sorted(glob.glob(os.path.join(REPO, 'unreal', 'Source', 'Tarsis', '*.cpp')))]
    salida = [{'file': f, 'directory': base[0]['directory'], 'command': orden % f} for f in propias]
    destino = os.path.join(RAIZ, 'compile_commands.json')
    json.dump(salida, open(destino, 'w', encoding='utf-8'), indent=1)
    print('%s: %d fuentes de %s' % (destino, len(salida), barra(REPO)))
    print('Ahora compila una vez para dejar el Intermediate como estaba: py tools/unreal/remoto/ciclo.py --build <registro> --no-abrir')
    return 0


if __name__ == '__main__':
    sys.exit(main())
