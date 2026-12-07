"""El repaso corto: mira qué ha cambiado (git diff) y pasa solo las familias de pruebas a las que les toca.

    py tools/unreal/remoto/repaso.py                 lo cambiado desde el último repaso que pasó entero
    py tools/unreal/remoto/repaso.py --desde <ref>   lo cambiado desde ese commit o rama
    py tools/unreal/remoto/repaso.py --lista         solo dice qué pasaría y por qué (no abre nada)
    py tools/unreal/remoto/repaso.py --todas         la batería entera (para el cierre cada 3 o 4 tandas)
    py tools/unreal/remoto/repaso.py prologo perro   esas familias y ya
    py tools/unreal/remoto/repaso.py --ventana       en el editor con ventana (abierto), lo que la sombra dejó sin mirar
    py tools/unreal/remoto/repaso.py --mision        vuelca mision1.json en el nivel desde una sombra (sin abrir el editor)
    opciones: --sombras N (cuántos editores sombra a la vez; si no, los que hagan falta, hasta 3)
              --ventana con nombres de pruebas o con --todas: esas, en el editor con ventana

Cómo elige (la explicación larga, en docs/flujo-de-trabajo.md):
  - de cada .cpp cambiado saca qué funciones se han tocado (los trozos del diff contra dónde empieza cada función) y
    busca qué pruebas llaman a esas funciones (las pruebas usan las funciones del Director y de los guardias por su
    nombre de Python: KnockOut -> knock_out). El mapa no se escribe a mano: sale de leer pruebas.py y las fuentes;
  - si lo tocado es de dentro (un Tick, una función que ninguna prueba llama), pasan todas las pruebas que usan algo
    de ese archivo, más las que se llaman como él y las de EXTRA;
  - mision1.json: las pruebas que nombran las claves tocadas; pruebas.py: las pruebas tocadas y las que usan los
    ayudantes tocados; un .h solo, la familia de arranque (si compila, la lógica está en los .cpp);
  - lo que no es lógica (montajes de Python, arte, sonido) no pasa pruebas: lo dice para mirarlo en el editor.
Las pruebas van en editores sombra (sombra.py: sin ventana ni gráfica), repartidas entre varios a la vez. Las
comprobaciones que necesitan imagen, sonido o tiempo real (SOLO_VENTANA, en pruebas.py) allí quedan «sin mirar»: se
apuntan en registros/repaso_pendientes.json y «repaso.py --ventana» las pasa en el editor con ventana cuando toque
abrirlo (al mirar el arte, o en el cierre).
"""
import ast, collections, fnmatch, glob, json, math, os, re, subprocess, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
REPO = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
FUENTES = os.path.join(REPO, 'unreal', 'Source', 'Tarsis')
PRUEBAS_PY = os.path.join(REPO, 'tools', 'unreal', 'pruebas.py')
REGISTROS = r'C:\LostHorizon\registros'
MARCA = os.path.join(REGISTROS, 'repaso_marca.txt')          # el commit del último repaso que pasó entero
TIEMPOS = os.path.join(REGISTROS, 'pruebas_tiempos.json')    # lo que tardó cada prueba la última vez, por clase de editor

