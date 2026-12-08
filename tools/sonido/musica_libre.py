# -*- coding: utf-8 -*-
"""Música de la noche con licencia libre (tanda «Pulir prólogo y misión 1», 08-12-2026). Gasto cero.

La música del juego era toda sintetizada (generar_musica.py). Aquí se montan cuatro temas con piezas de Kevin MacLeod
(incompetech.com), que publica con licencia Creative Commons Atribución 4.0: se pueden usar en un juego de pago y
repartir, a cambio de citarle. Qué pieza va en cada tema lo dice tools/sonido/musica_libre.json; de ahí salen también
los créditos que el juego enseña en la pausa (texto «creditos_musica» de mision1.json) y la tabla de docs/audio-libre.md.

    tema       dónde suena
    noche      la tensión de ambiente: toda la noche, en la misión y en el prólogo
    apagon     mientras la base está sin luz
    clamor     mientras ella clama (el resto del sonido calla)
    amanecer   el amanecer del parte, al final del prólogo

Lo que se baja (los MP3) y lo que se monta con ello (wav en bucle, 44,1 kHz estéreo) vive fuera del repositorio, en
C:/LostHorizon/audio-libre/musica: pesa demasiado para git. tools/unreal/sonidos.py importa lo montado como
«musica_<tema>_cc»; el juego usa esa pieza si está y, si no, la sintetizada «musica_<tema>» del repositorio.

    python musica_libre.py descargar            (baja los MP3 que falten; solo con permiso de Andres)
    python musica_libre.py montar [tema ...]    (la pieza elegida de cada tema, en bucle y a su nivel)
    python musica_libre.py escucha              (página para oír las candidatas: audio-libre/musica/escucha.html)
    python musica_libre.py creditos             (escribe el crédito en mision1.json y saca la tabla en markdown)

Para cambiar la pieza de un tema: «elegida» en el json, y luego montar, creditos, tools/unreal/sonidos.py y mision.py.
Hace falta numpy (en este PC: C:\\Users\\ancup\\ia-local\\whisper-venv\\Scripts\\python.exe) y ffmpeg.
"""
import html, io, json, os, subprocess, sys, urllib.parse, urllib.request, wave

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(AQUI))
MANIFIESTO = os.path.join(AQUI, 'musica_libre.json')
MISION = os.path.join(REPO, 'assets', 'unreal', 'mision1.json')
CARPETA = r'C:\LostHorizon\audio-libre\musica'       # los MP3 bajados y la página de escucha: solo en este PC
MONTADAS = os.path.join(CARPETA, 'montadas')          # los wav en bucle que importa tools/unreal/sonidos.py
SR = 44100
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
TEMAS = ('noche', 'apagon', 'clamor', 'amanecer')
NOMBRE_TEMA = {'noche': 'Tensión de ambiente', 'apagon': 'El apagón', 'clamor': 'El Clamor', 'amanecer': 'El amanecer del parte'}


def manifiesto():
    return json.load(io.open(MANIFIESTO, encoding='utf-8'))


def pista(m, titulo):
    for p in m['pistas']:
        if p['titulo'] == titulo:
            return p
    raise SystemExit('no hay pista «%s» en el manifiesto' % titulo)


def url_mp3(m, p):
    return m['base_mp3'] + urllib.parse.quote(p['titulo']) + '.mp3'


def ruta_mp3(p):
    return os.path.join(CARPETA, p['titulo'] + '.mp3')


def credito(m, p):
    return '"%s" %s (%s). %s' % (p['titulo'], m['autor'], m['sitio'], m['licencia'])


def descargar():
    m = manifiesto()
    os.makedirs(CARPETA, exist_ok=True)
    total = 0
    for p in m['pistas']:
        r = ruta_mp3(p)
        if os.path.exists(r) and os.path.getsize(r) > 100000:
            print('  ya está   %s (%.1f MB)' % (p['titulo'], os.path.getsize(r) / 1048576.0))
            continue
        u = url_mp3(m, p)
        with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=120) as f:
            datos = f.read()
        if len(datos) < 100000 or not (datos[:3] == b'ID3' or datos[0] == 0xFF):
            raise SystemExit('%s no parece un MP3 (%d bytes)' % (u, len(datos)))
        with open(r, 'wb') as f:
            f.write(datos)
        total += len(datos)
        print('  bajada    %s (%.1f MB)' % (p['titulo'], len(datos) / 1048576.0))
    print('bajado ahora: %.1f MB, en %s' % (total / 1048576.0, CARPETA))


