"""Los textos del prólogo, de las fuentes a mision1.json.

    py tools/unreal/textos_pro.py            dice qué claves pro_* piden las fuentes y no están en mision1.json
    py tools/unreal/textos_pro.py --poner    las añade (con el texto que llevan de reserva en el .cpp) y cambia las
                                             que han cambiado en el .cpp; no quita ninguna
    py tools/unreal/textos_pro.py --sobran   dice las pro_* del json que ya no pide ninguna fuente

Cada Tx(TEXT("pro_clave"), TEXT("texto")) y cada ProSayK(quien, TEXT("clave"), TEXT("texto")) de TarsisPrologo.cpp y
TarsisMus.cpp pide un texto; las pruebas dan por malo que falte alguno en mision1.json (missing_texts). Esto evita
copiarlos a mano. El .cpp manda: el texto de reserva es el bueno (en ASCII, como todo lo que pinta el HUD).
"""
import json, os, re, sys
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FUENTES = [os.path.join(REPO, 'unreal', 'Source', 'Tarsis', f) for f in ('TarsisPrologo.cpp', 'TarsisMus.cpp')]
JSON = os.path.join(REPO, 'assets', 'unreal', 'mision1.json')
CAD = r'TEXT\("((?:[^"\\]|\\.)*)"\)'


def limpio(c):
    """Una cadena de C++ tal como queda en memoria."""
    return c.replace('\\n', '\n').replace('\\"', '"').replace('\\\\', '\\')


def pedidos():
    out = {}
    for f in FUENTES:
        s = open(f, encoding='utf-8').read()
        for k, t in re.findall(r'Tx\(TEXT\("(pro_[a-z0-9_]+)"\),\s*' + CAD, s):
            out[k] = limpio(t)
        for k, t in re.findall(r'ProSayK\([^;]*?,\s*TEXT\("([a-z0-9_]+)"\),\s*' + CAD, s):
            out['pro_' + k] = limpio(t)
        for k, t in re.findall(r'MusSay\([^;]*?,\s*TEXT\("([a-z0-9_]+)"\),\s*' + CAD, s):
            out['pro_' + k] = limpio(t)
        for k, t in re.findall(r'ProTitle\(TEXT\("([a-z0-9_]+)"\),\s*' + CAD, s):
            out['pro_' + k] = limpio(t)
        # las cartas del correo: { TEXT("Peris"), TEXT("leer"), 3.5f, TEXT("...") }
        for n, t in re.findall(r'\{ TEXT\("([A-Z][a-z]+)"\), TEXT\("[a-z]+"\), [0-9.]+f, ' + CAD + r' \}', s):
            out['pro_2_' + n.lower()] = limpio(t)
    return out


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    crudo = open(JSON, encoding='utf-8').read()
    datos = json.loads(crudo)
    textos = datos['textos']
    pide = pedidos()
    faltan = [k for k in pide if k not in textos]
    cambian = [k for k in pide if k in textos and textos[k] != pide[k]]
    sobran = [k for k in textos if k.startswith('pro_') and k not in pide]
    print('%d textos pro_* pedidos por las fuentes; faltan %d, distintos %d, sin dueño %d' % (len(pide), len(faltan), len(cambian), len(sobran)))
    for k in faltan:
        print('  FALTA    %s' % k)
    for k in cambian:
        print('  DISTINTO %s' % k)
    if '--sobran' in sys.argv:
        for k in sobran:
            print('  SOBRA    %s' % k)
    if '--poner' in sys.argv and (faltan or cambian):
        for k in faltan + cambian:
            textos[k] = pide[k]
        # mismo formato que tiene el archivo (se comprueba antes: si no sale igual, no se toca)
        for kw in (dict(indent=1, ensure_ascii=False), dict(indent=1), dict(indent=2, ensure_ascii=False), dict(indent=2)):
            if json.dumps(json.loads(crudo), **kw) == crudo.rstrip('\n').replace('\r\n', '\n'):
                salida = json.dumps(datos, **kw) + ('\n' if crudo.endswith('\n') else '')
                open(JSON, 'w', encoding='utf-8', newline='\r\n' if '\r\n' in crudo else '\n').write(salida)
                print('puestos en mision1.json: %d nuevos, %d cambiados' % (len(faltan), len(cambian)))
                break
        else:
            print('NO SE HA TOCADO mision1.json: no reconozco su formato')
            sys.exit(1)
