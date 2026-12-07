# -*- coding: utf-8 -*-
"""Sonidos de verdad para Tarsis, de bancos libres (tanda de audio, 07-12-2026). Gasto cero.

Hasta ahora todo el sonido del juego era sintetizado (generar_sonidos.py). Esta herramienta busca grabaciones en
Freesound con licencia Creative Commons 0 (dominio público: se pueden usar, cambiar y repartir sin pedir permiso ni
citar), las baja, las recorta, les hace el bucle, las deja al nivel del sonido que sustituyen y las escribe con el
MISMO nombre en assets/unreal/sonidos, así que el juego las usa sin tocar una línea. Qué grabación va en cada sonido y
cómo se trata lo dice tools/sonido/audio_libre.json; de ahí sale también la tabla de licencias de docs/audio-libre.md.

Lo que se baja es la escucha previa de alta calidad de Freesound (ogg, 44,1 kHz): el fichero original pide una cuenta.
Con la sesión abierta en Freesound se puede bajar el original del mismo número y volver a montar.

    python audio_libre.py buscar "crickets night" [--dur 10 120] [--n 15] [--pag 2]
    python audio_libre.py ficha 123456            (comprueba la licencia, descripción y etiquetas)
    python audio_libre.py mirar 123456            (la baja, la mide y saca su espectrograma)
    python audio_libre.py montar [nombre ...]     (escribe los wav del manifiesto; sin nombres, todos)
    python audio_libre.py tabla                   (la tabla de licencias, en markdown)
    python audio_libre.py escucha                 (una página para oír cada sonido antes y después)

Segunda fuente, solo en este PC: el lote GDC 2026 de Sonniss (gratis para juegos, sin cita, pero NO se puede repartir, y
el repositorio es público). Los zip, lo que se saca de ellos y los wav montados viven en C:/LostHorizon/sonniss y no
entran nunca en git: en el repositorio queda la grabación CC0 de Freesound con el mismo nombre, y tools/unreal/sonidos.py
importa la de Sonniss por encima cuando la encuentra en esa carpeta. Qué pista va en cada sonido: audio_sonniss.json.

    python audio_libre.py sacar                   (saca de los zip las pistas de audio_sonniss.json)
    python audio_libre.py mirar sonniss:Soft Waves [desde hasta]
    python audio_libre.py montar-sonniss [nombre ...]

Hace falta numpy (en este PC: C:\\Users\\ancup\\ia-local\\whisper-venv\\Scripts\\python.exe) y ffmpeg.
"""
import html, json, os, re, subprocess, sys, urllib.parse, urllib.request, wave

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(AQUI))
SONIDOS = os.path.join(REPO, 'assets', 'unreal', 'sonidos')
MANIFIESTO = os.path.join(AQUI, 'audio_libre.json')
MANIFIESTO_SONNISS = os.path.join(AQUI, 'audio_sonniss.json')
SONNISS = r'C:\LostHorizon\sonniss'            # los zip de Sonniss, sus pistas y lo montado con ellas: solo en este PC
MONTADOS = os.path.join(SONNISS, 'montados')
CACHE = r'C:\LostHorizon\audio-libre'      # fuera del repo: lo bajado, los espectrogramas y la copia de los sintetizados
SR = 44100
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
CC0 = 'creativecommons.org/publicdomain/zero'


def pedir(url, binario=False):
    r = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(r, timeout=60) as f:
        d = f.read()
    return d if binario else d.decode('utf-8', 'replace')


def attr(trozo, nombre):
    m = re.search(r'data-%s="([^"]*)"' % nombre, trozo)
    return html.unescape(m.group(1)) if m else ''


# ------------------------------------------------------------------ buscar y ficha
def buscar(consulta, dur=None, n=15, pag=1):
    f = 'license:"Creative Commons 0"'
    if dur:
        f += ' duration:[%s TO %s]' % (dur[0], dur[1])
    url = 'https://freesound.org/search/?' + urllib.parse.urlencode({'q': consulta, 'f': f, 'page': pag})
    s = pedir(url)
    trozos = s.split('class="bw-search__result"')[1:]
    out = []
    for t in trozos[:n]:
        nota = re.search(r'Average rating of ([0-9.]+)', t)
        out.append({'id': attr(t, 'sound-id'), 'autor': attr(t, 'username'), 'titulo': attr(t, 'title'), 'dur': float(attr(t, 'duration') or 0),
                    'sr': attr(t, 'samplerate'), 'bajadas': int(attr(t, 'num-downloads') or 0), 'nota': nota.group(1) if nota else '-'})
    for o in out:
        print('%8s  %6.1fs  nota %-4s  %6d baj.  %-18s %s' % (o['id'], o['dur'], o['nota'], o['bajadas'], o['autor'][:18], o['titulo'][:90]))
    return out


