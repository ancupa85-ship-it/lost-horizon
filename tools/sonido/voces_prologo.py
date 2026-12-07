# -*- coding: utf-8 -*-
"""Las voces del prólogo «El cuartelero»: cada frase, con la voz de quien la dice.

Mismo doblaje que el de los guardias (doblaje.py: la voz de Andres de base, con su permiso; una muestra distinta por
personaje; Chatterbox la clona y dice la frase), con los personajes que solo salen en el prólogo: Alarcón, los dos
Vidal, el radiotelegrafista y Julián a los sesenta y dos años (las dos tarjetas de 2026). Sorolla no tiene voz: se lee.

El juego pide cada frase como voz_<quien>_pro_<clave> (ProSayK y ProVoice, en TarsisPrologo.cpp y TarsisMus.cpp); si no
está, se queda en subtítulo. Lo que se dice sale de aquí, con tildes (los textos del juego van en ASCII).

    PY=C:\\LostHorizon\\audio-libre\\chatterbox-venv\\Scripts\\python.exe
    py tools/sonido/voces_prologo.py comprobar          (que la tabla y las fuentes dicen lo mismo; sin modelo)
    $PY tools/sonido/voces_prologo.py todo [--seguir]    (todas, a audio-libre\\voz\\doblaje y a assets/unreal/sonidos)
    $PY tools/sonido/voces_prologo.py todo moya ibarra   (solo las de esos)
    WPY=C:/Users/ancup/ia-local/whisper-venv/Scripts/python.exe
    $WPY tools/sonido/doblaje_repaso.py --prologo [--cpu] [--borrar]   (Whisper comprueba que se entiende cada una)

Luego se importan en el editor (tools/unreal/sonidos.py, importar con los nombres voz_*_pro_*).
Los .wav NO van a git (el repositorio es público) ni a Drive: son la voz de Andres y se quedan en este PC.
"""
import os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
REPO = os.path.dirname(os.path.dirname(AQUI))
FUENTES = [os.path.join(REPO, 'unreal', 'Source', 'Tarsis', f) for f in ('TarsisPrologo.cpp', 'TarsisMus.cpp')]

# Los que solo hablan en el prólogo (los mandos, como en doblaje.REPARTO)
REPARTO_PRO = {
    'alarcon': dict(quien='El teniente coronel Alarcón. Cincuenta y tantos; manda sin subir la voz, y dicta.',
                    formante=0.92, tono=0.86, ritmo=0.92, exag=0.25, cfg=0.30, temp=0.60, paso=0.95,
                    color='equalizer=f=150:t=q:w=1.0:g=3,equalizer=f=3000:t=q:w=1.2:g=-1.5'),
    'vidal':   dict(quien='El cabo Vidal: apagado, cansado, con miedo de lo que le llega sin remite.',
                    formante=0.97, tono=0.94, ritmo=0.92, exag=0.35, cfg=0.35, temp=0.70, paso=0.95,
                    color='equalizer=f=250:t=q:w=1.0:g=1.5'),
    'jvidal':  dict(quien='J. Vidal, su hermano. Volvió sordo de abajo: habla sin oírse, plano y con cuidado.',
                    formante=1.00, tono=1.00, ritmo=0.90, exag=0.25, cfg=0.60, temp=0.60, paso=0.92,
                    color='equalizer=f=3500:t=q:w=1.0:g=-3'),
    'radio':   dict(quien='El radiotelegrafista: joven, de oficina, deprisa y sin mirar.',
                    formante=1.03, tono=1.06, ritmo=1.05, exag=0.30, cfg=0.45, temp=0.70, paso=1.03,
                    color='equalizer=f=2400:t=q:w=1.0:g=2'),
    'julian':  dict(quien='Julián Ramos en 2026, a los sesenta y dos: la voz de Ramos con cuarenta y tres años encima.',
                    formante=0.97, tono=0.90, ritmo=0.88, exag=0.35, cfg=0.30, temp=0.70, paso=0.92,
                    color='equalizer=f=200:t=q:w=1.0:g=2,equalizer=f=3800:t=q:w=1.0:g=-3'),
}