ARRANQUE = ['datos']        # la familia que se pasa siempre que hay algo de código: arranca, carga los datos, empieza
# Lo troncal: una función que usan más de TRONCAL pruebas (Interact, PressKey...) o las tripas de un archivo del que
# cuelga medio juego no eligen «todas» (para eso está la batería entera del cierre), sino este muestrario de lo básico.
TRONCAL = 20
NUCLEO = ['datos', 'guardias', 'captura', 'dardos', 'cuerpo', 'puertas', 'codec', 'interfaz']
PENDIENTES = os.path.join(REGISTROS, 'repaso_pendientes.json')   # lo que la sombra dejó sin mirar: {prueba: [comprobaciones]}
# Archivos cuyo efecto no se ve por las funciones que llaman las pruebas (pintan, o los mueve otro): a mano.
EXTRA = {
    'TarsisHUD*.cpp': ['interfaz', 'mapa_pestanas', 'menu', 'opciones', 'controles', 'codec'],
    'TarsisHUD.h': ['interfaz'],
    'TarsisGasp*': ['correr', 'tercera', 'controles', 'cobertura'],
    'TarsisPies.*': ['correr'],
    'TarsisIntro.cpp': ['intro'],
    'TarsisEquipo.cpp': ['equipo'],
    'TarsisPeligro.cpp': ['pulso', 'interfaz'],
    'TarsisSave.*': ['punto_control', 'prologo_mision'],
    'TarsisGuard.h': ['guardias'],
}
# Lo que no es lógica: no pasa pruebas, se mira (ruta automática o capturas, solo de lo tocado y 8 capturas como mucho).
MIRAR = {
    'tools/unreal/atrezo*.py': 'atrezo: recorrido de la zona tocada', 'tools/unreal/luces*.py': 'luz: capturas de noche de la zona',
    'tools/unreal/montar_base.py': 'base: recorrido entero', 'tools/unreal/sonidos.py': 'sonido: prueba de zona y música en el editor con ventana',
    'tools/unreal/recorrido.py': 'rutas: la ruta tocada', 'assets/unreal/*.glb': 'malla nueva: captura del sitio',
    'unreal/Source/Tarsis/TarsisCapturaEscena.cpp': 'capturas: una de prueba',
}


QUIETOS = ['assets/unreal/base.glb', 'assets/unreal/personas/*_v2.glb', 'assets/unreal/sonidos/*.wav']


def git(*a):
    return subprocess.run(['git', '-C', REPO] + list(a), capture_output=True, text=True, encoding='utf-8', errors='replace').stdout


def serpiente(s):
    """KnockOut -> knock_out, bPrologue -> prologue: el nombre con que Python ve lo de C++."""
    s = re.sub(r'^b(?=[A-Z])', '', s)
    return re.sub(r'(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])', '_', s).lower()


# ---------------------------------------------------------------- el mapa, leído de las fuentes