def ficha(num, callado=False):
    """La página del sonido: licencia, autor, título, descripción, etiquetas y la escucha previa."""
    r = urllib.request.Request('https://freesound.org/s/%s/' % num, headers={'User-Agent': UA})
    with urllib.request.urlopen(r, timeout=60) as resp:
        s, final = resp.read().decode('utf-8', 'replace'), resp.geturl()      # redirige a /people/<autor>/sounds/<num>/
    i = s.find('data-sound-id="%s"' % num)
    t = s[i - 200:i + 2500] if i >= 0 else ''
    lic = re.search(r'href="(https?://creativecommons\.org/[^"]+)"', s)
    desc = re.search(r'<div[^>]*id="soundDescriptionSection"[^>]*>(.*?)</div>', s, re.S)
    etiquetas = re.findall(r'/browse/tags/([^/"]+)/', s)
    quien = re.search(r'/people/([^/]+)/sounds/', final)
    d = {'id': str(num), 'autor': attr(t, 'username') or (urllib.parse.unquote(quien.group(1)) if quien else ''), 'titulo': attr(t, 'title'), 'dur': float(attr(t, 'duration') or 0), 'sr': attr(t, 'samplerate'),
         'bajadas': attr(t, 'num-downloads'), 'ogg': attr(t, 'ogg').replace('-lq.', '-hq.'),
         'licencia': lic.group(1) if lic else '?', 'cc0': bool(lic and CC0 in lic.group(1)),
         'desc': re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html.unescape(desc.group(1)))).strip()[:700] if desc else '',
         'etiquetas': sorted(set(etiquetas))[:25]}
    d['url'] = 'https://freesound.org/people/%s/sounds/%s/' % (d['autor'], num)
    if not callado:
        print('%s  «%s» de %s  %.1f s  %s Hz  %s bajadas' % (num, d['titulo'], d['autor'], d['dur'], d['sr'], d['bajadas']))
        print('   licencia: %s  %s' % (d['licencia'], 'CC0' if d['cc0'] else '**NO ES CC0**'))
        print('   ' + d['desc'])
        print('   etiquetas: ' + ', '.join(d['etiquetas']))
    return d


