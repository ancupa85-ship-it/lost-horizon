# -*- coding: utf-8 -*-
"""Repasa el doblaje sin oírlo: Whisper transcribe cada frase y se compara con lo que tenía que decir.

Chatterbox a veces se come una palabra, repite o deja una cola. Esto no juzga si la voz gusta (eso es de Andres), solo
si se entiende lo que hay que entender. Las que salen por debajo del listón se listan, y con --borrar se quitan para
que «doblaje.py todo --seguir» las vuelva a decir con otra semilla (variable DOBLAJE_SEMILLA).

    C:/Users/ancup/ia-local/whisper-venv/Scripts/python.exe tools/sonido/doblaje_repaso.py [--cpu] [--borrar] [guardia ...]
    ... doblaje_repaso.py --prologo [--cpu] [--borrar] [personaje ...]     las del prólogo (voces_prologo.py)

Con la gráfica tarda un par de minutos; con --cpu, bastante más (para cuando Andres está jugando).
"""
import difflib, json, os, re, sys, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import doblaje as D


def llano(s):
    s = unicodedata.normalize('NFD', s.lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]+', ' ', s)).strip()


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    import glob, site
    for sp in site.getsitepackages():      # las DLL de CUDA instaladas con pip (cublas, cudnn), como en transcribir.py
        for d in glob.glob(os.path.join(sp, 'nvidia', '*', 'bin')):
            os.add_dll_directory(d)
            os.environ['PATH'] = d + os.pathsep + os.environ['PATH']
    from faster_whisper import WhisperModel
    PROLOGO = '--prologo' in sys.argv       # las del prólogo (voces_prologo.py): otros personajes y otras frases
    if PROLOGO:
        import voces_prologo as VP
        VP.instalar()
    quienes = [a for a in sys.argv[1:] if not a.startswith('--')] or (VP.quienes() if PROLOGO else list(D.REPARTO))
    modelo = None
    if '--cpu' not in sys.argv:
        try:
            modelo = WhisperModel('large-v3-turbo', device='cuda', compute_type='float16')
        except Exception:
            modelo = None
    if modelo is None:
        modelo = WhisperModel('large-v3-turbo', device='cpu', compute_type='int8')
    notas, malas = {}, []
    for g in quienes:
        for k, texto, por_radio in D.frases(g):
            f = os.path.join(D.SALIDA, g, 'voz_%s_%s.wav' % (g, k))
            if not os.path.exists(f):
                print('FALTA  voz_%s_%s' % (g, k))
                malas.append(f)
                continue
            segs, _ = modelo.transcribe(f, language='es', vad_filter=False, beam_size=5, condition_on_previous_text=False)
            oido = ' '.join(s.text.strip() for s in segs)
            a, b = llano(texto), llano(oido)
            r = difflib.SequenceMatcher(None, a, b).ratio()
            # las de una o dos palabras («¡Eh!», «¡Toma!») se le escapan a Whisper: basta con que oiga algo parecido
            liston = 0.45 if len(a) < 12 else (0.62 if por_radio else 0.72)
            notas['voz_%s_%s' % (g, k)] = {'texto': texto, 'oido': oido, 'parecido': round(r, 2)}
            if '--cortar' in sys.argv and not por_radio and b.startswith(a) and len(b) > 1.5 * len(a) + 3:
                # dicha dos veces y no hay semilla que lo arregle: se corta donde acaba la primera (Whisper da el
                # instante de cada palabra) y se deja con su nivel
                import numpy as np
                segs, _ = modelo.transcribe(f, language='es', vad_filter=False, beam_size=5, condition_on_previous_text=False, word_timestamps=True)
                palabras = [w for s in segs for w in s.words]
                n = len(a.split())
                if len(palabras) > n:
                    x, sr = D.leer(f)
                    fin = min(len(x), int((palabras[n - 1].end + 0.5 * max(0.0, palabras[n].start - palabras[n - 1].end) + 0.03) * sr))
                    x = x[:fin].copy()
                    m = int(0.04 * sr)
                    x[-m:] *= np.linspace(1.0, 0.0, m)
                    D.escribir(f, x / (np.abs(x).max() + 1e-9) * 0.85, sr)
                    print('cortada a %.2f s  voz_%s_%s' % (fin / sr, g, k))
                    notas['voz_%s_%s' % (g, k)]['cortada'] = round(fin / sr, 2)
                    continue
            if r < liston or len(b) > 1.5 * len(a) + 3:      # lo segundo: la ha dicho dos veces o le cuelga algo
                malas.append(f)
                print('%.2f  voz_%s_%s\n        debía: %s\n        se oye: %s' % (r, g, k, texto, oido))
    json.dump(notas, open(os.path.join(D.VOZ, 'repaso_prologo.json' if PROLOGO else 'repaso.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('---- %d frases repasadas, %d por debajo del listón' % (len(notas), len([m for m in malas if os.path.exists(m)])))
    if '--borrar' in sys.argv:
        for f in malas:
            if os.path.exists(f):
                os.remove(f)
        print('borradas: vuelve a pasar «%s todo --seguir» con otra DOBLAJE_SEMILLA' % ('voces_prologo.py' if PROLOGO else 'doblaje.py'))