class Mapa:
    def __init__(self):
        self.src = open(PRUEBAS_PY, encoding='utf-8').read()
        arbol = ast.parse(self.src)
        self.funcs = {n.name: n for n in arbol.body if isinstance(n, ast.FunctionDef)}
        self.familias = []
        for n in arbol.body:
            if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'FAMILIAS':
                self.familias = [[e.id[7:] for e in f.elts] for f in n.value.elts]
        self.de_familia = {p: i for i, f in enumerate(self.familias) for p in f}
        self.pruebas = [p for f in self.familias for p in f]
        directo = {}
        for k, n in self.funcs.items():
            nombres, llama = set(), set()
            for x in ast.walk(n):
                if isinstance(x, ast.Attribute):
                    nombres.add(x.attr)
                elif isinstance(x, ast.Constant) and isinstance(x.value, str) and re.fullmatch(r'[a-z][a-z0-9_]{2,40}', x.value):
                    nombres.add(x.value)
                elif isinstance(x, ast.Name) and x.id in self.funcs:
                    llama.add(x.id)
            directo[k] = (nombres, llama)
        self.directo = directo

        def todo(k, visto):
            if k in visto:
                return set()
            visto.add(k)
            n = set(directo[k][0])
            for c in directo[k][1]:
                if not c.startswith('prueba_'):
                    n |= todo(c, visto)
            return n
        self.usa = {p: todo('prueba_' + p, set()) for p in self.pruebas}
        self.cuenta = collections.Counter(n for p in self.pruebas for n in self.usa[p])
        # funciones de cada .cpp y en qué línea empieza cada una
        self.defs, self.lineas = {}, {}
        for f in glob.glob(os.path.join(FUENTES, '*.cpp')):
            b = os.path.basename(f)
            self.defs[b], self.lineas[b] = set(), []
            for i, ln in enumerate(open(f, encoding='utf-8', errors='replace').read().splitlines(), 1):
                m = re.match(r'[A-Za-z_][^;=]*?\b[AUF]Tarsis\w+::(\w+)\s*\(', ln)
                if m:
                    self.defs[b].add(serpiente(m.group(1)))
                    self.lineas[b].append((i, m.group(1)))

    def quien_usa(self, nombre):
        return [p for p in self.pruebas if nombre in self.usa[p]]

    def del_archivo(self, b):
        """Las pruebas que usan algo propio de ese archivo (no lo que usa casi todo el mundo), las que se llaman como
        él y las apuntadas a mano."""
        out = [p for p in self.pruebas if any(self.cuenta[n] <= 12 for n in self.defs.get(b, set()) & self.usa[p])]
        tema = b[6:].split('.')[0].lower()
        out += [p for p in self.pruebas if len(tema) > 3 and tema in p.replace('_', '')]
        for patron, lista in EXTRA.items():
            if fnmatch.fnmatch(b, patron):
                out += lista
        return sorted(set(p for p in out if p in self.de_familia))

    def funciones_tocadas(self, b, desde):
        """(tocadas, hay_de_dentro): las funciones del .cpp con líneas cambiadas, y si hay cambios fuera de toda función."""
        tocadas, dentro = set(), False
        for ln in git('diff', '-U0', desde, '--', 'unreal/Source/Tarsis/' + b).splitlines():
            m = re.match(r'@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', ln)
            if not m:
                continue
            a, n = int(m.group(1)), int(m.group(2) or 1)
            for linea in range(a, a + max(n, 1)):
                antes = [nom for i, nom in self.lineas.get(b, []) if i <= linea]
                if antes:
                    tocadas.add(antes[-1])
                else:
                    dentro = True
        return tocadas, dentro