# ------------------------------------------------------------------ bajar y leer
def bajar(num):
    """Baja la escucha previa de alta calidad y la pasa a wav mono de 44,1 kHz. Devuelve (ruta del wav, ficha)."""
    os.makedirs(os.path.join(CACHE, 'originales'), exist_ok=True)
    ogg = os.path.join(CACHE, 'originales', '%s.ogg' % num)
    wav = os.path.join(CACHE, 'originales', '%s.wav' % num)
    js = os.path.join(CACHE, 'originales', '%s.json' % num)
    if os.path.exists(js) and os.path.exists(wav):
        return wav, json.load(open(js, encoding='utf-8'))
    d = ficha(num, callado=True)
    if not d['cc0']:
        raise SystemExit('%s no es CC0 (%s): no se baja' % (num, d['licencia']))
    if not d['ogg']:
        raise SystemExit('%s: sin escucha previa' % num)
    open(ogg, 'wb').write(pedir(d['ogg'], binario=True))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', ogg, '-ac', '1', '-ar', str(SR), '-c:a', 'pcm_s16le', wav], check=True)
    json.dump(d, open(js, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return wav, d


# ------------------------------------------------------------------ Sonniss (solo en este PC)
def zips():
    out = []
    for c in (SONNISS, os.path.join(os.path.expanduser('~'), 'Downloads')):
        if os.path.isdir(c):
            out += [os.path.join(c, f) for f in sorted(os.listdir(c)) if f.startswith('Sonniss.com-GDC') and f.endswith('.zip')]
    return out


def pista(trozo):
    """La pista de Sonniss cuyo nombre contiene «trozo»: (ruta del wav mono de 44,1 kHz, ficha). La saca del zip si hace falta."""
    import csv, zipfile
    orig = os.path.join(SONNISS, 'originales')
    os.makedirs(orig, exist_ok=True)
    hay = [f for f in os.listdir(orig) if trozo.lower() in f.lower() and f.lower().endswith('.wav') and not f.endswith('.mono.wav')]
    if not hay:
        for z in zips():
            with zipfile.ZipFile(z) as zf:
                for i in zf.infolist():
                    base = os.path.basename(i.filename)
                    if trozo.lower() in base.lower() and base.lower().endswith('.wav'):
                        with zf.open(i) as src, open(os.path.join(orig, base), 'wb') as dst:      # solo ese fichero, con su nombre a secas
                            while True:
                                b = src.read(1 << 22)
                                if not b:
                                    break
                                dst.write(b)
                        hay = [base]
                        break
            if hay:
                break
    if len(hay) != 1:
        raise SystemExit('Sonniss «%s»: %s' % (trozo, 'no está en los zip de %s' % SONNISS if not hay else 'hay varias: ' + ', '.join(hay)))
    crudo = os.path.join(orig, hay[0])
    mono = crudo[:-4] + '.mono.wav'
    if not os.path.exists(mono):
        canales = int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=channels', '-of', 'csv=p=0', crudo],
                                     capture_output=True, text=True).stdout.strip() or 2)
        # las de cuatro canales son ambisónicas (formato B): el primero es el micrófono sin dirección
        af = ['-af', 'pan=mono|c0=c0'] if canales >= 4 else ['-ac', '1']
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', crudo] + af + ['-ar', str(SR), '-c:a', 'pcm_s16le', mono], check=True)
    d = {'id': hay[0], 'titulo': hay[0][:-4], 'autor': '', 'url': 'https://gdc.sonniss.com/', 'biblioteca': ''}
    lista = os.path.join(CACHE, 'gdc2026_tracklist.csv')
    if os.path.exists(lista):
        for r in csv.DictReader(open(lista, encoding='utf-8', errors='replace')):
            if r['FILENAME'].strip() == hay[0]:
                d.update(autor=r['SUPPLIER'], url=r['URL'], biblioteca=r['LIBRARY NAME'])
    return mono, d


def fuente(e):
    """De dónde sale un sonido del manifiesto: Freesound (fs) o Sonniss (sonniss)."""
    return pista(e['sonniss']) if 'sonniss' in e else bajar(e['fs'])


def leer(ruta):
    import numpy as np
    with wave.open(ruta, 'rb') as w:
        assert w.getsampwidth() == 2, ruta
        x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64) / 32768.0
        if w.getnchannels() > 1:
            x = x.reshape(-1, w.getnchannels()).mean(axis=1)
        assert w.getframerate() == SR, (ruta, w.getframerate())
    return x


def escribir(ruta, x):
    import numpy as np
    y = np.clip(np.round(x * 32767.0), -32768, 32767).astype('<i2')
    with wave.open(ruta, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(y.tobytes())


def db(v):
    import numpy as np
    return 20.0 * np.log10(max(float(v), 1e-9))


def sobre(x, ms=20):
    """Envolvente RMS por ventanas de ms."""
    import numpy as np
    n = int(SR * ms / 1000)
    m = len(x) // n
    return np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(axis=1) + 1e-12)