def decodificar(ruta):
    """MP3 -> numpy (n, 2) a 44,1 kHz, con ffmpeg."""
    import numpy as np
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', ruta, '-f', 's16le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True)
    if r.returncode:
        raise SystemExit('ffmpeg: ' + r.stderr.decode('utf-8', 'replace')[-300:])
    return np.frombuffer(r.stdout, dtype='<i2').astype(np.float64).reshape(-1, 2) / 32768.0


def escribir(ruta, x):
    import numpy as np
    y = np.clip(np.round(x * 32767.0), -32768, 32767).astype('<i2')
    with wave.open(ruta, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(y.tobytes())


def db(v):
    import numpy as np
    return 20.0 * np.log10(max(float(v), 1e-9))


def recortar(x, umbral_db=-52.0, margen=0.15):
    """Quita el silencio del principio y del final."""
    import numpy as np
    n = int(0.05 * SR)
    e = np.sqrt((x ** 2).mean(axis=1))
    env = np.sqrt(np.convolve(e ** 2, np.ones(n) / n, mode='same'))
    vivos = np.nonzero(env > 10 ** (umbral_db / 20.0))[0]
    if len(vivos) == 0:
        return x
    a = max(0, vivos[0] - int(margen * SR))
    b = min(len(x), vivos[-1] + int(margen * SR))
    return x[a:b]


def bucle(x, cruce):
    """Bucle sin costura: el final se funde con el principio (cruce de igual potencia) y se quita lo solapado."""
    import numpy as np
    n = int(cruce * SR)
    if n <= 0 or n * 2 >= len(x):
        return x
    t = np.linspace(0.0, 1.0, n)[:, None]
    cab = x[:n] * np.sin(t * np.pi / 2) + x[-n:] * np.cos(t * np.pi / 2)
    return np.concatenate([cab, x[n:-n]])


def montar(temas):
    import numpy as np
    m = manifiesto()
    os.makedirs(MONTADAS, exist_ok=True)
    for t in temas or TEMAS:
        cfg = m['temas'][t]
        p = pista(m, cfg['elegida'])
        r = ruta_mp3(p)
        if not os.path.exists(r):
            print('  %-9s falta %s (python musica_libre.py descargar)' % (t, r))
            continue
        x = recortar(decodificar(r))
        if cfg.get('desde') or cfg.get('hasta'):
            x = x[int(cfg.get('desde', 0) * SR):int(cfg['hasta'] * SR) if cfg.get('hasta') else len(x)]
        if cfg.get('pausa'):      # un respiro en silencio antes de volver a empezar (el piano del amanecer)
            n = int(1.5 * SR)
            x[-n:] *= np.linspace(1.0, 0.0, n)[:, None]
            x = np.concatenate([x, np.zeros((int(cfg['pausa'] * SR), 2))])
            x[:int(0.02 * SR)] *= np.linspace(0.0, 1.0, int(0.02 * SR))[:, None]
        else:
            x = bucle(x, cfg.get('cruce', 6.0))
        rms = float(np.sqrt((x ** 2).mean()))
        g = 10 ** (cfg.get('rms_db', -21.0) / 20.0) / max(rms, 1e-9)
        pico = float(np.abs(x).max()) * g
        if pico > 0.89:
            g *= 0.89 / pico
        x = x * g
        sale = os.path.join(MONTADAS, 'musica_%s_cc.wav' % t)
        escribir(sale, x)
        print('  %-9s «%s»  %d:%02d  rms %.1f dB  pico %.1f dB  %.1f MB' % (t, p['titulo'], len(x) / SR // 60, len(x) / SR % 60,
              db(np.sqrt((x ** 2).mean())), db(np.abs(x).max()), os.path.getsize(sale) / 1048576.0))


def lineas_credito(m):
    vistas, sale = set(), []
    for t in TEMAS:
        p = pista(m, m['temas'][t]['elegida'])
        if p['titulo'] in vistas:
            continue
        vistas.add(p['titulo'])
        sale.append(credito(m, p))
    return sale


def creditos():
    m = manifiesto()
    # tres renglones, como pide el autor: las piezas, quien y con que licencia, y la direccion de la licencia
    titulos = []
    for t in TEMAS:
        ti = pista(m, m['temas'][t]['elegida'])['titulo']
        if ti not in titulos:
            titulos.append(ti)
    texto = 'MUSICA: ' + ', '.join('"%s"' % ti for ti in titulos) + '\n%s (%s). Licensed under Creative Commons: By Attribution 4.0 License\n' % (m['autor'], m['sitio']) + m['licencia_url']
    crudo = io.open(MISION, encoding='utf-8', newline='').read()
    datos = json.loads(crudo)
    if datos['textos'].get('creditos_musica') != texto:
        # se toca solo esa línea: el resto del fichero queda como está
        clave = '"creditos_musica":'
        nueva = '%s %s' % (clave, json.dumps(texto, ensure_ascii=False))
        if clave in crudo:
            i = crudo.index(clave)
            j = crudo.index('\n', i)
            coma = ',' if crudo[i:j].rstrip().endswith(',') else ''
            crudo = crudo[:i] + nueva + coma + crudo[j:]
        else:
            i = crudo.index('"textos"')
            j = crudo.index('{', i) + 1
            salto = '\r\n' if '\r\n' in crudo else '\n'
            crudo = crudo[:j] + salto + '  ' + nueva + ',' + crudo[j:]
        json.loads(crudo)
        io.open(MISION, 'w', encoding='utf-8', newline='').write(crudo)
        print('mision1.json: «creditos_musica» puesto (pasa tools/unreal/mision.py)')
    print()
    print('| Tema | Suena | Pieza | Autor | Página | Licencia |')
    print('|---|---|---|---|---|---|')
    for t in TEMAS:
        p = pista(m, m['temas'][t]['elegida'])
        print('| `musica_%s_cc` | %s | %s | %s | [%s](%s%s) | %s |' % (t, NOMBRE_TEMA[t], p['titulo'], m['autor'], p['isrc'], m['base_ficha'], p['isrc'], m['licencia']))


def escucha():
    m = manifiesto()
    os.makedirs(CARPETA, exist_ok=True)
    h = ['<!doctype html><html lang="es"><meta charset="utf-8"><title>Música de la noche: escucha</title>',
         '<style>body{font:16px/1.5 system-ui,sans-serif;background:#14161a;color:#e6e2d6;max-width:880px;margin:2em auto;padding:0 1em}'
         'h1{font-size:1.5em}h2{margin-top:1.8em;color:#f0c078;font-size:1.15em}.p{background:#1d2026;border-radius:8px;padding:.7em 1em;margin:.6em 0}'
         '.e{outline:2px solid #f0c078}audio{width:100%;margin-top:.4em}small{color:#9aa0a6}code{color:#c9d1d9}</style>',
         '<h1>Música de la noche: candidatas</h1>',
         '<p>Dos piezas por tema, de %s (%s), licencia %s. La marcada es la que está puesta en el juego ahora. '
         'Dime cuál prefieres de cada pareja (o «ninguna») y la cambio.</p>' % (html.escape(m['autor']), html.escape(m['sitio']), html.escape(m['licencia']))]
    for t in TEMAS:
        cfg = m['temas'][t]
        h.append('<h2>%s <small>(%s)</small></h2>' % (html.escape(NOMBRE_TEMA[t]), html.escape(cfg['donde'])))
        for titulo in cfg['candidatas']:
            p = pista(m, titulo)
            r = ruta_mp3(p)
            puesta = titulo == cfg['elegida']
            h.append('<div class="p%s"><b>%s</b>%s<br><small>%s</small>' % (' e' if puesta else '', html.escape(titulo), ' &nbsp;— puesta en el juego' if puesta else '', html.escape(p.get('nota', ''))))
            if os.path.exists(r):
                h.append('<audio controls preload="none" src="%s"></audio>' % html.escape(urllib.parse.quote(os.path.basename(r))))
            else:
                h.append('<br><small>(sin bajar todavía)</small>')
            h.append('</div>')
        montada = os.path.join(MONTADAS, 'musica_%s_cc.wav' % t)
        if os.path.exists(montada):
            h.append('<div class="p"><small>Como suena en el juego (en bucle, a su nivel):</small><audio controls loop preload="none" src="montadas/%s"></audio></div>' % os.path.basename(montada))
    h.append('<h2>Crédito que lleva el juego</h2><div class="p"><code>%s<br>%s</code></div>' % ('<br>'.join(html.escape(x) for x in lineas_credito(m)), html.escape(m['licencia_url'])))
    sale = os.path.join(CARPETA, 'escucha.html')
    io.open(sale, 'w', encoding='utf-8').write('\n'.join(h))
    print(sale)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    if a[0] == 'descargar':
        descargar()
    elif a[0] == 'montar':
        montar(a[1:])
    elif a[0] == 'escucha':
        escucha()
    elif a[0] == 'creditos':
        creditos()
    else:
        raise SystemExit(__doc__)