def elegir(mapa, desde):
    """{prueba: [motivos]} y la lista de cosas que hay que mirar a ojo."""
    sale, mirar = collections.defaultdict(list), []
    archivos = [a for a in git('diff', '--name-only', desde).splitlines() if a.strip()]
    # lo nuevo sin commit, solo si es código; y fuera lo que vive cambiado en este PC y no va a git (QUIETOS)
    archivos += [a for a in git('ls-files', '--others', '--exclude-standard').splitlines() if a.endswith(('.cpp', '.h', '.inl', '.py'))]
    archivos = [a for a in archivos if not any(fnmatch.fnmatch(a, q) for q in QUIETOS)]
    codigo = False
    for a in sorted(set(archivos)):
        b = os.path.basename(a)
        if a.startswith('unreal/Source/Tarsis/') and b.endswith('.cpp'):
            codigo = True
            if b not in mapa.defs:
                continue        # borrado
            tocadas, dentro = mapa.funciones_tocadas(b, desde)
            if not tocadas and not dentro:       # archivo nuevo sin commit: entero
                dentro = True
            for fn in sorted(tocadas):
                usan = mapa.quien_usa(serpiente(fn))
                if len(usan) > TRONCAL:
                    for p in NUCLEO:
                        sale[p].append('%s: %s() es troncal' % (b, fn))
                elif usan:
                    for p in usan:
                        sale[p].append('%s: %s()' % (b, fn))
                else:
                    dentro = True
            if dentro:
                suyas = mapa.del_archivo(b)
                for p in (NUCLEO if len(suyas) > TRONCAL else suyas):
                    sale[p].append('%s (por dentro)' % b)
        elif a.startswith('unreal/Source/Tarsis/'):
            codigo = True
            for patron, lista in EXTRA.items():
                if fnmatch.fnmatch(b, patron):
                    for p in lista:
                        sale[p].append(b)
        elif a == 'assets/unreal/mision1.json':
            claves = set(re.findall(r'^[+-]\s*"([A-Za-z0-9_]+)"\s*:', git('diff', '-U0', desde, '--', a), re.M))
            sale['datos'].append('mision1.json')
            for p in mapa.pruebas:
                cuerpo = ast.get_source_segment(mapa.src, mapa.funcs['prueba_' + p]) or ''
                if any("'%s'" % c in cuerpo or '"%s"' % c in cuerpo for c in claves) or (p.startswith('prologo') and any(c.startswith('pro_') for c in claves)):
                    sale[p].append('mision1.json: textos')
        elif a == 'tools/unreal/pruebas.py':
            tocadas = set()
            for ln in git('diff', '-U0', desde, '--', a).splitlines():
                m = re.match(r'@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', ln)
                if m:
                    for linea in range(int(m.group(1)), int(m.group(1)) + max(int(m.group(2) or 1), 1)):
                        for k, n in mapa.funcs.items():
                            if n.lineno <= linea <= n.end_lineno:
                                tocadas.add(k)
            for k in tocadas:
                if k.startswith('prueba_'):
                    sale[k[7:]].append('pruebas.py: la prueba')
                elif not k.startswith('_'):
                    for p in mapa.pruebas:      # un ayudante: las que lo llaman (directa o indirectamente)
                        pend, visto = ['prueba_' + p], set()
                        while pend:
                            x = pend.pop()
                            if x in visto:
                                continue
                            visto.add(x)
                            pend += [c for c in mapa.directo[x][1] if not c.startswith('prueba_')]
                        if k in visto:
                            sale[p].append('pruebas.py: %s()' % k)
                else:
                    sale[ARRANQUE[0]].append('pruebas.py: el ejecutor')
        else:
            for patron, que in MIRAR.items():
                if fnmatch.fnmatch(a, patron):
                    mirar.append('%s -> %s' % (a, que))
    if codigo:
        for p in ARRANQUE:
            sale[p].append('arranque')
    return {p: m for p, m in sale.items() if p in mapa.de_familia}, mirar


# ---------------------------------------------------------------- pasar

def tiempos():
    try:
        return json.load(open(TIEMPOS, encoding='utf-8'))
    except Exception:
        return {}


def repartir(familias, n, tarda):
    """Las familias en n montones que tarden parecido (la más larga primero, al montón más corto)."""
    montones = [[0.0, []] for _ in range(n)]
    for f in sorted(familias, key=lambda f: -sum(tarda.get(p, 15.0) for p in f)):
        m = min(montones, key=lambda m: m[0])
        m[0] += sum(tarda.get(p, 15.0) for p in f) + 6.0      # y lo que tarda en abrirse cada partida
        m[1].append(f)
    return [m for m in montones if m[1]]


def pendientes():
    try:
        return json.load(open(PENDIENTES, encoding='utf-8'))
    except Exception:
        return {}