def golpes(x, umbral_db=-30.0, hueco_ms=120):
    """Dónde hay golpes sueltos (pasos, ladridos): lista de (inicio, fin, pico) en segundos."""
    import numpy as np
    e = sobre(x, 10)
    ref = e.max()
    on = e > ref * 10 ** (umbral_db / 20.0)
    out, i = [], 0
    hueco = max(1, hueco_ms // 10)
    while i < len(on):
        if on[i]:
            j, callado = i, 0
            while j < len(on) and callado < hueco:
                callado = 0 if on[j] else callado + 1
                j += 1
            fin = j - callado
            out.append((i * 0.01, fin * 0.01, float(e[i:fin].max() / ref)))
            i = j
        else:
            i += 1
    return out


def mirar(num, desde=None, hasta=None):
    import numpy as np
    wav, d = pista(num[8:]) if str(num).startswith('sonniss:') else bajar(num)
    num = re.sub(r'[^A-Za-z0-9]+', '_', str(num))[:60]
    x = leer(wav)
    if desde is not None or hasta is not None:
        x = x[int((desde or 0) * SR):int(hasta * SR) if hasta else len(x)]
    e = sobre(x, 50)
    print('%s  «%s» de %s' % (num, d['titulo'], d['autor']))
    print('   dura %.1f s  pico %.1f dB  rms %.1f dB  suelo (5%%) %.1f dB  techo (95%%) %.1f dB  recortes %d' % (
        len(x) / SR, db(np.abs(x).max()), db(np.sqrt((x ** 2).mean())), db(np.percentile(e, 5)), db(np.percentile(e, 95)), int((np.abs(x) > 0.999).sum())))
    # por tramos de un décimo de la duración: para ver si es parejo o tiene cosas sueltas
    k = max(1, len(e) // 10)
    print('   por tramos (dB): ' + ' '.join('%.0f' % db(np.sqrt((e[i:i + k] ** 2).mean())) for i in range(0, k * 10, k)))
    if len(x) > SR * 60:
        # las largas, de diez en diez segundos: nivel medio y lo que sobresale (para buscar el tramo más parejo)
        k = 200
        print('   cada 10 s, rms/máx (dB): ' + ' '.join('%.0f/%.0f' % (db(np.sqrt((e[i:i + k] ** 2).mean())), db(e[i:i + k].max())) for i in range(0, len(e) - k + 1, k)))
    # bandas: grave (<200), media (200-2k), aguda (2k-8k), muy aguda (>8k)
    nf = 1 << int(np.log2(min(len(x), SR * 20)))      # potencia de dos: con otra longitud la FFT tarda medio minuto
    X = np.abs(np.fft.rfft(x[:nf])) ** 2
    f = np.fft.rfftfreq(nf, 1.0 / SR)
    tot = X.sum() + 1e-12
    print('   bandas: <200 Hz %2.0f%%  200-2k %2.0f%%  2k-8k %2.0f%%  >8k %2.0f%%' % tuple(100 * X[(f >= a) & (f < b)].sum() / tot for a, b in ((0, 200), (200, 2000), (2000, 8000), (8000, 99999))))
    g = golpes(x)
    if 1 < len(g) <= 60:
        print('   golpes (%d): ' % len(g) + ' '.join('%.2f-%.2f' % (a, b) for a, b, _ in g[:40]))
    png = os.path.join(CACHE, 'espectros', '%s.png' % num)
    os.makedirs(os.path.dirname(png), exist_ok=True)
    if desde is not None or hasta is not None:
        wav = os.path.join(CACHE, '_m.wav')
        escribir(wav, x)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-lavfi', 'showspectrumpic=s=1000x360:legend=0:scale=log:fscale=log:stop=16000', png], check=True)
    print('   espectrograma: ' + png)


# ------------------------------------------------------------------ montar
def filtro(x, pasaaltos=0, pasabajos=0, extra=''):
    """Filtros con ffmpeg (sin scipy)."""
    f = []
    if pasaaltos:
        f.append('highpass=f=%d:poles=2' % pasaaltos)
    if pasabajos:
        f.append('lowpass=f=%d:poles=2' % pasabajos)
    if extra:
        f.append(extra)
    if not f:
        return x
    a, b = os.path.join(CACHE, '_a.wav'), os.path.join(CACHE, '_b.wav')
    escribir(a, x)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a, '-af', ','.join(f), '-ac', '1', '-ar', str(SR), '-c:a', 'pcm_s16le', b], check=True)
    return leer(b)


def bucle(x, cruce):
    """Bucle sin costura: el final se funde con el principio (cruce de igual potencia) y se quita lo solapado."""
    import numpy as np
    n = int(cruce * SR)
    if n <= 0 or n * 2 >= len(x):
        return x
    t = np.linspace(0.0, 1.0, n)
    cab = x[:n] * np.sin(t * np.pi / 2) + x[-n:] * np.cos(t * np.pi / 2)
    return np.concatenate([cab, x[n:-n]])


