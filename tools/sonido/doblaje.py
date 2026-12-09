# -*- coding: utf-8 -*-
"""Doblaje de los guardias de Tarsis: una voz de base (la de Andres, con su permiso) y un reparto de voces distintas.

Tanda de audio (07-12-2026). Gratis y en este PC: Chatterbox Multilingual (Resemble AI, licencia MIT), en CPU.

Cómo se hace que suenen a personas distintas y no a la misma voz con filtro:

 1. De la grabación de base se hace una MUESTRA para cada personaje, cambiándole por separado el tamaño de la
    garganta (formantes), la altura (tono) y el ritmo, con Rubber Band (ffmpeg). El sargento, más grande y más grave;
    Ramos, que tiene diecinueve años, más pequeño y más agudo.
 2. Chatterbox CLONA esa muestra y dice la frase con ella. Como la voz la vuelve a hacer el modelo entera, lo que sale
    es una voz nueva y natural, no la de base estirada.
 3. Cada personaje lleva además su manera de decir: cuánta emoción (exaggeration), cuánto se ciñe y a qué paso
    (cfg_weight), cuánto varía (temperature) y un retoque final de color (edad) y de ritmo.
 4. Lo de siempre: se recorta el silencio y las frases por radio pasan por el filtro de radio de generar_voces.py.

Nada va al juego hasta que se pida (--al-juego): todo sale en C:\\LostHorizon\\audio-libre\\voz\\doblaje, con una hoja
de escucha (doblaje.html) que pone cada voz nueva al lado de la de ahora (la del sistema).

    PY=C:\\LostHorizon\\audio-libre\\chatterbox-venv\\Scripts\\python.exe
    $PY tools/sonido/doblaje.py base                     (prepara la voz de base: la de Andres si está, o la del modelo)
    $PY tools/sonido/doblaje.py prueba sanz ibarra ramos (unas frases de esos tres)
    $PY tools/sonido/doblaje.py prueba                   (una frase de cada uno de los diez)
    $PY tools/sonido/doblaje.py todo [--al-juego]        (todas las frases de todos)
    $PY tools/sonido/doblaje.py todo --seguir            (sigue donde se quedó: no repite las que ya están)
    $PY tools/sonido/doblaje.py al-juego                 (copia lo hecho a assets/unreal/sonidos)
    $PY tools/sonido/doblaje.py hoja                     (rehace la hoja de escucha con lo que haya)
    $PY tools/sonido/doblaje.py hoja --caracter          (la hoja, solo con las frases de la tanda «IA de guardias más humana»)

Las grabaciones de Andres se buscan en C:\\LostHorizon\\voz-andres y en C:\\LostHorizon\\audio-libre\\voz (wav, m4a, mp3...).
Son suyas y para esto: no van a git ni a Drive.
"""
import base64, html, json, os, subprocess, sys, time, wave

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
REPO = os.path.dirname(os.path.dirname(AQUI))
SONIDOS = os.path.join(REPO, 'assets', 'unreal', 'sonidos')
VOZ = r'C:\LostHorizon\audio-libre\voz'
SALIDA = os.path.join(VOZ, 'doblaje')
MUESTRAS = os.path.join(VOZ, 'muestras')
DE_ANDRES = (r'C:\LostHorizon\voz-andres', VOZ)
SR_REF = 44100
ANTES = 'C:/LostHorizon/voces_backup/sapi_20261207'      # las voces del sistema que había, para comparar y para volver atrás

# Lo que se le hace decir al modelo para tener una voz de base cuando no hay grabación (unos 12 s)
TEXTO_BASE = ('Sin novedad en el control. Son las dos y cuarto de la madrugada, llueve desde las once '
              'y no ha pasado nadie por la puerta norte. El relevo llega a las tres.')