# clave (sin el pro_): (quién o quiénes la dicen, lo que se dice)
FRASES_PRO = {
    # 1 y 11: 2026
    'c1_julian':   ('julian', 'Repartía todo. El correo, el café, las mentiras.'),
    'c11_julian':  ('julian', 'Yo repartía el correo. Me tocó esperar veintidós días, hasta que alguien saltó ese muro.'),
    # 2: el correo
    '2_peris':     ('peris', 'De mi madre. Tres hojas, como siempre. Gracias, Julián.'),
    '2_vega':      ('vega', 'Déjamela en la litera. Si la leo ahora, esta noche no duermo.'),
    '2_carmona':   ('carmona', 'El banco. Otra vez el banco. Tú no has visto el membrete, Ramos.'),
    '2_sanz':      ('sanz', 'Matasellos del día dos. Cinco días para cuarenta kilómetros. Lo apunto.'),
    '2_moya':      ('moya', 'Trae. Y la próxima me la das a solas, cuartelero.'),
    '2_ibarra':    ('ibarra', 'Intendencia. Ya sé lo que dice. Sigue repartiendo, Ramos.'),
    '2_vidal':     ('vidal', 'Sin remite... Déjalo ahí, Julián. Y gracias por no preguntar.'),
    '2_lobato_q':  ('lobato', '¿Y la mía, Ramos? Mi novia escribe los lunes.'),
    '2_lobato_a1': ('ramos', 'No ha llegado nada. El tren de Cádiz, ya sabes.'),
    '2_lobato_a2': ('ramos', 'Se habrá cruzado con la tuya. El lunes, seguro.'),
    '2_lobato_r':  ('lobato', 'Ya. El tren. Como el lunes pasado.'),
    # 3: el mus
    '3_moya1':     ('moya', 'Corta, cuartelero. Y no le mires las cartas a Peris, que se te nota.'),
    'm_envido':    (('moya', 'carmona'), 'Envido.'),
    'm_paso':      (('moya', 'carmona'), 'Paso.'),
    'm_quiero':    (('moya', 'carmona'), 'Quiero.'),
    'm_noquiero':  (('moya', 'carmona'), 'No quiero.'),
    'm_mas':       (('moya', 'carmona'), 'Dos más.'),
    'm_gana':      ('peris', 'Dos duros cada uno, Julián. Para tabaco.'),
    'm_pierde':    ('moya', 'Dos duros, cuartelero. Y da gracias que no jugamos a más.'),
    '3_moya2':     ('moya', 'Carmona. El puesto cuatro, esta noche, lo hago yo.'),
    '3_carmona':   ('carmona', 'Cuarenta duros y es tuyo. Yo esta noche duermo, y no he visto nada.'),
    '3_peris':     ('peris', 'Las once y media, Julián. El café de transmisiones.'),
    # 4: transmisiones
    '4_r1':        ('radio', 'Télex de Capitanía, mi sargento. Dos líneas. La primera: puesto cuatro, cero tres cero cero.'),
    '4_m1':        ('moya', 'Eso no ha llegado nunca. Trae.'),
    '4_m2':        ('moya', 'El café, ahí. Y tú no has entrado aquí, cuartelero.'),
    '4_r2':        ('radio', 'Yo no miro. Yo salgo a por tabaco.'),
    # 5: el relevo
    '5_q':         ('centinela', '¡Alto! ¿Santo?'),
    '5_a1':        ('ramos', 'Tarsis.'),
    '5_a2':        ('ramos', 'Jonás.'),
    '5_a3':        ('ramos', 'Soy Ramos, el del café.'),
    '5_mal1':      ('centinela', 'Esa es la seña, cuartelero. La seña la doy yo. ¿Santo?'),
    '5_mal3':      ('centinela', 'Ya sé quién eres. ¿Santo?'),
    '5_q2':        ('centinela', 'Tarifa.'),
    '5_b2':        ('ramos', 'Esa no es la seña.'),
    '5_ok':        ('centinela', 'Tarsis. Deja el termo en el cubo, que lo subo yo.'),
    '5_bien':      ('centinela', 'Tarsis. Bien, Ramos. El que pasa con la seña cambiada, mañana le abre a cualquiera.'),
    '5_malo':      ('centinela', 'Quieto. Te he dicho Tarifa y has pasado. Tarsis, Ramos. Tarsis. Mañana le abres a cualquiera.'),
    '5_vega':      ('vega', 'Moya hace el puesto cuatro esta noche. Se lo ha cambiado a Carmona. Y Moya no regala guardias, Julián.'),
    # 6 y 7: J. Vidal y el apagón
    '6_chist':     ('jvidal', 'Chsss. Cuartelero. Aquí.'),
    '6_q':         ('jvidal', 'A las tres, tres destellos desde la torre del suroeste. Para el barquero. Tres, y te vas a tu litera.'),
    '6_a1':        ('ramos', 'Tres destellos. A las tres.'),
    '6_a2':        ('ramos', 'Yo no quiero saber nada.'),
    '6_r1':        ('jvidal', 'Mi hermano dice que eres de fiar. Dile que no firme nada.'),
    '6_r2':        ('jvidal', 'Entonces no has visto a nadie. Vete a dormir, chaval.'),
    '7_voz':       ('jvidal', '¿Hermano? ¿Eres...'),
    '7_moya':      ('moya', 'Ramos. Tú estabas en tu litera. ¿A que sí?'),
    # 8: el bulto
    '8_m1':        ('moya', 'Mi sargento. Ese nos está mirando.'),
    '8_i1':        ('ibarra', 'El seis. Sordo como una tapia: no ha oído nada.'),
    '8_m2':        ('moya', 'Pero ve.'),
    '8_i2':        ('ibarra', 'Mañana no sabrá qué noche era. Cierra y a formar: hay recuento.'),
    '8_ibarra':    ('ibarra', 'Ramos. Tú estabas en tu litera.'),
    # 9: el recuento
    '9_falta':     ('ibarra', 'Barracón oeste. Seis, siete... Falta Ramos. Apuntado.'),
    '9_esta':      ('ibarra', 'Barracón oeste. Seis, siete... y Ramos, en su litera. Ocho.'),
    '9_vidal':     ('ibarra', 'Y falta Vidal, jota. Que nadie se mueva de su litera hasta la diana.'),
    '9_visto':     ('ibarra', 'En su litera, Ramos. Toda la noche. Que no se le olvide.'),
    # 10: el parte
    '10_a1':       ('alarcon', 'Parte del día ocho. El soldado Vidal, jota, no se presentó al recuento de las tres treinta y ocho.'),
    '10_a2':       ('alarcon', 'Se le da por desertor. Original a Capitanía; la copia, al archivo. Firme, Ibarra.'),
    '10_i1':       ('ibarra', 'A la orden, mi teniente coronel.'),
    '10_a3':       ('alarcon', 'Ramos. El papel carbón, a la estufa. Y tú esta noche dormías.'),
}