def fundidos(x, entra_ms=3, sale_ms=30):
    import numpy as np
    a, b = int(SR * entra_ms / 1000), int(SR * sale_ms / 1000)
    y = x.copy()
    if a:
        y[:a] *= np.linspace(0, 1, a)
    if b:
        y[-b:] *= np.linspace(1, 0, b) ** 2
    return y


def callado(x, t, margen):
    """El instante más callado a menos de «margen» segundos de t: para cortar entre golpes y no en medio de uno."""
    import numpy as np
    n = int(SR * 0.005)
    i0, i1 = max(0, int((t - margen) * SR)), min(len(x), int((t + margen) * SR))
    if i1 - i0 < n * 2:
        return max(0.0, min(t, len(x) / SR))
    m = (i1 - i0) // n
    e = np.sqrt((x[i0:i0 + m * n].reshape(m, n) ** 2).mean(axis=1))
    return (i0 + (int(e.argmin()) + 0.5) * n) / SR


def viejo(nombre):
    """El sonido sintetizado que se sustituye (el de git), para copiar su nivel. None si es nuevo."""
    import numpy as np
    r = subprocess.run(['git', '-C', REPO, 'show', 'fad008d:assets/unreal/sonidos/%s.wav' % nombre], capture_output=True)
    if r.returncode != 0 or len(r.stdout) < 100:
        return None
    os.makedirs(os.path.join(CACHE, 'sintetizados'), exist_ok=True)
    p = os.path.join(CACHE, 'sintetizados', nombre + '.wav')
    open(p, 'wb').write(r.stdout)
    with wave.open(p, 'rb') as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64) / 32768.0
    return x


def montar_uno(e):
    import numpy as np
    wav, d = fuente(e)
    x = leer(wav)
    a, b = e.get('desde', 0.0), min(e.get('hasta', len(x) / SR), len(x) / SR)
    if e.get('ajusta', not e.get('bucle')):
        a, b = callado(x, a, e.get('margen', 0.06)), callado(x, b, e.get('margen', 0.06))
    x = x[int(a * SR):int(b * SR)]
    x = filtro(x, e.get('pasaaltos', 0), e.get('pasabajos', 0), e.get('filtro', ''))
    x = x - x.mean()
    if e.get('bucle'):
        x = bucle(x, e.get('cruce', 1.0))
    else:
        x = fundidos(x, e.get('entra_ms', 3), e.get('sale_ms', 30))
    v = viejo(e['nombre'])
    pico = np.abs(x).max() + 1e-9
    if e.get('bucle'):
        # los de ambiente, al mismo nivel medio que el sintetizado; con tope de pico
        ref = e['rms'] if 'rms' in e else (float(np.sqrt((v ** 2).mean())) if v is not None else 0.1)
        g = ref / (np.sqrt((x ** 2).mean()) + 1e-9)
    else:
        ref = e['pico'] if 'pico' in e else (float(np.abs(v).max()) if v is not None else 0.8)
        g = ref / pico
    g *= 10 ** (e.get('db', 0.0) / 20.0)
    if pico * g > 0.97:
        g = 0.97 / pico
    x = x * g
    if 'tope' in e:
        # chasquidos sueltos (una leña que salta) muy por encima del resto: se redondean a partir de «tope» dB
        t = 10 ** (e['tope'] / 20.0)
        r, m = 0.7 * t, np.abs(x)
        x = np.where(m > r, np.sign(x) * (r + (t - r) * np.tanh((m - r) / (t - r))), x)
    if 'sonniss' in e:
        os.makedirs(MONTADOS, exist_ok=True)      # fuera del repositorio: lo de Sonniss no se reparte
    escribir(os.path.join(MONTADOS if 'sonniss' in e else SONIDOS, e['nombre'] + '.wav'), x)
    print('%-18s %-10s %5.2f s  pico %5.1f dB  rms %5.1f dB%s' % (e['nombre'], ('fs ' + str(e['fs'])) if 'fs' in e else 'Sonniss', len(x) / SR, db(np.abs(x).max()), db(np.sqrt((x ** 2).mean())),
                                                                '' if v is not None else '  (nuevo)'))