# El reparto. formante: tamaño de la voz (menos de 1, garganta más grande); tono: altura; ritmo: velocidad de la
# muestra; exag, cfg, temp: los mandos de Chatterbox; color: retoque final (ffmpeg); paso: ritmo final.
REPARTO = {
    'ibarra':    dict(quien='El sargento. Cincuenta años, de ordenanza, seco: no levanta la voz.',
                      formante=0.93, tono=0.88, ritmo=0.94, exag=0.30, cfg=0.30, temp=0.65, paso=0.97,
                      color='equalizer=f=160:t=q:w=1.0:g=3,equalizer=f=3200:t=q:w=1.2:g=-2'),
    'moya':      dict(quien='El cabo. Treinta y tantos, cansado, con algo que callar.',
                      formante=0.98, tono=0.96, ritmo=0.98, exag=0.45, cfg=0.45, temp=0.75, paso=1.0,
                      color='equalizer=f=250:t=q:w=1.0:g=1.5'),
    'peris':     dict(quien='Joven y nervioso: habla deprisa y se le va la voz arriba.',
                      formante=1.05, tono=1.10, ritmo=1.06, exag=0.70, cfg=0.55, temp=0.85, paso=1.04,
                      color='equalizer=f=2800:t=q:w=1.0:g=2'),
    'vega':      dict(quien='Tranquilo, de pueblo, voz llena. No se altera.',
                      formante=0.96, tono=0.93, ritmo=0.95, exag=0.35, cfg=0.40, temp=0.70, paso=0.98,
                      color='equalizer=f=200:t=q:w=1.0:g=2'),
    'ramos':     dict(quien='Julián Ramos, el cuartelero. Diecinueve años: la voz más joven de la base.',
                      formante=1.08, tono=1.16, ritmo=1.05, exag=0.60, cfg=0.50, temp=0.80, paso=1.03,
                      color='equalizer=f=3000:t=q:w=1.0:g=2.5,equalizer=f=180:t=q:w=1.0:g=-2'),
    'centinela': dict(quien='El centinela de torre: lejos, grave, sin cara.',
                      formante=0.91, tono=0.85, ritmo=0.93, exag=0.30, cfg=0.35, temp=0.65, paso=0.96,
                      color='equalizer=f=140:t=q:w=1.0:g=3,lowpass=f=5200'),
    'lobato':    dict(quien='El veterano de la garita. Lento, ronco, de vuelta de todo.',
                      formante=0.95, tono=0.90, ritmo=0.90, exag=0.40, cfg=0.30, temp=0.75, paso=0.94,
                      color='equalizer=f=220:t=q:w=1.0:g=2,equalizer=f=4000:t=q:w=1.0:g=-3'),
    'sanz':      dict(quien='De reglamento: claro, cortante, trata de usted.',
                      formante=1.02, tono=1.03, ritmo=1.02, exag=0.35, cfg=0.35, temp=0.65, paso=1.02,
                      color='equalizer=f=2200:t=q:w=1.0:g=2'),
    'carmona':   dict(quien='El del mus: socarrón, arrastra las palabras.',
                      formante=0.99, tono=0.95, ritmo=0.93, exag=0.55, cfg=0.40, temp=0.85, paso=0.97,
                      color='equalizer=f=300:t=q:w=1.0:g=1.5'),
    'central':   dict(quien='La central, por radio: voz de oficina, de madrugada.',
                      formante=1.00, tono=0.99, ritmo=1.0, exag=0.30, cfg=0.40, temp=0.65, paso=1.0, color=''),
}
SEMILLA = {g: 1983 + i * 7 for i, g in enumerate(REPARTO)}


def ff(args):
    subprocess.run(['ffmpeg', '-v', 'error', '-y'] + args, check=True)


# ------------------------------------------------------------------ la voz de base
def grabaciones():
    """Las grabaciones de Andres que haya (no las que salen de aquí)."""
    out = []
    for c in DE_ANDRES:
        if not os.path.isdir(c):
            continue
        for f in sorted(os.listdir(c)):
            if f.lower().endswith(('.wav', '.m4a', '.mp3', '.ogg', '.flac', '.aac', '.wma', '.opus', '.mp4', '.3gp', '.amr')) and not f.startswith(('sanz_chatterbox', 'base', '_')):
                out.append(os.path.join(c, f))
    return out


def leer(ruta):
    import numpy as np
    with wave.open(ruta, 'rb') as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64) / 32768.0
        if w.getnchannels() > 1:
            x = x.reshape(-1, w.getnchannels()).mean(axis=1)
    return x, sr


def escribir(ruta, x, sr):
    import numpy as np
    with wave.open(ruta, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def mejor_tramo(x, sr, dura=11.0):
    """El tramo de «dura» segundos con más voz (Chatterbox solo mira los diez primeros de la muestra)."""
    import numpy as np
    n = int(sr * 0.05)
    m = len(x) // n
    if m * 0.05 <= dura:
        return x
    e = np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(axis=1))
    hablado = (e > 0.1 * np.percentile(e, 95)).astype(float)
    k = int(dura / 0.05)
    c = np.convolve(hablado, np.ones(k), 'valid')
    i = int(c.argmax())
    return x[i * n:(i + k) * n]


