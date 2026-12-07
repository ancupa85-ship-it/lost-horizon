# -*- coding: utf-8 -*-
"""Saca de las cronicas del recorrido (Saved/Pruebas/recorrido_<ruta>.txt, las escribe tools/unreal/recorrido.py) el
anexo de docs/recorrido-mision1.md: por cada ruta, los pasos que se han jugado con su sitio y su aviso, la tarjeta del
final y el parte. Se pasa fuera del editor:

    py tools/unreal/guia_recorrido.py > C:/LostHorizon/registros/guia_anexo.md
"""
import io, os, re, sys

CARPETA = r'C:\PruebaLumen\PruebaLumen\Saved\Pruebas'
RUTAS = ['prologo', 'rota', 'ninive', 'mar_portillo', 'mar_bote', 'incendio', 'seneca_radio', 'seneca_alarcon', 'camion', 'captura']


def leer(ruta):
    p = os.path.join(CARPETA, 'recorrido_%s.txt' % ruta)
    if not os.path.exists(p):
        return None
    lineas = io.open(p, encoding='utf-8', errors='replace').read().split('\n')
    cab = []
    for l in lineas[:6]:
        if l.startswith('['):
            break
        if l.strip():
            cab.append(l.strip())
    pasos, act = [], None
    for l in lineas[1:]:
        m = re.match(r'^\[(bien|FALLA)\]\s+(.*)$', l)
        if m:
            act = {'ok': m.group(1) == 'bien', 'titulo': m.group(2).strip(), 'det': [], 'pos': '', 'hora': '', 'aviso': '', 'objetivo': '', 'cartel': ''}
            pasos.append(act)
            continue
        if act is None:
            continue
        s = l.strip()
        m = re.match(r'^(\d\d:\d\d)\s+base (\d)\s+en \[(-?\d+), (-?\d+), (-?\d+)\]', s)
        if m:
            act['hora'], act['pos'] = m.group(1), '(%s, %s)' % (m.group(3), m.group(4))
        elif s.startswith('aviso E:'):
            act['aviso'] = s[8:].strip()
        elif s.startswith('objetivo:'):
            act['objetivo'] = s[9:].strip()
        elif s.startswith('cartel:'):
            act['cartel'] = s[7:].strip()
        elif s and not s.startswith(('voz:', 'radio:', 'consejo:', 'secundario:')) and not act['det']:
            act['det'].append(s)
    return cab, pasos


def limpio(s, n=400):
    s = re.sub(r'\s+', ' ', s.replace('|', '/')).strip()
    return s if len(s) <= n else s[:n - 1].rstrip() + '…'


def main():
    out = []
    for r in RUTAS:
        x = leer(r)
        if not x:
            out.append('### `%s`\n\nSin crónica.\n' % r)
            continue
        cab, pasos = x
        mal = [p for p in pasos if not p['ok']]
        desc = ' '.join(cab[1:3]) if len(cab) > 1 else ''
        out.append('### `%s`: %s\n' % (r, limpio(desc, 300)))
        out.append('%d pasos, %d fallos. Crónica del %s.\n' % (len(pasos), len(mal), cab[0].split(' - ')[-1] if cab else '?'))
        obj = None
        for i, p in enumerate(pasos, 1):
            if p['titulo'].startswith(('ningun texto pedido', 'el final queda guardado', 'arranca: la intro')):
                continue
            extra = []
            if p['objetivo'] and p['objetivo'] != obj:
                obj = p['objetivo']
                extra.append('objetivo: «%s»' % limpio(obj, 140))
            marca = '' if p['ok'] else ' **(FALLA)**'
            out.append('%d. %s%s%s%s' % (i, p['titulo'][0].upper() + p['titulo'][1:], marca, (' ' + p['pos']) if p['pos'] else '',
                                        ('. ' + '; '.join(extra)) if extra else ''))
        tarjeta = next((p for p in pasos if p['titulo'].startswith('sale la tarjeta del final')), None)
        parte = next((p for p in pasos if p['titulo'].startswith('la E pasa al parte')), None)
        if tarjeta and tarjeta['det']:
            out.append('\nTarjeta: ' + limpio(tarjeta['det'][0], 900))
        if parte and parte['det']:
            out.append('\nParte: ' + limpio(parte['det'][0], 1100))
        out.append('')
    sys.stdout.reconfigure(encoding='utf-8')
    print('\n'.join(out))


if __name__ == '__main__':
    main()
