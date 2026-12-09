# -*- coding: utf-8 -*-
r"""Repasa el doblaje de oído, sin oírlo: transcribe cada voz con Whisper y la compara con lo que tenía que decir.

Chatterbox (tools/sonido/doblaje.py) a veces repite el final de la frase («Voy contigo. Voy contigo.») o se come una
palabra, y con cien voces nuevas no se pueden escuchar todas. Esto las transcribe una a una y dice cuáles no cuadran.
Con --recortar, a las que dicen bien la frase y luego repiten la cola se les corta la voz donde acaba lo que tenían que
decir (con los tiempos de palabra de Whisper); las de radio conservan el chasquido de soltar el botón. El original se
guarda en doblaje/_antes_de_recortar, y la voz recortada se copia también a assets/unreal/sonidos.

Usa el Whisper de este PC (el de la carpeta ia-local del usuario, con la gráfica):

    W=%USERPROFILE%\ia-local\whisper-venv\Scripts\python.exe
    $W tools/sonido/repasar_voces.py                       (todas las voces que haya en la carpeta del doblaje)
    $W tools/sonido/repasar_voces.py bah,mirar,aguardo     (solo esas frases)
    $W tools/sonido/repasar_voces.py bah,mirar --recortar  (y corta las colas repetidas)

Los nombres propios los oye a su manera («Ibarra» -> «y barra»): eso no es un fallo de la voz. Las que salgan mal dichas
de verdad se repiten con otra semilla: DOBLAJE_SEMILLA=1 y doblaje.py todo --seguir, tras borrar el wav.
Las voces no van a git ni a Drive; esto, que es solo la herramienta, sí.
"""
import difflib, glob, os, re, shutil, site, sys, unicodedata, wave

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
SONIDOS = os.path.join(os.path.dirname(os.path.dirname(AQUI)), 'assets', 'unreal', 'sonidos')
SALIDA = r'C:\LostHorizon\audio-libre\voz\doblaje'
COPIA = os.path.join(SALIDA, '_antes_de_recortar')
MARGEN = float(os.environ.get('MARGEN', '0.10'))      # segundos que se dejan tras la última palabra buena


def norm(s):
    s = unicodedata.normalize('NFD', s.lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9 ]', ' ', s).split()


def lista(solo):
    """(ruta, texto, por radio) de cada voz hecha, con el texto de generar_voces.py."""
    import generar_voces as V
    out = []
    for g in list(V.GUARDIAS) + ['central']:
        frases = [(k, t, True) for k, t in V.FRASES_CENTRAL.items()] if g == 'central' else V.frases_de(g)
        for k, t, r in frases:
            p = os.path.join(SALIDA, g, 'voz_%s_%s.wav' % (g, k))
            if os.path.exists(p) and (not solo or k in solo):
                out.append((p, t, bool(r)))
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    solo = set(a[0].split(',')) if a else None
    recortar = '--recortar' in sys.argv
    for sp in site.getsitepackages():          # las DLL de CUDA que instala pip
        for d in glob.glob(os.path.join(sp, 'nvidia', '*', 'bin')):
            os.add_dll_directory(d)
            os.environ['PATH'] = d + os.pathsep + os.environ['PATH']
    import numpy as np
    from faster_whisper import WhisperModel
    try:
        m = WhisperModel('large-v3-turbo', device='cuda', compute_type='float16')
    except Exception as e:
        print('(sin gráfica: %s; va con el procesador)' % e)
        m = WhisperModel('large-v3-turbo', device='cpu', compute_type='int8')
    voces = lista(solo)
    bien = cortadas = 0
    for ruta, texto, radio in voces:
        nombre = os.path.basename(ruta)
        segs, _ = m.transcribe(ruta, language='es', vad_filter=False, beam_size=5, word_timestamps=True)
        pal = [(''.join(norm(w.word)), w.end) for s in segs for w in s.words]
        pal = [p for p in pal if p[0]]
        E, H = norm(texto), [p[0] for p in pal]
        r = difflib.SequenceMatcher(None, E, H).ratio()
        if r >= 0.999:
            bien += 1
            continue
        cola = len(H) > len(E) and difflib.SequenceMatcher(None, E, H[:len(E)]).ratio() >= 0.8
        print('%.2f %-28s «%s» -> «%s»%s' % (r, nombre, texto, ' '.join(H), '   (repite la cola)' if cola else ''))
        if not (recortar and cola):
            continue
        w = wave.open(ruta); sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0; w.close()
        fin = min(len(x), int((pal[len(E) - 1][1] + MARGEN) * sr))
        clic = int(0.09 * sr) if radio else 0
        if fin >= len(x) - clic - int(0.15 * sr):
            continue
        os.makedirs(COPIA, exist_ok=True)
        if not os.path.exists(os.path.join(COPIA, nombre)):
            shutil.copyfile(ruta, os.path.join(COPIA, nombre))
        y = x[:fin].copy()
        f = int(0.04 * sr)
        y[-f:] *= np.linspace(1.0, 0.0, f)
        if radio:
            y = np.concatenate([y, x[-clic:]])
        for destino in (ruta, os.path.join(SONIDOS, nombre)):
            o = wave.open(destino, 'wb'); o.setnchannels(1); o.setsampwidth(2); o.setframerate(sr)
            o.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); o.close()
        cortadas += 1
        print('     recortada de %.1f a %.1f s' % (len(x) / sr, len(y) / sr))
    print('%d voces: %d dicen justo lo escrito%s' % (len(voces), bien, '; %d recortadas' % cortadas if recortar else ''))


if __name__ == '__main__':
    main()