def de(g):
    """(clave con su pro_, texto, por radio) de lo que dice ese personaje en el prólogo: la forma de doblaje.frases()."""
    out = []
    for k, (quien, texto) in FRASES_PRO.items():
        if g == quien or (isinstance(quien, tuple) and g in quien):
            out.append(('pro_' + k, texto, False))
    return out


def quienes():
    out = []
    for quien, _ in FRASES_PRO.values():
        for g in (quien if isinstance(quien, tuple) else (quien,)):
            if g not in out:
                out.append(g)
    return out


def instalar():
    """Pone en doblaje el reparto del prólogo y hace que sus frases sean las de aquí (para doblaje_repaso.py)."""
    import doblaje as D
    for i, (g, r) in enumerate(REPARTO_PRO.items()):
        D.REPARTO.setdefault(g, r)
        D.SEMILLA.setdefault(g, 2083 + i * 7)
    D.frases = de
    return D


def pedidas():
    """Las voces que piden las fuentes: {(quien, clave)}. Para comprobar que la tabla no se deja ninguna."""
    ids = {'cabo vidal': 'vidal', 'j. vidal': 'jvidal', 'una voz, en el portillo': 'jvidal', 'radiotelegrafista': 'radio'}
    out = set()
    for f in FUENTES:
        s = open(f, encoding='utf-8').read()
        for quien, resto in re.findall(r'Pro(?:SayK|Voice)\((TEXT\("[^"]+"\)|ProTowerName\(I\)), ([^;]*);', s):
            g = 'centinela' if quien.startswith('ProTower') else re.findall(r'"([^"]+)"', quien)[0].lower()
            g = ids.get(g, g)
            # la clave: la primera cadena en minúsculas de lo que sigue (o las dos, si se elige con ?:)
            trozo = resto.split('TEXT("', 1)
            claves = re.findall(r'TEXT\("([a-z0-9_]+)"\)', resto.split(', TEXT("', 1)[0] if '?' not in resto.split(',')[0] else resto)
            if '?' in resto.split('),')[0]:
                claves = [c for c in claves if re.fullmatch(r'[0-9a-z]+_[a-z0-9_]+', c)]
            else:
                claves = re.findall(r'^TEXT\("([a-z0-9_]+)"\)', resto)
            for c in claves:
                out.add((g, c))
        for c in re.findall(r'ProCardVoice = TEXT\("([a-z0-9_]+)"\)', s):
            out.add(('julian', c))
        for c in re.findall(r'MusSay\([^;]*?,\s*TEXT\("([a-z0-9_]+)"\)', s):
            out.add(('moya', c)); out.add(('carmona', c))
        for n in re.findall(r'\{ TEXT\("([A-Z][a-z]+)"\), TEXT\("[a-z]+"\), [0-9.]+f, TEXT\(', s):
            out.add((n.lower(), '2_' + n.lower()))
    return out


def comprobar():
    tabla = {(g, k) for k, (quien, _) in FRASES_PRO.items() for g in (quien if isinstance(quien, tuple) else (quien,))}
    pide = pedidas()
    faltan, sobran = sorted(pide - tabla), sorted(tabla - pide)
    print('%d voces en la tabla, %d pedidas por las fuentes' % (len(tabla), len(pide)))
    for g, k in faltan:
        print('  FALTA en la tabla: voz_%s_pro_%s' % (g, k))
    for g, k in sobran:
        print('  en la tabla y no la pide nadie: voz_%s_pro_%s' % (g, k))
    return not faltan


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if not a:
        raise SystemExit(__doc__)
    if a[0] == 'comprobar':
        sys.exit(0 if comprobar() else 1)
    elif a[0] == 'todo':
        D = instalar()
        modelo = D.cargar()
        for g in (a[1:] or quienes()):
            D.decir(modelo, g, de(g), al_juego=True, seguir='--seguir' in sys.argv)
    elif a[0] == 'al-juego':
        import shutil
        D = instalar()
        n = 0
        for g in quienes():
            for k, _, _ in de(g):
                f = os.path.join(D.SALIDA, g, 'voz_%s_%s.wav' % (g, k))
                if os.path.exists(f):
                    shutil.copyfile(f, os.path.join(D.SONIDOS, os.path.basename(f))); n += 1
        print('%d voces del prólogo copiadas a %s' % (n, D.SONIDOS))