DFN = r'C:\LostHorizon\audio-libre\dfn-venv\Scripts\deepFilter.exe'      # DeepFilterNet (gratis), en su entorno aparte


def niveles(x, sr):
    """(nivel de la voz, nivel del fondo) en dB: percentiles 90 y 8 de la envolvente."""
    import numpy as np
    n = int(sr * 0.05)
    e = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(axis=1) + 1e-12)
    return 20 * np.log10(np.percentile(e, 90) + 1e-9), 20 * np.log10(np.percentile(e, 8) + 1e-9)


def base(modelo=None):
    """Prepara C:\\...\\voz\\base.wav: la mejor grabación de Andres (limpia de graves, a nivel) o, si no hay, la voz del modelo."""
    import numpy as np
    os.makedirs(VOZ, exist_ok=True)
    destino, nota = os.path.join(VOZ, 'base.wav'), os.path.join(VOZ, 'base.json')
    g = grabaciones()
    if g:
        # Cada grabación: a 48 kHz, sin graves, subida hasta que la voz ande por -20 dB (las de la Grabadora de Windows
        # del 07-12-2026 venían 50 dB bajas), limpia de fondo con DeepFilterNet y recortada. Luego se ordenan por
        # brillo (cuánto queda entre 1 y 6 kHz: las más bajas llegan sin agudos) y se pegan las buenas, la mejor
        # delante, porque Chatterbox solo mira los diez primeros segundos.
        trabajo = os.path.join(VOZ, 'limpio')
        os.makedirs(trabajo, exist_ok=True)
        tomas = []
        for n, f in enumerate(g):
            a = os.path.join(trabajo, 'toma_%d.wav' % n)
            ff(['-i', f, '-ac', '1', '-ar', '48000', '-af', 'highpass=f=70', '-c:a', 'pcm_s16le', a])
            x, sr = leer(a)
            voz0, fondo0 = niveles(x, sr)
            sube = min(60.0, max(0.0, -20.0 - voz0))
            ff(['-i', f, '-ac', '1', '-ar', '48000', '-af', 'highpass=f=70,volume=%.1fdB,alimiter=limit=0.95' % sube, '-c:a', 'pcm_s16le', a])
            limpia = a
            if os.path.exists(DFN):
                r = subprocess.run([DFN, a, '-o', trabajo], capture_output=True)
                b = os.path.join(trabajo, 'toma_%d_DeepFilterNet3.wav' % n)
                if r.returncode == 0 and os.path.exists(b):
                    limpia = b
            x, sr = leer(limpia)
            e = np.abs(x) > 0.03 * np.abs(x).max()
            x = x[max(0, int(np.argmax(e)) - int(0.05 * sr)):len(x) - int(np.argmax(e[::-1])) + int(0.1 * sr)]
            voz1, _ = niveles(x, sr)
            x = np.clip(x * 10 ** ((-20.0 - voz1) / 20.0), -0.97, 0.97)
            nf = 1 << int(np.log2(len(x)))
            X = np.abs(np.fft.rfft(x[:nf])) ** 2
            fr = np.fft.rfftfreq(nf, 1.0 / sr)
            brillo = float(X[(fr >= 1000) & (fr < 6000)].sum() / (X.sum() + 1e-12))
            tomas.append({'fichero': f, 'segundos': round(len(x) / sr, 1), 'voz_db': round(voz0, 1), 'voz_sobre_fondo_db': round(voz0 - fondo0, 1),
                          'subida_db': round(sube, 1), 'brillo': round(brillo, 4), 'limpiada': limpia != a, 'x': x, 'sr': sr})
        tomas.sort(key=lambda t: -t['brillo'])
        buenas = [t for t in tomas if t['brillo'] >= 0.25 * tomas[0]['brillo']]
        trozos, total = [], 0.0
        for t in buenas:
            trozos += [t['x'], np.zeros(int(0.3 * t['sr']))]
            total += t['segundos'] + 0.3
            t['usada'] = True
            if total >= 11.0:
                break
        tmp = os.path.join(VOZ, '_tmp.wav')
        escribir(tmp, np.concatenate(trozos), 48000)
        ff(['-i', tmp, '-ac', '1', '-ar', str(SR_REF), '-c:a', 'pcm_s16le', destino])
        info = [{k: v for k, v in t.items() if k not in ('x', 'sr')} for t in tomas]
        json.dump({'de': 'andres', 'segundos': round(total, 1), 'tomas': info}, open(nota, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('voz de base: la de Andres, %.1f s de %d tomas (de %d)' % (total, len([t for t in tomas if t.get('usada')]), len(tomas)))
        for t in info:
            print('   %-22s %4.1f s  voz a %5.1f dB (subida %2.0f dB)  voz sobre fondo %2.0f dB  brillo %.3f  %s' % (
                os.path.basename(t['fichero']), t['segundos'], t['voz_db'], t['subida_db'], t['voz_sobre_fondo_db'], t['brillo'], 'USADA' if t.get('usada') else 'no'))
    else:
        modelo = modelo or cargar()
        import torch
        torch.manual_seed(7)
        y = modelo.generate(TEXTO_BASE, language_id='es', exaggeration=0.4, cfg_weight=0.4).squeeze().detach().cpu().numpy()
        tmp = os.path.join(VOZ, '_tmp.wav')
        escribir(tmp, y, modelo.sr)
        ff(['-i', tmp, '-ac', '1', '-ar', str(SR_REF), '-c:a', 'pcm_s16le', destino])
        json.dump({'de': 'modelo'}, open(nota, 'w', encoding='utf-8'))
        print('voz de base: la del modelo (no hay grabaciones de Andres todavía), %.1f s' % (len(y) / modelo.sr))
    # las muestras del reparto dependen de la base: se rehacen
    if os.path.isdir(MUESTRAS):
        for f in os.listdir(MUESTRAS):
            os.remove(os.path.join(MUESTRAS, f))
    return modelo


def de_quien():
    try:
        return json.load(open(os.path.join(VOZ, 'base.json'), encoding='utf-8'))['de']
    except Exception:
        return None


def muestra(g):
    """La muestra del personaje: la base con otro tamaño de voz, otra altura y otro ritmo."""
    os.makedirs(MUESTRAS, exist_ok=True)
    p = os.path.join(MUESTRAS, g + '.wav')
    if os.path.exists(p):
        return p
    r = REPARTO[g]
    pasos = []
    if abs(r['formante'] - 1.0) > 1e-3:
        pasos.append('rubberband=pitch=%.4f:formant=shifted:pitchq=quality' % r['formante'])      # garganta y altura a la vez
    resto = r['tono'] / r['formante']
    if abs(resto - 1.0) > 1e-3 or abs(r['ritmo'] - 1.0) > 1e-3:
        pasos.append('rubberband=pitch=%.4f:tempo=%.4f:formant=preserved:pitchq=quality' % (resto, r['ritmo']))   # y la altura, a su sitio
    ff(['-i', os.path.join(VOZ, 'base.wav')] + (['-af', ','.join(pasos)] if pasos else []) + ['-ac', '1', '-ar', str(SR_REF), '-c:a', 'pcm_s16le', p])
    x, sr = leer(p)                      # Rubber Band se pasa un poco de pico: a 0,9
    escribir(p, x / (abs(x).max() + 1e-9) * 0.9, sr)
    return p


# ------------------------------------------------------------------ decir
def cargar():
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    t0 = time.time()
    m = ChatterboxMultilingualTTS.from_pretrained(device='cpu')
    print('modelo cargado en %.0f s' % (time.time() - t0), flush=True)
    return m


def frases(g):
    """(clave, texto con tildes, por radio) de todo lo que dice ese personaje, como en generar_voces.py."""
    import generar_voces as V
    if g == 'central':
        return [(k, t, True) for k, t in V.FRASES_CENTRAL.items()]
    return V.frases_de(g)


def decir(modelo, g, lista, al_juego=False, seguir=False):
    """Genera esas frases (clave, texto, por radio) con la voz del personaje g. seguir: no repite las que ya están."""
    import numpy as np, torch
    import generar_voces as V
    r = REPARTO[g]
    os.makedirs(os.path.join(SALIDA, g), exist_ok=True)
    modelo.prepare_conditionals(muestra(g), exaggeration=r['exag'])
    for i, (k, texto, por_radio) in enumerate(lista):
        nombre = 'voz_%s_%s' % (g, k)
        if seguir and os.path.exists(os.path.join(SALIDA, g, nombre + '.wav')):
            continue
        t0 = time.time()
        # Chatterbox a veces arrastra una frase o le cuelga una cola: lo que dura cada toma se compara con lo que
        # debería durar esa frase dicha a ritmo normal, y si se sale se repite con otra semilla (hasta cuatro tomas).
        # (las cortas las repite enteras, «Lo he perdido. Lo he perdido.»: por eso el tope va justo, con sitio para las pausas)
        pausas = 0.5 * texto.count('...') + 0.25 * max(0, sum(texto.count(c) for c in '.!?') - 3 * texto.count('...') - 1)
        maximo, minimo = (0.075 * len(texto) + 0.6 + pausas) / r['paso'], 0.04 * len(texto)
        mejor = None
        for toma in range(4):
            torch.manual_seed(SEMILLA[g] + sum(map(ord, k)) + 101 * toma + 977 * int(os.environ.get('DOBLAJE_SEMILLA', 0)))
            # de la tercera toma en adelante, más pegado al texto y con menos azar
            y = modelo.generate(texto, language_id='es', exaggeration=r['exag'], cfg_weight=r['cfg'] + (0.15 if toma >= 2 else 0.0),
                                temperature=r['temp'] - (0.1 if toma >= 2 else 0.0)).squeeze().detach().cpu().numpy()
            a, b = os.path.join(SALIDA, '_a.wav'), os.path.join(SALIDA, '_b.wav')
            escribir(a, y, modelo.sr)
            filtros = [f for f in (r['color'], 'atempo=%.3f' % r['paso'] if abs(r['paso'] - 1.0) > 1e-3 else '') if f]
            ff(['-i', a] + (['-af', ','.join(filtros)] if filtros else []) + ['-ac', '1', '-ar', '24000', '-c:a', 'pcm_s16le', b])
            x, sr = leer(b)
            x = V.recortar(x, sr)
            dura = len(x) / sr
            fuera = 0.0 if minimo <= dura <= maximo else (dura - maximo if dura > maximo else 10.0 + minimo - dura)
            if mejor is None or fuera < mejor[0]:
                mejor = (fuera, x, toma)
            if fuera == 0.0:
                break
        fuera, x, toma = mejor
        if por_radio:
            x = V.radio(x, sr)
        x = x / (np.abs(x).max() + 1e-9) * (0.75 if por_radio else 0.85)
        escribir(os.path.join(SALIDA, g, nombre + '.wav'), x, sr)
        if al_juego:
            escribir(os.path.join(SONIDOS, nombre + '.wav'), x, sr)
        print('%-28s %4.1f s de voz en %3.0f s%s   «%s»' % (nombre, len(x) / sr, time.time() - t0,
              ('  (toma %d%s)' % (toma + 1, ', SIGUE LARGA O CORTA' if fuera else '')) if toma or fuera else '', texto), flush=True)


# ------------------------------------------------------------------ la hoja de escucha
def mp3(ruta):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', ruta, '-ac', '1', '-c:a', 'libmp3lame', '-b:a', '96k', '-f', 'mp3', '-'], capture_output=True, check=True)
    return 'data:audio/mpeg;base64,' + base64.b64encode(r.stdout).decode('ascii')


def hoja():
    import generar_voces as V
    quien = {'andres': 'la voz de Andres', 'modelo': 'la voz que trae el modelo (todavía no hay grabación de Andres)'}.get(de_quien(), '?')
    partes = ['<!DOCTYPE html><html lang="es"><meta charset="utf-8"><title>Tarsis: el doblaje de los guardias</title>'
              '<style>body{font:15px system-ui;margin:24px;background:#16181b;color:#e6e6e6;max-width:1100px}td{padding:5px 10px;border-bottom:1px solid #333;vertical-align:middle}'
              'audio{height:32px;width:250px}small{color:#aaa}h3{margin:26px 0 4px}</style>'
              '<h2>Tarsis: el doblaje de los guardias</h2>'
              '<p>Voz de base: <b>%s</b>. De ella sale una muestra distinta para cada personaje (tamaño de la voz, altura y ritmo) '
              'y Chatterbox la clona para decir cada frase. A la izquierda, la voz de ahora (la del sistema); a la derecha, la nueva. '
              'De cada guardia se enseñan sus frases propias; las demás están en %s.</p>' % (quien, html.escape(SALIDA))]
    if os.path.exists(os.path.join(VOZ, 'base.wav')):
        partes.append('<p>La voz de base: <audio controls preload="none" src="%s"></audio></p>' % mp3(os.path.join(VOZ, 'base.wav')))
    for g, r in REPARTO.items():
        d = os.path.join(SALIDA, g)
        hechas = sorted(f for f in os.listdir(d) if f.endswith('.wav')) if os.path.isdir(d) else []
        if not hechas:
            continue
        if '--caracter' in sys.argv:     # solo las de la tanda «IA de guardias más humana» (y las cinco de la central)
            hechas = [f for f in hechas if f[len('voz_%s_' % g):-4] in (V.CLAVES_CARACTER + ('aguardo', 'enterado', 'novedades', 'nocontesta', 'parejas'))]
            if not hechas:
                continue
        elif len(hechas) > 12:      # con todo hecho la hoja pesaría 20 MB: de cada uno, sus siete frases propias (y la central entera)
            hechas = [f for f in hechas if f[len('voz_%s_' % g):-4] in V.CLAVES_PERSONALES] or hechas
        textos = {k: t for k, t, _ in frases(g)}
        partes.append('<h3>%s</h3><small>%s &nbsp;·&nbsp; tamaño %.2f, altura %.2f, ritmo %.2f, emoción %.2f, paso %.2f</small>' % (
            g.capitalize(), html.escape(r['quien']), r['formante'], r['tono'], r['ritmo'], r['exag'], r['cfg']))
        m = os.path.join(MUESTRAS, g + '.wav')
        partes.append('<table>')
        if os.path.exists(m):
            partes.append('<tr><td><small>su muestra</small></td><td></td><td><audio controls preload="none" src="%s"></audio></td></tr>' % mp3(m))
        for f in hechas:
            k = f[len('voz_%s_' % g):-4]
            ahora = os.path.join(ANTES, f) if os.path.exists(os.path.join(ANTES, f)) else os.path.join(SONIDOS, f)
            partes.append('<tr><td>«%s»<br><small>%s</small></td><td>%s</td><td><audio controls preload="none" src="%s"></audio></td></tr>' % (
                html.escape(textos.get(k, k)), k, '<audio controls preload="none" src="%s"></audio>' % mp3(ahora) if os.path.exists(ahora) else '', mp3(os.path.join(d, f))))
        partes.append('</table>')
    partes.append('</html>')
    p = os.path.join(r'C:\LostHorizon\audio-libre', 'doblaje_caracter.html' if '--caracter' in sys.argv else 'doblaje.html')
    open(p, 'w', encoding='utf-8').write(''.join(partes))
    print(p, '%.1f MB' % (os.path.getsize(p) / 1e6))


# ------------------------------------------------------------------
PRUEBA = ('quienva', 'seque_2', 'intruso')      # dos de viva voz y una por radio


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if not a:
        raise SystemExit(__doc__)
    if a[0] == 'hoja':
        hoja()
    elif a[0] == 'base':
        base()
    elif a[0] in ('prueba', 'todo'):
        quienes = a[1:] or list(REPARTO)
        modelo = cargar()
        if not os.path.exists(os.path.join(VOZ, 'base.wav')) or (grabaciones() and de_quien() != 'andres'):
            base(modelo)
        for g in quienes:
            todas = frases(g)
            if a[0] == 'prueba':
                claves = PRUEBA if len(a) > 1 else PRUEBA[:1]
                todas = [f for f in todas if f[0] in claves] or todas[:1]
            decir(modelo, g, todas, al_juego='--al-juego' in sys.argv, seguir='--seguir' in sys.argv)
        hoja()
    elif a[0] == 'al-juego':
        # copia a assets/unreal/sonidos lo que haya en la carpeta del doblaje (después de repetir alguna suelta)
        import shutil
        n = 0
        for g in REPARTO:
            d = os.path.join(SALIDA, g)
            for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
                if f.endswith('.wav'):
                    shutil.copyfile(os.path.join(d, f), os.path.join(SONIDOS, f)); n += 1
        print('%d voces copiadas a %s' % (n, SONIDOS))