def pasar(mapa, pruebas, sombras=None, ventana=False):
    """Pasa las familias de esas pruebas, en sombras o (ventana) en el editor con ventana.
    Devuelve (resultados, sin mirar, segundos)."""
    import sombra
    t0 = time.time()
    fams = [mapa.familias[i] for i in sorted({mapa.de_familia[p] for p in pruebas})]
    T = tiempos()
    res, sin = [], []
    os.makedirs(REGISTROS, exist_ok=True)

    def lanzar(montones, editores, clase):
        procs = []
        for (_, fs), ed in zip(montones, editores):
            salida = os.path.join(REGISTROS, 'repaso_%s.json' % (ed or 'ventana'))
            if os.path.exists(salida):
                os.remove(salida)
            orden = [sys.executable, os.path.join(AQUI, 'pruebas_run.py')] + (['--' + ed] if ed else []) + ['--json', salida, '3600'] + [f[0] for f in fs]
            procs.append((subprocess.Popen(orden, stdout=open(os.path.join(REGISTROS, 'repaso_%s.txt' % (ed or 'ventana')), 'w'), stderr=subprocess.STDOUT), salida, fs))
        for p, salida, fs in procs:
            p.wait()
            try:
                d = json.load(open(salida, encoding='utf-8'))
            except Exception:
                d = {'error': 'sin salida', 'resultados': []}
            if d.get('error') or not d.get('acabada', False):
                res.append(['/'.join(f[0] for f in fs), 'el repaso no ha acabado: %s' % d.get('error', 'tiempo agotado'), False, salida])
            res.extend(d.get('resultados', []))
            sin.extend(d.get('sin_mirar', []))
            T.setdefault(clase, {}).update({k: v for k, v in d.get('tarda', {}).items() if not k.startswith('_') and k != 'textos'})

    if ventana:
        if not sombra.editor_con_ventana():
            res.append(['ventana', 'el editor con ventana no está abierto', False, 'ábrelo con ciclo.py'])
        else:
            lanzar([[0.0, fams]], [None], 'ventana')
    else:
        tarda = T.get('sombra', {})
        total = sum(tarda.get(p, 15.0) + 3.0 for f in fams for p in f)
        n = int(sombras) if sombras else max(1, min(3, len(fams), int(math.ceil(total / 150.0))))
        n = max(n, len(sombra.vivas()) and min(len(sombra.vivas()), len(fams)))      # las que ya están abiertas se aprovechan
        listas = sombra.abrir(n)
        if not listas:
            res.append(['sombra', 'no hay editor sombra', False, 'ver registros/sombraN.log'])
        else:
            lanzar(repartir(fams, len(listas), tarda), ['sombra%d' % i for i in listas], 'sombra')
    json.dump(T, open(TIEMPOS, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    # lo que queda por mirar con ventana: se suma lo de esta pasada; lo que ha pasado con ventana, se borra
    P = pendientes()
    malas = {r[0] for r in res if not r[2]}
    for f in fams:
        for p in f:
            if ventana and p not in malas:
                P.pop(p, None)
            elif not ventana:
                P.pop(p, None)
    for p, que in sin:
        P.setdefault(p, [])
        if que not in P[p]:
            P[p].append(que)
    json.dump(P, open(PENDIENTES, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return res, sin, time.time() - t0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    args = sys.argv[1:]

    def opcion(nombre, con_valor=False):
        if nombre not in args:
            return None
        i = args.index(nombre)
        v = args[i + 1] if con_valor else True
        del args[i:i + (2 if con_valor else 1)]
        return v
    lista, todas, ventana = opcion('--lista'), opcion('--todas'), opcion('--ventana')
    sombras, desde = opcion('--sombras', True), opcion('--desde', True)
    if opcion('--mision'):
        # mision.py no necesita ventana: una sombra sola lo vuelca y guarda el nivel; luego se cierra, que las
        # siguientes lo abran ya guardado (regla: tras montar por Python, cerrar y reabrir antes de probar)
        import sombra, conexion
        if sombra.editor_con_ventana():
            print('el editor con ventana está abierto: pásalo allí (ciclo.py --mision)'); sys.exit(2)
        sombra.cerrar()
        if not sombra.abrir(1):
            print('no hay editor sombra'); sys.exit(2)
        r = conexion.una(os.path.join(REPO, 'tools', 'unreal', 'mision.py').replace(os.sep, '/'), conexion.R.MODE_EXEC_FILE, editor='sombra0')
        for o in r.get('output', []):
            print(o.get('output', '').rstrip())
        sombra.cerrar()
        if not r.get('success'):
            print('mision.py ha fallado:', r.get('result')); sys.exit(2)
    mapa = Mapa()
    marca = desde or (open(MARCA).read().strip() if os.path.exists(MARCA) else '') or '@{upstream}'
    if not git('rev-parse', '--verify', '--quiet', marca + '^{commit}').strip():
        marca = 'HEAD'
    mirar = []
    if todas:
        elegidas = {p: ['batería entera'] for p in mapa.pruebas}
    elif ventana and not args:
        elegidas = {p: ['sin mirar en la sombra: ' + '; '.join(q)[:90]] for p, q in pendientes().items() if p in mapa.de_familia}
    elif args:
        elegidas = {p: ['pedida'] for p in args if p in mapa.de_familia}
        for p in args:
            if p not in mapa.de_familia:
                print('no hay ninguna prueba que se llame «%s»' % p)
    else:
        elegidas, mirar = elegir(mapa, marca)
    fams = sorted({mapa.de_familia[p] for p in elegidas})
    con = [p for i in fams for p in mapa.familias[i]]
    T = tiempos().get('sombra', {})
    print('Repaso desde %s: %d pruebas elegidas, %d familias de %d (%d pruebas con las de su familia; unos %.0f s de pruebas)'
          % (marca[:12], len(elegidas), len(fams), len(mapa.familias), len(con), sum(T.get(p, 15.0) + 3.0 for p in con)))
    for p in sorted(elegidas, key=lambda p: mapa.pruebas.index(p)):
        m = sorted(set(elegidas[p]))
        print('  %-16s %s%s' % (p, '; '.join(m[:3]), ' (+%d)' % (len(m) - 3) if len(m) > 3 else ''))
    for m in mirar:
        print('  A OJO: ' + m)
    if lista or not elegidas:
        sys.exit(0)
    de_git = not todas and not args and not ventana
    res, sin, seg = pasar(mapa, list(elegidas), sombras, ventana)
    mal = [r for r in res if not r[2]]
    # Lo que falla con varias sombras a la vez se pasa otra vez, solo: si entonces pasa, es INESTABLE (cosa del reloj
    # o del reparto), no un fallo. Se dice aparte y se apunta, para arreglar la prueba si se repite.
    inestables = []
    otra = sorted({r[0] for r in mal if r[0] in mapa.de_familia})
    if otra and not ventana and len(fams) > 1 and len(otra) <= 6:
        suyas = {p for o in otra for p in mapa.familias[mapa.de_familia[o]]}
        res2, _, seg2 = pasar(mapa, otra, 1, False)
        mal2 = {(r[0], r[1]) for r in res2 if not r[2]}
        inestables = [r for r in mal if r[0] in suyas and (r[0], r[1]) not in mal2]
        mal = [r for r in res2 if not r[2]] + [r for r in mal if r[0] not in suyas]
        seg += seg2
        if inestables:
            with open(os.path.join(REGISTROS, 'repaso_inestables.txt'), 'a', encoding='utf-8') as fh:
                for r in inestables:
                    fh.write(' | '.join([time.strftime('%Y-%m-%d %H:%M'), r[0], r[1], str(r[3])[:200]]) + os.linesep)
    print('---- %d de %d pasan en %.0f s%s%s' % (len(res) - len(mal), len(res), seg, '; %d sin mirar' % len(sin) if sin else '', '; %d inestables' % len(inestables) if inestables else ''))
    for r in mal:
        print('FALLA  %-14s %s  [%s]' % (r[0], r[1], str(r[3])[:200]))
    for r in inestables:
        print('INESTABLE %-11s %s  (falló con las sombras a la vez y pasa sola)' % (r[0], r[1]))
    P = pendientes()
    if P:
        print('PARA EL EDITOR CON VENTANA (imagen, sonido o tiempo real; repaso.py --ventana): %d comprobaciones de %s'
              % (sum(len(v) for v in P.values()), ' '.join(sorted(P))))
    if not mal and (de_git or todas) and not ventana:
        # todo lo elegido pasa: el próximo repaso cuenta desde aquí (lo que siga sin commit se vuelve a mirar)
        open(MARCA, 'w').write(git('rev-parse', 'HEAD').strip())
    sys.exit(1 if mal else 0)