def manifiesto(sonniss=False):
    return json.load(open(MANIFIESTO_SONNISS if sonniss else MANIFIESTO, encoding='utf-8'))


def montar(nombres, sonniss=False):
    for e in manifiesto(sonniss)['sonidos']:
        if nombres and e['nombre'] not in nombres:
            continue
        montar_uno(e)


def tabla():
    print('| Sonido del juego | Grabación | Autor | Freesound | Licencia |')
    print('|---|---|---|---|---|')
    for e in manifiesto()['sonidos']:
        _, d = bajar(e['fs'])
        print('| `%s` | %s | %s | [%s](%s) | CC0 1.0 |' % (e['nombre'], d['titulo'].replace('|', '/'), d['autor'], e['fs'], d['url']))


def escucha():
    """Una página sola (escucha.html, en la carpeta de lo bajado) para oír cada sonido antes (sintetizado) y después (grabado)."""
    import base64

    def mp3(ruta):
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', ruta, '-ac', '1', '-c:a', 'libmp3lame', '-b:a', '96k', '-f', 'mp3', '-'], capture_output=True, check=True)
        return 'data:audio/mpeg;base64,' + base64.b64encode(r.stdout).decode('ascii')

    filas = []
    for e in manifiesto()['sonidos']:
        _, d = bajar(e['fs'])
        viejo(e['nombre'])
        antes = os.path.join(CACHE, 'sintetizados', e['nombre'] + '.wav')
        rep = ' loop' if e.get('bucle') else ''
        filas.append('<tr><td><b>%s</b>%s</td><td>%s</td><td><audio controls%s preload="none" src="%s"></audio></td><td>%s<br><small>%s · <a href="%s">Freesound %s</a></small></td></tr>' % (
            e['nombre'], ' <small>(bucle)</small>' if e.get('bucle') else '',
            '<audio controls%s preload="none" src="%s"></audio>' % (rep, mp3(antes)) if os.path.exists(antes) else '<small>nuevo</small>',
            rep, mp3(os.path.join(SONIDOS, e['nombre'] + '.wav')), html.escape(d['titulo']), html.escape(d['autor']), d['url'], e['fs']))
    pag = ('<!DOCTYPE html><html lang="es"><meta charset="utf-8"><title>Tarsis: sonidos antes y después</title>'
           '<style>body{font:15px system-ui;margin:24px;background:#16181b;color:#e6e6e6}td{padding:6px 10px;border-bottom:1px solid #333;vertical-align:middle}'
           'audio{height:32px;width:260px}a{color:#8ab4f8}small{color:#aaa}</style>'
           '<h2>Tarsis: sonidos antes (sintetizado) y después (grabación CC0)</h2>'
           '<p>Los de bucle se repiten solos: así se oye si la costura se nota. Dime cuáles no te gustan y vuelven al sintetizado o busco otra grabación.</p>'
           '<table><tr><th>Sonido</th><th>Antes</th><th>Después</th><th>Grabación</th></tr>%s</table>') % ''.join(filas)
    # la prueba de voz (tools/sonido/prueba_voz_chatterbox.py), si está hecha
    voz = os.path.join(CACHE, 'voz')
    tomas = sorted(f for f in os.listdir(voz) if f.endswith('.wav')) if os.path.isdir(voz) else []
    if tomas:
        ahora = os.path.join(SONIDOS, 'voz_sanz_seque_2.wav')
        pag += ('<h2>Prueba de voz: Sanz, «Le tengo localizado. Salga y enseñe el pase.»</h2>'
                '<p>La de ahora es la voz del sistema con filtro de radio. Las tomas son de Chatterbox Multilingual (gratis, en este PC), '
                'con la voz que trae el modelo: no sustituyen nada todavía.</p><table>')
        if os.path.exists(ahora):
            pag += '<tr><td><b>Ahora</b></td><td><audio controls preload="none" src="%s"></audio></td></tr>' % mp3(ahora)
        for f in tomas:
            pag += '<tr><td><b>%s</b></td><td><audio controls preload="none" src="%s"></audio></td></tr>' % (f[:-4], mp3(os.path.join(voz, f)))
        pag += '</table>'
    pag += '</html>'
    p = os.path.join(CACHE, 'escucha.html')
    open(p, 'w', encoding='utf-8').write(pag)
    print(p, '%.1f MB' % (len(pag) / 1e6))


