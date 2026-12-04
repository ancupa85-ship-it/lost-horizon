"""Busca en el C++ de Tarsis claves de texto (Tx, Teach, TxOr) usadas en dos sitios con textos por defecto distintos.

Cada clave tiene UN texto en assets/unreal/mision1.json: si dos sitios del código usan la misma clave para decir cosas
distintas, uno de los dos sale mal en pantalla. El 04-12-2026 «p_vidal» era a la vez «HABLAR CON EL CABO VIDAL» (dentro
de la celda) y «GOLPEAR LA PUERTA DEL CALABOZO» (desde fuera): preso, la reja ofrecía golpear la puerta.

Uso (Python normal, desde la raíz del repositorio):  py tools/unreal/textos_duplicados.py
Sale con código 1 si encuentra alguna.
"""
import collections, glob, json, os, re, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATRON = re.compile(r'(?:Tx|Teach|TxOr)\(\s*(?:FName\()?TEXT\("([a-z0-9_]+)"\)\)?,\s*(?:TEXT\("[a-z0-9_]+"\),\s*)?TEXT\("((?:[^"\\]|\\.)*)"\)')


def palabras(s):
    return re.sub(r'[^a-z0-9 ]', ' ', s.lower().replace('\\n', ' ')).split()


def distintos(a, b):
    """Dos textos por defecto dicen cosas distintas si comparten menos de la mitad de las palabras del más corto."""
    pa, pb = set(palabras(a)), set(palabras(b))
    if not pa or not pb:
        return False
    return len(pa & pb) < 0.5 * min(len(pa), len(pb))


def main():
    usos = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(RAIZ, 'unreal', 'Source', 'Tarsis', '*.cpp'))):
        s = open(f, encoding='utf-8').read()
        for m in PATRON.finditer(s):
            linea = s.count('\n', 0, m.start()) + 1
            usos[m.group(1)].append((os.path.basename(f), linea, m.group(2)))
    textos = json.load(open(os.path.join(RAIZ, 'assets', 'unreal', 'mision1.json'), encoding='utf-8'))['textos']
    malas = 0
    for k, v in sorted(usos.items()):
        grupos = []
        for u in v:
            for g in grupos:
                if not distintos(g[0][2], u[2]):
                    g.append(u)
                    break
            else:
                grupos.append([u])
        if len(grupos) > 1:
            malas += 1
            print(k)
            for g in grupos:
                for f, linea, d in g:
                    print('    %s:%d  %s' % (f, linea, d[:120]))
            print('    mision1.json: %s' % textos.get(k, '(falta)')[:120].replace('\n', ' / '))
    print('%d claves, %d con textos por defecto que no dicen lo mismo' % (len(usos), malas))
    return 1 if malas else 0


if __name__ == '__main__':
    sys.exit(main())