def escucha_sonniss():
    """escucha_sonniss.html: cada sonido montado con Sonniss al lado del sintetizado y del de Freesound que sustituye."""
    import base64

    def oir(ruta, rep):
        if not os.path.exists(ruta):
            return '<small>no hay</small>'
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', ruta, '-ac', '1', '-c:a', 'libmp3lame', '-b:a', '96k', '-f', 'mp3', '-'], capture_output=True, check=True)
        return '<audio controls%s preload="none" src="data:audio/mpeg;base64,%s"></audio>' % (rep, base64.b64encode(r.stdout).decode('ascii'))

    filas = []
    for e in manifiesto(sonniss=True)['sonidos']:
        _, d = pista(e['sonniss'])
        viejo(e['nombre'])
        rep = ' loop' if e.get('bucle') else ''
        filas.append('<tr><td><b>%s</b>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s<br><small>%s · %s</small></td></tr>' % (
            e['nombre'], ' <small>(bucle)</small>' if e.get('bucle') else '',
            oir(os.path.join(CACHE, 'sintetizados', e['nombre'] + '.wav'), rep), oir(os.path.join(SONIDOS, e['nombre'] + '.wav'), rep),
            oir(os.path.join(MONTADOS, e['nombre'] + '.wav'), rep), html.escape(d['titulo']), html.escape(d['autor']), html.escape(d['biblioteca'])))
    pag = ('<!DOCTYPE html><html lang="es"><meta charset="utf-8"><title>Tarsis: sonidos de Sonniss</title>'
           '<style>body{font:15px system-ui;margin:24px;background:#16181b;color:#e6e6e6}td,th{padding:6px 10px;border-bottom:1px solid #333;vertical-align:middle;text-align:left}'
           'audio{height:32px;width:220px}small{color:#aaa}</style>'
           '<h2>Tarsis: los sonidos montados con el lote GDC 2026 de Sonniss</h2>'
           '<p>El juego de este PC usa ya la columna «Sonniss». Si alguno te gusta menos que el de Freesound, dímelo y vuelve al anterior. '
           'Los de bucle se repiten solos: así se oye si la costura se nota.</p>'
           '<table><tr><th>Sonido</th><th>Sintetizado</th><th>Freesound (CC0)</th><th>Sonniss</th><th>Pista</th></tr>%s</table></html>') % ''.join(filas)
    p = os.path.join(CACHE, 'escucha_sonniss.html')
    open(p, 'w', encoding='utf-8').write(pag)
    print(p, '%.1f MB' % (len(pag) / 1e6))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    if a[0] == 'buscar':
        dur, n, pag, resto = None, 15, 1, []
        i = 1
        while i < len(a):
            if a[i] == '--dur':
                dur = (a[i + 1], a[i + 2]); i += 3
            elif a[i] == '--n':
                n = int(a[i + 1]); i += 2
            elif a[i] == '--pag':
                pag = int(a[i + 1]); i += 2
            else:
                resto.append(a[i]); i += 1
        buscar(' '.join(resto), dur, n, pag)
    elif a[0] == 'ficha':
        for n in a[1:]:
            ficha(n)
    elif a[0] == 'mirar':
        if a[1].startswith('sonniss:'):      # el nombre puede llevar espacios: los números del final son desde/hasta
            num = [float(v) for v in a[2:] if re.fullmatch(r'[0-9.]+', v)][-2:]
            txt = ' '.join(a[1:len(a) - len(num)])
            mirar(txt, *(num + [None, None])[:2])
        else:
            mirar(a[1], float(a[2]) if len(a) > 2 else None, float(a[3]) if len(a) > 3 else None)
    elif a[0] == 'montar':
        montar(a[1:])
    elif a[0] == 'montar-sonniss':
        montar(a[1:], sonniss=True)
    elif a[0] == 'sacar':
        for e in manifiesto(sonniss=True)['sonidos']:
            print(e['nombre'], '<-', pista(e['sonniss'])[1]['titulo'])
    elif a[0] == 'tabla':
        tabla()
    elif a[0] == 'escucha':
        escucha()
    elif a[0] == 'escucha-sonniss':
        escucha_sonniss()
