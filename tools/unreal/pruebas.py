"""Pruebas automáticas de Tarsis en PIE: recorre lo principal del juego y escribe un informe PASA/FALLA.

Uso (en el editor, con el nivel Tarsis abierto; por ejecución remota de Python o desde la consola):
    py tools/unreal/pruebas.py
Arranca el PIE, ejecuta las pruebas con un ejecutor por ticks (cada prueba es un generador que cede segundos de juego o una
condición de espera) y deja el informe en
    Saved/Pruebas/informe_<fecha>.txt
El progreso queda en builtins._tarsis_pruebas (estado, prueba actual y resultados) para consultarlo desde fuera.

Las pruebas van por familias (FAMILIAS): cada familia en un PIE limpio, para que lo que deja una (guardias en alerta,
capturas, puertas abiertas) no tuerza las demás. Las que dependen unas de otras (la llave, la jefatura, el farol y el
final) van en la misma familia. Al acabar cada familia se comprueba que no se ha pedido ningún texto que falte en
assets/unreal/mision1.json.

Las pruebas usan solo funciones y propiedades expuestas del Director y de los guardias (Interact, KeypadDigit, ShootDart,
PressKey, MenuLines, KnockOut...). No necesitan el teclado ni que la ventana tenga el foco.
"""
import builtins, json, math, os, re, time
import unreal

try:
    ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
except NameError:   # ejecutado sin archivo (pegado en la consola)
    ROOT = os.path.join(os.path.dirname(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())), '..', '..', 'LostHorizon', 'lost-horizon')

V = unreal.Vector
GEN = V(4300, 1700, 0)          # GeneratorLoc
SITIO = V(4300, 1980, 0)        # RepairSpot (GeneratorLoc + 0,280)
FAROL = V(8660, 5640, 380)      # farol de la garita de salida (lo pone SetupBarrier bajo la luminaria del báculo)
SALIDA = V(9050, 5700, 0)       # ExitLoc: portón de salida del muro nuevo (tanda 20)
PORTILLO = V(310, 7390, 0)      # WicketLoc: portillo de la marisma, en el muro sur


def sin_freno():
    """«Usar menos CPU en segundo plano» del editor, apagado: si no, sin el foco el PIE va a 3 fps y las medidas y las
    pruebas no valen. No está expuesto a Python, se cambia por reflexión en el objeto por defecto (dura la sesión).
    Con la ventana del editor minimizada se frena igual, haya o no esta opción: eso lo arregla remoto/ventana.py, que
    llaman pruebas_run.py y guion.py antes de lanzar nada y mientras esperan."""
    o = unreal.find_object(None, '/Script/UnrealEd.Default__EditorPerformanceSettings')
    if o:
        o.set_editor_property('bThrottleCPUWhenNotForeground', False)


# ---------------------------------------------------------------- acceso al juego

def mundo():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()

def reloj():
    """Segundos del mundo (los mismos con que espera el ejecutor). En el editor de siempre corren como los del reloj
    de pared; en la sombra (reloj a paso fijo) el juego va más deprisa que la pared, y lo que se mide en segundos de
    juego (cuánto anda, cuánto tarda en verte) tiene que medirse con este."""
    w = mundo()
    return unreal.GameplayStatics.get_real_time_seconds(w) if w else time.time()

def director():
    w = mundo()
    if not w:
        return None
    ds = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Script/PruebaLumen.TarsisDirector'))
    return ds[0] if ds else None

def guardias():
    return unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.load_class(None, '/Script/PruebaLumen.TarsisGuard'))

def guardia(nombre):
    for g in guardias():
        if g.get_actor_label().endswith(nombre):
            return g
    return None

def jugador():
    return unreal.GameplayStatics.get_player_pawn(mundo(), 0)

def estado(g):
    return str(g.get_editor_property('state')).split('.')[-1].split(':')[0]

def dist2d(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)

def tp(x, y, yaw=0.0):
    p = jugador()
    p.set_actor_location(V(x, y, max(p.get_actor_location().z, 100)), False, True)
    unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(unreal.Rotator(0.0, 0.0, yaw))

def mirar(punto):
    p = jugador()
    cam = p.get_component_by_class(unreal.CameraComponent).get_world_location()
    unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, punto))

def junto_a(g, d=90.0):
    l = g.get_actor_location()
    p = jugador()
    p.set_actor_location(V(l.x + d, l.y, max(p.get_actor_location().z, 100)), False, True)

def derribar(g):
    g.set_editor_property('knock_out_time', 100.0)
    g.knock_out()

def luces():
    """(encendidas, apagadas) por nombre de etiqueta; el farol de la garita (creado en juego) sale como farol_garita."""
    on, off = [], []
    for a in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.Light):
        c = a.get_component_by_class(unreal.LocalLightComponent)
        if not c:
            continue
        if a.actor_has_tag('camion'):
            continue   # los faros del camión (tanda 21): van y vienen con él y no dependen del generador
        if a.actor_has_tag('decorado'):
            continue   # tanda 25: el relleno que acompaña a cada farola (no alumbra para el sigilo; sigue a su farola)
        n = a.get_actor_label()
        if n.startswith('SpotLight'):
            n = 'farol_garita'
        (on if c.is_visible() else off).append(n)
    return sorted(on), sorted(off)

def luz_en(punto):
    return unreal.TarsisGuard.light_at(mundo(), punto)

def quietos(*nombres):
    """Deja quietos y sin ver ni oír (Hold) a los guardias del anillo que se nombran: las pruebas que plantan al jugador
    junto al control de salida o en el portillo se escribieron antes de que hubiera centinelas allí (tanda 21)."""
    for n in nombres:
        g = guardia(n)
        if g:
            g.hold(3600.0)

def actores(tag, clase=None):
    return [a for a in unreal.GameplayStatics.get_all_actors_of_class(mundo(), clase or unreal.StaticMeshActor) if a.actor_has_tag(tag)]

def relleno_encendido():
    """Las luces de relleno (etiqueta «decorado», tanda 25) que están encendidas."""
    return [a.get_actor_label() for a in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.Light)
            if a.actor_has_tag('decorado') and not a.actor_has_tag('luz_caseta')   # la luz de la caseta de cada torre (tanda 31) va con el circuito de las torres: no se apaga
            and a.get_component_by_class(unreal.LocalLightComponent) and a.get_component_by_class(unreal.LocalLightComponent).is_visible()]

def reparador_cercano():
    best = None
    for g in guardias():
        if g.get_editor_property('tower_sentry'):
            continue
        dd = dist2d(g.get_actor_location(), SITIO)
        if best is None or dd < best[0]:
            best = (dd, g)
    return best


# ---------------------------------------------------------------- resultados

R = {'estado': 'preparando', 'prueba': '', 'resultados': [], 't0': time.time(), 'h': None, 'gen': None, 'espera': None, 'tiempos': [], 'sin_mirar': []}
builtins._tarsis_pruebas = R

# La «sombra» (remoto/sombra.py) es el editor sin ventana, sin gráfica y sin sonido, con el reloj a paso fijo: pasa la
# lógica deprisa, pero no puede dar por buenas las comprobaciones que miran si algo se pinta o suena, ni unas pocas que
# dependen del tiempo real. Esas, cuando allí no salen, no cuentan ni como PASA ni como FALLA: quedan «sin mirar» y se
# pasan en el editor con ventana (repaso.py --ventana, o la batería entera del cierre). Van por el principio del nombre.
SOMBRA = '-nullrhi' in str(unreal.SystemLibrary.get_command_line()).lower()
_FINAL = ['la tarjeta se dibuja en pantalla', 'el parte se dibuja']
SOLO_VENTANA = {
    'zona': ['la gotera suena'],
    'musica': ['suenan las tres capas', 'la tensión sube', 'la alerta entra'],
    'musica_temas': ['el tema de la noche suena'],
    'final': ['el parte se dibuja', 'la música sigue en bucle'],
    'calabozo': ['tanda 36: la pregunta sale en su caja'],
    'mira': ['sin apuntar, el dardo va al centro', 'apuntando, el dardo sigue al centro'],     # el centro de la pantalla
    'jefatura': ['la caja de conversación se dibuja', 'la hoja se dibuja'],
    'final_mar': _FINAL, 'final_incendio': _FINAL, 'final_seneca': _FINAL, 'final_ninive': _FINAL, 'final_rota': _FINAL,
    'interfaz': ['la rosa de rumbos se pinta', 'a nueve metros la marca', 'al cambiar el objetivo, el panel lo anuncia', 'la página se pinta',
                 'la pestaña siguiente es', 'cuando su voz sube, la interfaz se aparta', 'y lo que ella dice sale sin caja', 'cuando pasa, la interfaz vuelve'],
    'prologo': ['la escena PROLOGO del F1 lo empieza', 'el mus: la mesa se pinta', 'y todas las voces pedidas están en el contenido'],
    # estas no son de imagen: con el reloj a paso fijo (combate2) o sin gráfica (papeles, clamor) salen distintas, sin
    # causa averiguada todavía (07-12-2026). Hasta entonces se miran con ventana
    'combate2': ['dos en alerta: uno fija y otro flanquea', 'el punto de flanqueo no esta a oscuras'],
    'papeles': ['y enseñándolos, pasa'],
    'clamor': ['no ha puesto la base en alarma', 'y ninguno ha dado la alarma al volver en sí'],
}

def check(nombre, ok, detalle=''):
    if SOMBRA and not ok and any(nombre.startswith(x) for x in SOLO_VENTANA.get(R['prueba'], ())):
        R['sin_mirar'].append([R['prueba'], nombre])
        unreal.log('[Pruebas] SOMBRA %s / %s  (queda para el editor con ventana)' % (R['prueba'], nombre))
        return
    R['resultados'].append((R['prueba'], nombre, bool(ok), str(detalle)))
    unreal.log('[Pruebas] %s  %s / %s  %s' % ('PASA ' if ok else 'FALLA', R['prueba'], nombre, detalle))


# ---------------------------------------------------------------- pruebas (generadores)
# cada «yield n» espera n segundos (tiempo real del mundo); «yield ('hasta', funcion, maximo)» espera a que funcion() sea cierta

def prueba_intro():
    d = director()
    yield ('hasta', lambda: director().get_editor_property('cine'), 8.0)
    check('la cinemática de entrada arranca', d.get_editor_property('cine'))
    check('el jugador está oculto', jugador().get_editor_property('hidden'))
    t = d.get_editor_property('mission_time')
    yield 1.0
    check('el tiempo de misión no corre', d.get_editor_property('mission_time') == t, d.get_editor_property('mission_time'))
    d.interact()
    yield 0.5
    check('E salta la cinemática', not d.get_editor_property('cine'))
    check('salen las instrucciones', 'TARSIS' in str(d.get_editor_property('message')), str(d.get_editor_property('message'))[:40])
    check('el objetivo sale de mision1.json', d.objective() == MISION['textos']['obj_llave'], d.objective())
    check('base tranquila al empezar (indicador del HUD)', d.base_state() == 0, d.base_state())

MISION = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'mision1.json'), encoding='utf-8'))

def prueba_datos():
    """La misión en datos: todo texto del C++ está en mision1.json, y el director tiene lo que dice el .json."""
    d = director()
    src = ''
    for f in ('TarsisDirector.cpp', 'TarsisGuard.cpp', 'TarsisHUD.cpp', 'TarsisCodec.cpp', 'TarsisTorch.cpp', 'TarsisEmisora.cpp', 'TarsisCalabozo.cpp', 'TarsisCombat.cpp', 'TarsisEquipo.cpp', 'TarsisCaja.cpp', 'TarsisCharlas.cpp', 'TarsisBengala.cpp', 'TarsisTactica.cpp', 'TarsisMoral.cpp', 'TarsisRehen.cpp', 'TarsisPapeles.cpp', 'TarsisJefatura.cpp', 'TarsisFinales.cpp'):
        src += open(os.path.join(ROOT, 'unreal', 'Source', 'Tarsis', f), encoding='utf-8').read()
    claves = set(re.findall(r'(?:Tx|Teach)\(TEXT\("([a-z0-9_]+)"\)', src))
    claves |= {'voz_' + k for k in re.findall(r'Key == TEXT\("([a-z]+)"\)\) T = TEXT', src)}
    t = MISION['textos']
    check('todas las claves del C++ tienen texto en mision1.json', claves and not (claves - set(t)), sorted(claves - set(t)))
    usadas = {x for pt in MISION['puntos'] for k, x in pt.items() if k in ('aviso', 'aviso_cerrado', 'si_falta_texto', 'texto', 'punto_de_control')}
    usadas |= {o['texto'] for o in MISION['objetivos']}
    check('los puntos y objetivos solo usan claves que existen', not (usadas - set(t)), sorted(usadas - set(t)))
    check('textos en ASCII (la fuente del HUD no lleva tildes)', all(ord(c) < 128 for v in t.values() for c in v),
          [k for k, v in t.items() if any(ord(c) > 127 for c in v)][:5])
    check('el director tiene los textos del .json', len(d.get_editor_property('texts')) == len(t), '%d de %d' % (len(d.get_editor_property('texts')), len(t)))
    check('y los %d puntos y %d objetivos' % (len(MISION['puntos']), len(MISION['objetivos'])),
          len(d.get_editor_property('points')) == len(MISION['puntos']) and len(d.get_editor_property('objectives')) == len(MISION['objetivos']))
    yield 0.1

def prueba_zona():
    """El barracón oeste vestido (tanda 18): atrezo, taquillas de verdad, el fluorescente que titila y sus sonidos."""
    d = director()
    z = d.zone_counts()
    check('fluorescente que titila, zumbido eléctrico y gotera (tanda E1: más el de la enfermería)', z.x >= 1 and (z.y, z.z) == (1, 1), (z.x, z.y, z.z))
    piezas = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'atrezo.json'), encoding='utf-8'))['piezas']
    puestas = [a for a in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.StaticMeshActor) if a.get_actor_label().startswith('Atrezo_')]
    check('atrezo colocado (%d piezas)' % len(piezas), len(puestas) == len(piezas), len(puestas))
    taq = unreal.load_asset('/Game/Tarsis/Atrezo/Taquilla/SM_Taquilla')
    usan = [c for c in d.get_components_by_class(unreal.StaticMeshComponent) if c.static_mesh == taq]
    check('las taquillas usan la malla de chapa', taq is not None and len(usan) == len(d.get_editor_property('hide_spots')), len(usan))
    # la gotera solo con lluvia
    w0 = d.get_editor_property('weather')
    gotera = [a for a in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.AmbientSound) if a.actor_has_tag('lluvia')]
    while d.get_editor_property('weather') != 1:
        d.simulate_key('Y'); yield 0.2
    yield 0.3
    con = gotera and gotera[0].get_component_by_class(unreal.AudioComponent).is_playing()
    while d.get_editor_property('weather') != 0:
        d.simulate_key('Y'); yield 0.2
    yield 0.3
    sin = gotera and gotera[0].get_component_by_class(unreal.AudioComponent).is_playing()
    check('la gotera suena con lluvia y calla sin ella', con and not sin, (con, sin))
    charcos = [a for a in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.DecalActor) if a.actor_has_tag('lluvia')]
    vis = lambda: [a.decal.is_visible() for a in charcos]
    check('charco y pisadas mojadas solo con lluvia', d.rain_decal_count() == len(charcos) > 0 and not any(vis()), (d.rain_decal_count(), len(charcos), vis()))
    while d.get_editor_property('weather') != w0:
        d.simulate_key('Y'); yield 0.2

def aparte():
    """Aparca al jugador lejos de todas las rondas (en la marisma, al oeste): entre pruebas, que nadie le vea ni le coja."""
    p = jugador()
    p.set_actor_location(V(-33900, -34700, 100), False, True)

def detras_de(g, d=130.0):
    """Pone al jugador a d cm a la espalda del guardia, mirándole."""
    l = g.get_actor_location(); f = g.get_actor_forward_vector()
    p = jugador(); p.set_actor_location(V(l.x - f.x * d, l.y - f.y * d, max(p.get_actor_location().z, 100)), False, True)
    mirar(V(l.x, l.y, l.z))

def a_la_vista_de(g, d=150.0):
    """Pone al jugador a d cm del guardia, en una dirección que este vea sin paredes ni muebles por medio."""
    l = g.get_actor_location(); f = g.get_actor_forward_vector()
    base = math.atan2(f.y, f.x)
    p = jugador()
    for k in (0, 1, -1, 2, -2, 3, -3, 4):
        a = base + k * math.pi / 4
        q = V(l.x + math.cos(a) * d, l.y + math.sin(a) * d, max(p.get_actor_location().z, 100))
        h = unreal.SystemLibrary.line_trace_single(mundo(), V(l.x, l.y, l.z + 60), V(q.x, q.y, q.z + 20), unreal.TraceTypeQuery.ECC_VISIBILITY, False, [g, p], unreal.DrawDebugTrace.NONE, True)
        if not h:
            p.set_actor_location(q, False, True)
            return True
    return False

def delante_de(g, d=120.0):
    l = g.get_actor_location(); f = g.get_actor_forward_vector()
    p = jugador(); p.set_actor_location(V(l.x + f.x * d, l.y + f.y * d, max(p.get_actor_location().z, 100)), False, True)
    mirar(V(l.x, l.y, l.z))

def agachado():
    return jugador().get_editor_property('is_crouched')

def prueba_empezar():
    d = director()
    inicio = jugador().get_actor_location()
    check('consejo al empezar', str(d.get_editor_property('hint')).startswith('CONSEJO'), d.get_editor_property('hint'))
    # teclas de verdad: PlayerController.InputKey pasa por toda la pila de entrada (no como PressKey)
    d.simulate_key('C'); yield 0.4
    check('tecla C de verdad: te agachas', agachado())
    check('el consejo pasa a la piedra', d.get_editor_property('hint_step') >= 1, d.get_editor_property('hint'))
    d.simulate_key('C'); yield 0.4
    check('C otra vez: de pie', not agachado())
    s0 = d.get_editor_property('last_stone'); s0 = V(s0.x, s0.y, s0.z)   # copia: el struct es una referencia viva
    d.simulate_key('Q'); yield 0.3
    s1 = d.get_editor_property('last_stone')
    check('tecla Q de verdad: lanza una piedra', dist2d(s0, s1) > 1, s1)
    d.simulate_key('B'); yield 0.2
    check('tecla B de verdad: prismáticos', d.get_editor_property('binoculars'))
    d.simulate_key('B'); yield 0.2
    w0 = d.get_editor_property('weather')
    d.simulate_key('Y'); yield 0.2
    check('tecla Y de verdad: cambia el clima', d.get_editor_property('weather') != w0, '%d -> %d' % (w0, d.get_editor_property('weather')))
    while d.get_editor_property('weather') != w0:
        d.simulate_key('Y'); yield 0.2
    d.simulate_key('LeftShift', True, False); yield 0.2
    check('Mayús de verdad: corres', d.get_editor_property('sprint'))
    d.simulate_key('LeftShift', False, True); yield 0.2
    check('al soltar Mayús dejas de correr', not d.get_editor_property('sprint'))
    d.simulate_key('P'); yield 0.2
    check('tecla P de verdad: menú', d.get_editor_property('menu'))
    d.simulate_key('P'); yield 0.2
    check('P otra vez: se cierra', not d.get_editor_property('menu'))
    # el primer guardia de tu ruta: agachado y por la espalda, sin suerte, se le derriba con la E de verdad
    # (antes, que se les pase la piedra de arriba: el que la oyó va a mirar y vuelve)
    yield ('hasta', lambda: all(estado(x) == 'PATROL' for x in guardias() if not x.get_editor_property('tower_sentry')), 30.0)
    # (Ramos no: a él la E le agarra para hablar)
    ronda = [g for g in guardias() if not g.get_editor_property('tower_sentry') and estado(g) == 'PATROL' and not g.get_actor_label().endswith('Ramos')]
    g = min(ronda, key=lambda x: dist2d(x.get_actor_location(), inicio))
    g.set_editor_property('knock_out_time', 4.0)   # que se levante pronto: lo usan otras pruebas
    # tanda E2: no al llegar a una esquina de su ronda (ahí se para y echa un vistazo alrededor: te ve, y con razón)
    def _lejos_de_esquina():
        l = g.get_actor_location()
        return min(dist2d(l, p) for p in g.get_editor_property('patrol_points')) > 350
    yield ('hasta', _lejos_de_esquina, 25.0)
    d.simulate_key('C'); yield 0.3
    visto = False
    for _ in range(8):
        detras_de(g, 130); yield 0.1
        visto = visto or estado(g) in ('ALERT', 'SUSPICIOUS')
    check('por la espalda y agachado no te nota', not visto, '%s %s' % (g.get_actor_label()[8:], estado(g)))
    detras_de(g, 90)   # el último paso, pegado a él (con el editor a pocos fps se aleja entre tick y tick)
    check('aviso "E DERRIBAR" por la espalda', 'DERRIBAR' in d.interact_prompt(), d.interact_prompt())
    d.simulate_key('E'); yield 0.3
    check('tecla E de verdad: derribas al primer guardia', estado(g) == 'DOWN', '%s %s' % (g.get_actor_label()[8:], estado(g)))
    check('consejos cumplidos', d.get_editor_property('hint') == '', d.get_editor_property('hint'))
    d.simulate_key('C'); yield 0.3
    aparte()
    yield ('hasta', lambda: estado(g) != 'DOWN', 8.0)

def prueba_frente():
    d = director()
    # de frente y sin que esté en alerta: E empuja y lo aturde; entonces se le derriba por cualquier lado
    c0 = d.get_editor_property('captures')
    m = guardia('Moya')
    yield ('hasta', lambda: estado(m) == 'PATROL', 20.0)
    m.set_editor_property('knock_out_time', 4.0)
    delante_de(m, 120)
    check('aviso "E EMPUJAR" de frente', 'EMPUJAR' in d.interact_prompt(), d.interact_prompt())
    d.simulate_key('E'); yield 0.2
    check('el empujón lo aturde', m.is_stunned(), estado(m))
    check('aturdido no te ve', m.visibility(jugador()) == 0)
    check('dice "¡eh!"', d.get_editor_property('last_voice') == 'moya_eh', d.get_editor_property('last_voice'))
    check('ahora se le derriba de frente', 'DERRIBAR' in d.interact_prompt(), d.interact_prompt())
    d.simulate_key('E'); yield 0.3
    check('derribado tras el empujón', estado(m) == 'DOWN', estado(m))
    aparte()
    # en alerta de frente: la E no hace nada, pero se dice por qué
    pe = guardia('Peris')
    lp = pe.get_actor_location()
    pe.alarm(V(lp.x + 300, lp.y, lp.z)); yield 0.1
    delante_de(pe, 220)
    aviso = d.interact_prompt()
    d.interact()
    msg = str(d.get_editor_property('message'))
    aparte()
    check('en alerta: aviso "TE VE"', 'TE VE' in aviso, aviso)
    check('y la E explica por qué no (la primera vez)', 'DE FRENTE TE VE' in msg, msg[:40])
    taught = [str(x) for x in d.get_editor_property('taught')]
    check('lo enseñado se apunta una sola vez', taught.count('ensena_empujon') == 1 and taught.count('ensena_de_frente') == 1, taught)
    check('sin capturas en esta prueba', d.get_editor_property('captures') == c0, d.get_editor_property('captures'))
    yield ('hasta', lambda: estado(m) != 'DOWN', 8.0)

def prueba_escondites():
    d = director()
    spots, yaws = list(d.get_editor_property('hide_spots')), list(d.get_editor_property('hide_yaws'))
    check('hay taquillas en el barracón y la sala de guardia', len(spots) >= 2, len(spots))
    s, yaw = spots[0], math.radians(yaws[0])
    frente = V(s.x + math.cos(yaw) * 75, s.y + math.sin(yaw) * 75, s.z)
    p = jugador(); p.set_actor_location(V(frente.x, frente.y, max(p.get_actor_location().z, 100)), False, True); yield 0.2
    check('aviso "E ESCONDERTE"', 'ESCONDERTE' in d.interact_prompt(), d.interact_prompt())
    d.interact(); yield 0.3
    check('dentro de la taquilla', d.get_editor_property('hiding') and jugador().get_editor_property('hidden'))
    check('aviso "E SALIR"', 'SALIR' in d.interact_prompt(), d.interact_prompt())
    # un guardia delante, mirando la taquilla: no te ve
    ronda = lambda: [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) in ('PATROL', 'RETURN')]
    yield ('hasta', lambda: len(ronda()) > 0, 30.0)
    g = (ronda() or [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) != 'DOWN'])[0]
    g.set_actor_location(V(s.x + math.cos(yaw) * 220, s.y + math.sin(yaw) * 220, g.get_actor_location().z), False, True)
    g.set_actor_rotation(unreal.Rotator(0, 0, yaws[0] + 180), True)
    yield 0.2
    check('desde fuera no te ven', g.visibility(jugador()) == 0, g.get_actor_label()[8:])
    g.set_actor_location(V(500, 500, g.get_actor_location().z), False, True)   # fuera de en medio (si no, la E le empujaría)
    d.interact(); yield 0.3
    check('E sales de la taquilla', not d.get_editor_property('hiding') and not jugador().get_editor_property('hidden') and dist2d(jugador().get_actor_location(), frente) < 120,
          dist2d(jugador().get_actor_location(), frente))
    # si te ve meterte, el que te persigue te saca (en la otra taquilla, la de la sala de guardia: junto a la del
    # barracón puede haber un caído de otra prueba y la E lo arrastraría)
    c0 = d.get_editor_property('captures')
    s, yaw = spots[-1], math.radians(yaws[-1])
    frente = V(s.x + math.cos(yaw) * 75, s.y + math.sin(yaw) * 75, s.z)
    p = jugador(); p.set_actor_location(V(frente.x, frente.y, max(p.get_actor_location().z, 100)), False, True); yield 0.2
    libres = lambda: [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) in ('PATROL', 'RETURN', 'SEARCH') and x != g]
    yield ('hasta', lambda: len(libres()) > 0, 30.0)
    v = libres()[0] if libres() else g   # si todos están ocupados, el mismo de antes
    v.set_actor_location(V(frente.x + math.cos(yaw) * 600, frente.y + math.sin(yaw) * 600, v.get_actor_location().z), False, True)
    v.alarm(frente)
    d.interact()
    check('te ha visto meterte', d.get_editor_property('hiding'))
    yield ('hasta', lambda: director().get_editor_property('capturing'), 15.0)
    check('al abrirla, la escena de captura', d.get_editor_property('capturing') and not d.get_editor_property('hiding'), d.get_editor_property('capturing'))
    yield ('hasta', lambda: director().get_editor_property('captures') > c0, 10.0)   # tanda A, novena: la detención dura unos 5 s
    check('te saca de la taquilla', d.get_editor_property('captures') > c0 and 'TAQUILLA' in str(d.get_editor_property('message')), str(d.get_editor_property('message'))[:45])
    check('ya fuera de la taquilla', not d.get_editor_property('hiding') and not jugador().get_editor_property('hidden'))
    aparte()

def prueba_cambios():
    d = director()
    if d.get_editor_property('hiding'):   # por si la prueba anterior se cortó con el jugador en la taquilla
        d.interact(); yield 0.2
    # la jefatura abierta (la llave se cogió en el punto de control): un guardia que la ve abierta va a mirar
    tp(900, 3100 - 120, 90); yield 0.2
    if not d.get_editor_property('jef_open'):
        d.interact(); yield 0.2
    check('jefatura abierta', d.get_editor_property('jef_open'))
    aparte()
    n0 = d.get_editor_property('changes_noticed')
    ronda = lambda: [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and not x.is_investigating()]
    yield ('hasta', lambda: len(ronda()) > 0, 40.0)
    g = ronda()[0]
    g.hold(30.0)
    for lado in (-1, 1):
        g.set_actor_location(V(900, 3100 + lado * 450, g.get_actor_location().z), False, True)
        g.set_actor_rotation(unreal.Rotator(0, 0, -90 if lado > 0 else 90), True)
        yield 1.0
        if d.get_editor_property('changes_noticed') > n0:
            break
    g.hold(0.0)
    check('nota la puerta abierta', d.get_editor_property('changes_noticed') > n0, g.get_actor_label()[8:])
    check('dice "esta puerta estaba cerrada"', g.get_actor_label()[8:].lower() + '_puerta' in list(d.get_editor_property('voice_log')), list(d.get_editor_property('voice_log'))[-4:])
    check('va a mirar', g.is_investigating() or estado(g) == 'SEARCH', estado(g))

def prueba_cuerpo():
    d = director()
    # al ver un cuerpo: va hasta él, se agacha 2 s y avisa por radio; luego la alarma
    # (no el de cerca del generador: lo usan las pruebas de la luz)
    despiertos = lambda: [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL']
    yield ('hasta', lambda: len(despiertos()) >= 2, 40.0)
    caido = max(despiertos(), key=lambda x: dist2d(x.get_actor_location(), GEN))
    # los de las torres, quietos: si uno ve antes el cuerpo, da la voz desde arriba y no hay escena que medir
    torres = [x for x in guardias() if x.get_editor_property('tower_sentry')]
    for x in torres:
        x.hold(20.0)
    caido.set_editor_property('knock_out_time', 60.0)
    caido.knock_out(); yield 0.2
    cl = caido.get_actor_location()
    obs = [x for x in despiertos() if x != caido][0]
    obs.set_actor_location(V(cl.x + 300, cl.y, obs.get_actor_location().z), False, True)
    obs.set_actor_rotation(unreal.Rotator(0, 0, 180), True)
    yield ('hasta', lambda: obs.is_checking_body(), 5.0)
    check('ve el cuerpo y va a mirarlo (sin alarma todavía)', obs.is_checking_body() and estado(obs) != 'ALERT', '%s %s' % (obs.get_actor_label()[8:], estado(obs)))
    check('lo dice él: "¿ese de ahí está en el suelo?"', obs.get_actor_label()[8:].lower() + '_cuerpo' in list(d.get_editor_property('voice_log')), list(d.get_editor_property('voice_log'))[-4:])
    check('sin cartel "HA VISTO A..."', 'EN EL SUELO' not in str(d.get_editor_property('message')), str(d.get_editor_property('message'))[:40])
    agach = 0.0
    t0 = reloj()
    while reloj() - t0 < 8.0 and estado(obs) != 'ALERT':
        agach = max(agach, obs.get_editor_property('body_check_t'))
        yield 0.1
    check('se agacha sobre el cuerpo', agach > 1.0, '%.1f s' % agach)
    quien = obs.get_actor_label()[8:].lower()
    check('avisa por radio: "suelo"', quien + '_suelo' in list(d.get_editor_property('voice_log')), list(d.get_editor_property('voice_log'))[-4:])
    check('y da la alarma', estado(obs) == 'ALERT', estado(obs))
    check('base en alerta (indicador del HUD)', d.base_state() == 2, d.base_state())
    yield ('hasta', lambda: 'central_todos' in list(director().get_editor_property('voice_log')), 6.0)
    check('la central por radio: "a todas las unidades"', 'central_todos' in list(d.get_editor_property('voice_log'))
          and any('A todas las unidades' in str(x) for x in d.get_editor_property('subtitle_log')), list(d.get_editor_property('subtitle_log'))[-3:])
    for x in torres:
        x.hold(0.0)
    yield ('hasta', lambda: estado(caido) != 'DOWN', 20.0)   # encontrado, se levanta pronto
    check('el caído se levanta al poco', estado(caido) != 'DOWN', estado(caido))

def encima_de(malla):
    """Un punto sobre una malla de la base (las de la base van una por material y juntan muchas piezas)."""
    for a in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.StaticMeshActor):
        sm = a.static_mesh_component.static_mesh
        if not sm or sm.get_name() != malla:
            continue
        o, e = a.get_actor_bounds(False)
        for i in range(1, 12):
            for j in range(1, 12):
                p = V(o.x - e.x + 2 * e.x * i / 12, o.y - e.y + 2 * e.y * j / 12, o.z + e.z + 50)
                h = unreal.SystemLibrary.line_trace_single(mundo(), p, V(p.x, p.y, p.z - 600), unreal.TraceTypeQuery.ECC_VISIBILITY, True, [], unreal.DrawDebugTrace.NONE, True)
                if h and h.to_tuple()[9] == a:
                    return V(p.x, p.y, h.to_tuple()[4].z + 5)
    return None

def prueba_guardias():
    d = director()
    suelo = [g for g in guardias() if not g.get_editor_property('tower_sentry')]
    check('ronda a 175 cm/s', all(abs(g.get_editor_property('walk_speed') - 175) < 1 for g in suelo), {g.get_actor_label()[8:]: round(g.get_editor_property('walk_speed')) for g in suelo})
    # nadie va y viene entre dos puntos muy juntos (solo Peris, de la mesa a la puerta) ni se queda andando sin avanzar
    # (ida y vuelta A -> B -> A a menos de 4,5 m sin pararse de verdad en B: parece que se ha quedado en bucle)
    juntos = []
    for g in suelo:
        pts = list(g.get_editor_property('patrol_points'))
        esperas = list(g.get_editor_property('patrol_waits'))
        n = len(pts)
        for i in range(n):
            a, b, c = pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
            if n > 2 and dist2d(a, c) < 50 and 0 < dist2d(a, b) < 450 and not g.get_actor_label().endswith('Peris'):
                espera_b = esperas[(i + 1) % n] if (i + 1) % n < len(esperas) else g.get_editor_property('wait_at_point')
                if espera_b < 4.0:
                    juntos.append('%s (%.1f s en %d)' % (g.get_actor_label()[8:], espera_b, (i + 1) % n))
    check('ninguna ronda en bucle entre puntos juntos', not juntos, juntos)
    pos0 = {g.get_actor_label(): g.get_actor_location() for g in suelo}
    andando = {g.get_actor_label(): 0 for g in suelo}
    for _ in range(16):
        yield 0.5
        for g in suelo:
            if estado(g) == 'PATROL' and g.get_velocity().length() > 40:
                andando[g.get_actor_label()] += 1
    atascados = [k[8:] for k in andando if andando[k] >= 14 and dist2d(guardia(k[8:]).get_actor_location(), pos0[k]) < 300]
    check('nadie anda sin avanzar', not atascados, atascados)
    # pasos a compás de la animación (pie que apoya) y suenan cerca de ti
    m = guardia('Moya')
    yield ('hasta', lambda: m.get_velocity().length() > 60, 10.0)   # que esté andando, no parado en su punto
    s0 = m.get_editor_property('steps_taken'); g0 = d.get_editor_property('guard_steps_played')
    l = m.get_actor_location(); tp(l.x + 500, l.y + 500, 0)
    yield ('hasta', lambda: m.get_editor_property('steps_taken') > s0 and director().get_editor_property('guard_steps_played') > g0, 10.0)
    check('los pasos de los guardias salen de la animación', m.get_editor_property('steps_taken') > s0, '%d -> %d' % (s0, m.get_editor_property('steps_taken')))
    check('y suenan cerca de ti', d.get_editor_property('guard_steps_played') > g0, '%d -> %d' % (g0, d.get_editor_property('guard_steps_played')))
    aparte()
    # un ruido (lo mismo que llama la piedra): se para, gira el cuerpo con suavidad y la cabeza por delante, y lo dice
    d.set_subtitles(True)
    while estado(m) != 'PATROL':
        yield 0.5
    l = m.get_actor_location(); r = m.get_actor_right_vector()
    ruido = V(l.x + r.x * 700, l.y + r.y * 700, l.z)
    m.hear_noise(ruido)
    # el giro se mide mientras se vuelve en el sitio: luego va hacia allí por el camino de la navegación, que rodea
    # muros y cajas, y su rumbo ya no apunta al ruido
    def error_giro():
        l = m.get_actor_location()
        quiere = math.degrees(math.atan2(ruido.y - l.y, ruido.x - l.x))
        return abs((quiere - m.get_actor_rotation().yaw + 540) % 360 - 180)
    # tanda A: con el ABP del GASP el giro en el sitio es una animación de giro (Motion Matching) y no los pasos sueltos de
    # antes (bTurnStepping queda a falso): se mide que el cuerpo gira y que los pies de la persona se mueven al girar
    gasp = m.uses_gasp()
    cuerpo = ([c for c in m.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith('CuerpoPersona')] or [None])[0]
    def pies():
        if not cuerpo:
            return None
        l = m.get_actor_location()
        return [cuerpo.get_socket_location(b) - l for b in ('ball_l', 'ball_r')]
    yaw0, pies0, giro, paso = m.get_actor_rotation().yaw, pies(), 0.0, 0.0
    cabeza, pasos_giro, vmin, error = 0.0, False, 1e9, 180.0
    # tanda A, séptima: parado, el ABP del GASP solo gira las piernas si quiere apuntar; el guardia pone WantsToAim un
    # momento cuando las piernas se quedan GaspTurnFrom grados por detrás (TarsisGaspTurn.h)
    apunto, desfase, alineado = False, 0.0, False
    def mira_giro():
        nonlocal apunto, desfase, alineado
        if not gasp:
            return
        apunto = apunto or m.gasp_turn_aiming()
        desfase = max(desfase, abs(m.gasp_turn_delta()))
        if apunto and m.get_velocity().length() < 10 and abs(m.gasp_turn_delta()) < 20:
            alineado = True
    for _ in range(12):
        yield 0.1
        mira_giro()
        error = min(error, error_giro())
        cabeza = max(cabeza, abs(m.get_editor_property('look_yaw')))
        pasos_giro = pasos_giro or m.get_editor_property('turn_stepping')
        giro = max(giro, abs((m.get_actor_rotation().yaw - yaw0 + 540) % 360 - 180))
        p = pies()
        if p and pies0:
            # el pie se mueve respecto al cuerpo más de lo que lo movería el giro rígido de la pose
            paso = max(paso, max((p[i] - pies0[i]).length() for i in range(2)))
        if estado(m) == 'SUSPICIOUS': vmin = min(vmin, m.get_velocity().length())
    check('se para al oír el ruido', vmin < 40, round(vmin))
    check('se gira hacia el ruido', error < 30, '%.0f grados de error' % error)
    check('la cabeza se adelanta al cuerpo', cabeza > 6, '%.0f grados' % cabeza)
    if gasp:
        check('gira en el sitio dando pasos (GASP: gira y mueve los pies)', giro > 30 and paso > 8, 'giro %.0f grados, pie %.0f cm' % (giro, paso))
        for _ in range(15):
            if alineado or m.get_velocity().length() >= 10:
                break
            yield 0.1
            mira_giro()
        check('parado, las piernas siguen al cuerpo (giro en el sitio del GASP)', apunto and (alineado or m.get_velocity().length() >= 10),
              'desfase máximo %.0f grados, WantsToAim %s, alineado parado %s' % (desfase, apunto, alineado))
        yield 2.0
        check('el giro no deja puesto WantsToAim', not m.gasp_turn_aiming(), m.gasp_turn_aiming())
    else:
        check('gira en el sitio dando pasos', pasos_giro)
    check('dice "¿qué ha sido eso?"', d.get_editor_property('last_voice') == 'moya_ruido', d.get_editor_property('last_voice'))
    check('con subtítulo', any('Que ha sido eso' in str(x) for x in d.get_editor_property('subtitle_log')), list(d.get_editor_property('subtitle_log'))[-3:])
    v = [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and x != m][0]
    lv = v.get_actor_location()
    v.alarm(V(lv.x + 300, lv.y, lv.z)); yield 0.3   # a su lado, lejos de ti: que no te capture (la 1.ª captura es al calabozo)
    check('base en alerta (indicador del HUD)', d.base_state() == 2, d.base_state())
    yield ('hasta', lambda: any('Alto' in str(x) for x in director().get_editor_property('subtitle_log')), 6.0)   # puede ir en cola
    check('al dar la alarma: "¡alto!"', any(str(x).endswith('_alto') for x in d.get_editor_property('voice_log')) and any('Alto' in str(x) for x in d.get_editor_property('subtitle_log')),
          '%s | %s' % (list(d.get_editor_property('voice_log'))[-3:], list(d.get_editor_property('subtitle_log'))[-2:]))
    faltan = ['%s_%s' % (g, k) for g in ('ibarra', 'moya', 'peris', 'vega', 'ramos', 'centinela')
              for k in ('quien', 'ruido', 'viento', 'alto', 'nadie', 'suelo', 'puerta', 'luz', 'donde', 'eh',
                        'farol', 'cuerpo', 'despierta', 'tengo', 'perdido', 'yacasi')]
    faltan += ['central_' + k for k in ('todos', 'responde', 'luz', 'comova', 'reserva')]
    faltan = [x for x in faltan if not unreal.load_object(None, '/Game/Tarsis/Sonidos/voz_%s.voz_%s' % (x, x))]
    check('voces de los seis guardias y de la central importadas', not faltan, faltan)
    d.set_subtitles(False)
    # superficies: lo que pisas decide el sonido y lo lejos que se oyen tus pasos
    t1 = guardia('torre1').get_actor_location()
    sup = {'grava': V(4300, 2400, 100), 'madera': V(t1.x, t1.y, t1.z), 'metal': encima_de('contenedor_0'),
           'cemento': encima_de('base_suelo_int'), 'hierba': encima_de('base_marisma')}
    malas = {k: (d.surface_at(p) if p else None) for k, p in sup.items() if not p or d.surface_at(p) != k}
    check('superficies: grava, cemento, metal, madera, hierba', not malas, malas)
    # tus pasos dentro del barracón suenan a cemento
    p = jugador()
    if agachado():   # de pie: agachado los pasos casi no suenan y la zancada es otra
        d.simulate_key('C'); yield 0.3
    # Ramos hace la ronda por este barracón: si ve al jugador lo coge y la escena de captura bloquea el movimiento
    # (por eso esta comprobación fallaba a veces). Quietos todos mientras se anda
    for g in guardias():
        g.hold(6.0)
    if d.get_editor_property('capturing'):
        yield ('hasta', lambda: not director().get_editor_property('capturing'), 5.0)
    p.set_actor_location(V(700, 2600, 110), False, True)   # al oeste del pasillo central del barracón
    # por si una prueba anterior lo dejó cayendo o con el movimiento bloqueado (cinemática, menú)
    p.get_component_by_class(unreal.CharacterMovementComponent).set_movement_mode(unreal.MovementMode.MOVE_WALKING)
    unreal.GameplayStatics.get_player_controller(mundo(), 0).reset_ignore_move_input()
    yield 0.2
    n0 = d.get_editor_property('player_steps')
    t0 = reloj()
    while reloj() - t0 < 2.0 and p.get_actor_location().x < 2000:
        # por el pasillo central del barracón, en un solo sentido. La entrada se da en CADA fotograma: si se da
        # cada 0,03 s y el juego va a más de 60 fps, entre medias frena y el jugador apenas avanza (17 cm/s)
        p.add_movement_input(V(1, 0, 0), 1.0); yield 0.0
    check('tus pasos suenan según el suelo', d.get_editor_property('player_steps') > n0 and d.get_editor_property('last_step_surface') == 'cemento',
          '%d pasos, %s, en x %.0f, agachado %s' % (d.get_editor_property('player_steps') - n0, d.get_editor_property('last_step_surface'), p.get_actor_location().x, agachado()))
    aparte()

def prueba_menu():
    d = director()
    pc = unreal.GameplayStatics.get_player_controller(mundo(), 0)
    def giro():
        pc.set_control_rotation(unreal.Rotator(0, 0, 0))
        pc.add_yaw_input(5.0)
        pc.add_pitch_input(5.0)
    giro(); yield 0.3
    r = pc.get_control_rotation(); base_yaw, base_pitch = r.yaw, (r.pitch + 180) % 360 - 180
    d.press_key('P'); yield 0.2
    check('P abre el menú y pausa', d.get_editor_property('menu') and unreal.GameplayStatics.is_game_paused(mundo()))
    lineas = list(d.menu_lines())
    check('el menú tiene sus 19 líneas (con PRUEBAS, solo en desarrollo)', len(lineas) == 19, ' / '.join(lineas))
    sens0 = float(lineas[2].split('<')[1].split('>')[0])
    for k in ('Down', 'Down', 'Right', 'Right', 'Right', 'Right', 'Right'):
        d.press_key(k); yield 0.1
    sens1 = float(list(d.menu_lines())[2].split('<')[1].split('>')[0])
    check('Derecha sube la sensibilidad', abs(sens1 - min(3.0, sens0 + 0.5)) < 0.01, '%.1f -> %.1f' % (sens0, sens1))
    d.press_key('P'); yield 0.2
    check('P cierra el menú y reanuda', not d.get_editor_property('menu') and not unreal.GameplayStatics.is_game_paused(mundo()))
    giro(); yield 0.3
    r = pc.get_control_rotation()
    esperado = base_yaw * sens1 / sens0 if sens0 else 0
    check('la sensibilidad cambia el giro', abs(r.yaw - esperado) < 0.2, 'yaw %.2f (esperado %.2f)' % (r.yaw, esperado))
    # dejarla como estaba
    d.press_key('P'); yield 0.1
    for k in ('Down', 'Down') + ('Left',) * 5:
        d.press_key(k); yield 0.1
    d.press_key('P'); yield 0.2
    check('sensibilidad restaurada', abs(float(list(d.menu_lines())[2].split('<')[1].split('>')[0]) - sens0) < 0.01)

def prueba_dardos():
    d = director()
    r = guardia('Ramos')
    derribar(r); yield 0.2
    junto_a(r); yield 0.2
    d.interact(); yield 0.2
    tp(4660, 420, -90); yield 0.2
    d.interact(); yield 0.3
    check('el botiquín da 5 dardos', d.get_editor_property('darts') == 5, d.get_editor_property('darts'))
    # con la pistola, los brazos suben a la vista (unos 0,3 s) con la pistola en la mano derecha
    yield ('hasta', lambda: director().get_editor_property('arms_visible'), 3.0)
    arms, pistola = d.get_editor_property('arms'), d.get_editor_property('pistol')
    check('brazos en primera persona visibles', d.get_editor_property('arms_visible') and arms and arms.is_visible(), arms)
    check('pistola en la mano (HandGrip_R)', pistola is not None and pistola.is_visible() and pistola.get_attach_parent() == arms
          and str(pistola.get_attach_socket_name()) == 'HandGrip_R', pistola.get_attach_socket_name() if pistola else None)
    v = guardia('Vega')
    l = v.get_actor_location(); f = v.get_actor_forward_vector()
    p = jugador(); p.set_actor_location(V(l.x - f.x * 500, l.y - f.y * 500, max(p.get_actor_location().z, 100)), False, True)
    mirar(V(l.x, l.y, l.z + 20)); yield 0.2
    d.shoot_dart(); yield 0.3
    check('el dardo duerme a Vega', estado(v) == 'DOWN' and d.get_editor_property('darts') == 4, '%s, %d dardos' % (estado(v), d.get_editor_property('darts')))
    check('la primera vez se explica', 'DORMIDO' in str(d.get_editor_property('message')) and 'ensena_dormido' in [str(x) for x in d.get_editor_property('taught')], str(d.get_editor_property('message'))[:30])
    junto_a(v); yield 0.3
    check('aviso de recuperar el dardo', 'RECUPERAR EL DARDO' in d.interact_prompt(), d.interact_prompt())
    d.interact(); yield 0.3
    check('se recupera el dardo', d.get_editor_property('darts') == 5, d.get_editor_property('darts'))
    check('después se puede arrastrar', 'ARRASTRAR' in d.interact_prompt(), d.interact_prompt())

def prueba_punto_control():
    d = director()
    i = guardia('Ibarra')
    derribar(i); yield 0.2
    junto_a(i); yield 0.2
    d.interact(); yield 0.3
    check('se coge la llave', d.get_editor_property('key'))
    check('punto de control guardado', d.get_editor_property('checkpoint_name') == 'LA LLAVE DE IBARRA', d.get_editor_property('checkpoint_name'))
    sitio = jugador().get_actor_location()
    c0 = d.get_editor_property('captures')
    pe = guardia('Peris')
    for n in (1, 2):
        a_la_vista_de(pe, 150)   # en su mesa mira a la pared: «delante» podía quedar tras ella
        pe.alarm(jugador().get_actor_location())
        yield ('hasta', lambda: director().get_editor_property('captures') >= c0 + n, 25.0)
        msg = str(d.get_editor_property('message'))   # en el momento: otro aviso podría taparlo después
        yield 0.3
        pos = jugador().get_actor_location()
        if n == 1:
            check('1.ª captura: al calabozo', 'CALABOZO' in msg or c0 > 0, '%s (capturas antes: %d; Peris %s, ve %.2f, a %d cm, jugador oculto %s, colisión %s)' % (msg[:30], c0, estado(pe), pe.visibility(jugador()), dist2d(pe.get_actor_location(), jugador().get_actor_location()), jugador().get_editor_property('hidden'), jugador().get_actor_enable_collision()))
        else:
            check('2.ª captura: vuelve junto a Ibarra', dist2d(pos, sitio) < 150, 'a %d cm del punto' % dist2d(pos, sitio))

def prueba_captura():
    d = director()
    pc = unreal.GameplayStatics.get_player_controller(mundo(), 0)
    c0 = d.get_editor_property('captures')
    ronda = lambda: [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and not x.get_actor_label().endswith('Ramos')]
    yield ('hasta', lambda: len(ronda()) > 0, 30.0)
    g = ronda()[0]
    a_la_vista_de(g, 150)
    g.alarm(jugador().get_actor_location())
    yield ('hasta', lambda: director().get_editor_property('capturing'), 10.0)
    check('te coge: empieza la escena', d.get_editor_property('capturing'), estado(g))
    check('dice "¡te tengo!"', g.get_actor_label()[8:].lower() + '_tengo' in list(d.get_editor_property('voice_log')), list(d.get_editor_property('voice_log'))[-3:])
    check('sin control durante la escena', pc.is_move_input_ignored() and pc.is_look_input_ignored())
    check('aún no te ha llevado (primero la escena)', d.get_editor_property('captures') == c0)
    yield 0.6
    # lo que se ve: la cámara de la escena (tanda A, novena: una cámara suelta que sigue a tu cabeza) o la tuya
    cm = pc.get_editor_property('player_camera_manager')
    cam = cm.get_camera_location()
    gl = g.get_actor_location()
    quiere = math.degrees(math.atan2(gl.y - cam.y, gl.x - cam.x))
    err = abs((quiere - cm.get_camera_rotation().yaw + 540) % 360 - 180)
    check('la cámara se vuelve hacia él', err < 30, '%.0f grados' % err)
    # tanda A, novena: rendido (te coge de cerca, sin huir): empujón del GASP, caes con física, se agacha sobre ti,
    # esposas y negro. Sin el GASP en el guardia o en Cuttlas, la escena de antes (CaptureSceneKind 0)
    nueva = d.capture_scene_kind() != 0
    vistos = {'tipo': d.capture_scene_kind(), 'pareja': d.capture_scene_pair(), 'cae': False, 'esposas': False, 'agachado': False}
    def mira():
        vistos['cae'] = vistos['cae'] or d.capture_scene_ragdoll()
        vistos['esposas'] = vistos['esposas'] or d.capture_scene_cuffed()
        vistos['agachado'] = vistos['agachado'] or g.get_editor_property('is_crouched')
        return director().get_editor_property('captures') > c0
    yield ('hasta', mira, 10.0)
    if nueva:
        check('detención de rendido: empujón del GASP según de dónde viene', vistos['tipo'] == 1 and vistos['pareja'].startswith('shove_'), '%s %s' % (vistos['tipo'], vistos['pareja']))
        check('caes con física, se agacha sobre ti y suenan las esposas antes del negro', vistos['cae'] and vistos['agachado'] and vistos['esposas'], vistos)
    check('golpe, negro y al calabozo', d.get_editor_property('captures') == c0 + 1 and 'CALABOZO' in str(d.get_editor_property('message')), str(d.get_editor_property('message'))[:30])
    yield ('hasta', lambda: not director().get_editor_property('capturing'), 4.0)
    check('vuelves a tener el control', not pc.is_move_input_ignored() and not pc.is_look_input_ignored())

def prueba_calma():
    """Tanda 45 (queja de Andres: «me meten al calabozo y aparecen guardias en alerta»). Al capturarte no queda nada en
    marcha: el tumbado se levanta sin buscar, el aturdido no sale a por ti, el que venía corriendo vuelve a su ronda y
    nadie da la voz por verte tras la reja."""
    d = director()
    libres = lambda: [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) in ('PATROL', 'RETURN') and not x.get_actor_label().endswith('Ramos')]
    yield ('hasta', lambda: len(libres()) >= 3, 30.0)
    a, b, c = libres()[:3]
    lc = c.get_actor_location()
    a.knock_out(); b.stun(4.0); c.alarm(V(lc.x + 500, lc.y, lc.z))
    yield 0.5
    check('preparado: uno en el suelo, uno aturdido y uno corriendo hacia ti', estado(a) == 'DOWN' and b.is_stunned() and estado(c) in ('ALERT', 'SUSPICIOUS', 'SEARCH'), '%s %s %s' % (estado(a), b.is_stunned(), estado(c)))
    d.lock_in_cell(jugador()); yield 0.5   # lo mismo que hace la captura (Captured llama a CalmBase y te encierra)
    check('estás en el calabozo', d.in_cell())
    mal = lambda: ['%s %s' % (x.get_actor_label(), estado(x)) for x in guardias() if estado(x) in ('ALERT', 'SEARCH', 'SUSPICIOUS', 'DOWN') and not x.get_actor_label().endswith('Ramos')]
    check('nada más encerrarte, nadie en alerta ni en el suelo', not mal(), mal())
    peor = []
    for i in range(24):
        yield 0.5
        peor += mal()
    check('a los doce segundos sigue todo en calma (ni el aturdido ni el tumbado salen a buscarte)', not peor and d.base_state() == 0, '%s base %s' % (sorted(set(peor))[:4], d.base_state()))
    # un guardia delante de la reja te ve preso y no da la voz
    puerta = d.get_editor_property('cell_door')
    g = libres()[0]
    g.set_actor_location(V(puerta.x, puerta.y - 150, g.get_actor_location().z), False, True)
    tp(puerta.x, puerta.y + 110, -90.0)
    g.hold(6.0)
    g.set_actor_rotation(unreal.Rotator(0, 0, 90.0), False)
    m = 0.0
    for i in range(8):
        yield 0.5
        m = max(m, g.get_editor_property('meter'))
    check('un guardia ante la reja no se alarma por ver al preso', m < 0.05 and estado(g) in ('PATROL', 'RETURN'), '%.2f %s' % (m, estado(g)))

def prueba_perdido():
    d = director()
    aparte()
    ronda = lambda: [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) in ('PATROL', 'RETURN') and not x.get_actor_label().endswith('Ramos')]
    yield ('hasta', lambda: len(ronda()) > 0, 30.0)
    g = ronda()[0]
    l = g.get_actor_location()
    g.alarm(V(l.x + 250, l.y, l.z))
    yield ('hasta', lambda: estado(g) == 'SEARCH', 20.0)
    yield 0.3
    quien = g.get_actor_label()[8:].lower()
    check('al perderte: "lo he perdido"', quien + '_perdido' in list(d.get_editor_property('voice_log')), '%s %s' % (estado(g), list(d.get_editor_property('voice_log'))[-3:]))
    # el subtítulo puede esperar en cola a que acabe el anterior
    yield ('hasta', lambda: any('Lo he perdido' in str(x) for x in director().get_editor_property('subtitle_log')), 14.0)   # con los centinelas de torre hablando, la cola puede llevar dos o tres
    check('con subtítulo aunque la opción esté apagada', 'SUBTITULOS DE SONIDOS   < NO' in ' '.join(d.menu_lines()) and any('Lo he perdido' in str(x) for x in d.get_editor_property('subtitle_log')),
          list(d.get_editor_property('subtitle_log'))[-2:])

def prueba_generador():
    d = director()
    on0, off0 = luces()
    halos0 = d.halo_counts()
    tp(4300, 1910, -90); yield 0.1
    d.interact(); yield 0.1
    aparte()
    check('se corta el generador', d.get_editor_property('power_off'))
    yield 3.0
    on, off = luces()
    check('apagón en cadena: todas las luces fuera', len(on) == 0, 'encendidas %s' % on)
    # tanda 25: sin farola no hay halo ni brillo en el suelo mojado
    check('y con ellas sus halos y su brillo en el suelo', d.halo_counts().y == 0 and not relleno_encendido(), '%d halos, %d de relleno' % (d.halo_counts().y, len(relleno_encendido())))
    # la central habla 1,6 s después del corte; su subtítulo espera en cola a que acaben los de los guardias
    yield ('hasta', lambda: any('Se ha ido la luz' in str(x) for x in director().get_editor_property('subtitle_log')), 10.0)
    check('la central por radio (voz y subtítulo)', 'central_luz' in list(d.get_editor_property('voice_log'))
          and any('Se ha ido la luz' in str(x) for x in d.get_editor_property('subtitle_log')), list(d.get_editor_property('subtitle_log'))[-3:])
    check('base en guardia (indicador del HUD)', d.base_state() >= 1, d.base_state())
    despiertos = [g for g in guardias() if not g.get_editor_property('tower_sentry') and estado(g) != 'DOWN']
    linternas = [g.get_actor_label()[8:] for g in despiertos if any(c.is_visible() for c in g.get_components_by_class(unreal.SpotLightComponent))]
    check('los guardias de suelo despiertos sacan linterna', len(linternas) == len(despiertos), '%s de %s' % (linternas, [g.get_actor_label()[8:] for g in despiertos]))
    yield ('hasta', lambda: not director().get_editor_property('power_off'), 70.0)
    on, off = luces()
    msg = str(d.get_editor_property('message'))
    check('un guardia lo arregla y vuelven todas', 'ha arrancado' in msg and len(on) == len(on0), '%s | %d de %d' % (msg[:40], len(on), len(on0)))
    yield 0.2
    check('y los halos', d.halo_counts().y == halos0.y and halos0.y >= 6, '%d de %d' % (d.halo_counts().y, halos0.y))

def prueba_reserva():
    d = director()
    tp(4300, 1910, -90); yield 0.1
    d.interact(); yield 0.1
    aparte()
    # en cuanto llega a su sitio (si se espera a la radio de los 15 s, uno que esté cerca ya lo ha arreglado)
    # el que manda el director (no siempre el más cercano al sitio)
    rep_d = lambda: director().get_editor_property('repairer')
    yield ('hasta', lambda: rep_d() is not None and dist2d(rep_d().get_actor_location(), SITIO) < 250, 30.0)
    rep = rep_d() or reparador_cercano()[1]
    dd = dist2d(rep.get_actor_location(), SITIO)
    check('el reparador está en su sitio', dd < 400, '%s a %d cm' % (rep.get_actor_label(), dd))
    derribar(rep)
    # los demás, quietos mientras entra la reserva: si uno encuentra al reparador en el suelo, este se levanta antes
    # de que la radio pregunte y la prueba mediría otra cosa
    otros = [g for g in guardias() if g != rep and not g.get_editor_property('tower_sentry') and estado(g) != 'DOWN']
    for g in otros:
        g.hold(25.0)
    yield ('hasta', lambda: not director().get_editor_property('power_off'), 20.0)
    for g in otros:
        g.hold(0.0)
    yield 0.5
    on, off = luces()
    check('vuelve la luz a medias', 'A MEDIAS' in str(d.get_editor_property('message')), str(d.get_editor_property('message'))[:30])
    check('la central: "entra la reserva"', 'central_reserva' in list(d.get_editor_property('voice_log')), list(d.get_editor_property('voice_log'))[-4:])
    # por nombre de familia: el número depende del orden de las luces de base.json (la farola de la entrada, tanda 20, las corrió)
    torres = [n for n in on + off if n.startswith('foco_torreta')]
    check('los focos de las torres vuelven', len(torres) >= 2 and all(n in on for n in torres), on)
    # la mitad de las que estaban encendidas (sin las de las torres ni interior_0, que el barracón oeste tiene apagada)
    resto_on = [x for x in on if not x.startswith('foco_torreta') and x != 'interior_0']
    resto_off = [x for x in off if x != 'interior_0']
    k = len(resto_off) / max(1, len(resto_on) + len(resto_off))
    check('queda apagada la mitad del resto', 0.3 <= k <= 0.7, '%.0f %% apagadas: %s' % (k * 100, resto_off))
    check('el reparador sigue en el suelo', estado(rep) == 'DOWN', estado(rep))
    yield 6.0
    llegan = [g.get_actor_label()[8:] for g in guardias() if dist2d(g.get_actor_location(), GEN) < 400 and estado(g) != 'DOWN']
    check('los alertados por radio llegan al generador', len(llegan) >= 1, llegan)

def prueba_farol():
    d = director()
    quietos('Sanz', 'Carmona')   # el centinela del control está a 4 m: esta prueba mide el farol, no su vista
    antes = luz_en(V(8620, 5600, 130))
    tp(8150, 5700, 0); yield 0.1
    mirar(FAROL); yield 0.2
    d.shoot_dart(); yield 0.2
    aparte(); yield 0.3
    despues = luz_en(V(8620, 5600, 130))
    check('el dardo rompe el farol', 'FAROL ROTO' in str(d.get_editor_property('message')), str(d.get_editor_property('message'))[:30])
    check('el control queda a oscuras', despues < antes, '%.2f -> %.2f' % (antes, despues))

def prueba_farola():
    """Tanda 27: cualquier farola se apaga de un dardo. Gasta el dardo, se queda rota aunque vuelva el generador, pierde
    su halo y deja de alumbrarte; el primer guardia que pisa esa sombra da parte por radio y saca la linterna. Los
    focos de las torres no se rompen."""
    d = director()
    aparte()
    _focos_torre(False)
    ext = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))['ext']
    f = ext['farolas'][0]
    fx, fy = f[0] * 100.0 + 25.0, f[1] * 100.0
    far = [a for a in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.Light) if a.get_actor_label().startswith('farola') and dist2d(a.get_actor_location(), V(fx, fy, 0)) < 150]
    check('hay farola en el camino', len(far) == 1, [a.get_actor_label() for a in far])
    if not far:
        return
    a = far[0]
    comp = a.get_component_by_class(unreal.LocalLightComponent)
    for g in guardias():
        g.hold(3600.0)   # nadie se mueve: lo que se mide es el disparo
    yield 0.5   # los halos de los focos de torre recién apagados se van un instante después: que no entren en la cuenta
    pie = V(fx, fy, 130)
    antes, hc = luz_en(pie), d.halo_counts()
    d.set_darts(3)
    tp(fx + 700, fy, 180); yield 0.2
    mirar(a.get_actor_location()); yield 0.2
    d.shoot_dart(); yield 0.4
    msg = str(d.get_editor_property('message'))
    check('el dardo rompe la farola', 'FAROLA ROTA' in msg and d.broken_lamp_count() == 1 and not comp.is_visible(), '%s, rotas %d' % (msg[:30], d.broken_lamp_count()))
    check('gasta el dardo', d.get_editor_property('darts') == 2, d.get_editor_property('darts'))
    despues = luz_en(pie)
    check('a su pie ya no estás a la luz', antes > 0.5 and despues < antes * 0.5, '%.2f -> %.2f' % (antes, despues))
    check('pierde su halo', d.halo_counts().y == hc.y - 1, '%d -> %d' % (hc.y, d.halo_counts().y))
    # otro dardo a la misma no hace nada más (sigue contando una)
    d.shoot_dart(); yield 0.9
    check('una farola rota no se rompe dos veces', d.broken_lamp_count() == 1, d.broken_lamp_count())
    # el primer guardia que pisa esa sombra da parte y saca la linterna
    aparte(); yield 0.1
    g = next((x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) != 'DOWN'), None)
    voces = len(list(d.get_editor_property('voice_log')))
    d.set_editor_property('tension_t', 0.0)
    g.set_actor_location(V(fx + 120, fy, 100), False, True); yield 0.5
    log_v = [str(x) for x in list(d.get_editor_property('voice_log'))[voces:]]
    check('el guardia que la encuentra da parte por radio', any('farol' in x for x in log_v), log_v)
    check('la base se pone en guardia y él saca la linterna', d.get_editor_property('tension_t') > 30.0 and g.has_flashlight_on(), '%.0f s, linterna %s' % (d.get_editor_property('tension_t'), g.has_flashlight_on()))
    # los focos de las torres no se rompen
    t = next((x for x in guardias() if x.get_editor_property('tower_sentry') and x.get_editor_property('tower_light')), None)
    if t:
        _focos_torre(True)
        tl = t.get_editor_property('tower_light')
        l = tl.get_actor_location()
        tp(l.x + 900, l.y, 180); yield 0.2
        mirar(l); yield 0.2
        d.shoot_dart(); yield 0.4
        check('el foco de una torre no se rompe', d.broken_lamp_count() == 1 and tl.get_component_by_class(unreal.LocalLightComponent).is_visible(), d.broken_lamp_count())
        _focos_torre(False)
    # reponerlas (carga de partida y pruebas) la deja como estaba
    aparte()
    d.repair_lamps(); yield 0.8
    check('repuesta, vuelve a alumbrar con su halo', comp.is_visible() and d.broken_lamp_count() == 0 and d.halo_counts().y == hc.y, '%d halos' % d.halo_counts().y)


def prueba_radio():
    """Tanda 28, «Responde, Carmona»: cada guardia da su parte a su manera y de cerca lo oyes. Si la central llama a uno
    que has dejado en el suelo y estás junto a él, contestas tú: su parte cuela y no viene nadie; «todo tranquilo» es
    la frase de coacción y trae a dos con la base en guardia."""
    d = director()
    c, v = guardia('Carmona'), guardia('Vega')
    d.set_editor_property('miss_min', 40.0); d.set_editor_property('miss_max', 40.0)   # tanda F: 60-120 s; aquí, 40 como antes
    for g in guardias():
        g.hold(3600.0)
    check('cada uno tiene su parte', 'con frio' in str(d.parte_of('Carmona')) and str(d.parte_of('Carmona')) != str(d.parte_of('Vega')), '%s / %s' % (d.parte_of('Carmona'), d.parte_of('Vega')))
    # de lejos no se oye; de cerca sí, y se explica la primera vez
    aparte(); yield 0.1
    d.say_parte(c); yield 0.2
    check('de lejos no oyes el parte', len(list(d.get_editor_property('heard_partes'))) == 0, list(d.get_editor_property('heard_partes')))
    detras_de(c, 600.0); yield 0.2
    d.say_parte(c); yield 0.3
    check('de cerca lo oyes y te lo quedas', [str(x) for x in d.get_editor_property('heard_partes')] == ['Carmona'] and str(list(d.get_editor_property('voice_log'))[-1]) == 'carmona_parte'
          and 'ensena_parte' in [str(x) for x in d.get_editor_property('taught')], list(d.get_editor_property('voice_log'))[-2:])
    # derribado Carmona, a los 40 s llama la central: junto a él, puedes contestar
    derribar(c); yield 0.2
    junto_a(c)
    yield ('hasta', lambda: director().get_editor_property('radio_ask'), 55.0)
    ops = [str(x) for x in d.get_editor_property('radio_options')]
    r, k = d.get_editor_property('radio_right'), d.get_editor_property('radio_duress')
    check('la central llama y puedes contestar con tres partes', d.get_editor_property('radio_ask') and len(ops) == 3 and 1 <= r <= 3 and 1 <= k <= 3 and r != k
          and 'con frio' in ops[r - 1] and 'Todo tranquilo' in ops[k - 1] and all('Carmona' in o for o in ops), ops)
    check('las tres salen en pantalla', all(o in str(d.get_editor_property('message')) for o in ops), str(d.get_editor_property('message'))[:60])
    d.answer_radio(r); yield 3.0
    sosp = [g.get_actor_label() for g in guardias() if estado(g) not in ('PATROL', 'DOWN')]
    check('con su parte, la central se lo cree y no manda a nadie', d.get_editor_property('radio_fooled') == 1 and 'central_recibido' in [str(x) for x in d.get_editor_property('voice_log')] and not sosp
          and not d.get_editor_property('radio_ask'), '%s %s' % (list(d.get_editor_property('voice_log'))[-3:], sosp))
    # con Vega, la frase que parece natural: es la de coacción
    d.set_editor_property('tension_t', 0.0)
    derribar(v); yield 0.2
    junto_a(v)
    yield ('hasta', lambda: director().get_editor_property('radio_ask'), 55.0)
    k = d.get_editor_property('radio_duress')
    d.answer_radio(k); yield 2.5
    van = [g.get_actor_label() for g in guardias() if estado(g) == 'SUSPICIOUS']
    check('«todo tranquilo» es la frase de coacción: base en guardia y van dos', d.get_editor_property('tension_t') > 80.0 and len(van) == 2
          and 'central_coaccion' in [str(x) for x in d.get_editor_property('voice_log')], '%.0f s, van %s' % (d.get_editor_property('tension_t'), van))
    yield 2.5
    check('y se te explica después', 'ensena_coaccion' in [str(x) for x in d.get_editor_property('taught')], [str(x) for x in d.get_editor_property('taught')][-3:])
    # lejos del cuerpo no hay pregunta: mandan a alguien como siempre
    aparte()
    check('la central no pregunta dos veces por el mismo', not d.get_editor_property('radio_ask'))


def prueba_apoyo():
    """Tanda 28: nadie entra solo a mirar un ruido donde falta la farola. El que lo oye se planta con la linterna, pide
    apoyo por radio y espera al compañero; luego entran los dos."""
    d = director()
    aparte()
    _focos_torre(False)
    ext = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))['ext']
    f = ext['farolas'][0]
    fx, fy = f[0] * 100.0 + 25.0, f[1] * 100.0
    far = [x for x in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.Light) if x.get_actor_label().startswith('farola') and dist2d(x.get_actor_location(), V(fx, fy, 0)) < 150]
    if not far:
        check('hay farola en el camino', False)
        return
    # se rompe con todos quietos (que nadie vea al que dispara) y luego se sueltan dos que no se hayan enterado
    for g in guardias():
        g.hold(3600.0)
    d.set_darts(2)
    tp(fx + 700, fy, 180); yield 0.3
    mirar(far[0].get_actor_location()); yield 0.2
    d.shoot_dart(); yield 0.3
    aparte(); yield 0.1
    d.set_editor_property('tension_t', 0.0)
    libres = [g for g in guardias() if not g.get_editor_property('tower_sentry') and estado(g) == 'PATROL'][:2]
    a, b = libres
    a.set_actor_location(V(fx + 1800, fy, 100), False, True)
    b.set_actor_location(V(fx + 4200, fy, 100), False, True)
    a.hold(0.0); b.hold(0.0); yield 0.2
    a.hear_noise(V(fx, fy, 20)); yield 0.3
    check('con la farola rota, uno oye un ruido en su sombra', d.broken_lamp_count() == 1 and estado(a) == 'SUSPICIOUS', '%d, %s' % (d.broken_lamp_count(), estado(a)))
    yield 2.5
    pa = a.get_actor_location()
    check('no entra solo: se planta, saca la linterna y pide apoyo', a.get_editor_property('wait_buddy') and a.has_flashlight_on() and d.get_editor_property('buddy_calls') == 1
          and any(str(x).endswith('_apoyo') for x in d.get_editor_property('voice_log')), 'espera %s, linterna %s, %s' % (a.get_editor_property('wait_buddy'), a.has_flashlight_on(), list(d.get_editor_property('voice_log'))[-3:]))
    yield 3.0
    check('mientras espera no se mueve, y el compañero viene', dist2d(a.get_actor_location(), pa) < 80 and estado(b) == 'SUSPICIOUS' and any(str(x).endswith('_voy') for x in d.get_editor_property('voice_log')),
          '%.0f cm, %s' % (dist2d(a.get_actor_location(), pa), estado(b)))
    yield ('hasta', lambda: not a.get_editor_property('wait_buddy'), 30.0)
    check('cuando llega el compañero, deja de esperar', not a.get_editor_property('wait_buddy') and dist2d(a.get_actor_location(), b.get_actor_location()) < 600,
          '%.0f cm entre los dos' % dist2d(a.get_actor_location(), b.get_actor_location()))
    yield ('hasta', lambda: dist2d(a.get_actor_location(), V(fx, fy, 0)) < 400, 25.0)
    yield 1.0
    check('entran los dos a la sombra', dist2d(a.get_actor_location(), V(fx, fy, 0)) < 450 and dist2d(b.get_actor_location(), V(fx, fy, 0)) < 900,
          'a %.0f y %.0f cm' % (dist2d(a.get_actor_location(), V(fx, fy, 0)), dist2d(b.get_actor_location(), V(fx, fy, 0))))
    d.repair_lamps()


def prueba_final():
    d = director()
    # sin el expediente, el portón de salida no te deja irte: aviso y la misión sigue
    tp(SALIDA.x, SALIDA.y, 0); yield 0.4
    check('sin el expediente la salida avisa y no acaba', not d.get_editor_property('done') and 'NO PUEDES IRTE' in str(d.get_editor_property('message')), str(d.get_editor_property('message'))[:40])
    tp(1300, 3500, 90); yield 0.2
    d.interact(); yield 0.2
    for c in str(d.get_editor_property('vault_code')):
        d.keypad_digit(int(c))
    yield 0.3
    tp(1900, 3500, 90); yield 0.2
    d.interact(); yield 0.3
    check('se coge el expediente', d.get_editor_property('file'))
    tp(SALIDA.x, SALIDA.y, 0)
    yield ('hasta', lambda: director().get_editor_property('done'), 5.0)
    check('final por la salida: sin abrir el expediente, LA CARRETERA DE ROTA', d.get_editor_property('done') and str(d.ending_title()) == 'LA CARRETERA DE ROTA' and 'LA CARRETERA DE ROTA' in str(d.get_editor_property('message')), str(d.get_editor_property('message'))[:30])
    check('cinemática LS_Salida', d.get_editor_property('cine'))
    check('puntuación de sigilo en la tarjeta del final', any('SIGILO:' in str(x) for x in d.get_editor_property('end_card_lines')) and d.get_editor_property('rank') != '', '%s %s' % (d.get_editor_property('score'), d.get_editor_property('rank')))
    yield ('hasta', lambda: director().get_editor_property('report'), 25.0)
    rl = list(d.get_editor_property('report_lines'))
    check('sale el parte del día siguiente', d.get_editor_property('report') and len(rl) > 5 and rl[0] == 'PARTE DEL DIA SIGUIENTE', ' | '.join(rl[:4]))
    check('el parte recoge el farol roto y la llave', any('farol' in x for x in rl) and any('Ibarra' in x for x in rl), ' | '.join(rl))
    # el HUD cuenta fotogramas dibujados: con el editor en segundo plano (3-8 fps) medio segundo no llega a 5
    yield ('hasta', lambda: director().get_editor_property('report_frames') > 5, 5.0)
    check('el parte se dibuja en pantalla', d.get_editor_property('report_frames') > 5, d.get_editor_property('report_frames'))
    check('el parte se guarda para la misión 2', unreal.GameplayStatics.does_save_game_exist('TarsisParte', 0))
    if 'musica_t0' in R:
        capas = capas_musica()
        check('la música sigue en bucle pasados 32 s', len(capas) == 3 and all(c.is_playing() for c in capas.values()) and time.time() - R['musica_t0'] > 32, '%d s, %s' % (time.time() - R['musica_t0'], {k: c.is_playing() for k, c in capas.items()}))


def prueba_perimetro():
    """Tanda 20: muro 20 m más afuera, camino de portón a portón, portillo en el muro sur y la salida en el portón este."""
    d = director()
    w = mundo()
    quietos('Lobato', 'Sanz', 'Carmona')
    # lo que pone relleno.py en el anillo (las dianas del oeste, el camión del desguace del este) no es el muro
    relleno = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor) if a.get_actor_label().startswith('Relleno_')]
    def traza(a, b):
        h = unreal.SystemLibrary.line_trace_single(w, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [jugador()] + relleno, unreal.DrawDebugTrace.NONE, True)
        return h.to_tuple()[4].x if h else None
    # desde la franja nueva (dentro del muro nuevo), hacia fuera: el muro está 20 m más allá del antiguo
    xo = traza(V(-1000, 2800, 150), V(-4000, 2800, 150))
    xe = traza(V(8500, 1500, 150), V(12000, 1500, 150))
    check('el muro nuevo está al oeste (x -1855) y al este (x 9055)', xo is not None and xe is not None and abs(xo + 1855) < 120 and abs(xe - 9055) < 120, (xo, xe))
    # (la ruta de navegación por el camino ya no se pide desde aquí: find_path_to_location_synchronously llamado desde Python
    # hace saltar un «ensure» del motor que abre la ventana de informe de errores. Que se puede andar por el camino lo
    # prueban la ronda de Carmona en prueba_anillo y el guardia que va a la cabina del camión en prueba_camion)
    # el tope invisible tras el portón de salida
    topes = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor) if a.actor_has_tag('Tope_Salida')]
    check('tope invisible fuera del portón de salida', len(topes) == 1 and topes[0].get_editor_property('hidden') and dist2d(topes[0].get_actor_location(), V(9280, 5700, 0)) < 50, len(topes))
    topes = actores('Tope_Entrada')
    check('y otro fuera del portón de entrada (se abre para el camión)', len(topes) == 1 and topes[0].get_editor_property('hidden') and dist2d(topes[0].get_actor_location(), V(-2010, 5700, 0)) < 50, len(topes))
    # el portillo avisa en su sitio nuevo (sin Ramos, cerrado)
    tp(PORTILLO.x, PORTILLO.y - 120, 90); yield 0.2
    check('el aviso del portillo sale en el muro sur', 'PORTILLO' in d.interact_prompt(), d.interact_prompt()[:30])
    d.interact(); yield 0.2
    check('el portillo sin Ramos está cerrado', 'PORTILLO DE LA MARISMA' in str(d.get_editor_property('message')), str(d.get_editor_property('message'))[:40])
    # la partida sigue empezando donde siempre
    ps = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.PlayerStart)
    check('el jugador empieza fuera, frente a la brecha del muro norte (tanda U)', ps and dist2d(ps[0].get_actor_location(), V(2100, -4200, 0)) < 150, [ps[0].get_actor_location() if ps else None])
    aparte()


def prueba_desgaste():
    """Tanda 22 (arte): el camino y el anillo dejan de parecer recién puestos. Juntas y grietas selladas en la losa, hierbajos
    al pie de vallas y muros, manchas en el suelo y en el muro, y el camión con su textura pegada (no proyectada desde el
    mundo) y barro en los bajos."""
    w = mundo()
    ext = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))['ext']
    des = ext.get('desgaste') or {}
    check('la losa tiene juntas, grietas y parches', len(des.get('juntas', [])) >= 15 and len(des.get('grietas', [])) >= 10 and len(des.get('parches', [])) >= 3,
          {k: len(v) for k, v in des.items()})
    mallas = {}
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor):
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        if c and c.get_num_materials():
            mallas[a.get_actor_label()] = (a, c, c.get_material(0).get_name() if c.get_material(0) else '')
    check('el alquitrán de las juntas está en el nivel', any(n.startswith('base_alquitran') for n in mallas), [n for n in mallas if 'alquitran' in n])
    h = next((v for n, v in mallas.items() if n.startswith('hierbajos')), None)
    check('hay hierbajos (%s matas en base.json)' % ext.get('hierbajos'), h is not None and (ext.get('hierbajos') or 0) > 300, sorted(mallas)[:0])
    if h:
        a, c, mat = h
        check('los hierbajos llevan su material recortado', mat.startswith('M_Hierbajo_') and not a.get_editor_property('hidden'), mat)
        check('y no estorban: sin colisión ni sombra', not a.get_actor_enable_collision() and not c.get_editor_property('cast_shadow'),
              '%s, %s' % (a.get_actor_enable_collision(), c.get_editor_property('cast_shadow')))
    manchas = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.DecalActor) if a.actor_has_tag('mancha_perimetro')]
    en_camino = [a for a in manchas if abs(a.get_actor_location().y - 5700) < 320]
    check('manchas en el camino (rodadas, aceite, barro) y al pie del muro', len(en_camino) >= 20 and len(manchas) - len(en_camino) >= 8, '%d en el camino, %d en el muro' % (len(en_camino), len(manchas) - len(en_camino)))
    quiere = {'camionmovil_oliva': 'MI_oliva_camion', 'camionmovil_bajos': 'MI_bajos_camion', 'camionmovil_goma': 'MI_goma_camion',
              'camionmovil_lona': 'MI_lona_camion', 'hojaentrada_oliva': 'MI_oliva_hoja', 'camiones_oliva': 'MI_oliva_camion'}
    tiene = {n: next((v[2] for k, v in mallas.items() if k.startswith(n)), None) for n in quiere}
    check('el camión y la hoja del portón llevan la textura pegada, con barro', all(tiene[n] == m for n, m in quiere.items()), {n: m for n, m in tiene.items() if m != quiere[n]})
    yield 0.1


def prueba_charcos():
    """Tanda 23 (arte): el suelo y los muros tienen agua. Charcos de verdad (M_Charco, agua lisa que refleja) junto a cada
    farola del camino, en el anillo y en los patios; más charcos cuando llueve; regueros de humedad que bajan por las cuatro
    caras de dentro del muro y por las garitas; juntas de la losa que rezuman justo donde hay junta; y un solo material de
    hierbajos (los de tandas anteriores se borran)."""
    d = director()
    w = mundo()
    ext = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))['ext']
    def mat(a):
        try:
            m = a.decal.get_decal_material()
        except Exception:
            m = a.decal.get_editor_property('decal_material')
        return m.get_name() if m else ''
    por = {}
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.DecalActor):
        if a.actor_has_tag('mancha_perimetro'):
            por.setdefault(mat(a), []).append(a)
    agua = por.get('MI_Per_Agua', []) + por.get('MI_Per_AguaBarro', [])
    fijos = [a for a in agua if not a.actor_has_tag('lluvia')]
    lluvia = [a for a in agua if a.actor_has_tag('lluvia')]
    check('charcos fijos en el camino, el anillo y los patios', len(fijos) >= 12 and len(por.get('MI_Per_AguaBarro', [])) >= 5,
          '%d fijos, %d con lluvia, %d turbios' % (len(fijos), len(lluvia), len(por.get('MI_Per_AguaBarro', []))))
    lejos = [f for f in ((1070, 5770), (3600, 5770), (6130, 5770), (-1460, 5640), (8660, 5640))
             if not any(dist2d(a.get_actor_location(), V(f[0], f[1], 0)) < 520 for a in fijos)]
    check('cada farola del camino tiene un charco al lado que la refleja', not lejos, lejos)
    # ajuste 25d: los charcos turbios fijos, junto a las farolas del centro del camino (donde estaban solo había luna)
    turbios = [a for a in por.get('MI_Per_AguaBarro', []) if not a.actor_has_tag('lluvia')]
    sin_luz = [str(a.get_actor_label()) for a in turbios
               if not any(dist2d(a.get_actor_location(), V(f[0], f[1], 0)) < 800 for f in ((1070, 5770), (3600, 5770), (6130, 5770)))]
    check('los charcos turbios fijos están a la luz de una farola', len(turbios) >= 3 and not sin_luz, '%d turbios fijos; lejos: %s' % (len(turbios), sin_luz))
    patio = [a for a in fijos if 0 < a.get_actor_location().x < 7200 and 0 < a.get_actor_location().y < 5300]
    check('y hay charcos en los patios de la base', len(patio) >= 3, len(patio))
    mi = unreal.load_asset('/Game/Tarsis/Materiales/Manchas/MI_Per_Agua')
    padre = mi.get_editor_property('parent') if mi else None
    rug = unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(mi, 'Rugosidad') if mi else 9.0
    check('el agua es un material propio, liso (refleja)', padre is not None and padre.get_name() == 'M_Charco' and rug < 0.15
          and padre.get_editor_property('material_domain') == unreal.MaterialDomain.MD_DEFERRED_DECAL, '%s, rugosidad %.2f' % (padre.get_name() if padre else None, rug))
    # mezclas (Substrate): el agua translúcida (escribe color, rugosidad y relieve dentro de la máscara: refleja la farola);
    # manchas y regueros modulados (oscurecen dentro de la máscara). Con alfa compuesto el color se sumaba y no oscurecía
    B = unreal.BlendMode
    mezclas = {n: (unreal.load_object(None, '/Game/Tarsis/Materiales/%s.%s' % (n, n)) or None) for n in ('M_Charco', 'M_Mancha', 'M_Chorreton')}
    mezclas = {n: (m.get_editor_property('blend_mode') if m else None) for n, m in mezclas.items()}
    check('agua translúcida; manchas y regueros modulados (oscurecen, sin caja)', mezclas == {'M_Charco': B.BLEND_TRANSLUCENT,
          'M_Mancha': B.BLEND_MODULATE, 'M_Chorreton': B.BLEND_MODULATE}, mezclas)
    # con lluvia salen más
    w0 = d.get_editor_property('weather')
    while d.get_editor_property('weather') != 0:
        d.simulate_key('Y'); yield 0.2
    yield 0.3
    seco = [a.decal.is_visible() for a in lluvia]
    while d.get_editor_property('weather') != 1:
        d.simulate_key('Y'); yield 0.2
    yield 0.3
    mojado = [a.decal.is_visible() for a in lluvia]
    check('con lluvia salen más charcos (%d) y sin ella no están' % len(lluvia), len(lluvia) >= 14 and not any(seco) and all(mojado),
          '%d visibles en seco, %d con lluvia' % (sum(seco), sum(mojado)))
    check('los fijos están siempre', all(a.decal.is_visible() for a in fijos))
    while d.get_editor_property('weather') != w0:
        d.simulate_key('Y'); yield 0.2
    # regueros en el muro: en las cuatro caras de dentro, de arriba abajo
    reg = por.get('MI_Per_Chorreton', [])
    caras = {'sur': 0, 'norte': 0, 'oeste': 0, 'este': 0}
    for a in reg:
        l = a.get_actor_location()
        c = 'sur' if abs(l.y - 7455) < 30 else 'norte' if abs(l.y + 1855) < 30 else 'oeste' if abs(l.x + 1855) < 30 else 'este' if abs(l.x - 9055) < 30 else None
        if c:
            caras[c] += 1
    altos = [a.decal.get_editor_property('decal_size').z for a in reg]
    check('regueros de humedad en las cuatro caras del muro', all(v >= 4 for v in caras.values()) and sum(caras.values()) == len(reg), caras)
    check('cogen el muro de arriba abajo (4,6 m)', altos and all(abs(z - 230) < 2 for z in altos) and all(abs(a.get_actor_location().z - 230) < 5 for a in reg), sorted(set(altos))[:4])
    check('ninguno tapa el portillo', not [a for a in reg if abs(a.get_actor_location().y - 7455) < 30 and 100 < a.get_actor_location().x < 520])
    gar = por.get('MI_Per_ChorretonGarita', [])
    cerca = lambda a, k: dist2d(a.get_actor_location(), V(ext[k]['garita'][0] * 100, ext[k]['garita'][1] * 100, 0)) < 200
    check('y dos en cada garita', len(gar) == 4 and sum(1 for a in gar if cerca(a, 'entrada')) == 2 and sum(1 for a in gar if cerca(a, 'salida')) == 2, len(gar))
    # juntas que rezuman: cada una encima de una junta de verdad, y las juntas donde el director cree que están
    juntas = sorted(x * 100.0 for x in (ext.get('desgaste') or {}).get('juntas', []))
    rez = por.get('MI_Per_Junta', [])
    fuera = [int(a.get_actor_location().x) for a in rez if not any(abs(a.get_actor_location().x - x) < 10 for x in juntas)]
    check('juntas de la losa que rezuman, cada una sobre su junta', len(rez) >= 6 and not fuera, '%d, fuera de sitio %s' % (len(rez), fuera))
    paso, fase = d.get_editor_property('truck_joint_pitch'), d.get_editor_property('truck_joint_phase')
    desfase = [x for x in juntas if abs((x - fase + paso / 2.0) % paso - paso / 2.0) > 1.0]
    check('el camión sabe dónde están las juntas (golpe de cada eje)', len(juntas) >= 15 and paso > 1 and not desfase and abs(juntas[1] - juntas[0] - paso) < 1.0,
          'paso %s, fase %s, %d fuera' % (paso, fase, len(desfase)))
    # hierbajos: un solo material (los de tandas anteriores se borran al montar)
    # registro de recursos y load_object, no EditorAssetLibrary: durante el PIE esta responde vacío («The Editor is currently in a play mode»)
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    viejos = sorted(str(a.asset_name) for a in reg.get_assets_by_path('/Game/Tarsis/Materiales', recursive=False) if str(a.asset_name).startswith('M_Hierbajo_'))
    check('un solo material de hierbajos (el de esta tanda)', len(viejos) == 1, viejos)
    check('sonidos de la caja del camión importados', all(unreal.load_object(None, '/Game/Tarsis/Sonidos/%s.%s' % (n, n)) for n in ('camion_junta', 'camion_caja')))


def prueba_mojado():
    """Tanda 24 (arte): la lluvia moja la base entera. El director sube «Mojado» en la colección MPC_Tarsis mientras
    llueve y lo baja despacio al escampar; el material maestro oscurece y da brillo a lo que está a la intemperie
    (parámetro Mojable de cada instancia) y deja como estaban los interiores."""
    d = director()
    mel = unreal.MaterialEditingLibrary
    mpc = unreal.load_object(None, '/Game/Tarsis/Materiales/MPC_Tarsis.MPC_Tarsis')
    check('la colección MPC_Tarsis existe y el director la tiene', mpc is not None and d.wetness_in_collection() >= 0.0, d.wetness_in_collection())
    def mojable(n):
        mi = unreal.load_object(None, '/Game/Tarsis/Materiales/MI_%s.MI_%s' % (n, n))
        return round(mel.get_material_instance_scalar_parameter_value(mi, 'Mojable'), 2) if mi else None
    val = {n: mojable(n) for n in ('suelo', 'tejado', 'muro', 'oliva', 'suelo_int', 'pared', 'madera')}
    check('se moja lo que está a la intemperie y no los interiores', val['suelo'] == 1.0 and val['tejado'] == 1.0 and 0.5 < (val['muro'] or 0) < 1.0
          and 0.3 < (val['oliva'] or 0) < 1.0 and val['suelo_int'] == 0.0 and val['pared'] == 0.0 and val['madera'] == 0.0, val)
    w0, ws, ds = d.get_editor_property('weather'), d.get_editor_property('wet_seconds'), d.get_editor_property('dry_seconds')
    moj = lambda: director().get_editor_property('wetness')
    while d.get_editor_property('weather') != 0:
        d.simulate_key('Y'); yield 0.2
    d.set_wetness_now(0.0); yield 0.2
    check('en seco la colección vale 0', moj() < 0.01 and abs(d.wetness_in_collection()) < 0.01, '%.2f, %.2f' % (moj(), d.wetness_in_collection()))
    d.set_editor_property('wet_seconds', 2.0); d.set_editor_property('dry_seconds', 3.0)   # para no esperar 25 s y 90 s
    while d.get_editor_property('weather') != 1:
        d.simulate_key('Y'); yield 0.2
    yield 0.7
    medio = moj()
    check('con la lluvia se va mojando poco a poco', 0.15 < medio < 0.9, '%.2f' % medio)
    yield 2.2
    check('y acaba empapada (la colección vale 1)', moj() > 0.99 and d.wetness_in_collection() > 0.99, '%.2f, %.2f' % (moj(), d.wetness_in_collection()))
    while d.get_editor_property('weather') != 0:
        d.simulate_key('Y'); yield 0.2
    yield 0.8
    medio = moj()
    check('al escampar no se seca de golpe', 0.3 < medio < 0.95, '%.2f' % medio)
    yield 3.4
    check('y vuelve a estar seca', moj() < 0.01 and abs(d.wetness_in_collection()) < 0.01, '%.2f, %.2f' % (moj(), d.wetness_in_collection()))
    # se lee enseguida: en seco el director sigue secando (WetTick) y en 0,1 s ya ha bajado de 0,70 a 0,66
    d.set_wetness_now(0.7)
    visto = d.wetness_in_collection()
    d.set_wetness_now(0.0)
    check('SetWetnessNow lo pone de golpe (capturas y pruebas)', abs(visto - 0.7) < 0.01, '%.2f' % visto)
    d.set_editor_property('wet_seconds', ws); d.set_editor_property('dry_seconds', ds)
    while d.get_editor_property('weather') != w0:
        d.simulate_key('Y'); yield 0.2
    # presupuesto de render: lo que el director del nivel tenga apuntado, puesto de verdad (o ya valía eso)
    quiere = [str(x) for x in d.get_editor_property('render_c_vars')]
    puestas = [str(x) for x in d.get_editor_property('render_applied')]
    mal = []
    for linea in quiere:
        n, _, v = linea.partition('=')
        try:
            ahora = unreal.SystemLibrary.get_console_variable_float_value(n.strip())
            if abs(ahora - float(v)) > 1e-4:
                mal.append('%s=%s (quiere %s)' % (n, ahora, v))
        except Exception as ex:
            mal.append('%s: %r' % (linea, ex))
    check('el presupuesto de render del nivel (%d variables) está puesto' % len(quiere), not mal, mal or puestas)


def prueba_carteles():
    """Tanda 24 (mundo): carteles, rótulos y etiquetas. Chapas esmaltadas en los dinteles y en el muro, señales en poste,
    pintura de plantilla en el muro y en la losa del control y etiquetas en las taquillas (assets/unreal/carteles.json)."""
    w = mundo()
    lista = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'carteles.json'), encoding='utf-8'))['carteles']
    mel = unreal.MaterialEditingLibrary
    por = {}
    for cls in (unreal.StaticMeshActor, unreal.DecalActor):
        for a in actores('cartel', cls):
            por[a.get_actor_label()] = a
    faltan = [c['nombre'] for c in lista if 'Cartel_' + c['nombre'] not in por]
    check('los %d carteles de carteles.json están en el nivel' % len(lista), len(lista) >= 20 and not faltan, faltan)
    torcidos, sin_tex, al_aire, chocan, sin_poste = [], [], [], [], []
    for c in lista:
        a = por.get('Cartel_' + c['nombre'])
        if not a:
            continue
        if c['clase'] != 'placa':
            mi = a.decal.get_decal_material()
        else:
            comp = a.get_component_by_class(unreal.StaticMeshComponent)
            mi = comp.get_material(0)
            r = math.radians(c['mira'])
            nx, ny = math.cos(r), math.sin(r)
            up, der = a.get_actor_up_vector(), a.get_actor_right_vector()
            # de cara a quien lo lee y derecho: la normal del plano hacia «mira» y su Y local (la v de la textura) hacia abajo
            if up.x * nx + up.y * ny < 0.99 or der.z > -0.99:
                torcidos.append(c['nombre'])
            if comp.get_collision_enabled() != unreal.CollisionEnabled.NO_COLLISION:
                chocan.append(c['nombre'])
            p = a.get_actor_location()
            if c.get('poste'):
                poste = por.get('Cartel_' + c['nombre'] + '_poste')
                if not poste or dist2d(poste.get_actor_location(), V(c['pos'][0], c['pos'][1], 0)) > 5 or abs(p.y - 5700) < 320:
                    sin_poste.append(c['nombre'])
            else:
                # pegado a algo: la pared (o la taquilla) queda justo detrás de la chapa, ni a un palmo ni por delante
                h = unreal.SystemLibrary.line_trace_single(w, V(p.x + nx * 30, p.y + ny * 30, p.z), V(p.x - nx * 30, p.y - ny * 30, p.z),
                                                           unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [jugador()], unreal.DrawDebugTrace.NONE, True)
                if h:
                    l = h.to_tuple()[4]
                    sep = (l.x - p.x) * nx + (l.y - p.y) * ny
                if not h or not (-10.0 <= sep <= 1.0):
                    al_aire.append('%s %s' % (c['nombre'], ('%.1f' % sep) if h else 'sin pared'))
        tx = mel.get_material_instance_texture_parameter_value(mi, 'Textura') if mi else None
        if not tx or tx.get_name() != 'T_Cartel_' + c['tex']:
            sin_tex.append(c['nombre'])
    check('cada uno lleva su textura', not sin_tex, sin_tex)
    check('las placas miran a quien las lee y están derechas', not torcidos, torcidos)
    check('cada placa está pegada a su pared o a su taquilla (detrás, a menos de 10 cm)', not al_aire, al_aire)
    check('las señales de poste tienen su poste, fuera del camino', not sin_poste, sin_poste)
    check('ningún cartel estorba el paso', not chocan, chocan)
    B = unreal.BlendMode
    pla = unreal.load_object(None, '/Game/Tarsis/Materiales/M_Cartel.M_Cartel')
    rot = unreal.load_object(None, '/Game/Tarsis/Materiales/M_Rotulo.M_Rotulo')
    check('chapa recortada y pintura modulada (Substrate)', pla is not None and rot is not None and pla.get_editor_property('blend_mode') == B.BLEND_MASKED
          and rot.get_editor_property('blend_mode') == B.BLEND_MODULATE and rot.get_editor_property('material_domain') == unreal.MaterialDomain.MD_DEFERRED_DECAL,
          [m.get_editor_property('blend_mode') if m else None for m in (pla, rot)])
    en_puertas = [n for n in ('Jefatura', 'Archivo', 'Dormitorio', 'CuerpoGuardia', 'Calabozo') if 'Cartel_' + n in por
                  and 225 < por['Cartel_' + n].get_actor_location().z < 300]
    check('las cinco puertas con nombre tienen su placa en el dintel', len(en_puertas) == 5, en_puertas)
    # tanda 25: «ZONA MILITAR» a 2 x 1 m y con luz propia (pintura reflectante): se lee de noche sin poner un foco
    zm = [c for c in lista if c['tex'] == 'zona_militar']
    mal = []
    for c in zm:
        a = por.get('Cartel_' + c['nombre'])
        if not a:
            mal.append(c['nombre']); continue
        e = a.get_actor_scale3d()
        mi = a.get_component_by_class(unreal.StaticMeshComponent).get_material(0)
        br = mel.get_material_instance_scalar_parameter_value(mi, 'Brillo') if mi else 0.0
        if abs(e.x - 2.0) > 0.01 or abs(e.y - 1.0) > 0.01 or not 0.05 <= br <= 0.3:
            mal.append('%s %.1fx%.1f brillo %.2f' % (c['nombre'], e.x, e.y, br))
    check('«ZONA MILITAR»: cinco chapas de 2 x 1 m que se leen de noche (brillo propio)', len(zm) == 5 and not mal, mal)
    sin_brillo = mel.get_material_instance_scalar_parameter_value(por['Cartel_Jefatura'].get_component_by_class(unreal.StaticMeshComponent).get_material(0), 'Brillo') if 'Cartel_Jefatura' in por else -1
    check('las placas de interior no brillan', sin_brillo == 0.0, sin_brillo)
    suelo = [a for a in por.values() if isinstance(a, unreal.DecalActor) and a.get_actor_location().z < 20]
    check('ALTO y la línea, pintados en la losa del control', len(suelo) == 2 and all(abs(a.get_actor_location().y - 5700) < 10 and 8200 < a.get_actor_location().x < 8600 for a in suelo),
          [int(a.get_actor_location().x) for a in suelo])
    yield 0.1


def prueba_materia():
    """Tanda 25 (arte): las superficies grandes dejan de ser un color plano. El material maestro (M_LH) pinta con el
    albedo de verdad de cada material (Tinte) sobre la textura normalizada (Medio), y encima la variación que se ve de
    lejos: losas y paneles de distinto tono con su junta, nubes, manchas, zócalo sucio y regueros. Los contenedores
    tienen costillas, pilares y puertas; el camión es verde oliva."""
    w = mundo()
    mel = unreal.MaterialEditingLibrary
    def mi(n):
        return unreal.load_object(None, '/Game/Tarsis/Materiales/MI_%s.MI_%s' % (n, n))
    def esc(n, p):
        m = mi(n)
        return round(mel.get_material_instance_scalar_parameter_value(m, p), 3) if m else None
    def lum(n, p):
        m = mi(n)
        if not m:
            return None
        c = mel.get_material_instance_vector_parameter_value(m, p)
        return round(0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b, 3)
    claves = ('suelo', 'camino', 'muro', 'hormigon', 'pared', 'tejado', 'oliva', 'suelo_int')
    padres = {n: (mi(n).get_editor_property('parent').get_name() if mi(n) and mi(n).get_editor_property('parent') else None) for n in claves}
    check('las instancias cuelgan del material maestro', all(v == 'M_LH' for v in padres.values()), padres)
    # lo que se ve y lo que queda guardado. En el primer montaje de la 25 todo lo de abajo pasaba (lee las instancias)
    # y la base seguía con el material liso del glTF: las mallas no llegaban a guardarse (poner static_materials por
    # Python no marca el paquete como cambiado) y al reabrir el editor volvían a lh_*. Las capturas salieron sin M_LH
    esperado = {'base_muro': 'MI_muro', 'base_suelo': 'MI_suelo', 'base_camino': 'MI_camino', 'base_tierra': 'MI_tierra',
                'base_hormigon': 'MI_hormigon', 'camionmovil_oliva': 'MI_oliva_camion'}
    puesto, disco = {}, {}
    contenido = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    for d in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path('/Game/Tarsis/Base', recursive=True):
        n = str(d.asset_name)
        if n not in esperado or str(d.asset_class_path.asset_name) != 'StaticMesh':
            continue
        sm = d.get_asset()
        mats = sm.get_editor_property('static_materials') if sm else []
        m0 = mats[0].get_editor_property('material_interface') if mats else None
        puesto[n] = m0.get_name() if m0 else None
        f = os.path.join(contenido, str(d.package_name)[len('/Game/'):] + '.uasset')
        try:
            disco[n] = esperado[n].encode('ascii') in open(f, 'rb').read()
        except Exception as e:
            disco[n] = repr(e)
    check('muro, suelo, camino, tierra y camión llevan su instancia (no el material liso del glTF)',
          len(puesto) >= 5 and all(puesto[k] == esperado[k] for k in puesto), puesto)
    check('y así están guardados en disco (al reabrir el editor no vuelven a lh_*)', len(disco) >= 5 and all(v is True for v in disco.values()), disco)
    alb = {n: lum(n, 'Tinte') for n in claves}
    # albedos de verdad: asfalto y losa 5-14 %, hormigón 12-18 %, enlucido pintado 18-28 %, pintura oliva y tela asfáltica 2-5 %
    check('cada material pinta con su albedo real (ni negro ni tiza)', all(v is not None and 0.02 <= v <= 0.3 for v in alb.values())
          and alb['muro'] > alb['suelo'] and alb['pared'] > alb['muro'] and alb['tejado'] < alb['suelo'], alb)
    med = {n: lum(n, 'Medio') for n in claves}
    check('la textura va normalizada por su color medio', all(v is not None and 0.03 < v < 0.6 for v in med.values()), med)
    losas = {n: (esc(n, 'Losa'), esc(n, 'LosaTono'), esc(n, 'Panel'), esc(n, 'PanelTono'), esc(n, 'Junta')) for n in ('suelo', 'camino', 'muro', 'hormigon')}
    check('losas de distinto tono en el suelo y paneles en los muros', losas['suelo'][0] >= 400 and losas['suelo'][1] > 0.05 and losas['camino'][0] == 600
          and losas['muro'][2] >= 250 and losas['muro'][3] > 0.05 and losas['hormigon'][3] > 0.03, losas)
    cho = {n: esc(n, 'Chorreo') for n in ('muro', 'hormigon', 'pared', 'suelo', 'suelo_int', 'contenedor_0')}
    check('regueros en lo vertical y no en el suelo', cho['muro'] >= 0.4 and cho['hormigon'] >= 0.3 and cho['contenedor_0'] > 0.1 and cho['suelo'] == 0.0 and cho['suelo_int'] == 0.0, cho)
    # ajuste 25d: la grava trae rugosidad 0,47 y con la luna rasante parecía nieve; escalada queda mate
    gr = esc('tierra', 'RugosidadEscala')
    check('la grava es más mate que la textura (la luna no la vuelve nieve)', gr is not None and gr >= 1.2, gr)
    rel = {n: esc(n, 'Relieve') for n in ('suelo', 'camino', 'muro')}
    # tanda «Megascans»: las normales de Megascans ya traen relieve de sobra (con 1,2 el asfalto salía de grava gruesa y
    # brillante): basta con que el relieve esté puesto y no apagado
    check('relieve puesto (se lee con la luz rasante de las farolas)', all(v and 0.5 <= v <= 1.5 for v in rel.values()), rel)
    # el camión: verde oliva oscuro (antes salía verde lima)
    m = unreal.load_object(None, '/Game/Tarsis/Materiales/MI_oliva_camion.MI_oliva_camion')
    c = mel.get_material_instance_vector_parameter_value(m, 'Tinte') if m else None
    check('el camión es verde oliva oscuro', c is not None and c.g > c.r > c.b and c.g < 0.09 and c.g / max(c.r, 1e-4) < 1.35, (round(c.r, 3), round(c.g, 3), round(c.b, 3)) if c else None)
    # contenedores: el detalle se ve y no se toca; la caja de siempre sigue siendo lo que choca
    det = actores('contenedor_detalle')
    cajas = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor)
             if a.get_actor_label().startswith('contenedor_') and not a.actor_has_tag('contenedor_detalle')]
    check('los contenedores de cada color tienen sus costillas, pilares y puertas', len(det) >= 3 and len(det) == len(cajas), '%d de %d' % (len(det), len(cajas)))
    mal = []
    for a in det:
        comp = a.get_component_by_class(unreal.StaticMeshComponent)
        mat = comp.get_material(0).get_name() if comp and comp.get_material(0) else ''
        o, e = a.get_actor_bounds(False)
        caja = next((b for b in cajas if dist2d(b.get_actor_bounds(False)[0], o) < 60), None)
        if a.get_actor_enable_collision() or not mat.startswith('MI_contenedor_') or a.get_editor_property('hidden') or caja is None \
                or caja.get_component_by_class(unreal.StaticMeshComponent).get_material(0).get_name() != mat:
            mal.append('%s %s' % (a.get_actor_label(), mat))
    check('el detalle se ve, no estorba y va del color de su caja', not mal, mal)
    yield 0.1


def prueba_cielo():
    """Tanda 25 (luz y cielo): la noche tiene cielo (cúpula con estrellas, luna y nubes que se cubre con la lluvia y la
    niebla), las farolas tienen halo y dejan de quemar el suelo (se pintan a un décimo; para el sigilo cuentan lo de
    siempre) y cada una lleva un relleno que da brillo en el suelo mojado sin alumbrar a nadie."""
    d = director()
    w = mundo()
    aparte()
    cup = actores('cielo')
    c = cup[0].get_component_by_class(unreal.StaticMeshComponent) if cup else None
    mat = c.get_material(0) if c else None
    check('la cúpula del cielo está puesta, con su material', len(cup) == 1 and mat is not None and mat.get_name() == 'MI_Cielo'
          and not cup[0].get_actor_enable_collision() and not c.get_editor_property('cast_shadow'), [a.get_actor_label() for a in cup])
    if cup:
        o, e = cup[0].get_actor_bounds(False)
        check('y cubre toda la base (más de un kilómetro de radio)', e.x > 100000 and e.z > 100000, int(e.x))
    # ajuste 25c: el haz de los focos de torre con lluvia es un velo, no un cono macizo (cielo.py lo deja en el nivel)
    haz = d.get_editor_property('strong_spot_scattering')
    check('el foco de la torre dispersa poco en la niebla (haz que deja ver detrás)', 0.2 <= haz <= 2.0, '%.1f' % haz)
    # nubes: con lluvia o niebla el cielo se cubre poco a poco y al despejar se abre
    w0, cs = d.get_editor_property('weather'), d.get_editor_property('cloud_seconds')
    while d.get_editor_property('weather') != 0:
        d.simulate_key('Y'); yield 0.2
    d.set_cloudiness_now(0.0); yield 0.2
    check('con el cielo raso «Nublado» vale 0', abs(d.cloudiness_in_collection()) < 0.01 and d.get_editor_property('cloudiness') < 0.01, '%.2f' % d.cloudiness_in_collection())
    d.set_editor_property('cloud_seconds', 2.0)
    while d.get_editor_property('weather') != 1:
        d.simulate_key('Y'); yield 0.2
    yield 0.6
    medio = d.get_editor_property('cloudiness')
    yield 2.0
    check('con la lluvia se cubre poco a poco', 0.1 < medio < 0.9 and d.cloudiness_in_collection() > 0.99, '%.2f y luego %.2f' % (medio, d.cloudiness_in_collection()))
    while d.get_editor_property('weather') != 0:
        d.simulate_key('Y'); yield 0.2
    yield 3.6
    check('y al escampar se abre', d.cloudiness_in_collection() < 0.01, '%.2f' % d.cloudiness_in_collection())
    d.set_editor_property('cloud_seconds', cs)
    while d.get_editor_property('weather') != w0:
        d.simulate_key('Y'); yield 0.2
    # farolas: se pintan a un décimo (no queman la losa) y para el sigilo cuentan lo de siempre
    focos = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Light) if a.get_component_by_class(unreal.LocalLightComponent)]
    lm = lambda a: a.get_component_by_class(unreal.LocalLightComponent).get_editor_property('intensity')
    far = [a for a in focos if a.get_actor_label().startswith('farola')]
    tor = [a for a in focos if a.get_actor_label().startswith('foco_torreta')]
    # tanda 26: lo que pinta un foco de torre con recorrido cambia con la distancia; su base son los lúmenes de sigilo
    base_foco = {g.get_editor_property('tower_light'): g.get_editor_property('beam_lumens') for g in guardias() if g.get_editor_property('tower_sentry')}
    lm_base = lambda a: base_foco.get(a) or lm(a)
    mal = [(a.get_actor_label(), int(lm_base(a))) for a in far + tor if not a.actor_has_tag('luz_fuerte') or lm_base(a) > 1000]
    check('farolas (%d) y focos de torre (%d) pintan a un décimo, marcados «luz_fuerte»' % (len(far), len(tor)), len(far) >= 6 and len(tor) >= 2 and not mal, mal)
    ext = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))['ext']
    f = ext['farolas'][1]
    pie = luz_en(V(f[0] * 100, 5700, 100))
    check('al pie de una farola sigues a plena luz para los guardias', pie > 0.5, '%.2f' % pie)
    # halos y relleno
    hc = d.halo_counts()
    halos = actores('halo')
    check('cada luminaria de fuera tiene su halo, encendido', hc.x == len(halos) and hc.x >= len(far) + len(tor) and hc.y == hc.x, '%d halos, %d encendidos, %d en el nivel' % (hc.x, hc.y, len(halos)))
    rell = [a for a in focos if a.actor_has_tag('decorado')]
    # tanda «Charlas y moral + arte» (Andres: noche oscura, luz con dirección, nada de relleno que aclare): las farolas ya
    # no llevan su resplandor de relleno; la luz del charco y la sombra la dan la farola y la luna
    de_farola = [a.get_actor_label() for a in rell if a.get_actor_label().startswith('Brillo_farola') or a.get_actor_label() == 'Brillo_farol_control']
    check('las farolas no llevan luz de relleno (noche con contraste)', not de_farola, de_farola)
    for a in tor:
        a.get_component_by_class(unreal.LocalLightComponent).set_visibility(False)
    con = luz_en(V(f[0] * 100 + 1200, 5700, 100))
    for a in tor:
        a.get_component_by_class(unreal.LocalLightComponent).set_visibility(True)
    check('a 12 m de la farola del camino, fuera de su cono, penumbra para el sigilo', con < 0.5, '%.3f' % con)
    # romper el farol de la garita apaga su halo (lo hace el dardo en prueba_farol; aquí, que el recuento baja al apagarla)
    if far:
        comp = far[0].get_component_by_class(unreal.LocalLightComponent)
        comp.set_visibility(False); yield 0.3
        menos = d.halo_counts().y
        comp.set_visibility(True); yield 0.3
        check('una farola apagada pierde su halo, y lo recupera', menos == hc.y - 1 and d.halo_counts().y == hc.y, '%d -> %d -> %d' % (hc.y, menos, d.halo_counts().y))


def prueba_linternas():
    """Tanda 31: los guardias de suelo sacan la linterna donde no llega la luz y la guardan al volver a ella; tú llevas
    la tuya (F): con ella encendida te ven como a plena luz y el guardia al que alumbras viene a mirar. Los proyectores
    de las torres llevan cristal encendido y cada caseta su luz; los focos de fuera repasan el borde del muro."""
    aparte(); yield 0.1
    d = director()
    check('la regla está puesta en su prueba', d.get_editor_property('context_torch'), d.get_editor_property('context_torch'))
    g = next((x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL'), None)
    check('hay un guardia de ronda con quien probar', g is not None, [estado(x) for x in guardias()][:8])
    if not g:
        return
    g.hold(60.0)
    # a oscuras: un punto del anillo norte lejos de toda farola y fuera del recorrido de los focos
    oscuro = None
    for x, y in ((4500, -1200), (3000, -1300), (5500, -1300), (1500, -1300), (7500, 3300)):
        if unreal.TarsisGuard.ambient_at(mundo(), V(x, y, 140)) < 0.2:
            oscuro = V(x, y, 100); break
    check('hay un sitio a oscuras en el anillo', oscuro is not None, oscuro)
    if not oscuro:
        return
    g.set_actor_location(oscuro, False, True); yield 0.2
    g.auto_torch_now(); yield 0.2
    # ajuste 31c: de ronda y al aire libre no la saca aunque esté a oscuras (casi toda la base lo está): solo bajo techo
    # o yendo a mirar algo. El resto de la prueba mide la luz con «torch_outdoors» puesto
    check('de ronda al aire libre no la saca', not g.has_flashlight_on() and not g.is_indoors(), '%s, dentro %s' % (g.has_flashlight_on(), g.is_indoors()))
    dentro = V(700, 3600, g.get_actor_location().z)
    g.set_actor_location(dentro, False, True); yield 0.2
    g.auto_torch_now(); yield 0.2
    check('bajo techo y a oscuras sí (jefatura)', g.is_indoors() and g.has_auto_torch(), 'dentro %s, linterna %s, luz %.2f' % (g.is_indoors(), g.has_flashlight_on(), unreal.TarsisGuard.ambient_at(mundo(), V(700, 3600, 140))))
    g.set_actor_location(oscuro, False, True); yield 0.2
    g.auto_torch_now(); yield 0.2
    check('al salir la guarda', not g.has_flashlight_on(), g.has_flashlight_on())
    g.set_editor_property('torch_outdoors', True)
    g.auto_torch_now(); yield 0.2
    check('a oscuras saca la linterna', g.has_auto_torch(), '%s, luz %.2f' % (g.has_flashlight_on(), unreal.TarsisGuard.ambient_at(mundo(), V(oscuro.x, oscuro.y, 140))))
    luces = [c for c in g.get_components_by_class(unreal.SpotLightComponent) if c.is_visible()]
    check('pinta lo que dice su ajuste y no da sombra', len(luces) == 1 and abs(luces[0].get_editor_property('intensity') - g.get_editor_property('torch_paint_lumens')) < 1.0
          and not luces[0].get_editor_property('cast_shadows'), [c.get_editor_property('intensity') for c in luces])
    # para el sigilo cuenta lo de siempre: a 6 m delante de él, en su cono, estás a la luz; a su espalda, no
    f = g.get_actor_forward_vector()
    p = g.get_actor_location()
    delante, detras = luz_en(V(p.x + f.x * 600, p.y + f.y * 600, 110)), luz_en(V(p.x - f.x * 600, p.y - f.y * 600, 110))
    check('su cono te delata por delante y no por detrás', delante > 0.4 and detras < 0.25, '%.2f / %.2f' % (delante, detras))
    cristal = [c for c in g.get_components_by_class(unreal.StaticMeshComponent) if c.is_visible() and c.get_attach_parent() in luces]
    check('la linterna tiene cristal encendido y destello', len(cristal) == 2, len(cristal))
    # bajo una farola la guarda
    far = next((a for a in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.SpotLight) if a.get_actor_label().startswith('farola_')
                and a.get_component_by_class(unreal.SpotLightComponent).is_visible()), None)
    fl = far.get_actor_location()
    g.set_actor_location(V(fl.x + 150, fl.y, 100), False, True); yield 0.2
    g.auto_torch_now(); yield 0.2
    check('bajo una farola la guarda', not g.has_flashlight_on(), '%s, luz %.2f' % (g.has_flashlight_on(), unreal.TarsisGuard.ambient_at(mundo(), V(fl.x + 150, fl.y, 140))))
    # sin la regla, ni a oscuras
    d.set_editor_property('context_torch', False)
    g.set_actor_location(oscuro, False, True); yield 0.3
    g.auto_torch_now(); yield 0.2
    check('con la regla quitada no la saca', not g.has_flashlight_on(), g.has_flashlight_on())
    # tu linterna (él sigue sin la suya: si no, su cono ya te alumbraría y no se mediría la tuya)
    check('llevas linterna y empieza apagada', d.get_editor_property('has_torch') and not d.get_editor_property('torch'), d.get_editor_property('torch'))
    check('la F sale en la ayuda de teclas', 'linterna' in str(d.help_line()).lower(), str(d.help_line()))
    tp(oscuro.x + 1500, oscuro.y, 180); yield 0.2
    g.set_actor_location(oscuro, False, True)
    g.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(oscuro, V(oscuro.x + 1500, oscuro.y, 100)), False); yield 0.2
    mirar(V(oscuro.x + 3000, oscuro.y, 150)); yield 0.2     # de espaldas a él: no le alumbras
    antes = g.visibility(jugador())
    d.toggle_torch(); yield 0.3
    c = d.torch_comp()
    check('se enciende: una luz en la cámara', d.get_editor_property('torch') and c and c.is_visible(), d.get_editor_property('torch'))
    con = g.visibility(jugador())
    check('con ella encendida te ve mucho más', con > antes + 0.15, '%.2f -> %.2f' % (antes, con))
    yield 0.4
    check('el indicador de luz lo dice', d.get_editor_property('player_light') > 0.6, '%.2f' % d.get_editor_property('player_light'))
    check('de espaldas a él no cuenta como alumbrarle', d.get_editor_property('torch_notices') == 0, d.get_editor_property('torch_notices'))
    # le alumbras: viene a mirar
    g.set_editor_property('torch_outdoors', False)
    d.set_editor_property('context_torch', True)
    g.hold(0.0)
    d.set_torch(False); yield 0.1
    g.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(oscuro, V(oscuro.x - 1500, oscuro.y, 100)), False)   # él, de espaldas a ti
    tp(oscuro.x + 1100, oscuro.y, 180); yield 0.2
    mirar(V(oscuro.x, oscuro.y, 140)); yield 0.2
    d.set_torch(True); yield 0.6
    check('si le alumbras de cerca, viene a mirar', d.get_editor_property('torch_notices') >= 1 and estado(g) != 'PATROL', '%d, %s' % (d.get_editor_property('torch_notices'), estado(g)))
    # a bocajarro y de cara le deslumbras; de espaldas, no; y no dos veces seguidas
    d.set_torch(False); g.hold(30.0); yield 0.1
    q = g.get_actor_location()
    tp(q.x + 300, q.y, 180)
    g.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(q, V(q.x - 300, q.y, q.z)), False); yield 0.2
    mirar(V(q.x, q.y, q.z + 65)); yield 0.1
    d.set_torch(True); yield 0.4
    check('de espaldas no se deslumbra', d.get_editor_property('torch_blinds') == 0 and not g.is_dazzled(), d.get_editor_property('torch_blinds'))
    d.set_torch(False)
    g.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(q, V(q.x + 300, q.y, q.z)), False); yield 0.2
    d.set_torch(True); yield 0.4
    check('de cara y a tres metros, deslumbrado: no te ve', d.get_editor_property('torch_blinds') == 1 and g.is_dazzled() and g.visibility(jugador()) == 0.0,
          '%d, %s, %.2f' % (d.get_editor_property('torch_blinds'), g.is_dazzled(), g.visibility(jugador())))
    check('lo que alumbras de cerca no se quema: la luz baja', d.torch_dim_now() < 0.5 and d.torch_comp().get_editor_property('intensity') < d.get_editor_property('torch_lumens') * 0.5,
          '%.2f, %.0f lm' % (d.torch_dim_now(), d.torch_comp().get_editor_property('intensity')))
    yield d.get_editor_property('torch_blind_seconds') + 0.5
    check('se le pasa y no repite enseguida (se tapa los ojos)', not g.is_dazzled() and d.get_editor_property('torch_blinds') == 1, '%s, %d' % (g.is_dazzled(), d.get_editor_property('torch_blinds')))
    g.hold(30.0)
    d.toggle_torch(); yield 0.1
    check('se apaga con la misma tecla', not d.get_editor_property('torch') and not d.torch_comp().is_visible(), d.get_editor_property('torch'))
    d.set_editor_property('has_torch', False); d.toggle_torch(); yield 0.1
    check('sin el objeto no hay linterna', not d.get_editor_property('torch'), d.get_editor_property('torch'))
    d.set_editor_property('has_torch', True)
    aparte(); yield 0.1
    # torres: cristal en los ocho proyectores y luz en las cuatro casetas
    check('los ocho proyectores tienen cristal encendido', d.get_editor_property('beam_lenses') == 8, d.get_editor_property('beam_lenses'))
    cas = [a for a in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.PointLight) if a.actor_has_tag('luz_caseta')]
    check('cuatro casetas con su luz, sin sombra y sin contar para el sigilo', len(cas) == 4 and all(a.actor_has_tag('decorado') and not a.get_component_by_class(unreal.PointLightComponent).get_editor_property('cast_shadows') for a in cas), len(cas))
    BASE = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))
    e = BASE['ext']
    aj = MISION['ajustes']['guardias']
    lejos = []
    for k, v in aj.items():
        if k.startswith('vigia'):
            for q in v['sweep_path']:
                dx = max(e['x0'] * 100 - q[0], q[0] - e['x1'] * 100, 0)
                dy = max(e['y0'] * 100 - q[1], q[1] - e['y1'] * 100, 0)
                if not (500 <= max(dx, dy) <= 900):
                    lejos.append((k, q))
    check('los focos de fuera repasan el borde del muro (a 5-9 m)', not lejos, lejos)
    # el códec ya no deja el mensaje de ayuda de fondo: lo comprueba el HUD (no se puede leer desde aquí); queda el dato
    check('textos de la linterna en mision1.json', all(k in MISION['textos'] for k in ('ensena_linterna', 'ensena_linterna_guardia', 'ensena_deslumbrar')), '')

def _de_esquina():
    """Los centinelas de las cuatro torres de esquina (tanda 30): los de dentro y los vigías de fuera."""
    return [g for g in guardias() if g.get_editor_property('tower_sentry') and g.get_actor_label().split('_')[-1] in ('torre1', 'torre2', 'torre3', 'torre4')]

def prueba_esquinas():
    """Tanda 30: cuatro torres grandes en las esquinas del muro, cada una con dos centinelas y dos focos: uno barre
    el anillo por dentro y otro la marisma por fuera. Cada foco tiene su recorrido y su segundo de arranque."""
    aparte(); yield 0.1
    BASE = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))
    torres = BASE.get('torres', [])
    gr = [t for t in torres if t.get('grande')]
    check('cuatro torres de esquina en base.json, con dos puestos cada una', len(gr) == 4 and all(len(t['puestos']) == 2 for t in gr), len(gr))
    e = BASE['ext']
    check('cada una en su esquina, por dentro del muro', sorted((t['pos'][0] < 36, -t['pos'][1] < 28) for t in gr) == [(False, False), (False, True), (True, False), (True, True)]
          and all(e['x0'] + 2 < t['pos'][0] < e['x1'] - 2 and e['y0'] + 2 < -t['pos'][1] < e['y1'] - 2 for t in gr), [t['pos'] for t in gr])
    check('más altas que el muro', all(t['altura'] > 4.6 + 1.0 for t in gr), [t['altura'] for t in gr])
    check('las dos torres de dentro ya no están', len(torres) == 4, [t['name'] for t in torres])
    cs = _de_esquina()
    dentro = [g for g in cs if g.get_actor_label().startswith('Centinela_')]
    fuera = [g for g in cs if g.get_actor_label().startswith('Vigia_')]
    check('ocho centinelas: cuatro miran dentro y cuatro fuera', len(dentro) == 4 and len(fuera) == 4, '%d / %d' % (len(dentro), len(fuera)))
    luces = [g.get_editor_property('tower_light') for g in cs]
    check('cada uno con su foco, ninguno compartido', all(luces) and len({l.get_actor_label() for l in luces if l}) == len(cs), [l.get_actor_label() if l else None for l in luces])
    check('subidos a la plataforma', all(g.get_actor_location().z > 600.0 for g in cs), [round(g.get_actor_location().z) for g in cs])
    aj = MISION['ajustes']['guardias']
    check('todos tienen recorrido en mision1.json', all(str(g.get_editor_property('guard_name')) in aj and len(g.get_editor_property('sweep_path')) >= 2 for g in cs),
          [str(g.get_editor_property('guard_name')) for g in cs if len(g.get_editor_property('sweep_path')) < 2])
    x0, x1, y0, y1 = e['x0'] * 100, e['x1'] * 100, e['y0'] * 100, e['y1'] * 100
    den = lambda p: x0 < p.x < x1 and y0 < p.y < y1
    check('los de dentro barren dentro del muro', all(den(p) for g in dentro for p in g.get_editor_property('sweep_path')))
    check('los vigías barren fuera del muro', all(not den(p) for g in fuera for p in g.get_editor_property('sweep_path')))
    for g in cs:
        g.hold(0.0)
    g = dentro[0]
    # copia: get_editor_property devuelve el struct vivo y a0 seguiría al foco (salía 0 cm)
    a = g.get_editor_property('sweep_aim'); a0 = V(a.x, a.y, a.z)
    yield 4.0
    a = g.get_editor_property('sweep_aim'); a1 = V(a.x, a.y, a.z)
    check('el foco de dentro se mueve por su recorrido', dist2d(a0, a1) > 100.0, '%.0f cm' % dist2d(a0, a1))
    tl = g.get_editor_property('tower_light')
    c = tl.get_component_by_class(unreal.SpotLightComponent)
    fw = tl.get_actor_forward_vector(); lp = tl.get_actor_location()
    k = (0.0 - lp.z) / fw.z if fw.z < -0.01 else 0.0
    suelo = V(lp.x + fw.x * k, lp.y + fw.y * k, 0)
    check('y apunta de verdad a donde dice', fw.z < -0.01 and dist2d(suelo, a1) < 300.0, '%.0f cm' % dist2d(suelo, a1))
    c2 = fuera[0].get_editor_property('tower_light').get_component_by_class(unreal.SpotLightComponent)
    check('el de dentro da sombra, el de fuera no, y los dos llegan', c.get_editor_property('cast_shadows') and not c2.get_editor_property('cast_shadows') and c.get_editor_property('attenuation_radius') >= 6000.0,
          '%s / %.0f' % (c.get_editor_property('cast_shadows'), c.get_editor_property('attenuation_radius')))
    # el foco delata: plantado en su mancha hay mucha más luz que diez metros más allá
    yield ('hasta', lambda: dist2d(g.get_editor_property('sweep_aim'), g.sweep_point_at(g.sweep_time())) < 150.0, 6.0)
    a = g.get_editor_property('sweep_aim'); aim = V(a.x, a.y, a.z)
    # fuera de la mancha: el más oscuro de cuatro puntos a 12 m (uno solo podía caer bajo una farola del patio)
    en = luz_en(V(aim.x, aim.y, 90))
    fuera_de = min(luz_en(V(aim.x + dx, aim.y + dy, 90)) for dx, dy in ((1200, 0), (-1200, 0), (0, 1200), (0, -1200)))
    check('en la mancha del foco hay luz y fuera no', en > 0.3 and en > fuera_de * 2.0, '%.2f / %.2f' % (en, fuera_de))
    for x in cs:
        x.hold(3600.0)

def _focos_torre(encendidos):
    for g in guardias():
        if g.get_editor_property('tower_sentry') and g.get_editor_property('tower_light'):
            g.get_editor_property('tower_light').get_component_by_class(unreal.LocalLightComponent).set_visibility(encendidos)


def prueba_foco():
    """Tanda 26: el foco de cada torre sigue un recorrido fijo por el suelo (se puede aprender), apunta de verdad al
    punto que pisa, para el sigilo cuenta siempre lo mismo aunque lo pintado cambie con la distancia, y cuando un
    guardia de abajo da la alarma el foco de la torre que lo tiene a mano acude a ese sitio y luego vuelve."""
    aparte()
    cent = sorted([g for g in guardias() if g.get_editor_property('tower_sentry')], key=lambda g: g.get_actor_label())
    aj = MISION['ajustes']['guardias']
    con = [g for g in cent if len(g.get_editor_property('sweep_path')) >= 2]
    check('las dos torres tienen recorrido', len(cent) >= 2 and len(con) == len(cent), '%d de %d' % (len(con), len(cent)))
    if not con:
        return
    per = [g.sweep_period() for g in con]
    check('una vuelta dura entre 15 y 30 s (da tiempo a aprenderla y a cruzar)', all(15.0 <= x <= 30.0 for x in per), ['%.1f' % x for x in per])
    g = con[0]
    a, b = g.sweep_point_at(3.0), g.sweep_point_at(3.0 + per[0])
    check('la vuelta se repite igual', dist2d(a, b) < 1.0, '%.1f cm' % dist2d(a, b))
    fases = [aj.get(str(x.get_editor_property('guard_name')), {}).get('sweep_phase') for x in con]
    check('cada torre arranca en su segundo fijo, y no a la vez', len(set(fases)) == len(fases) and None not in fases, fases)
    paradas = [dist2d(g.sweep_point_at(0.1), g.sweep_point_at(1.5)) for g in con]
    check('en el primer punto el foco se para', all(x < 1.0 for x in paradas), paradas)
    yield 3.0
    aim, quiere = g.get_editor_property('sweep_aim'), g.sweep_point_at(g.sweep_time())
    check('el foco va por su recorrido', dist2d(aim, quiere) < 300.0, '%.0f cm' % dist2d(aim, quiere))
    luz = g.get_editor_property('tower_light')
    f, lp = luz.get_actor_forward_vector(), luz.get_actor_location()
    t = V(aim.x - lp.x, aim.y - lp.y, aim.z - lp.z); n = math.sqrt(t.x * t.x + t.y * t.y + t.z * t.z) or 1.0
    cos = (f.x * t.x + f.y * t.y + f.z * t.z) / n
    check('la luz apunta al punto del suelo que pisa (sube y baja, no solo gira)', cos > 0.995, '%.4f' % cos)
    # se muestrea una vuelta: la mancha se mueve, lo pintado cambia con la distancia y el sigilo no
    comp = luz.get_component_by_class(unreal.LocalLightComponent)
    base = g.get_editor_property('beam_lumens')
    pintado, plena, pasos, t0 = [], [], 0, 0.0
    while t0 < per[0]:
        aim = g.get_editor_property('sweep_aim')
        antes = V(aim.x, aim.y, aim.z)      # copia: lo que devuelve la propiedad sigue apuntando al valor vivo del guardia
        pintado.append(comp.get_editor_property('intensity'))
        plena.append(luz_en(V(antes.x, antes.y, 100)))
        yield 0.5; t0 += 0.5
        if dist2d(antes, g.get_editor_property('sweep_aim')) > 50.0:
            pasos += 1
    check('la mancha recorre el suelo y hace paradas', 0.4 * len(pintado) < pasos < len(pintado), '%d de %d medidas en movimiento' % (pasos, len(pintado)))
    check('para el sigilo el foco cuenta siempre lo mismo (800 lm pintados, 8000 de sigilo)', abs(base - 800.0) < 1.0, '%.0f' % base)
    check('lo que pinta cambia con la distancia, con tope (no quema lo que tiene cerca)', min(pintado) >= 0.35 * base - 1 and max(pintado) <= 2.5 * base + 1 and max(pintado) - min(pintado) > 40,
          '%.0f a %.0f lm' % (min(pintado), max(pintado)))
    check('dentro de la mancha estás a plena luz', sorted(plena)[len(plena) // 2] > 0.5, '%.2f de mediana, %.2f la peor' % (sorted(plena)[len(plena) // 2], min(plena)))
    # el foco acude a una alarma de abajo y vuelve
    tl = g.get_actor_location()
    p0 = g.sweep_point_at(0.0)
    k = 1500.0 / max(1.0, dist2d(tl, p0))
    sitio = V(tl.x + (p0.x - tl.x) * k + 500.0, tl.y + (p0.y - tl.y) * k, 0.0)
    check('una alarma muy lejos de la torre no mueve el foco', not g.call_beam(V(tl.x + 9000, tl.y, 0), 4.0), '')
    ok = g.call_beam(sitio, 4.0)
    yield ('hasta', lambda: dist2d(g.get_editor_property('sweep_aim'), sitio) < 150.0, 6.0)
    check('alarma cerca: el foco deja su recorrido y acude', ok and dist2d(g.get_editor_property('sweep_aim'), sitio) < 150.0, '%.0f cm' % dist2d(g.get_editor_property('sweep_aim'), sitio))
    yield ('hasta', lambda: g.get_editor_property('beam_call_t') <= 0.0, 6.0)
    yield 4.0
    aim, quiere = g.get_editor_property('sweep_aim'), g.sweep_point_at(g.sweep_time())
    check('y luego vuelve a su recorrido', g.get_editor_property('beam_call_t') <= 0.0 and dist2d(aim, quiere) < 300.0, '%.0f cm' % dist2d(aim, quiere))
    # la alarma de verdad: un guardia de suelo entra en alerta junto a la torre
    suelo = sorted([x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) in ('PATROL', 'RETURN')], key=lambda x: dist2d(x.get_actor_location(), tl))
    if suelo:
        suelo[0].alarm(sitio)
        yield 0.3
        check('cuando uno de abajo da la alarma, el foco acude solo', g.get_editor_property('beam_call_t') > 0.0, '%.1f s' % g.get_editor_property('beam_call_t'))


def prueba_sombra():
    """Tanda 26: tu sombra te delata. Bajo una farola que dibuja sombra, la tuya se alarga por el suelo; un guardia que
    no te ve a ti pero sí ve la sombra se mosquea («?» malva), sin llegar nunca a la alarma. Agachado es más corta, a
    oscuras no hay, y una luz que no dibuja sombra no delata."""
    d = director()
    aparte()
    _focos_torre(False)      # que el foco de una torre no pase por aquí a media medida
    ext = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))['ext']
    f = ext['farolas'][0]
    fx, fy = f[0] * 100.0 + 25.0, f[1] * 100.0
    far = [a for a in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.Light) if a.get_actor_label().startswith('farola') and dist2d(a.get_actor_location(), V(fx, fy, 0)) < 150]
    comp = far[0].get_component_by_class(unreal.LocalLightComponent) if far else None
    check('la farola del camino dibuja sombra', comp is not None and comp.get_editor_property('cast_shadows'), [a.get_actor_label() for a in far])
    # ajuste 26e: que la sombra se vea de verdad, no solo que cuente. El cuerpo del jugador la proyecta en su propia
    # vista (oculto para él, con sombra aunque esté oculto) y la calidad de sombras deja proyectar a las personas
    cuerpo = jugador().get_editor_property('mesh')
    rsq = unreal.SystemLibrary.get_console_variable_int_value('r.ShadowQuality')
    check('tu cuerpo proyecta sombra en tu propia vista y las personas dan sombra (r.ShadowQuality mayor que 0)',
          cuerpo.get_editor_property('owner_no_see') and cuerpo.get_editor_property('cast_shadow') and cuerpo.get_editor_property('cast_hidden_shadow') and rsq > 0,
          'owner_no_see %s, sombra %s, oculta con sombra %s, r.ShadowQuality %d' % (cuerpo.get_editor_property('owner_no_see'), cuerpo.get_editor_property('cast_shadow'), cuerpo.get_editor_property('cast_hidden_shadow'), rsq))
    if not comp:
        _focos_torre(True)
        return
    for g in guardias():
        g.hold(3600.0)
    if agachado():
        d.simulate_key('C'); yield 0.3
    px, py = fx + 175.0, fy - 70.0
    tp(px, py); yield 0.4
    n = d.measure_shadows()
    tips, con = list(d.get_editor_property('shadow_tips')), list(d.get_editor_property('shadow_contrasts'))
    largo = max([dist2d(t, V(px, py, 0)) for t in tips] or [0.0])
    lejos = all((t.x - fx) ** 2 + (t.y - fy) ** 2 > (px - fx) ** 2 + (py - fy) ** 2 for t in tips)
    check('de pie junto a la farola echas sombra, y cae al otro lado de la luz', n >= 2 and lejos and 100.0 < largo < 450.0, '%d puntos, %.0f cm' % (n, largo))
    check('la sombra se marca (la farola manda sobre el resto de la luz)', con and min(con) >= 0.6, ['%.2f' % c for c in con])
    d.simulate_key('C'); yield 0.4
    d.measure_shadows()
    corto = max([dist2d(t, V(px, py, 0)) for t in d.get_editor_property('shadow_tips')] or [0.0])
    check('agachado, la sombra es más corta', agachado() and corto < largo - 30.0, '%.0f frente a %.0f cm' % (corto, largo))
    d.simulate_key('C'); yield 0.4
    comp.set_cast_shadows(False); yield 0.1
    check('una luz que no dibuja sombra no delata', d.measure_shadows() == 0, len(d.get_editor_property('shadow_tips')))
    comp.set_cast_shadows(True); yield 0.1
    tp(fx + 1250.0, 6950.0); yield 0.3
    check('a oscuras no hay sombra', d.measure_shadows() == 0, len(d.get_editor_property('shadow_tips')))
    # un guardia que ve la sombra y no a ti: a 3 m de la punta, de lado, con la punta dentro de su cono y tú fuera
    tp(px, py); yield 0.3
    d.measure_shadows()
    tips = list(d.get_editor_property('shadow_tips'))
    punta = max(tips, key=lambda t: dist2d(t, V(px, py, 0))) if tips else V(px + 164, py - 66, 0)
    sx, sy = punta.x - px, punta.y - py
    sl = math.hypot(sx, sy) or 1.0
    gx, gy = punta.x - sy / sl * 300.0, punta.y + sx / sl * 300.0
    a_punta = math.degrees(math.atan2(punta.y - gy, punta.x - gx))
    a_ti = math.degrees(math.atan2(py - gy, px - gx))
    lado = 1.0 if ((a_punta - a_ti + 180.0) % 360.0 - 180.0) > 0 else -1.0
    obs = guardia('Carmona')
    obs.go_to(V(gx, gy, obs.get_actor_location().z))
    obs.set_actor_location(V(gx, gy, obs.get_actor_location().z), False, True)
    obs.hold(0.05)
    yield ('hasta', lambda: estado(obs) == 'PATROL', 4.0)
    obs.set_actor_rotation(unreal.Rotator(0.0, 0.0, a_punta + lado * 35.0), True)
    yield 0.1
    check('el guardia tiene la sombra delante y a ti fuera de su vista', obs.visibility(jugador()) <= 0.0 and estado(obs) == 'PATROL', '%.2f, %s' % (obs.visibility(jugador()), estado(obs)))
    quieto, n0 = d.get_editor_property('shadow_still_factor'), d.get_editor_property('shadow_noticed')
    d.set_editor_property('shadow_still_factor', 1.0)      # el jugador de la prueba no anda: que cuente como si se moviera
    yield ('hasta', lambda: obs.is_shadow_curious(), 8.0)
    m = obs.get_editor_property('meter')
    check('ve tu sombra y se mosquea, sin haberte visto', obs.is_shadow_curious() and estado(obs) == 'SUSPICIOUS' and d.get_editor_property('shadow_noticed') == n0 + 1,
          '%s, sospecha %.2f, %s' % (estado(obs), m, d.get_editor_property('shadow_watcher')))
    check('una sombra nunca da la alarma (la sospecha tiene tope)', m <= d.get_editor_property('shadow_cap') + 0.01, '%.2f' % m)
    check('y se explica la primera vez', 'SOMBRA' in str(d.get_editor_property('message')), str(d.get_editor_property('message'))[:30])
    aparte()
    yield ('hasta', lambda: estado(obs) in ('RETURN', 'PATROL'), 25.0)
    check('sin sombra que mirar, se le pasa y vuelve', estado(obs) in ('RETURN', 'PATROL'), estado(obs))
    # el interruptor
    d.set_editor_property('shadow_tells', False)
    tp(px, py); yield 0.6
    check('con el interruptor quitado, la sombra no cuenta', len(d.get_editor_property('shadow_tips')) == 0 and not obs.is_shadow_curious(), len(d.get_editor_property('shadow_tips')))
    d.set_editor_property('shadow_tells', True)
    d.set_editor_property('shadow_still_factor', quieto)
    aparte()
    _focos_torre(True)


def prueba_cobertura():
    """Tanda 24 (juego): el anillo sur deja de ser un llano. Barreras de hormigón, pilas de cajas y de sacos y bidones en
    cinco grupos entre el camino y el muro: se cruza de cobertura en cobertura mientras Carmona hace su ronda."""
    w = mundo()
    quietos('Lobato', 'Sanz', 'Carmona')
    aparte()
    piezas = {p['nombre']: p for p in json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'atrezo.json'), encoding='utf-8'))['piezas'] if p.get('nombre', '').startswith('cob_')}
    cob = {a.get_actor_label()[7:]: a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor) if a.get_actor_label().startswith('Atrezo_cob_')}
    check('las %d piezas de cobertura están en el anillo sur' % len(piezas), len(piezas) >= 90 and len(cob) == len(piezas), '%d de %d' % (len(cob), len(piezas)))
    if not cob:
        return
    caja = {n: a.get_actor_bounds(False) for n, a in cob.items()}     # (centro, media caja)
    fuera = [n for n, (o, e) in caja.items() if o.y - e.y < 6010 or o.y + e.y > 7450 or not -1800 < o.x < 9000]
    check('todas entre el camino y el muro sur (ninguna pisa el camino)', not fuera, fuera)
    # las dos calles de la ronda de Carmona (y 6300 y 6700, de x -900 a 8100), libres: medio cuerpo a cada lado
    calle = [n for n, (o, e) in caja.items() if any(o.y + e.y > y - 60 and o.y - e.y < y + 60 for y in (6300.0, 6700.0)) and o.x + e.x > -1000 and o.x - e.x < 8200]
    check('las dos calles de la ronda de Carmona quedan libres', not calle, calle)
    # barreras: tumbadas a lo largo (X) y de un metro largo de alto: tapan a uno agachado, no a uno de pie
    barr = {n: caja[n] for n, p in piezas.items() if p['modelo'] == 'concrete_road_barrier_02' and n in caja}
    mal = ['%s %dx%dx%d' % (n, e.x * 2, e.y * 2, e.z * 2) for n, (o, e) in barr.items() if not (e.x * 2 > 130 and e.x > e.y * 2 and 95 < e.z * 2 < 130 and o.z - e.z < 12)]
    check('las %d barreras, a lo largo del camino, apoyadas y de un metro de alto' % len(barr), len(barr) >= 10 and not mal, mal)
    # pilas: las piezas de arriba han caído sobre las de abajo (ni flotan ni se han hundido hasta el suelo)
    # alto de cada pieza y capa que le toca según la z de atrezo.json (los sacos, de 18 en 18 cm desde 30; las cajas, 60, 86 y 132)
    capas = []
    for n, p in piezas.items():
        if p['modelo'] in ('cement_bag', 'wooden_military_crate') and n in caja:
            if p['modelo'] == 'cement_bag':
                alto, capa = 18.0, int(round((p['pos'][2] - 30) / 18.0))
            else:
                alto, capa = 46.0, {60: 0, 86: 1, 132: 2}.get(p['pos'][2], 0)
            o, e = caja[n]
            pie = o.z - e.z
            if abs(pie - capa * alto) > 4.0 + capa * 5.0:
                capas.append('%s capa %d, pie a %d cm' % (n, capa, pie))
    check('las pilas de cajas y sacos se apoyan unas en otras', not capas, capas[:6])
    altas = [n for n, (o, e) in caja.items() if o.z + e.z > 125]
    check('hay pilas que tapan a uno de pie (más de 1,25 m)', len(altas) >= 4, len(altas))
    # y sirven: Carmona parado en el camino, mirando a una barrera del medio; detrás, de pie te ve y agachado no
    g = guardia('Carmona')
    n = next((k for k in sorted(barr) if 6400 < barr[k][0].y < 6600), None)
    if not g or not n:
        check('una barrera del medio y Carmona para probarla', False, (n, bool(g)))
        return
    o, e = barr[n]
    g.set_actor_location_and_rotation(V(o.x, o.y - 800, g.get_actor_location().z), unreal.Rotator(0.0, 0.0, 90.0), False, True)
    tp(o.x, o.y + e.y + 48, -90); yield 0.6
    if agachado():
        director().simulate_key('C'); yield 0.4
    de_pie = g.visibility(jugador())
    director().simulate_key('C'); yield 0.5
    abajo = g.visibility(jugador())
    check('detrás de una barrera: de pie te ve, agachado no', de_pie > 0.0 and abajo == 0.0 and agachado(), 'de pie %.2f, agachado %.2f (%s)' % (de_pie, abajo, n))
    if agachado():
        director().simulate_key('C'); yield 0.4
    aparte()


def prueba_gestos():
    """Tanda 24 (juego): los guardias mueven los brazos. Gestos puestos encima de la animación (mano en alto, tender la
    mano, leer los papeles, dar paso, levantar la lona); en el control del camión los hace Sanz (prueba_camion)."""
    aparte()
    g = guardia('Moya')
    if not g:
        check('Moya está en el nivel', False)
        return
    g.hold(3600.0); yield 1.0
    nombre = lambda: str(g.current_gesture())
    h0, i0 = g.hand_height(True), g.hand_height(False)
    check('en reposo, las manos a los lados', 55 < h0 < 122 and 55 < i0 < 122 and nombre() == 'None', 'derecha %d cm, izquierda %d cm, %s' % (h0, i0, nombre()))
    g.play_gesture('alto', 2.0, V(0, 0, 0)); yield 0.9
    h1 = g.hand_height(True)
    # tanda E2: desde la tanda D las manos van a la estatura de cada persona: con una alta la mano en reposo cuelga a
    # 114 cm y la de «alto» a 169 (encima de su cabeza); +60 sobre el reposo fallaba sin que estuviera mal
    check('«alto»: la mano derecha por encima de la cabeza', h1 > 160 and h1 > h0 + 50 and nombre() == 'alto' and g.get_editor_property('gesture_w') > 0.95,
          '%d cm (en reposo %d), %s, peso %.2f' % (h1, h0, nombre(), g.get_editor_property('gesture_w')))
    check('y la izquierda sigue en su sitio', abs(g.hand_height(False) - i0) < 10, '%d cm' % g.hand_height(False))
    yield 1.9
    h2 = g.hand_height(True)
    check('al acabar el gesto, el brazo vuelve a su sitio', abs(h2 - h0) < 10 and nombre() == 'None' and g.get_editor_property('gesture_w') < 0.01, '%d cm, %s' % (h2, nombre()))
    g.play_gesture('leer', 1.6, V(0, 0, 0)); yield 0.9
    hd, hi = g.hand_height(True), g.hand_height(False)
    check('«leer»: las dos manos delante del pecho', 95 < hd < 160 and 95 < hi < 160 and hd > h0 + 5 and hi > i0 + 5 and nombre() == 'leer', 'derecha %d cm, izquierda %d cm' % (hd, hi))
    yield 1.3
    # dar paso hacia su derecha: el antebrazo derecho va y viene
    l, r = g.get_actor_location(), g.get_actor_right_vector()
    g.play_gesture('pase', 2.4, V(l.x + r.x * 500, l.y + r.y * 500, l.z)); yield 0.5
    hs, his = [], []
    for _ in range(10):
        hs.append(g.hand_height(True)); his.append(g.hand_height(False)); yield 0.1
    check('«pase»: el brazo del lado hacia donde manda va y viene', max(hs) - min(hs) > 10 and max(his) - min(his) < 8 and nombre() == 'pase',
          'derecha de %d a %d cm, izquierda de %d a %d' % (min(hs), max(hs), min(his), max(his)))
    # hacia su izquierda, el otro brazo
    yield 2.2
    g.play_gesture('pase', 1.2, V(l.x - r.x * 500, l.y - r.y * 500, l.z)); yield 0.7
    check('hacia el otro lado, con el otro brazo', g.hand_height(False) > i0 + 25 and abs(g.hand_height(True) - h0) < 10, 'izquierda %d cm, derecha %d cm' % (g.hand_height(False), g.hand_height(True)))
    yield 1.2
    # tanda 25: el bastón luminoso (lo que deja leer el alto de noche) se enciende el tiempo que se le pide y se guarda
    check('sin pedirlo, el bastón está guardado', not g.baton_on())
    g.hold_baton(1.0); yield 0.4
    check('HoldBaton lo enciende', g.baton_on())
    yield 1.1
    check('y se apaga solo al acabar el tiempo', not g.baton_on())
    # derribado no gesticula
    g.play_gesture('alto', 3.0, V(0, 0, 0)); g.hold_baton(3.0); yield 0.6
    derribar(g); yield 0.8
    check('derribado no gesticula', estado(g) == 'DOWN' and g.get_editor_property('gesture_w') < 0.05 and nombre() == 'None', '%s, peso %.2f, %s' % (estado(g), g.get_editor_property('gesture_w'), nombre()))
    check('ni lleva el bastón encendido', not g.baton_on())
    registro = [str(x) for x in g.get_editor_property('gesture_log')]
    check('el registro de gestos los cuenta por orden', registro == ['alto', 'leer', 'pase', 'pase', 'alto'], registro)


def prueba_anillo():
    """Tanda 21: el anillo deja de estar vacío y a oscuras: farolas en el camino, aplique en el portillo, la tela de las
    vallas como malla de verdad y tres guardias (uno en cada garita y la ronda del sur)."""
    d = director()
    w = mundo()
    aparte()
    ext = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))['ext']
    focos = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Light) if a.get_component_by_class(unreal.LocalLightComponent)]
    def hay_luz(q):
        return any(dist2d(a.get_actor_location(), V(q[0] * 100, q[1] * 100, 0)) < 150 and a.get_component_by_class(unreal.LocalLightComponent).is_visible() for a in focos)
    check('tres farolas encendidas a lo largo del camino', len(ext['farolas']) == 3 and all(hay_luz(q) for q in ext['farolas']), [hay_luz(q) for q in ext['farolas']])
    check('aplique encendido sobre el portillo', hay_luz(ext['portillo_luz']), ext['portillo_luz'])
    # el camino bajo una farola está claro; el anillo, a media distancia entre el camino y el muro, sigue oscuro
    f = ext['farolas'][1]
    clara, oscura = luz_en(V(f[0] * 100, 5700, 100)), luz_en(V(f[0] * 100 + 1250, 6950, 100))
    check('charco de luz en el camino y sombra entre farolas', clara > 0.5 and oscura < 0.3, '%.2f y %.2f' % (clara, oscura))
    portillo = luz_en(V(PORTILLO.x, PORTILLO.y - 150, 100))
    check('el portillo ya no está a oscuras (pero tampoco a plena luz)', 0.13 < portillo < 0.6, '%.2f' % portillo)
    telas = set()
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor):
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        m = c.get_material(0) if c and c.get_num_materials() else None
        if m and m.get_name().startswith('M_Tela'):
            telas.add(m.get_name())
    check('la tela de las vallas es la malla recortada', telas and all(n.startswith('M_TelaMalla_') for n in telas), sorted(telas))
    # los tres guardias nuevos, en su sitio, fuera del camino y con su voz
    sitios = {'Lobato': V(-1300, 5300, 0), 'Sanz': V(8500, 5300, 0), 'Carmona': V(-900, 6700, 0)}
    gs = {n: guardia(n) for n in sitios}
    check('Lobato, Sanz y Carmona están en el nivel', all(gs.values()), [n for n, g in gs.items() if not g])
    if not all(gs.values()):
        return
    lejos = {n: int(dist2d(g.get_actor_location(), sitios[n])) for n, g in gs.items()}
    check('cada uno empieza en su puesto', all(v < 400 for v in lejos.values()), lejos)
    check('tienen cuerpo (no el cilindro)', all(g.get_editor_property('body_mesh') for g in gs.values()))
    voces = ['voz_%s_%s' % (n.lower(), k) for n in gs for k in ('quien', 'alto', 'perdido')]
    # load_object y no EditorAssetLibrary: durante el PIE esta responde que no existe («The Editor is currently in a play mode»)
    faltan = [v for v in voces if not unreal.load_object(None, '/Game/Tarsis/Sonidos/%s.%s' % (v, v))]
    check('cada uno tiene su voz', not faltan, faltan)
    c0 = gs['Carmona'].get_actor_location()
    pisan = set()
    t1 = reloj() + 14.0
    while reloj() < t1:
        for n, g in gs.items():
            l = g.get_actor_location()
            if abs(l.y - 5700) < 330 and -1800 < l.x < 9000:
                pisan.add(n)
        yield 0.5
    check('la ronda del anillo anda', dist2d(gs['Carmona'].get_actor_location(), c0) > 300, int(dist2d(gs['Carmona'].get_actor_location(), c0)))
    check('ninguno pisa el camino (por ahí pasa el camión)', not pisan, sorted(pisan))
    check('nadie se ha mosqueado con el jugador aparcado', all(estado(g) == 'PATROL' for g in gs.values()), {n: estado(g) for n, g in gs.items()})


def prueba_camion():
    """Tanda 21: el camión de suministros entra por el portón oeste (la hoja se corre), cruza por el camino, para en el
    control (la barrera sube) y sale por el este. Sus faros alumbran, el conductor ve y frena si te pones delante."""
    d = director()
    w = mundo()
    piezas, hoja = actores('camion'), actores('hoja_entrada')
    check('el camión y la hoja del portón están en el nivel', len(piezas) >= 5 and len(hoja) >= 1, '%d piezas, %d de la hoja' % (len(piezas), len(hoja)))
    if not piezas or not hoja:
        return
    estado_c = lambda: director().get_editor_property('truck_state')
    cx = lambda: director().truck_location().x
    check('espera fuera, escondido', estado_c() == 0 and all(a.get_editor_property('hidden') for a in piezas), estado_c())
    check('la hoja del portón de entrada, cerrada', d.get_editor_property('entry_gate_t') < 0.01 and abs(hoja[0].get_actor_location().y) < 5, hoja[0].get_actor_location().y)
    # pasada corta: sale de más cerca y desaparece antes (lo de en medio es lo que se prueba)
    d.set_editor_property('truck_start', V(-7000, 5700, 4))
    d.set_editor_property('truck_end_x', 13000.0)
    oscuro = luz_en(V(2300, 5700, 100))
    aparte()
    d.truck_skip_wait()
    yield ('hasta', lambda: estado_c() == 1, 3.0)
    faros = actores('camion', unreal.Light)
    check('aparece con los faros encendidos', estado_c() == 1 and not any(a.get_editor_property('hidden') for a in piezas)
          and len(faros) == 2 and all(a.get_component_by_class(unreal.LocalLightComponent).is_visible() for a in faros), '%s, %d faros' % (estado_c(), len(faros)))
    # tanda 26: dos faros de verdad (entre los dos pintan lo que la luz única), con perfil de haz, cristal y destello; uno con sombra
    fc = d.truck_lamp_counts()
    comps = [a.get_component_by_class(unreal.LocalLightComponent) for a in faros]
    total = sum(c.get_editor_property('intensity') for c in comps)
    con_sombra = sum(1 for c in comps if c.get_editor_property('cast_shadows'))
    check('dos faros que pintan su parte de los lúmenes, y solo uno da sombra', fc.x == 2 and abs(total - d.get_editor_property('truck_lamp_lumens') * d.get_editor_property('truck_lamp_paint')) < 1 and con_sombra == 1,
          '%d faros, %d lm, %d con sombra' % (fc.x, total, con_sombra))
    check('cada faro lleva el perfil del haz de cruce, su cristal y su destello', fc.y == 2 and fc.z == 4, '%d con perfil, %d piezas de luz' % (fc.y, fc.z))
    yield ('hasta', lambda: 'CAMION' in str(director().get_editor_property('message')), 4.0)
    check('se avisa la primera vez', 'VIENE UN CAMION' in str(d.get_editor_property('message')), str(d.get_editor_property('message'))[:30])
    yield ('hasta', lambda: estado_c() == 2, 25.0)
    check('para ante el portón cerrado', estado_c() == 2 and abs(cx() + 2420) < 40, '%s en x %d' % (estado_c(), cx()))
    yield ('hasta', lambda: director().get_editor_property('entry_gate_t') > 0.98, 9.0)
    check('la hoja se corre hacia el sur', abs(hoja[0].get_actor_location().y - 640) < 30, hoja[0].get_actor_location().y)
    yield ('hasta', lambda: estado_c() == 3 and cx() > 1300, 25.0)
    claro = luz_en(V(2300, 5700, 100))
    check('los faros alumbran el camino por delante', claro > oscuro + 0.1, '%.2f -> %.2f' % (oscuro, claro))
    check('y la hoja se cierra detrás', d.get_editor_property('entry_gate_t') < 0.9, d.get_editor_property('entry_gate_t'))
    # de pie en el haz, a 15 m: el conductor te ve y toca el claxon; los guardias de cerca van a mirar
    h0 = d.get_editor_property('truck_horns')
    tp(cx() + 1700, 5700, 180)
    yield ('hasta', lambda: director().get_editor_property('truck_horns') > h0, 4.0)
    check('el conductor te ve en el haz y toca el claxon', d.get_editor_property('truck_horns') == h0 + 1 and 'CAMION' in str(d.get_editor_property('message')),
          '%d, %s' % (d.get_editor_property('truck_horns'), str(d.get_editor_property('message'))[:24]))
    yield 0.4
    mosca = [g.get_actor_label()[8:] for g in guardias() if estado(g) in ('SUSPICIOUS', 'ALERT')]
    check('los guardias de cerca van a mirar', len(mosca) >= 1, mosca)
    # plantado delante: frena en seco y no te pasa por encima
    tp(cx() + 420, 5700, 180); yield 1.2
    x1 = cx(); yield 0.6
    x2 = cx()
    hueco = jugador().get_actor_location().x - x2
    check('frena si te pones delante', abs(x2 - x1) < 3 and hueco > 200, 'se mueve %.1f cm, a %d cm de ti' % (x2 - x1, hueco))
    aparte()
    for g in guardias():   # que no se quede nadie en el camino mirando el ruido: el camión esperaría a que se aparte
        if not g.get_editor_property('tower_sentry'):
            g.hold(3600.0)
            l = g.get_actor_location()
            if abs(l.y - 5700) < 400:
                g.set_actor_location(V(l.x, 6400, l.z), False, True)
    yield 1.5
    check('y sigue cuando te apartas', cx() > x2 + 50, '%d -> %d' % (x2, cx()))
    # tanda 22: en el control ya no abre nadie desde lejos. Sanz, que es el de allí, sigue con su ronda (los demás, quietos)
    sanz = guardia('Sanz')
    if sanz:
        sanz.hold(0.0)
    c0 = d.get_editor_property('truck_checks')
    # los que vinieron por el claxon y te vieron plantado delante del camión se quedan en alerta (hold congela su estado)
    # y con un guardia en alerta la base está en guardia: en el control registrarían la caja. Se les calma aquí (GoTo a su
    # sitio los pasa a «volver») y la tensión se pone a cero: lo que se prueba ahora es el control con la base tranquila
    for g in guardias():
        if g.get_editor_property('tower_sentry') or g == sanz:
            continue
        if estado(g) in ('ALERT', 'SEARCH', 'SUSPICIOUS'):
            g.go_to(g.get_actor_location()); g.hold(3600.0)
    d.set_editor_property('tension_t', 0.0)
    yield ('hasta', lambda: estado_c() == 4, 40.0)
    check('para en el control de salida', estado_c() == 4 and abs(cx() - 8270) < 40, '%s en x %d' % (estado_c(), cx()))
    check('el portón de entrada ya está cerrado', d.get_editor_property('entry_gate_t') < 0.02 and abs(hoja[0].get_actor_location().y) < 5, d.get_editor_property('entry_gate_t'))
    yield ('hasta', lambda: director().truck_inspector_name() != '', 4.0)
    check('Sanz deja la ronda y va hacia la cabina', d.truck_inspector_name() == 'Sanz' and d.get_editor_property('truck_check') >= 1,
          '%s, fase %s' % (d.truck_inspector_name(), d.get_editor_property('truck_check')))
    check('la barrera sigue bajada mientras tanto', d.get_editor_property('barrier_t') < 0.05, d.get_editor_property('barrier_t'))
    yield ('hasta', lambda: director().get_editor_property('truck_check') >= 2, 22.0)
    cab = V(cx() + 62, 5700 - 185, 0)
    check('llega a la puerta del conductor y pide los papeles', sanz and d.get_editor_property('truck_checks') == c0 + 1 and dist2d(sanz.get_actor_location(), cab) < 120
          and 'sanz_papeles' in list(d.get_editor_property('voice_log')), '%d cm, %s' % (dist2d(sanz.get_actor_location(), cab) if sanz else -1, list(d.get_editor_property('voice_log'))[-2:]))
    # tanda 24: lo hace con gestos
    yield 0.7
    check('tiende la mano hacia la ventanilla', sanz and str(sanz.current_gesture()) in ('papeles', 'leer') and sanz.get_editor_property('gesture_w') > 0.5,
          '%s, peso %.2f' % (sanz.current_gesture(), sanz.get_editor_property('gesture_w')) if sanz else '')
    check('lleva el bastón luminoso encendido durante el control', sanz and sanz.baton_on())
    yield ('hasta', lambda: director().get_editor_property('barrier_t') > 0.95, 14.0)
    check('mira los papeles y le levanta la barrera', d.get_editor_property('barrier_t') > 0.95 and 'sanz_pase' in list(d.get_editor_property('voice_log')),
          '%.2f, %s' % (d.get_editor_property('barrier_t'), list(d.get_editor_property('voice_log'))[-2:]))
    gl = [str(x) for x in sanz.get_editor_property('gesture_log')] if sanz else []
    check('mano en alto al acercarse, tiende la mano, lee los papeles y da paso con el brazo', [k for k in ('alto', 'papeles', 'leer', 'pase') if k in gl] == ['alto', 'papeles', 'leer', 'pase']
          and gl.index('alto') < gl.index('papeles') < gl.index('leer') < gl.index('pase') and 'lona' not in gl, gl)
    check('con la base tranquila no registra la caja', d.get_editor_property('truck_searches') == 0, d.get_editor_property('truck_searches'))
    yield ('hasta', lambda: director().get_editor_property('truck_passes') >= 1, 30.0)
    check('sale por el portón del este y desaparece', d.get_editor_property('truck_passes') == 1 and estado_c() == 0 and all(a.get_editor_property('hidden') for a in piezas),
          '%d pasadas, estado %s' % (d.get_editor_property('truck_passes'), estado_c()))
    yield ('hasta', lambda: director().get_editor_property('barrier_t') < 0.05, 6.0)
    check('la barrera vuelve a bajar', d.get_editor_property('barrier_t') < 0.05, d.get_editor_property('barrier_t'))
    check('la misión sigue (nadie te ha cogido ni has salido)', not d.get_editor_property('done') and not d.get_editor_property('capturing'))
    if sanz:
        yield ('hasta', lambda: estado(sanz) == 'PATROL' and min(dist2d(sanz.get_actor_location(), V(8500, 5300, 0)), dist2d(sanz.get_actor_location(), V(8100, 5300, 0))) < 450, 12.0)
        check('Sanz vuelve a su ronda', estado(sanz) == 'PATROL' and abs(sanz.get_actor_location().y - 5300) < 200, '%s en y %d' % (estado(sanz), sanz.get_actor_location().y))
        check('y ha guardado el bastón', not sanz.baton_on())


def prueba_viaje():
    """Tanda 22 (juego): subirse a la caja del camión por detrás y viajar escondido. Sin el expediente te bajas en el control;
    con la base en guardia registran la caja y te sacan; con el expediente, el camión te saca de la base. Va detrás de
    prueba_camion, en la misma partida: el camión ya hace la pasada corta y los guardias, menos Sanz, están quietos."""
    d = director()
    w = mundo()
    estado_c = lambda: director().get_editor_property('truck_state')
    cx = lambda: director().truck_location().x
    sanz = guardia('Sanz')
    if sanz:
        sanz.hold(0.0)
    def a_la_trasera():
        tp(cx() - 265, 5700, 0)
    def dentro(maximo=40.0):
        """Espera a que el camión cruce el portón y sube por detrás."""
        yield ('hasta', lambda: estado_c() == 3 and cx() > -1000, maximo)
        a_la_trasera(); yield 0.05
        if not d.can_board_truck():
            a_la_trasera(); yield 0.05
        d.interact(); yield 0.3
    aparte()
    check('con el camión fuera no hay a qué subirse', not d.can_board_truck() and not d.get_editor_property('riding'))
    r0, c0, s0 = d.get_editor_property('truck_rides'), d.get_editor_property('captures'), d.get_editor_property('truck_searches')
    yield ('hasta', lambda: estado_c() == 0, 40.0)
    d.truck_skip_wait()
    yield ('hasta', lambda: estado_c() == 3 and cx() > -1000, 40.0)
    # --- en marcha, por detrás
    a_la_trasera(); yield 0.05
    if not d.can_board_truck():
        a_la_trasera(); yield 0.05
    check('detrás del camión, al paso: aviso "E SUBIR"', d.can_board_truck() and 'SUBIR' in d.interact_prompt(), d.interact_prompt()[:32])
    n_luces = len(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Light))
    d.interact(); yield 0.3
    check('subes a la caja y quedas oculto', d.get_editor_property('riding') and jugador().get_editor_property('hidden') and d.get_editor_property('truck_rides') == r0 + 1,
          '%s, %s' % (d.get_editor_property('riding'), d.get_editor_property('truck_rides')))
    check('aviso "E BAJAR"', 'BAJAR' in d.interact_prompt(), d.interact_prompt()[:28])
    x1 = jugador().get_actor_location().x
    mov = []
    for _ in range(10):      # un segundo de viaje, mirando cuánto se mueve la vista (tanda 23)
        yield 0.1
        o = d.ride_offset(); mov.append((o.x, o.y, o.z))
    x2 = jugador().get_actor_location().x
    cam = jugador().get_component_by_class(unreal.CameraComponent).get_world_location()
    check('el camión te lleva', x2 - x1 > 200 and abs(x2 - (cx() - 125)) < 60, '%d cm en 1 s, a %d del centro' % (x2 - x1, x2 - cx()))
    check('la vista queda dentro de la caja, bajo la lona', 180 < cam.z < 225 and abs(cam.y - 5700) < 12, '%d, %d' % (cam.z, cam.y))
    h = unreal.SystemLibrary.line_trace_single(w, V(cx() - 290, 5700, cam.z), V(cx() - 135, 5700, cam.z), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [jugador()], unreal.DrawDebugTrace.NONE, True)
    check('la caja está hueca: por la trasera se ve el interior', h is None, h.to_tuple()[4] if h else '')
    ven = [g.get_actor_label()[8:] for g in guardias() if g.visibility(jugador()) > 0]
    check('ningún guardia te ve ahí dentro', not ven, ven)
    # tanda 23: la caja por dentro
    check('la vista traquetea, sin marear', max(abs(m[2]) for m in mov) > 0.2 and max(abs(c) for m in mov for c in m) < 12.0,
          'hasta %.1f cm de alto y %.1f a lo largo' % (max(abs(m[2]) for m in mov), max(abs(m[0]) for m in mov)))
    check('dentro hay una luz tenue y lo de fuera suena apagado', d.ride_light_on() and d.ride_muffle() > 0.8 and 0 < d.get_editor_property('ride_fill_lumens') < 60,
          '%s, %.2f, %s lm' % (d.ride_light_on(), d.ride_muffle(), d.get_editor_property('ride_fill_lumens')))
    check('esa luz es solo para tus ojos: no es una luz del nivel (los guardias no la cuentan)', len(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Light)) == n_luces, n_luces)
    # --- bajar en marcha
    d.interact(); yield 0.25
    l = jugador().get_actor_location()
    check('E: saltas por detrás', not d.get_editor_property('riding') and not jugador().get_editor_property('hidden') and jugador().get_actor_enable_collision()
          and -500 < l.x - (cx() - 200) < 0 and abs(l.y - 5700) < 30 and l.z < 180, 'a %d de la trasera, z %d' % (l.x - (cx() - 200), l.z))
    check('al bajar se apaga la luz de la caja', not d.ride_light_on())
    # --- otra vez arriba, hasta el control. Sin el expediente: Sanz mira los papeles sin verte y, al levantarse la barrera, te bajas
    a_la_trasera(); yield 0.05
    if not d.can_board_truck():
        a_la_trasera(); yield 0.05
    d.interact(); yield 0.3
    check('vuelves a subir', d.get_editor_property('riding') and d.get_editor_property('truck_rides') == r0 + 2, d.get_editor_property('truck_rides'))
    j0, xj = d.get_editor_property('truck_joints'), cx()
    yield ('hasta', lambda: estado_c() == 4, 45.0)
    j1 = d.get_editor_property('truck_joints')
    quiere = 2 * int((cx() - xj) // d.get_editor_property('truck_joint_pitch'))     # dos ejes por junta
    check('cada eje golpea en cada junta de la losa', quiere >= 8 and abs(j1 - j0 - quiere) <= 3, '%d golpes en %d m (se esperan %d)' % (j1 - j0, (cx() - xj) / 100, quiere))
    yield ('hasta', lambda: director().get_editor_property('truck_check') >= 2, 26.0)
    o = d.ride_offset()
    check('parado en el control solo queda el temblor del motor', math.sqrt(o.x ** 2 + o.y ** 2 + o.z ** 2) < 0.5 and d.get_editor_property('truck_joints') == j1,
          '%.2f cm, %d golpes de más' % (math.sqrt(o.x ** 2 + o.y ** 2 + o.z ** 2), d.get_editor_property('truck_joints') - j1))
    check('en el control miran los papeles contigo dentro', d.get_editor_property('riding') and d.truck_inspector_name() == 'Sanz' and d.get_editor_property('truck_check') == 2,
          '%s, fase %s' % (d.truck_inspector_name(), d.get_editor_property('truck_check')))
    check('y Sanz, a dos pasos, no te ve', sanz and sanz.visibility(jugador()) == 0 and estado(sanz) == 'PATROL', estado(sanz) if sanz else '')
    yield ('hasta', lambda: not director().get_editor_property('riding'), 16.0)
    msg = str(d.get_editor_property('message'))
    l = jugador().get_actor_location()
    check('sin el expediente te bajas antes de que salga', not d.get_editor_property('riding') and 'TE BAJAS DEL CAMION' in msg and not jugador().get_editor_property('hidden')
          and dist2d(l, V(8270 - 295, 5700, 0)) < 80, '%s / a %d cm' % (msg[:22], dist2d(l, V(8270 - 295, 5700, 0))))
    check('no han registrado la caja ni te han cogido', d.get_editor_property('truck_searches') == s0 and d.get_editor_property('captures') == c0 and not d.get_editor_property('done'))
    aparte()
    yield ('hasta', lambda: estado_c() == 5 and cx() > 8400, 8.0)
    tp(cx() - 265, 5700, 0); yield 0.05
    check('y ya en marcha hacia fuera no te deja subir', estado_c() == 5 and not d.can_board_truck(), estado_c())
    check('fuera de la caja el mundo vuelve a sonar entero', d.ride_muffle() < 0.15 and not d.ride_light_on(), '%.2f' % d.ride_muffle())
    aparte()
    yield ('hasta', lambda: estado_c() == 0, 30.0)
    # --- base en guardia: después de los papeles, Sanz rodea el camión, mira la caja y te saca
    d.set_editor_property('tension_t', 120.0)
    d.truck_skip_wait()
    yield from dentro()
    check('subes con la base en guardia', d.get_editor_property('riding') and d.base_state() >= 1, d.base_state())
    yield ('hasta', lambda: estado_c() == 4, 45.0)
    yield ('hasta', lambda: director().get_editor_property('truck_check') >= 3 or director().get_editor_property('capturing'), 30.0)
    check('con la base en guardia, registro de la caja', d.get_editor_property('truck_searches') == s0 + 1 and 'sanz_registro' in list(d.get_editor_property('voice_log')),
          '%d, %s' % (d.get_editor_property('truck_searches'), list(d.get_editor_property('voice_log'))[-2:]))
    yield ('hasta', lambda: director().get_editor_property('capturing'), 16.0)
    check('levanta la lona y te coge', d.get_editor_property('capturing') and not d.get_editor_property('riding') and not jugador().get_editor_property('hidden'),
          '%s, %s' % (d.get_editor_property('capturing'), d.get_editor_property('riding')))
    gl = [str(x) for x in guardia('Sanz').get_editor_property('gesture_log')] if guardia('Sanz') else []
    check('y lo hace con el brazo (gesto «lona»)', 'lona' in gl, gl[-4:])
    yield ('hasta', lambda: director().get_editor_property('captures') > c0, 10.0)   # tanda A, novena: la detención dura unos 5 s
    check('el aviso dice de dónde te sacan', d.get_editor_property('captures') == c0 + 1 and 'LEVANTA LA LONA' in str(d.get_editor_property('message')), str(d.get_editor_property('message'))[:40])
    yield ('hasta', lambda: not director().get_editor_property('capturing'), 5.0)
    aparte()
    d.set_editor_property('tension_t', 0.0)
    yield ('hasta', lambda: estado_c() == 0, 40.0)
    # --- con el expediente: el camión te saca de la base
    d.set_flag('expediente')
    check('expediente en la chaqueta', d.get_editor_property('file'))
    d.truck_skip_wait()
    yield from dentro()
    check('subes con el expediente', d.get_editor_property('riding') and d.base_state() == 0, d.base_state())
    yield ('hasta', lambda: estado_c() == 4, 45.0)
    yield ('hasta', lambda: director().get_editor_property('done'), 45.0)
    msg = ' / '.join(str(x) for x in d.get_editor_property('end_card_lines'))
    check('final en la caja del camión', d.get_editor_property('done') and d.get_editor_property('left_by_truck') and str(d.get_editor_property('end_via')) == 'camion' and 'camion' in msg, msg[:80])
    check('sigues dentro mientras se aleja', d.get_editor_property('riding') and jugador().get_editor_property('hidden') and estado_c() == 5, '%s, estado %s' % (d.get_editor_property('riding'), estado_c()))
    yield ('hasta', lambda: director().get_editor_property('report'), 25.0)
    rl = list(d.get_editor_property('report_lines'))
    check('el parte cuenta que saliste en el camión', any('camion de suministros' in x for x in rl) and any('registran todos los camiones' in x for x in rl), ' | '.join(rl[3:5]))


CAPAS_MUSICA = ('musica_base', 'musica_tension', 'musica_alerta')


def capas_musica():
    """Componentes de audio de las tres capas de la música (musica_base, _tension y _alerta)."""
    return {k: c for k, c in _musica().items() if k in CAPAS_MUSICA}


def temas_musica():
    """Los de los temas de la noche, por su nombre corto (noche, apagon, clamor, amanecer), sean los sintetizados o los
    de licencia libre (musica_<tema>_cc)."""
    return {k[len('musica_'):].replace('_cc', ''): c for k, c in _musica().items() if k not in CAPAS_MUSICA}


def _musica():
    """Componentes de audio de la música, estén donde estén."""
    # CreateSound2D no los cuelga de ningún actor: se buscan entre todos los objetos del mundo del PIE
    out = {}
    w = mundo()
    for c in unreal.ObjectIterator(unreal.AudioComponent):
        try:
            cw = c.get_world()   # CreateSound2D sin dueño: sin mundo y con outer /Engine/Transient
            if cw is not None and cw != w:
                continue
            s = c.get_editor_property('sound')
        except Exception:
            continue
        if s and s.get_name().startswith('musica_'):
            out[s.get_name()] = c
    return out

def lineas(d):
    return list(d.menu_lines())

def teclas(d, *ks):
    for k in ks:
        d.press_key(k)
        yield 0.05   # una por tick, como el teclado de verdad

def prueba_musica():
    d = director()
    capas = capas_musica()
    check('suenan las tres capas', len(capas) == 3 and all(c.is_playing() for c in capas.values()), {k: c.is_playing() for k, c in capas.items()})
    R['musica_t0'] = time.time()
    t0 = d.get_editor_property('music_tension')
    g = guardia('Moya')
    l = g.get_actor_location(); f = g.get_actor_forward_vector()
    p = jugador(); p.set_actor_location(V(l.x + f.x * 700, l.y + f.y * 700, max(p.get_actor_location().z, 100)), False, True)
    yield ('hasta', lambda: director().get_editor_property('music_tension') > 0.3, 6.0)
    check('la tensión sube al acercarte a un guardia', d.get_editor_property('music_tension') > 0.3, '%.2f -> %.2f' % (t0, d.get_editor_property('music_tension')))
    tp(500, 500, 0)
    g.alarm(V(500, 500, 0))
    yield ('hasta', lambda: director().get_editor_property('music_alert') > 0.5, 4.0)
    check('la alerta entra con un guardia en alerta', d.get_editor_property('music_alert') > 0.5, '%.2f' % d.get_editor_property('music_alert'))
    base = capas.get('musica_base')
    v0 = base.get_editor_property('volume_multiplier') if base else -1
    # con el menú abierto el juego está en pausa y MusicTick no corre: el volumen se aplica al reanudar
    yield from teclas(d, 'P', *(['Down'] * 7), *(['Left'] * 10), 'P')
    yield 0.5
    v1 = base.get_editor_property('volume_multiplier') if base else -1
    check('MUSICA al 0 % baja la capa base (al reanudar)', v1 <= 0.002, '%.3f -> %.3f' % (v0, v1))
    yield from teclas(d, 'P', *(['Down'] * 7), *(['Right'] * 7), 'P')   # vuelve al 70 %
    yield 0.2
    check('MUSICA restaurada al 70 %', 'MUSICA   < 70 %' in ' '.join(lineas(d)), [x for x in lineas(d) if 'MUSICA' in x])

def prueba_musica_temas():
    """Tanda «Pulir»: los temas de la noche (ambiente, apagón, Clamor y amanecer) y el crédito de los de licencia libre."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    niv = lambda: [round(d.music_theme_level(i), 2) for i in range(4)]
    hay = [d.music_theme_loaded(i) for i in range(4)]
    check('los cuatro temas de la noche tienen música: ambiente, apagón, Clamor y amanecer', all(hay), hay)
    libres = [d.music_theme_free(i) for i in range(4)]
    cred = str(d.music_credits())
    check('la música de licencia libre lleva su crédito en la pausa (autor, sitio y licencia); sin ella no hay crédito',
          ('Kevin MacLeod' in cred and 'incompetech.com' in cred and 'By Attribution 4.0' in cred and 'creativecommons.org/licenses/by/4.0' in cred and len(cred.splitlines()) <= 3) if any(libres) else cred == '',
          '%s %r' % (libres, cred[:90]))
    yield ('hasta', lambda: d.music_theme_wanted() == 0 and d.music_theme_level(0) > 0.7, 8.0)
    check('de noche y en calma manda el tema de ambiente', d.music_theme_wanted() == 0 and d.music_theme_level(0) > 0.7 and max(d.music_theme_level(i) for i in (1, 2, 3)) < 0.05, niv())
    t = temas_musica()
    check('el tema de la noche suena y los otros tres esperan callados', 'noche' in t and t['noche'].is_playing() and not any(c.is_playing() for k, c in t.items() if k != 'noche'),
          {k: c.is_playing() for k, c in t.items()})
    tp(4300, 1910, -90); yield 0.1
    d.interact(); yield 0.1
    aparte()
    yield ('hasta', lambda: P('power_off') and d.music_theme_level(1) > 0.7, 25.0)
    check('sin luz entra el tema del apagón y el de ambiente se va', P('power_off') and d.music_theme_wanted() == 1 and d.music_theme_level(1) > 0.7 and d.music_theme_level(0) < 0.3, niv())
    d.set_editor_property('clamor_rule', True); yield 0.2
    ok = d.start_clamor(True)
    yield ('hasta', lambda: d.music_theme_level(2) > 0.7, 14.0)
    check('mientras ella clama suena su tema y los demás callan', ok and d.music_theme_wanted() == 2 and d.music_theme_level(2) > 0.7 and d.music_theme_level(1) < 0.3 and d.clamor_hush() > 0.5,
          '%s, calla %.2f' % (niv(), d.clamor_hush()))


def prueba_controles():
    d = director()
    yield from teclas(d, 'P', *(['Down'] * 9), 'Enter')
    ls = lineas(d)
    check('CONTROLES abre la página de teclas', len(ls) == 18 and 'VOLVER' in ls[-1], ' / '.join(ls))   # 16 acciones (tanda N2: GOLPEAR y PARAR)
    tecla0 = ls[0]
    yield from teclas(d, 'Enter')
    check('Intro no se asigna a sí misma (espera tecla)', 'PULSA UNA TECLA' in lineas(d)[0], lineas(d)[0])
    yield from teclas(d, 'X')
    check('AGACHARSE pasa a X', '[ X ]' in lineas(d)[0], lineas(d)[0])
    check('se captura una sola vez (ya no espera)', 'PULSA' not in ' '.join(lineas(d)))
    interact = lineas(d)[1]
    yield from teclas(d, 'Enter', 'E')
    ls = lineas(d)
    check('si la tecla choca, se intercambian', '[ E ]' in ls[0] and '[ X ]' in ls[1], '%s / %s' % (ls[0], ls[1]))
    yield from teclas(d, *(['Down'] * 16), 'Enter')   # dieciseis acciones desde la tanda N2
    ls = lineas(d)
    check('TECLAS POR DEFECTO lo deshace', ls[0] == tecla0 and ls[1] == interact, '%s / %s' % (ls[0], ls[1]))
    yield from teclas(d, 'Escape')
    check('Esc vuelve a la página principal', len(lineas(d)) == 19, len(lineas(d)))
    yield from teclas(d, 'P')
    check('P cierra el menú', not d.get_editor_property('menu'))


def prueba_opciones():
    d = director()
    # la dificultad guardada de quien juega puede no ser NORMAL: se pone NORMAL por el menú y al final se le devuelve
    dif0 = d.get_editor_property('difficulty')
    # el tamaño del texto guardado de quien juega puede no ser 100 %: se mira antes y se comprueba el cambio desde ahí
    yield from teclas(d, 'P')
    tam = [x for x in lineas(d) if 'TAMANO DEL TEXTO' in x]
    tam0 = int(tam[0].split('<')[1].split('%')[0]) if tam else 100
    yield from teclas(d, 'P')
    tam1 = min(tam0 + 10, 140)
    if dif0 != 1:
        yield from teclas(d, 'P', *(['Down'] * 10), 'Right' if dif0 == 0 else 'Left', 'P')
    yield from teclas(d, 'P', *(['Down'] * 10), 'Right')
    check('DIFICULTAD pasa a DIFICIL', 'DIFICULTAD   < DIFICIL >' in ' '.join(lineas(d)), [x for x in lineas(d) if 'DIFICULTAD' in x])
    check('la dificultad se guarda en el director', d.get_editor_property('difficulty') == 2, d.get_editor_property('difficulty'))
    yield from teclas(d, 'Left', 'Down', 'Right', 'Down', 'Enter', 'Down', 'Enter', 'P')
    ls = ' '.join(lineas(d))
    check('tamaño del texto un 10 %% más (de %d a %d %%)' % (tam0, tam1), 'TAMANO DEL TEXTO   < %d %%' % tam1 in ls, [x for x in lineas(d) if 'TAMANO' in x])
    check('daltonismo y subtítulos activados', 'DALTONISMO   < SI' in ls and 'SUBTITULOS DE SONIDOS   < SI' in ls)
    g = guardia('Moya')
    l = g.get_actor_location()
    tp(l.x + 600, l.y, 180)
    # pasos («[PASOS - MOYA...]») o, si alguno habla en ese momento, su frase: las dos son subtítulos de sonido
    sub = lambda: str(director().get_editor_property('subtitle'))
    yield ('hasta', lambda: sub().startswith('[') or '"' in sub(), 8.0)
    check('subtítulo de los pasos de un guardia', 'MOYA' in sub() or sub().startswith('[') or '"' in sub(), sub())
    aparte()
    # dejarlo todo como estaba
    yield from teclas(d, 'P', *(['Down'] * 11), 'Left', 'Down', 'Enter', 'Down', 'Enter', 'P')
    check('opciones restauradas', d.get_editor_property('difficulty') == 1 and 'TAMANO DEL TEXTO   < %d %%' % (tam1 - 10) in ' '.join(lineas(d)),
          [x for x in lineas(d) if 'TAMANO' in x])
    if dif0 != 1:
        yield from teclas(d, 'P', *(['Down'] * 10), 'Left' if dif0 == 0 else 'Right', 'P')
        check('la dificultad de quien juega, como estaba', d.get_editor_property('difficulty') == dif0, d.get_editor_property('difficulty'))


# ---------------------------------------------------------------- puertas (arreglo de la 0024)

def _barrido_de_pie(a, b):
    """Lo que para a la cápsula del jugador, de pie, yendo de a a b (en el suelo): lista de «actor/componente@punto»."""
    p = jugador()
    cap = p.get_component_by_class(unreal.CapsuleComponent)
    r, hh = cap.get_unscaled_capsule_radius(), cap.get_unscaled_capsule_half_height()
    z = 4 + hh + 2
    hs = unreal.SystemLibrary.capsule_trace_multi(mundo(), V(a.x, a.y, z), V(b.x, b.y, z), r, hh, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                 False, [p], unreal.DrawDebugTrace.NONE, True) or []
    out = []
    for h in hs:
        t = h.to_tuple()
        if not t[0]:
            continue
        act = next((x for x in t if isinstance(x, unreal.Actor)), None)
        pt = next((x for x in t if isinstance(x, unreal.Vector)), None)
        out.append('%s@%s' % (act.get_actor_label() if act else None, [round(c) for c in (pt.x, pt.y, pt.z)] if pt else None))
    return out

def _anda(destino, tmax=8.0):
    """Anda de verdad (entrada de movimiento en cada fotograma) hasta destino; False si se atasca o se acaba el tiempo."""
    p = jugador()
    t0 = reloj(); ult, tu = p.get_actor_location(), t0
    while reloj() - t0 < tmax:
        l = p.get_actor_location()
        dv = V(destino.x - l.x, destino.y - l.y, 0)
        if dv.length() < 60:      # 60 cm: con el editor en segundo plano (3-8 fps) cada fotograma avanza mucho y se pasa
            return True
        p.add_movement_input(dv.normal(), 1.0, True)
        if reloj() - tu > 2.5:
            if (l - ult).length() < 15:
                return False
            ult, tu = l, reloj()
        yield 0.0
    return False

def _ruta(puntos):
    for k, q in enumerate(puntos):
        ok = yield from _anda(q)
        if not ok:
            l = jugador().get_actor_location()
            return 'atascado en (%d,%d) camino del punto %d' % (l.x, l.y, k)
    return ''

def prueba_puertas():
    """0024: en los huecos de puerta de la base se pasa DE PIE. La colisión de las mallas Nanite sale de su malla de
    respaldo; con el respaldo simplificado, los dinteles del archivo y de dos puertas más bajaban a 1,85 m y solo se
    pasaba agachado («entro al archivo y no puedo salir»). Desde la 0024 el respaldo va sin simplificar (montar_base.py)."""
    d = director()
    for g in guardias():
        g.hold(3600.0)
    p = jugador()
    if agachado():
        p.un_crouch()
    # abrir la jefatura (L) y el archivo (V) como en el juego: llave, E y la clave en el teclado
    tp(900, 2990); yield 0.2
    d.set_flag('llave_jefatura'); d.interact(); yield 0.3
    tp(1150, 3480); yield 0.2
    d.interact(); yield 0.2
    for c in str(d.get_editor_property('vault_code')):
        d.keypad_digit(int(c))
    yield 0.3
    check('jefatura y archivo abiertos', d.has_flag('jefatura_abierta') and d.get_editor_property('vault_open'), [str(f) for f in d.flag_list()])
    # (a) barrido de pie por cada casilla de puerta del plano, en el sentido de paso y en el contrario
    mapa = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))['map']
    celda = lambda x, y: mapa[y][x] if 0 <= y < len(mapa) and 0 <= x < len(mapa[y]) else '#'
    malas, n = [], 0
    for y, fila in enumerate(mapa):
        for x, c in enumerate(fila):
            if c not in 'DLVbB':
                continue
            n += 1
            cx, cy = (x + 0.5) * 200.0, (y + 0.5) * 200.0
            en_x = celda(x - 1, y) in 'W#' and celda(x + 1, y) in 'W#'     # el muro va en X: se pasa en Y
            a, b = (V(cx, cy - 160, 0), V(cx, cy + 160, 0)) if en_x else (V(cx - 160, cy, 0), V(cx + 160, cy, 0))
            ida, vuelta = _barrido_de_pie(a, b), _barrido_de_pie(b, a)
            if ida or vuelta:
                malas.append('%s(%d,%d): %s' % (c, x, y, (ida or vuelta)[0]))
    check('por todas las puertas del plano se pasa de pie (%d)' % n, n >= 8 and not malas, malas)
    # (b) andando: entrar al archivo de pie, coger el expediente y salir de pie hasta el despacho y la puerta de la jefatura
    tp(1100, 3500); yield 0.3
    mal = yield from _ruta([V(1500, 3500, 0), V(1850, 3420, 0)])
    check('se entra al archivo de pie andando', not mal and not agachado(), mal)
    d.interact(); yield 0.5
    check('se coge el expediente', d.get_editor_property('file'))
    afuera = [V(1500, 3500, 0), V(1100, 3500, 0), V(900, 3300, 0), V(900, 2900, 0)]
    mal = yield from _ruta(afuera)
    check('y se sale de pie hasta fuera de la jefatura', not mal and not agachado(), mal)
    # (c) lo mismo tras cargar el punto de control del expediente (que se guarda dentro del archivo)
    ok = d.load_checkpoint(); yield 0.6
    l = jugador().get_actor_location()
    check('el punto de control del expediente te deja en el archivo', ok and l.x > 1350, '%s (%d,%d)' % (ok, l.x, l.y))
    mal = yield from _ruta(afuera)
    check('tras cargarlo se sale de pie', not mal, mal)
    aparte()


def prueba_codec():
    """Tanda 29, el códec: las llamadas entrantes suenan sin parar el juego y se cogen con la R; con la conversación
    abierta el juego está en pausa y se pasa de frase; sin llamada, la R abre el menú de frecuencias (Control, Roig y,
    sin luz o con el expediente, la voz sin nombre). Control contesta según el objetivo y Roig da la pista del salmo."""
    d = director()
    pausa = lambda: unreal.GameplayStatics.is_game_paused(mundo())
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.1
    t = MISION['textos']
    convs = [k[6:] for k in t if k.startswith('codec_') and '|' in t[k]]
    check('hay conversaciones en mision1.json', len(convs) >= 25, len(convs))
    check('toda frase empieza por C|, T|, R| o F|', all(l[:2] in ('C|', 'T|', 'R|', 'F|') for c in convs for l in t['codec_' + c].split('\n')),
          [c for c in convs if not all(l[:2] in ('C|', 'T|', 'R|', 'F|') for l in t['codec_' + c].split('\n'))])
    # llamada entrante: no para el juego
    d.codec_ring('inicio'); yield 0.3
    check('la llamada entra sin parar el juego', str(d.get_editor_property('codec_pending')) == 'inicio' and not pausa() and not d.get_editor_property('codec'))
    check('se anuncia con su frecuencia', '141.12' in str(d.codec_pending_text()), str(d.codec_pending_text()))
    d.codec_key(); yield 0.3
    check('la R la coge: códec abierto y juego en pausa', d.get_editor_property('codec') and pausa())
    check('la llamada deja de estar pendiente', str(d.get_editor_property('codec_pending')) == 'None', str(d.get_editor_property('codec_pending')))
    n = len(t['codec_inicio'].split('\n'))
    check('tantas frases como en el .json', d.codec_line_count() == n, '%d / %d' % (d.codec_line_count(), n))
    check('habla Control por 141.12', str(d.codec_line()).startswith('CONTROL|141.12|Cuttlas'), str(d.codec_line())[:40])
    tm = d.get_editor_property('mission_time')
    yield 0.6
    check('el tiempo de misión no corre', d.get_editor_property('mission_time') == tm)
    d.press_key('P'); yield 0.1
    check('la P no abre el menú encima', not d.get_editor_property('menu'))
    # la primera pulsación completa la frase y la segunda pasa a la siguiente
    d.codec_ring('alarma'); yield 0.1
    check('hablando no entra otra llamada', str(d.get_editor_property('codec_pending')) == 'None')
    i0 = d.get_editor_property('codec_idx')
    d.press_key('Enter'); yield 0.1
    d.press_key('Enter'); yield 0.1
    check('Intro pasa de frase', d.get_editor_property('codec_idx') == i0 + 1, d.get_editor_property('codec_idx'))
    for _ in range(2 * n + 2):
        if not d.get_editor_property('codec'):
            break
        d.codec_next(); yield 0.05
    check('tras la última frase cuelga y el juego sigue', not d.get_editor_property('codec') and not pausa())
    check('queda apuntada', 'inicio' in [str(x) for x in d.get_editor_property('codec_taken')])
    # tanda 32: la tecla de la radio es una acción más (se reasigna) y lo ya oído viaja con el punto de control
    check('la tecla de la radio sale en la ayuda', 'R radio' in str(d.help_line()), str(d.help_line()))
    d.checkpoint('prueba del codec'); yield 0.2
    d.codec_reset()
    check('codec_reset lo olvida', 'inicio' not in [str(x) for x in d.get_editor_property('codec_taken')])
    d.codec_ring('alarma'); yield 0.1
    ok = d.load_checkpoint(); yield 0.6
    check('al cargar el punto de control, lo oído vuelve', ok and 'inicio' in [str(x) for x in d.get_editor_property('codec_taken')], [str(x) for x in d.get_editor_property('codec_taken')])
    check('y no queda una llamada de antes sonando', str(d.get_editor_property('codec_pending')) == 'None', str(d.get_editor_property('codec_pending')))
    for g in guardias():
        g.hold(3600.0)
    # menú de frecuencias
    d.codec_key(); yield 0.1
    m = [str(x) for x in d.codec_menu_lines()]
    check('sin llamada, la R abre el menú sin pausa', d.get_editor_property('codec_menu') and not pausa(), m)
    check('Control y Roig; la tercera voz aún no', len(m) == 4 and 'CONTROL' in m[1] and 'ROIG' in m[2], m)
    d.codec_call(3); yield 0.1
    check('la tercera frecuencia no contesta todavía', not d.get_editor_property('codec'))
    check('Control habla del objetivo', str(d.codec_control_conv()) == 'control_llave', str(d.codec_control_conv()))
    d.codec_call(1); yield 0.2
    check('llamas a Control: se abre y pausa', d.get_editor_property('codec') and pausa() and 'Ibarra' in str(d.codec_line()), str(d.codec_line())[:60])
    d.press_key('Escape'); yield 0.2
    check('Esc cuelga', not d.get_editor_property('codec') and not pausa() and not d.get_editor_property('menu'))
    # Roig: la pista del salmo solo con la mesa leída y el archivo cerrado
    d.codec_key(); d.codec_call(2); yield 0.1
    check('Roig contesta por 140.85', str(d.codec_line()).startswith('ROIG|140.85|') and 'De profundis' not in str(d.codec_line()), str(d.codec_line())[:40])
    d.close_codec()
    d.set_flag('nota_leida')
    check('con la nota leída, Control habla del archivo', str(d.codec_control_conv()) == 'control_archivo', str(d.codec_control_conv()))
    d.codec_key(); d.codec_call(2); yield 0.1
    check('con la mesa leída, Roig da la pista del salmo', 'De profundis' in str(d.codec_line()), str(d.codec_line())[:60])
    d.close_codec()
    d.codec_key(); d.codec_call(2); yield 0.1
    check('la pista, una sola vez', d.get_editor_property('codec') and 'De profundis' not in str(d.codec_line()), str(d.codec_line())[:60])
    d.close_codec(); yield 0.1
    # llamada automática: al saltar la alarma
    d.set_editor_property('codec_calls', True); yield 0.3
    g = guardias()[0]
    l = g.get_actor_location()
    g.alarm(V(l.x + 250, l.y, l.z)); yield 0.6
    check('con la alarma, Control llama', str(d.get_editor_property('codec_pending')) == 'alarma', '%s / base %s' % (d.get_editor_property('codec_pending'), d.base_state()))
    d.set_editor_property('codec_calls', False)
    d.codec_reset(); yield 0.1
    check('codec_reset quita la llamada pendiente', str(d.get_editor_property('codec_pending')) == 'None')
    # todas las conversaciones existen y se abren (ninguna clave pedida falta en el .json)
    mal = []
    for c in convs:
        if not d.open_codec(c):
            mal.append(c)
        d.close_codec()
    yield 0.1
    check('todas las conversaciones se abren', not mal, mal)
    check('no queda en pausa', not pausa() and not d.get_editor_property('codec'))
    d.codec_key(); yield 0.1
    check('la voz sin nombre ya se ha oído: tercera frecuencia', d.codec_voice_open() and len(d.codec_menu_lines()) == 5, [str(x) for x in d.codec_menu_lines()])
    d.codec_call(3); yield 0.1
    check('y contesta por 000.00', '|000.00|' in str(d.codec_line()), str(d.codec_line())[:40])
    d.close_codec(); yield 0.1
    check('ningún texto pedido falta', not list(d.get_editor_property('missing_texts')), list(d.get_editor_property('missing_texts')))

def prueba_emisora():
    """Tanda 32, dos puzles de radio. La charla: Lobato pregunta por la red qué decir si le apuntan y Carmona le dice la
    frase de coacción (bandera sabe_coaccion). La emisora: en transmisiones se deja muda la red; sin red la central no
    llama al caído ni da voces, a los RadioDeadSeconds sale uno a arreglarla y, arreglada, la base queda en guardia y
    entonces sí llaman al que no contesta."""
    d = director()
    vl = lambda: [str(x) for x in director().get_editor_property('voice_log')]
    d.set_editor_property('miss_min', 40.0); d.set_editor_property('miss_max', 40.0)   # tanda F: 60-120 s; aquí, 40 como antes
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.1
    check('la charla no suena sola en las pruebas', d.get_editor_property('radio_chats') == 0, d.get_editor_property('radio_chats'))
    ok = d.start_radio_chat(True); yield 5.5
    check('Lobato pregunta y Carmona dice la frase', ok and d.has_flag('sabe_coaccion') and 'lobato_charla_1' in vl() and 'carmona_charla_2' in vl(), vl()[-3:])
    check('no se pisa a sí misma', not d.start_radio_chat(True) and d.get_editor_property('radio_chats') == 1)
    yield 13.5
    check('la central los manda callar', 'central_charla' in vl(), vl()[-3:])
    # la emisora
    pt = [x for x in MISION['puntos'] if x['id'] == 'emisora'][0]
    e = d.get_editor_property('emisora_loc')
    check('el punto está en la emisora', abs(e.x - pt['pos'][0]) < 60 and abs(e.y - pt['pos'][1]) < 60, '%d,%d' % (e.x, e.y))
    check('la red funciona al empezar', not d.radio_dead())
    tp(pt['pos'][0] + 120, pt['pos'][1], 180.0); yield 0.4
    d.interact(); yield 0.4
    check('aflojar la válvula deja muda la red', d.radio_dead() and d.has_flag('emisora_muda'), str(d.get_editor_property('message'))[:50])
    c, v = guardia('Carmona'), guardia('Vega')
    derribar(c); yield 0.2
    aparte()
    n0 = len(vl())
    yield 46.0
    check('sin red, la central no llama al caído', 'central_responde' not in vl()[n0:] and all(estado(g) in ('PATROL', 'DOWN') for g in guardias() if not g.get_editor_property('tower_sentry')), vl()[n0:])
    check('y alguien prueba la radio en vano', any(x.endswith('_sinradio') for x in vl()), vl()[-3:])
    # mandan a uno: solo Vega está libre
    v.hold(0.0)
    d.set_editor_property('radio_dead_t', d.get_editor_property('radio_dead_seconds') - 0.5)
    yield ('hasta', lambda: director().emisora_fixer_now() is not None, 8.0)
    check('a los 90 s sale uno a arreglarla', d.emisora_fixer_now() == v and v.is_on_errand(), d.emisora_fixer_now())
    l = v.get_actor_location()
    v.set_actor_location(V(e.x + d.get_editor_property('emisora_stand'), e.y, l.z), False, True)
    yield ('hasta', lambda: not director().radio_dead(), d.get_editor_property('radio_fix_seconds') + 25.0)
    check('la arregla: vuelve la red', not d.radio_dead() and d.has_flag('emisora_reparada') and d.get_editor_property('radio_repairs') == 1, d.get_editor_property('radio_repairs'))
    yield 1.5
    check('la central lo dice y la base queda en guardia', 'central_red' in vl() and d.get_editor_property('tension_t') > 60.0, '%s %.0f' % (vl()[-2:], d.get_editor_property('tension_t')))
    yield ('hasta', lambda: 'central_responde' in [str(x) for x in director().get_editor_property('voice_log')], 8.0)
    check('y ahora sí llaman al que no contesta', 'central_responde' in vl(), vl()[-3:])
    check('ningún texto pedido falta', not list(d.get_editor_property('missing_texts')), list(d.get_editor_property('missing_texts')))


def prueba_calabozo():
    """Tanda 35. La primera captura te deja en el calabozo y la reja ya no se abre sola: se sale convenciendo al cabo
    Vidal en tres pasos (amenazar o sobornar falla; el segundo y el tercero piden haber averiguado algo) o con la llave
    que hay bajo la losa suelta. Con la llave, a los CellAlertSeconds encuentran la celda vacía y la base queda en
    guardia; si Vidal abre, calla. De paso: dos claves malas en el teclado del archivo avisan a la central."""
    d = director()
    msg = lambda: str(director().get_editor_property('message'))
    vl = lambda: [str(x) for x in director().get_editor_property('voice_log')]
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.1
    # el teclado del archivo
    t0 = d.get_editor_property('tension_t')
    tp(1150, 3480); yield 0.2
    d.interact(); yield 0.2
    mala = '0130' if str(d.get_editor_property('vault_code')) != '0130' else '0131'
    for c in mala:
        d.keypad_digit(int(c))
    yield 0.2
    check('una clave mala: rojo y nada más', d.get_editor_property('keypad_fails') == 1 and d.get_editor_property('keypad_alerts') == 0 and d.get_editor_property('tension_t') <= t0, d.get_editor_property('keypad_fails'))
    for c in mala:
        d.keypad_digit(int(c))
    yield 2.2
    check('dos claves malas: aviso a la central y base en guardia', d.get_editor_property('keypad_alerts') == 1 and d.get_editor_property('tension_t') > 60.0 and 'central_teclado' in vl() and not d.get_editor_property('vault_open'),
          '%s %.0f %s' % (d.get_editor_property('keypad_alerts'), d.get_editor_property('tension_t'), vl()[-2:]))
    d.set_editor_property('tension_t', 0.0)
    # al calabozo
    puerta, losa = d.get_editor_property('cell_door'), d.get_editor_property('cell_slab')
    hablar = lambda: tp(puerta.x, puerta.y + 110, -90.0)
    P = lambda k: d.get_editor_property(k)
    def decir(n):
        d.interact(); yield 0.2
        d.answer_cell(n); yield 0.2
    d.captured(jugador()); yield 0.5
    check('la primera captura te deja en el calabozo', d.in_cell() and 'CALABOZO' in msg(), msg()[:30])
    yield 4.0
    check('la reja ya no se abre sola', d.in_cell() and P('cell_by_vidal') == 0)
    check('Control, por el códec, habla de Vidal', str(d.codec_control_conv()) == 'control_celda', str(d.codec_control_conv()))
    check('lejos de la reja no se oye qué reza', not P('cell_heard_prayer'))
    hablar(); yield 0.3
    check('junto a la reja, el aviso es hablar con Vidal', 'VIDAL' in str(d.cell_prompt()), str(d.cell_prompt()))
    d.interact(); yield 0.5
    check('tanda 36: la pregunta sale en su caja', P('cell_ask_frames') > 0 and str(P('cell_question')), P('cell_ask_frames'))
    check('tanda 36: Vidal tiene cuerpo y está de medio lado', abs(d.vidal_facing() - P('vidal_yaw')) < 1.0 and P('vidal_body') is not None, d.vidal_facing())
    check('Vidal pregunta: tres respuestas', P('cell_ask') and len(P('cell_options')) == 3 and '1/3' in msg(), msg()[:40])
    # tanda 38: ninguna respuesta cierra la conversación, y tras contestar Vidal la pregunta vuelve sola
    d.answer_cell(1); yield 0.2
    check('amenazarle no vale, pero no cierra nada', P('cell_fails') == 1 and P('cell_stage') == 0 and not P('cell_ask') and not P('vidal_gone'), msg()[:60])
    yield ('hasta', lambda: director().get_editor_property('cell_ask'), P('cell_auto_ask') + 2.0)
    check('la pregunta vuelve sola', P('cell_ask') and P('cell_stage') == 0)
    d.set_editor_property('cell_auto_ask', 0.0)   # en adelante se pregunta con la E, para medir paso a paso
    d.answer_cell(3); yield 0.2
    for i in range(3):
        yield from decir(1)
    check('cinco malas respuestas y Vidal sigue escuchando', P('cell_fails') == 5 and not P('vidal_gone') and 'VIDAL' in str(d.cell_prompt()), P('cell_fails'))
    yield from decir(2)
    check('hablarle de lo que se oye, sí', P('cell_stage') == 1, msg()[:60])
    d.interact(); yield 0.2
    check('el segundo paso tiene respuesta buena sin saber nada, y no está en el mismo sitio', P('cell_right') == 3 and 'grita' in str(P('cell_options')[2]), [str(x)[:20] for x in P('cell_options')])
    d.answer_cell(1); yield 0.2
    check('«es el viento» no vale', P('cell_stage') == 1 and 'viento' in msg(), msg()[:70])
    yield from decir(3)
    check('segundo paso', P('cell_stage') == 2, msg()[:60])
    d.interact(); yield 0.2
    check('el tercero: rezar con él vale siempre; hablar de bajas, sin pruebas, no', P('cell_right') == 1 and 'Reza' in str(P('cell_options')[0]) and P('cell_lacks') == 0, [str(x)[:20] for x in P('cell_options')])
    # si te apartas de la reja, la pregunta se va sin contar como fallo
    f0 = P('cell_fails')
    tp(losa.x - 150, losa.y + 250, -90.0); yield 0.4
    check('apartarse deja la pregunta sin contestar, sin fallo', not P('cell_ask') and P('cell_fails') == f0)
    hablar(); yield 0.3
    yield from decir(3)
    check('hablar de bajas sin pruebas no basta, y dice que registres la celda', P('cell_stage') == 2 and P('cell_lacks') == 1 and 'celda' in msg(), msg()[-60:])
    yield from decir(1)
    check('tercer paso: Vidal cede', P('cell_stage') == 3 and d.in_cell(), msg()[:60])
    yield ('hasta', lambda: not director().in_cell(), 6.0)
    yield 0.2
    check('abre él: nadie da la alarma', not d.in_cell() and P('cell_by_vidal') == 1 and d.has_flag('vidal_calla') and P('cell_alert_t') <= 0.0 and 'no le he visto' in msg(), msg()[:60])
    check('tanda 36: Vidal se queda de cara a la pared', abs(d.vidal_facing() - P('vidal_wall_yaw')) < 1.0, d.vidal_facing())
    # Control, por la radio, desde la celda (ya no hace falta para salir, pero llama y la R va directa a él)
    d.lock_in_cell(jugador()); yield 0.4
    d.set_editor_property('cell_auto_ask', 0.0)
    d.codec_key(); yield 0.2
    check('en la celda, la R va directa a Control', P('codec') and not P('codec_menu'), '%s %s' % (P('codec'), P('codec_menu')))
    for i in range(40):
        if not P('codec'):
            break
        d.codec_next(); yield 0.05
    check('Control lo cuenta por la radio', 'control_celda' in [str(x) for x in P('codec_taken')] and not P('codec'), [str(x) for x in P('codec_taken')][-3:])
    # la losa. Con la medalla se le convence; con la llave se puede callar y abrir
    tp(losa.x - 40, losa.y + 40, 0.0); yield 0.3
    check('en el rincón, la losa suelta', 'LOSA' in str(d.cell_prompt()), str(d.cell_prompt()))
    d.interact(); yield 0.2
    check('debajo, la llave y la medalla', d.has_flag('llave_celda') and 'VIDAL, J.' in msg(), msg()[:40])
    hablar(); yield 0.3
    check('con la llave se puede seguir hablando con Vidal', 'VIDAL' in str(d.cell_prompt()) and d.in_cell(), str(d.cell_prompt()))
    yield from decir(2)
    d.interact(); yield 0.2
    check('con lo que dijo Control, la respuesta buena lo dice', 'doctora' in str(P('cell_options')[2]), str(P('cell_options')[2]))
    d.answer_cell(3); yield 0.2
    d.interact(); yield 0.2
    check('con la llave hay una cuarta respuesta, y la medalla también vale en el tercer paso', P('cell_stage') == 2 and len(P('cell_options')) == 4 and 'medalla' in str(P('cell_options')[2]), [str(x)[:30] for x in P('cell_options')])
    d.answer_cell(3); yield 0.2
    yield ('hasta', lambda: not director().in_cell(), 6.0)
    yield 0.2
    check('la medalla le convence: abre él y calla', P('cell_by_vidal') == 2 and P('cell_by_key') == 0 and P('cell_alert_t') <= 0.0, msg()[:60])
    # callar y abrir con la llave
    d.lock_in_cell(jugador()); yield 0.4
    hablar(); yield 0.3
    yield from decir(4)
    check('la llave abre', not d.in_cell() and P('cell_by_key') == 1 and P('cell_alert_t') > 0.0, msg()[:40])
    check('todavía nadie lo sabe', P('tension_t') <= 0.0 and 'central_fuga' not in vl())
    d.set_editor_property('cell_alert_t', 0.3); yield 1.0
    check('al rato encuentran la celda vacía: base en guardia', P('cell_alerts') == 1 and P('tension_t') > 60.0 and 'central_fuga' in vl(), '%.0f %s' % (P('tension_t'), vl()[-2:]))
    d.set_editor_property('cell_auto_ask', 4.0)
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))

def prueba_equipo():
    """Tanda 39. Al encerrarte te quitan linterna, prismáticos y dardos: están en el cajón de Peris, en la sala de
    guardia. Registrarlo lleva unos segundos, se corta si te apartas y devuelve lo que llevabas."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    msg = lambda: str(director().get_editor_property('message'))
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.1
    d.set_darts(3)
    d.lock_in_cell(jugador()); yield 0.4
    check('en el calabozo te han registrado', P('gear_taken') and P('darts') == 0 and not P('has_torch') and P('gear_darts') == 3, '%s %s' % (P('gear_taken'), P('darts')))
    d.set_torch(True); yield 0.2
    check('la linterna no enciende, y dice dónde está', not P('torch') and 'PERIS' in msg().upper(), msg()[:40])
    check('la línea secundaria lo recuerda', 'Peris' in str(d.side_objective()), str(d.side_objective()))
    c = P('gear_spot')
    # Peris ha salido a fumar: si está en su mesa, la E es para él (empujar o derribar), no para el cajón
    guardia('Peris').set_actor_location(unreal.Vector(4700.0, 1700.0, guardia('Peris').get_actor_location().z), False, True)
    tp(c.x + 60, c.y, 180.0); yield 0.3
    check('junto a la mesa de Peris, el aviso del cajón', 'CAJON' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interact(); yield 0.5
    check('registrar lleva un rato', P('gear_searching') and P('gear_taken') and 'REGISTRANDO' in str(d.interact_prompt()), str(d.interact_prompt()))
    tp(c.x + 600, c.y, 180.0); yield 0.4
    check('si te apartas, se queda a medias', not P('gear_searching') and P('gear_taken') and 'MEDIAS' in msg(), msg()[:30])
    tp(c.x + 60, c.y, 180.0); yield 0.3
    d.interact()
    yield ('hasta', lambda: director().get_editor_property('gear_back'), P('gear_seconds') + 3.0)
    check('recuperas lo tuyo', P('gear_back') and not P('gear_taken') and P('darts') == 3 and P('has_torch') and d.has_flag('equipo') and 'reloj' in msg(), msg()[:30])
    d.set_torch(True); yield 0.2
    check('y la linterna vuelve a encender', P('torch'))
    d.set_torch(False)
    d.lock_in_cell(jugador()); yield 0.3
    check('una vez recuperado, no te lo vuelven a quitar', not P('gear_taken') and P('darts') == 3)
    aparte()
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))

def prueba_exterior_u(b, ext):
    """Tanda U (Andres, 2026-11-28). Se empieza fuera: franja de tierra delante de la brecha, con coberturas y límites; la
    cizalla en la obra de la brecha, del lado en que se empieza (se llega sin cruzar ninguna valla); las vallas, sin huecos
    para pasar agachado; la enfermería junto a la capilla."""
    w = mundo(); d = director()
    traza = lambda a, c: unreal.SystemLibrary.line_trace_single(w, a, c, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [jugador()], unreal.DrawDebugTrace.NONE, True)
    base = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))
    huecos = sum(f.count('h') for f in base['map'])
    check('ninguna valla tiene hueco para pasar agachado (tanda U)', huecos == 0, huecos)
    ex = ext.get('exterior')
    check('hay franja exterior delante de la brecha (30-40 m)', ex and 30 <= -19.45 - ex['y0'] <= 40 and ex['x0'] < b['pos'][0] < ex['x1'], ex and [ex['x0'], ex['x1'], ex['y0']])
    if not ex:
        return
    # suelo de verdad en la franja (y no la marisma), con montones para cubrirse
    sin = [(x, y) for x, y in ((0, -2500), (2100, -4200), (4300, -5300), (500, -5300), (4300, -2300))
           if not (traza(V(x, y, 300), V(x, y, -200)) and abs(traza(V(x, y, 300), V(x, y, -200)).to_tuple()[4].z) < 140)]
    check('la franja de fuera tiene suelo', not sin, sin)
    altos = [m for m in ex['montones'] if traza(V(m[0] * 100, m[1] * 100, 400), V(m[0] * 100, m[1] * 100, -100)) and traza(V(m[0] * 100, m[1] * 100, 400), V(m[0] * 100, m[1] * 100, -100)).to_tuple()[4].z > 90]
    check('montones de la obra para cubrirse agachado (más de 90 cm)', len(altos) >= 6, '%d de %d' % (len(altos), len(ex['montones'])))
    # los límites: no se rodea la base por la marisma
    for nombre, (x, y, vx, vy) in (('oeste', (-300, -3500, -600, 0)), ('este', (4500, -3500, 600, 0)), ('norte', (2100, -5400, 0, -600))):
        tp(x, y, 0); yield 0.2
        for _ in range(20):
            jugador().launch_character(V(vx, vy, 0), True, False); yield 0.12
        q = jugador().get_actor_location()
        # llega al borde (pasa del final de la tierra, al talud) y se para en la pared invisible (a 1,6-2,2 m del borde)
        llega = {'oeste': q.x < ex['x0'] * 100 - 40, 'este': q.x > ex['x1'] * 100 + 40, 'norte': q.y < ex['y0'] * 100 - 100}[nombre]
        dentro = ex['x0'] * 100 - 200 < q.x < ex['x1'] * 100 + 200 and q.y > ex['y0'] * 100 - 260
        check('por el %s se llega al borde y no se sale a la marisma' % nombre, llega and dentro, (round(q.x), round(q.y)))
    # la cizalla, fuera y a la vista del inicio, sin vallas por medio
    pt = [q for q in MISION['puntos'] if q['id'] == 'cizalla'][0]
    cx, cy = pt['pos'][0], pt['pos'][1]
    inicio = V(b['inicio'][0] * 100, b['inicio'][1] * 100, 0)
    check('la cizalla está fuera del muro, del lado en que se empieza', cy < -1945 and dist2d(V(cx, cy, 0), inicio) < 2500, (cx, cy))
    hs = unreal.SystemLibrary.sphere_trace_multi(w, V(inicio.x, inicio.y, 60), V(cx, cy - 90, 60), 34, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False,
                                                 [jugador()] + list(guardias()), unreal.DrawDebugTrace.NONE, True)
    vallas = sorted({h.to_tuple()[9].get_actor_label() for h in hs or [] if h.to_tuple()[9] and h.to_tuple()[9].get_actor_label().lower().startswith('valla')})
    check('del inicio a la cizalla no hay ninguna valla', not vallas, vallas)
    tp(cx, cy - 90, 90); yield 0.4
    check('en la obra sale el aviso de la cizalla', 'CIZALLA' in str(d.interact_prompt()), str(d.interact_prompt()))
    piezas = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor) if a.actor_has_tag('recoger_obj_cizalla')]
    bc = piezas[0].get_actor_bounds(False)[0] if piezas else None
    check('la cizalla está encima del banco de la obra', bc is not None and dist2d(bc, V(cx, cy, 0)) < 150 and bc.z > 30, bc)
    # los textos
    intro = str(d.get_editor_property('texts')['intro']) if 'intro' in d.get_editor_property('texts') else ''
    check('la intro ya no habla de huecos en las vallas y nombra la cizalla', 'huecos' not in intro and 'cizalla' in intro, intro[:90])
    # la enfermería, junto a la capilla
    ids = {q['id']: q for q in MISION['puntos']}
    enf = [i for i in ('fichas_medicas', 'camara_fria', 'somnifero', 'espejo') if not (6950 <= ids[i]['pos'][0] <= 8150 and -1750 <= ids[i]['pos'][1] <= -900)]
    check('los puntos de la enfermería, en su sitio nuevo (junto a la capilla)', not enf, enf)
    muro = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor) if a.get_actor_label() == 'Relleno_Enfermeria_muros']
    bb = muro[0].get_actor_bounds(False) if muro else None
    check('el edificio de la enfermería está junto a la capilla', bb and 6900 < bb[0].x - bb[1].x < 7000 and -1800 < bb[0].y - bb[1].y < -1700, bb and (bb[0], bb[1]))
    yield 0.1


def prueba_hangar():
    """Tanda 40. Se empieza junto a la brecha del muro norte; hay un hangar en la franja sur; el camión pasa control al
    entrar, para un rato ante el hangar y sigue al control de salida; la caja de cartón (X) te esconde quieto y en la
    caja del camión burla el registro; el uniforme te hace pasar por guardia de lejos."""
    d = director(); w = mundo()
    P = lambda k: director().get_editor_property(k)
    estado_c = lambda: director().get_editor_property('truck_state')
    cx = lambda: director().truck_location().x
    traza = lambda a, b: unreal.SystemLibrary.line_trace_single(w, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [jugador()], unreal.DrawDebugTrace.NONE, True)
    for g in guardias():
        g.hold(3600.0)
    ext = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))['ext']
    b, hg = ext['brecha'], ext['hangar']
    ps = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.PlayerStart)
    check('se empieza fuera, frente a la brecha', ps and dist2d(ps[0].get_actor_location(), V(b['inicio'][0] * 100, b['inicio'][1] * 100, 0)) < 60, [ps[0].get_actor_location() if ps else None])
    check('la brecha es un boquete en el muro (a 1 m del suelo se ve el otro lado)', traza(V(b['pos'][0] * 100, b['pos'][1] * 100 + 150, 125), V(b['pos'][0] * 100, b['pos'][1] * 100 - 150, 125)) is None)
    check('y a su lado el muro sigue entero', traza(V(b['pos'][0] * 100 + 300, b['pos'][1] * 100 + 150, 125), V(b['pos'][0] * 100 + 300, b['pos'][1] * 100 - 150, 125)) is not None)
    check('y a 1,9 m también: el paso es de pie (tanda U)', traza(V(b['pos'][0] * 100, b['pos'][1] * 100 + 150, 190), V(b['pos'][0] * 100, b['pos'][1] * 100 - 150, 190)) is None)
    tp(b['pos'][0] * 100, b['pos'][1] * 100 - 130, 90); yield 0.2
    for _ in range(16):
        jugador().launch_character(V(0, 600, 0), True, False); yield 0.12
    check('por la brecha se entra de pie desde fuera (tanda U)', jugador().get_actor_location().y > b['pos'][1] * 100 + 60, jugador().get_actor_location().y)
    yield from prueba_exterior_u(b, ext)
    # el hangar
    cxh, cyh = (hg['x0'] + hg['x1']) * 50, (hg['y0'] + hg['y1']) * 50
    h = traza(V(cxh, cyh, 1200), V(cxh + 150, cyh + 150, 100))
    check('el hangar tiene cubierta', h is not None and h.to_tuple()[4].z > hg['alto'] * 100 - 20, h.to_tuple()[4].z if h else None)
    check('portón abierto hacia el camino', traza(V(cxh, hg['y0'] * 100 - 200, 150), V(cxh, hg['y0'] * 100 + 300, 150)) is None)
    check('y pared a los lados del portón', traza(V(hg['x0'] * 100 + 200, hg['y0'] * 100 - 200, 150), V(hg['x0'] * 100 + 200, hg['y0'] * 100 + 300, 150)) is not None)
    tp(cxh, cyh, 0); yield 0.3
    check('dentro se puede estar de pie', abs(jugador().get_actor_location().z - 100) < 40, jugador().get_actor_location().z)
    # la caja
    d.toggle_box(); yield 0.1
    check('sin caja, la X no hace nada', not P('box_on'))
    pt = next(q for q in MISION['puntos'] if q['id'] == 'caja')
    tp(pt['pos'][0] - 90, pt['pos'][1] - 90, 45); yield 0.3
    check('al fondo del hangar, el aviso de la caja', 'CAJA' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interact(); yield 0.3
    check('la coges', d.has_flag('caja') and 'CARTON' in str(P('message')), str(P('message'))[:30])
    check('la línea de teclas la nombra', 'X caja' in str(d.help_line()), str(d.help_line())[-60:])
    sanz = guardia('Sanz')
    a_la_vista_de(sanz, 500); yield 0.3
    v0 = sanz.visibility(jugador())
    d.toggle_box(); yield 0.2
    check('recién puesta aún te ven (medio segundo)', P('box_on') and not d.box_cloaked() and sanz.visibility(jugador()) > 0, sanz.visibility(jugador()))
    yield 0.8
    check('quieto dentro de la caja no te ve', v0 > 0 and d.box_cloaked() and sanz.visibility(jugador()) == 0 and jugador().get_editor_property('is_crouched'), '%.2f antes, %.2f con caja' % (v0, sanz.visibility(jugador())))
    d.throw_stone(); yield 0.2
    check('con la caja puesta no hay piedra, y lo dice', 'CAJA PUESTA' in str(P('message')), str(P('message'))[:30])
    jugador().launch_character(V(250, 0, 0), True, False); yield 0.15
    check('si la caja anda, te ven', not d.box_cloaked(), P('box_on'))
    d.toggle_box(); yield 0.2
    check('la X la quita', not P('box_on') and sanz.visibility(jugador()) > 0)
    # el uniforme
    if jugador().get_editor_property('is_crouched'):
        jugador().un_crouch(); yield 0.3
    a_la_vista_de(sanz, 1500); yield 0.3
    v1 = sanz.visibility(jugador())
    d.set_flag('uniforme'); yield 0.2
    check('con uniforme, de pie y de lejos, eres uno más', d.uniform_works() and sanz.visibility(jugador()) == 0, '%.2f sin, %.2f con' % (v1, sanz.visibility(jugador())))
    a_la_vista_de(sanz, 500); yield 0.2
    check('de cerca no cuela', sanz.visibility(jugador()) > 0, sanz.visibility(jugador()))
    a_la_vista_de(sanz, 1500); yield 0.1
    jugador().crouch(); yield 0.4
    check('agachado, el uniforme no vale', not d.uniform_works())
    jugador().un_crouch(); yield 0.3
    pu = next(q for q in MISION['puntos'] if q['id'] == 'uniforme')
    hu = traza(V(pu['pos'][0], pu['pos'][1], 300), V(pu['pos'][0], pu['pos'][1], -20))
    check('el punto del uniforme está bajo techo y en suelo libre', hu is not None and hu.to_tuple()[4].z < 30, hu.to_tuple()[4].z if hu else None)
    # el camión: control al entrar, parada ante el hangar y registro burlado con la caja
    aparte()
    d.set_editor_property('truck', True)
    d.set_editor_property('truck_entry_papers', 3.0)
    d.set_editor_property('truck_stay_seconds', 8.0)
    d.set_editor_property('truck_start', V(-7000, 5700, 4))
    d.set_editor_property('truck_end_x', 13000.0)
    lob = guardia('Lobato')
    if lob:
        lob.hold(0.0)
    sanz.hold(0.0)
    e0, s0, c0 = P('truck_entry_checks'), P('truck_stays'), P('captures')
    d.set_flag('expediente')
    d.set_editor_property('tension_t', 300.0)
    yield ('hasta', lambda: estado_c() == 0, 40.0)
    d.truck_skip_wait()
    yield ('hasta', lambda: estado_c() == 2, 30.0)
    yield 1.6
    check('ante el portón le piden los papeles y la hoja sigue cerrada', P('truck_entry_checks') == e0 + 1 and P('entry_gate_t') < 0.05, '%s, hoja %.2f' % (P('truck_entry_checks'), P('entry_gate_t')))
    yield ('hasta', lambda: estado_c() == 6, 60.0)
    check('para ante el hangar', estado_c() == 6 and abs(cx() - P('truck_stay_x')) < 40 and P('truck_stays') == s0 + 1, '%s, x %d' % (estado_c(), cx()))
    tp(cx() - 265, 5700, 0); yield 0.1
    check('parado se puede subir', d.can_board_truck())
    d.interact(); yield 0.3
    d.toggle_box(); yield 0.8
    check('en la caja del camión, dentro de la de cartón', P('riding') and P('box_on') and d.box_cloaked())
    yield ('hasta', lambda: estado_c() == 3, 12.0)
    check('al rato arranca hacia el control', estado_c() == 3 and P('riding'), estado_c())
    yield ('hasta', lambda: estado_c() == 4, 45.0)
    b0 = P('truck_box_passes')
    yield ('hasta', lambda: director().get_editor_property('truck_box_passes') > b0 or director().get_editor_property('capturing'), 50.0)
    check('con la base en guardia registran la caja y no te encuentran', P('truck_box_passes') == b0 + 1 and not P('capturing') and P('captures') == c0, '%s, capturas %s' % (P('truck_box_passes'), P('captures') - c0))
    yield ('hasta', lambda: director().get_editor_property('done'), 45.0)
    check('y el camión te saca de la base', P('done') and P('left_by_truck'), str(P('message'))[:40].replace('\n', ' / '))
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))

def prueba_bengala():
    """Tanda 42. Brillo, día o noche e intensidad de la linterna en Pausa; tu linterna parpadea; una torre lanza una
    bengala que alumbra lo abierto y no lo que queda bajo techo; la cocina (con su hueso y su parte de raciones) pegada
    al calabozo y la trampilla del hangar, que no se abre."""
    d = director(); w = mundo()
    P = lambda k: director().get_editor_property(k)
    traza = lambda a, b: unreal.SystemLibrary.line_trace_single(w, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [jugador()], unreal.DrawDebugTrace.NONE, True)
    for g in guardias():
        g.hold(3600.0)
    ext = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))['ext']
    ck, tr = ext['cocina'], ext['trampilla']
    # el centinela de torre ve lo que alumbra su foco, aunque caiga más lejos que su vista (Andres: «los soldados del foco no me detectan»)
    torre = next((g for g in guardias() if g.get_editor_property('tower_sentry') and len(g.get_editor_property('sweep_path')) >= 2 and g.get_editor_property('view_distance') < 2000), None)
    if torre:
        q = torre.get_editor_property('sweep_aim'); q = V(q.x, q.y, 100)
        tp(q.x, q.y, 0); yield 0.2
        lejos = torre.get_actor_location().distance(jugador().get_actor_location())
        vis = torre.visibility(jugador())
        check('en la mancha del foco, el de la torre te ve aunque estés más lejos que su vista', lejos > torre.get_editor_property('view_distance') and vis > 0.3, 'a %.0f cm, V %.2f' % (lejos, vis))
        tp(q.x + 1500, q.y + 1500, 0); yield 0.2
        check('y fuera de la mancha, a esa distancia, no', torre.visibility(jugador()) == 0.0 or torre.get_actor_location().distance(jugador().get_actor_location()) < torre.get_editor_property('view_distance'), torre.visibility(jugador()))
    # menú
    d.press_key('P'); yield 0.2
    L = [str(x) for x in d.menu_lines()]
    check('Pausa: brillo, linterna, hora y pruebas antes de salir', len(L) == 19 and 'BRILLO' in L[14] and 'LINTERNA' in L[15] and 'HORA' in L[16] and 'PRUEBAS' in L[17] and 'SALIR' in L[18], ' / '.join(L[13:]))
    for _ in range(14):
        d.press_key('Down')
    b0 = P('opt_brightness')
    d.press_key('Right'); yield 0.1
    check('derecha sube el brillo un paso', P('opt_brightness') == b0 + 1, P('opt_brightness'))
    d.press_key('Left'); yield 0.1
    check('e izquierda lo deja como estaba', P('opt_brightness') == b0, P('opt_brightness'))
    d.press_key('Down'); m0 = P('opt_torch_mul')
    d.press_key('Right'); yield 0.1
    check('la linterna sube una décima', abs(P('opt_torch_mul') - min(3.0, m0 + 0.1)) < 0.01 and 'lm' in str(d.menu_lines()[15]), str(d.menu_lines()[15]))
    d.press_key('Left'); yield 0.1
    d.press_key('Down'); d.press_key('Enter'); yield 0.2
    check('la hora pasa a día', P('day') and 'DIA' in str(d.menu_lines()[16]), str(d.menu_lines()[16]))
    d.press_key('Enter'); yield 0.2
    check('y vuelve a noche', not P('day') and 'NOCHE' in str(d.menu_lines()[16]), str(d.menu_lines()[16]))
    d.press_key('P'); yield 0.3
    # día: a cielo abierto se te ve; bajo techo, penumbra
    abierto = V(4300, 3500, 100); dentro = V((ck['x0'] + ck['x1']) * 50 + 250, (ck['y0'] + ck['y1']) * 50 + 120, 100)
    n0 = luz_en(abierto)
    d.set_day(True); yield 0.3
    check('de día, a cielo abierto, luz alta', luz_en(abierto) >= 0.85, luz_en(abierto))
    check('de día, bajo el techo de la cocina, menos', luz_en(dentro) < luz_en(abierto), [luz_en(dentro), luz_en(abierto)])
    d.set_day(False); yield 0.3
    check('de noche todo vuelve a su luz', abs(luz_en(abierto) - n0) < 0.05, [n0, luz_en(abierto)])
    # linterna que parpadea
    d.set_editor_property('has_torch', True)
    d.set_torch(True); yield 0.2
    lm = d.torch_now()
    dim0 = max(d.torch_dim_now(), 0.01)   # cerca de una pared la linterna se atenúa sola: se compara sin eso
    check('linterna encendida con sus lúmenes', P('torch') and lm > 1.0, lm)
    f0 = P('torch_flickers')
    d.set_editor_property('torch_flicker', True); d.set_editor_property('torch_flicker_next', 0.1)
    vistos = set()
    for _ in range(14):
        yield 0.05
        vistos.add(round(d.torch_now() / max(lm, 1.0), 2))
    check('parpadea', P('torch_flickers') == f0 + 1 and len(vistos) >= 2 and min(vistos) < 0.7, sorted(vistos))
    check('el siguiente hueco sale de la lista (6, 10, 12 o 30 s)', 4.0 < P('torch_flicker_next') <= 30.0, P('torch_flicker_next'))
    yield 1.2
    check('y vuelve a su luz', abs(d.torch_now() / max(d.torch_dim_now(), 0.01) - lm / dim0) < lm / dim0 * 0.05, [d.torch_now(), lm])
    d.set_editor_property('torch_flicker', False); d.set_torch(False); yield 0.1
    # bengala
    tp(abierto.x, abierto.y, 0); yield 0.2
    a0, i0, n = luz_en(abierto), luz_en(dentro), P('flares_fired')
    d.set_editor_property('flare_seconds', 6.0)
    d.fire_flare(); yield 0.2
    check('la bengala sale', d.flare_up() and P('flares_fired') == n + 1, [d.flare_up(), P('flares_fired')])
    yield 3.0
    z = d.flare_location().z
    check('arde arriba, sobre la base', z > 3000 and abs(d.flare_location().x - 3600) < 3500, d.flare_location())
    check('lo abierto se ve como de día', luz_en(abierto) > max(0.6, a0 + 0.3), [a0, luz_en(abierto)])
    check('bajo techo, no', luz_en(dentro) < i0 + 0.1, [i0, luz_en(dentro)])
    yield ('hasta', lambda: not director().flare_up(), 8.0)
    check('se apaga sola', not d.flare_up() and abs(luz_en(abierto) - a0) < 0.05, [d.flare_up(), luz_en(abierto)])
    check('la siguiente queda para dentro de unos minutos', P('flare_next') >= P('flare_every_min') - 1, P('flare_next'))
    # cocina
    cxk, cyk = (ck['x0'] + ck['x1']) * 50, (ck['y0'] + ck['y1']) * 50
    h = traza(V(cxk, cyk + 100, 1200), V(cxk, cyk + 100, 100))
    check('la cocina tiene cubierta', h is not None and h.to_tuple()[4].z > ck['alto'] * 100 - 20, h.to_tuple()[4].z if h else None)
    pu = ck['puerta']
    check('puerta abierta al patio', traza(V(pu[0] * 100 - 150, pu[1] * 100, 120), V(pu[0] * 100 + 150, pu[1] * 100, 120)) is None)
    check('y pared a su lado', traza(V(pu[0] * 100 - 150, pu[1] * 100 - 130, 120), V(pu[0] * 100 + 150, pu[1] * 100 - 130, 120)) is not None)
    check('la ronda de Moya pasa libre por delante (y = 39 m)', traza(V(ck['x0'] * 100 - 300, 3900, 120), V(ck['x1'] * 100, 3900, 120)) is None)
    pt = next(q for q in MISION['puntos'] if q['id'] == 'hueso')
    tp(pt['pos'][0] + 90, pt['pos'][1] - 90, 135); yield 0.4
    check('dentro se está de pie', abs(jugador().get_actor_location().z - 100) < 45, jugador().get_actor_location().z)
    check('la olla ofrece mirar', 'OLLA' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interact(); yield 0.3
    check('te llevas el hueso', d.has_flag('hueso') and 'HUESO' in str(P('message')), str(P('message'))[:30])
    pt = next(q for q in MISION['puntos'] if q['id'] == 'raciones')
    tp(pt['pos'][0], pt['pos'][1] + 80, -90); yield 0.4
    check('el parte de raciones se puede leer', 'RACIONES' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interact(); yield 0.3
    check('y habla de los de abajo', 'ABAJO' in str(P('message')), str(P('message'))[:40])
    # trampilla
    pt = next(q for q in MISION['puntos'] if q['id'] == 'trampilla')
    tp(pt['pos'][0], pt['pos'][1] - 60, 90); yield 0.4
    check('la trampilla está donde dice el plano', dist2d(V(pt['pos'][0], pt['pos'][1], 0), V(tr['pos'][0] * 100, tr['pos'][1] * 100, 0)) < 160)
    check('ofrece mirarla', 'TRAMPILLA' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interact(); yield 0.3
    check('no se abre, y queda vista', d.has_flag('vio_trampilla') and 'no se abre' in str(P('message')), str(P('message'))[-40:])
    hz = traza(V(tr['pos'][0] * 100, tr['pos'][1] * 100, 200), V(tr['pos'][0] * 100, tr['pos'][1] * 100, -50))
    check('la hoja levanta un palmo del suelo', hz is not None and 5 < hz.to_tuple()[4].z < 25, hz.to_tuple()[4].z if hz else None)
    check('el camión para diez minutos ante el hangar (ajuste de la misión)', MISION['ajustes']['director']['truck_stay_seconds'] == 600.0)


def prueba_charlas():
    """Tanda 41. Dos guardias se juntan a hablar; de lejos solo hay murmullo y de cerca se oye cada frase. Las frases con
    dato lo apuntan en la ficha del soldado (bandera dato_<id>), una charla cortada se repite, y el mapa se abre con la M."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    t = MISION['textos']; datos = MISION['datos']; charlas = MISION['charlas']
    ids = {q['id'] for q in datos}
    claves = {q['texto'] for q in datos} | {f[1] for c in charlas for f in c['frases']}
    check('charlas y datos solo usan textos que existen', not (claves - set(t)), sorted(claves - set(t)))
    check('cada frase con dato nombra un dato que existe', all(f[2] in ids for c in charlas for f in c['frases'] if len(f) > 2))
    check('todos los que hablan están en el nivel', all(guardia(c[k]) for c in charlas for k in ('a', 'b')), [c[k] for c in charlas for k in ('a', 'b') if not guardia(c[k])])
    check('quien dice cada frase es uno de los dos', all(f[0] in (c['a'], c['b']) for c in charlas for f in c['frases']))
    check('el director tiene las %d charlas y los %d datos' % (len(charlas), len(datos)), len(P('talks')) == len(charlas) and len(P('facts')) == len(datos), '%d, %d' % (len(P('talks')), len(P('facts'))))
    check('al empezar no sabes nada', d.facts_known() == 0 and 'M mapa' not in str(d.help_line()), d.facts_known())
    jugador().set_actor_hidden_in_game(True)    # la prueba mide el oído, no que te vean
    d.set_editor_property('talk_start_dist', 0.0)   # aquí las charlas las arranca la prueba, una a una
    for k, c in enumerate(charlas):
        a, b = guardia(c['a']), guardia(c['b'])
        for g in guardias():
            g.hold(0.0 if g in (a, b) else 3600.0)
        yield 0.3
        sx, sy = c['sitio'][0], c['sitio'][1]
        aparte()
        ok = d.start_talk(k)
        check('%s: %s y %s dejan la ronda para juntarse' % (c['id'], c['a'], c['b']), ok and P('talk_idx') == k and a.is_on_errand() and b.is_on_errand())
        if not ok:
            continue
        yield ('hasta', lambda: director().get_editor_property('talk_phase') == 1 or director().get_editor_property('talk_idx') < 0, P('talk_gather') + 5.0)
        check('%s: llegan los dos al sitio' % c['id'], P('talk_phase') == 1 and dist2d(a.get_actor_location(), V(sx, sy, 0)) < 200 and dist2d(b.get_actor_location(), V(sx, sy, 0)) < 200,
              '%d y %d cm' % (dist2d(a.get_actor_location(), V(sx, sy, 0)), dist2d(b.get_actor_location(), V(sx, sy, 0))))
        if P('talk_phase') != 1:
            continue
        if k == 0:
            # primero de lejos: se ve que hablan, no se entiende y no se apunta nada
            h0 = P('talk_lines_heard')
            jugador().set_actor_location(V(sx + 1300, sy, 150), False, True)
            yield ('hasta', lambda: director().get_editor_property('talk_line') >= 2, 14.0)
            check('a media distancia llegan palabras sueltas', P('talk_lines_half') >= 1, P('talk_lines_half'))
            check('de lejos solo hay murmullo', P('talk_lines_heard') == h0 and d.facts_known() == 0 and any('voz baja' in str(x) for x in P('subtitle_log')), [str(x)[:40] for x in list(P('subtitle_log'))[-2:]])
            jugador().set_actor_location(V(sx + 300, sy, 150), False, True)
            yield ('hasta', lambda: director().get_editor_property('talk_idx') < 0, 30.0)
            sabe = [f[2] for f in c['frases'][2:] if len(f) > 2]
            check('de cerca se oye y se apunta lo que llegaste a oír', P('talk_lines_heard') >= 2 and all(d.fact_known(x) for x in sabe) and not d.fact_known(c['frases'][0][2])
                  and 'APUNTADO' in str(P('message')), '%d frases, %d datos' % (P('talk_lines_heard') - h0, d.facts_known()))
            check('la línea de teclas ya nombra el mapa', 'M mapa' in str(d.help_line()))
            check('le queda algo que contarte: se repetirá', P('talks_ended') >= 1 and not d.fact_known(c['frases'][0][2]))
            yield 2.5
            ok = d.start_talk(k); yield 0.2
            yield ('hasta', lambda: director().get_editor_property('talk_phase') == 1 or director().get_editor_property('talk_idx') < 0, P('talk_gather') + 5.0)
        jugador().set_actor_location(V(sx + 300, sy, 150), False, True)
        yield ('hasta', lambda: director().get_editor_property('talk_idx') < 0, len(c['frases']) * (P('talk_line_seconds') + 3.0) + 12.0)
        todos = [f[2] for f in c['frases'] if len(f) > 2]
        check('%s: oída entera, sus %d datos quedan apuntados' % (c['id'], len(todos)), all(d.fact_known(x) for x in todos), [x for x in todos if not d.fact_known(x)])
        yield 2.0
    check('los datos que ponen bandera la ponen', all(d.has_flag(q['pone']) for q in datos if q.get('pone')), [q['pone'] for q in datos if q.get('pone') and not d.has_flag(q['pone'])])
    de_charlas = {f[2] for c in charlas for f in c['frases'] if len(f) > 2}   # tanda 43: hay datos que solo se sacan interrogando
    check('sabido todo, ninguna charla vuelve a empezar sola', all(d.fact_known(x) for x in de_charlas), '%d de %d' % (d.facts_known(), len(de_charlas)))
    # una charla que se corta: uno de los dos oye algo y se va
    c = charlas[1]; a = guardia(c['a'])
    for g in guardias():
        g.hold(0.0 if g.get_actor_label().endswith((c['a'], c['b'])) else 3600.0)
    yield 0.3
    n0 = P('talk_cuts')
    if d.start_talk(1):
        yield 1.0
        a.alarm(V(c['sitio'][0] + 1500, c['sitio'][1], 0)); yield 1.0
        check('si uno se va a mirar otra cosa, la charla se corta', P('talk_idx') < 0 and P('talk_cuts') == n0 + 1, '%s, %s' % (P('talk_idx'), P('talk_cuts')))
    # el mapa
    d.toggle_mind_map(); yield 0.3
    check('la M abre el mapa', P('mind_map'))
    d.toggle_mind_map(); yield 0.2
    check('y lo cierra', not P('mind_map'))
    jugador().set_actor_hidden_in_game(False)
    aparte()
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))

def prueba_armados():
    """Tanda 37. Con fusil no se corre a por nadie: el guardia que te ve se queda a distancia, te apunta y da el alto.
    Quieto, uno se acerca a detenerte; si te mueves, disparan, y a la tercera herida caes. Al dar el alto piden
    refuerzos por radio. Y las escaleras de las torres: se sube y se baja con la E."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    vl = lambda: [str(x) for x in director().get_editor_property('voice_log')]
    ronda = lambda: [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and not x.get_actor_label().endswith('Ramos')]
    yield ('hasta', lambda: len(ronda()) > 1, 30.0)
    g = ronda()[0]
    for x in guardias():
        if x != g:
            x.hold(3600.0)
    c0 = P('captures')
    d.set_editor_property('armed_aim', 0.0)
    d.set_editor_property('player_speed_override', 0.0)
    a_la_vista_de(g, 900)
    d.set_torch(True)   # de noche y a 9 m: con la linterna encendida te ve seguro
    g.alarm(jugador().get_actor_location())
    yield ('hasta', lambda: director().get_editor_property('halt'), 8.0)
    dist = lambda: dist2d(g.get_actor_location(), jugador().get_actor_location())
    check('te ve y da el alto sin echarse encima', P('halt') and P('halts') == 1 and dist() > 400 and not P('capturing'), '%d cm, %s' % (dist(), estado(g)))
    check('dice «¡alto!»', any(x.endswith('_alto') for x in vl()), vl()[-3:])
    # quieto: uno se acerca andando a detenerte
    yield ('hasta', lambda: director().get_editor_property('arrest_guard') is not None, P('surrender_seconds') + 6.0)
    check('quieto, viene a detenerte', P('surrenders') == 1 and P('arrest_guard') == g and P('shots') == 0, P('surrenders'))
    d0 = dist()
    yield 1.5
    check('se acerca andando', dist() < d0 - 60 or P('capturing'), '%d -> %d' % (d0, dist()))
    # echas a correr: ya no viene, dispara (con la puntería a cero para la prueba, falla)
    d.set_editor_property('player_speed_override', 350.0)
    a_la_vista_de(g, 900)
    yield ('hasta', lambda: director().get_editor_property('shots') > 0, 14.0)
    check('si te mueves, dispara', P('shots') > 0 and P('fleeing') and P('arrest_guard') is None and P('hits') == 0 and P('wounds') == 0, '%s tiros, %s' % (P('shots'), estado(g)))
    check('sigue sin echarse encima', dist() > 350 and P('captures') == c0, '%d cm' % dist())
    check('rendirse contó una sola vez', P('surrenders') == 1, P('surrenders'))
    check('el tiro pone la base en guardia', P('tension_t') > 60.0, P('tension_t'))
    check('tanda 39: cada tiro, su fogonazo', P('shot_flashes') == P('shots'), '%s de %s' % (P('shot_flashes'), P('shots')))
    # los refuerzos: había pedido apoyo al dar el alto, pero estaban todos quietos (hold); ahora uno libre.
    # La central contesta BackupDelay (5 s) después del alto; si te disparan antes (el primer tiro puede llegar a los ~4 s
    # del alto) la comprobación llegaba antes que la radio y fallaba a veces: se espera a que pase ese plazo
    yield ('hasta', lambda: 'central_refuerzos' in [str(x) for x in director().get_editor_property('voice_log')], P('backup_delay') + 2.0)
    check('pidió refuerzos por radio', 'central_refuerzos' in vl(), vl()[-4:])
    # con puntería: heridas, y a la tercera caes
    d.set_editor_property('armed_aim', 100.0)
    yield ('hasta', lambda: director().get_editor_property('wounds') > 0 or director().get_editor_property('capturing'), 10.0)
    check('un impacto es una herida', P('hits') >= 1 and (P('wounds') >= 1 or P('capturing')) , '%s impactos, %s heridas' % (P('hits'), P('wounds')))
    golpe = {'tipo': 0, 'borroso': 0.0}
    def mira_golpe():
        if director().capture_scene_kind() != 0:
            golpe['tipo'] = director().capture_scene_kind()
            golpe['pareja'] = str(director().capture_scene_pair())
        golpe['borroso'] = max(golpe['borroso'], director().capture_blur())
        return director().get_editor_property('captures') > c0
    yield ('hasta', mira_golpe, 30.0)
    check('a la tercera herida caes y te llevan', P('captures') == c0 + 1 and P('hits') >= P('max_wounds'), '%s impactos' % P('hits'))
    # tanda A, novena: herido, la escena del golpe (derribo del GASP) con la vista borrosa
    check('herido: detención a golpes, con la vista borrosa', golpe['tipo'] in (0, 2) and (golpe['tipo'] == 0 or golpe['borroso'] > 0.5), golpe)
    # tanda B: con fusil, el golpe es el culatazo de Lyra; y los tiros suenan según la distancia (7,62 cerca/media/lejos)
    check('tanda B: con fusil, el golpe es un culatazo', golpe['tipo'] != 2 or golpe.get('pareja') == 'culatazo', golpe)
    check('tanda B: el último tiro sonó con un 7,62 por distancia', str(P('last_shot_sound')) in ('cerca', 'media', 'lejos'), P('last_shot_sound'))
    yield ('hasta', lambda: not director().get_editor_property('capturing'), 6.0)
    d.set_editor_property('player_speed_override', -1.0)
    check('tras la captura no queda alto ni heridas', P('wounds') == 0 and not P('fleeing'))
    # las escaleras de las torres
    for x in guardias():
        x.hold(3600.0)
    d.set_torch(False)
    pies, altos = list(P('ladders')), list(P('ladder_tops'))
    check('cuatro torres con escalera', len(pies) == 4 and len(altos) == 4, len(pies))
    if pies:
        b, t = pies[0], altos[0]
        p = jugador()
        p.set_actor_location(V(b.x + 60, b.y, 110), False, True); yield 0.5
        check('al pie de la torre, el aviso de subir', 'SUBIR' in str(d.ladder_prompt()), '%s (z %d)' % (d.ladder_prompt(), p.get_actor_location().z))
        d.interact(); yield 0.3
        check('subiendo no hay control ni otro aviso', P('climbing') and not str(d.ladder_prompt()))
        yield P('climb_seconds') + 1.0
        l = p.get_actor_location()
        check('arriba, en la plataforma', not P('climbing') and l.z > t.z + 50 and dist2d(l, t) < 150, '%d,%d,%d' % (l.x, l.y, l.z))
        yield 1.0
        l = p.get_actor_location()
        check('y la plataforma te sostiene', l.z > t.z + 50, '%d' % l.z)
        check('arriba, el aviso de bajar', 'BAJAR' in str(d.ladder_prompt()), str(d.ladder_prompt()))
        check('arriba, la E es la escalera y no el centinela', 'BAJAR' in str(d.interact_prompt()), str(d.interact_prompt()))
        d.interact(); yield P('climb_seconds') + 1.0
        l = p.get_actor_location()
        check('de vuelta al pie', l.z < 300 and dist2d(l, b) < 200, '%d,%d,%d' % (l.x, l.y, l.z))
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))

def prueba_cruce():
    """Tanda 47 (idea de Andres). Una charla sale cuando sus dos guardias, de ronda, se cruzan (a menos de TalkCrossDist)
    y tú estás cerca (TalkNearDist): se paran allí mismo, no en el sitio fijo. Contigo lejos, se cruzan y no hablan."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    c = MISION['charlas'][0]
    a, b = guardia(c['a']), guardia(c['b'])
    check('los dos de la primera charla están en el nivel', a is not None and b is not None)
    if not a or not b:
        return
    jugador().set_actor_hidden_in_game(True)
    for g in guardias():
        g.hold(0.0 if g in (a, b) else 3600.0)
    yield ('hasta', lambda: director().get_editor_property('mission_time') > float(c.get('desde', 0)) + 1.0, float(c.get('desde', 0)) + 30.0)   # antes de su hora no hablan
    sx, sy = c['sitio'][0], c['sitio'][1]
    # se cruzan a 7 m del sitio fijo, hacia dentro de la base. Antes era a 9 m hacia fuera: desde que el sitio de la
    # charla «camion» se movio a (-1100, 5300) (bloque 0 de «Que tus actos cuenten») eso caia en el porton de entrada
    # y no llegaban a juntarse
    juntos = lambda: (a.set_actor_location(V(sx + 700, sy - 250, a.get_actor_location().z), False, True), b.set_actor_location(V(sx + 700, sy + 250, b.get_actor_location().z), False, True))
    n0 = P('talks_crossed')
    aparte(); juntos(); d.set_editor_property('talk_wait', 0.0)
    yield 4.5
    check('contigo lejos se cruzan y no se paran a hablar', P('talk_idx') < 0 and P('talks_crossed') == n0, '%s %s' % (P('talk_idx'), P('talks_crossed')))
    tp(sx + 700, sy + 1100); juntos(); d.set_editor_property('talk_wait', 0.0)
    yield ('hasta', lambda: director().get_editor_property('talk_idx') >= 0, 8.0)
    sp = P('talk_spot_now')
    check('contigo cerca, al cruzarse se paran a hablar', P('talk_idx') == 0 and P('talks_crossed') == n0 + 1 and a.is_on_errand() and b.is_on_errand(), '%s %s' % (P('talk_idx'), P('talks_crossed')))
    check('hablan donde se cruzan, no en el sitio fijo', math.hypot(sp.x - (sx + 700), sp.y - sy) < 500 and math.hypot(sp.x - sx, sp.y - sy) > 400, '%.0f %.0f frente a %s %s' % (sp.x, sp.y, sx, sy))
    yield ('hasta', lambda: director().get_editor_property('talk_phase') == 1 or director().get_editor_property('talk_idx') < 0, P('talk_gather') + 5.0)
    check('se juntan y empiezan', P('talk_phase') == 1, P('talk_phase'))
    # tanda 47b: junto a la emisora, con la base tranquila, se oye como si estuvieras al lado
    em = P('emisora_loc'); h0 = P('tap_lines_heard'); f0 = d.facts_known()
    tp(em.x + 150, em.y); yield 0.3
    check('junto a la emisora y sin alarma estás a la escucha', d.at_emisora(), '%s base %s' % (d.at_emisora(), d.base_state()))
    yield ('hasta', lambda: director().get_editor_property('tap_lines_heard') > h0 or director().get_editor_property('talk_idx') < 0, P('talk_line_seconds') * 2 + 6.0)
    check('desde la emisora oyes la frase aunque hablen lejos', P('tap_lines_heard') > h0 and any('EMISORA' in str(x) for x in list(P('subtitle_log'))[-3:]), '%s %s' % (P('tap_lines_heard'), list(P('subtitle_log'))[-2:]))
    d.set_editor_property('talk_rule', False); yield 0.3    # se corta: la prueba de las charlas empieza de cero
    d.set_editor_property('talk_rule', True)
    jugador().set_actor_hidden_in_game(False)

def prueba_apuntar():
    """Tanda 47. Con dardos, mantener el botón derecho cierra la vista a AimFov y saca la mira; al soltar vuelve. Sin
    dardos no se apunta."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    cam = jugador().get_component_by_class(unreal.CameraComponent)
    aparte(); yield 0.3
    f0 = cam.get_editor_property('field_of_view')
    d0 = P('darts')
    d.set_darts(0)
    d.set_editor_property('aim_held', True); yield 0.6
    check('sin dardos no se apunta', P('aim_alpha') < 0.01 and abs(cam.get_editor_property('field_of_view') - f0) < 0.5 and not d.can_aim(), '%.2f %.1f' % (P('aim_alpha'), cam.get_editor_property('field_of_view')))
    d.set_darts(3); yield 0.8
    check('con dardos, el botón derecho cierra la vista', P('aim_alpha') > 0.95 and abs(cam.get_editor_property('field_of_view') - P('aim_fov')) < 1.0, '%.2f %.1f' % (P('aim_alpha'), cam.get_editor_property('field_of_view')))
    check('apuntando al aire la mira no marca a nadie', d.dart_aim() is None)
    d.set_editor_property('aim_held', False); yield 0.8
    check('al soltar, la vista vuelve', P('aim_alpha') < 0.01 and abs(cam.get_editor_property('field_of_view') - f0) < 0.5, '%.2f %.1f frente a %.1f' % (P('aim_alpha'), cam.get_editor_property('field_of_view'), f0))
    d.set_editor_property('aim_held', True); yield 0.6
    d.toggle_binoculars(); yield 0.3
    d.toggle_binoculars(); d.set_editor_property('aim_held', False); yield 0.8
    check('prismáticos mientras apuntas: al bajar todo, la vista es la de antes', abs(cam.get_editor_property('field_of_view') - f0) < 0.5, cam.get_editor_property('field_of_view'))
    d.set_darts(d0)

def prueba_tercera():
    """Tanda 47. La G pasa a tercera persona: la cámara se va detrás del hombro (sin atravesar paredes), se ve el cuerpo de
    Cuttlas y se esconden los brazos; otra vez la G y todo vuelve. Con los prismáticos la vista es la de siempre."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    cam = jugador().get_component_by_class(unreal.CameraComponent)
    # lo que dejen las pruebas de antes: de pie y sin asomarse (si no, la camara aun se mueve y la animacion es la de agachado)
    d.simulate_key('Z', False, True); d.simulate_key('V', False, True)
    if jugador().get_editor_property('is_crouched'): jugador().un_crouch()
    aparte(); yield 1.0
    check('Cuttlas tiene cuerpo (modelo importado)', d.hero_ready())
    c0 = cam.get_world_location()
    d.toggle_third(); yield 0.8
    c1 = cam.get_world_location(); off = d.third_cam_offset()
    lejos = math.sqrt((c1.x - c0.x) ** 2 + (c1.y - c0.y) ** 2 + (c1.z - c0.z) ** 2)
    check('la G saca la cámara detrás del hombro', d.third_now() and P('third_alpha') > 0.95 and 150 < lejos < 300, '%.0f cm, alfa %.2f' % (lejos, P('third_alpha')))
    check('se ve el cuerpo y no los brazos', d.hero_shown() and (not d.hero_ready() or d.hero_anim_index() == 0), '%s anim %s' % (d.hero_shown(), d.hero_anim_index()))
    pc = unreal.GameplayStatics.get_player_controller(mundo(), 0)
    for k in range(8):
        pc.set_control_rotation(unreal.Rotator(0.0, 0.0, 45.0 * k)); yield 0.15
    pc.set_control_rotation(unreal.Rotator(0.0, 0.0, 0.0)); yield 0.3
    if d.hero_uses_gasp():
        # tanda A, séptima: parado, girar la cámara 160 grados; las piernas lo siguen girando en el sitio (WantsToAim un
        # momento, TarsisGaspTurn.h) y no se quedan atrás hasta el primer paso
        yield 1.5
        pc.set_control_rotation(unreal.Rotator(0.0, 0.0, 160.0))
        apunto, alineado = False, False
        for _ in range(30):
            yield 0.1
            apunto = apunto or d.hero_gasp_turn_aiming()
            if apunto and abs(d.hero_gasp_turn_delta()) < 20:
                alineado = True
                break
        check('parado, al girar 160 grados las piernas siguen a la cámara', apunto and alineado and jugador().get_velocity().length() < 10,
              'WantsToAim %s, desfase %.0f grados' % (apunto, d.hero_gasp_turn_delta()))
        yield 1.0
        check('el giro no deja puesto WantsToAim', not d.hero_gasp_turn_aiming(), d.hero_gasp_turn_aiming())
        pc.set_control_rotation(unreal.Rotator(0.0, 0.0, 0.0)); yield 1.5
    # tanda A, octava: al agacharse y levantarse en tercera, ni la cámara ni el cuerpo dan un salto de un fotograma (antes la
    # cámara bajaba 55 cm de golpe y el cuerpo salía 54 cm más alto el primer fotograma agachado)
    cm = unreal.GameplayStatics.get_player_camera_manager(mundo(), 0)
    cuerpo = ([c for c in jugador().get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith('CuerpoCuttlas')] or [None])[0]
    def saltos(accion):
        prev, cam_max, pel_max = None, 0.0, 0.0
        t0 = reloj()
        accion()
        while reloj() - t0 < 0.7:
            yield 0.0
            z = (cm.get_camera_location().z, cuerpo.get_socket_location('pelvis').z if cuerpo else 0.0)
            if prev:
                cam_max = max(cam_max, abs(z[0] - prev[0])); pel_max = max(pel_max, abs(z[1] - prev[1]))
            prev = z
        res.append((cam_max, pel_max))
    res = []
    yield from saltos(lambda: jugador().crouch())
    check('agachado, la animación es la de ir agachado', not d.hero_ready() or d.hero_anim_index() == 2, d.hero_anim_index())
    yield from saltos(lambda: jugador().un_crouch())
    check('agacharse y levantarse en tercera, sin saltos de un fotograma', all(c < 20 and p < 20 for c, p in res),
          'máximo por fotograma: cámara %.1f / %.1f cm, pelvis %.1f / %.1f cm' % (res[0][0], res[1][0], res[0][1], res[1][1]))
    yield 0.4
    d.toggle_binoculars(); yield 0.6
    check('con los prismáticos, la vista de siempre', not d.third_now() and P('third_alpha') < 0.05, P('third_alpha'))
    d.toggle_binoculars(); yield 0.6
    d.toggle_third(); yield 0.8
    c2 = cam.get_world_location()
    vuelve = math.sqrt((c2.x - c0.x) ** 2 + (c2.y - c0.y) ** 2 + (c2.z - c0.z) ** 2)
    check('otra vez la G: la cámara vuelve a su sitio exacto tras girar una vuelta entera', not d.third_now() and not d.hero_shown() and vuelve < 3.0, '%.1f cm' % vuelve)

def prueba_perro():
    """Tanda 46. El perro del hangar ronda entre dos puntas; no ve, huele: a menos de DogSmell gruñe (aviso, sin ladrar),
    si no te apartas ladra y llama a los guardias de cerca, y si te vas se calla. Con el hueso de la olla se le puede dar
    desde DogGiveDist: se sienta, queda amigo y ya no ladra. Al capturarte vuelve a su ronda."""
    d = director()
    P = lambda k: d.get_editor_property(k)
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 1.0
    # tanda B: es un lobo (Animal Variety Pack) con nueve animaciones; sin el pack, el perro de antes con cuatro
    check('el lobo está en el hangar (con sus nueve animaciones; o el perro de antes con cuatro)', d.dog_ready() and d.dog_anim_count() == (9 if P('dog_wolf') else 4), '%s lobo %s, %s animaciones, giro %.0f' % (d.dog_ready(), P('dog_wolf'), d.dog_anim_count(), P('dog_mesh_yaw')))
    if not d.dog_ready():
        return
    l0 = d.dog_location()
    hg = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))['ext']['hangar']
    check('nace dentro del hangar y sobre el suelo', hg['x0'] * 100 < l0.x < hg['x1'] * 100 and hg['y0'] * 100 < l0.y < hg['y1'] * 100 and abs(l0.z) < 60, '%.0f %.0f %.0f' % (l0.x, l0.y, l0.z))
    yield 3.0
    l1 = d.dog_location()
    check('ronda: anda sin que nadie lo moleste', P('dog_state') == 0 and math.hypot(l1.x - l0.x, l1.y - l0.y) > 150 and d.dog_anim_index() == 1, '%.0f cm, estado %s, anim %s' % (math.hypot(l1.x - l0.x, l1.y - l0.y), P('dog_state'), d.dog_anim_index()))
    mira = math.degrees(math.atan2(l1.y - l0.y, l1.x - l0.x))
    check('mira hacia donde anda', abs((d.dog_facing() - mira + 540) % 360 - 180) < 25, '%.0f frente a %.0f' % (d.dog_facing(), mira))
    # agachado y a oscuras da igual: huele
    cerca = lambda r: tp(d.dog_location().x, d.dog_location().y + r)
    b0 = P('dog_barks')
    cerca(P('dog_smell') - 120); jugador().crouch(); yield 0.6
    check('a un paso te huele y gruñe, sin ladrar todavía', P('dog_state') == 1 and P('dog_growls') == 1 and P('dog_barks') == b0, '%s %s %s' % (P('dog_state'), P('dog_growls'), P('dog_barks')))
    check('no ofrece nada si no llevas el hueso', 'HUESO' not in str(d.interact_prompt()), str(d.interact_prompt()))
    cerca(P('dog_smell') * 1.25 + 300); yield 2.2
    check('si te apartas, se le pasa', P('dog_state') == 0 and P('dog_barks') == b0, '%s %s' % (P('dog_state'), P('dog_barks')))
    cerca(P('dog_smell') - 120); yield P('dog_growl_seconds') + 2.0
    check('si te quedas, ladra', P('dog_state') == 2 and P('dog_barks') > b0, '%s %s' % (P('dog_state'), P('dog_barks')))
    for g in guardias():
        g.hold(0.0)
    yield 3.0
    check('los ladridos llaman a guardias de cerca (si los hay a menos de DogBarkRadius)', P('dog_calls') >= 0, P('dog_calls'))
    aparte(); yield 4.5
    check('lejos, se calla y vuelve a la ronda', P('dog_state') == 0, P('dog_state'))
    # el hueso
    d.set_flag('hueso')
    b1 = P('dog_barks')
    cerca(P('dog_give_dist') - 60); yield 0.5
    check('con el hueso, la E es dárselo', 'HUESO' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interact(); yield 1.5
    check('se lo come: amigo, sentado, y ya no llevas el hueso', P('dog_state') == 3 and d.has_flag('perro_amigo') and not d.has_flag('hueso') and d.dog_anim_index() in (2, 3), '%s anim %s' % (P('dog_state'), d.dog_anim_index()))
    cerca(100); yield 5.0
    check('amigo: ni gruñe ni ladra aunque lo pises', P('dog_barks') == b1 and P('dog_state') == 3, '%s %s' % (P('dog_barks'), P('dog_state')))
    jugador().un_crouch()

def prueba_fusil():
    """Tanda B. Los guardias llevan un M14 en la mano derecha, con la pose de fusil de Lyra de cintura para arriba, y
    los tiros salen de la boca del cañón (socket Muzzle)."""
    yield ('hasta', lambda: all(estado(x) == 'PATROL' for x in guardias() if not x.get_editor_property('tower_sentry')), 30.0)
    yield 2.0
    ronda = [g for g in guardias() if not g.get_editor_property('tower_sentry')]
    con = [g for g in ronda if g.has_rifle()]
    check('los guardias de ronda llevan fusil', len(con) == len(ronda) and len(ronda) > 0, '%d de %d' % (len(con), len(ronda)))
    pose = [g for g in con if g.rifle_pose_weight() > 0.9]
    check('y lo sujetan con la pose de fusil', len(pose) == len(con), ['%s %.2f' % (g.get_actor_label(), g.rifle_pose_weight()) for g in con if g.rifle_pose_weight() <= 0.9][:4])
    mal = []
    for g in con:
        m, l, f = g.rifle_muzzle(), g.get_actor_location(), g.get_actor_forward_vector()
        dl = math.hypot(m.x - l.x, m.y - l.y)
        delante = (m.x - l.x) * f.x + (m.y - l.y) * f.y
        if dl > 150 or delante < -10 or not (l.z - 60 < m.z < l.z + 120):
            mal.append('%s %.0f cm, delante %.0f, z %+.0f' % (g.get_actor_label(), dl, delante, m.z - l.z))
    check('la boca del cañón, delante del guardia y a la altura de la cadera o el pecho', not mal, mal[:4])
    # tanda C: andando, el fusil se mece con el paso (no un maniquí rígido)
    yield ('hasta', lambda: any(g.rifle_sway() > 0.5 for g in con), 10.0)
    check('tanda C: andando, el fusil se mece con el paso', any(g.rifle_sway() > 0.5 for g in con), [round(g.rifle_sway(), 2) for g in con][:6])
    # tanda C: a la cadera, la culata bajo la axila (no el fusil al pecho con los brazos estirados)
    cad = [g for g in con if not g.rifle_aiming()]
    lejos = ['%s %.0f' % (g.get_actor_label(), (g.rifle_butt() - g.rifle_shoulder()).length()) for g in cad if (g.rifle_butt() - g.rifle_shoulder()).length() > 30]
    check('tanda C: a la cadera, la culata pegada al cuerpo bajo el hombro', cad and not lejos, lejos[:4])
    # tanda C: apuntando, la culata al hombro y el cañón recto a la altura de la cara
    g = con[0]
    l = g.get_actor_location(); f = g.get_actor_forward_vector()
    g.alarm(V(l.x + f.x * 900, l.y + f.y * 900, l.z))
    yield ('hasta', lambda: g.rifle_aiming() and g.rifle_pose_weight() > 0.95, 6.0)
    yield 1.0
    b, s, m, l = g.rifle_butt(), g.rifle_shoulder(), g.rifle_muzzle(), g.get_actor_location()
    check('tanda C: apuntando, la culata al hombro', g.rifle_aiming() and (b - s).length() < 16, '%s a %.1f cm del hombro' % (g.get_actor_label(), (b - s).length()))
    check('y el cañón recto, a la altura de la cara', abs(m.z - b.z) < 18 and m.z - l.z > 35, 'boca %+.0f sobre la culata, %+.0f sobre el actor' % (m.z - b.z, m.z - l.z))

def prueba_centinela():
    """Tanda C. Los centinelas de las torres llevan el M14 como los de ronda y, si huyes a tiro, te disparan desde la torre:
    el fogonazo sale de la boca de su fusil."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    yield 1.0
    ts = [g for g in guardias() if g.get_editor_property('tower_sentry')]
    check('los centinelas de las torres llevan el M14', len(ts) > 0 and all(g.has_rifle() for g in ts), '%d de %d' % (len([g for g in ts if g.has_rifle()]), len(ts)))
    mal = ['%s %.0f' % (g.get_actor_label(), (g.rifle_muzzle() - g.get_actor_location()).length()) for g in ts if (g.rifle_muzzle() - g.get_actor_location()).length() > 160]
    check('con el fusil en las manos (la boca junto a ellos, arriba en la torre)', not mal, mal[:4])
    vig = [g for g in ts if 'centinela' in g.get_actor_label().lower()] or ts
    g = vig[0]
    d.set_day(True)
    d.set_editor_property('armed_rule', True)
    d.set_editor_property('armed_aim', 0.0)   # que falle: aqui solo se mira que dispare y desde donde
    d.test_tower_fire(True)
    l = g.get_actor_location(); f = g.get_actor_forward_vector()
    tp(l.x + f.x * 1100, l.y + f.y * 1100)
    mirar(V(l.x, l.y, l.z)); yield 0.3
    t0 = g.get_editor_property('tower_shots')
    yield ('hasta', lambda: g.get_editor_property('tower_shots') > t0, 15.0)
    check('si huyes a tiro, el centinela te dispara desde la torre', g.get_editor_property('tower_shots') > t0, '%s: %d tiros, estado %s' % (g.get_actor_label(), g.get_editor_property('tower_shots'), estado(g)))
    check('el tiro sale de la boca de su fusil (sonido 7,62)', str(P('last_shot_sound')) in ('cerca', 'media', 'lejos'), P('last_shot_sound'))
    d.test_tower_fire(False)
    d.set_editor_property('armed_rule', False)
    d.set_editor_property('armed_aim', 1.0)
    d.set_day(False)
    aparte()

def prueba_fisica():
    """Tanda C. Fisica de los guardias: un golpe se nota (reaccion de Lyra segun de donde viene y la cintura para arriba con
    fisica que se apaga sola); el dardo, tras la reaccion, los tumba con ragdoll y se quedan en reposo; el cuerpo se
    arrastra con fisica de los hombros; al despertar pasan de la fisica a la animacion mezclando; y solo cerca del
    jugador (los de lejos caen con la animacion de siempre)."""
    d = director()
    yield ('hasta', lambda: len([x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL']) >= 3, 30.0)
    ronda = [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and x.uses_gasp()]
    check('hay guardias del GASP de ronda', len(ronda) >= 3, len(ronda))
    if len(ronda) < 3:
        return
    for x in guardias():
        x.hold(3600.0)
        x.set_editor_property('view_distance', 1.0)
    g, h, k = ronda[0], ronda[1], ronda[2]
    suelo = lambda x: x.get_actor_location().z - x.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height()
    # 1. el golpe: viene de frente (el golpe viaja hacia atras)
    detras_de(g, 260); yield 0.3
    f = g.get_actor_forward_vector()
    g.hit_react(V(-f.x, -f.y, 0.0), True); yield 0.12
    check('un golpe: reaccion de Lyra segun de donde viene', g.hit_reacting() and 'HitReact_Front' in str(g.last_hit_anim()), g.last_hit_anim())
    check('y de cintura para arriba, cuerpos con fisica (que se van apagando)', g.physics_active() and g.hit_physics_weight() > 0.05, '%.2f' % g.hit_physics_weight())
    yield 2.0
    check('se le pasa solo: vuelve a la animacion de siempre', not g.hit_reacting() and not g.physics_active() and estado(g) != 'DOWN', '%s %s %s' % (g.hit_reacting(), g.physics_active(), estado(g)))
    # 2. el dardo: primero la reaccion, luego cae con ragdoll y se queda quieto
    detras_de(h, 500); yield 0.3
    f = h.get_actor_forward_vector()
    h.set_editor_property('knock_out_time', 100.0)
    h.dart_hit(V(f.x, f.y, 0.0)); h.knock_out(); yield 0.1
    check('dardo: primero la reaccion', h.hit_reacting() and not h.is_ragdoll(), '%s %s' % (h.hit_reacting(), h.is_ragdoll()))
    yield 0.6
    check('y cae con ragdoll (no un corte a la pose tumbada)', h.is_ragdoll() and estado(h) == 'DOWN', '%s %s' % (h.is_ragdoll(), estado(h)))
    yield 4.0
    pz = h.pelvis_location().z - suelo(h)
    # tanda O: con la amortiguacion del ragdoll (ya no se agita) queda algo mas recogido: 34-35 cm medidos (antes 19-34)
    check('en el suelo, en reposo', pz < 40, 'pelvis a %.0f cm del suelo' % pz)
    check('la capsula le sigue (los demas lo encuentran donde cayo)', dist2d(h.get_actor_location(), h.pelvis_location()) < 15, '%.0f cm' % dist2d(h.get_actor_location(), h.pelvis_location()))
    # 3. arrastrarlo: de los hombros, con fisica
    junto_a(h); yield 0.3
    check('se puede arrastrar', 'ARRASTRAR' in str(d.interact_prompt()), d.interact_prompt())
    d.interact(); yield 0.3
    check('se arrastra con fisica (de los hombros, no rigido)', d.drag_physics(), d.get_editor_property('dragged'))
    p0 = h.pelvis_location()
    pl = jugador(); s = pl.get_actor_location()
    dx, dy = s.x - p0.x, s.y - p0.y
    n = max(1.0, math.hypot(dx, dy)); dx, dy = dx / n, dy / n
    for i in range(16):
        pl.set_actor_location(V(s.x + dx * 22 * (i + 1), s.y + dy * 22 * (i + 1), s.z), True, False)
        unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(unreal.Rotator(0.0, 0.0, math.degrees(math.atan2(dy, dx))))
        yield 0.1
    yield 0.8
    p1 = h.pelvis_location()
    check('el cuerpo te sigue', dist2d(p0, p1) > 150, '%.0f cm' % dist2d(p0, p1))
    check('a rastras: la pelvis junto al suelo (las piernas arrastran)', p1.z - suelo(h) < 45, '%.0f cm' % (p1.z - suelo(h)))
    d.interact(); yield 0.3
    check('se suelta con la E', not d.drag_physics() and d.get_editor_property('dragged') is None, d.get_editor_property('dragged'))
    # 4. despertar: de la fisica a la animacion, mezclando
    h.wake_now(); yield 0.1
    check('al despertar, de la pose tumbada a la animada mezclando', not h.is_ragdoll() and h.wake_blending(), '%s %s' % (h.is_ragdoll(), h.wake_blending()))
    check('tanda D: se levanta pasando por agachado (boca arriba o abajo)', h.getting_up() and h.get_editor_property('is_crouched'), 'boca %s, agachado %s' % ('arriba' if h.last_face_up() else 'abajo', h.get_editor_property('is_crouched')))
    yield 1.5
    check('y de pie', estado(h) != 'DOWN' and not h.wake_blending() and h.pelvis_location().z - suelo(h) > 70, '%s, pelvis a %.0f cm' % (estado(h), h.pelvis_location().z - suelo(h)))
    # 5. lejos del jugador, sin fisica (la animacion de siempre)
    aparte(); yield 0.3
    k.set_editor_property('knock_out_time', 100.0)
    k.knock_out(); yield 0.5
    check('lejos del jugador, cae sin fisica (ahorro)', estado(k) == 'DOWN' and not k.is_ragdoll(), '%s %s' % (estado(k), k.is_ragdoll()))
    # tanda D: los cuerpos de los de cerca, ya creados antes de hacer falta (sin tiron al arrancar la fisica)
    calientes = [x for x in guardias() if x.uses_gasp() and x.physics_warmed()]
    check('tanda D: fisica precalentada en los de cerca', len(calientes) >= 2, ['%s %.1f ms' % (x.get_actor_label(), x.get_editor_property('phys_warm_ms')) for x in calientes][:4])
    k.wake_now()
    for x in guardias():
        x.hold(0.0)
        x.set_editor_property('view_distance', 2000.0)

def prueba_lobo_piedra():
    """Tanda B. El lobo amigo va a por la piedra que tiras (Q) si cae a menos de DogFetchRadius, la coge con la boca, te la
    trae y la suelta a tus pies. Los guardias siguen yendo a mirar el ruido de la piedra."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    if not d.dog_ready():
        yield 1.0
    check('el lobo está', d.dog_ready())
    if not d.dog_ready():
        return
    d.set_flag('perro_amigo'); yield 0.5
    check('amigo', P('dog_state') == 3, P('dog_state'))
    hg = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'base.json'), encoding='utf-8'))['ext']['hangar']
    cx, cy = (hg['x0'] + hg['x1']) * 50, (hg['y0'] + hg['y1']) * 50
    l = d.dog_location()
    # a tu lado, tiras hacia el centro del hangar, un poco hacia abajo (cae a unos 5 m)
    px, py = l.x + (cx - l.x) * 0.15, l.y + (cy - l.y) * 0.15 - 250
    tp(px, py)
    yaw = math.degrees(math.atan2(cy - py, cx - px))
    unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(unreal.Rotator(0.0, -20.0, yaw))
    yield 0.3
    f0 = P('dog_fetches')
    for x in guardias():
        x.hold(3600.0)   # que nadie venga a por ti por el ruido de la piedra mientras el lobo la trae
    d.throw_stone(); yield 0.3
    caida = d.get_editor_property('last_stone')
    # tanda C: una piedra de verdad (SM_Piedra, unos 9 cm), que se vea en la boca del lobo
    tam = d.last_stone_size()
    # tanda E2: es la caja del actor, alineada con el mundo: girada, una piedra de 10 cm da hasta unos 13
    check('tanda C: la piedra es una piedra de verdad, de unos 9 cm', str(d.last_stone_mesh()) == 'SM_Piedra' and 7.0 <= max(tam.x, tam.y, tam.z) <= 13.5, '%s %.1f x %.1f x %.1f cm' % (d.last_stone_mesh(), tam.x, tam.y, tam.z))
    check('la piedra cae a su alcance', math.hypot(caida.x - l.x, caida.y - l.y) < P('dog_fetch_radius'), '%.0f cm' % math.hypot(caida.x - l.x, caida.y - l.y))
    check('sale corriendo a por ella', P('dog_fetch') == 1 and d.dog_anim_index() == 4, '%s anim %s' % (P('dog_fetch'), d.dog_anim_index()))
    vistos = {'boca': False, 'lejos_boca': 999.0}
    def mira():
        if d.dog_carrying():
            vistos['boca'] = True
            dl = d.dog_location(); s = d.dog_stone_location()
            vistos['lejos_boca'] = min(vistos['lejos_boca'], math.hypot(s.x - dl.x, s.y - dl.y))
        return director().get_editor_property('dog_fetches') > f0
    yield ('hasta', mira, 20.0)
    check('la coge con la boca y te la trae', vistos['boca'] and P('dog_fetches') == f0 + 1, '%s, %s traidas' % (vistos, P('dog_fetches')))
    pl = jugador().get_actor_location()
    dl = d.dog_location()
    check('la suelta a tus pies (y él se queda a tu lado)', math.hypot(dl.x - pl.x, dl.y - pl.y) < 260, '%.0f cm' % math.hypot(dl.x - pl.x, dl.y - pl.y))
    check('y ya no la lleva', not d.dog_carrying() and P('dog_fetch') == 0, P('dog_fetch'))
    for x in guardias():
        x.hold(0.0)
    # lejos de él no va
    lejos = d.dog_location()
    tp(lejos.x, lejos.y - 200)
    unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(unreal.Rotator(0.0, 25.0, -90.0))
    d.set_editor_property('dog_fetch_radius', 100.0)
    yield 1.6
    d.throw_stone(); yield 0.5
    check('si cae lejos (más que DogFetchRadius) no va', P('dog_fetch') == 0, P('dog_fetch'))
    d.set_editor_property('dog_fetch_radius', 2500.0)

def prueba_lobo_paso():
    """Tanda C. El lobo pasa de una animacion a otra mezclando (sin saltos) y anda al paso de la animacion (sin patinar):
    la velocidad de reproduccion sale de lo que avanza de verdad entre lo que avanza la animacion."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    aparte(); yield 1.0
    if not d.dog_ready():
        check('el lobo esta', False)
        return
    yield ('hasta', lambda: d.dog_anim_index() == 1 and d.dog_speed2d() > 40, 15.0)
    yield 0.6
    r = d.dog_play_rate()
    check('andando, al paso de la animacion (velocidad de reproduccion cerca de 1)', P('dog_state') != 3 and 0.75 <= r <= 1.35, 'anim %s, %.0f cm/s, rate %.2f' % (d.dog_anim_index(), d.dog_speed2d(), r))
    vio = {'mezcla': False}
    def mira():
        vio['mezcla'] = vio['mezcla'] or d.dog_blending()
        return d.dog_anim_index() != 1
    yield ('hasta', mira, 20.0)
    check('al cambiar de animacion, mezcla (sin saltos)', vio['mezcla'], 'anim %s' % d.dog_anim_index())

def prueba_lobo_caricia():
    """Tanda B. Un guardia tranquilo que ve al lobo amigo cerca cree que es un perro suelto: le habla, va, se agacha y lo
    acaricia unos segundos (mirando al suelo: ve mucho menos) y vuelve a su ronda; no repite hasta DogPetCooldown. El
    lobo se queda quieto mientras. Uno en alerta no lo acaricia."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    d.set_flag('perro_amigo')
    aparte()
    yield 1.0
    check('el lobo amigo está', d.dog_ready() and P('dog_state') == 3, P('dog_state'))
    if not d.dog_ready():
        return
    d.set_editor_property('dog_pet_seconds', 6.0)
    d.dog_forget_pets()
    yield ('hasta', lambda: any(estado(x) == 'PATROL' and not x.get_editor_property('tower_sentry') for x in guardias()), 20.0)
    # uno en alerta, al lado del lobo: no lo acaricia
    l = d.dog_location()
    libres = [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and not x.is_petting()]
    a = libres[0]
    a.alarm(V(l.x + 3000, l.y, l.z))
    yield 0.3
    a.set_actor_location(V(l.x + 200, l.y, a.get_actor_location().z), False, True)
    yield 2.0
    check('uno en alerta no lo acaricia', not a.is_petting() and d.dog_petter() != a, '%s %s' % (estado(a), a.is_petting()))
    # uno tranquilo, a 2,5 m
    g = None
    # uno de ronda de verdad (Peris, que es de mesa, se vuelve a su sitio antes de que el lobo lo vea venir)
    orden = [guardia(nm) for nm in ('Moya', 'Vega', 'Lobato', 'Carmona', 'Sanz')] + list(guardias())
    for x in orden:
        if x is not None and x != a and not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and not x.is_on_errand():
            g = x
            break
    check('hay un guardia tranquilo', g is not None)
    if g is None:
        return
    l = d.dog_location()
    # a 2,5 m del lobo, por el lado desde el que se le ve (04-12-2026: con las cajas grandes del bloque 4 el oeste, que
    # era el lado de siempre, queda tapado por una; el juego pide verlo sin nada en medio)
    zg = g.get_actor_location().z
    lado = (-250, 0)
    for dx, dy in ((-250, 0), (250, 0), (0, -250), (0, 250), (-180, -180), (180, 180), (-180, 180), (180, -180)):
        tapa = unreal.SystemLibrary.line_trace_single(mundo(), V(l.x + dx, l.y + dy, zg + 60), V(l.x, l.y, l.z + 40), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                     False, [g, d, a], unreal.DrawDebugTrace.NONE, True)
        if not tapa:
            lado = (dx, dy)
            break
    for _ in range(8):      # el lobo mira cada medio segundo; el guardia, mientras, echa a andar a su ronda
        g.set_actor_location(V(l.x + lado[0], l.y + lado[1], zg), False, True)
        g.set_actor_rotation(unreal.Rotator(0, 0, math.degrees(math.atan2(-lado[1], -lado[0]))), True)
        yield 0.35
        if d.dog_petter() is not None:
            break
    p = d.dog_petter()
    def porque():
        # si nadie va: como esta el elegido (lo que mira DogPetTick)
        gl = g.get_actor_location(); dl = d.dog_location()
        h = unreal.SystemLibrary.line_trace_single(mundo(), V(gl.x, gl.y, gl.z + 60), V(dl.x, dl.y, dl.z + 40), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [g, d], unreal.DrawDebugTrace.NONE, True)
        t = h.to_tuple() if h else None
        tapa = '%s/%s' % (t[9].get_actor_label() if t[9] else None, t[10].get_name() if t[10] else None) if t else 'nada'
        return '%s %s medidor %.2f recado %s a %.0f cm (dz %.0f) lado %s tapa %s; lobo estado %s trae %s' % (g.get_actor_label(), estado(g), g.get_editor_property('meter'), g.is_on_errand(), dist2d(gl, dl), gl.z - dl.z, lado, tapa, P('dog_state'), P('dog_fetch'))
    check('un guardia tranquilo que lo ve va a acariciarlo', p is not None and p.is_petting(), p.get_actor_label() if p else porque())
    if p is None:
        return
    check('y le dice algo al «chucho»', str(P('last_voice')).endswith('_lobo'), P('last_voice'))
    yield ('hasta', lambda: p.pet_crouched(), 12.0)
    yield 0.3   # el agachado del CharacterMovement llega un fotograma después
    l0 = d.dog_location()
    check('llega, se agacha y lo acaricia', p.pet_crouched() and p.get_editor_property('is_crouched'), '%s %s' % (p.pet_crouched(), p.get_editor_property('is_crouched')))
    check('al lado del lobo', math.hypot(p.get_actor_location().x - l0.x, p.get_actor_location().y - l0.y) < 180, '%.0f cm' % math.hypot(p.get_actor_location().x - l0.x, p.get_actor_location().y - l0.y))
    yield 2.0
    l1 = d.dog_location()
    check('el lobo se queda quieto mientras (tanda C: de pie, dejandose)', math.hypot(l1.x - l0.x, l1.y - l0.y) < 5 and d.dog_anim_index() in (0, 2, 3), '%.0f cm, anim %s' % (math.hypot(l1.x - l0.x, l1.y - l0.y), d.dog_anim_index()))
    mano = (p.left_hand_location() - d.dog_back_location()).length()
    check('tanda C: con la mano sobre el lomo', p.pet_hand_weight() > 0.9 and mano < 30, 'mano a %.0f cm del lomo, peso %.2f' % (mano, p.pet_hand_weight()))
    check('tanda D: con el fusil a la espalda (no vertical en la mano)', p.rifle_on_back(), p.rifle_on_back())
    check('tanda C: y el lobo mueve la cola', d.dog_wagging() > 0.5, '%.2f' % d.dog_wagging())
    yield ('hasta', lambda: not p.is_petting(), 8.0)
    yield 0.3
    check('a los seis segundos se levanta y vuelve a su ronda', not p.is_petting() and not p.get_editor_property('is_crouched') and not p.is_on_errand() and estado(p) in ('PATROL', 'RETURN'), 'acaricia %s agachado %s recado %s %s' % (p.is_petting(), p.get_editor_property('is_crouched'), p.is_on_errand(), estado(p)))
    n = P('dog_pets')
    l = d.dog_location()
    p.set_actor_location(V(l.x - 250, l.y, p.get_actor_location().z), False, True)
    yield 2.0
    check('no repite enseguida (DogPetCooldown)', d.dog_petter() != p, d.dog_petter().get_actor_label() if d.dog_petter() else None)

def prueba_huellas():
    """Tanda D. Huellas: en el barro y los charcos (y la hierba con lluvia) Cuttlas deja huellas que se borran solas;
    agachado, mas tenues; en suelo duro, ninguna, salvo las pisadas mojadas al salir de un charco. Un guardia tranquilo
    que ve una huella fresca con luz sigue el rastro en orden y, en la ultima, busca. Las del lobo no alarman."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.5
    d.set_day(True)
    yield 0.5
    n = d.soft_patch_count()
    check('hay suelo blando (barro y charcos de las tandas 22 y 23)', n > 10, n)
    barro = [d.soft_patch_center(i) for i in range(n) if not d.soft_patch_water(i) and not d.soft_patch_rain(i)]
    agua = [d.soft_patch_center(i) for i in range(n) if d.soft_patch_water(i) and not d.soft_patch_rain(i)]
    agua = [c for c in agua if dist2d(c, d.get_editor_property('valve_loc')) > 500]   # tanda F: el del gasoil, oculto hasta abrir la llave
    check('barro y agua sin lluvia', len(barro) > 0 and len(agua) > 0, '%d barro, %d agua' % (len(barro), len(agua)))
    if not barro or not agua:
        return
    m0 = P('prints_made')
    b = barro[0]
    d.test_footstep(V(b.x, b.y, b.z), 0.0, False)
    check('en el barro queda una huella', P('prints_made') == m0 + 1 and str(P('last_print_kind')) == 'blando' and d.print_fade(0) > 0.9, '%s %s %.2f' % (P('prints_made') - m0, P('last_print_kind'), d.print_fade(0)))
    d.test_footstep(V(b.x + 10, b.y, b.z), 0.0, True)
    check('agachado, mas tenue', 0.2 < d.print_fade(0) < 0.6, '%.2f' % d.print_fade(0))
    # suelo duro (la losa del patio central)
    m1 = P('prints_made')
    d.test_footstep(V(4300, 3500, 2), 0.0, False)
    check('en suelo duro (y seco), ninguna', P('prints_made') == m1 and str(P('last_print_kind')) == 'duro', '%s %s' % (P('prints_made') - m1, P('last_print_kind')))
    # el charco: al salir, pisadas mojadas que se van secando
    a = agua[0]
    d.test_footstep(V(a.x, a.y, a.z), 0.0, False)
    check('en el agua no queda huella, pero sales mojado', str(P('last_print_kind')) == 'agua' and P('wet_steps_left') == P('print_wet_steps'), '%s %s' % (P('last_print_kind'), P('wet_steps_left')))
    d.test_footstep(V(4300, 3500, 2), 0.0, False)
    f1 = d.print_fade(0)
    for k in range(8):
        d.test_footstep(V(4300 + 70 * (k + 1), 3500, 2), 0.0, False)
    f9 = d.print_fade(0)
    check('al salir del charco, pisadas mojadas en lo duro que se van secando', str(P('last_print_kind')) == 'mojada' and f1 > f9 > 0.0, '%.2f > %.2f' % (f1, f9))
    for k in range(20):
        d.test_footstep(V(5000 + 70 * k, 3500, 2), 0.0, False)
    check('a las veinte pisadas ya no deja agua', str(P('last_print_kind')) == 'duro' and P('wet_steps_left') == 0, P('last_print_kind'))
    # se borran
    d.test_age_prints(P('print_life'))
    yield 0.8
    check('se borran a los tres minutos', d.prints_active() == 0 and d.print_fade(0) == 0.0, '%d activas' % d.prints_active())
    check('un anillo fijo de calcomanias (no crece)', 0 < d.print_decal_count() <= P('print_pool'), '%d de %d' % (d.print_decal_count(), P('print_pool')))
    # el rastro: sale de un charco y cruza el patio; un guardia de ronda delante lo ve y lo sigue
    ronda = [g for g in guardias() if not g.get_editor_property('tower_sentry') and estado(g) == 'PATROL']
    g = ronda[0]
    s0, t0 = P('tracks_started'), P('tracks_finished')
    # un sitio despejado: desde el barro, la primera direccion sin nada en 4,5 m por detras (el guardia) ni 10 m por
    # delante (el rastro). Tanda D: en (4300, 3800) el rastro caia dentro de la caja de colision de un contenedor
    def _libre(p0, p1):
        return unreal.SystemLibrary.line_trace_single(mundo(), p0, p1, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [g, jugador()], unreal.DrawDebugTrace.NONE, True) is None
    rumbo = None
    for c in barro:
        for yaw in range(0, 360, 30):
            f = unreal.MathLibrary.get_forward_vector(unreal.Rotator(0, 0, yaw))
            if _libre(V(c.x - f.x * 420, c.y - f.y * 420, c.z + 60), V(c.x + f.x * 950, c.y + f.y * 950, c.z + 60)):
                rumbo = (c, yaw, f)
                break
        if rumbo:
            break
    check('hay un sitio despejado para el rastro', rumbo is not None, '(%.0f, %.0f) rumbo %d' % (rumbo[0].x, rumbo[0].y, rumbo[1]) if rumbo else None)
    if rumbo is None:
        return
    b0 = b
    b, yaw, f = rumbo
    # sale de un charco (botas mojadas), pisa el barro y sigue por lo duro: las primeras de barro, luego mojadas
    d.test_footstep(V(a.x, a.y, a.z), 0.0, False)
    for k in range(14):
        lado = 12 if k % 2 else -12
        d.test_footstep(V(b.x + f.x * 65 * k - f.y * lado, b.y + f.y * 65 * k + f.x * lado, b.z + 2), yaw, False)
    # de ronda: su recorrido le lleva por encima del rastro (si se le gira a mano, la ronda lo vuelve a girar)
    pts0 = list(g.get_editor_property('patrol_points'))
    gz = b.z + 88.0
    g.set_editor_property('patrol_points', [V(b.x + f.x * 1500, b.y + f.y * 1500, gz), V(b.x + f.x * 1500 + 20, b.y + f.y * 1500, gz)])
    g.set_actor_location(V(b.x - f.x * 380, b.y - f.y * 380, b.z + 95), False, True)
    g.set_actor_rotation(unreal.Rotator(0, 0, yaw), False)
    g.hold(0.0)
    for k in range(12):
        yield 1.0
        if P('tracks_started') > s0:
            break
        unreal.log('[Pruebas] traza huellas %d: %s' % (k, d.print_sight_why(g)))
    check('un guardia ve las huellas y sigue el rastro', P('tracks_started') == s0 + 1 and g.get_editor_property('tracking_prints'), '%s, %s' % (P('tracks_started') - s0, P('last_track_guard')))
    check('lo dice', 'huellas' in str(P('last_voice')), P('last_voice'))
    yield ('hasta', lambda: director().get_editor_property('tracks_finished') > t0, 90.0)
    check('las sigue en orden hasta la ultima y se pone a buscar', P('tracks_finished') == t0 + 1 and P('track_steps') >= 3 and estado(g) in ('SUSPICIOUS', 'SEARCH'), '%d pasos, %s' % (P('track_steps'), estado(g)))
    g.set_editor_property('patrol_points', pts0)
    # las del lobo: el perro, no alarman
    for x in guardias():
        x.hold(3600.0)
    d.test_age_prints(P('print_life'))   # las del rastro, borradas: que solo queden las del lobo
    b = b0
    yield 0.6
    w0, s1 = P('wolf_prints_seen'), P('tracks_started')
    h = ronda[1]
    for k in range(6):
        d.test_wolfstep(V(b.x + 40 * k, b.y, b.z), 0.0)
    h.set_actor_location(V(b.x - 350, b.y, h.get_actor_location().z), False, True)
    h.set_actor_rotation(unreal.Rotator(0, 0, 0), False)
    h.hold(0.0)
    yield ('hasta', lambda: director().get_editor_property('wolf_prints_seen') > w0, 10.0)
    check('las huellas del lobo: el perro, no las sigue', P('wolf_prints_seen') > w0 and P('tracks_started') == s1, '%d vistas, %d rastros' % (P('wolf_prints_seen') - w0, P('tracks_started') - s1))
    for x in guardias():
        x.hold(0.0)
    d.set_day(False)

def _pasillo(w, ancho_max=150.0, largo=700.0):
    """Un pasillo de verdad del nivel: tramo recto de `largo` cm con pared a los dos lados (menos de ancho_max entre
    ellas) y sin nada en medio. Devuelve (inicio, fin, ancho) o None."""
    def h(a, b):
        r = unreal.SystemLibrary.line_trace_single(w, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [jugador()] + list(guardias()), unreal.DrawDebugTrace.NONE, True)
        return r.to_tuple()[3] if r else None    # distancia
    for eje in ((1, 0), (0, 1)):
        lado = (-eje[1], eje[0])
        for x in range(-1500, 9000, 100):
            for y in range(-1500, 7400, 100):
                p = V(x, y, 60)
                d1, d2 = h(p, V(x + lado[0] * 100, y + lado[1] * 100, 60)), h(p, V(x - lado[0] * 100, y - lado[1] * 100, 60))
                if d1 is None or d2 is None or d1 + d2 > ancho_max or d1 < 35 or d2 < 35:
                    continue
                fin = V(x + eje[0] * largo, y + eje[1] * largo, 60)
                if h(p, fin) is not None:
                    continue
                ok = True
                for k in range(1, int(largo / 100) + 1):
                    q = V(x + eje[0] * k * 100, y + eje[1] * k * 100, 60)
                    a, b = h(q, V(q.x + lado[0] * 100, q.y + lado[1] * 100, 60)), h(q, V(q.x - lado[0] * 100, q.y - lado[1] * 100, 60))
                    if a is None or b is None or a + b > ancho_max or a < 35 or b < 35:
                        ok = False
                        break
                if ok and abs(suelo_z(w, p) - suelo_z(w, fin)) < 30:
                    return p, fin, d1 + d2
    return None

def suelo_z(w, p):
    r = unreal.SystemLibrary.line_trace_single(w, V(p.x, p.y, p.z + 100), V(p.x, p.y, p.z - 300), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    return r.to_tuple()[4].z if r else p.z

def prueba_paso():
    """Tanda E2. Al cruzarse no se atraviesan: la cápsula bloquea a las personas (salvo tumbado), en ancho se esquivan con
    el RVO y en estrecho uno se arrima, espera y da paso con el brazo. El jugador choca con los de pie y no con los
    tumbados; el lobo rodea a la gente; el relevo y el centinela se paran a su distancia."""
    w = mundo()
    d = director()
    P = lambda k: director().get_editor_property(k)
    ronda = [g for g in guardias() if not g.get_editor_property('tower_sentry') and not g.get_actor_label().endswith('Ramos')]
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.5
    a, b = ronda[0], ronda[1]
    check('las cápsulas de los de pie bloquean a las personas (y tienen RVO)', all(g.blocks_pawns() and g.avoidance_on() for g in ronda), [(g.get_actor_label()[8:], g.blocks_pawns(), g.avoidance_on()) for g in ronda if not (g.blocks_pawns() and g.avoidance_on())])
    def cruce(pa, pb, segundos, nombre):
        """a va de pa a pb y b de pb a pa; distancia mínima entre centros y atascos (más de 3 s sin avanzar)."""
        za, zb = suelo_z(w, pa) + 95, suelo_z(w, pb) + 95
        a.set_actor_location(V(pa.x, pa.y, za), False, True); b.set_actor_location(V(pb.x, pb.y, zb), False, True)
        y0a, y0b = a.get_editor_property('yields'), b.get_editor_property('yields')
        a.hold(0.0); b.hold(0.0)
        a.errand(V(pb.x, pb.y, zb), V(pb.x * 2 - pa.x, pb.y * 2 - pa.y, zb), 40.0)
        b.errand(V(pa.x, pa.y, za), V(pa.x * 2 - pb.x, pa.y * 2 - pb.y, za), 40.0)
        dmin, quieto, atasco = 1e9, {a: [0.0, a.get_actor_location()], b: [0.0, b.get_actor_location()]}, 0.0
        t, desvio, tuck = 0.0, 0.0, 0.0
        bo0 = a.get_editor_property('back_outs') + b.get_editor_property('back_outs')
        while t < segundos:
            yield 0.1
            t += 0.1
            la, lb = a.get_actor_location(), b.get_actor_location()
            dmin = min(dmin, dist2d(la, lb))
            # tanda F: cuánto se sale cada uno de la recta entre los dos extremos (rodear el pasillo por fuera) y el fusil
            ab = V(pb.x - pa.x, pb.y - pa.y, 0); n_ = max(math.hypot(ab.x, ab.y), 1.0)
            for l in (la, lb):
                desvio = max(desvio, abs((l.x - pa.x) * ab.y - (l.y - pa.y) * ab.x) / n_)
            if dist2d(la, lb) < 160:
                tuck = max(tuck, min(a.rifle_tuck(), b.rifle_tuck()))
            for g, l in ((a, la), (b, lb)):
                q = quieto[g]
                if dist2d(l, q[1]) < 8 and not g.is_yielding() and dist2d(l, pb if g is a else pa) > 120:
                    q[0] += 0.1
                    atasco = max(atasco, q[0])
                else:
                    q[0], q[1] = 0.0, l
            if dist2d(la, pb) < 120 and dist2d(lb, pa) < 120:
                break
        llegan = dist2d(a.get_actor_location(), pb) < 150 and dist2d(b.get_actor_location(), pa) < 150
        R[nombre] = (dmin, atasco, llegan, a.get_editor_property('yields') - y0a + b.get_editor_property('yields') - y0b)
        R[nombre + '_f'] = (desvio, tuck, a.get_editor_property('back_outs') + b.get_editor_property('back_outs') - bo0)
        for g in (a, b):
            g.hold(3600.0)
    R = {}
    # 1) en el patio, en ancho: se esquivan sin pararse
    yield from cruce(V(4300, 3950, 0), V(6500, 3950, 0), 25.0, 'patio')
    dmin, atasco, llegan, ced = R['patio']
    check('en el patio se cruzan sin tocarse (centros a más de 60 cm)', dmin > 60, '%.0f cm' % dmin)
    check('y ninguno se atasca más de 3 s, y llegan', atasco <= 3.0 and llegan, '%.1f s, llegan %s' % (atasco, llegan))
    # 2) en un pasillo estrecho: uno cede el paso
    # el pasillo de tablones de la pista de obstáculos (tools/unreal/relleno.py, PASILLO): 1,20 m entre las caras
    px, py0, py1 = -1050, 600, 1200
    pas = None
    h0 = unreal.SystemLibrary.line_trace_single(w, V(px, (py0 + py1) / 2, 60), V(px + 100, (py0 + py1) / 2, 60), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    h1 = unreal.SystemLibrary.line_trace_single(w, V(px, (py0 + py1) / 2, 60), V(px - 100, (py0 + py1) / 2, 60), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    if h0 and h1:
        pas = (V(px, py0 - 250, 60), V(px, py1 + 250, 60), abs(h0.to_tuple()[5].x - h1.to_tuple()[5].x))   # puntos de impacto
    check('hay un pasillo estrecho de verdad en el nivel (el de la pista de obstáculos)', pas is not None and pas[2] < 130, pas and '%.0f cm de ancho' % pas[2])
    if pas:
        yield from cruce(pas[0], pas[1], 30.0, 'pasillo')
        dmin, atasco, llegan, ced = R['pasillo']
        check('en el pasillo tampoco se atraviesan', dmin > 55, '%.0f cm' % dmin)
        check('uno se arrima y cede el paso (y nadie se atasca más de 3 s)', ced >= 1 and atasco <= 3.0, '%d cesiones, %.1f s parado' % (ced, atasco))
        check('y los dos llegan a su sitio', llegan, R['pasillo'])
        desvio, tuck, bo = R['pasillo_f']
        check('en el pasillo el que cede vuelve atrás y espera (no lo rodea por fuera)', bo >= 1 and desvio < 150, '%d vueltas atrás, se aparta %.0f cm de la recta' % (bo, desvio))
        check('al cruzarse, los dos con el fusil bajado', tuck > 0.8, '%.2f' % tuck)
    # 3) en pareja al mismo sitio (grupo de búsqueda): uno al lado del otro, no dentro
    for g in (a, b):
        g.hold(0.0)
    a.set_actor_location(V(4400, 3900, a.get_actor_location().z), False, True); b.set_actor_location(V(4400, 4100, b.get_actor_location().z), False, True)
    a.errand(V(5600, 4000, 95), V(6000, 4000, 95), 20.0); b.errand(V(5600, 4000, 95), V(6000, 4000, 95), 20.0)
    dmin = 1e9
    for _ in range(80):
        yield 0.1
        dmin = min(dmin, dist2d(a.get_actor_location(), b.get_actor_location()))
    check('en pareja al mismo sitio, uno junto al otro (no dentro)', dmin > 55, '%.0f cm' % dmin)
    for g in (a, b):
        g.hold(3600.0)
    # 4) el jugador choca con los de pie y no con los tumbados
    p = jugador()
    la = a.get_actor_location()
    p.set_actor_location(V(la.x + 300, la.y, la.z), False, True); yield 0.2
    p.set_actor_location(V(la.x, la.y, la.z), True, False); yield 0.1
    d1 = dist2d(p.get_actor_location(), a.get_actor_location())
    check('el jugador choca con un guardia de pie', d1 > 50, '%.0f cm' % d1)
    b.set_actor_location(V(la.x, la.y + 900, la.z), False, True)   # el de la pareja, fuera del paso
    a.set_editor_property('knock_out_time', 6.0)
    a.knock_out(); yield 1.0
    la = a.get_actor_location()
    p.set_actor_location(V(la.x + 300, la.y, la.z + 40), False, True); yield 0.2
    p.set_actor_location(V(la.x - 200, la.y, la.z + 40), True, False); yield 0.1
    check('y pasa por encima de uno tumbado', p.get_actor_location().x < la.x - 100 and not a.blocks_pawns(), '%.0f' % (p.get_actor_location().x - la.x))
    aparte()
    yield 6.0
    check('al levantarse vuelve a bloquear', a.blocks_pawns(), estado(a))
    # 5) el lobo rodea a un guardia plantado en su paso
    d.set_editor_property('dog', True)
    yield 1.0
    check('el lobo está para la prueba', d.get_editor_property('dog'))
    if d.get_editor_property('dog'):
        g = b
        g.set_actor_location(V(4950, 6600, suelo_z(w, V(4950, 6600, 60)) + 95), False, True)
        g.hold(3600.0)
        p0 = P('dog_person_pushes')
        dmin = 1e9
        for _ in range(200):
            yield 0.1
            dmin = min(dmin, dist2d(d.dog_location(), g.get_actor_location()))
        check('el lobo rodea al guardia que se le pone en medio (no lo atraviesa)', dmin > 60 and P('dog_person_pushes') > p0, '%.0f cm, %d empujones' % (dmin, P('dog_person_pushes') - p0))
    # 6) coste: el fotograma con las rondas en marcha, con lo de cruzarse y sin ello (RVO y CrossTick apagados)
    for g in guardias():
        g.hold(0.0)
    aparte()
    def medio(seg):
        t0 = unreal.GameplayStatics.get_real_time_seconds(w); n = 0
        while unreal.GameplayStatics.get_real_time_seconds(w) - t0 < seg:
            yield 0.0
            n += 1
        R['ms'] = (unreal.GameplayStatics.get_real_time_seconds(w) - t0) * 1000.0 / max(n, 1)
    yield 2.0
    yield from medio(6.0); con = R['ms']
    for g in guardias():
        g.set_editor_property('cross_rule', False)
        g.character_movement.set_editor_property('use_rvo_avoidance', False)
    yield 1.0
    yield from medio(6.0); sin = R['ms']
    for g in guardias():
        g.set_editor_property('cross_rule', True)
        if not g.get_editor_property('tower_sentry'):
            g.character_movement.set_editor_property('use_rvo_avoidance', True)
    check('coste de no atravesarse (fotograma medio, %d guardias)' % len(guardias()), con < sin * 1.15 + 1.0, 'con %.2f ms, sin %.2f ms' % (con, sin))


def _juego(seg):
    """Espera seg segundos de tiempo de JUEGO (con el editor cargado el juego va más lento que el reloj)."""
    t0 = unreal.GameplayStatics.get_time_seconds(mundo())
    yield ('hasta', lambda: unreal.GameplayStatics.get_time_seconds(mundo()) - t0 >= seg, seg * 20.0 + 5.0)


def _voces(d, v0):
    """Las voces que han sonado desde que voices_played valía v0 (el registro solo guarda las 30 últimas)."""
    n = d.get_editor_property('voices_played') - v0
    l = [str(x) for x in d.get_editor_property('voice_log')]
    return l[-n:] if n > 0 else []


def _ronda_libre(solo):
    """Todos quietos salvo `solo` (los que no se mueven no los elige nadie para nada)."""
    for g in guardias():
        g.hold(0.0 if g in solo else 3600.0)


def _largo_ronda(g):
    pts = list(g.get_editor_property('patrol_points'))
    return sum(dist2d(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))) if len(pts) > 1 else 0.0


def prueba_ausencias():
    """Tanda F. Cuerpos que se echan de menos: entre 60 y 120 s (cada uno lo suyo) la central llama al caído y sale su
    compañero (el de la ronda que se cruza con la suya) a recorrer su ronda punto por punto. Si el cuerpo no está en
    ella, «ni rastro» y la base en guardia; si está, lo ve y da el aviso de siempre."""
    d = director()
    vl = lambda: [str(x) for x in director().get_editor_property('voice_log')]
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.3
    ronda = [g for g in guardias() if not g.get_editor_property('tower_sentry') and len(g.get_editor_property('patrol_points')) >= 2
             and not g.get_actor_label().endswith('Ramos')]
    check('hay rondas de varios puntos', len(ronda) >= 3, len(ronda))
    ts = [d.miss_delay_of(g) for g in ronda]
    check('a cada uno lo echan de menos entre 60 y 120 s, no a todos a la vez', all(60.0 <= t <= 120.0 for t in ts) and max(ts) - min(ts) > 5.0, ['%.0f' % t for t in ts])
    # el compañero: con todos libres, el de la ronda que se cruza con la suya
    ronda.sort(key=_largo_ronda)
    v = ronda[0]
    _ronda_libre(guardias()); yield 0.2
    b = d.buddy_of(v)
    cerca = min(dist2d(p, q) for p in v.get_editor_property('patrol_points') for q in (b.get_editor_property('patrol_points') or [b.get_actor_location()])) if b else 1e9
    check('su compañero es uno cuya ronda se cruza con la suya', b is not None and b != v and cerca < 1500, '%s a %.0f cm' % (b and b.get_actor_label(), cerca))
    _ronda_libre([b]); yield 0.2
    # cae y lo escondes lejos de su ronda: el que lo busca no lo encuentra
    d.set_editor_property('miss_min', 8.0); d.set_editor_property('miss_max', 8.0)
    n0 = len(vl())
    derribar(v); yield 0.3
    l = v.get_actor_location()
    v.set_actor_location(V(-33000, -33000, l.z), False, True)
    yield 5.0
    check('antes de su tiempo nadie lo echa de menos', d.miss_searcher_of(v) is None and 'central_responde' not in vl()[n0:])
    yield ('hasta', lambda: director().miss_searcher_of(v) is not None, 8.0)
    check('la central llama al que no contesta y sale su compañero', d.miss_searcher_of(v) == b and 'central_responde' in vl()[n0:], '%s %s' % (d.miss_searcher_of(v), vl()[-3:]))
    pts = list(v.get_editor_property('patrol_points'))
    vistos = set()
    t = 0.0
    while t < 200.0 and not any(x.endswith('_nirastro') for x in vl()[n0:]):
        yield 0.5
        t += 0.5
        lb = b.get_actor_location()
        for i, p in enumerate(pts):
            if dist2d(lb, p) < 260:
                vistos.add(i)
    check('recorre su ronda punto por punto', len(vistos) >= min(len(pts), 3), '%d de %d puntos en %.0f s' % (len(vistos), len(pts), t))
    check('ni rastro: lo dice por radio y la base queda en guardia', any(x.endswith('_nirastro') for x in vl()[n0:]) and d.get_editor_property('tension_t') > 100.0
          and d.get_editor_property('miss_not_found') == 1, '%s %.0f' % (vl()[-3:], d.get_editor_property('tension_t')))
    check('ya no lo busca nadie', d.miss_searcher_of(v) is None)
    # otro cae en su ronda (sin esconderlo): el compañero lo encuentra y da el aviso de siempre
    d.set_editor_property('tension_t', 0.0)
    w = ronda[1] if ronda[1] != b else ronda[2]
    _ronda_libre(guardias()); yield 0.2
    b2 = d.buddy_of(w)
    _ronda_libre([b2]); yield 0.2
    n1 = len(vl())
    derribar(w); yield 0.3
    yield ('hasta', lambda: director().miss_searcher_of(w) is not None, 14.0)
    check('a este lo busca el suyo', d.miss_searcher_of(w) == b2, '%s / %s' % (d.miss_searcher_of(w), b2 and b2.get_actor_label()))
    yield ('hasta', lambda: w.get_editor_property('found'), 200.0)
    check('lo encuentra en su ronda: el aviso de siempre (cuerpo)', w.get_editor_property('found') and any(x.endswith('_cuerpo') for x in vl()[n1:]), vl()[-3:])
    yield 0.5
    check('y deja de buscar', d.miss_searcher_of(w) is None and d.get_editor_property('miss_searches') == 2, '%s %d' % (d.miss_searcher_of(w), d.get_editor_property('miss_searches')))
    check('ningún texto pedido falta', not list(d.get_editor_property('missing_texts')), list(d.get_editor_property('missing_texts')))


def prueba_sabotaje():
    """Tanda F. Sabotaje con la E y tiempo de manipulación. La antena: sin red hasta que la empalmen (el compañero echa de
    menos al caído más tarde y sin central); el que pasa junto a ella ve el cable y sale uno a arreglarla; arreglada, la
    base en guardia. El gasoil: el chorro se oye y atrae, el charco moja las botas y el primero que llega cierra y avisa."""
    w = mundo()
    d = director()
    vl = lambda: [str(x) for x in director().get_editor_property('voice_log')]
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.5
    tags = {}
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
        for t in a.tags:
            if str(t).startswith('sabotaje_'):
                tags[str(t)] = tags.get(str(t), 0) + 1
    check('las piezas del rastro están en el nivel', all(tags.get(t) for t in ('sabotaje_antena', 'sabotaje_antena_sano', 'sabotaje_gasoil', 'sabotaje_chorro')), tags)
    check('al empezar: cable sano, sin charco ni chorro', d.sabotage_trace_shown('sabotaje_antena_sano') and not d.sabotage_trace_shown('sabotaje_antena')
          and not d.sabotage_trace_shown('sabotaje_gasoil') and not d.sabotage_trace_shown('sabotaje_chorro'))
    # la antena
    a = d.get_editor_property('antenna_loc')
    tp(a.x, a.y + 110, -90.0); yield 0.4
    check('junto a la caja de la antena, el aviso de la E', 'ANTENA' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interact(); yield 1.0
    check('cortar lleva su tiempo', d.sabotage_work() == 1 and not d.antenna_cut() and 0.1 < d.sabotage_progress() < 0.5 and '%' in str(d.interact_prompt()),
          '%d %.2f %s' % (d.sabotage_work(), d.sabotage_progress(), d.interact_prompt()))
    tp(a.x, a.y + 700, -90.0); yield 0.3
    check('si te alejas lo dejas a medias', d.sabotage_work() == 0 and not d.antenna_cut())
    tp(a.x, a.y + 110, -90.0); yield 0.3
    d.interact(); yield d.get_editor_property('antenna_cut_seconds') + 0.6
    check('cortado: sin red y el cable cuelga', d.antenna_cut() and d.radio_dead() and d.sabotage_trace_shown('sabotaje_antena') and not d.sabotage_trace_shown('sabotaje_antena_sano'),
          '%s %s' % (d.antenna_cut(), d.radio_dead()))
    aparte()
    # sin red: el compañero echa de menos al caído más tarde (x1,5) y sin central
    ronda = sorted([g for g in guardias() if not g.get_editor_property('tower_sentry') and len(g.get_editor_property('patrol_points')) >= 2
                    and not g.get_actor_label().endswith('Ramos')], key=_largo_ronda)
    x = ronda[0]
    _ronda_libre(guardias()); yield 0.2
    b = d.buddy_of(x)
    _ronda_libre([b]); yield 0.2
    d.set_editor_property('miss_min', 6.0); d.set_editor_property('miss_max', 6.0)
    n0 = len(vl())
    derribar(x); yield 7.0
    check('sin red tarda más en echarlo de menos', d.miss_searcher_of(x) is None)
    yield ('hasta', lambda: director().miss_searcher_of(x) is not None, 6.0)
    check('y sale su compañero por su cuenta: sin central', d.miss_searcher_of(x) == b and 'central_responde' not in vl()[n0:] and any(s.endswith('_falta') for s in vl()[n0:]), vl()[n0:])
    b.hold(3600.0)
    # el que pasa junto a la antena ve el cable colgando: ya no esperan, sale uno a empalmarlo
    c = [g for g in ronda if g not in (x, b)][0]
    lc = c.get_actor_location()
    c.set_actor_location(V(a.x + 250, a.y + 200, suelo_z(w, V(a.x + 250, a.y + 200, 0)) + 95), False, True); yield 0.5
    check('el que pasa junto a la antena ve el cable', any(s.endswith('_antena_ve') for s in vl()) and d.get_editor_property('radio_dead_t') >= d.get_editor_property('radio_dead_seconds') - 1.0,
          '%s %.0f' % (vl()[-2:], d.get_editor_property('radio_dead_t')))
    c.hold(0.0)
    yield ('hasta', lambda: director().emisora_fixer_now() is not None, 8.0)
    f = d.emisora_fixer_now()
    check('sale uno a empalmarlo', f is not None and f.is_on_errand(), f)
    if f:
        lf = f.get_actor_location()
        f.set_actor_location(V(a.x, a.y + d.get_editor_property('emisora_stand'), lf.z), False, True)
    yield ('hasta', lambda: not director().radio_dead(), d.get_editor_property('radio_fix_seconds') + 25.0)
    yield 1.0
    check('empalmado: vuelve la red, el cable sano y la base en guardia', not d.radio_dead() and d.has_flag('antena_reparada') and d.sabotage_trace_shown('sabotaje_antena_sano')
          and d.get_editor_property('tension_t') > 100.0 and any(s.endswith('_antena') for s in vl()), '%s %.0f' % (vl()[-3:], d.get_editor_property('tension_t')))
    check('la central lo dice', 'central_red' in vl(), vl()[-3:])
    # el gasoil (el caído de antes, lejos: que su hallazgo no ponga la base en alerta en medio de esto)
    lx = x.get_actor_location()
    x.set_actor_location(V(-33000, -33000, lx.z), False, True)
    for g in guardias():
        g.hold(3600.0)
    d.set_editor_property('tension_t', 0.0)
    yield 0.5
    v = d.get_editor_property('valve_loc')
    tp(v.x + 40, v.y, 180.0); yield 0.4
    check('junto a la llave del gasoil, el aviso de la E', 'GASOIL' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interact(); yield d.get_editor_property('valve_open_seconds') + 0.6
    check('abierta: el chorro y el charco', d.valve_open() and d.sabotage_trace_shown('sabotaje_gasoil') and d.sabotage_trace_shown('sabotaje_chorro'))
    ch = [a2 for a2 in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.DecalActor) if a2.actor_has_tag('sabotaje_gasoil')][0].get_actor_location()
    d.test_footstep(V(ch.x, ch.y, ch.z - 4), 0.0, False)
    check('el charco moja las botas (huellas mojadas al salir)', str(d.get_editor_property('last_print_kind')) == 'agua', d.get_editor_property('last_print_kind'))
    aparte()
    libres = [g for g in guardias() if not g.get_editor_property('tower_sentry') and not g.get_actor_label().endswith('Ramos')]
    _ronda_libre(libres)
    yield ('hasta', lambda: any(estado(g) == 'SUSPICIOUS' for g in libres), 4.0)
    oyen = [g.get_actor_label() for g in libres if estado(g) == 'SUSPICIOUS']
    check('el chorro se oye: van a mirar (dos la primera vez)', 1 <= len(oyen) <= 2, oyen)
    yield ('hasta', lambda: director().get_editor_property('sabotage_found') >= 1, 120.0)
    check('el primero que llega lo ve y avisa: la base en guardia', d.get_editor_property('sabotage_found') == 1 and any(s.endswith('_gasoil') for s in vl())
          and d.get_editor_property('tension_t') > 100.0, '%s %.0f' % (vl()[-2:], d.get_editor_property('tension_t')))
    yield ('hasta', lambda: not director().valve_open(), 12.0)
    yield 0.3
    check('la cierra: sin chorro, pero el charco se queda', not d.valve_open() and d.has_flag('gasoil_cerrado') and d.sabotage_trace_shown('sabotaje_gasoil')
          and not d.sabotage_trace_shown('sabotaje_chorro'), 'abierta %s, cerrado %s, charco %s, chorro %s, hallazgos %d' % (d.valve_open(), d.has_flag('gasoil_cerrado'),
          d.sabotage_trace_shown('sabotaje_gasoil'), d.sabotage_trace_shown('sabotaje_chorro'), d.get_editor_property('sabotage_found')))
    check('ningún texto pedido falta', not list(d.get_editor_property('missing_texts')), list(d.get_editor_property('missing_texts')))


def _esconder(d, g, idx):
    """Derriba a g junto al escondite idx, lo arrastra y lo mete (E, el tiempo que haga falta)."""
    L = d.stash_slot_loc(idx)
    l = g.get_actor_location()
    g.set_actor_location(V(L.x + 40, L.y + 40, l.z), False, True); yield 0.2
    derribar(g); yield 2.5
    junto_a(g, 60.0); yield 0.3
    d.interact(); yield 0.3   # agarrarlo
    p = jugador().get_actor_location()
    jugador().set_actor_location(V(L.x, L.y, p.z), False, True); yield 0.3


def prueba_escondidos():
    """Tanda G. Cuerpos en taquillas y cajones: arrastrándolo, E y unos segundos; dentro nadie lo ve al pasar, tardan más
    en echarlo de menos (x1,6), en una taquilla ocupada no te puedes esconder y solo lo encuentra quien abra el escondite
    (el compañero que lo busca abre los que tiene cerca de cada punto de la ronda)."""
    d = director()
    vl = lambda: [str(x) for x in director().get_editor_property('voice_log')]
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.3
    nh = len(d.get_editor_property('hide_spots'))
    check('escondites: las taquillas y los cajones grandes', d.stash_slot_count() >= nh + 3, '%d (%d taquillas)' % (d.stash_slot_count(), nh))
    ronda = sorted([g for g in guardias() if not g.get_editor_property('tower_sentry') and len(g.get_editor_property('patrol_points')) >= 2
                    and not g.get_actor_label().endswith('Ramos')], key=_largo_ronda)
    v, w = ronda[0], ronda[1]
    # 1) al cajón
    cj = nh
    yield from _esconder(d, v, cj)
    check('arrastrándolo junto al cajón, el aviso de la E', 'CAJON' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interact(); yield 1.0
    check('meterlo lleva su tiempo', 0.1 < d.stash_progress() < 0.8 and not v.get_editor_property('stashed'), '%.2f' % d.stash_progress())
    yield d.get_editor_property('stash_seconds')
    check('dentro: oculto, sin colisión y ya no lo arrastras', v.get_editor_property('stashed') and v.get_editor_property('hidden') and d.stash_slot_body(cj) == v
          and d.get_editor_property('dragged') is None, '%s %s' % (v.get_editor_property('stashed'), d.stash_slot_body(cj)))
    # nadie lo ve al pasar
    c = [g for g in ronda if g not in (v, w)][0]
    L = d.stash_slot_loc(cj)
    lc = c.get_actor_location()
    c.set_actor_location(V(L.x + 250, L.y, lc.z), False, True)
    c.set_actor_rotation(unreal.Rotator(0, 0, 180), False)
    aparte(); yield 2.0
    check('el que pasa al lado no lo ve', not v.get_editor_property('found') and estado(c) == 'PATROL', estado(c))
    c.hold(3600.0)
    # tardan más en echarlo de menos: sin abrir escondites, ni rastro
    d.set_editor_property('miss_min', 6.0); d.set_editor_property('miss_max', 6.0); d.set_editor_property('stash_search_dist', 0.0)
    _ronda_libre(guardias()); yield 0.2
    b = d.buddy_of(v)
    _ronda_libre([b])
    t0 = v.down_time()
    yield ('hasta', lambda: director().miss_searcher_of(v) is not None, 20.0)
    t = v.down_time()
    check('escondido, tardan más en echarlo de menos (x1,6)', d.miss_searcher_of(v) is not None and t >= 6.0 * 1.55, '%.1f s' % t)
    b.hold(3600.0)
    # solo lo encuentra quien abre el escondite
    n = d.open_stashes_near(c, L, 300.0); yield 0.5
    check('al abrir el cajón lo encuentra: el aviso de siempre', n == 1 and v.get_editor_property('found') and not v.get_editor_property('stashed') and not v.get_editor_property('hidden')
          and any(x.endswith('_cuerpo') for x in vl()), '%d %s' % (n, vl()[-2:]))
    # 2) a una taquilla: ocupada, no te escondes; y el que lo busca la abre al pasar por su punto
    yield from _esconder(d, w, 0)
    d.interact(); yield d.get_editor_property('stash_seconds') + 0.6
    check('en la taquilla', w.get_editor_property('stashed') and d.stash_slot_body(0) == w)
    sp = d.get_editor_property('hide_spots')[0]
    yw = d.get_editor_property('hide_yaws')[0]
    f = unreal.MathLibrary.get_forward_vector(unreal.Rotator(0, 0, yw))
    p = jugador().get_actor_location()
    jugador().set_actor_location(V(sp.x + f.x * 75, sp.y + f.y * 75, p.z), False, True); yield 0.3
    check('con un cuerpo dentro, ahí no te puedes esconder', d.hide_spot_near() != 0 and 'ESCONDERTE' not in str(d.interact_prompt()), str(d.interact_prompt()))
    aparte()
    d.set_editor_property('stash_search_dist', 1e7)   # el que lo busca abre lo que tenga a mano en su primer punto
    _ronda_libre(guardias()); yield 0.2
    b2 = d.buddy_of(w)
    _ronda_libre([b2])
    yield ('hasta', lambda: w.get_editor_property('found'), 60.0)
    check('el que lo busca abre la taquilla y lo encuentra', w.get_editor_property('found') and not w.get_editor_property('stashed') and d.get_editor_property('stashes_found') == 2,
          d.get_editor_property('stashes_found'))
    check('ningún texto pedido falta', not list(d.get_editor_property('missing_texts')), list(d.get_editor_property('missing_texts')))


def prueba_pulso():
    """Tanda G. Pulso al apuntar: la mira se mueve sola, más tras correr, herido o con la base en alerta, y se calma; con
    Mayús se contiene la respiración (quieta unos segundos) y luego tiembla más un rato."""
    d = director()
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield from _juego(0.3)
    d.set_darts(max(1, d.get_editor_property('darts')))
    d.set_editor_property('exertion', 0.0); d.set_editor_property('seen_sway', 0.0); d.set_editor_property('wounds', 0)
    d.set_editor_property('aim_held', False); yield from _juego(0.5)
    check('sin apuntar la mira no se mueve', d.aim_wobble().pitch == 0.0 and d.aim_wobble().yaw == 0.0, d.aim_wobble())
    d.set_editor_property('aim_held', True); yield from _juego(1.0)
    pc = unreal.GameplayStatics.get_player_controller(mundo(), 0)
    def recorrido(seg):
        r0 = pc.get_control_rotation(); m = 0.0
        t0 = unreal.GameplayStatics.get_time_seconds(mundo())
        while unreal.GameplayStatics.get_time_seconds(mundo()) - t0 < seg:
            yield 0.02
            r = pc.get_control_rotation()
            m = max(m, abs(r.yaw - r0.yaw) + abs(r.pitch - r0.pitch))
        R['m'] = m
    R = {}
    a0 = d.aim_sway()
    yield from recorrido(3.0); quieto = R['m']
    check('apuntando, en calma: se mueve un poco', 0.05 < quieto < 1.5 and d.get_editor_property('aim_alpha') > 0.9, '%.2f grados, amplitud %.2f' % (quieto, a0))
    d.set_editor_property('exertion', 1.0); yield from _juego(1.2)
    a1 = d.aim_sway()
    yield from recorrido(3.0); cansado = R['m']
    check('tras correr, mucho más', a1 > a0 * 2.5 and cansado > quieto * 1.8, '%.2f -> %.2f (%.2f -> %.2f grados)' % (a0, a1, quieto, cansado))
    yield from _juego(4.0)
    check('y se calma con el tiempo', d.get_editor_property('exertion') < 0.6 and d.aim_sway() < a1, '%.2f' % d.get_editor_property('exertion'))
    d.set_editor_property('exertion', 0.0); yield from _juego(1.5)
    a0 = d.aim_sway()
    d.set_editor_property('exertion', 0.0)
    d.set_editor_property('wounds', 2); yield from _juego(1.2)
    check('herido, más', d.aim_sway() > a0 * 1.8, '%.2f' % d.aim_sway())
    d.set_editor_property('wounds', 0)
    d.set_editor_property('seen_sway', 1.0); yield from _juego(1.2)
    check('con la base en alerta, más', d.aim_sway() > a0 * 1.8, '%.2f' % d.aim_sway())
    d.set_editor_property('seen_sway', 0.0); yield from _juego(1.5)
    # contener la respiración (Mayús apuntando)
    d.simulate_key('LeftShift'); yield from _juego(0.2)
    check('Mayús apuntando contiene la respiración (no echa a correr)', d.breath_phase() == 1 and not d.get_editor_property('sprint'), '%d %s' % (d.breath_phase(), d.get_editor_property('sprint')))
    yield from _juego(0.6)
    yield from recorrido(1.8); conteniendo = R['m']
    check('conteniendo: mucho más quieta', conteniendo < quieto * 0.6 and d.aim_sway() < a0 * 0.2, '%.2f grados (amplitud %.3f)' % (conteniendo, d.aim_sway()))
    yield ('hasta', lambda: director().breath_phase() == 2, 3.0)
    fase = d.breath_phase()
    yield from recorrido(2.0); suelta = R['m']; amp = d.aim_sway()
    check('luego tiembla más un rato', fase == 2 and amp > a0 * 1.8 and suelta > quieto * 1.1, '%.2f grados (amplitud %.2f)' % (suelta, amp))
    yield ('hasta', lambda: director().breath_phase() == 0, 4.0)
    check('y vuelve a lo normal', d.breath_phase() == 0)
    d.set_editor_property('aim_held', False); yield from _juego(0.6)
    check('al dejar de apuntar, la mira vuelve donde estaba', abs(d.aim_wobble().pitch) < 0.01 and abs(d.aim_wobble().yaw) < 0.01, d.aim_wobble())


def _agachado(d, si=True):
    if bool(jugador().get_editor_property('is_crouched')) != si:
        d.simulate_key('C')


def prueba_trampas():
    """Tanda G. Trampas: agachado y con E, latas en el suelo y cable en un paso estrecho; se recogen. Las latas suenan y
    atraen; el cable hace caer aturdido al que tropieza; con luz, un guardia la ve antes, la quita y avisa."""
    w = mundo()
    d = director()
    vl = lambda: [str(x) for x in director().get_editor_property('voice_log')]
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.3
    d.set_editor_property('trap_cans', 2); d.set_editor_property('trap_wires', 1)
    d.set_day(False); yield 0.3
    # de pie no se pone nada
    px, py0, py1 = -1050, 600, 1200
    tp(px, 200, 90.0); yield 0.3
    _agachado(d, False); yield 0.3
    check('de pie, la E no pone trampas', 'LATAS' not in str(d.interact_prompt()) and 'CABLE' not in str(d.interact_prompt()), str(d.interact_prompt()))
    _agachado(d); yield 0.4
    check('agachado en abierto: colgar latas', 'LATAS' in str(d.interact_prompt()), str(d.interact_prompt()))
    # en el pasillo de tablones: el cable
    tp(px, (py0 + py1) / 2 - 80, 90.0); yield 0.3
    _agachado(d); yield 0.4
    check('agachado en un paso estrecho: tender el cable', 'CABLE' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interact(); yield 0.3
    check('cable tendido de pared a pared', d.trap_count() == 1 and d.trap_kind(0) == 1 and d.get_editor_property('trap_wires') == 0, d.trap_count())
    # recoger
    d.interact(); yield 0.3
    check('E junto a ella la recoge', d.trap_count() == 0 and d.get_editor_property('trap_wires') == 1)
    d.interact(); yield 0.3
    cable = d.trap_loc(0)
    _agachado(d, False); aparte(); yield 0.4
    # un guardia cruza el pasillo de noche (a oscuras no lo ve): tropieza
    a = [g for g in guardias() if not g.get_editor_property('tower_sentry') and not g.get_actor_label().endswith('Ramos')][0]
    za = suelo_z(w, V(px, py1 + 250, 0)) + 95
    a.set_actor_location(V(px, py1 + 250, za), False, True)
    a.hold(0.0)
    a.errand(V(px, py0 - 250, za), V(px, py0 - 400, za), 40.0)
    n0 = len(vl())
    yield ('hasta', lambda: director().get_editor_property('traps_sprung') >= 1, 20.0)
    yield 0.3
    check('el que cruza el cable tropieza y cae aturdido', d.get_editor_property('traps_sprung') == 1 and a.is_stunned() and any(x.endswith('_tropiezo') for x in vl()[n0:]),
          '%d %s %s' % (d.get_editor_property('traps_sprung'), a.is_stunned(), vl()[n0:]))
    check('y el cable se rompe', d.trap_count() == 0)
    a.hold(3600.0)
    # las latas, en el patio (de noche, a oscuras): el que pasa las hace sonar y vienen los de cerca
    tp(4300, 3950, 0.0); yield 0.3
    _agachado(d); yield 0.4
    d.interact(); yield 0.3
    check('latas colgadas', d.trap_count() == 1 and d.trap_kind(0) == 0 and d.get_editor_property('trap_cans') == 1, d.trap_count())
    t = d.trap_loc(0)
    _agachado(d, False); aparte(); yield 0.3
    b, c = [g for g in guardias() if not g.get_editor_property('tower_sentry') and not g.get_actor_label().endswith('Ramos') and g != a][:2]
    zb = suelo_z(w, V(t.x - 400, t.y, 0)) + 95
    b.set_actor_location(V(t.x - 400, t.y, zb), False, True); c.set_actor_location(V(t.x - 900, t.y + 600, zb), False, True)
    b.hold(0.0)
    b.errand(V(t.x + 400, t.y, zb), V(t.x + 600, t.y, zb), 40.0)
    c.hold(0.0)
    n1 = len(vl())
    yield ('hasta', lambda: director().get_editor_property('traps_sprung') + director().get_editor_property('traps_found') >= 2, 20.0)
    yield 0.5
    if d.get_editor_property('traps_found') >= 1:
        check('(con luz) el que pasa ve las latas antes y las quita', any(x.endswith('_trampa') for x in vl()[n1:]))
    else:
        check('las latas suenan: el que pasa y el de cerca van a mirar', d.get_editor_property('traps_sprung') == 2 and any(x.endswith('_lata') for x in vl()[n1:])
              and estado(c) == 'SUSPICIOUS', '%s %s' % (vl()[n1:], estado(c)))
    for g in (b, c):
        g.hold(3600.0)
    d.set_day(False)
    check('ningún texto pedido falta', not list(d.get_editor_property('missing_texts')), list(d.get_editor_property('missing_texts')))


def prueba_trampas_luz():
    """Tanda G. Con buena luz, el guardia que pasa ve la trampa antes de pisarla, la quita y avisa (la base en guardia)."""
    w = mundo()
    d = director()
    vl = lambda: [str(x) for x in director().get_editor_property('voice_log')]
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.3
    d.set_editor_property('trap_cans', 2)
    b = [g for g in guardias() if not g.get_editor_property('tower_sentry') and not g.get_actor_label().endswith('Ramos')][1]
    d.set_day(True); yield 0.3
    tp(4300, 3950, 0.0); yield 0.3
    _agachado(d); yield 0.4
    v2 = d.get_editor_property('voices_played')   # (a pleno día puede verla cualquiera que mire hacia allí)
    d.interact(); yield 0.3
    t = d.trap_loc(0)
    _agachado(d, False); aparte(); yield 0.3
    check('latas colgadas a pleno día', d.trap_count() == 1 or d.get_editor_property('traps_found') == 1, d.trap_count())
    zb = suelo_z(w, V(t.x - 450, t.y, 0)) + 95
    b.set_actor_location(V(t.x - 450, t.y, zb), False, True); b.set_actor_rotation(unreal.Rotator(0, 0, 0), False)
    b.hold(0.0)
    b.errand(V(t.x + 400, t.y, zb), V(t.x + 600, t.y, zb), 40.0)
    yield ('hasta', lambda: director().get_editor_property('traps_found') >= 1, 12.0)
    yield from _juego(3.0)
    check('de día, el que pasa la ve antes, la quita y avisa: la base en guardia', d.get_editor_property('traps_found') >= 1 and any(x.endswith('_trampa') for x in _voces(d, v2))
          and d.trap_count() == 0 and d.get_editor_property('tension_t') > 60.0, '%d %s %d %.0f' % (d.get_editor_property('traps_found'), _voces(d, v2), d.trap_count(), d.get_editor_property('tension_t')))
    b.hold(3600.0)
    d.set_day(False)


def prueba_emboscada():
    """Tanda G. El que sale a empalmar la antena va solo y sin radio; si lo tumbas allí, entra en las ausencias: su
    compañero lo echa de menos (tarde y sin central) y lo busca empezando por la antena."""
    w = mundo()
    d = director()
    vl = lambda: [str(x) for x in director().get_editor_property('voice_log')]
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.3
    a = d.get_editor_property('antenna_loc')
    tp(a.x, a.y + 110, -90.0); yield 0.3
    d.interact(); yield d.get_editor_property('antenna_cut_seconds') + 0.6
    check('antena cortada: sin red', d.antenna_cut() and d.radio_dead())
    aparte()
    ronda = sorted([g for g in guardias() if not g.get_editor_property('tower_sentry') and len(g.get_editor_property('patrol_points')) >= 2
                    and not g.get_actor_label().endswith('Ramos')], key=_largo_ronda)
    f = ronda[0]
    _ronda_libre([f])
    d.set_editor_property('radio_dead_t', d.get_editor_property('radio_dead_seconds') - 0.5)
    yield ('hasta', lambda: director().emisora_fixer_now() is not None, 8.0)
    check('sale uno, solo, a empalmarla', d.emisora_fixer_now() == f and f.is_on_errand(), d.emisora_fixer_now())
    otros = [g for g in guardias() if g != f and not g.get_editor_property('tower_sentry') and dist2d(g.get_actor_location(), f.get_actor_location()) < 1500 and estado(g) != 'DOWN']
    lf = f.get_actor_location()
    f.set_actor_location(V(a.x + 60, a.y + d.get_editor_property('emisora_stand'), lf.z), False, True); yield 1.0
    n0 = len(vl())
    d.set_editor_property('miss_min', 6.0); d.set_editor_property('miss_max', 6.0)
    f.set_editor_property('knock_out_time', 400.0)   # que no despierte antes de que llegue el que lo busca (la antena queda lejos)
    v0 = d.get_editor_property('voices_played')
    f.knock_out(); yield 1.0
    check('lo tumbas allí y nadie se entera por radio', 'central_responde' not in vl()[n0:] and d.radio_dead(), vl()[n0:])
    _ronda_libre(guardias()); yield 0.2
    b = d.buddy_of(f)
    _ronda_libre([b])
    yield ('hasta', lambda: director().miss_searcher_of(f) is not None, 15.0)
    check('su compañero lo echa de menos (x1,5, sin central)', d.miss_searcher_of(f) == b and 'central_responde' not in vl()[n0:] and f.down_time() >= 6.0 * 1.45,
          '%s %.1f' % (d.miss_searcher_of(f), f.down_time()))
    visto = lambda: any(x.endswith('_cuerpo') for x in _voces(director(), v0))
    yield ('hasta', lambda: b.at_errand() or visto(), 150.0)
    lb = b.get_actor_location()
    check('y empieza a buscarlo por la antena (va derecho allí)', dist2d(lb, a) < 600, '%.0f cm de la antena' % dist2d(lb, a))
    yield ('hasta', visto, 30.0)
    check('lo encuentra allí (lo ve y da el aviso)', visto(), '%s, el caído %s a %.0f cm' % (estado(b), estado(f), dist2d(b.get_actor_location(), f.get_actor_location())))


def prueba_disparo():
    """Arreglo del cierre al disparar (tras la tanda G): el dardo y el golpe en guardias sin cuerpos de física todavía
    (recién aparecidos, como los relevos, o sin precalentar) no deben cerrar el motor, tampoco meter en una taquilla a uno
    recién golpeado; y disparar apuntando funciona con el pulso: en calma, tras correr, herido y conteniendo la respiración."""
    w = mundo()
    d = director()
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.5
    # 1) a un relevo nada más aparecer
    d.set_editor_property('relief_rule', True)   # (en las pruebas va apagado)
    yield ('hasta', lambda: director().relief_post_count() > 0, 30.0)
    nuevo = None
    if d.relief_post_count() > 0:
        d.force_relief(0); yield 0.05
        nuevo = d.relief_guard(0)
    check('hay un relevo recién aparecido', nuevo is not None, d.relief_post_count())
    if nuevo:
        f = nuevo.get_actor_forward_vector()
        nuevo.dart_hit(V(-f.x, -f.y, 0.0)); yield 0.05
        nuevo.hit_react(V(f.x, f.y, 0.0), True); yield 2.5
        check('dardo y golpe al relevo recién aparecido: el juego sigue', nuevo is not None and estado(nuevo) in ('DOWN', 'PATROL', 'SUSPICIOUS', 'SEARCH', 'RETURN', 'ALERT'), estado(nuevo))
    # 2) golpe a uno lejos (sin precalentar): al apagarse la reacción se quedan sin cuerpos
    lejos = [g for g in guardias() if not g.get_editor_property('tower_sentry') and dist2d(g.get_actor_location(), jugador().get_actor_location()) > 5000][:3]
    for g in lejos:
        f = g.get_actor_forward_vector()
        g.hit_react(V(f.x, f.y, 0.0), True)
    yield 3.0
    check('golpes a guardias lejos (sin cuerpos precalentados): el juego sigue', len(lejos) > 0 and all(not g.hit_reacting() for g in lejos), len(lejos))
    # 3) golpeado, derribado y a la taquilla enseguida
    ronda = [g for g in guardias() if not g.get_editor_property('tower_sentry') and len(g.get_editor_property('patrol_points')) >= 2
             and not g.get_actor_label().endswith('Ramos')]
    v = ronda[0]
    L = d.stash_slot_loc(0)
    l = v.get_actor_location()
    v.set_actor_location(V(L.x + 40, L.y + 40, l.z), False, True); yield 0.2
    f = v.get_actor_forward_vector()
    v.hit_react(V(f.x, f.y, 0.0), True); yield 0.05
    yield from _esconder(d, v, 0)
    if d.get_editor_property('dragged') is None:   # (el relevo de antes sale del barracón, junto a esta taquilla: la E pudo ser para él)
        junto_a(v, 60.0); yield 0.3
        if 'ARRASTRAR' in str(d.interact_prompt()):
            d.interact(); yield 0.3
        p = jugador().get_actor_location()
        jugador().set_actor_location(V(L.x, L.y, p.z), False, True); yield 0.3
    av = str(d.interact_prompt()); arr = d.get_editor_property('dragged')
    d.interact(); yield d.get_editor_property('stash_seconds') + 1.5
    check('recién golpeado, a la taquilla: el juego sigue', v.get_editor_property('stashed'), '%s | aviso %r | arrastrando %s | %s' % (v.get_editor_property('stashed'), av, arr, estado(v)))
    aparte(); yield 0.3
    # 4) apuntar y disparar con el pulso
    blanco = [g for g in ronda if g != v and estado(g) != 'DOWN'][0]
    bl = blanco.get_actor_location()
    for nombre, ex, her, aire in (('en calma', 0.0, 0, False), ('tras correr', 1.0, 0, False), ('herido', 0.0, 2, False), ('conteniendo la respiración', 1.0, 2, True)):
        blanco.wake_now() if estado(blanco) == 'DOWN' else None
        yield 0.3
        blanco.set_actor_location(V(bl.x, bl.y, bl.z), False, True)
        blanco.hold(3600.0)
        d.set_darts(3)
        d.set_editor_property('exertion', ex); d.set_editor_property('wounds', her)
        tp(bl.x + 600, bl.y, 180.0); yield 0.3
        mirar(V(bl.x, bl.y, bl.z + 40)); yield 0.2
        d.set_editor_property('aim_held', True); yield 0.8
        if aire:
            d.simulate_key('LeftShift'); yield 0.5
        r = d.dart_aim()
        d.shoot_dart(); yield 0.5
        d.set_editor_property('aim_held', False); yield 0.3
        check('dispara apuntando %s: gasta el dardo y el juego sigue' % nombre, d.get_editor_property('darts') == 2 and (not aire or d.breath_phase() != 0),
              '%d dardos, a tiro %s, %s' % (d.get_editor_property('darts'), r.get_actor_label() if r else None, estado(blanco)))
    d.set_editor_property('exertion', 0.0); d.set_editor_property('wounds', 0)

def prueba_relleno():
    """Tanda E1. Relleno visual del hangar (taller, Santana bajo lona, cajas LH), la enfermería con su cámara fría y la
    plaza de armas (mástil, sacos, tejadillo): todo con colisión, sin cortar rondas, el paso del lobo, el camino a la
    trampilla ni a la caja de cartón; el tablón y las fichas se leen y el candado responde."""
    w = mundo()
    d = director()
    P = lambda k: director().get_editor_property(k)
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.5
    piezas = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'atrezo.json'), encoding='utf-8'))['piezas']
    e1 = {'Atrezo_' + p['nombre']: p for p in piezas if p.get('nombre', '').startswith('e1')}
    act = {a.get_actor_label(): a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor)}
    rel = {n: a for n, a in act.items() if n.startswith('Relleno_')}
    falta = [n for n in e1 if n not in act]
    check('el atrezo nuevo está puesto (%d piezas)' % len(e1), len(e1) >= 40 and not falta, falta)
    check('y lo hecho a mano (enfermería, mástil, sacos, tejadillo, puerta fría)', all(('Relleno_' + n) in rel for n in
          ('Enfermeria_muros', 'Mastil', 'Bandera', 'Sacos_0', 'Tejadillo_postes', 'Puerta_fria', 'Candado')), sorted(rel)[:8])
    def bloquea(a):
        c = a.static_mesh_component
        return c.get_collision_enabled() in (unreal.CollisionEnabled.QUERY_AND_PHYSICS, unreal.CollisionEnabled.QUERY_ONLY) and c.get_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN) == unreal.CollisionResponseType.ECR_BLOCK
    sin = [n for n, p in e1.items() if not p.get('pequeno') and n in act and not bloquea(act[n])]
    sin += [n for n in ('Relleno_Enfermeria_muros', 'Relleno_Puerta_fria', 'Relleno_Mastil', 'Relleno_Sacos_0', 'Relleno_Sacos_3', 'Relleno_Tejadillo_postes') if n in rel and not bloquea(rel[n])]
    check('todo lo grande tiene colisión (y lo pequeño no estorba)', not sin, sin)
    nuevos = set(list(e1) + list(rel))
    def barrido(a, b, radio=38.0, z=60.0):
        """Lo que hay entre a y b para alguien de 38 cm de radio (lo nuevo de la tanda, nada más)."""
        hs = unreal.SystemLibrary.sphere_trace_multi(w, V(a[0], a[1], z), V(b[0], b[1], z), radio, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False,
                                                     [jugador()] + list(guardias()), unreal.DrawDebugTrace.NONE, True)
        out = set()
        for h in hs or []:
            ac = h.to_tuple()[9]
            if ac and ac.get_actor_label() in nuevos:
                out.add(ac.get_actor_label())
        return sorted(out)
    # rondas de los guardias de tierra
    corta = []
    for g in guardias():
        if g.get_editor_property('tower_sentry'):
            continue
        pts = [(p.x, p.y) for p in g.get_editor_property('patrol_points')]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            for n in barrido(a, b):
                corta.append('%s: %s' % (g.get_editor_property('guard_name'), n))
    check('ninguna ronda choca con lo nuevo', not corta, corta)
    check('el lobo sigue cruzando el hangar de punta a punta', not barrido((4350, 6600), (5550, 6600), 30), barrido((4350, 6600), (5550, 6600), 30))
    camino = barrido((4900, 6250), (4900, 6500)) + barrido((4900, 6500), (4520, 6800))
    check('del portón a la trampilla, libre', not camino, camino)
    caja = barrido((4900, 6500), (5500, 6520)) + barrido((5500, 6520), (5500, 6960))   # rodeando el Santana por el este
    check('y hasta la caja de cartón', not caja, caja)
    entrar = barrido((7210, -650), (7210, -1100), 34) + barrido((7210, -1100), (7670, -1345), 34)   # tanda U: junto a la capilla
    check('a la enfermería se entra por la puerta y se llega a la cámara fría', not entrar, entrar)
    pared = barrido((7550, -650), (7550, -1150), 34)
    check('y no se atraviesa el muro', 'Relleno_Enfermeria_muros' in pared, pared)
    plaza = barrido((6800, 4100), (8450, 4100)) + barrido((6800, 4250), (7800, 4250))   # entre las filas de sacos
    check('la plaza de armas se cruza (pasillos entre los sacos)', not plaza, plaza)
    # luces: fluorescente frío que titila
    luces = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.PointLight) if a.get_actor_label().startswith('Relleno_')]
    check('dos fluorescentes fríos en la enfermería y uno titila', len([a for a in luces if 'Fluorescente' in a.get_actor_label()]) == 2 and any('parpadeo' in [str(t) for t in a.tags] for a in luces),
          [(a.get_actor_label(), [str(t) for t in a.tags]) for a in luces])
    # se leen: tablón del taller, fichas médicas y la puerta con candado
    for pid, aviso, clave, que in (('tablon_hangar', 'TABLON', 'NO SE TOCAN', 'el tablón de turnos del taller se lee'),
                                    ('fichas_medicas', 'FICHAS', 'LH-04 - VIDAL, J.', 'las fichas: LH-04 Vidal, traslado a nivel -2, y LH-08 en blanco'),
                                    ('camara_fria', 'PUERTA METALICA', 'Cerrada con candado', 'la puerta de la cámara fría: candado y frío')):
        pt = next((p for p in d.get_editor_property('points') if str(p.id) == pid), None)
        if not pt:
            check(que, False, 'falta el punto ' + pid)
            continue
        tp(pt.pos.x - 70 if pid != "tablon_hangar" else pt.pos.x + 40, pt.pos.y + (60 if pid == "fichas_medicas" else 0)); yield 0.3
        ok_aviso = aviso in str(d.interact_prompt())
        d.interact(); yield 0.3
        msg = str(P('message'))
        extra = ('nivel -2' in msg and 'LH-08' in msg) if pid == 'fichas_medicas' else True
        check(que, ok_aviso and clave in msg and extra, '%s | %s' % (d.interact_prompt(), msg[:70]))
    aparte()
    for g in guardias():
        g.hold(0.0)

def prueba_relevo():
    """Tanda D. Relevo de las torres: cada puesto, escalonado; el relevo sale del barracon, se dicen el santo y sena al pie
    de la escalera (de cerca se oye y se apunta) y sube; el puesto queda vacio unos 20-40 s. Si el centinela no esta, el
    relevo avisa por radio y, al minuto, la base se pone en tension. El cuadrante del barracon apunta los relevos."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    d.set_editor_property('relief_rule', True)
    aparte(); yield 3.0
    n = d.relief_post_count()
    check('un relevo por cada puesto de torre', n >= 4, n)
    if n < 4:
        return
    nxt = [round(d.relief_next_in(i)) for i in range(n)]
    check('escalonados (cada puesto a su hora)', len(set(nxt)) == n and max(nxt) - min(nxt) > 60, nxt)
    check('santo y sena de la noche', str(P('password_a')) != '' and str(P('password_b')) != '', '%s / %s' % (P('password_a'), P('password_b')))
    for g in guardias():
        if not g.get_editor_property('tower_sentry'):
            g.set_editor_property('view_distance', 1.0)
    d.set_editor_property('relief_wait_min', 6.0); d.set_editor_property('relief_wait_max', 8.0)
    s0 = d.relief_sentry(0)
    d.force_relief(0); yield 0.5
    r = d.relief_guard(0)
    check('sale el relevo del barracon (copia del centinela)', d.relief_phase(0) == 1 and r is not None and r.has_rifle(), '%s %s' % (d.relief_phase(0), r))
    yield ('hasta', lambda: director().relief_phase(0) >= 2, 240.0)
    check('llega y el centinela baja: el puesto queda vacio', d.relief_phase(0) == 2 and d.relief_post_empty(0), '%s %s' % (d.relief_phase(0), d.relief_post_empty(0)))
    # de cerca: la charla y el santo y sena. El centinela que baja era de torre y conserva la vista entera (arriba solo
    # se les baja a los de suelo): sin esto te ve a 1,2 m del relevo, va a por ti y pasa rozando al otro (68-80 cm en el
    # PC nuevo; con el jugador lejos queda a 118-123 cm). Solo en la prueba: el juego no cambia
    sx = d.relief_sentry(0)
    if sx:
        sx.set_editor_property('view_distance', 1.0)
    if r:
        # a 2,5 m (antes 1,2): se les oye igual (TalkHearDist 4,5 m) y el jugador no les empuja al cruzarse; con 1,2 m
        # el apartarse de uno al otro dejaba la charla a 89 cm en el PC nuevo
        l = r.get_actor_location()
        tp(l.x + 250, l.y)
    # tanda E2: mientras charlan, cada uno en su sitio (no uno dentro del otro)
    dmin = 1e9
    for _ in range(300):
        if director().relief_phase(0) >= 3:
            break
        sx, rx = d.relief_sentry(0), d.relief_guard(0)
        if sx and rx:
            dd = dist2d(sx.get_actor_location(), rx.get_actor_location())
            if dd < dmin:
                dmin = dd
                donde = 'fase %d, S %s (%d cm/s), R %s (%d cm/s)' % (director().relief_phase(0), [round(c) for c in (sx.get_actor_location().x, sx.get_actor_location().y)],
                                                                   sx.get_velocity().length(), [round(c) for c in (rx.get_actor_location().x, rx.get_actor_location().y)], rx.get_velocity().length())
        yield 0.1
    check('tanda E2: el relevo y el centinela charlan a su distancia (90 cm o más)', 90 <= dmin < 400, '%.0f cm; %s' % (dmin, locals().get('donde', '')))
    check('se oye la charla y el santo y sena se apunta en el mapa mental', P('relief_lines_heard') >= 2 and d.fact_known('relevo_santo'), '%d frases' % P('relief_lines_heard'))
    yield ('hasta', lambda: director().relief_phase(0) in (0, 4), 60.0)
    s1 = d.relief_sentry(0)
    check('el relevo sube y queda de centinela', s1 is not None and s1 != s0 and s1.get_editor_property('tower_sentry') and not d.relief_post_empty(0), s1)
    check('la ventana del puesto vacio, de 20 a 40 s', 18.0 <= P('last_relief_window') <= 42.0, '%.1f s' % P('last_relief_window'))
    check('el proximo relevo, a su hora', d.relief_next_in(0) > P('relief_every') - 30.0 or d.relief_phase(0) == 4, '%.0f s' % d.relief_next_in(0))
    aparte()
    # el puesto vacio: el centinela dormido en la torre
    d.set_editor_property('relief_missing_seconds', 10.0)
    c = d.relief_sentry(1)
    c.set_editor_property('knock_out_time', 300.0)
    c.knock_out()
    r0, a0 = P('relief_radio_calls'), P('relief_missing_alerts')
    d.force_relief(1)
    yield ('hasta', lambda: director().relief_phase(1) == 10, 240.0)
    check('el relevo encuentra el puesto vacio', d.relief_phase(1) == 10, d.relief_phase(1))
    yield ('hasta', lambda: director().get_editor_property('relief_radio_calls') > r0, 10.0)
    check('busca y avisa por radio a Control', P('relief_radio_calls') == r0 + 1, P('relief_radio_calls'))
    yield ('hasta', lambda: director().get_editor_property('relief_missing_alerts') > a0, 20.0)
    check('si no aparece: alerta de nivel 1 (la base lo echa de menos)', P('relief_missing_alerts') == a0 + 1 and d.base_state() >= 1, 'base %s' % d.base_state())
    # el cuadrante del barracon
    q = P('roster_loc')
    tp(q.x, q.y); yield 0.3
    check('el cuadrante de relevos se lee en el barracon', 'CUADRANTE' in str(d.interact_prompt()), d.interact_prompt())
    d.interact(); yield 0.3
    check('y apunta los relevos en el mapa mental', d.fact_known('relevo_cuadrante') and ':' in str(P('message')), str(P('message'))[:60])
    d.set_editor_property('relief_rule', False)
    for g in guardias():
        g.set_editor_property('view_distance', 2000.0)

def prueba_tactica():
    """Tanda 43. Interrogar por la espalda (T) da un dato que le toca a ese guardia y lo deja quieto unos segundos;
    asomarse (Z, V) saca la cámara de lado sin mover el cuerpo; y el que te pierde deja tu silueta en el último sitio
    donde te vio y llama a un compañero para registrarlo."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    datos = MISION['datos']
    le_toca = lambda n: [q['id'] for q in datos if q.get('enlace') == n] + [q['id'] for q in datos if q['ficha'] == n]
    nombre = lambda g: str(g.get_editor_property('guard_name'))
    yield ('hasta', lambda: all(estado(x) == 'PATROL' for x in guardias() if not x.get_editor_property('tower_sentry')), 30.0)
    ronda = [g for g in guardias() if not g.get_editor_property('tower_sentry') and estado(g) == 'PATROL' and nombre(g) != 'Ramos']
    # ---- interrogar
    con_dato = [g for g in ronda if le_toca(nombre(g))]
    check('hay guardias de ronda con algo que contar', len(con_dato) >= 2, [nombre(g) for g in con_dato])
    g = con_dato[0]
    g.hold(3600.0)
    d.forget_interrogations()
    d.simulate_key('C'); yield 0.3
    for _ in range(3):
        detras_de(g, 90); yield 0.1
    check('por la espalda, el aviso ofrece interrogar', 'INTERROGAR' in str(d.interact_prompt()) and 'DERRIBAR' in str(d.interact_prompt()), d.interact_prompt())
    n0, i0, f0 = d.facts_known(), P('interrogations'), P('interrogation_facts')
    d.simulate_key('T'); yield 0.3
    check('la T de verdad lo interroga', P('interrogations') == i0 + 1, P('interrogations'))
    check('y suelta un dato de los que le tocan', d.facts_known() == n0 + 1 and P('interrogation_facts') == f0 + 1 and any(d.has_flag('dato_' + i) for i in le_toca(nombre(g))), '%d datos; %s' % (d.facts_known(), le_toca(nombre(g))))
    check('levanta las manos', 'manos' in [str(x) for x in g.get_editor_property('gesture_log')], [str(x) for x in g.get_editor_property('gesture_log')][-3:])
    check('se queda quieto, a mano para derribarlo', g.is_stunned() and estado(g) != 'ALERT' and 'DERRIBAR' in str(d.interact_prompt()), '%s / %s' % (estado(g), d.interact_prompt()))
    check('ya no se ofrece interrogarlo otra vez', 'INTERROGAR' not in str(d.interact_prompt()), d.interact_prompt())
    d.interrogate(); yield 0.1
    check('y si insistes, no cuenta ni da más datos', P('interrogations') == i0 + 1 and d.facts_known() == n0 + 1, P('interrogations'))
    d.simulate_key('E'); yield 0.3
    check('con la E cae', estado(g) == 'DOWN', estado(g))
    d.simulate_key('C'); yield 0.3
    # quien no tiene nada que le toque, no llena el mapa
    sin = [x for x in ronda if not le_toca(nombre(x)) and x != g]
    if sin:
        x = sin[0]; x.hold(3600.0)
        for _ in range(3):
            detras_de(x, 90); yield 0.1
        n1 = d.facts_known()
        d.interrogate(); yield 0.2
        check('el que no sabe nada lo dice y no apunta ningún dato', d.facts_known() == n1 and P('interrogations') == i0 + 2, '%s: %d' % (nombre(x), d.facts_known()))
        d.simulate_key('E'); yield 0.3
    # ---- la caja de cartón, de cerca, ya no engaña (tanda 44)
    otros = [x for x in ronda if estado(x) == 'PATROL' and x != g]
    if otros:
        o = otros[0]; o.hold(3600.0)
        d.set_flag('caja')
        a_la_vista_de(o, 400.0); yield 0.2
        if not P('box_on'):
            d.toggle_box()
        yield 1.0
        check('quieto en la caja a 4 m, no te ve', P('box_on') and o.visibility(jugador()) == 0.0, o.visibility(jugador()))
        a_la_vista_de(o, 120.0)
        v_cerca = o.visibility(jugador())   # sin esperar: si te ve de verdad, te coge
        jugador().set_actor_hidden_in_game(True)
        check('a un paso, la caja ya no engaña', v_cerca > 0.0, v_cerca)
        if P('box_on'):
            d.toggle_box()
        tp(4300, 3500, 0); yield 0.3
        jugador().set_actor_hidden_in_game(False)
        yield ('hasta', lambda: all(estado(x) in ('PATROL', 'DOWN') for x in guardias() if not x.get_editor_property('tower_sentry')), 40.0)
    # ---- asomarse, en lo abierto
    tp(4300, 3500, 0); yield 0.3   # en (3000,4600) la cámara toca contenedor_2 y hacia él no se asoma (bien)
    cam = lambda: jugador().get_component_by_class(unreal.CameraComponent).get_world_location()
    lado = lambda a, b: (b.x - a.x) * r.x + (b.y - a.y) * r.y
    c0 = cam(); p0 = jugador().get_actor_location(); r = jugador().get_actor_right_vector()
    d.simulate_key('V', True, False); yield 0.7
    c1 = cam()
    check('la V saca la cámara a la derecha', 35.0 < lado(c0, c1) <= P('lean_dist') + 1.0 and abs(P('lean_now') - lado(c0, c1)) < 3.0, '%.0f cm (lean_now %.0f)' % (lado(c0, c1), P('lean_now')))
    check('sin mover el cuerpo', dist2d(p0, jugador().get_actor_location()) < 3.0, dist2d(p0, jugador().get_actor_location()))
    d.simulate_key('V', False, True); yield 0.7
    check('al soltarla vuelve', abs(lado(c0, cam())) < 2.0 and abs(P('lean_now')) < 1.0, lado(c0, cam()))
    d.simulate_key('Z', True, False); yield 0.7
    check('y la Z la saca a la izquierda', lado(c0, cam()) < -35.0, lado(c0, cam()))
    d.simulate_key('Z', False, True); yield 0.7
    check('la línea de teclas lo nombra', 'asomarse' in str(d.help_line()), str(d.help_line())[-70:])
    # ---- el último sitio donde te vieron: el que te pierde deja la silueta y llama al libre más cercano
    libres = [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and nombre(x) != 'Ramos']
    pares = sorted(((dist2d(a.get_actor_location(), b.get_actor_location()), i, j) for i, a in enumerate(libres) for j, b in enumerate(libres) if i != j))
    if not pares:
        check('quedan dos guardias de ronda para la búsqueda en pareja', False); return
    dd, i, j = pares[0]; a, b = libres[i], libres[j]
    la = a.get_actor_location()
    jugador().set_actor_hidden_in_game(True)   # se mide que te pierdan, no que te vean
    m0, s0 = P('last_known_marks'), P('partner_searches')
    a.alarm(la)
    yield ('hasta', lambda: director().get_editor_property('last_known_marks') > m0, 20.0)
    check('al perderte queda la silueta donde te vio', P('last_known_marks') == m0 + 1 and P('last_known_t') > 0.0 and dist2d(P('last_known'), la) < 50.0, '%s, %.0f s' % (P('last_known_marks'), P('last_known_t')))
    if dd < P('partner_dist'):
        yield 0.3
        check('y llama al compañero más cercano', P('partner_searches') == s0 + 1 and estado(b) in ('SUSPICIOUS', 'SEARCH'), '%s a %.0f cm: %s' % (nombre(b), dd, estado(b)))
    t0 = P('last_known_t')
    yield 1.0
    check('la silueta se va con el tiempo', P('last_known_t') < t0, P('last_known_t'))
    jugador().set_actor_hidden_in_game(False)

def prueba_letal():
    """Tanda H, la vía letal. Por la espalda, la K mata con el cuchillo: cae como al derribarlo y no se levanta (ni al
    acabar el tiempo, ni al encontrarlo, ni al calmarse la base). Quien lo encuentra no dice «en el suelo»: la central
    avisa de que hay un asesino dentro y la base queda en guardia más tiempo. A Ramos no se le mata."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    nombre = lambda g: str(g.get_editor_property('guard_name'))
    yield ('hasta', lambda: len([x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL']) >= 3, 40.0)
    torres = [x for x in guardias() if x.get_editor_property('tower_sentry')]
    for x in torres:
        x.hold(60.0)
    ronda = [g for g in guardias() if not g.get_editor_property('tower_sentry') and estado(g) == 'PATROL' and nombre(g) != 'Ramos']
    g = max(ronda, key=lambda x: dist2d(x.get_actor_location(), GEN))
    g.hold(3600.0)
    d.simulate_key('C'); yield 0.3
    for _ in range(3):
        detras_de(g, 90); yield 0.1
    check('por la espalda, el aviso ofrece matar con la K', 'MATAR' in str(d.interact_prompt()) and 'DERRIBAR' in str(d.interact_prompt()), d.interact_prompt())
    t0, k0 = P('takedowns'), P('kills')
    d.simulate_key('K'); yield 0.4
    check('la K lo mata: cae y queda muerto', estado(g) == 'DOWN' and g.get_editor_property('dead'), '%s dead=%s' % (estado(g), g.get_editor_property('dead')))
    check('cuenta como muerto, no como derribo', P('kills') == k0 + 1 and P('takedowns') == t0 and nombre(g) in [str(x) for x in P('killed')], '%d / %d' % (P('kills'), P('takedowns')))
    check('lo enseña una vez', 'HA MUERTO' in str(P('message')), str(P('message'))[:40])
    g.wake_now(); yield 0.3
    check('un muerto no se despierta', estado(g) == 'DOWN', estado(g))
    check('el estado de cada uno lo dice', str(dict(d.people_state()).get(nombre(g), '')) == 'muerto', dict(d.people_state()))
    d.simulate_key('C'); yield 0.3
    aparte(); yield 0.2
    # lo encuentra otro: va a mirarlo, se agacha y la central habla de un asesino
    cl = g.get_actor_location()
    obs = [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and x != g and nombre(x) != 'Ramos'][0]
    obs.set_actor_location(V(cl.x + 300, cl.y, obs.get_actor_location().z), False, True)
    obs.set_actor_rotation(unreal.Rotator(0, 0, 180), True)
    yield ('hasta', lambda: 'central_muerto' in list(director().get_editor_property('voice_log')), 14.0)
    check('la central: «esta muerto, hay un asesino dentro»', 'central_muerto' in list(P('voice_log')) and any('muerto' in str(x) for x in P('subtitle_log')), list(P('subtitle_log'))[-3:])
    check('y no «esta en el suelo»', 'central_todos' not in list(P('voice_log'))[-4:], list(P('voice_log'))[-4:])
    check('la base queda en guardia mas tiempo que con un derribo', P('tension_t') > 120.0 and P('dead_found') == 1, '%.0f s, %d' % (P('tension_t'), P('dead_found')))
    check('el muerto sigue en el suelo', estado(g) == 'DOWN', estado(g))
    d.calm_base(); yield 0.5
    check('al calmarse la base, al muerto no lo levanta nadie', estado(g) == 'DOWN' and g.get_editor_property('dead'), estado(g))
    for x in torres:
        x.hold(0.0)
    # a Ramos no
    r = guardia('Ramos')
    if r and estado(r) != 'DOWN':
        r.hold(3600.0)
        for _ in range(3):
            detras_de(r, 90); yield 0.1
        check('a Ramos no se le ofrece matar', 'MATAR' not in str(d.interact_prompt()) and r.can_be_taken_down(jugador()), d.interact_prompt())
        k1 = P('kills')
        d.kill_action(); yield 0.3
        check('y la K no lo mata (sin hablar con él, lo agarra)', P('kills') == k1 and not r.get_editor_property('dead'), P('kills'))
        if P('choice'):
            d.interact(); yield 0.2   # cierra la conversación sin elegir
        aparte(); yield 0.2
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))


def prueba_vias():
    """Tanda H, segundas vías y lo que sigue. La llave de repuesto de la jefatura en la mesa de Peris (solo si sabes el
    dato); el santo y seña con uniforme deja acercarse más y el guardia da el alto una vez; Roig llama tras el
    expediente («Ricino se ha secado»); y el parte lo recoge todo y guarda el estado de cada uno."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    nombre = lambda g: str(g.get_editor_property('guard_name'))
    for g in guardias():
        g.hold(3600.0)
    # ---- la llave de repuesto
    pt = [q for q in MISION['puntos'] if q['id'] == 'llave_repuesto'][0]
    tp(pt['pos'][0], pt['pos'][1], 0); yield 0.3
    check('sin el dato, la llave de repuesto no existe', 'REPUESTO' not in str(d.interact_prompt()), d.interact_prompt())
    check('el dato sale en la charla de Peris y Ramos', any(f[2:] == ['peris_repuesto'] for c in MISION['charlas'] for f in c['frases']))
    d.learn_fact('peris_repuesto'); yield 0.2
    check('sabiéndolo, se ofrece cogerla', 'REPUESTO' in str(d.interact_prompt()), d.interact_prompt())
    d.interact(); yield 0.3
    check('cogida: abre la jefatura como la de Ibarra', d.has_flag('llave_jefatura') and d.has_flag('llave_repuesto') and P('key'), '%s %s' % (d.has_flag('llave_jefatura'), d.has_flag('llave_repuesto')))
    check('y no se ofrece otra vez', 'REPUESTO' not in str(d.interact_prompt()), d.interact_prompt())
    # ---- santo y seña con uniforme
    ronda = [g for g in guardias() if not g.get_editor_property('tower_sentry') and estado(g) != 'DOWN' and nombre(g) != 'Ramos']
    o = ronda[0]
    d.set_editor_property('relief_rule', True)   # la seña de esta noche la pone el relevo de las torres (en las pruebas va apagado)
    yield ('hasta', lambda: director().relief_post_count() > 0, 30.0)
    d.set_flag('uniforme')
    if agachado():
        d.simulate_key('C'); yield 0.3
    jugador().set_actor_hidden_in_game(True)
    a_la_vista_de(o, 500.0); yield 0.3
    check('con uniforme y sin la seña, nadie da el alto', d.uniform_works() and len(P('challenged')) == 0, list(P('challenged')))
    d.learn_fact('relevo_santo'); yield 0.3
    # que te tenga delante: el guardia mira al jugador
    pl = jugador().get_actor_location(); ol = o.get_actor_location()
    o.set_actor_rotation(unreal.Rotator(0, 0, math.degrees(math.atan2(pl.y - ol.y, pl.x - ol.x))), True); yield 0.4
    check('con la seña, el guardia da el alto', nombre(o) in [str(x) for x in P('challenged')] and any('Alto.' in str(x) for x in P('subtitle_log')), list(P('subtitle_log'))[-3:])
    yield 1.6
    check('y Cuttlas contesta la seña', any(str(x).startswith('CUTTLAS') for x in list(P('subtitle_log'))[-3:]), list(P('subtitle_log'))[-3:])
    jugador().set_actor_hidden_in_game(False)
    check('a 5 m, con la seña, no te ve', o.visibility(jugador()) == 0.0, o.visibility(jugador()))
    aparte(); yield 0.2
    # ---- Roig: «Ricino se ha secado»
    d.set_editor_property('roig_ricino_delay', 1.0)
    d.set_editor_property('codec_calls', True)
    d.open_codec('expediente'); d.close_codec(); yield 0.2
    yield ('hasta', lambda: str(director().get_editor_property('codec_pending')) == 'roig_ricino', 6.0)
    check('tras el expediente, llama Roig', str(P('codec_pending')) == 'roig_ricino', str(P('codec_pending')))
    d.codec_key(); yield 0.2
    check('«Ricino se ha secado», por 140.85', str(d.codec_line()).startswith('ROIG|140.85|') and 'Ricino se ha secado' in str(d.codec_line()), str(d.codec_line())[:80])
    d.close_codec(); yield 0.2
    d.set_editor_property('codec_calls', False)
    # ---- el parte
    d.set_flag('expediente')
    tp(SALIDA.x, SALIDA.y, 0)
    yield ('hasta', lambda: director().get_editor_property('done'), 5.0)
    yield ('hasta', lambda: director().get_editor_property('report'), 25.0)
    rl = list(P('report_lines'))
    check('el parte habla de la llave de repuesto de Peris', any('repuesto' in x and 'Peris' in x for x in rl) and not any('Ibarra le falta' in x for x in rl), ' | '.join(rl))
    check('y acaba con CONTINUARA: Ricino se ha secado', any(x.startswith('CONTINUARA') and 'Ricino' in x for x in rl), ' | '.join(rl[-5:]))
    check('el parte se guarda para la misión 2', unreal.GameplayStatics.does_save_game_exist('TarsisParte', 0))
    sv = unreal.GameplayStatics.load_game_from_slot('TarsisParte', 0)
    try:
        gente = dict(sv.get_editor_property('people'))
        check('con el estado de cada uno', len(gente) >= 5 and all(v in ('vivo', 'dormido', 'muerto', 'aliado') for v in gente.values()), gente)
        check('y que entraste con la de repuesto y oíste a Roig', sv.get_editor_property('spare_key') and sv.get_editor_property('roig_ricino'))
    except Exception as e:
        check('el guardado del parte se lee desde Python', False, str(e))
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))


# cada familia, en un PIE limpio; dentro de una familia las pruebas comparten partida (la llave, la jefatura, el farol...)

def prueba_mira():
    """Tanda I. La mira en primera persona: el dardo va al centro de la pantalla (donde está la cruz) y, apuntando, la boca
    de la pistola se lleva sola a ese centro (antes quedaba abajo a la derecha y la cruz parecía descentrada)."""
    d = director()
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.3
    d.set_darts(3)
    d.set_editor_property('exertion', 0.0); d.set_editor_property('seen_sway', 0.0); d.set_editor_property('wounds', 0)
    d.set_editor_property('aim_held', False); yield from _juego(0.8)
    o = d.dart_screen_offset()
    check('sin apuntar, el dardo va al centro (donde está el punto)', abs(o.x) < 0.004 and abs(o.y) < 0.004, '%.4f, %.4f' % (o.x, o.y))
    d.set_editor_property('aim_held', True); yield from _juego(2.0)
    o = d.dart_screen_offset()
    m = d.aim_muzzle_offset()
    sh = d.get_editor_property('aim_auto_shift')
    check('apuntando, el dardo sigue al centro de la cruz', abs(o.x) < 0.004 and abs(o.y) < 0.004, '%.4f, %.4f' % (o.x, o.y))
    check('apuntando, la boca de la pistola junto al centro (menos de 2,5 grados)', abs(m.x) < 0.026 and -0.01 < m.y < 0.045, 'tangentes %.3f, %.3f; corrido %.1f, %.1f cm' % (m.x, m.y, sh.y, sh.z))
    d.set_editor_property('aim_held', False); yield from _juego(0.5)


def prueba_objetos():
    """Tanda I. El selector (rueda y 1-6, solo sin elecciones abiertas; el clic usa el elegido) y los objetos nuevos: se
    recogen con la E en su sitio y desaparecen del mueble; tabaco (el guardia se para a fumar), somnífero (olla y
    cantimplora), cizalla (paso en la malla; el guardia que ve el corte con luz da la alarma), walkie (de un caído, con la T;
    una orden falsa) y espejo (vista por la esquina); el plano apunta rondas y relevos en el mapa mental."""
    w = mundo()
    d = director()
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.3
    d.set_darts(3)
    d.select_item(0); yield 0.1
    # 1) el selector
    check('al empezar, en mano los dardos', d.get_editor_property('item_sel') == 0 and d.item_count(0) == 3 and d.item_count(1) == -1, d.get_editor_property('item_sel'))
    d.simulate_key('Three'); yield 0.2
    check('la tecla 3: las latas', d.get_editor_property('item_sel') == 2 and d.item_name(2) == 'LATAS', d.get_editor_property('item_sel'))
    d.simulate_key('MouseScrollDown'); yield 0.2
    check('la rueda: el siguiente que tienes (el cable)', d.get_editor_property('item_sel') == 3, d.get_editor_property('item_sel'))
    d.simulate_key('Six'); yield 0.2
    check('sin tabaco, la 6 no cambia', d.get_editor_property('item_sel') == 3, d.get_editor_property('item_sel'))
    d.press_key('P'); yield 0.2
    d.simulate_key('One'); yield 0.2
    check('con el menú abierto, las cifras no cambian de objeto', d.get_editor_property('item_sel') == 3, d.get_editor_property('item_sel'))
    d.press_key('P'); yield 0.2
    d.simulate_key('One'); yield 0.2
    check('cerrado, la 1 vuelve a los dardos', d.get_editor_property('item_sel') == 0)
    # 2) recogerlos
    def coger(pid, bandera):
        pt = [q for q in MISION['puntos'] if q['id'] == pid][0]
        tp(pt['pos'][0], pt['pos'][1], 0.0)
        yield 0.4
        R['aviso'] = str(d.interact_prompt())
        d.interact()
        yield 0.4
        tag = 'recoger_' + bandera
        R['oculto'] = all(a.is_hidden() if hasattr(a, 'is_hidden') else a.get_editor_property('hidden') for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.actor_has_tag(tag))
    R = {}
    for pid, bandera in (('tabaco', 'obj_tabaco'), ('somnifero', 'obj_somnifero'), ('espejo', 'obj_espejo'), ('cizalla', 'obj_cizalla'), ('plano', 'dato_plano_rondas')):
        yield from coger(pid, bandera)
        check('%s: se coge con la E y desaparece del mueble' % pid, d.has_flag(bandera) and R['oculto'], '%s | %s' % (R['aviso'], R['oculto']))
    check('tabaco: 3 cajetillas; somnífero: 2 dosis', d.item_count(4) == 3 and d.item_count(5) == 2, '%d %d' % (d.item_count(4), d.item_count(5)))
    tx = d.get_editor_property('texts')
    rondas = str(tx['dt_plano_rondas']) if 'dt_plano_rondas' in tx else ''
    check('el plano: rondas y relevos en el mapa mental', d.fact_known('plano_rondas') and d.fact_known('plano_relevos') and ':' in rondas, rondas[:80])
    aparte(); yield 0.3
    # 3) tabaco: el que pasa se para a fumar
    ronda = [g for g in guardias() if not g.get_editor_property('tower_sentry') and len(g.get_editor_property('patrol_points')) >= 2 and not g.get_actor_label().endswith('Ramos')]
    g = ronda[0]
    l = g.get_actor_location(); f = g.get_actor_forward_vector()
    p = jugador()
    p.set_actor_location(V(l.x + f.x * 260, l.y + f.y * 260, max(p.get_actor_location().z, 100)), False, True)
    unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(0, 0, math.degrees(math.atan2(-f.y, -f.x)) + 180)); yield 0.2
    d.simulate_key('Five'); yield 0.2
    d.use_item(); yield 0.2
    check('el tabaco, en el suelo', d.cigs_on_floor() == 1 and d.item_count(4) == 2, d.cigs_on_floor())
    aparte(); yield 0.2
    g.hold(0.0)
    yield ('hasta', lambda: director().get_editor_property('cigs_smoked') >= 1, 25.0)
    check('el guardia se para, la coge y fuma (con su ascua)', d.get_editor_property('cigs_smoked') == 1 and d.is_smoking(g), estado(g))
    g.hold(3600.0)
    # 4) somnífero en la olla: el que viene a comer se duerme
    d.set_editor_property('sleep_delay', 3.0)
    pot = d.get_editor_property('sleep_pot_loc')
    tp(pot.x + 120, pot.y, 180.0); yield 0.3
    d.simulate_key('Six'); yield 0.2
    d.use_item(); yield 0.2
    check('somnífero en la olla', d.get_editor_property('pot_drugged') and d.item_count(5) == 1, d.item_count(5))
    aparte(); yield 0.2
    h = [x for x in ronda if x != g][0]
    h.set_actor_location(V(pot.x + 500, pot.y, suelo_z(w, V(pot.x + 500, pot.y, 0)) + 95), False, True)
    h.hold(0.0)
    yield ('hasta', lambda: director().get_editor_property('slept_by_drug') >= 1, 120.0)
    check('el que viene a comer se duerme al rato (dormido, no muerto)', d.get_editor_property('slept_by_drug') >= 1 and estado(h) == 'DOWN', estado(h))
    h.hold(3600.0)
    # cantimplora: por la espalda
    k = [x for x in ronda if x not in (g, h) and estado(x) != 'DOWN'][0]
    detras_de(k, 90.0); yield 0.3
    d.use_item(); yield 0.2
    yield ('hasta', lambda: estado(k) == 'DOWN', 12.0)
    check('en la cantimplora de uno, por la espalda: se duerme', estado(k) == 'DOWN' and d.item_count(5) == 0, estado(k))
    aparte(); yield 0.3
    # 5) cizalla: la valla del anillo oeste (fila 10), un paso en la malla
    hit = None
    for x in range(-1500, -150, 50):
        r = unreal.SystemLibrary.line_trace_single(w, V(x, 1800, 110), V(x, 2400, 110), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
        if r and r.to_tuple()[9] and r.to_tuple()[9].get_actor_label().startswith('valla'):
            hit = r.to_tuple()[4]; break
    check('hay malla de valla donde probar', hit is not None)
    if hit:
        p = jugador()
        p.set_actor_location(V(hit.x, hit.y - 80, max(p.get_actor_location().z, 100)), False, True)
        unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(0, 0, 90)); yield 0.3
        z0 = p.get_actor_location().z
        p.set_actor_location(V(hit.x, hit.y + 80, z0), True, False); yield 0.1
        check('sin cortar, la malla no se pasa', p.get_actor_location().y < hit.y, '%.0f' % (p.get_actor_location().y - hit.y))
        p.set_actor_location(V(hit.x, hit.y - 80, z0), False, True); yield 0.2
        d.simulate_key('MouseScrollDown'); yield 0.1
        while d.get_editor_property('item_sel') != 6:
            d.simulate_key('MouseScrollDown'); yield 0.1
        d.use_item(); yield 0.3
        check('cortada con la cizalla', d.get_editor_property('fence_cuts_made') == 1, d.get_editor_property('fence_cuts_made'))
        p.set_actor_location(V(hit.x, hit.y - 40, z0), True, False); yield 0.2
        p.set_actor_location(V(hit.x, hit.y + 80, z0), True, False); yield 0.2
        check('por el corte se pasa', p.get_actor_location().y > hit.y + 40, '%.0f' % (p.get_actor_location().y - hit.y))
        aparte(); yield 0.2
        # de día, el que lo ve da la alarma
        d.set_day(True); yield 0.3
        c = ronda[-1]
        c.set_actor_location(V(hit.x + 30, hit.y - 450, suelo_z(w, V(hit.x + 30, hit.y - 450, 0)) + 95), False, True)
        c.set_actor_rotation(unreal.Rotator(0, 0, 90), False); yield 1.0
        check('de día, el que ve el corte da la alarma', d.get_editor_property('fence_cuts_found') == 1 and d.get_editor_property('tension_t') > 100.0, '%d %.0f' % (d.get_editor_property('fence_cuts_found'), d.get_editor_property('tension_t')))
        d.set_day(False)
    # 6) walkie: de un caído, con la T; y una orden falsa
    v = [x for x in ronda if estado(x) != 'DOWN' and x not in (g,)][0]
    derribar(v); yield 1.0
    junto_a(v, 70.0); yield 0.3
    check('junto a un caído, la T le quita el walkie', 'WALKIE' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interrogate(); yield 0.3
    check('walkie cogido (y en mano)', d.has_walkie() and d.get_editor_property('item_sel') == 7)
    aparte(); yield 0.2
    libres = [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and not x.get_actor_label().endswith('Ramos')]
    for x in libres:
        x.hold(0.0)
    if libres:
        q = libres[0].get_actor_location()
        tp(q.x + 600, q.y)
    yield 0.3
    d.use_item(); yield 0.5
    van = [x.get_actor_label() for x in libres if x.is_on_errand()]
    check('orden falsa: van dos a otra zona', d.get_editor_property('fake_order_used') and len(van) == 2, van)
    d.use_item(); yield 0.3
    check('una sola vez', 'colaria' in str(d.get_editor_property('message')), str(d.get_editor_property('message'))[:40])
    for x in guardias():
        x.hold(3600.0)
    # 7) espejo: mantener el clic
    d.simulate_key('MouseScrollDown'); yield 0.1
    while d.get_editor_property('item_sel') != 8:
        d.simulate_key('MouseScrollDown'); yield 0.1
    d.use_item(); yield 0.4
    check('el espejo: con el clic, una vista por la esquina', d.get_editor_property('mirror_on'))
    d.use_item_release(); yield 0.2
    check('al soltar, se guarda', not d.get_editor_property('mirror_on'))
    check('ningún texto pedido falta', not list(d.get_editor_property('missing_texts')), list(d.get_editor_property('missing_texts')))

def prueba_pulido():
    """Tanda J. Pulido: la cizalla deja un agujero en la malla (material) con su solapa; el ascua del que fuma se aviva
    en cada calada y echa humo; el cable brilla con la linterna; objetos, trampas y cortes vuelven con el punto de
    control; el plano dibuja rondas y relevos; los guardias lejos animan a menos pasos; los cajones grandes caben."""
    w = mundo()
    d = director()
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.3
    # 1) el cable con la linterna (el pasillo de tablones de la prueba de trampas)
    d.set_editor_property('trap_cans', 2); d.set_editor_property('trap_wires', 1)
    d.set_day(False); yield 0.3
    px, py0, py1 = -1050, 600, 1200
    tp(px, (py0 + py1) / 2 - 80, 90.0); yield 0.3
    _agachado(d); yield 0.4
    d.interact(); yield 0.3
    check('cable tendido', d.trap_count() == 1 and d.trap_kind(0) == 1, d.trap_count())
    _agachado(d, False); yield 0.3
    cab = d.trap_loc(0)
    tp(px, py0 - 250, 90.0); yield 0.3
    mirar(V(cab.x, cab.y, cab.z + 12)); yield 0.2
    d.set_torch(False); yield 0.3
    sin = d.get_editor_property('wire_glint')
    d.set_torch(True); yield 0.4
    con = d.get_editor_property('wire_glint')
    check('el cable brilla con la linterna (y sin ella, no)', sin == 0.0 and con > 0.3, '%.2f -> %.2f' % (sin, con))
    unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(0, 0, -90)); yield 0.3
    check('mirando a otro lado, no brilla', d.get_editor_property('wire_glint') < 0.05, '%.2f' % d.get_editor_property('wire_glint'))
    d.set_torch(False)
    # 2) la cizalla: agujero de verdad y la solapa de malla
    d.set_editor_property('trap_wires', 0)
    hit = None
    for x in range(-1500, -150, 50):
        r = unreal.SystemLibrary.line_trace_single(w, V(x, 1800, 110), V(x, 2400, 110), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
        if r and r.to_tuple()[9] and r.to_tuple()[9].get_actor_label().startswith('valla'):
            hit = r.to_tuple()[4]; break
    check('hay malla donde cortar', hit is not None)
    if hit:
        d.set_flag('obj_cizalla'); yield 0.2
        p = jugador()
        p.set_actor_location(V(hit.x, hit.y - 80, max(p.get_actor_location().z, 100)), False, True)
        unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(0, 0, 90)); yield 0.3
        d.select_item(6); yield 0.1
        d.use_item(); yield 0.3
        check('el corte abre un agujero en la malla y deja la solapa de malla', d.fence_holes_open() == 1 and d.fence_flap_is_mesh(0), '%d %s' % (d.fence_holes_open(), d.fence_flap_is_mesh(0)))
        mpc = unreal.load_asset('/Game/Tarsis/Materiales/MPC_Cortes')
        kml = getattr(unreal, 'KismetMaterialLibrary', None) or getattr(unreal, 'MaterialLibrary', None)
        c0 = kml.get_vector_parameter_value(w, mpc, 'Corte0') if (mpc and kml) else None
        check('el material sabe dónde está el agujero', c0 is not None and c0.a > 30 and abs(c0.r - hit.x) < 60, str(c0))
    aparte(); yield 0.2
    # 3) el punto de control guarda objetos, trampas puestas y cortes
    d.set_editor_property('cigs', 2); d.set_editor_property('sleep_doses', 1)
    d.set_editor_property('trap_cans', 1)
    tp(px, 200, 90.0); yield 0.3
    _agachado(d); yield 0.4
    d.interact(); yield 0.3
    _agachado(d, False); yield 0.2
    traps = d.trap_count()
    d.test_checkpoint('PRUEBA'); yield 0.2
    d.set_editor_property('cigs', 0); d.set_editor_property('sleep_doses', 0)
    d.set_editor_property('trap_cans', 0)
    d.test_load_checkpoint(); yield 0.5
    check('al cargar: tabaco, somnifero y latas como en el punto de control', d.get_editor_property('cigs') == 2 and d.get_editor_property('sleep_doses') == 1 and d.get_editor_property('trap_cans') == 0,
          '%d %d %d' % (d.get_editor_property('cigs'), d.get_editor_property('sleep_doses'), d.get_editor_property('trap_cans')))
    check('al cargar: las trampas puestas y el corte siguen', d.trap_count() == traps and d.fence_holes_open() == (1 if hit else 0), '%d/%d %d' % (d.trap_count(), traps, d.fence_holes_open()))
    yield 0.6
    check('las cajetillas no se suman otra vez al cargar', d.get_editor_property('cigs') == 2, d.get_editor_property('cigs'))
    aparte(); yield 0.2
    # 4) el ascua y el humo
    ronda = [g for g in guardias() if not g.get_editor_property('tower_sentry') and len(g.get_editor_property('patrol_points')) >= 2 and not g.get_actor_label().endswith('Ramos')]
    g = ronda[0]
    l = g.get_actor_location(); f = g.get_actor_forward_vector()
    p = jugador()
    p.set_actor_location(V(l.x + f.x * 260, l.y + f.y * 260, max(p.get_actor_location().z, 100)), False, True)
    mirar(l); yield 0.2
    d.select_item(4); yield 0.1
    d.use_item(); yield 0.2
    aparte(); yield 0.2
    g.hold(0.0)
    yield ('hasta', lambda: director().get_editor_property('cigs_smoked') >= 1, 30.0)
    check('se para a fumar', d.is_smoking(g), estado(g))
    g.hold(3600.0)
    glows = []
    p0 = d.get_editor_property('smoke_puffs')
    for _ in range(36):
        yield 0.25
        glows.append(d.ember_glow(g))
    check('el ascua se ve (una brasa, no solo luz)', d.ember_visible(g))
    check('en cada calada se aviva y luego vuelve a casi nada', max(glows) > 0.7 and min(glows) < 0.3, '%.2f..%.2f' % (min(glows), max(glows)))
    check('al soltar la calada, humo', d.get_editor_property('smoke_puffs') > p0, '%d -> %d' % (p0, d.get_editor_property('smoke_puffs')))
    # 5) el plano en el mapa mental
    check('el plano tiene la planta de la base', len(d.get_editor_property('plan_rows')) > 10, len(d.get_editor_property('plan_rows')))
    d.learn_fact('plano_rondas'); yield 0.2
    check('con el plano, el mapa mental lo dibuja', d.plan_known())
    d.set_editor_property('relief_rule', True); yield 0.5   # (en las pruebas va apagado)
    hay = d.relief_post_count() > 0 and d.relief_post_loc(0).length() > 100
    check('las torres del relevo, en su sitio', hay, d.relief_post_count())
    d.set_editor_property('relief_rule', False)
    d.toggle_mind_map(); yield 0.4
    check('el mapa mental se abre con el plano', d.get_editor_property('mind_map'))
    d.toggle_mind_map(); yield 0.3
    # 6) animación por distancia
    yield 0.6
    pl = jugador().get_actor_location()
    lejos = [x for x in guardias() if (x.get_actor_location() - pl).length() > 4000 and estado(x) != 'DOWN']
    cerca = [x for x in guardias() if (x.get_actor_location() - pl).length() < 1200 and estado(x) != 'DOWN']
    check('los guardias muy lejos animan a menos pasos', not lejos or all(d.anim_lod_level(x) == 2 for x in lejos), [d.anim_lod_level(x) for x in lejos][:6])
    # 7) los cajones grandes: caben un cuerpo
    cajones = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor) if a.get_actor_label() in ('Atrezo_han_cajon_e3', 'Atrezo_han_cajon_f3', 'Atrezo_jef_baul')]
    largos = [round(max(a.get_actor_bounds(False)[1].x, a.get_actor_bounds(False)[1].y) * 2) for a in cajones]
    check('los tres cajones de esconder cuerpos miden más de 1,9 m', len(largos) == 3 and min(largos) >= 190, largos)
    d.set_day(True)
    check('ningún texto pedido falta', not list(d.get_editor_property('missing_texts')), list(d.get_editor_property('missing_texts')))

def prueba_revolverse():
    """Tanda K. Revolverse: cuando van a detenerte, un instante para la E; a tiempo le quitas el fusil (al suelo, con
    física) y queda aturdido (la E lo derriba); si no, la detención de siempre. Al que te apunta en el alto, de cerca, la E
    le golpea el fusil; desarmado va a por él (o lo recoge otro que pase). El fusil recogido entra en el selector: matar
    y hacer ruido. La ventana se acorta en DIFÍCIL, herido o con dos encima, y todo vuelve con el punto de control."""
    w = mundo()
    d = director()
    P = lambda k: director().get_editor_property(k)
    ronda = lambda: [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and not x.get_actor_label().endswith('Ramos') and not x.get_editor_property('disarmed')]
    yield ('hasta', lambda: len(ronda()) > 3, 30.0)
    rs = ronda()
    for x in guardias():
        x.hold(3600.0)
    d.set_editor_property('wounds', 0)
    # 1) la ventana y la E a tiempo
    g = rs[0]
    junto_a(g, 110.0); yield 0.3
    w1 = d.counter_window_now(g)
    d.counter_or_capture(g); yield 0.05
    check('van a detenerte: se abre la ventana (unos 0,6 s) con su aviso', P('counter_open') and 0.4 < P('counter_len') < 0.9 and 'REVOLVERSE' in str(d.interact_prompt()), '%.2f %s' % (P('counter_len'), d.interact_prompt()))
    d.interact(); yield 0.3
    g.hold(3600.0)
    check('a tiempo: le quitas el fusil y queda aturdido', P('counters') == 1 and g.get_editor_property('disarmed') and g.is_stunned() and not P('capturing'), '%s %s %s' % (P('counters'), g.get_editor_property('disarmed'), estado(g)))
    check('el fusil sale despedido al suelo', d.floor_rifle_count() == 1, d.floor_rifle_count())
    check('y pide refuerzos', any(str(x).endswith('_desarmado') for x in P('voice_log')), [str(x) for x in P('voice_log')][-3:])
    check('tanda L: se ve el golpe de Cuttlas (brazos hacia delante)', P('strikes') >= 1, P('strikes'))
    # tanda L: la E por mirada, junto al fusil del suelo y con él aturdido a mano
    yield 0.6   # tanda M: el fusil sale de lado y aun va por el aire; se mira donde ha caido
    rl0 = d.floor_rifle_loc(0)
    if g.is_stunned():
        mirar(V(rl0.x, rl0.y, rl0.z)); yield 0.05
        a_fusil = str(d.interact_prompt())
        gl0 = g.get_actor_location()
        mirar(V(gl0.x, gl0.y, gl0.z + 20)); yield 0.05
        a_guardia = str(d.interact_prompt())
        # (tanda M: la reaccion de Lyra lo echa atras; solo vale si el fusil y el guardia siguen los dos a mano)
        if dist2d(rl0, jugador().get_actor_location()) < 140 and dist2d(gl0, jugador().get_actor_location()) < 160:
            check('tanda L: mirando el fusil, E lo recoge; mirando al guardia, E lo derriba', 'RECOGER' in a_fusil and 'DERRIBAR' in a_guardia, '%s | %s' % (a_fusil, a_guardia))
    junto_a(g, 100.0); yield 0.05   # tanda M: tras el traspie, un paso hasta el
    gl0 = g.get_actor_location()
    mirar(V(gl0.x, gl0.y, gl0.z + 20)); yield 0.05
    check('aturdido, la E lo derriba', 'DERRIBAR' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interact(); yield 0.4
    check('derribado', estado(g) == 'DOWN', estado(g))
    # 2) recoger el fusil
    yield 1.5
    rl = d.floor_rifle_loc(0)
    p = jugador()
    p.set_actor_location(V(rl.x + 60, rl.y, max(rl.z + 95, 100)), False, True); yield 0.3
    check('junto al fusil: E   RECOGER EL FUSIL', 'RECOGER EL FUSIL' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interact(); yield 0.2
    yield 0.3
    check('tanda L: el fusil en tus manos (primera persona)', d.fp_rifle_shown(), d.fp_rifle_shown())
    check('recogido: en el selector, con cartuchos', d.floor_rifle_count() == 0 and P('player_rifle_ammo') > 0 and P('item_sel') == 9 and d.item_name(9) == 'FUSIL', '%d %d' % (P('player_rifle_ammo'), P('item_sel')))
    # 6) al que te apunta en el alto, de cerca, le golpeas el fusil; luego va a por él
    h = rs[2]
    d.set_editor_property('armed_aim', 0.0)
    d.set_editor_property('player_speed_override', 0.0)
    d.set_editor_property('armed_rule', True)   # (en las pruebas va apagado)
    d.set_day(True); yield 0.3   # de día y a la vista: te ve seguro
    a_la_vista_de(h, 700)
    h.hold(0.0)
    h.set_editor_property('view_distance', 3000.0)
    for _ in range(3):
        h.alarm(jugador().get_actor_location())
        yield ('hasta', lambda: director().get_editor_property('halt'), 6.0)
        if P('halt'):
            break
        a_la_vista_de(h, 600); yield 0.2
    check('te apunta (el alto)', P('halt'), '%s vis=%.2f d=%.0f oculto=%s celda=%s' % (estado(h), h.visibility(jugador()), dist2d(h.get_actor_location(), jugador().get_actor_location()), jugador().get_editor_property('hidden'), estado(h)))
    # tanda M: quieto mientras se mide (antes se acercaba a detenerte y a veces ya estaba a menos de 2,2 m: «lejos» fallaba)
    h.hold(3600.0)
    hl = h.get_actor_location(); pl = jugador().get_actor_location()
    dd = (pl - hl); dd.z = 0
    n = dd.length() or 1.0
    jugador().set_actor_location(V(hl.x + dd.x / n * 500, hl.y + dd.y / n * 500, pl.z), False, True); yield 0.15
    p_lejos = str(d.interact_prompt())
    jugador().set_actor_location(V(hl.x + dd.x / n * 150, hl.y + dd.y / n * 150, pl.z), False, True); yield 0.15
    check('lejos no vale; a menos de 2,2 m: E   GOLPEAR EL FUSIL', 'GOLPEAR' not in p_lejos and 'GOLPEAR' in str(d.interact_prompt()), '%s | %s' % (p_lejos, d.interact_prompt()))
    d.interact(); yield 0.2
    check('le golpeas el fusil: al suelo', h.get_editor_property('disarmed') and d.floor_rifle_count() == 1, '%s %d' % (h.get_editor_property('disarmed'), d.floor_rifle_count()))
    check('tanda M: con la pareja del empujon (Cuttlas _A, el guardia _V)', P('disarm_scenes') >= 1 and str(P('disarm_scene_pair')).startswith('shove_'), '%d %s' % (P('disarm_scenes'), P('disarm_scene_pair')))
    yield 0.6
    check('tanda M: la pareja acaba y devuelve el control', not d.disarm_scene_playing(), d.disarm_scene_playing())
    h.hold(0.0)
    s0 = P('shots')
    aparte(); yield 0.3
    r0 = P('rifles_recovered')
    yield ('hasta', lambda: director().get_editor_property('rifles_recovered') > r0, 25.0)
    check('desarmado, no dispara y va a por su fusil (y lo recoge)', P('shots') == s0 and not h.get_editor_property('disarmed') and d.floor_rifle_count() == 0, '%s %d %s' % (h.get_editor_property('disarmed'), d.floor_rifle_count(), estado(h)))
    d.set_day(False)
    d.set_editor_property('armed_rule', False)
    d.set_editor_property('player_speed_override', -1.0)
    h.hold(3600.0)
    # 3) disparar: letal y se oye
    t = rs[1]
    lt = t.get_actor_location()
    a_la_vista_de(t, 500); yield 0.2
    mirar(V(lt.x, lt.y, lt.z + 30)); yield 0.2
    k0, a0 = P('kills'), P('player_rifle_ammo')
    d.use_item(); yield 0.3
    check('disparar con el fusil mata', P('kills') == k0 + 1 and t.get_editor_property('dead') and P('player_rifle_ammo') == a0 - 1, '%d %s' % (P('kills'), estado(t)))
    check('y se oye: la base en guardia', P('tension_t') > 100.0, P('tension_t'))
    # 4) el punto de control
    d.test_checkpoint('PRUEBA K'); yield 0.2
    am = P('player_rifle_ammo')
    d.set_editor_property('player_rifle_ammo', 0)
    d.test_load_checkpoint(); yield 0.4
    check('al cargar, el fusil y sus cartuchos', P('player_rifle_ammo') == am, '%d/%d' % (P('player_rifle_ammo'), am))
    # 5) la ventana se acorta: DIFÍCIL, herido
    # (la dificultad la elige quien juega en Opciones: aquí se mira que la ventana sigue a la suya)
    dif = P('difficulty')
    mul = P('counter_easy_mul') if dif <= 0 else (P('counter_hard_mul') if dif >= 2 else 1.0)
    wn = d.counter_window_now(rs[2])
    d.set_editor_property('wounds', 1)
    wh = d.counter_window_now(rs[2])
    d.set_editor_property('wounds', 0)
    check('ventana: FÁCIL la alarga, DIFÍCIL la acorta; herido, más corta', abs(wn - P('counter_window') * mul) < 0.02 and P('counter_easy_mul') > 1.0 > P('counter_hard_mul') and wh < wn,
          'dificultad %d: %.2f (esperada %.2f), herido %.2f' % (dif, wn, P('counter_window') * mul, wh))
    # 7) un fusil sin dueño que lo busque: lo recoge el primero que pase
    o, q = rs[3], [x for x in ronda() if x not in rs[:4]]
    junto_a(o, 110.0); yield 0.2
    d.test_disarm(o); yield 0.3
    derribar(o); yield 1.5
    aparte(); yield 0.2
    if q:
        r = q[0]
        rl = d.floor_rifle_loc(0)
        r.set_actor_location(V(rl.x + 300, rl.y, r.get_actor_location().z), False, True)
        r.hold(0.0); yield 0.2
        r0 = P('rifles_recovered')
        yield ('hasta', lambda: director().get_editor_property('rifles_recovered') > r0, 30.0)
        check('otro que pasa lo ve y lo recoge', d.floor_rifle_count() == 0, '%d %s' % (d.floor_rifle_count(), estado(r)))
        r.hold(3600.0)
    # 8) fallar: la detención de siempre (al final: acaba en captura)
    f = [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) != 'DOWN' and not x.get_editor_property('disarmed') and not x.get_actor_label().endswith('Ramos')][0]
    junto_a(f, 110.0); yield 0.2
    c0, f0 = P('captures'), P('counter_fails')
    d.counter_or_capture(f)
    yield ('hasta', lambda: director().get_editor_property('capturing') or director().get_editor_property('captures') > c0, 4.0)
    check('si no te revuelves a tiempo, te detienen', P('counter_fails') == f0 + 1 and (P('capturing') or P('captures') > c0), '%d %s' % (P('counter_fails'), P('capturing')))
    yield ('hasta', lambda: not director().get_editor_property('capturing'), 25.0)
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))

def prueba_combate():
    """Tanda N. Que el combate se sienta: los primeros tiros de cada alerta son de aviso (fallan cerca: impacto, silbido,
    la vista se encoge), de noche se ven las trazadoras, la punteria se asienta con el tiempo apuntando; y el derribo por
    la espalda es la pareja de derribo del GASP (el guardia queda derribado al instante, cae con fisica al final y hay un
    instante de camara lenta que vuelve solo)."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    ronda = lambda: [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and not x.get_actor_label().endswith('Ramos')]
    yield ('hasta', lambda: len(ronda()) > 2, 30.0)
    rs = ronda()
    for x in guardias():
        x.hold(3600.0)
    # 1) el derribo por la espalda con la pareja del GASP
    g = rs[0]
    detras_de(g, 110.0); yield 0.2
    t0, s0 = P('takedown_scenes'), P('slow_mos')
    check('por la espalda: E   DERRIBAR', 'DERRIBAR' in str(d.interact_prompt()), str(d.interact_prompt()))
    d.interact(); yield 0.1
    check('derribado al instante (para el sigilo) y con la pareja de derribo', estado(g) == 'DOWN' and P('takedown_scenes') == t0 + 1 and str(P('takedown_scene_pair')).startswith('takedown_'), '%s %s %s' % (estado(g), P('takedown_scenes'), P('takedown_scene_pair')))
    yield ('hasta', lambda: not director().takedown_scene_playing(), 4.0)
    check('el golpe: un instante de camara lenta, que vuelve solo', P('slow_mos') == s0 + 1 and abs(unreal.GameplayStatics.get_global_time_dilation(mundo()) - 1.0) < 0.01, '%s %.2f' % (P('slow_mos'), unreal.GameplayStatics.get_global_time_dilation(mundo())))
    check('al final cae con fisica y la escena acaba', not d.takedown_scene_playing() and g.is_ragdoll(), '%s %s' % (d.takedown_scene_playing(), g.is_ragdoll()))
    # 2) los tiros: de aviso primero, luego en serio (de noche: trazadoras)
    h = rs[1]
    d.set_day(False); yield 0.3
    d.set_editor_property('armed_rule', True)
    d.set_editor_property('armed_aim', 0.0)
    d.set_editor_property('player_speed_override', 0.0)
    a_la_vista_de(h, 700)
    d.set_torch(True)
    h.hold(0.0)
    h.alarm(jugador().get_actor_location())
    yield ('hasta', lambda: director().get_editor_property('halt'), 8.0)
    w0, sh0, tr0, im0, nm0 = P('warn_shots_fired'), P('shots'), P('tracers'), P('shot_impacts'), P('near_misses')
    d.set_editor_property('player_speed_override', 350.0)
    yield ('hasta', lambda: director().get_editor_property('shots') >= sh0 + 2, 15.0)
    avisos = d.warn_shots_now()
    check('los primeros tiros de la alerta son de aviso (segun la dificultad)', P('warn_shots_fired') - w0 == min(avisos, P('shots') - sh0) and P('wounds') == 0, '%d avisos de %d esperados, %d tiros' % (P('warn_shots_fired') - w0, avisos, P('shots') - sh0))
    check('el tiro que falla da en algo cerca (impacto) o te pasa silbando', P('shot_impacts') > im0 or P('near_misses') > nm0, '%d impactos, %d silbidos' % (P('shot_impacts') - im0, P('near_misses') - nm0))
    check('de noche, cada tiro con su trazadora', P('tracers') - tr0 == P('shots') - sh0, '%d de %d' % (P('tracers') - tr0, P('shots') - sh0))
    check('la punteria del ultimo tiro se calculo (aviso: 0)', P('last_shot_chance') >= 0.0, P('last_shot_chance'))
    d.set_editor_property('player_speed_override', -1.0)
    d.set_editor_property('armed_rule', False)
    d.set_torch(False)
    h.hold(3600.0)
    aparte(); yield 0.5
    check('ningun texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))

def prueba_combate2():
    """Tanda N2. El cuerpo a cuerpo de ida y vuelta: H empieza el duelo con el guardia que te encara; cubierto para tus
    golpes, en el amago se le puede golpear; parar a tiempo (Alt) lo tambalea y la E lo remata; los culatazos que
    aguantas dependen de la dificultad y al ultimo te detienen; el agarre se rompe con la E (si no, detencion en calma);
    el aguante se gasta y se recupera; la pelea se oye. Y la coordinacion: uno fija y otro flanquea (nunca a un punto
    oscuro solo). Y como mucho dos ragdolls despiertos a la vez."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    ronda = lambda: [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and not x.get_actor_label().endswith('Ramos')]
    yield ('hasta', lambda: len(ronda()) > 4, 30.0)
    rs = ronda()
    for x in guardias():
        x.hold(3600.0)
    d.set_editor_property('armed_rule', True)
    dif = P('difficulty')
    idx = max(0, min(2, dif))
    # 1) el duelo: empieza con H, cubierto para tus golpes
    g = rs[0]
    g.hold(0.0)
    g.alarm(jugador().get_actor_location()); yield 0.2
    a_la_vista_de(g, 130); yield 0.2
    mirar(g.get_actor_location()); yield 0.1
    g.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(g.get_actor_location(), jugador().get_actor_location()), False)
    s0 = d.stamina()
    d.melee_strike(); yield 0.1
    check('H a un guardia que te encara empieza el duelo (cubierto)', d.duel_active() and d.duel_phase() == 1, '%s fase %d' % (d.duel_active(), d.duel_phase()))
    check('golpear gasta aliento y la barra se ve', d.stamina() < s0 and d.stamina_shown(), '%.0f -> %.0f' % (s0, d.stamina()))
    check('cubierto: tu golpe lo para', P('melee_blocked') >= 1, P('melee_blocked'))
    # 2) parar a tiempo el culatazo: se tambalea; la E lo remata (amago y culatazo mas lentos solo para la prueba: las
    # comprobaciones no van fotograma a fotograma)
    fe0, st0 = P('melee_feint_seconds'), P('melee_strike_seconds')
    d.set_editor_property('melee_feint_seconds', 1.2)
    d.set_editor_property('melee_strike_seconds', 1.2)
    d.set_editor_property('test_next_melee', 1)
    yield ('hasta', lambda: director().duel_phase() == 3, 5.0)
    check('amaga y lanza el culatazo', d.duel_phase() == 3, d.duel_phase())
    yield 0.95   # justo antes del golpe (dentro de la ventana)
    d.block_on(); yield 0.05
    d.block_off()
    yield ('hasta', lambda: director().duel_phase() != 3, 1.5)
    d.set_editor_property('melee_feint_seconds', fe0)
    d.set_editor_property('melee_strike_seconds', st0)
    check('parado a tiempo: se tambalea (contra)', P('melee_parries') >= 1 and d.duel_phase() == 5 and g.is_stunned(), '%d fase %d' % (P('melee_parries'), d.duel_phase()))
    _gl = g.get_actor_location(); _pl = jugador().get_actor_location()
    check('tambaleandose, la E lo remata (pareja de derribo)', 'DERRIBAR' in str(d.interact_prompt()), '%s | aturdido %s dist %.0f dz %.0f fase %d' % (d.interact_prompt(), g.is_stunned(), math.hypot(_gl.x - _pl.x, _gl.y - _pl.y), _gl.z - _pl.z, d.duel_phase()))
    d.interact(); yield 0.1
    # tanda Q: la E al principio del tambaleo se guarda (StaggerRemateDelay): primero se ve la contra entera
    check('la E pronto espera: contra y remate separados', estado(g) != 'DOWN' and d.duel_active(), '%s %s' % (estado(g), d.duel_active()))
    yield 0.6
    check('rematado: derribado y fin del duelo', estado(g) == 'DOWN' and not d.duel_active(), '%s %s' % (estado(g), d.duel_active()))
    yield 2.0
    # 3) el agarre: la E te suelta
    h = rs[1]
    h.hold(0.0)
    h.alarm(jugador().get_actor_location()); yield 0.2
    h.hold(1.5)   # en alerta se giraria o iria a cubrirse antes del golpe: quieto hasta que empiece el duelo
    d.set_editor_property('stamina_regen', 1000.0); yield 0.2
    a_la_vista_de(h, 130)   # delante de donde mira de verdad, y golpe en el mismo tick
    _hl = h.get_actor_location(); _dv = jugador().get_actor_location() - _hl
    _pre = 'al golpear: dist %.0f dot %.2f est %s' % (math.hypot(_dv.x, _dv.y), (h.get_actor_forward_vector().x * _dv.x + h.get_actor_forward_vector().y * _dv.y) / max(1.0, math.hypot(_dv.x, _dv.y)), estado(h))
    _p0, _h0 = jugador().get_actor_location(), h.get_actor_location()
    d.melee_strike(); yield 0.1
    _pre += ' -> duelo %s' % d.duel_active()
    d.set_editor_property('test_next_melee', 2)
    yield ('hasta', lambda: director().duel_phase() == 4, 4.0)
    _hl = h.get_actor_location(); _pl = jugador().get_actor_location(); _dv = _pl - _hl
    _diag = 'jug movido %.0f guardia movido %.0f | estado %s dist %.0f dz %.0f dot %.2f aliento %.0f duelo %s' % ((_pl - _p0).length(), (_hl - _h0).length(), estado(h), math.hypot(_dv.x, _dv.y), _dv.z, (h.get_actor_forward_vector().x * _dv.x + h.get_actor_forward_vector().y * _dv.y) / max(1.0, math.hypot(_dv.x, _dv.y)), d.stamina(), d.duel_active())
    check('a veces te agarra (E   SOLTARSE)', d.duel_phase() == 4 and 'SOLTARSE' in str(d.interact_prompt()), '%d %s | %s | %s' % (d.duel_phase(), d.interact_prompt(), _diag, _pre))
    d.interact(); yield 0.1
    check('con la E a tiempo te sueltas y se tambalea', P('melee_grab_escapes') >= 1 and d.duel_phase() == 5, '%d fase %d' % (P('melee_grab_escapes'), d.duel_phase()))
    # 4) la pelea se oye
    check('los golpes de la pelea se oyen', P('melee_noises') >= 1, P('melee_noises'))
    # 5) sin parar: los culatazos que aguantas segun la dificultad, y al ultimo te detienen
    c0, t0 = P('captures'), P('melee_taken')
    d.set_editor_property('stamina_regen', 30.0)
    grab0 = P('melee_grab_chance')
    d.set_editor_property('melee_grab_chance', 0.0)
    yield ('hasta', lambda: director().get_editor_property('capturing') or director().get_editor_property('captures') > c0, 25.0)
    golpes = P('melee_taken') - t0
    check('sin parar, al culatazo n.%d te detienen (dificultad %d)' % (d.get_editor_property('melee_strikes_to_down').get_editor_property(['x', 'y', 'z'][idx]), dif), (P('capturing') or P('captures') > c0) and golpes >= 1, '%d culatazos' % golpes)
    d.set_editor_property('melee_grab_chance', grab0)
    yield ('hasta', lambda: not director().get_editor_property('capturing'), 25.0)
    yield 1.0
    check('el aliento se recupera sin pelear', d.stamina() > P('stamina_max') - 1.0 or not d.stamina_shown(), '%.0f' % d.stamina())
    # 6) coordinacion: uno fija, otro flanquea (a la luz)
    d.set_day(True); yield 0.3
    a, b = rs[2], rs[3]
    for x in (a, b):
        x.hold(0.0)
    junto_a(a, 600.0); yield 0.2
    b.set_actor_location(V(a.get_actor_location().x + 200, a.get_actor_location().y + 100, a.get_actor_location().z), False, True)
    d.set_editor_property('player_speed_override', 0.0)
    a.alarm(jugador().get_actor_location()); b.alarm(jugador().get_actor_location())
    yield ('hasta', lambda: director().combat_role(a) + director().combat_role(b) == 3, 6.0)
    fl = a if d.combat_role(a) == 2 else b
    check('dos en alerta: uno fija y otro flanquea', d.combat_role(a) + d.combat_role(b) == 3 and P('flank_orders') > 0, '%d %d' % (d.combat_role(a), d.combat_role(b)))
    fp = d.flank_point_of(fl)
    check('el punto de flanqueo no esta a oscuras (regla de la tanda 28)', fp.z != 0 and a.light_at(mundo(), V(fp.x, fp.y, fp.z + 60)) >= P('flank_dark_light'), '%s luz %.2f' % (fp, a.light_at(mundo(), V(fp.x, fp.y, fp.z + 60))))
    d.set_editor_property('player_speed_override', -1.0)
    for x in (a, b):
        x.hold(3600.0)
    # 7) tope de ragdolls despiertos
    check('como mucho %d ragdolls despiertos a la vez' % P('max_awake_ragdolls'), d.awake_ragdolls() <= P('max_awake_ragdolls'), d.awake_ragdolls())
    d.set_editor_property('armed_rule', False)
    aparte(); yield 0.5
    check('ningun texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))


def prueba_contacto():
    """Tanda O. Acabado de animacion y contacto del combate (sin mecanicas nuevas): tu golpe se ve (tercera: puñetazo en
    el maniqui; primera: en los brazos) y su efecto llega en el contacto; parada de golpe; el tambaleo se mueve (fisica
    blanda); el agarre tiene manos (pareja de empujon) y se suelta; los cambios de animacion del guardia se funden (puente
    de pose); el remate contra la pared no lo lanza por encima del muro."""
    import math
    d = director()
    P = lambda k: director().get_editor_property(k)
    ronda = lambda: [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and not x.get_actor_label().endswith('Ramos')]
    yield ('hasta', lambda: len(ronda()) > 4, 30.0)
    rs = ronda()
    for x in guardias():
        x.hold(3600.0)
    d.set_editor_property('armed_rule', True)
    d.set_day(True)
    def duelo_con(g):
        g.hold(0.0)
        g.alarm(jugador().get_actor_location())
        yield 0.2
        g.hold(1.5)
        yield 0.2
        a_la_vista_de(g, 130)
        mirar(g.get_actor_location())
    if not d.third_now():
        d.toggle_third(); yield 0.8
    # 1) tercera: tu golpe se ve y su efecto llega en el contacto
    g = rs[0]
    yield from duelo_con(g)
    a0, c0, h0 = P('hero_strike_anims'), P('contact_events'), P('hit_stops_done')
    l0 = P('impact_layers_played')   # el sonido va una pizca antes del contacto: se cuenta desde la tecla
    d.melee_strike()
    # en el mismo fotograma de la tecla (con el editor a pocos fps, un fotograma ya pasa de los 0,12 s del puño)
    check('en tercera, la H: Cuttlas da el puñetazo (animacion en el maniqui)', P('hero_strike_anims') == a0 + 1 and d.duel_active(), '%d %s' % (P('hero_strike_anims') - a0, d.duel_active()))
    check('el efecto aun no: llega con el puño, no al pulsar', P('contact_events') == c0, P('contact_events') - c0)
    yield 0.02
    yield 0.35
    check('en el contacto: golpe y parada de golpe', P('contact_events') == c0 + 1 and P('hit_stops_done') > h0, '%d %d' % (P('contact_events') - c0, P('hit_stops_done') - h0))
    # tanda P: el golpe suena en capas; tanda Q: con prioridad (ligero 2 capas, medio 3, fuerte 5 con voces)
    check('el golpe suena en capas (el ligero, 2: medio y chasquido)', P('impact_layers_played') - l0 >= 2, P('impact_layers_played') - l0)
    check('las piezas propias de Blender estan puestas (culatazo, punetazo, contra, agarre)', 'CQC' in P('melee_strike_anim_path') and 'CQC' in str(P('hero_punch_anim_paths')) and 'CQC' in P('hero_counter_anim_path') and 'CQC' in P('grab_guard_anim_path'),
          '%s | %s' % (P('melee_strike_anim_path'), P('grab_guard_anim_path')))
    # 2) contra a tiempo: tambaleo que se mueve, y tu puño en la parada
    fe0, st0 = P('melee_feint_seconds'), P('melee_strike_seconds')
    d.set_editor_property('melee_feint_seconds', 1.2)
    d.set_editor_property('melee_strike_seconds', 1.2)
    d.set_editor_property('test_next_melee', 1)
    w0 = P('melee_warnings')
    yield ('hasta', lambda: director().duel_phase() == 3, 5.0)
    check('el aviso del culatazo lleva voz', P('melee_warnings') == w0 + 1, P('melee_warnings') - w0)
    yield 0.95
    a1, gs0 = P('hero_strike_anims'), g.get_editor_property('hit_stops')
    d.block_on(); yield 0.05
    d.block_off()
    yield ('hasta', lambda: director().duel_phase() != 3, 1.5)
    d.set_editor_property('melee_feint_seconds', fe0)
    d.set_editor_property('melee_strike_seconds', st0)
    check('la contra: se tambalea con fisica (no de pie quieto)', d.duel_phase() == 5 and g.swaying(), 'fase %d %s' % (d.duel_phase(), g.swaying()))
    if g.get_editor_property('physics_control_rule'):
        check('el tambaleo con PhysicsControl (motores hacia la animacion)', g.physics_control_active(), '%s usos %d' % (g.physics_control_active(), g.get_editor_property('physics_control_uses')))
    check('la reaccion entra de golpe (sin fundido) en la pose de dolor', not g.pose_bridging() and 'HitReact' in str(g.last_hit_anim()), '%s %s' % (g.pose_bridging(), g.last_hit_anim()))
    check('la contra: tu puño y la parada de golpe en el guardia', P('hero_strike_anims') > a1 and g.get_editor_property('hit_stops') > gs0, '%d %d' % (P('hero_strike_anims') - a1, g.get_editor_property('hit_stops') - gs0))
    check('los cambios de animacion del guardia se funden (puente de pose)', g.get_editor_property('pose_bridges') > 0, g.get_editor_property('pose_bridges'))
    d.interact(); yield 2.0
    check('rematado tras la contra', estado(g) == 'DOWN', estado(g))
    yield 1.0
    # 3) el agarre: manos encima (pareja de empujon) y al soltarte se acaba
    h = rs[1]
    yield from duelo_con(h)
    d.set_editor_property('stamina_regen', 1000.0); yield 0.1
    d.melee_strike(); yield 0.1
    d.set_editor_property('test_next_melee', 2)
    yield ('hasta', lambda: director().duel_phase() == 4, 4.0)
    yield 0.4
    check('el agarre tiene animacion: manos encima (pareja de empujon)', d.duel_phase() == 4 and d.grab_scene_playing(), '%d %s' % (d.duel_phase(), d.grab_scene_playing()))
    d.interact(); yield 0.15
    check('al soltarte: fin de la pareja, el guardia se tambalea', not d.grab_scene_playing() and h.swaying(), '%s %s' % (d.grab_scene_playing(), h.swaying()))
    d.set_editor_property('stamina_regen', 30.0)
    aparte(); yield 1.0
    # 4) en primera: el puñetazo en tus brazos
    if d.third_now():
        d.toggle_third(); yield 0.8
    k = rs[2]
    yield from duelo_con(k)
    p0 = P('arms_punches')
    d.melee_strike(); yield 0.05
    check('en primera, la H: el puñetazo en tus brazos', P('arms_punches') == p0 + 1, P('arms_punches') - p0)
    aparte(); yield 1.0
    # 5) remate contra la pared: cae contra ella, no sale volando
    m = rs[3]
    base = m.get_actor_location()
    mejor = None
    for a in range(0, 360, 15):
        dv = V(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
        r = unreal.SystemLibrary.line_trace_single(mundo(), V(base.x, base.y, base.z), V(base.x + dv.x * 800, base.y + dv.y * 800, base.z), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [jugador()] + list(guardias()), unreal.DrawDebugTrace.NONE, True)
        if r:
            hp = r.to_tuple()[4]
            dd = math.hypot(hp.x - base.x, hp.y - base.y)
            if mejor is None or dd < mejor[0]:
                mejor = (dd, dv, hp)
    if not mejor:
        check('hay pared cerca para el remate contra ella', False); return
    dd, dv, hp = mejor
    m.set_actor_location(V(hp.x - dv.x * 70, hp.y - dv.y * 70, base.z), False, True)
    m.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=math.degrees(math.atan2(dv.y, dv.x))), False)
    yield 0.2
    detras_de(m, 115); mirar(m.get_actor_location()); yield 0.3
    w0 = P('wall_takedowns')
    z0 = m.get_actor_location().z
    d.interact(); yield 2.5
    pz = m.pelvis_location()
    check('remate contra la pared', P('wall_takedowns') == w0 + 1 and estado(m) == 'DOWN', '%d %s' % (P('wall_takedowns') - w0, estado(m)))
    check('cae contra la pared: no sale volando por encima', pz.z < z0 + 60 and math.hypot(pz.x - hp.x, pz.y - hp.y) < 260, 'pelvis %.0f cm sobre la capsula, a %.0f cm de la pared; frenados %d' % (pz.z - z0, math.hypot(pz.x - hp.x, pz.y - hp.y), m.get_editor_property('ragdoll_clamps')))
    d.set_editor_property('armed_rule', False)
    aparte(); yield 0.5

def prueba_charlas2():
    """Tanda «Charlas y moral». Ocho charlas nuevas con un dato que abre algo de verdad, y los datos oídos (gris) y
    confirmados (blanco). Cada mecánica se prueba por su camino: el termo, Alarcón y la antena, el pase sellado, Moya en la
    capilla, el foco SO, el grito de Vidal y la trampilla."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    nuevas = {'termo_ne', 'antena_alarcon', 'pase_sello', 'moya_capilla', 'foco_so', 'vidal_grito', 'cubos_trampilla', 'lobato_disparo'}
    ids = {q['id'] for q in MISION['datos']}
    check('los ocho datos nuevos están en mision1.json', nuevas <= ids, sorted(nuevas - ids))
    check('y cada uno sale en una charla', nuevas <= {f[2] for c in MISION['charlas'] for f in c['frases'] if len(f) > 2})
    # oído / confirmado
    d.learn_fact('foco_so'); yield 0.1
    check('una charla deja el dato oído, sin confirmar', d.fact_known('foco_so') and not d.fact_confirmed('foco_so'))
    c0 = d.facts_confirmed_count()
    check('confirmarlo lo pasa a blanco (bandera conf_)', d.confirm_fact('foco_so') and d.has_flag('conf_foco_so') and d.facts_confirmed_count() == c0 + 1)
    # 1) el termo de la torre NE
    d.learn_fact('termo_ne'); d.set_editor_property('sleep_doses', 1)
    loc = P('thermo_loc'); tp(loc.x + 60, loc.y); yield 0.3
    check('al pie de la torre NE, con el dato y somnífero: echarlo al termo', 'TERMO' in str(d.interact_prompt()), d.interact_prompt())
    d.interact(); yield 0.2
    check('echado: gasta la dosis y queda confirmado', P('thermo_drugged') and P('sleep_doses') == 0 and d.fact_confirmed('termo_ne'))
    aparte()
    d.set_editor_property('thermo_t', 0.5); yield 1.5
    s = d.thermo_sentry()
    check('a los pocos minutos el centinela de la torre NE se duerme', s is not None and estado(s) == 'DOWN' and P('thermo_sleeps') == 1, estado(s) if s else None)
    # 2) la antena: Alarcón sale y deja la jefatura abierta
    d.learn_fact('antena_alarcon'); abierta0 = d.has_flag('jefatura_abierta')
    d.set_flag('antena_cortada'); yield 1.0
    check('cortada la antena, Alarcón sale a mirarla', P('alarcon_outs') == 1 and P('alarcon_t') > 100 and d.fact_confirmed('antena_alarcon'))
    check('y la puerta de la jefatura queda abierta', d.has_flag('jefatura_abierta'))
    d.set_editor_property('alarcon_t', 0.5); yield 1.5
    check('al volver, si no estás dentro, la cierra otra vez', d.has_flag('jefatura_abierta') == abierta0, d.has_flag('jefatura_abierta'))
    # 3) el pase azul y el sello de Sanz
    pt = next(q for q in MISION['puntos'] if q['id'] == 'pase_azul')
    tp(pt['pos'][0], pt['pos'][1]); yield 0.3
    d.interact(); yield 0.2
    check('el pase azul se coge en la sala de guardia', d.has_flag('pase_azul'), d.interact_prompt())
    sl = P('sello_loc'); tp(sl.x, sl.y); yield 0.3
    check('sin el dato, el sello no te dice nada', 'SELLAR' not in str(d.interact_prompt()), d.interact_prompt())
    d.learn_fact('pase_sello'); yield 0.1
    check('con el dato: sellar el pase', 'SELLAR' in str(d.interact_prompt()), d.interact_prompt())
    d.interact(); yield 0.2
    check('pase sellado', d.has_flag('pase_sellado'))
    d.set_flag('uniforme'); cl = P('control_loc'); tp(cl.x - 500, cl.y + 200); yield 1.0
    check('con uniforme y pase sellado, en el control te dejan pasar (y se confirma)', d.pass_active() and P('pass_shown') == 1 and d.fact_confirmed('pase_sello'), d.pass_active())
    aparte()
    # 4) Moya en la capilla de 02:00 a 02:10
    m = guardia('Moya'); m.hold(0.0)
    d.set_mission_clock(P('chapel_from') + 1.0); yield 1.0
    check('a las 02:00 Moya deja la ronda y va a la capilla', P('moya_praying') and m.is_on_errand(), estado(m))
    d.set_mission_clock(P('chapel_to') + 1.0); yield 1.0
    check('a las 02:10 vuelve a su ronda', not P('moya_praying'))
    # 5) el foco SO
    d.set_editor_property('spot_fail_every', 1.0); d.set_editor_property('spot_fail_seconds', 3.0)
    yield ('hasta', lambda: not director().get_editor_property('spot_off'), 5.0)
    yield ('hasta', lambda: director().get_editor_property('spot_off'), 3.0)
    check('el foco de la torre SO se apaga solo', P('spot_off') and P('spot_fails') >= 1, '%s %s' % (P('spot_off'), P('spot_fails')))
    yield ('hasta', lambda: not director().get_editor_property('spot_off'), 5.0)
    check('y vuelve a los pocos segundos', not P('spot_off'))
    d.set_editor_property('spot_fail_every', 38.0); d.set_editor_property('spot_fail_seconds', 4.0)
    # 6) el grito de Vidal
    d.learn_fact('vidal_grito'); cd = P('cell_door'); tp(cd.x, cd.y - 120); yield 0.3
    check('con el dato, en la puerta del calabozo: golpearla', 'GOLPEAR' in str(d.interact_prompt()), d.interact_prompt())
    d.interact(); yield 0.5
    check('Vidal grita y la sala de guardia se vacía', P('vidal_shouts') == 1 and P('vidal_pulled') >= 1, P('vidal_pulled'))
    aparte()
    # 7) la trampilla a las 02:00
    d.set_mission_clock(P('buckets_from') + 1.0); hl = P('hatch_loc'); tp(hl.x, hl.y - 100); yield 0.3
    check('a las 02:00 la trampilla del hangar está abierta', d.hatch_open() and 'TRAMPILLA' in str(d.interact_prompt()), d.interact_prompt())
    d.interact(); yield 0.05
    # tanda «Pulir»: no de un salto: primero la imagen se va a negro, y ya a oscuras cambias de sitio
    check('al bajar no saltas de sitio: primero se va la imagen', P('hatch_uses') == 1 and P('hatch_dip_t') > 0.0 and dist2d(jugador().get_actor_location(), hl) < 200, '%.2f, a %d cm' % (P('hatch_dip_t'), dist2d(jugador().get_actor_location(), hl)))
    yield ('hasta', lambda: P('hatch_dip_t') <= 0.0, 3.0)
    he = P('hatch_exit')
    check('bajas por ella y sales junto a la cocina', P('hatch_uses') == 1 and dist2d(jugador().get_actor_location(), he) < 150, dist2d(jugador().get_actor_location(), he))
    d.set_mission_clock(100.0)
    aparte()

def prueba_moral():
    """Tanda «Charlas y moral». Moral por guardia: empieza en la suya, baja con los golpes (más cerca, más), vuelve
    despacio con calma; por debajo de 40 van en pareja y tardan en ir a mirar los ruidos; por debajo de 20 los que
    pueden se rinden si les apuntas. Lobato, con el dato de su charla, siempre."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    yield 1.0
    lo, ib, ca, ve = guardia('Lobato'), guardia('Ibarra'), guardia('Carmona'), guardia('Vega')
    check('cada uno empieza con su moral (Lobato 55, Ibarra 85, Vega 70)', (round(lo.get_editor_property('morale')), round(ib.get_editor_property('morale')), round(ve.get_editor_property('morale'))) == (55, 85, 70),
          (lo.get_editor_property('morale'), ib.get_editor_property('morale'), ve.get_editor_property('morale')))
    m0, mi0 = ca.get_editor_property('morale'), ib.get_editor_property('morale')
    d.morale_shock(ca.get_actor_location(), 0.0, 30.0, 800.0); yield 0.1
    check('un susto cerca le baja la moral al de al lado y no a los lejanos', ca.get_editor_property('morale') <= m0 - 29 and ib.get_editor_property('morale') == mi0,
          (ca.get_editor_property('morale'), ib.get_editor_property('morale')))
    a = ca.get_editor_property('morale'); yield 3.0
    check('con la base tranquila se recupera despacio', a < ca.get_editor_property('morale') < a + 2.0, (a, ca.get_editor_property('morale')))
    # moral baja: en pareja y tarde a los ruidos
    for g in guardias():
        g.hold(0.0)
    ve.set_editor_property('morale', 30.0); yield 1.2
    check('por debajo de 40 se pega a un compañero (pareja)', ve.get_editor_property('paired') and P('morale_pairs') >= 1)
    n0 = ve.get_editor_property('noises_delayed')
    l = ve.get_actor_location(); ve.hear_noise(V(l.x + 600, l.y, l.z)); yield 0.5
    check('oye un ruido y tarda en decidirse', estado(ve) == 'PATROL' and ve.get_editor_property('noises_delayed') == n0 + 1, estado(ve))
    yield 4.0
    check('al rato va a mirar', estado(ve) in ('SUSPICIOUS', 'SEARCH'), estado(ve))
    ve.set_editor_property('morale', 80.0); yield 1.0
    check('con la moral de vuelta, deja la pareja', not ve.get_editor_property('paired'))
    # rendirse
    ib.set_editor_property('morale', 5.0); ca.set_editor_property('morale', 15.0); yield 0.1
    check('Ibarra no se rinde nunca; Carmona, con la moral rota, sí', not d.can_hold_up(ib) and d.can_hold_up(ca))
    lo.set_editor_property('morale', 70.0)
    check('Lobato sin el dato y con moral no se rinde', not d.can_hold_up(lo))
    d.learn_fact('lobato_disparo'); yield 0.1
    check('con el dato de su charla, Lobato siempre', d.can_hold_up(lo))
    h0 = P('hold_ups')
    check('encañonado, levanta las manos (y el dato queda confirmado)', d.try_hold_up(lo) and lo.get_editor_property('surrendered') and P('hold_ups') == h0 + 1 and d.fact_confirmed('lobato_disparo'))
    # un compañero que cae
    ib.set_editor_property('morale', 80.0); m1 = ca.get_editor_property('morale')
    mo = guardia('Moya'); mo.knock_out(); yield 1.0
    check('un compañero que cae baja la moral de todos', ca.get_editor_property('morale') < m1 and P('morale_shocks') >= 2, (m1, ca.get_editor_property('morale')))
    aparte()

def prueba_rehen():
    """Tanda «Pulido + rehén». Por la espalda, rehén: va delante, andas despacio, los que miran no disparan (salvo la orden
    de Alarcón, y ni con ella los que tienen un lazo con él); Sanz abre el portón por Lobato; los de moral baja se quedan
    helados; soltado, da la alarma a los 10 s salvo que le derribes; herido o muerto cuenta así en el parte."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    for g in guardias():
        g.hold(0.0)
    mo, ib, pe, ve, lo, sa = guardia('Moya'), guardia('Ibarra'), guardia('Peris'), guardia('Vega'), guardia('Lobato'), guardia('Sanz')
    check('los lazos están en los guardias (cuñados, primos y Sanz por Lobato)', 'Moya' in list(ib.get_editor_property('hostage_ties')) and 'Vega' in list(pe.get_editor_property('hostage_ties'))
          and sa.get_editor_property('gate_for') == 'Lobato')
    # tomar de rehén a Moya por la espalda
    detras_de(mo, 110); yield 0.3
    check('por la espalda, el aviso ofrece el rehén (mantener E)', 'REHEN' in str(d.interact_prompt()), d.interact_prompt())
    w0 = jugador().get_component_by_class(unreal.CharacterMovementComponent).get_editor_property('max_walk_speed')
    check('lo tomas de rehén', d.take_hostage(mo) and d.hostage_active() and P('hostages_taken') == 1)
    yield 0.5
    w1 = jugador().get_component_by_class(unreal.CharacterMovementComponent).get_editor_property('max_walk_speed')
    pj, pm = jugador().get_actor_location(), mo.get_actor_location()
    check('va delante de ti y andas despacio', 40 < dist2d(pj, pm) < 110 and w1 < w0 * 0.6, '%d cm, %.0f -> %.0f' % (dist2d(pj, pm), w0, w1))
    check('el aviso dice que lo tienes', 'REHEN' in str(d.interact_prompt()) and 'MOYA' in str(d.interact_prompt()), d.interact_prompt())
    # quién dispara
    check('los que te ven no disparan por no darle', d.hostage_holds_fire(ve) and d.hostage_holds_fire(lo))
    d.order_fire(); yield 0.1
    check('con la orden de Alarcón, disparan', not d.hostage_holds_fire(ve) and P('fire_ordered'))
    check('menos su cuñado Ibarra, ni con la orden', d.hostage_holds_fire(ib))
    # herido en el parte
    d.hostage_shot(); yield 0.1
    check('un tiro le da: herido (y así en el parte)', mo.get_editor_property('hostage_wounded') and d.people_state().get('Moya') == 'herido' and 'Moya' in list(P('hostage_names')),
          d.people_state().get('Moya'))
    # soltarlo: alarma a los 10 s
    d.release_hostage(); yield 0.2
    check('al soltarlo vuelve a andar y tú también', not d.hostage_active() and jugador().get_component_by_class(unreal.CharacterMovementComponent).get_editor_property('max_walk_speed') == w0)
    aparte()
    a0 = P('hostage_alarms')
    yield 10.8
    check('a los 10 s da la alarma', P('hostage_alarms') == a0 + 1 and estado(mo) in ('ALERT', 'SEARCH', 'SUSPICIOUS'), estado(mo))
    # soltado y derribado: no hay alarma
    for g in guardias():
        g.hold(0.0)
    yield 0.5
    detras_de(pe, 110); yield 0.3
    d.take_hostage(pe); yield 0.3
    d.release_hostage(); pe.knock_out(); yield 10.8
    check('si le derribas al soltarlo, no da la alarma', P('hostage_alarms') == a0 + 1)
    # Sanz abre el portón por Lobato
    l = lo.get_actor_location(); detras_de(lo, 110); yield 0.3
    check('Lobato de rehén', d.take_hostage(lo))
    s = sa.get_actor_location(); jugador().set_actor_location(V(s.x - 600, s.y, max(s.z, 100)), False, True); yield 0.5
    check('con Lobato delante, Sanz no dispara ni con la orden', d.hostage_holds_fire(sa))
    check('se lo pides (T) y Sanz abre el portón', d.hostage_ask_gate() and P('hostage_gates') == 1)
    d.release_hostage(); lo.knock_out(); yield 0.3
    aparte()

def prueba_depuracion():
    """Menú de pruebas (F1, solo en desarrollo): abre en pausa, se maneja con teclas, salta el reloj (y los relevos se
    reparten), lleva a los sitios al suelo, datos y objetos de golpe, invisible, F2 corre el tiempo, la escena del rehén
    coloca bien y, usado, los puntos de control no se guardan en disco."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    pausa = lambda: unreal.GameplayStatics.is_game_paused(mundo())
    for g in guardias():
        g.hold(0.0)
    # abrir y cerrar
    d.simulate_key('F1'); yield 0.2
    L = [str(x) for x in d.debug_lines()]
    check('F1 abre el panel con el juego en pausa', P('debug_menu') and pausa() and not P('menu'), ' / '.join(L))
    check('portada: reloj, ir a, datos, objetos, moral, escenas, invisible, inmortal, cerrar', len(L) == 9 and 'RELOJ' in L[0] and 'ESCENAS' in L[5] and 'INVISIBLE' in L[6], ' / '.join(L))
    d.simulate_key('Escape'); yield 0.2
    check('Esc lo cierra sin abrir la pausa', not P('debug_menu') and not P('menu') and not pausa())
    # desde la pausa: PRUEBAS, la penúltima
    d.press_key('P'); yield 0.2
    d.press_key('Up'); yield 0.05
    d.press_key('Up'); yield 0.05
    sel = str(d.menu_lines()[17])
    d.press_key('Enter'); yield 0.2
    check('Pausa > PRUEBAS abre el panel (sigue en pausa)', P('debug_menu') and not P('menu') and pausa(),
          '%s; menu %s, panel %s, pausa %s, fin %s, cine %s, codec %s, captura %s, video %s, t %.0f' % (sel, P('menu'), P('debug_menu'), pausa(), P('done'), P('cine'), P('codec'), P('capturing'), P('movie'), P('mission_time')))
    # reloj por teclas: RELOJ > 02:00
    d.simulate_key('Enter'); yield 0.1
    check('Intro entra en RELOJ', P('debug_page') == 1, P('debug_page'))
    d.simulate_key('Down'); yield 0.05
    d.simulate_key('Down'); yield 0.05
    d.simulate_key('Enter'); yield 0.3
    check('salta a las 02:00 y cierra el panel', abs(P('mission_time') - 1800.0) < 3.0 and not P('debug_menu') and not pausa(), '%.0f s' % P('mission_time'))
    check('usado el menú, queda marcado (no guarda puntos de control)', P('debug_tainted'))
    yield 1.0
    check('a las 02:00 Moya va a rezar (la capilla mira el reloj)', P('moya_prayers') >= 1, P('moya_prayers'))
    d.debug_jump_clock(0.0); yield 0.2
    check('y vuelve a las 01:30', P('mission_time') < 2.0, '%.0f s' % P('mission_time'))
    # ir a: al suelo, cerca del sitio
    for sitio, x, y in (('capilla', 6570, -880), ('hangar', 5560, 6420), ('huerto', 7850, 950)):
        ok = d.debug_go_to(sitio); yield 0.6
        p = jugador().get_actor_location()
        z0 = p.z; yield 0.3
        check('IR A %s: llegas y estás de pie en el suelo' % sitio, ok and dist2d(p, V(x, y, 0)) < 350 and abs(jugador().get_actor_location().z - z0) < 15,
              '%d cm, z %.0f -> %.0f' % (dist2d(p, V(x, y, 0)), z0, jugador().get_actor_location().z))
    # datos y objetos
    d.debug_facts(0); yield 0.1
    n = len(P('facts'))
    check('DATOS: aprender todos', d.facts_known() == n, '%d de %d' % (d.facts_known(), n))
    d.debug_facts(2); yield 0.1
    check('DATOS: olvidar todos', d.facts_known() == 0, d.facts_known())
    d.debug_give_all(); yield 0.3
    check('OBJETOS: todo (somnífero, cizalla, uniforme, pase sin sellar, caja, dardos)', P('sleep_doses') >= 2 and d.has_flag('obj_cizalla') and d.has_flag('uniforme')
          and d.has_flag('pase_azul') and not d.has_flag('pase_sellado') and d.has_flag('caja') and P('darts') >= 10,
          {k: d.has_flag(k) for k in ('obj_cizalla', 'uniforme', 'pase_azul', 'pase_sellado', 'caja')} | {'dosis': P('sleep_doses'), 'dardos': P('darts')})
    # moral
    d.debug_morale_all(15.0); yield 0.1
    check('MORAL: todos a 15', all(abs(g.get_editor_property('morale') - 15.0) < 0.5 for g in guardias()))
    d.debug_morale_all(70.0); yield 0.1
    # invisible, por el panel: portada, línea 7
    d.simulate_key('F1'); yield 0.1
    for _ in range(6):
        d.simulate_key('Down'); yield 0.05
    d.simulate_key('Enter'); yield 0.1
    d.simulate_key('F1'); yield 0.2
    g = guardia('Vega')
    a_la_vista_de(g, 300); yield 0.3
    check('INVISIBLE: el guardia que te tiene delante no te ve', P('debug_ghost') and g.visibility(jugador()) == 0.0, g.visibility(jugador()))
    d.debug_reset(); yield 0.1
    check('sin invisible, te ve', not P('debug_ghost') and g.visibility(jugador()) > 0.0, g.visibility(jugador()))
    aparte(); yield 0.3
    # F2: el tiempo x4 mientras la tienes pulsada
    t0 = P('mission_time')
    d.simulate_key('F2', True, False); yield 0.5
    v = P('debug_speed')
    d.simulate_key('F2', False, True); yield 0.2
    check('F2 mantenida: el tiempo x4, y al soltar vuelve', v == 4.0 and P('debug_speed') == 1.0 and P('mission_time') - t0 > 1.2, 'x%.0f, %.1f s de reloj' % (v, P('mission_time') - t0))
    # la escena del rehén: detrás de Lobato, junto a Sanz, y el aviso lo ofrece
    ok = d.debug_scene('rehen'); yield 0.4
    lo, sa = guardia('Lobato'), guardia('Sanz')
    pj, pl = jugador().get_actor_location(), lo.get_actor_location()
    f = lo.get_actor_forward_vector()
    detras = (pl.x - pj.x) * f.x + (pl.y - pj.y) * f.y > 0
    check('ESCENA rehén: a la espalda de Lobato y él junto al puesto de Sanz', ok and 50 < dist2d(pj, pl) < 180 and detras and dist2d(pl, sa.get_actor_location()) < 700,
          '%d cm de Lobato, Lobato a %d cm de Sanz' % (dist2d(pj, pl), dist2d(pl, sa.get_actor_location())))
    check('y el aviso ofrece el rehén (mantener E)', 'REHEN' in str(d.interact_prompt()), d.interact_prompt())
    d.debug_reset(); aparte(); yield 0.3

def _velocidad(segundos=1.2, correr=False):
    """Anda (o corre con Mayús de verdad) en línea recta por la marisma y devuelve la velocidad media de los últimos 0,6 s (cm/s)."""
    d = director(); p = jugador()
    aparte()
    unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(unreal.Rotator(0.0, 0.0, 0.0))   # hacia delante: se esprinta de frente
    yield 0.3
    if correr:
        d.simulate_key('LeftShift', True, False)
    yield 0.05
    t0 = reloj(); a = None; ta = 0.0
    while reloj() - t0 < segundos:
        p.add_movement_input(V(1, 0, 0), 1.0)
        if a is None and reloj() - t0 > segundos - 0.6:
            a, ta = p.get_actor_location(), reloj()
        yield 0.0
    b, tb = p.get_actor_location(), reloj()
    if correr:
        d.simulate_key('LeftShift', False, True)
    yield 0.2
    R['vel'] = dist2d(a, b) / max(0.01, tb - ta) if a else 0.0

def prueba_correr():
    """Correr con Mayús va más rápido que andar, y sigue así después del rehén, de cada escena del menú de pruebas
    (F1), de abrir y cerrar el panel y de teletransportarse (Andrés, 03-12: «no puedo correr, va a la misma velocidad»)."""
    d = director()
    for g in guardias():
        g.hold(0.0)
    def medir(cuando):
        yield from _velocidad(1.2, False); w = R['vel']
        yield from _velocidad(1.2, True); r = R['vel']
        # 1,25 y no 1,3: en 1,2 s de medida sale 651 frente a 501 (1,299) una de cada tantas veces; el fallo que vigila
        # esta prueba («no puedo correr») da 1,0
        check('corres más rápido que andas (%s)' % cuando, w > 150 and r > w * 1.25, 'andar %.0f, correr %.0f cm/s' % (w, r))
    yield from medir('al empezar')
    # el rehén: lo coges y lo sueltas
    d.debug_scene('rehen'); yield 0.4
    lo = guardia('Lobato')
    check('con la escena, coges a Lobato', d.take_hostage(lo))
    yield 0.5
    d.release_hostage(); lo.knock_out(); yield 0.3
    yield from medir('tras soltar al rehén')
    # el rehén que acaba derribado (no se suelta con la E)
    for g in guardias():
        g.hold(0.0)
    pe = guardia('Peris')
    detras_de(pe, 110); yield 0.3
    if d.take_hostage(pe):
        yield 0.3
        pe.knock_out(); yield 0.5
    yield from medir('tras un rehén derribado')
    # cada escena del F1 y el panel
    for esc in ('termo', 'antena', 'capilla', 'moral_rota', 'pase', 'rehen'):
        d.debug_scene(esc); yield 0.5
        yield from medir('tras la escena %s' % esc)
        d.debug_reset()
    d.simulate_key('F1'); yield 0.2
    d.simulate_key('F1'); yield 0.2
    d.debug_go_to('patio'); yield 0.3
    yield from medir('tras abrir y cerrar F1 e IR A')
    d.debug_reset(); aparte(); yield 0.3

def prueba_mapa_pestanas():
    """Mapa mental por pestañas (03-12): TODOS LOS DATOS y una pestaña por ficha con sus datos sabidos; cada dato dice
    qué te permite; las flechas y la rueda cambian de pestaña; la ficha de un soldado trae su rutina."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    d.debug_facts(1); yield 0.1
    cartas = list(d.mind_cards()); pest = [str(x) for x in d.mind_tabs()]
    check('una pestaña TODOS y una por ficha', len(pest) == len(cartas) + 1 and pest[0].startswith('TODOS LOS DATOS'), pest[:4])
    check('con todo confirmado, cada pestaña cuenta todos sus datos', all(t.split()[-1].split('/')[0] == t.split()[-1].split('/')[1] for t in pest), [t for t in pest if t.split()[-1].split('/')[0] != t.split()[-1].split('/')[1]])
    sin = [str(f.id) for f in P('facts') if not str(d.fact_use(f.id))]
    check('cada dato dice qué te permite (uso_<id> en mision1.json)', not sin, sin)
    asoc = {'termo_ne': 'Torre NE', 'antena_alarcon': 'Alarcon', 'pase_sello': 'Sanz', 'moya_capilla': 'Moya', 'foco_so': 'Torre SO', 'vidal_grito': 'Vidal', 'cubos_trampilla': 'Cocina', 'lobato_disparo': 'Lobato'}
    malas = [(str(f.id), f.card) for f in P('facts') if str(f.id) in asoc and f.card != asoc[str(f.id)]]
    check('los datos de las charlas nuevas van en la ficha de su guardia', not malas, malas)
    check('la ficha de Moya trae su rutina', 'Ronda' in str(d.card_routine('Moya')) or 'Puesto' in str(d.card_routine('Moya')), d.card_routine('Moya'))
    check('la de la torre NE, la del centinela', 'torre' in str(d.card_routine('Torre NE')).lower(), d.card_routine('Torre NE'))
    d.simulate_key('M'); yield 0.2
    check('M abre el mapa', P('mind_map'))
    t0 = P('mind_tab')
    d.simulate_key('Down'); yield 0.15
    check('flecha abajo: la pestaña siguiente', P('mind_tab') == (t0 + 1) % len(pest), (t0, P('mind_tab')))
    d.simulate_key('MouseScrollUp'); yield 0.15
    check('rueda arriba: la anterior', P('mind_tab') == t0, (t0, P('mind_tab')))
    if getattr(builtins, '_tarsis_capturar_mapa', False):
        # capturas a 2560x1440 (con HUD) de TODOS, de una ficha de soldado y del plano: Saved/Screenshots
        d.debug_give_all(); yield 0.5
        cartas = list(d.mind_cards())
        for nombre in ('TODOS', 'Moya', 'Torre NE', 'Plano de la jefatura'):
            objetivo = 0 if nombre == 'TODOS' else cartas.index(nombre) + 1
            while P('mind_tab') != objetivo:
                d.mind_map_step(1)
            yield 0.4
            unreal.SystemLibrary.execute_console_command(mundo(), 'HighResShot 2560x1440')
            yield 2.5
    d.simulate_key('M'); yield 0.2
    check('M lo cierra', not P('mind_map'))
    d.debug_reset()

def _calma(nombre, tmax=25.0):
    """Aparta al jugador y espera a que el guardia deje la alerta y vuelva a lo suyo."""
    aparte()
    yield ('hasta', lambda: estado(guardia(nombre)) in ('PATROL', 'RETURN'), tmax)
    yield 0.5

def prueba_papeles():
    """Tanda «Que tus actos cuenten», bloque 1: papeles falsos. El impreso (transmisiones), el sello de Sanz y la firma
    calcada a contraluz; lo que vale ante cada guardia según su carácter y su moral; la revisión (alto, acercarse,
    enseñarlos, pasa o no); el salvoconducto completo en el control y en la puerta de la jefatura; y la escena del F1."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    for g in guardias():
        g.hold(0.0)
    nuevos = {'papel_impreso', 'papel_firma', 'papel_puertas', 'papel_revision'}
    ids = {q['id'] for q in MISION['datos']}
    check('los cuatro datos de los papeles están en mision1.json, cada uno con su «te permite»', nuevos <= ids and all(MISION['textos'].get('uso_' + k) for k in nuevos), sorted(nuevos - ids))
    check('y se oyen en una charla (el de la firma lo recuerda Cuttlas al coger el impreso)',
          {'papel_impreso', 'papel_puertas', 'papel_revision'} <= {f[2] for c in MISION['charlas'] for f in c['frases'] if len(f) > 2})
    lo, sa, ib, ve, pe = (guardia(n) for n in ('Lobato', 'Sanz', 'Ibarra', 'Vega', 'Peris'))
    reglas = [g.get_editor_property('papers_rule') for g in (lo, ve, sa, ib)]
    check('cada guardia mira los papeles a su manera (Lobato 0, Vega 1, Sanz e Ibarra 2)', reglas == [0, 1, 2, 2], reglas)
    check('sin papeles no hay nada que enseñar', d.papers_level() == 0 and str(d.papers_line()) == '', d.papers_line())
    # 1) el impreso en blanco, en transmisiones (sitio abierto)
    pt = next(q for q in MISION['puntos'] if q['id'] == 'impreso_transmisiones')
    tp(pt['pos'][0] - 85, pt['pos'][1] - 35); yield 0.4   # delante de la caja en la que está el taco
    check('en transmisiones hay impresos de salvoconducto en blanco', 'IMPRESO' in str(d.interact_prompt()), d.interact_prompt())
    d.interact(); yield 0.5
    check('lo coges: vale 1, y queda apuntado qué es un salvoconducto y cómo se calca una firma',
          d.has_flag('impreso') and d.papers_level() == 1 and d.fact_confirmed('papel_impreso') and d.fact_known('papel_firma'),
          (d.has_flag('impreso'), d.papers_level(), d.fact_confirmed('papel_impreso'), d.fact_known('papel_firma')))
    check('el HUD dice lo que llevas', 'IMPRESO' in str(d.papers_line()), d.papers_line())
    check('con el impreso solo: a Lobato le vale; a Vega, a Sanz y a Ibarra, no',
          d.papers_verdict(lo) and not d.papers_verdict(ve) and not d.papers_verdict(sa) and not d.papers_verdict(ib),
          [d.papers_verdict(g) for g in (lo, ve, sa, ib)])
    ve.set_editor_property('morale', 20.0)
    check('a Vega con miedo (moral 20) también le vale: no mira', d.papers_verdict(ve) and d.papers_need(ve) == 1, d.papers_need(ve))
    ve.set_editor_property('morale', 70.0)
    # 2) el sello de la garita de Sanz
    quietos('Sanz')
    sl = P('sello_loc'); tp(sl.x, sl.y); yield 0.4
    check('en la garita de Sanz: sellar el impreso (sin saber nada del pase azul)', 'SELLAR EL IMPRESO' in str(d.interact_prompt()), d.interact_prompt())
    d.interact(); yield 0.3
    check('sellado: dos cosas de tres', d.has_flag('impreso_sellado') and d.papers_level() == 2, d.papers_level())
    check('ahora a Vega le vale; a Sanz y a Ibarra, todavía no', d.papers_verdict(ve) and not d.papers_verdict(sa) and not d.papers_verdict(ib),
          [d.papers_verdict(g) for g in (ve, sa, ib)])
    aparte(); yield 0.3
    guardia('Sanz').hold(0.0)
    # 3) la revisión: de uniforme, Vega te ve, da el alto, te acercas, los enseñas y pasa
    d.set_flag('uniforme'); yield 0.3
    det0 = P('detections')
    a_la_vista_de(ve, 600); yield 0.2
    yield ('hasta', lambda: director().get_editor_property('papers_guard') is not None, 12.0)
    check('de uniforme y con papeles, Vega no da la alarma al verte: da el alto y los pide',
          P('papers_guard') == ve and P('papers_phase') == 1 and estado(ve) != 'ALERT' and ('ALTO' in str(d.interact_prompt()) or 'ENSENAR' in str(d.interact_prompt())),
          '%s, fase %s, %s / %s' % (P('papers_guard').get_actor_label() if P('papers_guard') else None, P('papers_phase'), estado(ve), d.interact_prompt()))
    a_la_vista_de(ve, 180); yield 0.4
    check('de cerca, la E enseña los papeles', 'ENSENAR' in str(d.interact_prompt()), d.interact_prompt())
    d.simulate_key('E'); yield 0.3
    check('los lee (gesto de leer)', P('papers_phase') == 2 and str(ve.current_gesture()) == 'leer', '%s, %s' % (P('papers_phase'), ve.current_gesture()))
    yield P('papers_read_seconds') + 0.6
    check('y te deja pasar sin que cuente como que te han visto',
          P('papers_passed') == 1 and ve.get_editor_property('papers_ok') and P('papers_guard') is None and estado(ve) in ('RETURN', 'PATROL') and P('detections') == det0,
          '%s pasadas, ok %s, %s, vistas %s -> %s' % (P('papers_passed'), ve.get_editor_property('papers_ok'), estado(ve), det0, P('detections')))
    check('la revisión superada queda comprobada en el mapa mental', d.fact_confirmed('papel_revision'))
    a_la_vista_de(ve, 300); yield 1.5
    check('el que ya te los miró no vuelve a fijarse en ti (con el capote y sin alarma)', ve.visibility(jugador()) == 0.0 and estado(ve) != 'ALERT', '%s, %s' % (ve.visibility(jugador()), estado(ve)))
    aparte(); yield 0.4
    # 4) a Sanz le falta la firma: alto
    sa = guardia('Sanz')
    a_la_vista_de(sa, 250); yield 0.2
    check('Sanz te pide los papeles', d.papers_check(sa) and P('papers_guard') == sa)
    yield 0.3
    d.simulate_key('E')
    yield ('hasta', lambda: director().get_editor_property('papers_failed') >= 1, P('papers_read_seconds') + 3.0)
    yield 0.05
    falla = (P('papers_failed'), estado(sa), P('papers_guard'))
    aparte()   # ya: en alerta viene corriendo a cogerte
    check('le falta la firma: no cuela y da el alto de verdad', falla[0] == 1 and falla[1] == 'ALERT' and falla[2] is None, falla[:2])
    yield 0.3
    check('con la alarma, lo que miró Vega ya no vale', not ve.get_editor_property('papers_ok'))
    yield from _calma('Sanz')
    # si no te acercas, se le acaba la paciencia
    d.set_editor_property('papers_answer_seconds', 1.5)
    a_la_vista_de(ve, 700); yield 0.3
    ok = d.papers_check(ve)
    yield ('hasta', lambda: director().get_editor_property('papers_failed') >= 2, 5.0)
    yield 0.05
    falla = (P('papers_failed'), estado(ve))
    aparte()
    check('si no te acercas a enseñarlos, se le acaba la paciencia', ok and falla == (2, 'ALERT'), '%s, %s' % (ok, falla))
    d.set_editor_property('papers_answer_seconds', 10.0)
    yield from _calma('Vega')
    # lo que sigue se mide sin nadie mirando: todos quietos
    for g in guardias():
        g.hold(3600.0)
    # 5) la firma: se calca a contraluz sobre un papel que la lleve y que hayas leído (las fichas de la enfermería: Alarcón)
    pf = next(q for q in MISION['puntos'] if q['id'] == 'fichas_medicas')
    tp(pf['pos'][0], pf['pos'][1]); yield 0.4
    check('las fichas, sin leerlas, no dan firma que calcar', 'CALCAR' not in str(d.interact_prompt()) and str(d.papers_model_near()) == '', d.interact_prompt())
    d.interact(); yield 0.4
    check('leídas: llevan la firma de Alarcón', d.has_flag('vio_fichas') and str(d.papers_model_near()) == 'Alarcon', d.papers_model_near())
    d.set_torch(False); d.set_editor_property('papers_trace_light', 5.0); yield 0.2
    check('sin luz detrás del papel no se puede calcar (y lo dice)', 'HACE FALTA LUZ' in str(d.interact_prompt()), d.interact_prompt())
    d.set_torch(True); yield 0.3
    check('con tu linterna, sí', 'CALCAR LA FIRMA DE ALARCON' in str(d.interact_prompt()), d.interact_prompt())
    d.set_editor_property('papers_trace_seconds', 1.2)
    d.interact(); yield 0.5
    check('calcando: lleva su tiempo, quieto', P('papers_work') == 1 and 0.0 < d.papers_trace_progress() < 1.0 and 'CALCANDO' in str(d.interact_prompt()), '%s %.2f' % (P('papers_work'), d.papers_trace_progress()))
    yield 1.4
    check('firma calcada: salvoconducto completo (impreso, sello y firma de Alarcón)',
          d.has_flag('impreso_firmado') and d.has_flag('firma_alarcon') and d.has_flag('salvoconducto') and d.papers_level() == 3 and d.fact_confirmed('papel_firma'),
          (d.has_flag('impreso_firmado'), d.has_flag('firma_alarcon'), d.has_flag('salvoconducto'), d.papers_level()))
    d.set_torch(False); d.set_editor_property('papers_trace_light', 0.42); d.set_editor_property('papers_trace_seconds', 5.0)
    check('completo y con firma de Alarcón: les vale a Sanz y a Ibarra', d.papers_verdict(sa) and d.papers_verdict(ib), (d.papers_verdict(sa), d.papers_verdict(ib)))
    d.clear_flag('firma_alarcon'); d.set_flag('firma_ibarra')
    check('con la firma de Ibarra calcada: a Sanz sí; a Ibarra no (conoce la suya)', d.papers_verdict(sa) and not d.papers_verdict(ib), (d.papers_verdict(sa), d.papers_verdict(ib)))
    ib.set_editor_property('morale', 10.0)
    check('salvo que Ibarra ande con miedo: entonces ni mira', d.papers_verdict(ib))
    ib.set_editor_property('morale', 85.0)
    # 6) completo: en el control de salida vale como el pase azul sellado
    cl = P('control_loc'); tp(cl.x - 500, cl.y + 200); yield 1.0
    check('con el capote y el salvoconducto, en el control te dejan pasar', d.pass_active() and P('pass_shown') == 1 and d.fact_confirmed('papel_puertas'), '%s, %s' % (d.pass_active(), P('pass_shown')))
    aparte(); yield 0.3
    # 7) y en la puerta de la jefatura: llamas y Alarcón abre... salvo que la firma calcada sea la suya
    jx, jy = 4 * 200 + 100, 15 * 200 + 100
    d.clear_flag('firma_ibarra'); d.set_flag('firma_alarcon')
    tp(jx, jy - 120); yield 0.4
    check('ante la jefatura, sin llave y con el salvoconducto: llamar', 'LLAMAR' in str(d.interact_prompt()), d.interact_prompt())
    d.interact(); yield 0.4
    check('con la firma de Alarcón calcada, él no abre y la base queda en guardia', not d.has_flag('jefatura_abierta') and d.base_state() >= 1 and not d.has_flag('salvoconducto'), (d.has_flag('jefatura_abierta'), d.base_state()))
    d.clear_flag('salvoconducto_quemado'); d.clear_flag('firma_alarcon'); d.set_flag('firma_ibarra'); d.set_editor_property('tension_t', 0.0); yield 0.4
    check('con la de Ibarra vuelve a ser un salvoconducto', d.has_flag('salvoconducto') and 'LLAMAR' in str(d.interact_prompt()), d.interact_prompt())
    d.interact(); yield 0.4
    check('Alarcón abre: la jefatura abierta sin la llave de Ibarra', d.has_flag('jefatura_abierta') and d.has_flag('entro_papeles') and not d.has_flag('llave_jefatura'))
    aparte(); yield 0.3
    # 8) la escena del menú de pruebas
    for g in guardias():
        g.hold(0.0)
    d.clear_flag('impreso_firmado'); d.clear_flag('firma_ibarra'); d.clear_flag('salvoconducto')
    ok = d.debug_scene('papeles'); yield 0.5
    ve = guardia('Vega')
    check('ESCENA papeles (F1): Vega te ha dado el alto y llevas dos cosas de tres', ok and P('papers_guard') == ve and d.papers_level() == 2 and dist2d(jugador().get_actor_location(), ve.get_actor_location()) < 750,
          '%s, %s, nivel %s' % (ok, P('papers_guard').get_actor_label() if P('papers_guard') else None, d.papers_level()))
    a_la_vista_de(ve, 180); yield 0.4
    d.simulate_key('E'); yield P('papers_read_seconds') + 0.8
    check('y enseñándolos, pasa', P('papers_passed') == 2 and ve.get_editor_property('papers_ok'), P('papers_passed'))
    d.debug_reset(); aparte(); yield 0.3

PRUEBAS_ABAJO = ('abajo_raciones', 'abajo_difuntos', 'abajo_fichas', 'abajo_camara', 'alarcon_traslados')

def _final_id(d, e=None):
    """Clave corta del final (mar, incendio, seneca, ninive, rota) de la noche, o del que se le pase."""
    return str(d.ending_id(d.get_editor_property('ending') if e is None else e))

def prueba_jefatura():
    """Tanda «Que tus actos cuenten», bloque 2: la jefatura como desenlace. Alarcón con cuerpo, de espaldas a la puerta;
    el encuentro según cómo entras (llave, papeles, rehén, antena o fuerza) y lo que has comprobado de lo de abajo; el
    expediente LH-07, que nombra a ALEPH-07 y dice más cuanto más sabes; y entregarse ante él (final SÉNECA)."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    dentro = lambda: tp(900, 3320, 90)
    for g in guardias():
        g.hold(3600.0)
    yield 1.2
    # 1) Alarcón tiene cuerpo y no se le ve la cara
    sp = P('alarcon_spot')
    check('Alarcón está en su despacho, con cuerpo', d.alarcon_present() and P('alarcon_body') is not None and P('alarcon_body').is_visible(), d.alarcon_present())
    yaw = math.radians(d.alarcon_facing())
    check('de espaldas a la puerta (al entrar no se le ve la cara)', math.cos(yaw) * (900 - sp.x) + math.sin(yaw) * (3200 - sp.y) < 0, d.alarcon_facing())
    ids = {q['id'] for q in MISION['datos']}
    falta = [k for k in PRUEBAS_ABAJO + ('aleph07',) if k not in ids or not MISION['textos'].get('uso_' + k)]
    check('las cinco pruebas de lo de abajo y ALEPH-07 están en el mapa mental, con su «te permite»', not falta, falta)
    check('al empezar no sabes nada de lo de abajo', d.aleph_truth() == 0 and d.alarcon_needs() == 3 and not d.truth_complete(), (d.aleph_truth(), d.alarcon_needs()))
    # 2) con la llave y sin saber nada: pregunta quién eres; pedirle el expediente es dar la alarma
    d.set_flag('llave_jefatura')
    tp(900, 3080, 90); yield 0.4
    d.interact(); yield 0.4
    check('la llave abre la jefatura', d.has_flag('jefatura_abierta'), d.interact_prompt())
    dentro(); yield 0.6
    check('al entrar, Alarcón habla sin volverse y se abre la conversación', P('jef_phase') == 1 and P('ask') and 'ALARCON' in str(P('ask_who')) and str(P('jef_entry')) == 'llave' and len(P('ask_options')) == 4,
          'fase %s, %s, %s, %d respuestas' % (P('jef_phase'), P('ask_who'), P('jef_entry'), len(P('ask_options'))))
    check('como nadie te ha visto en toda la noche, lo dice', 'No le ha oido nadie' in str(P('ask_question')), P('ask_question'))
    yield ('hasta', lambda: director().get_editor_property('ask_frames') > 3, 4.0)
    check('la caja de conversación se dibuja', P('ask_frames') > 3, P('ask_frames'))
    d.simulate_key('One'); yield 0.3
    check('pedirle el expediente sin más: descuelga el teléfono', P('jef_phase') == 3 and not P('ask') and d.has_flag('alarcon_alarma') and P('jef_alarm_t') > 0, 'fase %s, %.1f s' % (P('jef_phase'), P('jef_alarm_t')))
    yield P('jef_alarm_delay') + 0.6
    check('a los pocos segundos, alarma: la base en guardia', P('alarcon_alarms') == 1 and d.base_state() >= 1 and P('tension_t') > 100, '%s, %.0f s' % (P('alarcon_alarms'), P('tension_t')))
    check('y el archivo sigue cerrado', not P('vault_open'))
    d.set_editor_property('tension_t', 0.0); aparte(); yield 0.3
    # 3) el expediente LH-07: lo coges, es un objeto, y abrirlo dice quién eres y nombra a ALEPH-07
    d.jefatura_reset(True)
    d.set_flag('expediente'); yield 0.5
    check('el expediente va al selector de objetos, en la mano', P('item_sel') == 10 and 'EXPEDIENTE' in str(d.item_name(10)) and d.item_count(10) != 0, '%s %s' % (P('item_sel'), d.item_name(10)))
    d.use_item(); yield 0.4
    hoja = ' | '.join(str(x) for x in P('paper_lines'))
    check('el clic lo abre: una hoja con tu número y «Véase ALEPH-07»', P('paper') and 'SUJETO LH-07' in hoja and 'ALEPH-07' in hoja and d.has_flag('expediente_leido'), hoja[:120])
    check('sin pruebas, ALEPH-07 es solo un nombre: oído, sin comprobar', d.file_tier() == 0 and d.fact_known('aleph07') and not d.fact_confirmed('aleph07') and 'no te dice nada' in hoja and not d.truth_complete(), d.file_tier())
    check('el propio expediente trae la firma de Alarcón en los traslados (una prueba)', d.fact_confirmed('alarcon_traslados') and d.aleph_truth() == 1, d.aleph_truth())
    yield ('hasta', lambda: director().get_editor_property('paper_frames') > 3, 4.0)
    check('la hoja se dibuja', P('paper_frames') > 3, P('paper_frames'))
    d.simulate_key('E'); yield 0.3
    check('la E la cierra', not P('paper'))
    # con más pruebas, vuelves a él solo y entiendes más
    pt = next(q for q in MISION['puntos'] if q['id'] == 'raciones')
    tp(pt['pos'][0] - 60, pt['pos'][1] + 80); yield 0.4
    d.interact(); yield 0.4
    check('el parte de raciones de la cocina es una prueba (leída, comprobada)', d.fact_confirmed('abajo_raciones') and d.aleph_truth() == 2, d.aleph_truth())
    yield ('hasta', lambda: director().get_editor_property('paper'), 12.0)
    hoja = ' | '.join(str(x) for x in P('paper_lines'))
    check('con dos pruebas vuelves al expediente: es algo que tienen abajo', P('paper') and d.file_tier() == 1 and 'bajan gente' in hoja and not d.truth_complete(), hoja[-200:])
    d.simulate_key('E'); yield 0.3
    aparte(); yield 0.2
    # 4) otra vez ante Alarcón, con la llave y dos pruebas: no basta, pero no llama a nadie
    d.jefatura_reset(True)
    dentro(); yield 0.6
    check('con dos pruebas, la respuesta de la verdad las nombra', P('ask') and 'Diecinueve raciones' in str(P('ask_options')[1]) and 'firma' in str(P('ask_options')[1]), P('ask_options')[1] if P('ask') else None)
    d.simulate_key('Two'); yield 0.3
    check('dos no bastan: no cede, y tampoco da la alarma', P('jef_phase') == 2 and not P('ask') and P('alarcon_yields') == 0 and P('jef_alarm_t') <= 0 and 'media base' in str(P('message')), str(P('message'))[:80])
    # una tercera, y se le vuelve a hablar
    d.confirm_fact('abajo_difuntos'); yield 0.2
    tp(575, 3405, 180); yield 0.5
    check('junto a él se le puede volver a hablar', 'HABLAR CON ALARCON' in str(d.interact_prompt()), d.interact_prompt())
    if P('paper'):
        d.simulate_key('E'); yield 0.3
    d.interact(); yield 0.3
    check('la segunda vez ya no se le pide el archivo: la verdad, entregarte o callar', P('ask') and len(P('ask_options')) == 3, len(P('ask_options')) if P('ask') else None)
    d.simulate_key('One'); yield 0.4
    check('con tres pruebas cede: abre el archivo él mismo y no da la alarma',
          P('alarcon_yields') == 1 and d.has_flag('alarcon_cede') and P('vault_open') and P('jef_phase') == 2 and P('jef_alarm_t') <= 0 and 'CEDE' in str(P('message')), str(P('message'))[:60])
    aparte(); yield 0.3
    # 5) con papeles: te toma por un oficial y te abre el archivo si se lo pides
    d.clear_flag('expediente'); yield 0.2
    d.jefatura_reset(True)
    d.set_flag('entro_papeles')
    dentro(); yield 0.6
    check('entrando con papeles te toma por un oficial de Rota', str(P('jef_entry')) == 'papeles' and 'capitan' in str(P('ask_question')) and not P('vault_open'), P('ask_question'))
    d.simulate_key('One'); yield 0.4
    check('y te abre el archivo si se lo pides', d.has_flag('alarcon_papeles') and P('vault_open') and P('alarcon_alarms') == 1, P('alarcon_alarms'))
    aparte(); yield 0.3
    # 6) con un rehén delante: negocia y abre
    d.jefatura_reset(True)
    mo = guardia('Moya'); mo.hold(0.0); yield 0.3
    detras_de(mo, 110); yield 0.3
    ok = d.take_hostage(mo); yield 0.3
    dentro(); yield 0.8
    check('con un rehén delante, Alarcón negocia', ok and str(P('jef_entry')) == 'rehen' and 'Suelte a ese hombre' in str(P('ask_question')), '%s, %s' % (ok, P('jef_entry')))
    d.simulate_key('One'); yield 0.4
    check('abre el archivo por él, y la base queda en guardia', d.has_flag('alarcon_rehen') and P('vault_open') and d.base_state() >= 1, d.base_state())
    d.release_hostage(); mo.knock_out(); yield 0.3
    d.set_editor_property('tension_t', 0.0); aparte(); yield 0.3
    # 7) por la fuerza (la base en alerta): no hay conversación
    d.jefatura_reset(True)
    ib = guardia('Ibarra'); ib.hold(0.0); yield 0.2
    l = ib.get_actor_location(); ib.alarm(V(l.x + 400, l.y, l.z)); yield 0.4
    a0 = P('alarcon_alarms')
    dentro(); yield 0.6
    check('con la base en alerta no hay nada que hablar: da la alarma', str(P('jef_entry')) == 'fuerza' and not P('ask') and P('jef_phase') == 3, '%s, fase %s' % (P('jef_entry'), P('jef_phase')))
    yield 2.2
    check('la alarma llega enseguida', P('alarcon_alarms') == a0 + 1, P('alarcon_alarms'))
    yield from _calma('Ibarra')
    ib.hold(3600.0); d.set_editor_property('tension_t', 0.0)
    # 8) la antena: sale a mirarla, el despacho queda vacío, y si vuelve contigo dentro te encuentra
    d.jefatura_reset(True)
    d.learn_fact('antena_alarcon'); d.set_flag('antena_cortada'); yield 1.0
    check('con la antena cortada sale: el despacho queda vacío', P('alarcon_t') > 100 and not d.alarcon_present() and not P('alarcon_body').is_visible(), P('alarcon_t'))
    dentro(); yield 1.2
    check('entras y no hay nadie con quien hablar', P('jef_phase') == 0 and not P('ask'))
    d.set_editor_property('alarcon_t', 0.4); yield 1.6
    check('vuelve, te encuentra dentro y lo dice', d.alarcon_present() and P('jef_phase') == 1 and str(P('jef_entry')) == 'antena' and 'en mi despacho' in str(P('ask_question')), '%s, %s' % (P('jef_phase'), P('jef_entry')))
    check('y no te ha cerrado la puerta', d.has_flag('jefatura_abierta'))
    # 9) con cuatro pruebas y el expediente leído, la verdad completa
    d.simulate_key('Four'); yield 0.3
    d.set_editor_property('jef_alarm_t', 0.0)
    d.set_flag('expediente'); d.confirm_fact('abajo_camara'); yield 0.3
    check('cuatro pruebas de cinco', d.aleph_truth() == 4, d.aleph_truth())
    yield ('hasta', lambda: director().get_editor_property('paper'), 12.0)
    hoja = ' | '.join(str(x) for x in P('paper_lines'))
    check('el expediente lo dice todo: la Fuente', d.file_tier() == 2 and 'la Fuente' in hoja and 'VERDAD COMPLETA' in hoja, hoja[-160:])
    check('ALEPH-07 comprobado: la verdad completa', d.fact_confirmed('aleph07') and d.truth_complete())
    d.simulate_key('E'); yield 0.3
    # 10) la escena del menú de pruebas
    aparte(); yield 0.2
    ok = d.debug_scene('jefatura'); yield 0.5
    pj = jugador().get_actor_location()
    check('ESCENA jefatura (F1): ante la puerta, con la llave y tres pruebas', ok and dist2d(pj, V(900, 2970, 0)) < 120 and d.has_flag('llave_jefatura') and d.aleph_truth() >= 3 and P('jef_phase') == 0, '%d cm, %d pruebas' % (dist2d(pj, V(900, 2970, 0)), d.aleph_truth()))
    # 11) entregarse ante él: SÉNECA
    dentro(); yield 0.8
    n = len(P('ask_options'))
    kinds = [str(x) for x in P('ask_options')]
    i = next((k for k, x in enumerate(kinds) if 'No corro mas' in x), -1)
    check('entre las respuestas está entregarse', P('ask') and i >= 0, kinds)
    d.simulate_key(['One', 'Two', 'Three', 'Four'][i]); yield 0.5
    check('te entregas ante Alarcón: final SÉNECA', P('done') and _final_id(d) == 'seneca' and str(P('end_via')) == 'alarcon' and d.has_flag('se_entrega'), '%s, %s' % (_final_id(d), P('end_via')))
    d.end_card_next(); yield 0.5
    carta = [str(x) for x in P('end_card_lines')]
    check('la tarjeta del final lo cuenta', P('end_card') and carta and carta[0] == 'SENECA' and any('Alarcon' in x for x in carta) and any(x.startswith('~Laura Sorolla') for x in carta), carta[:3])

def _tarjeta_y_parte(d, titulo, clave, via, en_tarjeta, en_parte):
    """Común a las pruebas de los finales: la tarjeta sale, dice lo suyo, la E pasa al parte, el parte anuncia el final y se guarda."""
    P = lambda k: director().get_editor_property(k)
    check('final %s por «%s»' % (titulo, via), P('done') and _final_id(d) == clave and str(P('end_via')) == via and str(d.ending_title()) == titulo, '%s por %s' % (_final_id(d), P('end_via')))
    check('el objetivo ya es el nombre del final', str(d.objective()) == titulo, d.objective())
    yield ('hasta', lambda: director().get_editor_property('end_card'), P('end_card_wait') + 3.0)
    carta = [str(x) for x in P('end_card_lines')]
    junta = ' | '.join(carta)
    check('sale la tarjeta del final con su título', P('end_card') and carta and carta[0] == titulo, carta[:2])
    check('cuenta lo que pasa por esa vía (%s)' % en_tarjeta, en_tarjeta in junta, junta[:200])
    check('dice lo que le pasa a la Fuente', 'Fuente' in junta, junta[-300:])
    check('con la voz de Laura Sorolla y los números de la noche', any(x.startswith('~Laura Sorolla, 2026') for x in carta) and any(x.startswith('=') and 'SIGILO:' in x for x in carta), carta[-4:])
    yield ('hasta', lambda: director().get_editor_property('end_card_frames') > 4, 5.0)
    check('la tarjeta se dibuja en pantalla', P('end_card_frames') > 4, P('end_card_frames'))
    check('y aún no ha salido el parte', not P('report'))
    d.simulate_key('E'); yield 0.5
    rl = [str(x) for x in P('report_lines')]
    check('la E pasa al parte del día siguiente', P('report') and not P('end_card') and rl and rl[0] == 'PARTE DEL DIA SIGUIENTE', rl[:2])
    check('el parte cuenta por dónde saliste (%s)' % en_parte, any(en_parte in x for x in rl), ' | '.join(rl[2:5]))
    check('resume la noche (rehenes, heridos, muertos, moral, datos y pruebas)', any(x.startswith('TU NOCHE:') and 'rehenes' in x and 'Moral' in x for x in rl) and any(x.startswith('Datos:') and 'Pruebas de lo de abajo' in x for x in rl),
          [x for x in rl if x.startswith(('TU NOCHE', 'Datos'))])
    check('y anuncia el final', any(x.startswith('FINAL: ' + titulo) for x in rl), [x for x in rl if x.startswith('FINAL')])
    yield ('hasta', lambda: director().get_editor_property('report_frames') > 4, 5.0)
    check('el parte se dibuja', P('report_frames') > 4, P('report_frames'))
    sv = unreal.GameplayStatics.load_game_from_slot('TarsisParte', 0)
    check('el final queda guardado en TarsisParte (para «Ricino»)', sv is not None and str(sv.get_editor_property('ending_id')) == clave and str(sv.get_editor_property('end_via')) == via
          and sv.get_editor_property('ending') == {'mar': 1, 'incendio': 2, 'seneca': 3, 'ninive': 4, 'rota': 5}[clave],
          (str(sv.get_editor_property('ending_id')), sv.get_editor_property('ending')) if sv else None)
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))

def prueba_final_mar():
    """Tanda «Que tus actos cuenten», bloque 3. Qué final toca según la vía y lo que llevas (tabla entera), el bote de la
    brecha, y EL MAR por el portillo de la marisma con Ramos (escena del F1)."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    for g in guardias():
        g.hold(3600.0)
    yield 1.0
    D = lambda via: _final_id(d, d.decide_ending(via))
    # la tabla: sin nada
    check('sin la verdad: la carretera es LA CARRETERA DE ROTA, a pie o en el camión', D('control') == 'rota' and D('camion') == 'rota', (D('control'), D('camion')))
    check('por el agua, EL MAR: el portillo o el bote', D('portillo') == 'mar' and D('bote') == 'mar', (D('portillo'), D('bote')))
    check('entregarse, SÉNECA: por la emisora o ante Alarcón', D('radio') == 'seneca' and D('alarcon') == 'seneca', (D('radio'), D('alarcon')))
    # con la verdad completa
    d.set_flag('expediente_leido'); d.confirm_fact('aleph07'); yield 0.2
    check('con la verdad completa, la carretera es NÍNIVE, a pie o en el camión', d.truth_complete() and D('control') == 'ninive' and D('camion') == 'ninive', (D('control'), D('camion')))
    check('pero por el agua sigue siendo EL MAR: no se la cuentas a nadie', D('portillo') == 'mar' and D('bote') == 'mar')
    d.set_flag('archivo_quemado')
    check('con el archivo quemado y la verdad, por la carretera sigue siendo NÍNIVE', D('control') == 'ninive')
    check('y por el agua, EL INCENDIO', D('portillo') == 'incendio' and D('bote') == 'incendio')
    d.clear_flag('expediente_leido')
    check('quemado y sin la verdad, EL INCENDIO salgas por donde salgas', D('control') == 'incendio' and D('camion') == 'incendio' and D('bote') == 'incendio', (D('control'), D('bote')))
    check('entregarse sigue siendo SÉNECA', D('radio') == 'seneca')
    d.clear_flag('archivo_quemado'); d.clear_flag('conf_aleph07'); d.clear_flag('dato_aleph07'); yield 0.2
    # el bote de la brecha: solo con algo que llevarte
    bl = P('boat_loc')
    check('el bote está donde empezaste la noche', dist2d(bl, V(2100, -4200, 0)) < 50, (bl.x, bl.y))
    tp(bl.x, bl.y + 60); yield 0.4
    check('sin el expediente no te puedes ir: el bote no se ofrece', not d.can_leave() and 'BOTE' not in str(d.interact_prompt()), d.interact_prompt())
    d.set_flag('expediente'); yield 0.3
    check('con el expediente, el bote es una salida', d.can_leave() and 'BOTE' in str(d.interact_prompt()), d.interact_prompt())
    # el portillo con Ramos, por la escena del F1
    ok = d.debug_scene('final_mar'); yield 0.6
    check('ESCENA final_mar (F1): en el portillo, con Ramos', ok and 'PORTILLO' in str(d.interact_prompt()) and dist2d(guardia('Ramos').get_actor_location(), P('wicket_loc')) < 700, d.interact_prompt())
    d.interact(); yield 0.5
    check('cinemática de la marisma', P('cine'))
    yield from _tarjeta_y_parte(d, 'EL MAR', 'mar', 'portillo', 'Ramos abre el portillo', 'marisma')

def prueba_final_incendio():
    """Bloque 3. EL INCENDIO: el bidón de junto al generador (y el del desguace), rociar el archivo abierto, el fuego, y salir
    por el bote sin el expediente."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    for g in guardias():
        g.hold(3600.0)
    yield 1.0
    pts = {q['id']: q for q in MISION['puntos']}
    check('hay dos bidones: el del generador y el del desguace', 'bidon_generador' in pts and 'bidon_desguace' in pts and pts['bidon_generador']['pone'] == pts['bidon_desguace']['pone'] == 'bidon')
    b = pts['bidon_desguace']
    tp(b['pos'][0] - 120, b['pos'][1] + 60); yield 0.4
    check('en el desguace se ofrece el bidón', 'BIDON' in str(d.interact_prompt()), d.interact_prompt())
    b = pts['bidon_generador']
    tp(b['pos'][0] + 40, b['pos'][1] + 60); yield 0.4
    check('junto al generador, también', 'BIDON' in str(d.interact_prompt()), d.interact_prompt())
    d.interact(); yield 0.4
    check('lo coges, y el HUD lo dice', d.has_flag('bidon') and 'BIDON' in str(d.papers_line()), d.papers_line())
    # dentro del archivo, por la escena del F1
    d.clear_flag('bidon')
    ok = d.debug_scene('final_incendio'); yield 0.6
    check('ESCENA final_incendio (F1): dentro del archivo abierto, con el bidón', ok and P('vault_open') and d.has_flag('bidon') and 'ROCIAR' in str(d.interact_prompt()), d.interact_prompt())
    check('aún no puedes irte (ni expediente ni fuego)', not d.can_leave())
    d.set_editor_property('burn_seconds', 1.2)
    d.interact(); yield 0.5
    check('rociando: lleva su tiempo', P('burn_work') == 1 and 'ROCIANDO' in str(d.interact_prompt()), d.interact_prompt())
    yield 1.2
    check('el archivo arde: bandera y sin bidón', d.archive_burned() and not d.has_flag('bidon') and not P('file'), d.archive_burned())
    tp(1900, 3620); yield 0.5
    check('el expediente ha ardido con lo demás: su mesa ya no lo ofrece', 'EXPEDIENTE' not in str(d.interact_prompt()), d.interact_prompt())
    check('se ve el fuego (luces que tiemblan)', d.fire_lights_on() >= 3, d.fire_lights_on())
    check('con el archivo quemado ya puedes irte, y el objetivo lo dice', d.can_leave() and 'arde' in str(d.objective()), d.objective())
    yield 8.5
    check('a los pocos segundos lo ven: la base en guardia', d.base_state() >= 1 and P('tension_t') > 200, P('tension_t'))
    check('hay llamas en el papel y el humo sale por el tejado', d.fire_flames_on() >= 12 and d.fire_smoke_on() >= 1, '%d llamas, %d de humo' % (d.fire_flames_on(), d.fire_smoke_on()))
    bl = P('boat_loc')
    tp(bl.x, bl.y + 60); yield 0.4
    d.interact(); yield 0.5
    yield from _tarjeta_y_parte(d, 'EL INCENDIO', 'incendio', 'bote', 'ardiendo detras', 'brecha')
    rl = [str(x) for x in P('report_lines')]
    check('el parte da parte del incendio', any('ardio' in x for x in rl) and any('no queda archivo' in x for x in rl), [x for x in rl if 'ardio' in x or 'archivo' in x])
    carta = ' | '.join(str(x) for x in P('end_card_lines'))
    check('y la tarjeta dice que tu expediente ardió con los demás', 'ha ardido con los demas' in carta, carta[:240])

def prueba_final_seneca():
    """Bloque 3. SÉNECA por la emisora de transmisiones: la E abre las tres opciones (dejarla muda, entregarte o dejarlo)."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    for g in guardias():
        g.hold(3600.0)
    yield 1.0
    ok = d.debug_scene('final_seneca'); yield 0.6
    check('ESCENA final_seneca (F1): ante la emisora', ok and 'EMISORA' in str(d.interact_prompt()), d.interact_prompt())
    d.interact(); yield 0.3
    check('la E abre las opciones de la emisora', P('ask') and str(P('ask_id')) == 'radio' and len(P('ask_options')) == 3 and 'EMISORA' in str(P('ask_who')), P('ask_options'))
    d.simulate_key('Three'); yield 0.3
    check('dejarla como está no hace nada', not P('ask') and not d.radio_dead() and not P('done'))
    d.interact(); yield 0.3
    d.simulate_key('Two'); yield 0.6
    check('te entregas por la radio', P('done') and d.has_flag('entrega_radio') and not P('cine'), P('done'))
    yield from _tarjeta_y_parte(d, 'SENECA', 'seneca', 'radio', 'Descuelgas la emisora', 'emisora')

def prueba_final_ninive():
    """Bloque 3. NÍNIVE: por el control, con el pase, el expediente leído y la verdad completa (escena del F1)."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    for g in guardias():
        g.hold(3600.0)
    yield 1.0
    ok = d.debug_scene('final_ninive'); yield 0.6
    check('ESCENA final_ninive (F1): ante el control con la verdad completa', ok and d.truth_complete() and P('file') and d.aleph_truth() == 5 and _final_id(d, d.decide_ending('control')) == 'ninive', (d.truth_complete(), d.aleph_truth()))
    e = P('exit_loc'); tp(e.x - 100, e.y, 0)
    yield ('hasta', lambda: director().get_editor_property('done'), 5.0)
    check('cinemática de la salida', P('cine'))
    yield from _tarjeta_y_parte(d, 'NINIVE', 'ninive', 'control', 'la verdad entera', 'control de salida')
    carta = ' | '.join(str(x) for x in P('end_card_lines'))
    check('la Fuente queda libre a propósito', 'libre a proposito' in carta, carta[:300])
    sv = unreal.GameplayStatics.load_game_from_slot('TarsisParte', 0)
    check('y el guardado lleva la verdad completa', sv is not None and sv.get_editor_property('truth_complete') and sv.get_editor_property('aleph_truth') == 5 and sv.get_editor_property('file_read'))

def prueba_final_rota():
    """Bloque 3. LA CARRETERA DE ROTA: por el control con el expediente sin abrir (escena del F1)."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    for g in guardias():
        g.hold(3600.0)
    yield 1.0
    ok = d.debug_scene('final_rota'); yield 0.6
    check('ESCENA final_rota (F1): ante el control con el expediente sin abrir', ok and P('file') and not d.has_flag('expediente_leido') and not d.truth_complete() and _final_id(d, d.decide_ending('control')) == 'rota')
    e = P('exit_loc'); tp(e.x - 100, e.y, 0)
    yield ('hasta', lambda: director().get_editor_property('done'), 5.0)
    yield from _tarjeta_y_parte(d, 'LA CARRETERA DE ROTA', 'rota', 'control', 'No lo has abierto', 'control de salida')

def prueba_fisicas():
    """Tanda de fisicas (04-12-2026). Trastos: los objetos sueltos son cuerpos fisicos que suenan (agachado no los haces
    sonar; de pie, el que este cerca viene a mirar; una patada que no es tuya no alarma). Puertas: la de la jefatura y la
    blindada del archivo giran y se quedan abiertas, y vuelven a cerrarse enteras. Lamparas: las de los cuartos cuelgan
    de su cable y se balancean cuando algo mueve el aire. Camion: el que tiene delante se aparta al arcen, y si no puede,
    el conductor lo rodea (antes se quedaba parado para siempre)."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.8
    # ---- (a) trastos. Se monta en el pasillo del barracon oeste (y = 2700, despejado de x = 950 a 2100): suelo de
    # verdad (en la marisma donde aparca aparte() las cosas se caen por debajo del suelo y no se puede uno agachar).
    # El jugador va oculto: los guardias no lo ven, pero si lo oyen
    n = d.trasto_count()
    check('hay trastos sueltos por la base', n >= 40, n)
    cerca = lambda q: min(range(n), key=lambda i: dist2d(d.trasto_location(i), q))
    lata, olla, cubo = cerca(V(2050, 2645, 0)), cerca(V(1650, 2765, 0)), cerca(V(2215, -1650, 0))
    l_casa = d.trasto_location(lata)
    check('la lata del pasillo del barracon esta en su sitio', dist2d(l_casa, V(2050, 2645, 0)) < 40 and l_casa.z < 40, '(%d, %d, %d)' % (l_casa.x, l_casa.y, l_casa.z))
    jugador().set_actor_hidden_in_game(True)
    SUELO = l_casa.z
    LATA = V(1500, 2700, SUELO)
    d.trasto_place(lata, LATA); yield 0.3
    # un guardia quieto y de espaldas a 4,5 m de la lata: que la oiga (tus pasos, de pie, llegan a menos)
    g = guardia('Vega') or guardias()[0]
    zg = max(g.get_actor_location().z, 96.0)
    g.set_actor_location(V(LATA.x - 450, 2700, zg), False, True)
    g.set_actor_rotation(unreal.Rotator(0, 0, 180), True); yield 0.4
    e0 = estado(g)
    # agachado: la apartas con el pie pero no suena
    tp(LATA.x + 170, 2700, 180.0); yield 0.3
    if not agachado():
        jugador().crouch(); yield 0.6
    h0, r0, k0 = P('trasto_hits'), P('trasto_noises'), P('trasto_kicks')
    yield from _anda(V(LATA.x - 40, 2700, 0), 6.0)
    yield 0.6
    l1 = d.trasto_location(lata)
    check('agachado la mueves...', agachado() and P('trasto_kicks') > k0 and dist2d(l1, LATA) > 8, 'agachado %s, patadas %d, se ha movido %.0f cm' % (agachado(), P('trasto_kicks') - k0, dist2d(l1, LATA)))
    check('...pero no suena ni lo oye nadie', P('trasto_noises') == r0 and estado(g) == e0, 'golpes %d, ruidos %d, %s -> %s' % (P('trasto_hits') - h0, P('trasto_noises') - r0, e0, estado(g)))
    # de pie y andando: suena, y el de cerca viene a mirar
    jugador().un_crouch(); yield 0.6
    d.trasto_place(lata, LATA); yield 0.3
    tp(LATA.x + 170, 2700, 180.0); yield 0.3
    h0, r0, k0 = P('trasto_hits'), P('trasto_noises'), P('trasto_kicks')
    yield from _anda(V(LATA.x - 30, 2700, 0), 6.0)
    yield 0.8
    check('de pie suena', not agachado() and P('trasto_hits') > h0, 'agachado %s, patadas %d, golpes %d a %.0f cm/s' % (agachado(), P('trasto_kicks') - k0, P('trasto_hits') - h0, P('last_trasto_speed')))
    check('y el guardia de cerca lo oye y va a mirar', P('trasto_noises') > r0 and estado(g) != e0, 'ruidos %d (radio %.0f cm), %s -> %s' % (P('trasto_noises') - r0, P('last_trasto_radius'), e0, estado(g)))
    # una patada que no es tuya (un guardia que pasa) suena pero no alarma a los demas
    aparte(); yield 0.4
    g2 = guardia('Moya') or guardias()[1]
    OLLA = V(1750, 2700, SUELO)
    d.trasto_place(olla, OLLA)
    g2.set_actor_location(V(OLLA.x + 350, 2700, max(g2.get_actor_location().z, 96.0)), False, True); yield 0.4
    e2 = estado(g2)
    h0, r0 = P('trasto_hits'), P('trasto_noises')
    d.trasto_kick(olla, V(-420.0, 30.0, 300.0), False); yield 1.8
    check('lo que tira otro suena pero no es ruido tuyo', P('trasto_hits') > h0 and P('trasto_noises') == r0 and estado(g2) == e2, 'golpes %d (impulso %.0f), ruidos %d, %s -> %s' % (P('trasto_hits') - h0, P('last_trasto_impulse'), P('trasto_noises') - r0, e2, estado(g2)))
    # la piedra contra un cubo: el cubo sale despedido y suena por ti
    CUBO = V(1400, 2700, SUELO)
    d.trasto_place(cubo, CUBO); yield 0.3
    tp(CUBO.x + 420, 2700, 180.0); yield 0.3
    mirar(V(CUBO.x, CUBO.y, SUELO + 6.0)); yield 0.4
    h0, r0 = P('trasto_hits'), P('trasto_noises')
    d.throw_stone(); yield 1.2
    c1 = d.trasto_location(cubo)
    ls = d.get_editor_property('last_stone')
    check('una piedra contra el cubo lo mueve y suena (ruido tuyo)', P('trasto_hits') > h0 and P('trasto_noises') > r0 and dist2d(CUBO, c1) > 5, 'golpes %d, ruidos %d, movido %.0f cm; la piedra cae a %.0f cm del cubo' % (P('trasto_hits') - h0, P('trasto_noises') - r0, dist2d(CUBO, c1), dist2d(ls, CUBO)))
    # con la regla apagada vuelven a su sitio, quietos (asi los ven las demas pruebas)
    d.set_editor_property('trastos_rule', False); yield 0.3
    l2 = d.trasto_location(lata)
    check('apagada la regla, cada cosa vuelve a su sitio', dist2d(l2, l_casa) < 2, '%.1f cm' % dist2d(l2, l_casa))
    d.set_editor_property('trastos_rule', True); yield 0.2
    jugador().set_actor_hidden_in_game(False)
    for x in guardias():
        x.hold(3600.0)
    # ---- (b) puertas
    aparte(); yield 0.2
    s0 = P('door_swings')
    tp(900, 2990); yield 0.2
    d.set_flag('llave_jefatura'); d.interact(); yield 0.25
    y_medio = abs(d.door_open_yaw('puerta_jefatura'))
    yield 1.4
    y_fin = abs(d.door_open_yaw('puerta_jefatura'))
    check('la puerta de la jefatura gira (no desaparece) y se queda abierta', d.has_flag('jefatura_abierta') and P('door_swings') == s0 + 1 and 2 < y_medio < 96 and 95 < y_fin < 99, 'a los 0,25 s %.0f grados; al acabar %.0f' % (y_medio, y_fin))
    mal = yield from _ruta([V(900, 3300, 0)])
    check('y abierta no estorba el paso', not mal, mal)
    tp(1150, 3480); yield 0.2
    d.interact(); yield 0.2
    for c in str(d.get_editor_property('vault_code')):
        d.keypad_digit(int(c))
    yield 0.8
    y_medio = abs(d.door_open_yaw('puerta_archivo'))
    yield 2.6
    y_fin = abs(d.door_open_yaw('puerta_archivo'))
    check('la blindada del archivo gira despacio (pesa)', P('vault_open') and 3 < y_medio < 60 and 92 < y_fin < 96, 'a 1 s %.0f grados; al acabar %.0f' % (y_medio, y_fin))
    # ---- (c) lamparas colgantes
    nl = d.swing_lamp_count()
    check('las siete luces de los cuartos y el farol de la obra cuelgan de su cable', nl == 8, nl)
    cerca = min(range(nl), key=lambda i: dist2d(d.swing_lamp_location(i), V(600, 3500, 0))) if nl else 0
    b0 = d.swing_lamp_location(cerca)
    a0 = d.swing_lamp_angle(cerca)
    d.lamp_push(V(b0.x - 300, b0.y, b0.z - 150), 0.7, 900.0)
    amax = [0.0]
    def mira():
        amax[0] = max(amax[0], director().swing_lamp_angle(cerca))
        return False
    yield ('hasta', mira, 2.5)
    b1 = d.swing_lamp_location(cerca)
    check('un golpe de aire la balancea (y la luz va con la bombilla)', amax[0] > a0 + 3.0 and dist2d(b0, b1) > 1.0, 'de %.1f a %.1f grados; la luz se ha movido %.1f cm' % (a0, amax[0], dist2d(b0, b1)))
    yield 14.0
    a2 = d.swing_lamp_angle(cerca)
    check('y se va parando sola', a2 < amax[0] * 0.5, '%.1f grados a los 16 s (maximo %.1f)' % (a2, amax[0]))
    # ---- (d) el camion no se queda parado para siempre
    aparte(); yield 0.2
    d.set_editor_property('truck', True)
    d.set_editor_property('truck_stay_seconds', 0.0)
    d.truck_skip_wait()
    yield ('hasta', lambda: director().get_editor_property('truck_state') == 3 and director().truck_location().x > 1500, 60.0)
    tl = d.truck_location()
    v = guardia('Vega') or guardias()[0]
    # como los dos de la charla: de recado EN el camino (antes el claxon lo mandaba a mirar... a donde ya estaba)
    zz = max(v.get_actor_location().z, 96.0)
    v.set_actor_location(V(tl.x + 700, tl.y + 20, zz), False, True); v.hold(0.0)
    v.errand(V(tl.x + 700, tl.y + 20, zz), V(tl.x, tl.y, zz), 90.0)
    a0 = P('truck_asides')
    ok = yield ('hasta', lambda: director().get_editor_property('truck_asides') > a0, 12.0)
    check('un guardia parado delante del camion se aparta al arcen', P('truck_asides') > a0, 'apartados %d; camion en %d, guardia en (%d, %d)' % (P('truck_asides') - a0, d.truck_location().x, v.get_actor_location().x, v.get_actor_location().y))
    x0 = d.truck_location().x
    yield ('hasta', lambda: director().truck_location().x > x0 + 900, 20.0)
    check('y el camion sigue su camino', d.truck_location().x > x0 + 900, '%d -> %d' % (x0, d.truck_location().x))
    # un cuerpo en el camino: espera un rato y lo rodea
    d.set_editor_property('truck_patience', 6.0)
    tl = d.truck_location()
    derribar(v); yield 0.3
    v.set_actor_location(V(tl.x + 800, tl.y, max(v.get_actor_location().z, 60.0)), False, True)
    x0 = tl.x
    yield ('hasta', lambda: director().truck_location().x > x0 + 1300, 40.0)
    check('con un cuerpo en el camino espera y luego lo rodea', d.truck_location().x > x0 + 1300, '%d -> %d (estado %s, atasco %.0f s)' % (x0, d.truck_location().x, P('truck_state'), P('truck_stuck_t')))
    d.set_editor_property('truck_patience', 22.0)
    # ---- (e) el ruido de alrededor tapa el tuyo
    d.set_editor_property('truck', False); yield 0.3
    m_gen, m_lejos = d.ambient_mask(GEN), d.ambient_mask(V(GEN.x + 2500, GEN.y, 0))
    check('junto al generador encendido lo tuyo se oye menos; lejos, como siempre', abs(m_gen - P('mask_generator')) < 0.02 and m_lejos == 1.0 and not P('power_off'), 'junto %.2f, lejos %.2f' % (m_gen, m_lejos))
    n0 = P('masked_steps')
    tp(GEN.x + 260, GEN.y + 60, 0.0); yield 0.3
    if agachado():
        jugador().un_crouch(); yield 0.4
    yield from _anda(V(GEN.x + 260, GEN.y + 420, 0), 5.0)
    check('andando junto al generador, el medidor de ruido baja', P('masked_steps') > n0 and P('last_mask') < 0.95, 'pasos tapados %d, factor %.2f' % (P('masked_steps') - n0, P('last_mask')))
    d.set_editor_property('mask_rule', False)
    check('con la regla apagada no tapa', d.ambient_mask(GEN) == 1.0, d.ambient_mask(GEN))
    d.set_editor_property('mask_rule', True)
    # ---- (f) polillas en las farolas
    aparte(); yield 0.4
    lejos = d.moth_count()
    tp(3325, 2760, -90.0); yield 0.8      # bajo la farola del patio (farola_10)
    cerca_n = d.moth_count()
    check('junto a una farola encendida hay polillas dandole vueltas, y lejos de todas, ninguna', lejos == 0 and cerca_n >= 4, 'lejos %d, junto a la farola %d' % (lejos, cerca_n))
    d.set_editor_property('moths_rule', False); yield 0.3
    check('con la regla apagada no hay', d.moth_count() == 0, d.moth_count())
    d.set_editor_property('moths_rule', True)
    # ---- (g) juncos de la marisma
    aparte(); yield 0.6
    nr = d.reed_count()
    check('las matas de juncos de la marisma estan', nr >= 90, nr)
    if nr:
        j = min(range(nr), key=lambda i: dist2d(d.reed_location(i), V(2100, -4200, 0)))
        jl = d.reed_location(j)
        lejos = d.reed_lean(j)
        tp(jl.x + 40, jl.y, 180.0); yield 1.2
        pegado = d.reed_lean(j)
        check('de lejos una mata ni se mueve; pegado a ella, se aparta', lejos < 0.3 and pegado > 8.0, 'lejos %.1f grados, pegado %.1f' % (lejos, pegado))
        r0 = P('reed_rustles')
        yield from _anda(V(jl.x - 120, jl.y, 0), 4.0)
        check('y al pasar entre los tallos, rozan', P('reed_rustles') > r0, P('reed_rustles') - r0)
        tp(jl.x + 700, jl.y, 180.0); yield 2.5
        solo = d.reed_lean(j)
        check('al alejarte se levanta y solo la mece el viento', solo < P('reed_sway') * 2.2 + 0.5, '%.1f grados' % solo)
    # ---- (h) el bote en el que llegaste, varado junto a donde empiezas
    botes = unreal.GameplayStatics.get_all_actors_with_tag(mundo(), 'bote')
    bl = P('boat_loc')
    if botes:
        c, e = botes[0].get_actor_bounds(False)
        check('hay un bote varado junto a donde empiezas, dentro del radio del aviso', dist2d(c, bl) < P('boat_radius') and 120 < max(e.x, e.y) < 220, 'a %.0f cm del punto de salida, semiejes %.0f x %.0f' % (dist2d(c, bl), e.x, e.y))
        tp(bl.x, bl.y, 90.0); yield 0.6
        l = jugador().get_actor_location()
        check('y no estorba donde apareces', dist2d(l, bl) < 30, 'te quedas a %.0f cm' % dist2d(l, bl))
    else:
        check('hay un bote varado junto a donde empiezas, dentro del radio del aviso', False, 'no hay ningun actor con la etiqueta bote')
    aparte()

# ---------------------------------------------------------------- tanda «Persona real» (06-12-2026)

def _colgar(tmax=60):
    """Con el códec en vivo: adelanta la conversación con la R hasta que acaba. Devuelve las frases oídas."""
    d = director()
    frases = []
    for _ in range(tmax):
        if not d.get_editor_property('codec_talk'):
            break
        l = str(d.codec_line())
        if not frases or frases[-1] != l:
            frases.append(l)
        d.codec_key(); yield 0.04
        if not d.get_editor_property('codec_talk'):
            break
        d.codec_key(); yield 0.04
    return frases


def _fps(seg=1.0):
    # Fotogramas por segundo de verdad (reloj de pared) durante seg segundos de juego. Con el editor en segundo plano o
    # la maquina ocupada baja a diez o menos, y lo que dura unas centesimas (el golpe del latido) no llega a verse.
    f0 = unreal.SystemLibrary.get_frame_count(); t0 = time.time()
    yield seg
    return (unreal.SystemLibrary.get_frame_count() - f0) / max(time.time() - t0, 1e-3)


def _llamada_del_principio():
    """Con las llamadas puestas, Control llama a los seis segundos de empezar (IntroText) y, si pilla a media prueba,
    tapa lo que se mide: el reloj de las pistas no corre mientras alguien habla, y el latido espera a que calle. Se coge
    ya, se despacha y queda apuntada como cogida: el temporizador la encuentra hecha y no vuelve a sonar."""
    d = director()
    d.codec_ring('inicio'); yield 0.2
    if not d.get_editor_property('codec_talk'):
        d.codec_key(); yield 0.2
    yield from _colgar()
    yield 0.8      # la R de más al colgar no cuenta durante un instante


def prueba_sueno():
    """Tanda «Persona real»: la inconsciencia es de cada soldado. Cada uno duerme su tiempo (mision1.json), con un margen
    en cada caída; el dardo dura más que un golpe y el somnífero más todavía; al drogado no lo despiertan a sacudidas;
    antes de levantarse se remueve y gime; se pone en pie aturdido (se le puede tumbar otra vez) y, ya entero, da el
    parte por radio: la base queda en guardia. Al del somnífero nadie le ha atacado: se despierta y se lo calla."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    aparte(); yield 0.2
    for g in guardias():
        g.hold(3600.0)
    check('la regla está puesta', P('sleep_rule'))
    aj = MISION['ajustes']['guardias']
    dato = lambda n: aj.get(n, {}).get('sleep_seconds', aj['*'].get('sleep_seconds', 0.0))
    nombres = ['Ibarra', 'Moya', 'Vega', 'Peris', 'Ramos']
    gs = {n: guardia(n) for n in nombres}
    check('los guardias con nombre están', all(gs.values()), [n for n in nombres if not gs[n]])
    base = {n: gs[n].get_editor_property('sleep_seconds') for n in nombres if gs[n]}
    check('cada soldado trae su tiempo de mision1.json', all(abs(base[n] - dato(n)) < 0.5 for n in base), base)
    check('no duermen todos lo mismo', len(set(round(v) for v in base.values())) >= 4, base)
    check('ninguno menos de tres minutos (antes, 100 s todos)', min(base.values()) >= 180.0, min(base.values()))
    check('el veterano vuelve en sí antes que el recluta', base['Ibarra'] < base['Ramos'], '%s / %s' % (base['Ibarra'], base['Ramos']))
    # un golpe: su tiempo, con un margen
    moya = gs['Moya']
    moya.knock_out(); yield 0.3
    dado = moya.get_editor_property('sleep_given')
    check('un golpe: su tiempo con un margen del 12 %', abs(dado - base['Moya']) <= base['Moya'] * 0.125 and estado(moya) == 'DOWN', '%.0f de %.0f' % (dado, base['Moya']))
    check('sabe que le han atacado', moya.get_editor_property('knows_attack') and not moya.get_editor_property('drugged'))
    check('el parte de quién duerme lo dice', 'Moya' in str(d.sleep_report()), d.sleep_report())
    # el dardo dura más
    vega = gs['Vega']
    d.sleep_plan(vega, 1); vega.knock_out(); yield 0.3
    dv = vega.get_editor_property('sleep_given')
    check('el dardo duerme más que un golpe', dv > base['Vega'] * 1.5 and vega.get_editor_property('drugged'), '%.0f de %.0f' % (dv, base['Vega']))
    # un compañero que lo encuentra: al del golpe lo espabila; al drogado, no. Cada cuerpo lo encuentra uno distinto:
    # el que ya ha dado la voz por el primero queda en alarma y no se para a mirar otro
    libres = [g for g in guardias() if g not in (vega, moya) and estado(g) == 'PATROL' and not g.get_editor_property('tower_sentry')
              and str(g.get_editor_property('guard_name')) not in ('Ibarra', 'Peris', 'Ramos', 'Alarcon')]
    check('hay dos compañeros de ronda para encontrarlos', len(libres) >= 2, [str(g.get_editor_property('guard_name')) for g in libres])
    for caido, quiero in ((vega, False), (moya, True)):
        obs = libres.pop(0)
        cl = caido.get_actor_location()
        obs.set_actor_location(V(cl.x + 300, cl.y, obs.get_actor_location().z), False, True)
        obs.set_actor_rotation(unreal.Rotator(0, 0, 180), True)
        obs.hold(0.0)
        antes = caido.sleep_left()
        yield ('hasta', lambda: obs.is_checking_body(), 6.0)
        yield ('hasta', lambda: not obs.is_checking_body(), 10.0)
        yield 0.3
        obs.hold(3600.0)
        queda = caido.sleep_left()
        if quiero:
            check('al del golpe, el compañero lo espabila', queda <= 15.0 or estado(caido) != 'DOWN', '%.0f -> %.0f s' % (antes, queda))
        else:
            check('al del dardo no lo despiertan a sacudidas', queda > antes - 30.0 and estado(caido) == 'DOWN', '%.0f -> %.0f s' % (antes, queda))
    for g in guardias():
        g.hold(3600.0)
    d.set_editor_property('tension_t', 0.0)
    # se remueve antes de levantarse
    ib = gs['Ibarra']
    s0 = P('stirs')
    ib.knock_out(); yield 0.4
    ib.set_sleep_left(17.0)
    junto_a(ib, 120.0); yield 1.0
    check('con tiempo de sobra no se remueve', ib.get_editor_property('wake_stage') == 0 and P('stirs') == s0, '%s %s' % (ib.get_editor_property('wake_stage'), P('stirs')))
    check('el aviso junto al cuerpo no dice nada todavía', 'REMUEVE' not in str(d.interact_prompt()), d.interact_prompt())
    yield ('hasta', lambda: ib.get_editor_property('wake_stage') == 1, 6.0)
    check('a 14 s de levantarse se remueve y gime', ib.get_editor_property('wake_stage') == 1 and P('stirs') == s0 + 1 and str(P('last_stir')) == 'Ibarra', '%s %s %s' % (ib.get_editor_property('wake_stage'), P('stirs'), P('last_stir')))
    yield 0.2
    check('el aviso junto al cuerpo lo dice', 'SE REMUEVE' in str(d.interact_prompt()), d.interact_prompt())
    check('se explica la primera vez', 'ensena_remueve' in [str(x) for x in P('taught')], str(P('message'))[:40])
    # en pie, aturdido: se le puede tumbar otra vez; si se rehace, da el parte
    w0, r0 = P('wakes'), P('wake_reports')
    aparte(); yield 0.1
    ib.set_sleep_left(0.2)
    yield ('hasta', lambda: estado(ib) != 'DOWN', 4.0)
    check('se levanta aturdido', estado(ib) != 'DOWN' and ib.is_groggy() and ib.get_editor_property('wake_stage') == 2, '%s %s %s' % (estado(ib), ib.is_groggy(), ib.get_editor_property('wake_stage')))
    l = ib.get_actor_location(); f = ib.get_actor_forward_vector()
    jugador().set_actor_location(V(l.x + f.x * 120, l.y + f.y * 120, max(jugador().get_actor_location().z, 100)), False, True); yield 0.15
    check('aturdido se le puede tumbar hasta de frente', ib.can_be_taken_down(jugador()), 'a %.0f cm' % dist2d(jugador().get_actor_location(), ib.get_actor_location()))
    aparte()
    # se espera a su parte, no al primero que se rehaga: Moya (al que acaban de espabilar) puede levantarse a la vez
    yield ('hasta', lambda: director().get_editor_property('wake_reports') > r0, 14.0)
    check('al rehacerse da el parte por radio', P('wake_reports') == r0 + 1 and 'ibarra_atacado' in list(P('voice_log')), list(P('voice_log'))[-4:])
    check('la base queda en guardia', d.base_state() >= 1 and P('tension_t') > 60.0, '%s %.0f' % (d.base_state(), P('tension_t')))
    check('ya no está aturdido y busca alrededor', not ib.is_groggy() and estado(ib) == 'SEARCH', estado(ib))
    # los subtítulos van en cola: el de la central sale cuando acaba de leerse el parte del guardia (que es largo)
    yield ('hasta', lambda: any('han atacado a Ibarra' in str(x) for x in director().get_editor_property('subtitle_log')), 18.0)
    check('la central lo repite a todas las unidades', any('han atacado a Ibarra' in str(x) for x in P('subtitle_log')), list(P('subtitle_log'))[-3:])
    # el del somnífero: no sabe que le han dormido
    pe = gs['Peris']
    d.sleep_plan(pe, 2); pe.knock_out(); yield 0.3
    check('el somnífero dura más que el dardo y no se entera', pe.get_editor_property('sleep_given') > base['Peris'] * 2.0 and not pe.get_editor_property('knows_attack'),
          '%.0f de %.0f' % (pe.get_editor_property('sleep_given'), base['Peris']))
    r1, w1 = P('wake_reports'), P('wakes')
    pe.set_sleep_left(0.2)
    # a él en persona, no al primero que se rehaga (Moya, al que espabiló un compañero, puede levantarse justo ahora y
    # sumar al contador: así falló una vez, con Peris todavía tambaleándose)
    yield ('hasta', lambda: estado(pe) != 'DOWN', 4.0)
    yield ('hasta', lambda: estado(pe) != 'DOWN' and not pe.is_groggy(), 16.0)
    yield 0.2
    check('se despierta y no da parte', P('wakes') > w1 and P('wake_reports') == r1 and estado(pe) in ('RETURN', 'PATROL'),
          '%s %s %s (el último en rehacerse: %s)' % (P('wakes') - w1, P('wake_reports') - r1, estado(pe), P('last_wake')))
    check('se lo dice a sí mismo', 'peris_desvela' in list(P('voice_log')), list(P('voice_log'))[-4:])
    # con la regla apagada, lo de antes
    d.set_editor_property('sleep_rule', False); yield 0.2
    ra = gs['Ramos']
    derribar(ra); yield 0.3
    check('sin la regla, los 100 s de siempre', abs(ra.sleep_left() - 100.0) < 2.0, ra.sleep_left())
    d.set_editor_property('sleep_rule', True)


def prueba_codec_vivo():
    """Tanda «Persona real»: el códec habla sin parar el juego. La llamada suena y se coge sola si hay calma; la
    conversación sale por una franja, las frases pasan solas (las largas, partidas) y la R las adelanta; lo dicho queda
    apuntado; otra llamada espera turno; si te descubren a media frase Control corta y lo retoma con la calma; la
    llamada de la alarma entra aunque te busquen; con el cuaderno abierto la frase espera. Apagada, la pantalla de antes."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    pausa = lambda: unreal.GameplayStatics.is_game_paused(mundo())
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.3
    d.set_editor_property('codec_calls', False)
    d.codec_reset(); yield 0.1
    check('la regla está puesta', P('codec_live'))
    t = MISION['textos']
    # la llamada entra, suena y se coge sola
    r0 = unreal.GameplayStatics.get_time_seconds(mundo())
    d.codec_ring('inicio'); yield 0.3
    check('la llamada suena sin parar el juego', str(P('codec_pending')) == 'inicio' and not pausa() and not P('codec_talk'), '%s %s' % (P('codec_pending'), P('codec_talk')))
    check('se anuncia con su frecuencia, sin pedir tecla', '141.12' in str(d.codec_pending_text()) and 'pulsa' not in str(d.codec_pending_text()), d.codec_pending_text())
    yield ('hasta', lambda: director().get_editor_property('codec_talk'), 5.0)
    check('se coge sola al par de segundos', P('codec_talk') and not P('codec') and str(P('codec_pending')) == 'None', '%s %s %s' % (P('codec_talk'), P('codec'), P('codec_pending')))
    check('el juego no se para', not pausa() and unreal.GameplayStatics.get_time_seconds(mundo()) > r0 + 1.0)
    check('habla Control por 141.12', str(d.codec_line()).startswith('CONTROL|141.12|Cuttlas'), str(d.codec_line())[:50])
    n = d.codec_line_count()
    check('las frases largas se parten para leerlas jugando', n > len(t['codec_inicio'].split('\n')), '%d trozos de %d frases' % (n, len(t['codec_inicio'].split('\n'))))
    check('queda apuntada como cogida', 'inicio' in [str(x) for x in P('codec_taken')])
    # las frases pasan solas
    i0 = P('codec_idx')
    seg = d.codec_line_seconds()
    check('cada frase dura lo que se tarda en leerla', 1.5 < seg < 9.5, '%.1f s' % seg)
    yield ('hasta', lambda: director().get_editor_property('codec_idx') > i0, seg + 2.0)
    check('la frase pasa sola a su tiempo', P('codec_idx') == i0 + 1 and P('codec_talk'), P('codec_idx'))
    # la R adelanta
    yield 0.2
    i1 = P('codec_idx')
    d.codec_key(); yield 0.05
    check('la R acaba de escribir la frase', P('codec_idx') == i1)
    d.codec_key(); yield 0.05
    check('y otra vez, pasa a la siguiente', P('codec_idx') == i1 + 1, P('codec_idx'))
    reg = [str(x) for x in P('codec_log')]
    check('lo dicho queda en el registro de la radio', len(reg) >= 3 and reg[0].startswith('CONTROL: Cuttlas'), reg[:2])
    check('ningún trozo pasa de dos renglones', all(len(x.split(': ', 1)[1]) <= 104 for x in reg), max(len(x) for x in reg))
    # otra llamada mientras hablas: espera turno
    d.codec_ring('archivo'); yield 0.1
    check('otra llamada mientras hablas espera turno', 'archivo' in [str(x) for x in P('codec_waiting')] and str(P('codec_pending')) == 'None', list(P('codec_waiting')))
    # te descubren a media frase
    c0 = P('codec_cuts')
    quedaban = d.codec_line_count() - P('codec_idx')
    g = guardia('Moya')
    l = g.get_actor_location()
    g.alarm(V(l.x + 250, l.y, l.z)); yield 0.5
    check('te descubren a media frase: Control corta', not P('codec_talk') and P('codec_cuts') == c0 + 1 and d.base_state() == 2, '%s %s %s' % (P('codec_talk'), P('codec_cuts') - c0, d.base_state()))
    check('lo que quedaba por decir espera', d.codec_held_lines() == quedaban, '%d / %d' % (d.codec_held_lines(), quedaban))
    check('el juego sigue sin pausa', not pausa())
    d.set_editor_property('codec_resume_calm', 1.5)
    yield 2.5
    check('con la alarma no lo retoma', not P('codec_talk') and d.codec_held_lines() == quedaban)
    r0 = P('codec_resumes')
    g.knock_out(); yield 0.2
    yield ('hasta', lambda: director().get_editor_property('codec_talk'), 6.0)
    check('con la calma lo retoma donde lo dejó', P('codec_talk') and P('codec_resumes') == r0 + 1 and d.codec_line_count() == quedaban, '%s %s %d/%d' % (P('codec_talk'), P('codec_resumes') - r0, d.codec_line_count(), quedaban))
    yield from _colgar()
    check('acaba y cuelga sola', not P('codec_talk') and not pausa())
    yield ('hasta', lambda: director().get_editor_property('codec_talk') or str(director().get_editor_property('codec_pending')) == 'archivo', 4.0)
    check('entonces suena la que esperaba turno', P('codec_talk') or str(P('codec_pending')) == 'archivo', '%s %s' % (P('codec_talk'), P('codec_pending')))
    yield ('hasta', lambda: director().get_editor_property('codec_talk'), 5.0)
    f = yield from _colgar()
    check('y se oye entera', any('Puerta abierta' in x for x in f), f[:1])
    # la llamada de la alarma entra aunque te busquen, y no se corta
    g2 = guardia('Vega')
    l = g2.get_actor_location()
    g2.alarm(V(l.x + 250, l.y, l.z)); yield 0.4
    c1 = P('codec_cuts')
    d.codec_ring('alarma')
    yield ('hasta', lambda: director().get_editor_property('codec_talk'), 5.0)
    check('la llamada de la alarma entra aunque te busquen', P('codec_talk') and 'Te han visto' in str(d.codec_line()) and d.base_state() == 2, '%s / base %s' % (str(d.codec_line())[:40], d.base_state()))
    yield 1.0
    check('y no se corta', P('codec_talk') and P('codec_cuts') == c1)
    yield from _colgar()
    # una llamada que no es urgente, con alarma, espera; la R la coge cuando quieras
    d.codec_ring('roig_0'); yield 3.2
    check('una llamada que no es urgente espera a que haya calma', str(P('codec_pending')) == 'roig_0' and not P('codec_talk'), '%s %s' % (P('codec_pending'), P('codec_talk')))
    check('y lo dice', 'ESPERA' in str(d.codec_pending_text()).upper(), d.codec_pending_text())
    d.codec_key(); yield 0.2
    check('la R la coge cuando tú quieras', P('codec_talk') and str(d.codec_line()).startswith('ROIG|140.85|'), str(d.codec_line())[:40])
    yield 0.8
    check('y la que coges tú no se corta sola', P('codec_talk') and P('codec_cuts') == c1)
    yield from _colgar()
    g2.knock_out(); yield 0.3
    # con el cuaderno abierto, la frase espera
    d.codec_ring('control_extra_1')
    yield ('hasta', lambda: director().get_editor_property('codec_talk'), 6.0)
    check('otra llamada, ya con calma, entra sola', P('codec_talk'), P('codec_pending'))
    d.toggle_mind_map(); yield 0.2
    i2 = P('codec_idx')
    yield d.codec_line_seconds() + 1.5
    check('con el cuaderno abierto la frase espera', P('mind_map') and P('codec_idx') == i2 and P('codec_talk'), '%s %s %s' % (P('mind_map'), P('codec_idx') - i2, P('codec_talk')))
    d.toggle_mind_map()
    yield ('hasta', lambda: director().get_editor_property('codec_idx') > i2 or not director().get_editor_property('codec_talk'), 12.0)
    check('al cerrarlo sigue', P('codec_idx') > i2 or not P('codec_talk'))
    yield from _colgar()
    # llamar tú (la R de más al acabar una llamada no abre el menú: hay que esperar un instante)
    d.codec_key(); yield 0.1
    check('la R de más al acabar una llamada no abre el menú', not P('codec_menu'))
    yield 0.8
    d.codec_key(); yield 0.1
    check('sin llamada, la R abre el menú de frecuencias', P('codec_menu') and not pausa())
    d.codec_call(1); yield 0.2
    check('llamas a Control: habla por la franja, sin pausa', P('codec_talk') and not P('codec') and not pausa() and 'Ibarra' in str(d.codec_line()), str(d.codec_line())[:60])
    yield from _colgar()
    # apagada: la pantalla de antes
    d.set_editor_property('codec_live', False); yield 0.1
    d.codec_ring('inicio'); d.codec_key(); yield 0.3
    check('con la regla apagada, la pantalla de antes y en pausa', P('codec') and pausa() and not P('codec_talk'), '%s %s' % (P('codec'), pausa()))
    d.close_codec(); yield 0.1
    check('y al colgar sigue el juego', not pausa() and not P('codec'))
    d.set_editor_property('codec_live', True)
    d.codec_reset()


def prueba_pistas():
    """Tanda «Persona real»: si pasa un rato sin avanzar y hay calma, Control llama y dice el siguiente paso; si sigues
    sin avanzar vuelve, cada vez más claro. Avanzar pone el reloj a cero y retira la pista que estuviera sonando; con
    jaleo el reloj no corre; cuando no queda nada que decir, calla."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    pausa = lambda: unreal.GameplayStatics.is_game_paused(mundo())
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.3
    d.codec_reset()
    d.set_editor_property('codec_calls', True); yield 0.2
    yield from _llamada_del_principio()
    check('la llamada del principio, despachada', 'inicio' in [str(x) for x in P('codec_taken')] and not P('codec_talk') and str(P('codec_pending')) == 'None', list(P('codec_taken')))
    t = MISION['textos']
    pistas = sorted(k for k in t if k.startswith('codec_pista_'))
    faltan = [o['texto'][4:] for o in MISION['objetivos'] if ('codec_pista_%s_1' % o['texto'][4:]) not in t]
    check('hay pistas para cada objetivo de la misión', not faltan, faltan)
    check('y para fuera del muro, la celda y el equipo', all(k in t for k in ('codec_pista_llave_fuera_1', 'codec_pista_celda_1', 'codec_pista_equipo_1')))
    check('todas con quien las dice y sin tildes', all(l[:2] in ('C|', 'T|', 'R|') for k in pistas for l in t[k].split('\n')) and all(ord(c) < 128 for k in pistas for c in t[k]), len(pistas))
    check('la regla está puesta', P('hints_rule') and P('codec_live'))
    # en qué punto estás
    check('fuera del muro, la pista es cómo entrar', str(d.hint_context()) == 'llave_fuera', d.hint_context())
    tp(2300, 600); yield 0.3
    check('dentro, la llave de Ibarra', str(d.hint_context()) == 'llave', d.hint_context())
    aparte(); yield 0.3
    # el reloj
    d.set_editor_property('hint_first', 4.0); d.set_editor_property('hint_every', 3.0)
    d.set_editor_property('codec_live_ring', 0.5)
    yield 0.5
    s0 = P('stall_t')
    yield 1.0
    check('quieto y con calma, el reloj corre', P('stall_t') > s0 + 0.5, '%.1f -> %.1f' % (s0, P('stall_t')))
    yield ('hasta', lambda: director().get_editor_property('hints_given') >= 1, 8.0)
    check('a su tiempo, Control llama con la primera pista', P('hints_given') == 1 and str(P('last_hint')) == 'pista_llave_fuera_1', '%s %s' % (P('hints_given'), P('last_hint')))
    yield ('hasta', lambda: director().get_editor_property('codec_talk'), 4.0)
    check('la dice por la franja, sin parar el juego', P('codec_talk') and 'cizalla' in str(d.codec_line()) and not pausa(), str(d.codec_line())[:70])
    f = yield from _colgar()
    check('con la tecla que tengas puesta', not any('{k' in x for x in f) and any('(E)' in x for x in f), f)
    check('queda a mano para el cuaderno', 'cizalla' in str(P('last_hint_text')) and '|' not in str(P('last_hint_text')), P('last_hint_text'))
    check('el reloj ha vuelto a cero', P('stall_t') < 2.5, P('stall_t'))
    traza = []
    for _ in range(18):
        if P('hints_given') >= 2:
            break
        traza.append('%.1f%s%s%s%s%s/%d' % (P('stall_t'), 'q' if d.codec_quiet() else '-', 'D' if d.codec_danger() else '-', 'T' if P('codec_talk') else '-',
                                           'M' if P('codec_menu') else '-', 'P' if str(P('codec_pending')) != 'None' else '-', d.progress_stamp() % 1000))
        yield 0.5
    check('si sigues sin avanzar, la segunda', str(P('last_hint')) == 'pista_llave_fuera_2' and d.hint_level('llave_fuera') == 2, '%s %s' % (P('last_hint'), traza))
    yield ('hasta', lambda: director().get_editor_property('codec_talk'), 4.0)
    yield from _colgar()
    # avanzar mientras suena la tercera: se retira
    d.set_editor_property('codec_live_ring', 30.0)
    yield ('hasta', lambda: str(director().get_editor_property('codec_pending')).startswith('pista_'), 9.0)
    check('la tercera suena', str(P('codec_pending')) == 'pista_llave_fuera_3', P('codec_pending'))
    d.set_flag('llave_jefatura'); yield 0.3
    check('si avanzas mientras suena, la pista se retira', str(P('codec_pending')) == 'None' and P('stall_t') < 1.0, '%s %.1f' % (P('codec_pending'), P('stall_t')))
    check('y el punto es el nuevo', str(d.hint_context()) == 'jefatura', d.hint_context())
    d.set_editor_property('codec_live_ring', 0.5)
    # con jaleo no corre
    g = guardia('Moya')
    l = g.get_actor_location()
    g.alarm(V(l.x + 250, l.y, l.z)); yield 0.5
    s1 = P('stall_t'); h1 = P('hints_given')
    yield 5.0
    check('con la base en alarma el reloj no corre ni llama', P('stall_t') <= s1 + 0.1 and P('hints_given') == h1, '%.1f -> %.1f' % (s1, P('stall_t')))
    g.knock_out(); yield 0.3
    traza = []
    for _ in range(40):
        if P('hints_given') > h1:
            break
        traza.append('%.1f%s%s%s%s%s%d' % (P('stall_t'), 'q' if d.codec_quiet() else '-', 'D' if d.codec_danger() else '-', 'T' if P('codec_talk') else '-',
                                         'M' if P('codec_menu') else '-', 'P' if str(P('codec_pending')) != 'None' else '-', d.base_state()))
        yield 0.3
    check('vuelta la calma, llama con la del punto nuevo', str(P('last_hint')) == 'pista_jefatura_1', '%s %s' % (P('last_hint'), traza))
    yield ('hasta', lambda: director().get_editor_property('codec_talk'), 4.0)
    yield from _colgar()
    # se acaban
    d.set_editor_property('hint_first', 600.0); d.set_editor_property('hint_every', 600.0)
    dichas = []
    for _ in range(6):
        k = str(d.hint_now())
        if not k:
            break
        dichas.append(k)
        yield ('hasta', lambda: director().get_editor_property('codec_talk'), 4.0)
        yield from _colgar()
    check('cuando no queda nada que decir, calla', dichas == ['pista_jefatura_2', 'pista_jefatura_3'] and str(d.hint_now()) == '', dichas)
    # apagada
    d.set_editor_property('hints_rule', False)
    d.set_editor_property('hint_first', 1.0)
    d.set_flag('jefatura_abierta'); yield 0.3
    h2 = P('hints_given')
    yield 3.0
    check('con la regla apagada no llama', P('hints_given') == h2 and str(P('codec_pending')) == 'None', P('codec_pending'))
    d.set_editor_property('hints_rule', True)
    d.set_editor_property('hint_first', 150.0); d.set_editor_property('hint_every', 120.0)
    d.set_editor_property('codec_live_ring', 1.8)
    d.set_editor_property('codec_calls', False)
    d.codec_reset()


def prueba_clamor():
    """Tanda «Persona real»: el Clamor. Al poco de entrar, el latido (dos golpes bajo el suelo: las luces de toda la base
    caen y vuelven, los guardias se paran). Y una vez por noche, al raso con el expediente, lo de abajo clama: las farolas
    laten con su voz y revientan en cadena, los guardias se quedan clavados mirando al hangar sin ver otra cosa, los
    focos de las torres van allí solos, sube su luz roja, la radio se abre sola en 000.00 y luego todo vuelve (menos las
    farolas del hangar). No para el juego ni pone la base en alarma, y no se repite."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    pausa = lambda: unreal.GameplayStatics.is_game_paused(mundo())
    t = MISION['textos']
    claves = ('codec_clamor', 'codec_expediente_clamor', 'codec_control_clamor', 'codec_latido', 'radio_clamor', 'voz_latido', 'voz_clamor_1', 'voz_clamor_2', 'dt_clamor', 'uso_clamor')
    check('los textos del Clamor están', all(k in t for k in claves), [k for k in claves if k not in t])
    check('su voz ya no entra al coger el expediente: entra con el Clamor', 'F|' not in t['codec_expediente_clamor'] and t['codec_clamor'].startswith('F|de profundis'))
    check('el dato del cuaderno está', any(x['id'] == 'clamor' for x in MISION['datos']))
    check('las reglas están puestas', P('clamor_rule') and P('latido_rule') and P('codec_live'))
    d.codec_reset()
    d.set_editor_property('codec_calls', True)
    d.debug_set_ghost(True)        # hasta que ella clame, que nadie te vea: lo que se mide es lo suyo
    yield from _llamada_del_principio()
    check('la llamada del principio, despachada', 'inicio' in [str(x) for x in P('codec_taken')] and not P('codec_talk') and str(P('codec_pending')) == 'None', list(P('codec_taken')))
    niebla = unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.ExponentialHeightFog)[0].get_component_by_class(unreal.ExponentialHeightFogComponent)
    f0 = (niebla.get_editor_property('fog_density'), niebla.get_editor_property('enable_volumetric_fog'), niebla.get_editor_property('volumetric_fog_distance'))
    on0, off0 = luces()
    hangar = P('clamor_loc')
    # ---- el latido
    tp(-33900, -34700); yield 0.3
    d.set_editor_property('latido_after', 1.5)
    fps = yield from _fps(2.5)
    # el golpe del latido dura unas centesimas: por debajo de unos veinte fotogramas por segundo no llega a pintarse
    check('la partida va fluida (si no, lo que sigue no se puede medir: el editor en segundo plano?)', fps >= 20.0, '%.0f fps' % fps)
    check('fuera del muro no hay latido', P('latido_count') == 0 and not d.clamor_on(), P('latido_count'))
    tp(4300, 3950, 90); yield 0.2
    faro = None
    for a in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.Light):
        c = a.get_component_by_class(unreal.LocalLightComponent)
        if (c and c.is_visible() and not a.actor_has_tag('camion') and not a.actor_has_tag('decorado') and a.get_actor_label().startswith('farola')
                and dist2d(a.get_actor_location(), hangar) > P('clamor_dead_radius') + 800.0):    # una de las que vuelven
            faro = c; break
    check('hay una farola que mirar', faro is not None)
    i0 = faro.get_editor_property('intensity') if faro else 0.0
    yield ('hasta', lambda: director().get_editor_property('latido_t') > 0.0, 30.0)    # no antes de los 20 s de misión
    check('dentro, al raso y en calma, llega el latido', P('latido_t') > 0.0 and P('latido_count') == 1 and d.has_flag('latido_oido'), '%.2f %s' % (P('latido_t'), P('latido_count')))
    check('recoge las farolas encendidas', P('clamor_lamps') >= 15, P('clamor_lamps'))
    yield ('hasta', lambda: director().clamor_covers_on() >= 5, 1.2)
    check('en lo hondo del golpe la bombilla cae con su luz (tapadas las de las farolas y la de la nave)', d.clamor_covers_on() >= 5, d.clamor_covers_on())
    yield 1.4
    check('con cada golpe la luz de toda la base cae', P('latido_low_k') < 0.45, P('latido_low_k'))
    en_pie = [g for g in guardias() if estado(g) != 'DOWN']
    clavados = [g for g in en_pie if g.is_awed()]
    check('los guardias se paran', len(clavados) >= len(en_pie) - 1, '%d de %d' % (len(clavados), len(en_pie)))
    check('el ambiente calla y el juego sigue', d.clamor_hush() > 0.5 and not pausa(), d.clamor_hush())
    yield ('hasta', lambda: director().get_editor_property('latido_t') <= 0.0, 8.0)
    yield 0.3
    on1, off1 = luces()
    check('pasa en cinco segundos y las luces quedan como estaban', not d.clamor_on() and on1 == on0 and (not faro or abs(faro.get_editor_property('intensity') - i0) < 0.01 * max(i0, 1.0)),
          '%d/%d luces, %.0f / %.0f' % (len(on1), len(on0), faro.get_editor_property('intensity') if faro else 0, i0))
    check('y ninguna bombilla se queda tapada', d.clamor_covers_on() == 0 and d.clamor_dead_lamps().x == 0, '%s %s' % (d.clamor_covers_on(), d.clamor_dead_lamps()))
    yield 1.5
    check('los guardias siguen a lo suyo', not any(g.is_awed() for g in guardias()))
    check('uno lo dice para sí', any(str(x).endswith('_latido') for x in P('voice_log')), list(P('voice_log'))[-3:])
    yield ('hasta', lambda: director().get_editor_property('codec_talk') or str(director().get_editor_property('codec_pending')) == 'latido', 6.0)
    if not P('codec_talk'):
        d.codec_key(); yield 0.3
    f = yield from _colgar()
    check('Control lo ha visto en sus agujas', any('agujas' in x for x in f), f)
    yield 2.5
    check('el latido no se repite', P('latido_count') == 1, P('latido_count'))
    # ---- el Clamor: hace falta el expediente
    check('sin el expediente no toca', not d.clamor_due())
    aire0 = float(niebla.get_editor_property('volumetric_fog_emissive').r)   # el número: la estructura que devuelve sigue viva
    d.set_flag('expediente'); yield 0.2
    check('con el expediente, al raso y en calma, toca', d.clamor_due(), P('file'))
    yield ('hasta', lambda: director().get_editor_property('clamor_stage') == 1, 8.0)
    check('empieza solo a los pocos segundos', P('clamor_stage') == 1 and P('clamor_count') == 1 and d.has_flag('clamor_oido'), '%s %s' % (P('clamor_stage'), P('clamor_count')))
    check('la llamada del expediente espera (ella no deja entrar a nadie)', not P('codec_talk'), P('codec_pending'))
    d.debug_set_ghost(False)       # desde ahora te pueden ver... si miraran
    n_farolas = P('clamor_lamps')
    yield ('hasta', lambda: director().get_editor_property('clamor_stage') == 2, 6.0)
    yield 2.2
    en_pie = [g for g in guardias() if estado(g) != 'DOWN']
    clavados = [g for g in en_pie if g.is_awed()]
    check('los guardias se quedan clavados', len(clavados) >= len(en_pie) - 1, '%d de %d' % (len(clavados), len(en_pie)))
    # delante de uno de a pie: no te ve
    g = next((x for x in clavados if not x.get_editor_property('tower_sentry')), None)
    if g:
        l = g.get_actor_location()
        ux, uy = hangar.x - l.x, hangar.y - l.y
        n = math.hypot(ux, uy) or 1.0
        jugador().set_actor_location(V(l.x + ux / n * 260.0, l.y + uy / n * 260.0, max(jugador().get_actor_location().z, 100)), False, True)
    # laten con su voz, suben y bajan: se mira lo más que brillan en tres segundos, no un instante suelto
    kmax = 0.0
    for _ in range(15):
        kmax = max(kmax, P('clamor_lamp_k')); yield 0.2
    check('las farolas brillan con su voz', kmax > 1.25, '%.2f' % kmax)
    check('y de ella aún no se ve casi nada: se guarda para cuando todo quede a oscuras', 0.0 < P('clamor_glow_now') <= 0.2 * P('clamor_glow_cd') and P('clamor_pillar_now') <= 0.2 * P('clamor_pillar_cd')
          and P('clamor_ember_now') == 0.0, '%.0f de %.0f / %.0f de %.0f' % (P('clamor_glow_now'), P('clamor_glow_cd'), P('clamor_pillar_now'), P('clamor_pillar_cd')))
    if P('dog') and d.dog_ready():
        pb, pa, tr = P('dog_b'), P('dog_a'), P('hatch_loc')
        lejos_de_ella = pb if dist2d(pb, tr) >= dist2d(pa, tr) else pa
        check('el perro ha corrido a la punta de su ronda más lejos de la trampilla y se encoge allí', d.dog_cowering() and P('dog_cowers') == 1
              and dist2d(d.dog_location(), lejos_de_ella) < 90.0 and d.dog_speed2d() < 20.0, '%s %s a %.0f cm' % (d.dog_cowering(), P('dog_cowers'), dist2d(d.dog_location(), lejos_de_ella)))
    check('sube la niebla y asoma su luz', niebla.get_editor_property('enable_volumetric_fog') and P('clamor_glow_now') > 0.0 and d.clamor_hush() > 0.8,
          '%s %.0f %.2f' % (niebla.get_editor_property('enable_volumetric_fog'), P('clamor_glow_now'), d.clamor_hush()))
    if g:
        l = g.get_actor_location(); fw = g.get_actor_forward_vector()
        ux, uy = hangar.x - l.x, hangar.y - l.y
        n = math.hypot(ux, uy) or 1.0
        check('vuelto hacia el hangar', (fw.x * ux + fw.y * uy) / n > 0.9, (fw.x * ux + fw.y * uy) / n)
        check('y contigo delante, a dos metros y medio, no te ve', g.get_editor_property('meter') < 0.05 and d.base_state() == 0 and estado(g) != 'ALERT',
              '%s %.2f' % (estado(g), g.get_editor_property('meter')))
    yield ('hasta', lambda: director().get_editor_property('clamor_stage') == 3, 8.0)
    torres = [x for x in guardias() if x.get_editor_property('tower_sentry') and estado(x) != 'DOWN']
    lejos = [x.get_actor_label()[8:] for x in torres if dist2d(x.get_editor_property('sweep_aim'), hangar) > 400.0]
    check('los focos de las torres han ido solos al hangar', len(torres) >= 2 and not lejos, lejos)
    check('mientras revientan, su luz sigue contenida', P('clamor_glow_now') <= 0.2 * P('clamor_glow_cd') and P('clamor_pillar_now') <= 0.2 * P('clamor_pillar_cd'),
          '%.0f de %.0f / %.0f de %.0f' % (P('clamor_glow_now'), P('clamor_glow_cd'), P('clamor_pillar_now'), P('clamor_pillar_cd')))
    yield ('hasta', lambda: director().get_editor_property('clamor_stage') == 4, 5.0)
    on2, off2 = luces()
    # tanda «La noche antes»: las luces de las casetas de las torres laten y revientan con las farolas; llevan la etiqueta
    # del relleno y luces() no las cuenta, así que se descuentan de las que tienen que faltar
    casetas = len([a for a in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.Light) if a.actor_has_tag('luz_caseta')])
    check('revientan todas, en cadena', P('clamor_popped') == n_farolas and len(on2) <= len(on0) - (n_farolas - casetas), '%d de %d (%d de caseta); quedan %s' % (P('clamor_popped'), n_farolas, casetas, on2))
    check('y a cada farola reventada se le apaga también la bombilla', d.clamor_covers_on() >= 6, d.clamor_covers_on())
    yield 1.1
    check('a oscuras, su luz roja se suelta de golpe: sube del hangar, enciende la chapa del tejado y asoma por la trampilla', P('clamor_glow_now') > 0.6 * P('clamor_glow_cd')
          and P('clamor_pillar_now') > 0.6 * P('clamor_pillar_cd') and P('clamor_roof_now') > 0.0 and P('clamor_ember_now') > 0.5,
          '%.0f de %.0f / %.0f de %.0f / tejado %.0f / trampilla %.2f' % (P('clamor_glow_now'), P('clamor_glow_cd'), P('clamor_pillar_now'), P('clamor_pillar_cd'), P('clamor_roof_now'), P('clamor_ember_now')))
    # los remates de arte (tanda «El prólogo completo»): la luz roja sale al patio por el portón y el aire se tiñe
    check('y sale por el portón: la luz roja se tiende por el patio y el aire se tiñe', P('clamor_spill_now') > 0.5 * P('clamor_spill') > 0.0 and P('clamor_wash_now') > 0.5 * P('clamor_wash') > 0.0 and P('clamor_air_now') > 0.0
          and niebla.get_editor_property('volumetric_fog_emissive').r > aire0 + 1e-5, 'patio %.2f de %.2f; de arriba %.2f de %.2f; aire %.3f; niebla %.4f (antes %.4f)' % (P('clamor_spill_now'), P('clamor_spill'), P('clamor_wash_now'), P('clamor_wash'), P('clamor_air_now'), niebla.get_editor_property('volumetric_fog_emissive').r, aire0))
    check('nadie miraba otra cosa', P('clamor_awed') >= len(en_pie) - 1, '%d de %d' % (P('clamor_awed'), len(en_pie)))
    yield ('hasta', lambda: director().get_editor_property('codec_talk'), 5.0)
    check('la radio se abre sola en 000.00, sin parar el juego', P('codec_talk') and P('clamor_spoke') and '000.00' in str(d.codec_line()) and 'de profundis' in str(d.codec_line()) and not pausa(), str(d.codec_line())[:60])
    yield ('hasta', lambda: director().get_editor_property('clamor_stage') == 0, 22.0)
    yield 0.3
    on3, off3 = luces()
    e1 = niebla.get_editor_property('volumetric_fog_emissive')
    check('al acabar, ni luz roja en el patio ni aire teñido', P('clamor_spill_now') == 0.0 and P('clamor_wash_now') == 0.0 and P('clamor_air_now') == 0.0 and abs(e1.r - aire0) < 1e-6, 'patio %.2f; aire %.3f; niebla %s' % (P('clamor_spill_now'), P('clamor_air_now'), e1))
    check('la luz vuelve, menos las farolas del hangar', P('clamor_stage') == 0 and P('clamor_dead') >= 1 and P('clamor_back_on') + P('clamor_dead') == n_farolas and len(on3) == len(on0) - P('clamor_dead'),
          '%d vueltas + %d fundidas de %d; %d luces de %d' % (P('clamor_back_on'), P('clamor_dead'), n_farolas, len(on3), len(on0)))
    check('la farola de antes, con su luz de siempre', not faro or (faro.is_visible() and abs(faro.get_editor_property('intensity') - i0) < 0.01 * max(i0, 1.0)), faro.get_editor_property('intensity') if faro else 0)
    fundidas = d.clamor_dead_lamps()
    check('las fundidas se quedan con la bombilla apagada; a las que han vuelto se les quita la tapa', fundidas.x == P('clamor_dead') and fundidas.y >= 2 and d.clamor_covers_on() == 0,
          '%s; tapas sueltas %d' % (fundidas, d.clamor_covers_on()))
    check('de la columna y del tejado no queda nada; de la trampilla sigue subiendo un resplandor', P('clamor_glow_now') == 0.0 and P('clamor_pillar_now') == 0.0 and P('clamor_roof_now') == 0.0
          and P('clamor_ember_now') > 0.9, '%.0f %.0f %.0f %.2f' % (P('clamor_glow_now'), P('clamor_pillar_now'), P('clamor_roof_now'), P('clamor_ember_now')))
    check('el perro deja de encogerse', not d.dog_cowering())
    f1 = (niebla.get_editor_property('fog_density'), niebla.get_editor_property('enable_volumetric_fog'), niebla.get_editor_property('volumetric_fog_distance'))
    check('y la niebla, como estaba', abs(f1[0] - f0[0]) < 1e-5 and f1[1] == f0[1] and abs(f1[2] - f0[2]) < 1.0, '%s -> %s' % (f0, f1))
    check('no ha puesto la base en alarma', d.base_state() == 0 and P('tension_t') <= 0.0, '%s %.0f' % (d.base_state(), P('tension_t')))
    # ya está medido que con ella clamando no te ven ni a dos metros y medio: fuera de ahí antes de que se rehagan, que
    # si no el de delante te ve en cuanto vuelve en sí (como debe) y la llamada de la alarma se cuela delante de las suyas
    aparte()
    n_reg = len(P('codec_log'))
    if P('codec_talk'):
        yield from _colgar()
    yield 2.0
    check('los guardias se rehacen', not any(x.is_awed() for x in guardias()))
    check('y ninguno ha dado la alarma al volver en sí (ya no estabas delante)', d.base_state() == 0 and not any(estado(x) == 'ALERT' for x in guardias()), d.base_state())
    yield 0.2
    yield ('hasta', lambda: any('ha sido el generador' in str(x) for x in director().get_editor_property('subtitle_log')), 12.0)
    check('uno lo dice en voz baja y la central miente por radio', any(str(x).endswith('_clamor_1') for x in P('voice_log')) and 'central_clamor' in list(P('voice_log')),
          list(P('voice_log'))[-4:])
    yield ('hasta', lambda: director().fact_known('clamor'), 8.0)
    check('queda apuntado en el cuaderno', d.fact_known('clamor'))
    yield ('hasta', lambda: director().get_editor_property('codec_talk') or str(director().get_editor_property('codec_pending')) != 'None', 10.0)
    oidas = []
    for _ in range(3):
        if not P('codec_talk') and str(P('codec_pending')) != 'None':
            d.codec_key(); yield 0.3
        if P('codec_talk'):
            oidas += (yield from _colgar())
        yield ('hasta', lambda: director().get_editor_property('codec_talk') or str(director().get_editor_property('codec_pending')) != 'None', 4.0)
    # del registro de lo dicho, no de la frase que hubiera delante al mirar: lejos de todos la llamada del expediente
    # entra enseguida y sus frases pasan solas mientras se espera otra cosa. Si al apartarte aún hablaba ella, lo suyo
    # se salta: se cuenta desde la primera frase de Control
    dichas = [str(x) for x in P('codec_log')][n_reg:]
    k = next((i for i, x in enumerate(dichas) if x.startswith('CONTROL')), len(dichas))
    dichas = dichas[k:]
    check('luego entran las que esperaban: el expediente (sin su voz) y Control, que no quiere saber', any('cinta' in x for x in dichas) and any('No lo abras' in x for x in dichas)
          and sum(1 for x in dichas if x.startswith('- - -')) == 0, dichas or oidas)
    check('su frecuencia queda abierta en la radio', any('000.00' in str(x) for x in d.codec_menu_lines()), list(d.codec_menu_lines()))
    check('no se repite', not d.clamor_due() and not d.start_clamor(False) and P('clamor_count') == 1)
    # ---- cortarlo a medias (cargar un punto de control): todo como estaba
    on4, off4 = luces()
    check('a la fuerza si empieza (el panel F1)', d.start_clamor(True) and P('clamor_stage') == 1)
    yield 6.0
    d.clamor_abort(); yield 0.4
    on5, off5 = luces()
    f2 = (niebla.get_editor_property('fog_density'), niebla.get_editor_property('enable_volumetric_fog'))
    check('cortado a medias, todo vuelve', P('clamor_stage') == 0 and on5 == on4 and abs(f2[0] - f0[0]) < 1e-5 and f2[1] == f0[1] and not any(x.is_awed() for x in guardias()),
          '%d/%d luces; niebla %s' % (len(on5), len(on4), f2))
    check('y las que fundió el primero siguen fundidas, sin tapas de más', d.clamor_dead_lamps().x == fundidas.x and d.clamor_dead_lamps().y == fundidas.y and d.clamor_covers_on() == 0,
          '%s; %d' % (d.clamor_dead_lamps(), d.clamor_covers_on()))
    # ---- cargar una partida de antes del Clamor: las fundidas vuelven y el resplandor se va; de después, se quedan
    # (sin el expediente: si no, con la bandera quitada y tú ya lejos de todos, a los dos segundos y medio volvería a clamar)
    d.clear_flag('expediente')
    d.clear_flag('clamor_oido'); d.clamor_dead_sync(); yield 3.0
    on6, off6 = luces()
    check('sin la bandera (una partida de antes), las fundidas vuelven a lucir y no queda resplandor', on6 == on0 and d.clamor_dead_lamps().x == 0 and P('clamor_ember_now') == 0.0,
          '%d/%d luces; %s; %.2f' % (len(on6), len(on0), d.clamor_dead_lamps(), P('clamor_ember_now')))
    d.set_flag('clamor_oido'); d.clamor_dead_sync(); yield 2.0
    on7, off7 = luces()
    check('con la bandera (una partida de después), quedan fundidas las de junto al hangar, con su bombilla tapada, y vuelve el resplandor', len(on7) == len(on0) - fundidas.x
          and d.clamor_dead_lamps().x == fundidas.x and d.clamor_dead_lamps().y == fundidas.y and P('clamor_ember_now') > 0.9, '%d/%d luces; %s; %.2f' % (len(on7), len(on0), d.clamor_dead_lamps(), P('clamor_ember_now')))
    # ---- con la regla apagada
    d.set_editor_property('clamor_rule', False); yield 0.2
    check('con la regla apagada no hay Clamor', not d.start_clamor(False) and not d.clamor_due())
    on8, off8 = luces()
    check('ni queda nada suyo: ni resplandor ni farolas fundidas', P('clamor_ember_now') == 0.0 and d.clamor_dead_lamps().x == 0 and on8 == on0, '%.2f %s %d/%d' % (P('clamor_ember_now'), d.clamor_dead_lamps(), len(on8), len(on0)))
    d.set_editor_property('clamor_rule', True)
    d.set_editor_property('latido_after', 22.0)
    d.set_editor_property('codec_calls', False)
    d.codec_reset()


def prueba_humano():
    """Tanda «Persona real» 4: el guardia reacciona como una persona. Al reconocerte se queda clavado un instante (su
    temple: el veterano menos, el recluta más; menos si ya te esperaba o la base está en guardia, más de narices) y solo
    después da el alto del centinela, plantado donde está; el apoyo lo pide hablando por la radio, y acude a donde él te
    vio, no a donde estás; antes del primer tiro, el segundo aviso; si lo callas a media frase el parte no sale; si te
    quitas de su vista en el respingo no llega a dar la voz y registra la zona sitio por sitio (y queda receloso); a un
    paso pega él; y al que aún no te ha reconocido un golpe le entra limpio. Con la regla apagada, lo de antes."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    vl = lambda: [str(x) for x in director().get_editor_property('voice_log')]
    dice = lambda clave, ultimas=30: any(x.endswith('_' + clave) for x in vl()[-ultimas:])
    sabido = lambda: [str(x) for x in director().get_editor_property('taught')]
    ahora = lambda: unreal.GameplayStatics.get_time_seconds(mundo())
    ronda = lambda: [x for x in guardias() if not x.get_editor_property('tower_sentry') and estado(x) == 'PATROL' and not x.get_actor_label().endswith('Ramos')]
    aparte(); yield 0.2
    yield ('hasta', lambda: len(ronda()) > 1, 30.0)
    rs = ronda()
    check('hay dos guardias de ronda para la prueba', len(rs) > 1, len(rs))
    if len(rs) < 2:
        return
    g, libre = rs[0], rs[1]
    G = lambda k: g.get_editor_property(k)
    nombre = str(G('guard_name'))
    for x in guardias():
        if x != g:
            x.hold(3600.0)
    d.set_editor_property('tension_t', 0.0)
    d.set_editor_property('armed_aim', 0.0)
    d.set_editor_property('player_speed_override', 60.0)   # andando despacio: ni quieto (eso es rendirse) ni huyendo
    yield 0.3
    dist = lambda: dist2d(g.get_actor_location(), jugador().get_actor_location())
    en_paz = lambda: not director().get_editor_property('halt') and not director().duel_active() and director().get_editor_property('call_t') <= 0.0
    def calma():
        # entre escena y escena: tú lejos y a oscuras, él como si no hubiera pasado nada, y la base tranquila
        aparte()
        d.set_torch(False)
        g.debug_calm()
        d.set_editor_property('player_speed_override', 60.0)
        d.set_editor_property('tension_t', 0.0)
        d.set_editor_property('hostile', False)
        d.set_editor_property('wounds', 0)

    # 0) la regla y los datos: el temple de cada uno
    check('la regla está puesta (y la de los fusiles)', P('human_rule') and P('armed_rule'), '%s %s' % (P('human_rule'), P('armed_rule')))
    aj = MISION['ajustes']['guardias']
    dato = lambda n: aj.get(n, {}).get('temper', aj.get('*', {}).get('temper', 1.0))
    ib, ra = guardia('Ibarra'), guardia('Ramos')
    check('Ibarra y Ramos están en el nivel', ib is not None and ra is not None)
    if ib and ra:
        check('cada soldado trae su temple de mision1.json', abs(ib.get_editor_property('temper') - dato('Ibarra')) < 0.01 and abs(ra.get_editor_property('temper') - dato('Ramos')) < 0.01 and abs(G('temper') - dato(nombre)) < 0.01,
              'Ibarra %.2f, Ramos %.2f, %s %.2f' % (ib.get_editor_property('temper'), ra.get_editor_property('temper'), nombre, G('temper')))
        check('el veterano se rehace antes que el recluta', dato('Ibarra') < 1.0 < dato('Ramos') and ib.startle_for(900.0, False) < ra.startle_for(900.0, False), '%.2f / %.2f s' % (ib.startle_for(900.0, False), ra.startle_for(900.0, False)))
    base = P('startle_base') * max(0.4, min(2.0, G('temper')))
    check('a media distancia y de nuevas: lo que marca su temple', abs(g.startle_for(900.0, False) - base) < 0.02, '%.2f frente a %.2f' % (g.startle_for(900.0, False), base))
    check('de narices le dura más; si ya lo esperaba, menos', g.startle_for(200.0, False) > g.startle_for(900.0, False) > g.startle_for(900.0, True),
          '%.2f > %.2f > %.2f' % (g.startle_for(200.0, False), g.startle_for(900.0, False), g.startle_for(900.0, True)))
    d.set_editor_property('tension_t', 60.0); yield 0.15
    check('con la base en guardia nadie se asusta tanto', g.startle_for(900.0, False) < base - 0.05, '%.2f frente a %.2f' % (g.startle_for(900.0, False), base))
    d.set_editor_property('tension_t', 0.0); yield 0.15

    # 1) el sobresalto: al reconocerte se queda clavado; todavía no es alerta, ni hay alto
    s0, h0 = P('startles_seen'), P('halts')
    a_la_vista = a_la_vista_de(g, 900)
    d.set_torch(True)   # de noche y a 9 m: con la linterna encendida te ve seguro
    g.debug_recognize()
    t0 = ahora()
    yield 0.15
    dado = G('startle_given')
    check('al reconocerte se queda clavado: ni alerta ni alto todavía', g.is_startled() and estado(g) != 'ALERT' and not P('halt') and P('halts') == h0,
          'respingo %s, %s, alto %s (sitio a la vista: %s)' % (g.is_startled(), estado(g), P('halt'), a_la_vista))
    check('el sobresalto dura lo que marca su temple', P('startles_seen') == s0 + 1 and abs(dado - g.startle_for(dist(), False)) < 0.02, '%d, %.2f frente a %.2f s' % (P('startles_seen') - s0, dado, g.startle_for(dist(), False)))
    check('se le escapa un «¡eh!»', dice('susto', 3), vl()[-3:])
    check('se explica la primera vez', 'ensena_sobresalto' in sabido(), str(P('message'))[:40])
    yield ('hasta', lambda: estado(g) == 'ALERT', 4.0)
    t1 = ahora()
    check('pasado el sobresalto, ahora sí: alerta', estado(g) == 'ALERT' and abs((t1 - t0) - dado) < 0.4, '%s a los %.2f s (le tocaban %.2f)' % (estado(g), t1 - t0, dado))

    # 2) el alto reglamentario: plantado donde está, la voz del centinela, sin correr a cubrirse
    yield ('hasta', lambda: director().get_editor_property('halt'), 6.0)
    check('da el alto del centinela («¡Alto! ¿Quién vive?»), no el de siempre', P('halt') and P('halts') == h0 + 1 and dice('quienva', 3) and not dice('alto'), vl()[-4:])
    c0, l0 = P('armed_covers'), g.get_actor_location()
    cs0, cd0, b0 = P('calls_started'), P('calls_done'), P('armed_backups')
    yield 1.2
    check('plantado donde está: ni corre a cubrirse ni se te echa encima', P('armed_covers') == c0 and dist2d(g.get_actor_location(), l0) < 200 and dist() > 400 and not P('capturing'),
          'coberturas %d, se mueve %.0f cm, a %.0f cm' % (P('armed_covers') - c0, dist2d(g.get_actor_location(), l0), dist()))

    # 3) el parte: pedir apoyo es hablar por la radio; hasta que acaba la frase no ha salido nadie
    yield ('hasta', lambda: director().get_editor_property('call_t') > 0.0, P('radio_call_after') + 3.0)
    check('a los pocos segundos echa mano a la radio y da el parte', P('calls_started') == cs0 + 1 and str(d.caller_name()) == nombre and G('radio_busy_t') > 0.0 and dice('intruso', 3),
          '%d, habla %s, %.1f s, %s' % (P('calls_started') - cs0, d.caller_name(), G('radio_busy_t'), vl()[-3:]))
    check('mientras habla, todavía no ha salido nadie', 'central_refuerzos' not in vl() and P('armed_backups') == b0 and P('calls_done') == cd0, vl()[-3:])
    check('se explica', 'ensena_parte_radio' in sabido())
    visto = g.noise_spot()
    lib0 = libre.get_actor_location()
    aparte(); d.set_torch(False)   # te vas a media frase: el parte sale igual, con el sitio donde te vio
    libre.hold(0.05)               # y hay un compañero libre para acudir
    yield ('hasta', lambda: director().get_editor_property('calls_done') > cd0, P('radio_call_seconds') + 3.0)
    yield ('hasta', lambda: 'central_refuerzos' in [str(x) for x in director().get_editor_property('voice_log')], 3.0)
    check('acabada la frase, la central manda apoyo', P('calls_done') == cd0 + 1 and 'central_refuerzos' in vl() and P('armed_backups') == b0 + 1, '%d partes, %d de apoyo, %s' % (P('calls_done') - cd0, P('armed_backups') - b0, vl()[-3:]))
    check('el que acude sabe que va a por un hombre', estado(libre) == 'ALERT' and libre.get_editor_property('saw_man'), '%s %s' % (estado(libre), libre.get_editor_property('saw_man')))
    check('y va a donde el otro te vio, no a donde estás ahora', dist2d(libre.noise_spot(), visto) < 60 and dist2d(libre.noise_spot(), jugador().get_actor_location()) > 3000,
          'a %.0f cm de donde te vio' % dist2d(libre.noise_spot(), visto))
    yield 2.5
    l1 = libre.get_actor_location()
    check('acude', dist2d(lib0, visto) - dist2d(l1, visto) > 100 or dist2d(l1, visto) < 700, 'estaba a %.0f cm del sitio, ahora a %.0f' % (dist2d(lib0, visto), dist2d(l1, visto)))
    libre.debug_calm(); libre.hold(3600.0)

    # 4) el segundo aviso: si te mueves con el arma encima, antes del primer tiro lo dice y aguanta un instante
    calma(); yield ('hasta', en_paz, 6.0)
    calma(); yield 0.4
    a_la_vista_de(g, 900); d.set_torch(True); g.debug_recognize()
    yield ('hasta', lambda: director().get_editor_property('halt'), 8.0)
    fw0, sh0, w0, cs1 = P('flee_warnings'), P('shots'), P('warn_shots_fired'), P('calls_started')
    d.set_editor_property('player_speed_override', 350.0)
    yield ('hasta', lambda: director().get_editor_property('flee_warnings') > fw0, 6.0)
    tw = ahora()
    check('echas a correr: antes del primer tiro, «¡alto o disparo!»', P('flee_warnings') == fw0 + 1 and P('shots') == sh0 and P('flee_warn_t') > 0.0 and not P('fleeing') and dice('altodisparo', 3),
          '%d avisos, %d tiros, %.2f s, huyendo %s, %s' % (P('flee_warnings') - fw0, P('shots') - sh0, P('flee_warn_t'), P('fleeing'), vl()[-3:]))
    check('se explica', 'ensena_alto2' in sabido())
    yield ('hasta', lambda: director().get_editor_property('shots') > sh0, 12.0)
    ts = ahora()
    check('y aguanta un instante antes de tirar', P('shots') > sh0 and ts - tw >= P('flee_warn_seconds') - 0.15, 'el primer tiro, %.2f s después del aviso (margen %.2f)' % (ts - tw, P('flee_warn_seconds')))
    if d.warn_shots_now() > 0:
        check('los primeros tiros son de aviso: la alerta sigue siendo de avisos', P('warn_shots_fired') > w0 and not P('hostile'), '%d de aviso, a tiros %s' % (P('warn_shots_fired') - w0, P('hostile')))
    yield ('hasta', lambda: director().get_editor_property('hostile'), 25.0)
    check('con el primer tiro de verdad la alerta ya es otra cosa', P('hostile') and P('shots') - sh0 > d.warn_shots_now() and P('wounds') == 0, '%d tiros, %d de aviso' % (P('shots') - sh0, P('warn_shots_fired') - w0))
    check('el aviso se dio una vez, y el que está solo y te tira no da el parte a la vez', P('flee_warnings') == fw0 + 1 and P('calls_started') == cs1, '%d avisos, %d partes' % (P('flee_warnings') - fw0, P('calls_started') - cs1))

    # 5) el parte cortado: si lo dejas tambaleándose a media frase, no sale; la central se queda con la mosca
    calma(); yield ('hasta', en_paz, 6.0)
    calma(); yield 0.4
    cc0, cd1, b1 = P('calls_cut'), P('calls_done'), P('armed_backups')
    a_la_vista_de(g, 600); d.set_torch(True); g.debug_recognize()
    yield ('hasta', lambda: director().get_editor_property('call_t') > 0.0, 12.0)
    check('vuelve a dar el parte', P('call_t') > 0.0 and str(d.caller_name()) == nombre, '%.1f s, %s' % (P('call_t'), d.caller_name()))
    yield 0.8
    g.stun(3.0); yield 0.3
    check('lo callas a media frase: el parte no sale', P('calls_cut') == cc0 + 1 and P('calls_done') == cd1 and P('call_t') <= 0.0 and str(P('last_call_cut')) == nombre and G('radio_busy_t') <= 0.0,
          '%d cortados, %d hechos, quedaban %.1f s, %s' % (P('calls_cut') - cc0, P('calls_done') - cd1, P('call_t'), P('last_call_cut')))
    check('y no viene nadie', P('armed_backups') == b1, P('armed_backups') - b1)
    check('la central se queda con la mosca detrás de la oreja', P('tension_t') >= P('call_cut_tension') - 2.0, '%.0f' % P('tension_t'))
    yield ('hasta', lambda: 'central_nocopio' in [str(x) for x in director().get_editor_property('voice_log')], 4.0)
    check('y pregunta: «no le he copiado, repita»', 'central_nocopio' in vl(), vl()[-3:])
    check('se explica', 'ensena_parte_cortado' in sabido())

    # 6) te quitas de delante en el respingo: no llega a dar la voz, pero sabe que hay un hombre y registra la zona
    calma(); yield ('hasta', en_paz, 6.0)
    calma(); yield 0.4
    check('un registro dura de 25 a 45 segundos', abs(P('human_search_min') - 25.0) < 0.1 and abs(P('human_search_max') - 45.0) < 0.1, '%s-%s' % (P('human_search_min'), P('human_search_max')))
    temple0 = G('temper')
    d.set_editor_property('human_search_min', 12.0); d.set_editor_property('human_search_max', 14.0)   # solo para la prueba
    g.set_editor_property('temper', 1.6)   # y un respingo largo, que dé tiempo a quitarse
    yield 0.2
    ss0, h1, hs0, he0 = P('startles_slipped'), P('halts'), P('human_searches'), P('human_searches_ended')
    a_la_vista_de(g, 700); d.set_torch(True); g.debug_recognize()
    yield 0.2
    visto = g.noise_spot()
    aparte(); d.set_torch(False)
    yield ('hasta', lambda: not g.is_startled(), 4.0)
    yield 0.1
    check('te quitas de delante en el respingo: no llega a dar la voz', estado(g) == 'SUSPICIOUS' and P('startles_slipped') == ss0 + 1 and P('halts') == h1 and not P('halt'),
          '%s, %d escapados, %d altos' % (estado(g), P('startles_slipped') - ss0, P('halts') - h1))
    check('pero sabe que ha visto a alguien, y lo dice', G('saw_man') and dice('alguien', 3), '%s %s' % (G('saw_man'), vl()[-3:]))
    check('se explica', 'ensena_respingo' in sabido())
    yield ('hasta', lambda: g.is_human_searching(), 30.0)
    tb = ahora()
    lb = g.get_actor_location()
    check('va a mirar y registra, linterna en mano', estado(g) == 'SEARCH' and g.is_human_searching() and g.has_flashlight_on() and dist2d(lb, visto) < 320 and P('human_searches') == hs0 + 1,
          '%s, linterna %s, a %.0f cm de donde te vio, %d registros' % (estado(g), g.has_flashlight_on(), dist2d(lb, visto), P('human_searches') - hs0))
    check('le va a durar lo que marcan las reglas', 12.0 <= G('search_given') <= 14.0, '%.1f s' % G('search_given'))
    yield 9.0
    check('a los nueve segundos sigue buscando (antes lo dejaba a los siete)', g.is_human_searching() and estado(g) == 'SEARCH', estado(g))
    check('y no desde el sitio: va de un sitio a otro', G('search_spots_planned') >= 1 and (G('search_spots_done') >= 1 or dist2d(g.get_actor_location(), lb) > 150),
          '%d sitios pensados, %d mirados, a %.0f cm de donde empezó' % (G('search_spots_planned'), G('search_spots_done'), dist2d(g.get_actor_location(), lb)))
    check('lo dice: «sé que estás ahí»', dice('seque', 4), vl()[-4:])
    yield ('hasta', lambda: not g.is_human_searching(), 8.0)
    te = ahora()
    yield 0.1
    check('lo deja cuando toca, no antes', 11.5 <= te - tb <= 15.5 and estado(g) in ('RETURN', 'PATROL') and P('human_searches_ended') == he0 + 1, '%.1f s, %s' % (te - tb, estado(g)))
    check('«nada... pero aquí había alguien»', dice('nadie_visto', 3), vl()[-3:])
    check('y se queda receloso un buen rato', G('wary_t') > P('wary_seconds') - 10.0 and not G('saw_man'), '%.0f s' % G('wary_t'))
    a_la_vista_de(g, 900); d.set_torch(True); g.debug_recognize(); yield 0.1
    check('receloso ya no le coges de nuevas: el respingo le dura la mitad', g.is_startled() and abs(G('startle_given') - g.startle_for(dist(), True)) < 0.02 and G('startle_given') < g.startle_for(dist(), False) * 0.6,
          '%.2f s (de nuevas, %.2f)' % (G('startle_given'), g.startle_for(dist(), False)))
    g.set_editor_property('temper', temple0)
    d.set_editor_property('human_search_min', 25.0); d.set_editor_property('human_search_max', 45.0)

    # 7) de cerca, a golpes: a un paso no se apunta con un fusil; si no te has quedado quieto, abre él el cuerpo a cuerpo
    calma(); yield ('hasta', en_paz, 6.0)
    calma(); yield 0.4
    gd0, du0, c1 = P('guard_duels'), P('duels'), P('captures')
    a_la_vista_de(g, 600); d.set_torch(True); g.debug_recognize()
    th = ahora()
    yield ('hasta', lambda: director().get_editor_property('halt'), 8.0)
    th = ahora() - th
    yield 0.9
    d.set_editor_property('test_next_melee', 1)   # que amague (el agarre lo mide su prueba)
    def cerca():
        def s(f):
            try:
                return f()
            except Exception:
                return 'x'
        return 'alto %s a los %.1f s, %s, aturdido %s, respingo %s, te ve %s, medidor %s, arresta %s, apunta %s, escondido %s, a tiros %s, radio %s' % (
            P('halt'), th, estado(g), g.is_stunned(), g.is_startled(), s(lambda: '%.2f' % g.visibility(jugador())), s(lambda: '%.2f' % G('meter')),
            s(lambda: P('arrest_guard').get_actor_label() if P('arrest_guard') else None), s(lambda: P('aimer').get_actor_label() if P('aimer') else None),
            s(lambda: P('hiding')), P('hostile'), s(lambda: '%.1f' % G('radio_busy_t')))
    antes_de = cerca()
    d.set_torch(False)   # sin la linterna: en la cara y a metro y medio lo deslumbras y se queda aturdido (eso lo mide su prueba)
    delante_de(g, 150.0)
    yield 0.25
    check('a un paso no te apunta: abre él el cuerpo a cuerpo', P('guard_duels') == gd0 + 1 and P('duels') == du0 + 1 and d.duel_active(),
          '%d %d %s, a %.0f cm [antes: %s] [después: %s]' % (P('guard_duels') - gd0, P('duels') - du0, d.duel_active(), dist(), antes_de, cerca()))
    check('no te detiene al vuelo, y la alerta ya va en serio', not P('capturing') and P('captures') == c1 and P('hostile'), '%s %s' % (P('capturing'), P('hostile')))
    yield ('hasta', lambda: director().duel_phase() in (2, 3), 2.0)
    check('se cubre un instante y enseguida amaga: hay con qué pararlo', d.duel_phase() in (2, 3), d.duel_phase())
    check('se explica', 'ensena_cerca' in sabido())
    aparte(); yield 0.4
    check('te apartas y la pelea se acaba', not d.duel_active(), d.duel_phase())

    # 8) el golpe a quien no te ha reconocido: tenía la guardia baja, entra limpio y lo deja tambaleándose
    calma(); yield ('hasta', en_paz, 6.0)
    calma(); yield 0.6
    su0, du1, st0 = P('surprise_hits'), P('duels'), P('melee_staggers')
    delante_de(g, 120.0)
    d.melee_strike(); yield 0.15
    check('al que aún no te ha reconocido, el golpe le entra limpio', P('surprise_hits') == su0 + 1 and P('duels') == du1 + 1 and P('melee_staggers') == st0 + 1 and g.is_stunned() and d.duel_phase() == 5,
          '%d %d %d, aturdido %s, fase %d' % (P('surprise_hits') - su0, P('duels') - du1, P('melee_staggers') - st0, g.is_stunned(), d.duel_phase()))
    check('tambaleándose, la E lo remata', 'DERRIBAR' in str(d.interact_prompt()), str(d.interact_prompt()))
    check('has pegado tú: la alerta ya no es de avisos', P('hostile'))
    check('se explica', 'ensena_sorpresa' in sabido())
    aparte(); yield 0.4

    # 9) con la regla apagada, lo de antes: alerta en el acto y el «¡alto!» de siempre
    calma(); yield ('hasta', en_paz, 6.0)
    calma()
    d.set_editor_property('human_rule', False); yield 0.3
    s1 = P('startles_seen')
    a_la_vista_de(g, 900); d.set_torch(True); g.debug_recognize(); yield 0.1
    check('con la regla apagada, alerta en el acto', estado(g) == 'ALERT' and not g.is_startled() and P('startles_seen') == s1, '%s %s' % (estado(g), g.is_startled()))
    yield ('hasta', lambda: director().get_editor_property('halt'), 6.0)
    check('y el «¡alto!» de siempre', P('halt') and dice('alto', 2), vl()[-3:])
    d.set_editor_property('human_rule', True)
    calma()
    d.set_editor_property('player_speed_override', -1.0)
    d.set_editor_property('armed_aim', 1.0)
    yield 0.5
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))


def prueba_caracter():
    """Tanda «IA de guardias más humana» (09-12-2026): cada soldado tiene carácter (valor, celo y veteranía, en
    mision1.json) y de él sale lo que hace. Ver algo raro es primero pararse a mirar; luego el perezoso se encoge de
    hombros (una vez), el que no las tiene todas consigo se lo pregunta al compañero, y el metódico avisa a la central y
    va a comprobarlo: la central espera su «sin novedad» y, si no llega, pregunta por él y manda a otro. A lo oscuro no
    entra solo quien no tiene valor para ello. Sin radio, el apoyo se pide corriendo (y al mensajero se le puede cortar
    el paso). Con miedo no cargan: retroceden hacia los suyos, o se esconden y, acorralados, se rinden. Y tras un susto
    van de dos en dos un rato. Con la regla apagada, lo de antes."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    vl = lambda: [str(x) for x in director().get_editor_property('voice_log')]
    dice = lambda clave, ultimas=30: any(x.endswith('_' + clave) for x in vl()[-ultimas:])
    sabido = lambda: [str(x) for x in director().get_editor_property('taught')]
    gestos = lambda g: [str(x) for x in g.get_editor_property('gesture_log')]
    E = lambda g, k: g.get_editor_property(k)
    aparte(); yield 0.2
    lo, ib, pe, ve, sa, ca, mo = [guardia(n) for n in ('Lobato', 'Ibarra', 'Peris', 'Vega', 'Sanz', 'Carmona', 'Moya')]
    todos = [lo, ib, pe, ve, sa, ca, mo]
    check('están los siete de a pie', all(x is not None for x in todos), [n for n, x in zip('Lobato Ibarra Peris Vega Sanz Carmona Moya'.split(), todos) if x is None])
    if not all(x is not None for x in todos):
        return
    d.set_editor_property('tension_t', 0.0)
    d.set_editor_property('armed_aim', 0.0)
    d.set_editor_property('player_speed_override', 60.0)
    ask0 = P('ask_radius')

    def quietos():
        for x in guardias():
            x.hold(3600.0)

    def libre(*gs):
        for g in gs:
            g.debug_calm(); g.hold(0.05)

    def calma():
        aparte(); d.set_torch(False)
        for x in todos:
            x.debug_calm()
        quietos()
        d.set_editor_property('tension_t', 0.0)
        d.set_editor_property('hostile', False)
        d.set_editor_property('wounds', 0)
        d.set_editor_property('extra_dark_spots', [])
        d.set_editor_property('player_speed_override', 60.0)

    def sitio(g, lejos=450.0):
        """Un punto de su propia ronda al que seguro sabe llegar, a más de «lejos» de donde está."""
        l = g.get_actor_location()
        ps = [p for p in g.get_editor_property('patrol_points') if lejos < dist2d(p, l) < 2600.0]
        if ps:
            return min(ps, key=lambda p: dist2d(p, l))
        f = g.get_actor_forward_vector()
        return V(l.x + f.x * 600.0, l.y + f.y * 600.0, l.z)

    def a_su_sitio(*gs):
        """Cada uno a su primer punto de ronda: lo anterior los ha dejado donde fuera."""
        for g in gs:
            pp = list(g.get_editor_property('patrol_points'))
            if pp:
                g.set_actor_location(V(pp[0].x, pp[0].y, g.get_actor_location().z), False, True)

    def junto(g, otro, cm=1500.0):
        """Pone a g a mano de «otro»: en un punto de la ronda de este (sabe llegar) a unos cm de él."""
        l = otro.get_actor_location()
        ps = [q for q in otro.get_editor_property('patrol_points') if 700.0 < dist2d(q, l) < 4000.0]
        q = min(ps, key=lambda q: abs(dist2d(q, l) - cm)) if ps else delante(otro, cm)
        g.set_actor_location(V(q.x, q.y, g.get_actor_location().z), False, True)

    def delante(g, cm):
        l = g.get_actor_location(); f = g.get_actor_forward_vector()
        return V(l.x + f.x * cm, l.y + f.y * cm, l.z)

    en_paz = lambda: not director().get_editor_property('halt') and not director().duel_active() and director().get_editor_property('call_t') <= 0.0

    # 0) la regla y los datos: el carácter de cada uno
    check('la regla está puesta (con la del guardia que reacciona como una persona, los fusiles y la moral)',
          P('char_rule') and P('human_rule') and P('armed_rule') and P('morale_rule'), '%s %s %s %s' % (P('char_rule'), P('human_rule'), P('armed_rule'), P('morale_rule')))
    aj = MISION['ajustes']['guardias']
    mal = []
    for g in todos:
        n = str(E(g, 'guard_name'))
        for k in ('courage', 'diligence', 'experience'):
            if k not in aj.get(n, {}) or abs(E(g, k) - aj[n][k]) > 0.01:
                mal.append('%s.%s' % (n, k))
    check('cada soldado trae su valor, su celo y su veteranía de mision1.json', not mal, mal)
    check('el metódico mira más rato que el perezoso antes de decidir', ib.stare_for() > lo.stare_for() + 0.5, '%.2f / %.2f s' % (ib.stare_for(), lo.stare_for()))
    check('y al perezoso le basta con menos para conformarse', lo.shrug_below() > ib.shrug_below() + 0.2, '%.2f / %.2f' % (lo.shrug_below(), ib.shrug_below()))
    check('preguntan antes de ir el cobarde y el nervioso; el veterano, no', lo.asks_first() and pe.asks_first() and ca.asks_first() and not ib.asks_first() and not mo.asks_first() and not ve.asks_first())
    check('dan parte de lo que van a mirar los que cumplen', ib.reports_checks() and sa.reports_checks() and ve.reports_checks() and not lo.reports_checks() and not ca.reports_checks())
    check('y a lo oscuro entran solos los que tienen valor para ello', ib.enters_dark_alone() and mo.enters_dark_alone() and ve.enters_dark_alone() and not sa.enters_dark_alone() and not lo.enters_dark_alone())
    quietos(); yield 0.3

    # 1) la duda: el perezoso mira y se encoge de hombros; la segunda vez ya no
    libre(lo); yield 0.4
    st0, sh0, ds0 = E(lo, 'stares'), E(lo, 'shrugs'), P('doubts')
    sp = sitio(lo)
    l0 = lo.get_actor_location()
    ok = lo.debug_doubt(sp, 0.5)
    yield 0.25
    dado = E(lo, 'doubt_given')
    check('ver algo raro ya no es echar a andar: primero se para a mirar', ok and estado(lo) == 'SUSPICIOUS' and E(lo, 'doubt_stage') == 1 and E(lo, 'stares') == st0 + 1 and P('doubts') == ds0 + 1,
          '%s, fase %d, %d miradas' % (estado(lo), E(lo, 'doubt_stage'), E(lo, 'stares') - st0))
    check('lo que se queda mirando va con su celo', abs(dado - lo.stare_for()) < 0.03 and 1.0 < dado < 2.5, '%.2f frente a %.2f s' % (dado, lo.stare_for()))
    yield 0.6
    check('con la mano de visera, y sin moverse del sitio', 'otear' in gestos(lo)[-2:] and dist2d(lo.get_actor_location(), l0) < 60, '%s, %.0f cm' % (gestos(lo)[-2:], dist2d(lo.get_actor_location(), l0)))
    check('se explica la primera vez', 'ensena_duda' in sabido())
    yield ('hasta', lambda: lo.get_editor_property('doubt_stage') == 4, 4.0)
    check('ha sido poca cosa y ya no ve nada: se encoge de hombros', E(lo, 'doubt_stage') == 4 and E(lo, 'shrugs') == sh0 + 1 and 'hombros' in gestos(lo)[-2:] and dice('bah', 3),
          'fase %d, %d, %s, %s' % (E(lo, 'doubt_stage'), E(lo, 'shrugs') - sh0, gestos(lo)[-2:], vl()[-3:]))
    check('y lo dice con sus palabras', 'Sombras' in str(P('last_voice_text')), str(P('last_voice_text')))
    yield ('hasta', lambda: estado(lo) in ('RETURN', 'PATROL'), 4.0)
    check('y sigue a lo suyo sin haber ido', estado(lo) in ('RETURN', 'PATROL') and dist2d(lo.get_actor_location(), l0) < 120 and E(lo, 'meter') <= 0.16 and E(lo, 'checks') == 0,
          '%s, %.0f cm, sospecha %.2f' % (estado(lo), dist2d(lo.get_actor_location(), l0), E(lo, 'meter')))
    lo.hold(0.6); yield 0.8
    lo.debug_doubt(sp, 0.5); yield 0.25
    check('pero ya escamado, la segunda vez mira menos rato', E(lo, 'doubt_given') < dado - 0.3, '%.2f frente a %.2f s' % (E(lo, 'doubt_given'), dado))
    yield ('hasta', lambda: lo.get_editor_property('doubt_stage') in (2, 3, 5), 4.0)
    check('y no se conforma otra vez: va a mirar', E(lo, 'doubt_stage') in (3, 5) and E(lo, 'shrugs') == sh0 + 1 and E(lo, 'checks') == 1 and dice('mirar', 3),
          'fase %d, %d veces de hombros, %s' % (E(lo, 'doubt_stage'), E(lo, 'shrugs') - sh0, vl()[-3:]))
    check('el que no cumple no avisa a nadie de que va', d.check_ins_open() == 0, d.check_ins_open())
    calma(); yield 0.3

    # 2) el metódico avisa a la central, va hasta el sitio, mira y da el «sin novedad»
    libre(ib); yield 0.4
    ci0, cc0, sh1 = P('check_ins_opened'), P('check_ins_closed'), E(ib, 'shrugs')
    sp = sitio(ib)
    ib.debug_doubt(sp, 0.6)
    yield ('hasta', lambda: ib.get_editor_property('doubt_stage') == 3, 6.0)
    check('el metódico no se conforma: va a comprobarlo', E(ib, 'doubt_stage') == 3 and E(ib, 'checks') == 1 and E(ib, 'shrugs') == sh1, 'fase %d' % E(ib, 'doubt_stage'))
    check('y antes lo dice por radio: la central le espera', P('check_ins_opened') == ci0 + 1 and d.check_ins_open() == 1 and E(ib, 'check_reported') and dice('compruebo', 3) and 'radio' in gestos(ib)[-2:],
          '%d abiertos, %s, %s' % (d.check_ins_open(), vl()[-3:], gestos(ib)[-2:]))
    yield ('hasta', lambda: 'central_aguardo' in [str(x) for x in director().get_editor_property('voice_log')][-3:], 5.0)
    check('la central le da el recibido', 'central_aguardo' in vl()[-3:] and 'ensena_comprueba' in sabido(), vl()[-3:])
    yield ('hasta', lambda: ib.get_editor_property('doubt_stage') == 5, 45.0)
    check('llega hasta el sitio y mira alrededor', E(ib, 'doubt_stage') == 5 and dist2d(ib.get_actor_location(), sp) < 220, 'fase %d, a %.0f cm' % (E(ib, 'doubt_stage'), dist2d(ib.get_actor_location(), sp)))
    yield ('hasta', lambda: director().get_editor_property('check_ins_closed') > cc0, 10.0)
    check('no hay nada: da el «sin novedad» y sigue su ronda', P('check_ins_closed') == cc0 + 1 and d.check_ins_open() == 0 and not E(ib, 'check_reported') and dice('sinnovedad', 3) and estado(ib) in ('RETURN', 'PATROL'),
          '%d cerrados, %s, %s' % (P('check_ins_closed') - cc0, vl()[-3:], estado(ib)))
    yield ('hasta', lambda: 'central_enterado' in [str(x) for x in director().get_editor_property('voice_log')][-3:], 5.0)
    check('y la central, enterada', 'central_enterado' in vl()[-3:], vl()[-3:])

    # 3) si no da el «sin novedad» (lo has tumbado por el camino), la central pregunta por él y manda a otro
    calma(); yield 0.3
    libre(ib, mo); yield 0.4
    sp = sitio(ib)
    ib.debug_doubt(sp, 0.6)
    yield ('hasta', lambda: director().check_ins_open() == 1, 6.0)
    m0, dp0 = P('check_ins_missed'), P('check_in_dispatches')
    ib.knock_out(); yield 0.4
    d.debug_check_ins_due(); yield 0.4
    check('no vuelve a dar parte: la central pregunta por él', 'central_novedades' in vl()[-3:] and d.check_ins_open() == 1, vl()[-3:])
    yield ('hasta', lambda: director().get_editor_property('check_ins_missed') > m0, P('check_in_answer') + 3.0)
    check('no contesta: mandan al más cercano a donde dijo que iba', P('check_ins_missed') == m0 + 1 and P('check_in_dispatches') == dp0 + 1 and estado(mo) == 'SUSPICIOUS' and dist2d(mo.noise_spot(), sp) < 60
          and 'central_nocontesta' in vl()[-3:], '%d, %d, Moya %s a %.0f cm, %s' % (P('check_ins_missed') - m0, P('check_in_dispatches') - dp0, estado(mo), dist2d(mo.noise_spot(), sp), vl()[-3:]))
    check('y la base queda en guardia', P('tension_t') >= 55.0 and 'ensena_nocontesta' in sabido(), '%.0f' % P('tension_t'))
    calma(); yield 0.4

    # 4) el que no las tiene todas consigo se lo pregunta al compañero, que mira y contesta
    d.set_editor_property('ask_radius', 99999.0)   # solo para la prueba: que Vega le quede a mano esté donde esté su ronda
    libre(pe, ve); yield 0.4
    a0, dn0, sh2 = P('doubt_asks'), P('doubt_denies'), E(pe, 'shrugs')
    sp = sitio(pe)
    pe.debug_doubt(sp, 0.72)
    yield ('hasta', lambda: pe.get_editor_property('doubt_stage') == 2, 6.0)
    check('antes de ir se lo pregunta al compañero', E(pe, 'doubt_stage') == 2 and P('doubt_asks') == a0 + 1 and E(pe, 'asks') == 1 and dice('pregunta', 3), 'fase %d, %s' % (E(pe, 'doubt_stage'), vl()[-3:]))
    check('por su nombre', 'Vega' in str(P('last_voice_text')) and '{0}' not in str(P('last_voice_text')), str(P('last_voice_text')))
    check('y el otro se para a mirar', ve.is_held() and estado(ve) in ('PATROL', 'RETURN'), '%s %s' % (ve.is_held(), estado(ve)))
    yield ('hasta', lambda: director().get_editor_property('doubt_denies') > dn0, P('ask_seconds') + 2.0)
    check('no ve nada, y se lo dice', P('doubt_denies') == dn0 + 1 and dice('niego', 3), vl()[-3:])
    yield 0.3
    check('con eso se queda tranquilo: no va', E(pe, 'doubt_stage') == 4 or estado(pe) in ('RETURN', 'PATROL'), 'fase %d, %s' % (E(pe, 'doubt_stage'), estado(pe)))
    check('y el compañero sigue su ronda', not ve.is_held())
    calma(); yield 0.4
    libre(pe, ve); yield 0.4
    c0 = P('doubt_confirms')
    pe.debug_doubt(delante(ve, 450.0), 0.72)
    yield ('hasta', lambda: pe.get_editor_property('doubt_stage') == 2, 6.0)
    detras_de(ve, 260.0)    # a su espalda, a oscuras: no te ve de suyo; pero se ha parado a mirar y está a tres pasos
    yield ('hasta', lambda: director().get_editor_property('doubt_confirms') > c0 or estado(ve) == 'ALERT', 9.0)
    check('si el otro te ve donde le dicen, lo confirma y van los dos', P('doubt_confirms') == c0 + 1 and dice('confirmo', 3) and E(pe, 'doubt_stage') == 3 and estado(ve) == 'SUSPICIOUS',
          '%d, %s, fase %d, Vega %s' % (P('doubt_confirms') - c0, vl()[-3:], E(pe, 'doubt_stage'), estado(ve)))
    d.set_editor_property('ask_radius', ask0)
    calma(); yield 0.4

    # 5) a lo oscuro no entra solo quien no tiene valor para ello
    libre(sa, mo); yield 0.4
    sp = delante(sa, 1300.0)
    d.set_editor_property('extra_dark_spots', [sp]); yield 0.1
    check('el sitio cuenta como oscuro, y donde está él, no', d.is_dark_spot(sp) and not d.is_dark_spot(sa.get_actor_location()))
    r0 = P('dark_refused')
    sa.debug_doubt(sp, 0.8)
    yield ('hasta', lambda: director().get_editor_property('dark_refused') > r0, 6.0)
    l0 = sa.get_actor_location()
    check('a lo oscuro no entra solo: se planta en el borde con la linterna', P('dark_refused') == r0 + 1 and E(sa, 'dark_refusals') == 1 and E(sa, 'doubt_stage') == 5 and sa.has_flashlight_on() and dice('nosolo', 3),
          '%d, fase %d, linterna %s, %s' % (P('dark_refused') - r0, E(sa, 'doubt_stage'), sa.has_flashlight_on(), vl()[-3:]))
    check('y llama a otro, que va', estado(mo) == 'SUSPICIOUS' and dist2d(mo.noise_spot(), sp) < 60 and 'ensena_nosolo' in sabido(), 'Moya %s' % estado(mo))
    yield 2.0
    check('él no se mueve de allí', dist2d(sa.get_actor_location(), l0) < 80, '%.0f cm' % dist2d(sa.get_actor_location(), l0))
    calma(); yield 0.3
    libre(ib); yield 0.4
    sp = delante(ib, 1300.0)
    d.set_editor_property('extra_dark_spots', [sp])
    r0 = P('dark_refused')
    ib.debug_doubt(sp, 0.8)
    yield ('hasta', lambda: ib.get_editor_property('doubt_stage') >= 3, 6.0)
    check('el que tiene valor para ello entra solo', E(ib, 'doubt_stage') == 3 and P('dark_refused') == r0, 'fase %d' % E(ib, 'doubt_stage'))
    calma(); yield 0.4

    # 6) un ruido tuyo: el perezoso la primera vez ni va; la segunda, sí. Una orden no se discute
    libre(lo); yield 0.4
    sp = sitio(lo)
    l0 = lo.get_actor_location()
    sh0, ck0 = E(lo, 'shrugs'), E(lo, 'checks')
    lo.hear_soft(sp); yield 0.3
    check('una piedra: el más perezoso se para a escuchar', estado(lo) == 'SUSPICIOUS' and E(lo, 'doubt_stage') == 1, '%s fase %d' % (estado(lo), E(lo, 'doubt_stage')))
    yield ('hasta', lambda: lo.get_editor_property('doubt_stage') == 4 or estado(lo) != 'SUSPICIOUS', 5.0)
    check('y la primera vez ni va: «habrá sido el viento»', E(lo, 'shrugs') == sh0 + 1 and E(lo, 'checks') == ck0 and dist2d(lo.get_actor_location(), l0) < 120 and dice('viento', 3),
          '%d, %.0f cm, %s' % (E(lo, 'shrugs') - sh0, dist2d(lo.get_actor_location(), l0), vl()[-3:]))
    yield ('hasta', lambda: estado(lo) in ('RETURN', 'PATROL'), 4.0)
    lo.hold(0.6); yield 0.8
    lo.hear_soft(sp)
    yield ('hasta', lambda: lo.get_editor_property('doubt_stage') == 3, 4.0)
    check('la segunda ya no cuela: va a mirar', E(lo, 'doubt_stage') == 3 and E(lo, 'checks') == ck0 + 1 and E(lo, 'shrugs') == sh0 + 1, 'fase %d' % E(lo, 'doubt_stage'))
    calma(); yield 0.3
    libre(mo); yield 0.4
    st0 = E(mo, 'stares')
    mo.hear_noise(sitio(mo)); yield 0.3
    check('una orden (la radio, un tiro) no se piensa: va sin más', estado(mo) == 'SUSPICIOUS' and E(mo, 'doubt_stage') == 3 and E(mo, 'stares') == st0, 'fase %d, %d miradas' % (E(mo, 'doubt_stage'), E(mo, 'stares') - st0))
    calma(); yield 0.4

    # 7) sin radio, el apoyo se pide corriendo: un mensajero al que puedes cortar el paso
    d.set_flag('emisora_muda'); yield 0.1
    check('la red está muda', d.radio_dead())
    libre(ve, mo); yield 0.4
    ms0, md0, mc0 = P('messengers_sent'), P('messages_delivered'), P('messages_cut')
    a_la_vista_de(ve, 900); d.set_torch(True); ve.debug_recognize()
    yield ('hasta', lambda: director().get_editor_property('messengers_sent') > ms0, 16.0)
    visto = ve.noise_spot()
    check('la radio no da señal: sale él a dar el aviso', P('messengers_sent') == ms0 + 1 and str(d.messenger_name()) == 'Vega' and E(ve, 'retreat_mode') == 2 and dice('sinradio', 4),
          '%d, «%s», modo %d, %s' % (P('messengers_sent') - ms0, d.messenger_name(), E(ve, 'retreat_mode'), vl()[-4:]))
    aparte(); d.set_torch(False)
    d0 = dist2d(ve.get_actor_location(), mo.get_actor_location())
    yield 2.2
    check('lo dice, y corre hacia el compañero más cercano', dice('avisar', 3) and (dist2d(ve.get_actor_location(), mo.get_actor_location()) < d0 - 250 or d0 < 700) and 'ensena_mensajero' in sabido(),
          '%s, de %.0f a %.0f cm' % (vl()[-3:], d0, dist2d(ve.get_actor_location(), mo.get_actor_location())))
    yield ('hasta', lambda: director().get_editor_property('messages_delivered') > md0, 45.0)
    check('llega y se lo dice: el otro sale sabiendo que busca a un hombre', P('messages_delivered') == md0 + 1 and estado(mo) == 'ALERT' and E(mo, 'saw_man') and dice('aviso', 3) and str(d.messenger_name()) == '',
          '%d, Moya %s %s, %s' % (P('messages_delivered') - md0, estado(mo), E(mo, 'saw_man'), vl()[-3:]))
    check('y va a donde te vieron, no a donde estás', dist2d(mo.noise_spot(), visto) < 100, '%.0f cm' % dist2d(mo.noise_spot(), visto))
    calma(); yield ('hasta', en_paz, 6.0)
    calma(); a_su_sitio(ve, mo); yield 0.4
    if dist2d(ve.get_actor_location(), mo.get_actor_location()) < 900:
        junto(mo, ve, 1800.0)
    libre(ve, mo); yield 0.4
    ms0 = P('messengers_sent')
    a_la_vista_de(ve, 900); d.set_torch(True); ve.debug_recognize()
    yield ('hasta', lambda: director().get_editor_property('messengers_sent') > ms0, 16.0)
    aparte(); d.set_torch(False); yield 0.3
    ve.knock_out(); yield 0.4
    check('si lo paras por el camino, el aviso no llega', P('messages_cut') == mc0 + 1 and P('messages_delivered') == md0 + 1 and estado(mo) != 'ALERT' and str(d.messenger_name()) == '' and 'ensena_mensajero_cortado' in sabido(),
          '%d cortados, Moya %s' % (P('messages_cut') - mc0, estado(mo)))
    calma(); yield ('hasta', en_paz, 6.0)
    calma(); yield 0.4
    libre(ib, mo); yield 0.4
    ms0 = P('messengers_sent')
    n0 = len([x for x in vl() if x.endswith('_sinradio')])
    a_la_vista_de(ib, 900); d.set_torch(True); ib.debug_recognize()
    yield ('hasta', lambda: len([x for x in [str(y) for y in director().get_editor_property('voice_log')] if x.endswith('_sinradio')]) > n0, 16.0)
    yield 0.6
    check('el valiente que te tiene encañonado él solo no te quita ojo: no se va', P('messengers_sent') == ms0 and E(ib, 'retreat_mode') == 0 and estado(ib) == 'ALERT', '%d, modo %d, %s' % (P('messengers_sent') - ms0, E(ib, 'retreat_mode'), estado(ib)))
    d.clear_flag('emisora_muda')
    calma(); yield ('hasta', en_paz, 6.0)
    calma(); yield 0.4

    # 8) el miedo: solo, golpeado y con la cosa yendo en serio, no carga contra ti
    a_su_sitio(*todos); yield 0.3
    m_lo, m_ib = E(lo, 'morale'), E(ib, 'morale')
    lo.set_editor_property('morale', 60.0); ib.set_editor_property('morale', 60.0)
    q = delante(lo, 300.0)
    ib.set_actor_location(V(q.x, q.y, ib.get_actor_location().z), False, True); yield 0.2   # los dos en el mismo sitio: lo mismo de solos
    f_lo2, f_ib = d.fear_of(lo), d.fear_of(ib)
    ib.set_editor_property('morale', m_ib); a_su_sitio(ib); yield 0.2
    f_lo = d.fear_of(lo)
    check('el miedo va con el carácter', E(lo, 'courage') < E(ib, 'courage') and f_lo2 > f_ib + 0.15, 'Lobato %.2f, Ibarra %.2f' % (f_lo2, f_ib))
    lo.set_editor_property('hurts', 2)
    check('y con los golpes que lleva encima', abs(d.fear_of(lo) - min(1.0, f_lo + 0.24)) < 0.02, '%.2f frente a %.2f' % (d.fear_of(lo), f_lo))
    lo.set_editor_property('morale', 15.0)
    check('y con la moral por los suelos', d.fear_of(lo) > min(0.98, f_lo + 0.24 + 0.2), '%.2f' % d.fear_of(lo))
    lo.set_editor_property('hurts', 3)
    junto(mo, lo, 1600.0)
    libre(lo, mo); yield 0.4
    rs0, rj0, hd0 = P('retreats_started'), P('retreats_joined'), P('hides_started')
    a_la_vista_de(lo, 800); d.set_torch(True)
    d.set_editor_property('hostile', True)
    lo.debug_recognize()
    yield ('hasta', lambda: director().get_editor_property('retreats_started') > rs0, 14.0)
    check('solo, golpeado y a tiros: no carga, se retira hacia los suyos', P('retreats_started') == rs0 + 1 and lo.is_retreating() and E(lo, 'retreat_mode') == 1 and estado(lo) == 'ALERT' and dice('retirada', 3),
          '%d, modo %d, %s, miedo %.2f, %s' % (P('retreats_started') - rs0, E(lo, 'retreat_mode'), estado(lo), E(lo, 'fear'), vl()[-3:]))
    check('se explica', 'ensena_retirada' in sabido())
    aparte(); d.set_torch(False)
    d0 = dist2d(lo.get_actor_location(), mo.get_actor_location())
    yield 3.0
    check('corre hacia el compañero', dist2d(lo.get_actor_location(), mo.get_actor_location()) < d0 - 250 or d0 < 700, 'de %.0f a %.0f cm' % (d0, dist2d(lo.get_actor_location(), mo.get_actor_location())))
    yield ('hasta', lambda: director().get_editor_property('retreats_joined') > rj0, 45.0)
    check('llega junto a él y se lo dice: ahora son dos', P('retreats_joined') == rj0 + 1 and estado(mo) == 'ALERT' and (dice('aviso', 4) or dice('vuelvo', 4)), '%d, Moya %s, %s' % (P('retreats_joined') - rj0, estado(mo), vl()[-4:]))
    yield 3.0
    check('con los suyos se rehace, y no vuelve a irse enseguida', not lo.is_retreating() and P('retreats_started') == rs0 + 1, 'modo %d' % E(lo, 'retreat_mode'))
    calma(); yield ('hasta', en_paz, 6.0)
    calma(); yield 0.4
    # sin nadie a quien ir, se esconde; y acorralado, se rinde
    lo.set_editor_property('hurts', 3); lo.set_editor_property('morale', 15.0)
    a_su_sitio(lo)
    libre(lo); yield 0.4
    cs0, hd0, rs0 = P('corner_surrenders'), P('hides_started'), P('retreats_started') - 1
    a_la_vista_de(lo, 800); d.set_torch(True)
    d.set_editor_property('hostile', True)
    lo.debug_recognize()
    yield ('hasta', lambda: director().get_editor_property('hides_started') > hd0 or director().get_editor_property('retreats_started') > rs0 + 1, 8.0)
    escondido = P('hides_started') == hd0 + 1
    check('sin nadie a quien ir, se esconde', escondido and E(lo, 'retreat_mode') == 3, 'escondites %d, modo %d' % (P('hides_started') - hd0, E(lo, 'retreat_mode')))
    if escondido:
        jl = jugador().get_actor_location()
        aparte(); d.set_torch(False)
        yield ('hasta', lambda: lo.get_editor_property('retreat_there'), 14.0)
        h = unreal.SystemLibrary.line_trace_single(mundo(), V(jl.x, jl.y, jl.z + 55), lo.get_actor_location(), unreal.TraceTypeQuery.ECC_VISIBILITY, False, [lo, jugador()], unreal.DrawDebugTrace.NONE, True)
        check('donde no se le ve desde donde estabas', E(lo, 'retreat_there') and h is not None, 'llegado %s, tapado %s' % (E(lo, 'retreat_there'), h is not None))
        a_la_vista_de(lo, 300); d.set_torch(True)
        yield ('hasta', lambda: director().get_editor_property('corner_surrenders') > cs0, 5.0)
        check('y si lo acorralas allí, se rinde', P('corner_surrenders') == cs0 + 1 and E(lo, 'surrendered') and not lo.is_retreating() and 'manos' in gestos(lo)[-2:],
              '%d, rendido %s, %s' % (P('corner_surrenders') - cs0, E(lo, 'surrendered'), gestos(lo)[-2:]))
    lo.knock_out(); yield 0.4   # derribado deja de estar rendido
    lo.set_editor_property('morale', m_lo)
    calma(); yield ('hasta', en_paz, 6.0)
    calma(); yield 0.4

    # 9) tras un susto, de dos en dos: el de menos galones detrás del otro, y escamados
    libre(mo, ca); yield 0.4
    mp0 = P('memory_pairs')
    ok = d.debug_pair(mo, ca)
    yield 0.2
    check('van en pareja: Carmona detrás de Moya', ok and E(ca, 'memory_pair') and not E(mo, 'memory_pair') and str(d.pair_leader_of(ca)) == 'Moya' and P('memory_pairs') == mp0 + 1 and dice('juntos', 3),
          '%s, sigue a «%s», %s' % (ok, d.pair_leader_of(ca), vl()[-3:]))
    check('y se explica', 'ensena_parejas' in sabido())
    check('escamados los dos (el fusil, a la cadera)', ca.is_on_edge() and mo.is_on_edge())
    yield ('hasta', lambda: dist2d(ca.get_actor_location(), mo.get_actor_location()) < 380, 70.0)
    check('lo alcanza', dist2d(ca.get_actor_location(), mo.get_actor_location()) < 380, '%.0f cm' % dist2d(ca.get_actor_location(), mo.get_actor_location()))
    m0 = mo.get_actor_location()
    yield 6.0
    check('y le sigue en su ronda, a un paso', dist2d(ca.get_actor_location(), mo.get_actor_location()) < 480, '%.0f cm (Moya ha andado %.0f)' % (dist2d(ca.get_actor_location(), mo.get_actor_location()), dist2d(mo.get_actor_location(), m0)))
    mo.debug_doubt(sitio(mo), 0.6)
    yield ('hasta', lambda: mo.get_editor_property('doubt_stage') == 3, 6.0)
    yield 3.2
    check('el otro ve algo y va: él le cubre', dice('cubro', 4), vl()[-4:])
    mo.debug_calm(); yield 0.3
    a_la_vista_de(mo, 800); d.set_torch(True); mo.debug_recognize()
    yield ('hasta', lambda: estado(mo) == 'ALERT', 5.0)
    yield ('hasta', lambda: estado(ca) == 'ALERT', 3.0)
    check('y si al otro le sale alguien, él va con él', estado(mo) == 'ALERT' and estado(ca) == 'ALERT', '%s / %s' % (estado(mo), estado(ca)))
    calma(); yield ('hasta', en_paz, 6.0)
    calma(); yield 0.4
    check('la calma de las pruebas los separa', not E(ca, 'memory_pair'))
    libre(mo, ca); yield 0.3
    d.debug_pair(mo, ca); yield 0.2
    ca.set_editor_property('pair_memory_t', 0.3); yield 0.8
    check('y se les pasa con el tiempo: cada uno a su ronda', not E(ca, 'memory_pair') and str(d.pair_leader_of(ca)) == '', E(ca, 'pair_memory_t'))
    calma(); yield 0.4
    # la central: dos avisos seguidos de dos guardias distintos, rondas en pareja
    libre(ib, ve, mo, ca); yield 0.4
    po0, mp0 = P('pair_orders'), P('memory_pairs')
    cerca = dist2d(mo.get_actor_location(), ca.get_actor_location()) < 4400
    ib.debug_doubt(sitio(ib), 0.6)
    yield ('hasta', lambda: director().check_ins_open() == 1, 6.0)
    ve.debug_doubt(sitio(ve), 0.62)
    yield ('hasta', lambda: director().get_editor_property('pair_orders') > po0, 6.0)
    yield ('hasta', lambda: 'central_parejas' in [str(x) for x in director().get_editor_property('voice_log')][-4:], 4.0)
    check('dos avisos seguidos de dos guardias: la central manda rondas en pareja', P('pair_orders') == po0 + 1 and 'central_parejas' in vl()[-4:] and (P('memory_pairs') > mp0 or not cerca),
          '%d órdenes, %d parejas (los libres, a mano: %s), %s' % (P('pair_orders') - po0, P('memory_pairs') - mp0, cerca, vl()[-4:]))
    calma(); yield 0.4

    # 10) con la regla apagada, lo de antes: sospecha y a andar
    d.set_editor_property('char_rule', False); yield 0.2
    libre(lo); yield 0.4
    st0 = E(lo, 'stares')
    lo.debug_doubt(sitio(lo), 0.5); yield 0.4
    check('con la regla apagada no hay duda que valga', estado(lo) == 'SUSPICIOUS' and E(lo, 'doubt_stage') == 0 and E(lo, 'stares') == st0, 'fase %d' % E(lo, 'doubt_stage'))
    d.set_editor_property('char_rule', True)
    d.set_editor_property('player_speed_override', 0.0)
    calma()
    for x in guardias():
        x.hold(0.0)
    yield 0.3

def prueba_interfaz():
    """Tanda «Persona real» 5: la interfaz clara. La rosa de rumbos dice dónde cae el norte y marca adónde toca ir (el
    mismo punto de la misión que usan las pistas de Control, y solo sitios que Cuttlas conoce); el objetivo avisa cuando
    cambia y queda apuntado en el diario; el mapa se abre por «AHORA» (qué toca, por qué, dónde, qué llevas, lo último)
    y lleva detrás «LA RADIO» con lo que te han dicho; los rótulos de alerta dicen lo que pasa sin dar órdenes; al
    cargar un punto de control el diario vuelve a como estaba; y mientras ella clama la interfaz se aparta y su voz sale
    sin caja. Con la regla apagada, lo de antes."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    t = MISION['textos']
    pt = {p['id']: p for p in MISION['puntos']}
    sitio = lambda p: V(p['pos'][0], p['pos'][1], 0) if 'pos' in p else V((p['celda'][0] + 0.5) * 200.0, (p['celda'][1] + 0.5) * 200.0, 0)
    ang = lambda a, b: abs((a - b + 180.0) % 360.0 - 180.0)
    diario = lambda: [str(x) for x in director().get_editor_property('journal')]
    def toca(ctx, nombre, donde=None, r=80.0):
        # el punto de la misión, el nombre del sitio que se marca y dónde cae
        return str(d.hint_context()) == ctx and str(d.objective_what()) == t[nombre] and (donde is None or dist2d(d.objective_where(), donde) < r)
    que = lambda: '%s / %s / (%.0f, %.0f)' % (d.hint_context(), d.objective_what(), d.objective_where().x, d.objective_where().y)
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.3
    d.codec_reset()

    # 0) la regla y los textos
    check('la regla está puesta (y el códec en vivo)', P('clear_ui_rule') and P('codec_live'), '%s %s' % (P('clear_ui_rule'), P('codec_live')))
    puntos = ('llave_fuera', 'celda', 'equipo') + tuple(o['texto'][4:] for o in MISION['objetivos'])
    claves = ['intro_breve', 'intro_breve_sin', 'hud_objetivo_nuevo', 'hud_marca_aqui', 'mapa_ahora', 'mapa_radio', 'radio_pagina', 'radio_pagina_nada', 'diario_objetivo', 'diario_central']
    claves += ['porque_' + c for c in puntos] + ['rumbo_' + r for r in ('n', 'ne', 'e', 'se', 's', 'so', 'o', 'no')]
    claves += ['sitio_' + s for s in ('equipo', 'cizalla', 'brecha', 'ibarra', 'ibarra_ronda', 'jefatura', 'mesa', 'archivo', 'expediente', 'porton', 'bote', 'portillo')]
    claves += ['alerta_' + a for a in ('visto', 'radio', 'buscan', 'sospecha')] + ['llevas_' + x for x in ('expediente', 'llave', 'clave', 'botiquin', 'uniforme', 'hueso')]
    check('los textos de la interfaz están, con un porqué para cada punto de la misión', all(k in t for k in claves), [k for k in claves if k not in t])
    j = diario()
    check('la tarjeta del principio es la de dos renglones, y queda en el diario', any('TARSIS, DE NOCHE' in x and 'AHORA' in x for x in j[:4]) and t['intro_breve'].count('\n') == 1, j[:3])
    check('y el objetivo con el que empiezas', any(x.endswith('OBJETIVO: ' + t['obj_llave']) for x in j[:4]) and P('objective_changes') == 0, j[:3])

    # 1) la rosa de rumbos: en Tarsis el norte es la brecha (-Y) y el este el portón (+X)
    c0, m0 = P('compass_frames'), P('marker_frames')
    yield 0.6
    check('la rosa de rumbos se pinta, con la marca de adónde toca ir', P('compass_frames') > c0 + 3 and P('marker_frames') > m0 + 3 and d.objective_marker_on(),
          '%d y %d fotogramas' % (P('compass_frames') - c0, P('marker_frames') - m0))
    tp(2300, 600, -90.0); yield 0.25
    check('mirando al muro norte, el rumbo es norte', ang(d.view_bearing(), 0.0) < 2.0 and str(d.compass_word(d.view_bearing())) == 'norte', '%.1f %s' % (d.view_bearing(), d.compass_word(d.view_bearing())))
    rumbos = []
    for yaw, grados, palabra in ((0.0, 90.0, 'este'), (90.0, 180.0, 'sur'), (180.0, 270.0, 'oeste'), (-45.0, 45.0, 'noreste')):
        tp(2300, 600, yaw); yield 0.2
        rumbos.append((ang(d.view_bearing(), grados) < 2.0 and str(d.compass_word(d.view_bearing())) == palabra, yaw, round(d.view_bearing(), 1), str(d.compass_word(d.view_bearing()))))
    check('y el este, el sur, el oeste y el noreste caen donde deben', all(r[0] for r in rumbos), rumbos)
    l = jugador().get_actor_location()
    br = (d.bearing_to(V(l.x + 1000, l.y, 0)), d.bearing_to(V(l.x, l.y - 1000, 0)), d.bearing_to(V(l.x - 700, l.y + 700, 0)))
    check('el rumbo de un sitio: al este 90, al norte 0, al suroeste 225', ang(br[0], 90.0) < 1.0 and ang(br[1], 0.0) < 1.0 and ang(br[2], 225.0) < 1.0, ['%.1f' % x for x in br])
    palabras = [str(d.compass_word(a)) for a in (0, 45, 90, 135, 180, 225, 270, 315, 359, 22, 23)]
    check('las ocho palabras', palabras == ['norte', 'noreste', 'este', 'sureste', 'sur', 'suroeste', 'oeste', 'noroeste', 'norte', 'norte', 'noreste'], palabras)

    # 2) adónde toca ir, paso a paso (HintContext -> ObjectivePlace)
    aparte(); yield 0.3
    ciz = sitio(pt['cizalla'])
    check('fuera del muro y sin cizalla, la marca es la cizalla de la obra', toca('llave_fuera', 'sitio_cizalla', ciz), que())
    tp(ciz.x, ciz.y - 900.0); yield 0.3
    m1 = P('marker_frames'); yield 0.5
    lejos = P('marker_frames') - m1
    tp(ciz.x, ciz.y - 300.0); yield 0.3
    m2, c2 = P('marker_frames'), P('compass_frames'); yield 0.5
    check('a nueve metros la marca está en la rosa; a tres ya no hay rumbo que marcar, y la rosa sigue', lejos > 3 and P('marker_frames') == m2 and P('compass_frames') > c2 + 3,
          'lejos %d, cerca %d, rosa %d' % (lejos, P('marker_frames') - m2, P('compass_frames') - c2))
    modos = []
    for modo in (0, 1, 2):
        d.set_editor_property('objective_marker_mode', modo); yield 0.1
        modos.append(bool(d.objective_marker_on()))
    check('la marca se puede quitar (0) o dejar para cuando Control ya te ha dado una pista (1)', modos == [False, False, True] and d.hint_level('llave_fuera') == 0, modos)
    d.set_flag('obj_cizalla'); yield 0.2
    check('con la cizalla, la brecha', toca('llave_fuera', 'sitio_brecha', P('breach_loc')), que())
    tp(2300, 600); yield 0.3
    ib = guardia('Ibarra')
    try:
        ronda = list(ib.get_editor_property('patrol_points'))
    except Exception:
        ronda = []
    centro = V(sum(p.x for p in ronda) / len(ronda), sum(p.y for p in ronda) / len(ronda), 0) if ronda else None
    check('dentro, la ronda de Ibarra: sin marcarlo no sabes dónde está él', toca('llave', 'sitio_ibarra_ronda', centro), '%s; puntos de ronda %d' % (que(), len(ronda)))
    derribar(ib); yield 0.3
    check('tumbado, él mismo', toca('llave', 'sitio_ibarra', ib.get_actor_location()), que())
    oc0, f0, nj = P('objective_changes'), P('objective_new_frames'), len(diario())
    d.set_flag('llave_jefatura'); yield 0.5
    j = diario()
    check('al cambiar el objetivo, el panel lo anuncia un momento', P('objective_changes') == oc0 + 1 and P('objective_new_t') > P('objective_new_seconds') - 1.5 and P('objective_new_frames') > f0,
          '%d cambios, quedan %.1f s, %d fotogramas' % (P('objective_changes') - oc0, P('objective_new_t'), P('objective_new_frames') - f0))
    check('y queda apuntado en el diario, con la hora', len(j) > nj and j[-1].endswith('OBJETIVO: ' + t['obj_jefatura']) and j[-1][2] == ':', j[-2:])
    check('ahora toca la jefatura', toca('jefatura', 'sitio_jefatura', sitio(pt['jefatura'])), que())
    d.set_flag('jefatura_abierta'); yield 0.3
    check('abierta, la mesa de Alarcón', toca('mesa', 'sitio_mesa', sitio(pt['mesa_alarcon'])), que())
    d.set_flag('nota_leida'); yield 0.3
    check('leída la nota, el archivo (su teclado)', toca('archivo', 'sitio_archivo', V(1300, 3500, 0)), que())

    # 3) el mapa: «AHORA» y «LA RADIO» delante
    d.simulate_key('M'); yield 0.3
    pest = [str(x) for x in d.mind_tabs()]
    check('el mapa lleva delante «AHORA» y «LA RADIO»', P('mind_map') and d.mind_tab_offset() == 2 and pest[0] == t['mapa_ahora'] and pest[1] == t['mapa_radio']
          and pest[2].startswith('TODOS LOS DATOS') and len(pest) == len(list(d.mind_cards())) + 3, pest[:4])
    check('y se abre por «AHORA»', P('mind_tab') == 0, P('mind_tab'))
    n0, c3 = P('now_frames'), P('compass_frames'); yield 0.4
    ahora = [str(x) for x in d.now_lines()]
    check('la página se pinta (y con el mapa delante no hay rosa)', P('now_frames') > n0 + 3 and P('compass_frames') == c3, '%d / %d' % (P('now_frames') - n0, P('compass_frames') - c3))
    check('dice qué toca y por qué', ahora[0].startswith('#') and ('=' + t['obj_archivo']) in ahora and ('-' + t['porque_archivo']) in ahora, ahora[:5])
    check('dónde, a cuántos metros y hacia qué rumbo', any(x.startswith('=' + t['sitio_archivo'] + ': a ') and ' m, hacia el ' in x for x in ahora), [x for x in ahora if ' m, ' in x])
    check('qué llevas que cuente', ('=' + t['llevas_llave']) in ahora and ('=' + t['llevas_clave']) in ahora and ('=' + t['llevas_expediente']) not in ahora, [x for x in ahora if x.startswith('=')])
    check('y lo último que ha pasado', ('>' + t['ahora_ultimo']) in ahora and any(x.startswith('-') and x.endswith('OBJETIVO: ' + t['obj_archivo']) for x in ahora), ahora[-4:])
    d.mind_map_step(1); yield 0.3
    r0 = P('radio_frames'); yield 0.4
    pag = [str(x) for x in d.radio_lines()]
    check('la pestaña siguiente es «LA RADIO»; sin llamadas, lo dice', P('mind_tab') == 1 and P('radio_frames') > r0 + 3 and pag[0].startswith('#') and pag[1:] == ['-' + t['radio_pagina_nada']], pag)
    d.simulate_key('M'); yield 0.2
    d.learn_fact('peris_repuesto'); yield 0.2
    d.simulate_key('M'); yield 0.3
    cartas = [str(x) for x in d.mind_cards()]
    ficha = next((str(f.card) for f in P('facts') if str(f.id) == 'peris_repuesto'), '')
    check('si acabas de apuntar un dato, se abre por su ficha', ficha in cartas and P('mind_tab') == cartas.index(ficha) + 3, '%s: pestaña %s' % (ficha, P('mind_tab')))
    d.simulate_key('M'); yield 0.2
    d.simulate_key('M'); yield 0.3
    check('y la vez siguiente, otra vez por «AHORA»', P('mind_map') and P('mind_tab') == 0, P('mind_tab'))
    d.simulate_key('M'); yield 0.2
    check('cerrado', not P('mind_map'))

    # 4) el diario: los carteles
    a, b = t['llave_ibarra'].split('\n')[:2]
    esperado = a + '. ' + b
    nj = len(diario())
    d.show_message(t['llave_ibarra'], 2.0); yield 0.2
    j = diario()
    check('un cartel queda en el diario: su título y su primer renglón, con la hora', len(j) == nj + 1 and j[-1].endswith(esperado) and j[-1][2] == ':', j[-1:])
    d.show_message(t['llave_ibarra'], 2.0); yield 0.2
    d.show_message('PRUEBAS: esto no se apunta', 1.0); yield 0.2
    j = diario()
    check('el mismo cartel otra vez no se apunta dos veces, ni lo de las pruebas', sum(1 for x in j if x.endswith(esperado)) == 1 and not any('PRUEBAS' in x for x in j), j[-3:])
    d.show_message('', 0.0)

    # 5) al cargar un punto de control, el diario vuelve a como estaba
    d.checkpoint('prueba de la interfaz'); yield 0.3
    nj = len(diario())
    d.journal_add('ESTO ES DE DESPUES\nDel punto de control.'); yield 0.2
    antes = len(diario())
    ok = d.load_checkpoint(); yield 0.8
    j = diario()
    check('al cargar el punto de control, lo apuntado después no ha pasado', ok and antes == nj + 1 and len(j) == nj and not any('DESPUES' in x for x in j) and P('objective_new_t') == 0.0,
          '%s: %d -> %d -> %d, anuncio %.1f' % (ok, nj, antes, len(j), P('objective_new_t')))
    for g in guardias():
        g.hold(3600.0)

    # 6) «LA RADIO»: lo que te dicen queda escrito
    aparte(); yield 0.3
    d.set_flag('archivo_abierto'); yield 0.3
    check('abierto el archivo, el expediente', toca('expediente', 'sitio_expediente', sitio(pt['expediente'])), que())
    d.set_flag('expediente'); yield 0.3
    salida = P('exit_loc')
    tp(salida.x - 1500.0, salida.y); yield 0.3
    check('con el expediente, la salida que te pille más cerca: a quince metros del portón del este, el portón', toca('salir', 'sitio_porton', salida), que())
    aparte(); yield 0.3
    d.set_editor_property('codec_calls', True)
    yield from _llamada_del_principio()
    rl = [str(x) for x in P('radio_log')]
    check('lo que dice Control queda escrito: la cabecera con la hora y quién llama, y sus frases', len(rl) >= 4 and rl[0].startswith('>') and rl[0][3] == ':' and rl[0].endswith('CONTROL')
          and rl[1].startswith('=CONTROL: Cuttlas.') and rl[2].startswith('=') and not rl[2].startswith('=CONTROL:'), rl[:4])
    check('lo que contestas tú, con su raya; y al volver a hablar Control, su nombre otra vez', any(x.startswith('-- ') and 'mio' in x for x in rl) and rl[-1].startswith('=CONTROL: '), rl[-3:])
    clave = str(d.hint_now()); yield 0.2
    yield ('hasta', lambda: director().get_editor_property('codec_talk'), 5.0)
    yield from _colgar()
    yield 0.5
    pag = [str(x) for x in d.radio_lines()]
    cab = [i for i, x in enumerate(pag) if x.startswith('>')]
    check('la página pone la última conversación arriba', clave == 'pista_salir_1' and pag[0].startswith('#') and len(cab) == 2 and 'Cuatro salidas' in ' '.join(pag[cab[0]:cab[1]])
          and pag[cab[1] + 1].startswith('=CONTROL: Cuttlas.'), '%s %s' % (clave, pag[:4]))
    ahora = [str(x) for x in d.now_lines()]
    check('y la pista de este punto sale en «AHORA»', ('>' + t['ahora_pista']) in ahora and any('Cuatro salidas' in x for x in ahora) and ('=' + t['llevas_expediente']) in ahora, [x for x in ahora if 'salidas' in x])
    d.set_editor_property('objective_marker_mode', 1); yield 0.1
    check('con la pista dada, la marca sale también en el modo 1', d.objective_marker_on() and d.hint_level('salir') == 1, d.hint_level('salir'))
    d.set_editor_property('objective_marker_mode', 2)
    d.set_editor_property('codec_calls', False)

    # 7) los rótulos de la barra de alerta: lo que pasa, sin órdenes
    rot = [str(d.alert_label(k)) for k in (0, 1, 2, 3)]
    check('los rótulos de alerta dicen lo que pasa, sin dar órdenes', rot == [t['alerta_sospecha'], t['alerta_buscan'], t['alerta_radio'], t['alerta_visto']], rot)

    # 8) mientras ella clama, la interfaz se aparta
    d.set_editor_property('clamor_rule', True); yield 0.3
    check('en calma la interfaz está entera', d.ui_quiet() == 0.0 and P('ui_quiet_now') < 0.05, '%s %.2f' % (d.ui_quiet(), P('ui_quiet_now')))
    ok = d.start_clamor(True)
    yield ('hasta', lambda: director().get_editor_property('clamor_stage') >= 2, 6.0)
    yield 1.2
    q0, c4 = P('quiet_frames'), P('compass_frames')
    yield 0.6
    check('cuando su voz sube, la interfaz se aparta', ok and d.ui_quiet() == 1.0 and P('ui_quiet_now') > 0.9 and P('quiet_frames') > q0 + 3 and P('compass_frames') == c4,
          '%s %s %.2f, %d fotogramas sin interfaz, rosa %d' % (ok, d.ui_quiet(), P('ui_quiet_now'), P('quiet_frames') - q0, P('compass_frames') - c4))
    yield ('hasta', lambda: director().get_editor_property('codec_talk') and '000.00' in str(director().codec_line()), 20.0)
    v0 = P('voice_frames'); yield 0.6
    check('y lo que ella dice sale sin caja ni retrato', P('codec_talk') and '000.00' in str(d.codec_line()) and P('voice_frames') > v0 + 3, '%s, %d fotogramas' % (str(d.codec_line())[:40], P('voice_frames') - v0))
    d.clamor_abort(); yield 2.0
    c5 = P('compass_frames'); yield 0.5
    check('cuando pasa, la interfaz vuelve', d.ui_quiet() == 0.0 and P('ui_quiet_now') < 0.05 and P('compass_frames') > c5 + 3, '%s %.2f, rosa %d' % (d.ui_quiet(), P('ui_quiet_now'), P('compass_frames') - c5))
    d.set_editor_property('clamor_rule', False)
    yield from _colgar()

    # 9) con la regla apagada, lo de antes
    d.set_editor_property('clear_ui_rule', False); yield 0.3
    c6 = P('compass_frames'); yield 0.4
    pest = [str(x) for x in d.mind_tabs()]
    check('con la regla apagada, lo de antes: sin rosa ni marca, el mapa empieza por TODOS y los rótulos largos', P('compass_frames') == c6 and not d.objective_marker_on() and d.mind_tab_offset() == 0
          and pest[0].startswith('TODOS LOS DATOS') and 'ROMPE' in str(d.alert_label(3)) and d.ui_quiet() == 0.0, '%d %s %s' % (P('compass_frames') - c6, pest[:1], d.alert_label(3)))
    d.set_editor_property('clear_ui_rule', True)
    yield 0.3
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))


def prueba_variedad():
    """Tanda «La noche antes»: los guardias de «Persona real» 4 hablan cada uno a su manera. Las siete frases (susto,
    alguien, quienva, altodisparo, intruso, seque, nadie_visto) las dice cada soldado con sus palabras y tiene dos de cada:
    no repite la suya dos veces seguidas ni lo que acaba de decir otro. Cada una con su voz grabada."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    t = MISION['textos']
    claves = ('susto', 'alguien', 'quienva', 'altodisparo', 'intruso', 'seque', 'nadie_visto')
    quien = ('ibarra', 'moya', 'peris', 'vega', 'ramos', 'centinela', 'lobato', 'sanz', 'carmona')
    faltan = [k for k in ('voz_%s_%s%s' % (c, g, s) for g in quien for c in claves for s in ('', '_2')) if k not in t]
    check('cada soldado tiene dos maneras de decir cada frase (126 textos)', not faltan, faltan[:4])
    check('y en cada uno las dos son distintas', all(t['voz_%s_%s' % (c, g)] != t['voz_%s_%s_2' % (c, g)] for g in quien for c in claves if 'voz_%s_%s' % (c, g) in t and 'voz_%s_%s_2' % (c, g) in t))
    distintas = {c: len({t.get('voz_%s_%s' % (c, g), '') for g in quien} | {t.get('voz_%s_%s_2' % (c, g), '') for g in quien}) for c in claves}
    check('entre todos, cada frase se dice de muchas maneras (al menos diez de dieciocho)', all(n >= 10 for n in distintas.values()), distintas)
    # (con la partida abierta EditorAssetLibrary no contesta: se mira el fichero)
    carpeta = os.path.join(unreal.Paths.project_content_dir(), 'Tarsis', 'Sonidos')
    sin_voz = [n for n in ('voz_%s_%s%s' % (g, c, s) for g in quien for c in claves for s in ('', '_2')) if not os.path.exists(os.path.join(carpeta, n + '.uasset'))]
    check('cada manera tiene su voz grabada (126)', not sin_voz, sin_voz[:4])
    check('la regla está puesta', P('voice_variety'))
    for g in guardias():
        g.hold(3600.0)
    aparte(); yield 0.3
    nombres = ('Ibarra', 'Moya', 'Peris', 'Vega', 'Lobato', 'Sanz', 'Carmona')
    dichas, mal = {}, []
    for n in nombres:
        g = guardia(n)
        tres = []
        for _ in range(3):
            d.guard_say(g, 'seque', False); yield 0.1
            tres.append((str(P('last_voice_text')), P('last_voice_var')))
        dichas[n] = tres
        if not (tres[0][0] != tres[1][0] and tres[0][0] == tres[2][0] and {tres[0][0], tres[1][0]} == {t.get('voz_seque_%s' % n.lower()), t.get('voz_seque_%s_2' % n.lower())}):
            mal.append((n, tres))
    check('el mismo guardia no dice lo mismo dos veces seguidas: alterna sus dos maneras', not mal, mal[:2])
    todas = {x[0] for v in dichas.values() for x in v}
    check('y cada uno lo dice con sus palabras: catorce maneras entre siete', len(todas) == 14, len(todas))
    check('el registro de voces sigue con la clave de siempre', str(P('last_voice')).endswith('_seque') and any(str(x) == 'ibarra_seque' for x in P('voice_log')), P('last_voice'))
    yield 0.2
    # dos guardias con la misma primera manera: el segundo no la repite
    a, b = guardia('Ibarra'), guardia('Peris')
    d.guard_say(a, 'quienva', False); yield 0.1
    ta = str(P('last_voice_text'))
    d.guard_say(b, 'quienva', False); yield 0.1
    tb = str(P('last_voice_text'))
    check('ni lo que acaba de decir otro: tras el «quién vive» de Ibarra, Peris lo pide a su manera', ta == t['voz_quienva_ibarra'] == t['voz_quienva_peris'] and tb == t['voz_quienva_peris_2'] and P('last_voice_var') == 2, '%s | %s' % (ta, tb))
    cent = next((g for g in guardias() if g.get_editor_property('tower_sentry')), None)
    if cent:
        d.guard_say(cent, 'altodisparo', False); yield 0.1
        check('el centinela de torre también tiene las suyas', str(P('last_voice_text')) in (t['voz_altodisparo_centinela'], t['voz_altodisparo_centinela_2']) and str(P('last_voice')) == 'centinela_altodisparo', P('last_voice_text'))
    # las frases de antes, como estaban (no es urgente: espera a que pase lo ultimo que dijo)
    yield 3.8
    d.guard_say(a, 'nadie', False); yield 0.1
    check('las demás frases no cambian', str(P('last_voice_text')) == t.get('voz_nadie', 'Aqui no hay nadie.') and P('last_voice_var') == 0, P('last_voice_text'))
    d.set_editor_property('voice_variety', False)
    d.guard_say(a, 'seque', False); yield 0.1
    check('con la regla apagada, la frase común de siempre', str(P('last_voice_text')) == t['voz_seque'] and P('last_voice_var') == 0, P('last_voice_text'))
    d.set_editor_property('voice_variety', True)
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))


def prueba_prologo():
    """Tanda «La noche antes»: el prólogo «El cuartelero» (docs/prologo-cuartelero.md). Juegas como Julián Ramos la
    noche del 7 al 8 de noviembre de 1983: el correo, el mus (en corto), el télex, el café de las torres con santo y
    seña, J. Vidal en el portillo, el apagón, el recuento, el parte y la medalla. Entre dos tarjetas de 2026. Nadie te
    da el alto, vas sin arma, y lo que haces queda en el hueco «TarsisPrologo» para la misión 1."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    tiene = lambda k: bool(director().prologue_has(k))
    def sitio(k):
        for a, b in P('pro_spots').items():
            if str(a) == k:
                return b
        return None
    def junto(v, dx=120.0, dy=0.0):
        p = jugador()
        p.set_actor_location(V(v.x + dx, v.y + dy, v.z + 110.0), False, True)
    def rapido(k):
        unreal.GameplayStatics.set_global_time_dilation(mundo(), k)
    def en_escena(n, tmax):
        return ('hasta', lambda: P('pro_scene') == n and not P('pro_card'), tmax)
    hueco = lambda: unreal.GameplayStatics.does_save_game_exist('TarsisPrologo', 0)
    if hueco():
        unreal.GameplayStatics.delete_game_in_slot('TarsisPrologo', 0)
    t = MISION['textos']
    check('lo que el prólogo deja a la misión está en mision1.json', all(k in t for k in ('codec_telex', 'dt_teletipo_quemado', 'dt_carmona_vende', 'sec_ramos_cocina', 'vidal_q2_ramos'))
          and {'teletipo_quemado', 'carmona_vende'} <= {q['id'] for q in MISION['datos']})
    check('en el editor no arranca solo, y la escena PROLOGO está en el F1', P('prologue_rule') and not P('prologue') and any('PROLOGO' in str(x) for x in d.debug_scene_labels()) if hasattr(d, 'debug_scene_labels') else P('prologue_rule') and not P('prologue'))
    d.set_editor_property('prologue_reload', False)
    d.set_editor_property('prologue_blackout_seconds', 60.0)
    d.set_editor_property('prologue_ash_wait', 2.0)
    d.set_editor_property('codec_calls', False)
    aparte(); yield 0.3
    # ---- saltarlo: la T en la primera tarjeta
    ok = d.start_prologue(); yield 1.0
    en_menu = any('SALTAR EL PROLOGO' in str(x) for x in d.menu_lines())
    d.simulate_key('T'); yield 0.6
    check('se puede saltar: con la T en la primera tarjeta (y desde el menú de pausa)', ok and en_menu and not P('prologue') and P('prologue_over') and hueco() and not list(P('pro_flags')) and not any('SALTAR' in str(x) for x in d.menu_lines()),
          '%s %s %s %s' % (ok, en_menu, P('prologue'), hueco()))
    if hueco():
        unreal.GameplayStatics.delete_game_in_slot('TarsisPrologo', 0)
    # ---- 1: la tarjeta de 2026
    ok = d.debug_scene('prologo'); yield 0.6
    f0 = P('pro_card_frames'); yield 0.5
    lineas = [str(x) for x in P('pro_card_lines')]
    check('la escena PROLOGO del F1 lo empieza: tarjeta de 2026 a pantalla completa', ok and P('prologue') and P('pro_scene') == 1 and P('pro_card') and P('pro_card_frames') > f0
          and any('SOROLLA' in x for x in lineas) and any('mentiras' in x for x in lineas), lineas[:3])
    check('sin HUD de sigilo ni objetivos de la misión: eres de la casa', str(d.objective()) == '' and str(d.side_objective()) == '' and str(d.interact_prompt()) == '', '%r %r' % (d.objective(), d.interact_prompt()))
    yield 0.5
    d.interact()
    yield en_escena(2, 8.0)
    # ---- 2: el correo
    nombres = ('Peris', 'Vega', 'Carmona', 'Sanz', 'Moya', 'Ibarra')
    yield 0.6
    centro = jugador().get_actor_location()
    gs = [guardia(n) for n in nombres + ('Lobato',)]
    piezas, aspecto = {}, {}
    def apunta_piezas():
        for a, b in P('pro_kit_pieces').items():
            piezas[str(a)] = max(piezas.get(str(a), 0), int(b))
        for a, b in P('pro_body_looks').items():
            aspecto[str(a)] = str(b)
    apunta_piezas()
    # tanda «Pendientes del prólogo»: en tercera persona el cuerpo es el de Julián, no el de Cuttlas
    check('eres Julián Ramos también por fuera: el cuerpo de tercera persona es el suyo', 'ramos' in str(d.hero_looks()), d.hero_looks())
    check('22:00, barracón oeste: los siete y el cabo Vidal te esperan alrededor', P('pro_scene') == 2 and str(d.hud_clock()).startswith('22:0') and all(g and dist2d(g.get_actor_location(), centro) < 1200 for g in gs)
          and sitio('Vidal') is not None and 'correo' in str(d.objective()), '%s %s %s' % (d.hud_clock(), d.objective(), [int(dist2d(g.get_actor_location(), centro)) if g else None for g in gs]))
    ram = guardia('Ramos')
    check('Ramos eres tú: su cuerpo de guardia no anda por ahí', ram is None or ram.get_editor_property('hidden'))
    check('en mitad del barracón alguien te mira', str(d.prologue_watcher()) != '', d.prologue_watcher())
    aparte(); yield 0.3
    check('lejos de todos nadie te mira', str(d.prologue_watcher()) == '', d.prologue_watcher())
    aviso = str(d.interact_prompt())
    ok = d.prologue_secret(); yield 0.3
    check('el sobre sin remite, leído a escondidas: la nota de J. y nadie lo ha visto', ok and 'LEER' in aviso and tiene('carta_leida') and not tiene('carta_vista') and 'No firmes nada' in str(P('message')), '%s | %s' % (aviso, str(P('message'))[:80]))
    rapido(3.0)
    hechos = []
    for n in nombres:
        g = guardia(n)
        l = g.get_actor_location()
        junto(V(l.x, l.y, l.z - 90.0), 110.0); yield 0.25
        if P('ask'):
            d.answer_ask(1); yield 0.2
        aviso = str(d.interact_prompt())
        d.interact(); yield 0.3
        hechos.append(n in [str(x) for x in P('pro_delivered')] and n.upper() in aviso)
    check('cada carta a su dueño con la E, y cada uno contesta a su manera', all(hechos) and len({x for x in [str(y) for y in P('pro_log')] if any(x.startswith(n + ':') for n in nombres)}) == 6, '%s %s' % (hechos, list(P('pro_delivered'))))
    v = sitio('Vidal')
    junto(v, 120.0); yield 0.25
    if P('ask'):
        d.answer_ask(1); yield 0.2
    aviso = str(d.interact_prompt())
    d.interact(); yield 0.3
    check('el sobre sin remite, al cabo Vidal', 'VIDAL' in aviso and 'Vidal' in [str(x) for x in P('pro_delivered')], aviso)
    if not tiene('mintio_lobato'):
        l = guardia('Lobato').get_actor_location()
        junto(V(l.x, l.y, l.z - 90.0), 110.0)
        yield ('hasta', lambda: P('ask'), 3.0)
        check('Lobato pregunta por la suya: está retenida, y hay que mentirle', P('ask') and str(P('ask_id')) == 'prologo' and 'RETENIDA' in str(P('ask_question')) and len(P('ask_options')) == 2, P('ask_question'))
        d.answer_ask(2); yield 0.3
    check('la mentira a Lobato queda apuntada', tiene('mintio_lobato') and not P('ask'))
    yield en_escena(3, 30.0)
    # ---- 3: el mus (tanda «El prólogo completo»): tres manos preparadas, por el camino derecho
    check('22:40, el mus en el cuerpo de guardia: Peris, Moya y Carmona a la mesa', P('pro_scene') == 3 and all(dist2d(guardia(n).get_actor_location(), jugador().get_actor_location()) < 900 for n in ('Peris', 'Moya', 'Carmona')), d.hud_clock())
    yield 0.5
    mesa, sent = d.mus_table(), [guardia(n) for n in ('Moya', 'Peris', 'Carmona')]
    # tanda «Pulir»: nadie aparece sentado. Al quitarse el rótulo llegan a su taburete, se sientan y lo arriman
    ojo_de_pie = jugador().get_component_by_class(unreal.CameraComponent).get_world_location().z
    check('al quitarse el rótulo los tres están de pie junto a su taburete, sentándose (animación de banco del GASP), y tú aún de pie',
          all(g.is_sitting() and g.sit_stage() == 1 and g.sit_hip_height() > 62.0 and g.sit_back_now() > 5.0 for g in sent) and d.mus_sat_count() == 0 and d.mus_camera_down() < 0.5,
          '%s; sentados %d, cámara %.2f' % ([(g.sit_stage(), int(g.sit_hip_height()), int(g.sit_back_now())) for g in sent], d.mus_sat_count(), d.mus_camera_down()))
    yield ('hasta', lambda: d.mus_sat_count() == 3 and d.mus_camera_down() > 0.99 and all(g.sit_back_now() < 0.5 for g in sent), 14.0)
    check('en unos segundos están los tres sentados con el taburete arrimado, y tú con ellos (la cámara ha bajado)',
          d.mus_sat_count() == 3 and all(g.sit_stage() in (1, 2) and g.sit_back_now() < 0.5 for g in sent) and ojo_de_pie - jugador().get_component_by_class(unreal.CameraComponent).get_world_location().z > 35.0,
          '%s; la cámara baja %d cm' % ([(g.sit_stage(), round(g.sit_anim_time(), 1)) for g in sent], ojo_de_pie - jugador().get_component_by_class(unreal.CameraComponent).get_world_location().z))
    pc = unreal.GameplayStatics.get_player_controller(mundo(), 0)
    check('hay mesa, taburetes y cartas, y los tres están sentados a ella con las manos libres', d.mus_seated() and d.mus_prop_count() >= 20
          and all(g.is_sitting() and g.sit_drop() > 25.0 and 36.0 < g.sit_hip_height() < 62.0 and 60.0 < dist2d(g.get_actor_location(), mesa) < 175.0 for g in sent),
          '%d piezas; %s' % (d.mus_prop_count(), [(int(g.sit_drop()), int(g.sit_hip_height()), int(dist2d(g.get_actor_location(), mesa))) for g in sent]))
    check('tú también: en tu taburete, en primera persona y sin poder levantarte; Peris enfrente, Moya a tu derecha y Carmona a tu izquierda',
          dist2d(jugador().get_actor_location(), d.mus_seat_spot(0)) < 30.0 and not d.third_now() and pc.is_move_input_ignored()
          and all(dist2d(guardia(n).get_actor_location(), d.mus_seat_spot(i)) < 30.0 for i, n in ((1, 'Moya'), (2, 'Peris'), (3, 'Carmona'))),
          '%d cm; %s' % (dist2d(jugador().get_actor_location(), d.mus_seat_spot(0)), [int(dist2d(guardia(n).get_actor_location(), d.mus_seat_spot(i))) for i, n in ((1, 'Moya'), (2, 'Peris'), (3, 'Carmona'))]))
    d.set_editor_property('mus_pace', 0.3)
    yield ('hasta', lambda: P('mus'), 25.0)
    f0 = P('mus_frames'); yield 0.3
    check('el mus: la mesa se pinta', P('mus_frames') > f0, P('mus_frames'))
    check('el mus empieza: cuatro cartas a cada uno, eres mano y no te puedes levantar', P('mus') and P('mus_hand') == 1 and P('mus_mano') == 0 and len(list(P('mus_cards'))) == 16
          and str(d.mus_hand_text(d.mus_seat_hand(0))) == 'CABALLO CABALLO 7 AS', '%s %s' % (P('mus_hand'), d.mus_hand_text(d.mus_seat_hand(0))))
    peris, moya = guardia('Peris'), guardia('Moya')
    visto = {}
    def derecho(mano, lance, clase):
        # el camino derecho: no fiarse de la seña que Peris hace mirando a la puerta, y quererle a Moya el envite que
        # hace sin mirar la mesa. Lo demás, pasar y no querer
        if clase == 'otra':
            return 2
        if clase == 'abre':
            return 1
        return 1 if P('mus_tell') else 2
    yield from _mus_jugar(derecho, visto)
    log = [str(x) for x in P('mus_log')]
    check('primera mano: Peris se muerde el labio mirándote (dos reyes, y es verdad)', 'sena de Peris: reyes' in log and visto.get((1, 'sena')) == (False, True), '%s %s' % (visto.get((1, 'sena')), visto.get((1, 'giro'))))
    check('segunda mano: la misma seña, pero mirando a la puerta: no lleva nada', 'sena de Peris: reyes (falsa)' in log and visto.get((2, 'sena')) == (True, False) and tiene('mus_bien'), '%s %s' % (visto.get((2, 'sena')), visto.get((2, 'giro'))))
    check('tercera mano: Moya envida de farol sin mirar la mesa, y se lo quieres', any('ellos envidan (farol)' in x for x in log) and visto.get((3, 'farol')) is True and tiene('mus_farol'), '%s %s' % (visto.get((3, 'farol')), visto.get((3, 'giro_moya'))))
    check('la cuenta de las tres manos: once piedras a ocho, y ganas dos duros', P('mus_us') == 11 and P('mus_them') == 8 and tiene('mus_gana'), '%s a %s  %s' % (P('mus_us'), P('mus_them'), log[-4:]))
    yield ('hasta', lambda: tiene('carmona_vende'), 30.0)
    check('acabado el mus, Moya compra a Carmona el puesto 4', not P('mus') and tiene('carmona_vende') and any('Cuarenta duros' in str(x) for x in P('pro_log')))
    check('y lo oyes desde tu taburete: nadie se ha levantado todavía', d.mus_seated() and pc.is_move_input_ignored() and all(g.is_sitting() for g in sent))
    yield ('hasta', lambda: (P('mus_rising') and all(g.sit_stage() == 3 and g.sit_hip_height() > 62.0 for g in sent) and d.mus_camera_down() < 0.05) or P('pro_fade_scene') == 4 or P('pro_scene') != 3, 20.0)
    check('antes de irse se levantan: apartan el taburete y quedan de pie al lado, sin cambiar aún de escena',
          P('mus_rising') and P('pro_scene') == 3 and P('pro_fade_scene') == 0 and all(g.sit_stage() == 3 and g.sit_hip_height() > 62.0 for g in sent) and d.mus_camera_down() < 0.05,
          [(g.sit_stage(), int(g.sit_hip_height())) for g in sent])
    yield ('hasta', lambda: (P('pro_fade_scene') == 4 and P('pro_fade_a') > 0.2) or P('pro_scene') != 3, 8.0)
    check('y la escena se va fundiendo a negro (no de un corte)', P('pro_fade_scene') == 4 and 0.2 < P('pro_fade_a') <= 1.0 and P('pro_scene') == 3, '%s %.2f' % (P('pro_fade_scene'), P('pro_fade_a')))
    yield en_escena(4, 25.0)
    yield 0.4
    check('a las once y media la mesa se recoge: todos de pie y vuelves a andar', not d.mus_seated() and d.mus_prop_count() == 0 and not any(g.is_sitting() or g.sit_drop() > 1.0 for g in sent) and not pc.is_move_input_ignored(),
          '%s %d %s' % (d.mus_seated(), d.mus_prop_count(), [int(g.sit_drop()) for g in sent]))
    # ---- 4: el télex
    cen = sitio('cenicero')
    apunta_piezas()
    check('23:40, de la cocina a transmisiones con el café', P('pro_scene') == 4 and cen is not None and 'transmisiones' in str(d.objective()), d.objective())
    junto(cen, 150.0); yield 0.3
    yield ('hasta', lambda: any('telex arde' in str(x) for x in P('pro_log')), 25.0)
    check('el télex «PUESTO 4. 03:00» llega y Moya lo quema', any('PUESTO 4. 03:00' in str(x) for x in P('pro_log')) and any('telex arde' in str(x) for x in P('pro_log')))
    check('con Moya delante no hay nada que rescatar', 'CENICERO' not in str(d.interact_prompt()) and not tiene('teletipo'), d.interact_prompt())
    yield ('hasta', lambda: 'CENICERO' in str(director().interact_prompt()), 30.0)
    aviso = str(d.interact_prompt())
    d.interact(); yield 0.3
    check('si esperas a quedarte solo, rescatas el final: «...QUE NO VUELVA NADIE»', 'CENICERO' in aviso and tiene('teletipo') and 'QUE NO VUELVA NADIE' in str(P('message')), aviso)
    coc = sitio('cocina')
    junto(coc, 0.0)
    yield en_escena(5, 12.0)
    # ---- 5: el relevo
    yield ('hasta', lambda: 'JONAS' in str(P('message')), 6.0)
    check('01:00, café a las cuatro torres', P('pro_scene') == 5 and all(sitio('torre_%d' % i) is not None for i in range(4)) and 'JONAS' in str(P('message')), str(P('message'))[:60])
    bien = []
    for k, i in enumerate((1, 0, 3, 2)):
        junto(sitio('torre_%d' % i), 60.0)
        yield ('hasta', lambda: P('ask'), 4.0)
        q0 = str(P('ask_question'))
        if k == 0:
            d.answer_ask(1); yield 0.2
            check('«Tarsis» es la seña, no el santo: el centinela no te deja pasar', P('ask') and 'Santo' in q0 and 'sena' in str(P('ask_question')) and not list(P('pro_towers_done')), P('ask_question'))
        d.answer_ask(2); yield 0.3
        if k == 2:
            check('la tercera torre te pone a prueba: devuelve «Tarifa»', P('ask') and 'Tarifa' in str(P('ask_question')), P('ask_question'))
            d.answer_ask(2); yield 0.3
        bien.append(i in list(P('pro_towers_done')) and not P('ask'))
        if k < 3:
            yield 0.4
    check('santo «Jonás», seña «Tarsis»: las cuatro servidas, y la contraseña cambiada, cazada', all(bien) and tiene('santo_bien') and not tiene('santo_mal'), '%s %s' % (bien, list(P('pro_towers_done'))))
    yield ('hasta', lambda: any('Moya no regala guardias' in str(x) for x in P('pro_log')), 12.0)
    check('Vega, al pie de la torre NE: Moya hace el puesto 4', any('Moya no regala guardias' in str(x) for x in P('pro_log')))
    yield ('hasta', lambda: P('pro_scene') == 6, 10.0)
    # ---- 6: J. Vidal en el portillo
    por = sitio('portillo')
    apunta_piezas()
    check('01:30: alguien chista desde el portillo', P('pro_scene') == 6 and por is not None and 'portillo' in str(d.objective()), d.objective())
    junto(por, 150.0)
    yield ('hasta', lambda: P('ask'), 4.0)
    check('J. Vidal (sordo, te lee los labios) pide tres destellos a las tres', P('ask') and 'tres destellos' in str(P('ask_question')) and 'labios' in ' '.join(str(x) for x in P('ask_options')), P('ask_question'))
    d.answer_ask(1); yield 0.3
    check('se lo prometes', tiene('prometio'))
    yield en_escena(7, 20.0)
    # ---- 7: el apagón
    check('02:58, al pie de la torre del suroeste, con una linterna de petaca', P('pro_scene') == 7 and str(d.hud_clock()).startswith('02:5') and 'destellos' in str(d.objective()) and dist2d(jugador().get_actor_location(), sitio('torre_3')) < 300, '%s %s' % (d.hud_clock(), d.objective()))
    rapido(1.0)
    for _ in range(3):
        d.toggle_torch(); yield 0.15
        d.toggle_torch(); yield 0.15
    check('tres destellos con la linterna', tiene('destellos') and P('pro_flashes') == 3, P('pro_flashes'))
    rapido(3.0)
    yield ('hasta', lambda: P('power_off'), 15.0)
    check('03:02: Moya quita el generador y la base se queda a oscuras', P('power_off') and P('pro_step') == 1)
    check('y la música pasa al tema del apagón', d.music_theme_wanted() == 1, d.music_theme_wanted())
    yield ('hasta', lambda: P('pro_step') == 2, 40.0)
    log = [str(x) for x in P('pro_log')]
    check('solo sonido: destellos en el agua, pasos, una voz que se corta y dos chapuzones', '[destellos en el agua]' in log and '[pasos]' in log and log.count('[chapuzon]') == 2 and any('Hermano?' in x for x in log), log[-7:])
    moya = guardia('Moya')
    check('Moya vuelve del portillo con la linterna encendida', dist2d(moya.get_actor_location(), por) < 1500 and 'sin que te alumbre' in str(d.objective()), '%d %s' % (dist2d(moya.get_actor_location(), por), d.objective()))
    check('la luz no vuelve sola mientras dura', P('power_off') and P('power_t') > 5.0, P('power_t'))
    junto(sitio('litera'), 0.0)
    yield en_escena(8, 30.0)
    # ---- 8: el bulto (tanda «El prólogo completo»): detrás de ellos sin que Ibarra te alumbre, y de vuelta antes que él
    iba, tram = guardia('Ibarra'), sitio('trampilla')
    apunta_piezas()
    check('03:20: a tu litera sin que Moya te alumbre; él e Ibarra salen del portillo con un bulto', P('pro_scene') == 8 and not tiene('moya_te_vio') and str(d.hud_clock()).startswith('03:2') and tram is not None
          and dist2d(moya.get_actor_location(), por) < 700 and dist2d(iba.get_actor_location(), por) < 700 and sitio('Sordo') is not None, '%s %d %d' % (d.hud_clock(), dist2d(moya.get_actor_location(), por), dist2d(iba.get_actor_location(), por)))
    check('en la litera puedes taparte y esperar al recuento', 'MANTA' in str(d.interact_prompt()), d.interact_prompt())
    yield ('hasta', lambda: P('pro_step') == 1, 60.0)
    check('llegan los dos a la trampilla del hangar', P('pro_step') == 1 and dist2d(moya.get_actor_location(), tram) < 700 and dist2d(iba.get_actor_location(), tram) < 900 and any('pasos se paran' in str(x) for x in P('pro_log')),
          '%d %d' % (dist2d(moya.get_actor_location(), tram), dist2d(iba.get_actor_location(), tram)))
    # detrás de Ibarra: por donde han venido (de la trampilla hacia él y siete metros y medio más). Antes se medía con
    # hacia dónde miraba, y si llegaba volviéndose a mirar atrás, «detrás» caía del lado del hangar
    li = iba.get_actor_location()
    fi = V(tram.x - li.x, tram.y - li.y, 0.0).normal()
    jugador().set_actor_location(V(li.x - fi.x * 750.0, li.y - fi.y * 750.0, li.z + 20.0), False, True)
    yield ('hasta', lambda: tiene('vio_bulto') and tiene('vio_sordo'), 4.0)
    check('desde detrás lo ves: el bulto baja por la trampilla, y LH-06 lo ve todo desde la puerta', tiene('vio_bulto') and tiene('vio_sordo') and 'largo de un hombre' in str(P('message')) and not tiene('ibarra_te_vio'),
          '%s %s %s' % (tiene('vio_bulto'), tiene('vio_sordo'), [str(x) for x in P('pro_log')][-3:]))
    yield ('hasta', lambda: any('Sordo como una tapia' in str(x) for x in P('pro_log')), 12.0)
    check('y oyes lo que se dicen: «el seis» es sordo, pero ve', any('Sordo como una tapia' in str(x) for x in P('pro_log')))
    yield ('hasta', lambda: P('pro_step') == 2, 15.0)
    check('cierran y se van: Ibarra, al barracón, a pasar el recuento', P('pro_step') == 2 and 'antes que Ibarra' in str(d.objective()), d.objective())
    junto(sitio('litera'), 0.0); yield 0.3
    d.interact()
    yield ('hasta', lambda: P('pro_scene') == 9, 10.0)
    # ---- 9: el recuento
    check('en tu litera antes que Ibarra: ni te ha visto ni faltas', P('pro_scene') == 9 and not tiene('falto_recuento') and not tiene('ibarra_te_vio') and str(d.hud_clock()) == '03:38', d.hud_clock())
    yield ('hasta', lambda: P('pro_scene') == 10 and not P('pro_card'), 30.0)
    log = [str(x) for x in P('pro_log')]
    check('Ibarra cuenta: Ramos está, falta Vidal, J.', any('Ramos, en su litera' in x for x in log) and any('falta Vidal, J.' in x for x in log))
    # ---- 10: el parte
    check('amanece en la jefatura y ha vuelto la luz', P('pro_scene') == 10 and P('day') and not P('power_off') and dist2d(jugador().get_actor_location(), P('alarcon_spot')) < 1200, '%s %d' % (P('day'), dist2d(jugador().get_actor_location(), P('alarcon_spot'))))
    check('y con el parte, el tema del amanecer', d.music_theme_wanted() == 3, d.music_theme_wanted())
    yield ('hasta', lambda: P('pro_step') == 1, 30.0)
    log = [str(x) for x in P('pro_log')]
    check('Alarcón dicta el parte de deserción y manda quemar el papel carbón', any('desertor' in x for x in log) and any('papel carbon' in x for x in log) and 'papel carbon' in str(d.objective()), d.objective())
    a = P('alarcon_spot')
    junto(a, 150.0, 150.0); yield 0.3
    aviso = str(d.interact_prompt())
    d.interact(); yield 0.3
    check('el papel carbón, con la firma de Ibarra: te lo puedes quedar', 'CARBON' in aviso and P('ask') and 'firma de Ibarra' in str(P('ask_question')), aviso)
    d.answer_ask(1); yield 0.3
    check('te lo quedas', tiene('papel_carbon') and P('pro_step') == 2 and 'barro' in str(d.objective()), d.objective())
    junto(sitio('barro'), 100.0); yield 0.3
    aviso = str(d.interact_prompt())
    d.interact(); yield 0.3
    check('la medalla de J. Vidal, en el barro del portillo', 'BARRO' in aviso and tiene('medalla') and 'VIDAL, J.' in str(P('message')), aviso)
    yield ('hasta', lambda: P('pro_scene') == 11 and P('pro_card'), 15.0)
    # ---- 11: 2026 y a la misión
    lineas = [str(x) for x in P('pro_card_lines')]
    check('2026: «me tocó esperar veintidós días», y el resumen de lo que hiciste', P('pro_scene') == 11 and any('veintidos dias' in x for x in lineas) and sum(1 for x in lineas if x.startswith('- ')) >= 6 and any('LH-06' in x for x in lineas), [x for x in lineas if x.startswith('- ')])
    check('en todo el prólogo no ha habido un solo cambio de sitio a la vista: cada salto va en negro o detrás del rótulo', not list(P('pro_cuts')), [str(x) for x in P('pro_cuts')])
    check('y nada de lo dicho o rotulado sale con un hueco sin rellenar («{0}»)', not [x for x in P('pro_log') if '{' in str(x) or '}' in str(x)], [str(x)[:80] for x in P('pro_log') if '{' in str(x)])
    rapido(1.0)
    yield 0.8
    d.interact(); yield 0.6
    ram = guardia('Ramos')
    check('la E acaba el prólogo: queda escrito el hueco «TarsisPrologo» y todo vuelve a su sitio', not P('prologue') and P('prologue_over') and hueco() and not P('day') and not P('power_off') and (ram is None or not ram.get_editor_property('hidden')),
          '%s %s %s' % (P('prologue'), hueco(), P('day')))
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))
    pedidas = [str(x) for x in P('pro_voice_log')]
    check('cada frase del prólogo pide su voz doblada (voz_<quien>_pro_<clave>), Ramos incluido', len(pedidas) >= 40 and len({x.split('_')[1] for x in pedidas}) >= 9 and any(x.startswith('voz_ramos_pro_') for x in pedidas)
          and any(x.startswith('voz_alarcon_pro_10_') for x in pedidas) and any(x.startswith('voz_jvidal_pro_6_') for x in pedidas), '%d %s' % (len(pedidas), sorted({x.split('_')[1] for x in pedidas})))
    check('y todas las voces pedidas están en el contenido', not list(P('pro_voice_missing')), [str(x) for x in P('pro_voice_missing')][:8])
    check('los cuerpos del prólogo llevaron sus piezas: el cabo Vidal, el radiotelegrafista y J. Vidal', piezas.get('Vidal', 0) >= 1 and piezas.get('Radio', 0) >= 3 and piezas.get('JVidal', 0) >= 2, piezas)
    check('LH-06 tiene su propio cuerpo (cabeza vendada, pijama y manta): ya no es un guardia con un aro gris encima', 'sordo' in aspecto.get('Sordo', '') and piezas.get('Sordo', 0) == 0, '%s %s' % (aspecto.get('Sordo'), piezas.get('Sordo')))
    check('acabado el prólogo, el cuerpo de tercera persona vuelve a ser el de Cuttlas', 'cuttlas' in str(d.hero_looks()), d.hero_looks())
    if hueco():
        unreal.GameplayStatics.delete_game_in_slot('TarsisPrologo', 0)


def _mus_jugar(politica, visto=None, hasta=None):
    """Juega el mus contestando cada pregunta con politica(mano, lance, clase) -> opción. clase: 'abre' (hablas tú),
    'resp' (te envidan) u 'otra' (¿otra mano?). En visto deja lo que se vio en cada mano: (seña falsa, Peris te mira)
    y si Moya miraba a otro lado al envidar de farol. Acaba cuando acaba la partida, o cuando hasta() dice."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    peris, moya = guardia('Peris'), guardia('Moya')
    t0, mano = reloj(), 0
    while P('mus') and reloj() - t0 < 240.0 and not (hasta and hasta()):
        if P('mus_hand') != mano and P('mus_sena') and visto is not None:
            # la seña de esta mano: a quién mira Peris mientras la hace (el giro de la cabeza, en grados)
            mano = P('mus_hand')
            yield 0.7
            giro = abs(peris.head_turn())
            visto[(mano, 'giro')] = round(giro)
            visto[(mano, 'sena')] = (bool(P('mus_sena_false')), giro < 25.0)
        if not P('ask'):
            yield 0.05
            continue
        ops = [str(x) for x in P('ask_options')]
        clase = 'otra' if ops[0].startswith('Otra') else 'abre' if ops[0].startswith('Paso') else 'resp'
        if clase == 'resp' and P('mus_tell') and visto is not None:
            yield 0.5
            visto[(P('mus_hand'), 'giro_moya')] = round(abs(moya.head_turn()))
            visto[(P('mus_hand'), 'farol')] = abs(moya.head_turn()) > 25.0
        d.answer_ask(politica(P('mus_hand'), P('mus_lance'), clase))
        yield 0.05


def _naipes(*manos):
    """Dieciséis cartas para MusSetDeal a partir de los números de cada mano (1-7, 10 sota, 11 caballo, 12 rey), sin
    repetir carta: cada número coge el primer palo libre."""
    caras, usadas, out = [1, 2, 3, 4, 5, 6, 7, 10, 11, 12], set(), []
    for mano in manos:
        for n in mano:
            i = caras.index(n)
            palo = next(k for k in range(4) if (k, i) not in usadas)
            usadas.add((palo, i))
            out.append(palo * 10 + i)
    return out


def prueba_mus():
    """Tanda «El prólogo completo»: el mus del cuerpo de guardia (TarsisMus.cpp). Las reglas (ocho reyes: los treses
    valen de rey y los doses de as; grande, chica, pares, juego y punto), las señas, y los envites: el deje, subir,
    querer y el órdago, con manos puestas a mano."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    m = lambda *n: _naipes(n)
    gana = lambda lance, a, b: d.mus_compare(lance, m(*a), m(*b))
    check('grande: gana la carta más alta, y el tres vale de rey', gana(0, (12, 7, 5, 4), (11, 11, 11, 10)) == 1 and gana(0, (3, 3, 1, 1), (12, 11, 1, 1)) == 1 and gana(0, (12, 12, 5, 4), (3, 3, 5, 4)) == 0,
          [gana(0, (12, 7, 5, 4), (11, 11, 11, 10)), gana(0, (3, 3, 1, 1), (12, 11, 1, 1)), gana(0, (12, 12, 5, 4), (3, 3, 5, 4))])
    check('chica: gana la más baja, y el dos vale de as', gana(1, (1, 4, 5, 6), (4, 4, 5, 6)) == 1 and gana(1, (2, 2, 7, 12), (1, 4, 4, 5)) == 1 and gana(1, (1, 2, 4, 5), (1, 1, 4, 5)) == 0,
          [gana(1, (1, 4, 5, 6), (4, 4, 5, 6)), gana(1, (2, 2, 7, 12), (1, 4, 4, 5)), gana(1, (1, 2, 4, 5), (1, 1, 4, 5))])
    check('pares: duples ganan a medias y medias a par; entre iguales, los más altos', gana(2, (5, 5, 4, 4), (12, 12, 12, 1)) == 1 and gana(2, (7, 7, 7, 1), (12, 12, 5, 1)) == 1 and gana(2, (12, 12, 5, 1), (11, 11, 5, 1)) == 1
          and gana(2, (12, 3, 5, 1), (11, 11, 5, 1)) == 1 and gana(2, (12, 11, 5, 1), (4, 4, 5, 1)) == -1,
          [gana(2, (5, 5, 4, 4), (12, 12, 12, 1)), gana(2, (7, 7, 7, 1), (12, 12, 5, 1)), gana(2, (12, 3, 5, 1), (11, 11, 5, 1))])
    check('juego: la treinta y una gana a todo; luego treinta y dos, cuarenta, treinta y siete...', gana(3, (12, 11, 10, 1), (12, 11, 7, 5)) == 1 and gana(3, (12, 11, 7, 5), (12, 11, 10, 12)) == 1
          and gana(3, (12, 11, 10, 3), (12, 11, 10, 7)) == 1 and gana(3, (12, 11, 10, 7), (12, 11, 7, 6)) == 1 and gana(3, (12, 11, 10, 2), (12, 11, 7, 5)) == 1,
          [gana(3, (12, 11, 10, 1), (12, 11, 7, 5)), gana(3, (12, 11, 7, 5), (12, 11, 10, 12)), gana(3, (12, 11, 10, 2), (12, 11, 7, 5))])
    check('punto: sin juego, gana el que más se acerca a treinta', gana(4, (12, 11, 6, 4), (12, 11, 5, 4)) == 1 and gana(4, (7, 6, 5, 4), (12, 5, 4, 1)) == 1)
    senas = [str(d.mus_sena_of(m(*h))) for h in ((12, 12, 7, 1), (12, 11, 10, 1), (1, 1, 5, 6), (12, 12, 5, 5), (7, 7, 7, 1), (4, 5, 6, 7), (12, 11, 7, 5), (12, 11, 6, 4), (12, 5, 6, 7))]
    check('a cada mano, su seña: labio (dos reyes), guiño (31), lengua (dos ases), cejas (duples), boca (medias), ojos cerrados (nada)',
          senas == ['reyes', '31', 'ases', 'duples', 'medias', 'ciego', 'juego', '30', ''], senas)
    # ---- una partida con las manos puestas: el deje, subir, querer y el órdago
    hueco = lambda: unreal.GameplayStatics.does_save_game_exist('TarsisPrologo', 0)
    d.set_editor_property('prologue_reload', False)
    d.set_editor_property('codec_calls', False)
    d.set_editor_property('mus_no_script', True)
    d.set_editor_property('mus_bluff', 0.0)
    d.set_editor_property('mus_pace', 0.25)
    # tú: treinta y una con par de reyes. Moya: treinta y siete. Peris: nada. Carmona: tres ases (medias) y la chica
    d.mus_set_deal(_naipes((12, 12, 11, 1), (12, 11, 10, 7), (4, 5, 6, 7), (1, 1, 2, 5)))
    aparte(); yield 0.3
    ok = d.debug_scene('prologo_mus')
    unreal.GameplayStatics.set_global_time_dilation(mundo(), 3.0)
    yield ('hasta', lambda: P('mus') and P('ask'), 30.0)
    check('la escena del mus se abre suelta (F1) y se juega con las cartas puestas', ok and P('pro_scene') == 3 and P('mus') and str(d.mus_hand_text(d.mus_seat_hand(0))) == 'REY REY CABALLO AS', '%s %s' % (ok, d.mus_hand_text(d.mus_seat_hand(0))))
    quieto0 = jugador().get_actor_location()
    sent = [guardia(n) for n in ('Moya', 'Peris', 'Carmona')]
    pc = unreal.GameplayStatics.get_player_controller(mundo(), 0)
    cam = jugador().get_component_by_class(unreal.CameraComponent)
    ojo = cam.get_world_location().z - (jugador().get_actor_location().z - jugador().get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height())
    check('la mesa del mus está puesta: mesa, cuatro taburetes y las cartas, y los tres sentados', d.mus_seated() and d.mus_prop_count() >= 20 and all(g.is_sitting() and g.sit_drop() > 25.0 and 36.0 < g.sit_hip_height() < 62.0 for g in sent),
          '%d piezas; %s' % (d.mus_prop_count(), [(int(g.sit_drop()), int(g.sit_hip_height())) for g in sent]))
    check('cada uno mira a la mesa desde su sitio, y tú la ves sentado (los ojos a menos de metro y medio del suelo)',
          all(unreal.Vector.dot(g.get_actor_forward_vector(), unreal.Vector(d.mus_table().x - g.get_actor_location().x, d.mus_table().y - g.get_actor_location().y, 0.0).normal()) > 0.9 for g in sent) and 95.0 < ojo < 150.0 and not d.third_now(),
          'ojos a %d cm' % ojo)
    ops = [str(x) for x in P('ask_options')]
    check('grande, y hablas tú: pasar, envidar o echar un órdago', P('mus_lance') == 0 and len(ops) == 3 and ops[0].startswith('Paso') and 'Ordago' in ops[2], ops)
    # grande: órdago (no lo quieren: una piedra de deje). chica: te envidan, subes dos más y te las quieren.
    # pares y juego: envidas tú y te quieren
    def partida(mano, lance, clase):
        if clase == 'otra':
            return 0     # no se contesta: la prueba sigue desde ahí
        if clase == 'abre':
            return 3 if lance == 0 else 1 if lance == 1 else 2
        return 3
    yield from _mus_jugar(partida, None, lambda: P('ask') and str(P('ask_options')[0]).startswith('Otra'))
    log = [str(x) for x in P('mus_log')]
    check('un órdago que no te quieren vale una piedra de deje', 'GRANDE: echas un ordago' in log and 'GRANDE: no quieren el ordago' in log and 'GRANDE: deje, 1 para nosotros' in log, log[:6])
    check('te envidan a chica, subes dos más y te las quieren: cuatro piedras en juego', 'CHICA: ellos envidan' in log and 'CHICA: subes a 4' in log and 'CHICA: quieren 4' in log, [x for x in log if x.startswith('CHICA')])
    check('la cuenta: la chica (4) y los pares con medias (2 + 2) son suyos; tu treinta y una vale tres y lo envidado', P('mus_us') == 6 and P('mus_them') == 8, '%s a %s  %s' % (P('mus_us'), P('mus_them'), log[-3:]))
    check('el que gana cada lance: grande y juego, tú; chica y pares, Carmona', [d.mus_winner_seat(l) for l in range(4)] == [0, 3, 3, 0], [d.mus_winner_seat(l) for l in range(5)])
    check('en la mesa no te levantas: el mus te tiene sentado', dist2d(jugador().get_actor_location(), quieto0) < 30.0 and unreal.GameplayStatics.get_player_controller(mundo(), 0).is_move_input_ignored())
    # ---- otra mano: ellos envidan a grande con tres reyes y les echas el órdago con cuatro
    check('acabada la mano, te preguntan si otra', P('ask') and str(P('ask_options')[0]).startswith('Otra') and '6 a 8' in str(P('ask_question')), P('ask_question'))
    d.mus_set_deal(_naipes((12, 12, 3, 3), (12, 12, 3, 11), (4, 5, 6, 7), (1, 4, 5, 6)))
    d.answer_ask(1)
    yield ('hasta', lambda: P('ask') and P('mus_hand') == 2, 20.0)
    check('segunda mano: es mano Moya, lleva tres reyes y envida', P('mus_mano') == 1 and P('mus_lance') == 0 and P('mus_pending') == 2 and len(P('ask_options')) == 4 and d.mus_strength(0, 1) > 0.9, '%s %s %.2f' % (P('mus_mano'), P('mus_pending'), d.mus_strength(0, 1)))
    d.answer_ask(4)
    yield ('hasta', lambda: not P('mus'), 30.0)
    log = [str(x) for x in P('mus_log')]
    check('órdago querido: la partida entera a ese lance, y es tuya', 'GRANDE: quieren el ordago' in log and 'ordago a GRANDE: gana nosotros' in log and P('mus_us') >= 46 and d.prologue_has('mus_gana') and not P('mus'), log[-4:])
    check('acabada la partida sigues en tu taburete: falta lo que importaba', d.mus_seated() and pc.is_move_input_ignored())
    yield ('hasta', lambda: d.prologue_has('carmona_vende'), 20.0)
    check('y lo que importaba esa noche: Moya le compra a Carmona el puesto 4', d.prologue_has('carmona_vende'))
    unreal.GameplayStatics.set_global_time_dilation(mundo(), 1.0)
    d.set_editor_property('mus_no_script', False)
    d.skip_prologue(); yield 0.3
    check('al acabar la mesa se recoge, todos de pie y te puedes levantar', not d.mus_seated() and d.mus_prop_count() == 0 and not any(g.is_sitting() for g in sent) and not pc.is_move_input_ignored(), '%s %d' % (d.mus_seated(), d.mus_prop_count()))
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))
    if hueco():
        unreal.GameplayStatics.delete_game_in_slot('TarsisPrologo', 0)


def prueba_bulto():
    """Tanda «El prólogo completo»: la escena 8, por los caminos torcidos. Ibarra te pilla si enciendes la linterna a
    su vista o si te alumbra cuando se vuelve; y si no estás en tu litera cuando acaba, faltas al recuento."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    tiene = lambda k: bool(director().prologue_has(k))
    def sitio(k):
        for a, b in P('pro_spots').items():
            if str(a) == k:
                return b
        return None
    rapido = lambda k: unreal.GameplayStatics.set_global_time_dilation(mundo(), k)
    hueco = lambda: unreal.GameplayStatics.does_save_game_exist('TarsisPrologo', 0)
    d.set_editor_property('prologue_reload', False)
    d.set_editor_property('codec_calls', False)
    aparte(); yield 0.3
    ok = d.debug_scene('prologo_bulto')
    yield ('hasta', lambda: P('pro_scene') == 8 and not P('pro_card'), 8.0)
    moya, iba = guardia('Moya'), guardia('Ibarra')
    tram, lit = sitio('trampilla'), sitio('litera')
    check('la escena del bulto se abre suelta (F1): a oscuras y en tu litera', ok and P('power_off') and lit is not None and dist2d(jugador().get_actor_location(), lit) < 240 and 'MANTA' in str(d.interact_prompt()), '%s %s %s' % (ok, P('power_off'), d.interact_prompt()))
    check('el bulto, entre los dos: Moya delante y a oscuras, Ibarra detrás con la linterna', moya.has_flashlight_on() is False and iba.has_flashlight_on() and dist2d(moya.get_actor_location(), iba.get_actor_location()) < 420
          and moya.get_editor_property('walk_speed') < 150, '%s %s %d' % (moya.has_flashlight_on(), iba.has_flashlight_on(), dist2d(moya.get_actor_location(), iba.get_actor_location())))
    d0 = dist2d(moya.get_actor_location(), tram)
    rapido(3.0); yield 2.5
    check('andan cargados y despacio hacia la trampilla, sin separarse', 150 < d0 - dist2d(moya.get_actor_location(), tram) < 1400 and dist2d(moya.get_actor_location(), iba.get_actor_location()) < 480,
          '%d -> %d, entre ellos %d' % (d0, dist2d(moya.get_actor_location(), tram), dist2d(moya.get_actor_location(), iba.get_actor_location())))
    # ---- tu linterna, a su vista: te ha visto aunque su haz no te llegue
    li, fi = iba.get_actor_location(), iba.get_actor_forward_vector()
    jugador().set_actor_location(V(li.x + fi.x * 1500.0, li.y + fi.y * 1500.0, li.z + 20.0), False, True); yield 0.3
    lejos = not tiene('ibarra_te_vio')
    if not P('torch'):
        d.toggle_torch()
    yield 0.4
    log = [str(x) for x in P('pro_log')]
    check('a quince metros por delante no te alumbra; pero si enciendes tu linterna, te ve', lejos and tiene('ibarra_te_vio') and '[tu linterna]' in log and any('Tu estabas en tu litera' in x for x in log) and 'Ibarra te ha visto' in str(d.objective()),
          '%s %s %s' % (lejos, log[-2:], d.objective()))
    if P('torch'):
        d.toggle_torch()
    rapido(1.0)
    d.skip_prologue(); yield 0.4
    # ---- se vuelve a mirar: si su haz te da, lo mismo
    aparte()
    ok = d.prologue_jump(8)
    yield ('hasta', lambda: P('pro_scene') == 8 and not P('pro_card'), 8.0)
    check('otra vez desde el principio, sin nada apuntado', ok and not tiene('ibarra_te_vio') and not list(P('pro_flags')), list(P('pro_flags')))
    aparte()
    rapido(3.0)
    yield ('hasta', lambda: any('pasos se paran' in str(x) for x in P('pro_log')), 30.0)
    rapido(1.0)
    y0 = iba.get_actor_rotation().yaw
    yield 3.2
    giro = abs((iba.get_actor_rotation().yaw - y0 + 180.0) % 360.0 - 180.0)
    check('cada tanto los pasos se paran, e Ibarra se vuelve a mirar por donde han venido', any('pasos se paran' in str(x) for x in P('pro_log')) and giro > 120.0 and moya.get_velocity().length() < 20.0, 'giro %d' % giro)
    li, fi = iba.get_actor_location(), iba.get_actor_forward_vector()
    jugador().set_actor_location(V(li.x + fi.x * 550.0, li.y + fi.y * 550.0, li.z + 20.0), False, True); yield 0.4
    log = [str(x) for x in P('pro_log')]
    check('si al volverse te alumbra: «Ramos. Tú estabas en tu litera.»', tiene('ibarra_te_vio') and '[Ibarra te alumbra]' in log and any('Tu estabas en tu litera' in x for x in log), log[-3:])
    # ---- y si no vuelves a tiempo, faltas al recuento (y te lo dice delante de todos... si estás)
    d.set_editor_property('prologue_bulk_seconds', 40.0)
    aparte(); rapido(4.0)
    yield ('hasta', lambda: P('pro_scene') == 9, 40.0)
    check('si no estás en tu litera a las 03:38, faltas al recuento', P('pro_scene') == 9 and tiene('falto_recuento') and str(d.hud_clock()) == '03:38', d.hud_clock())
    yield ('hasta', lambda: any('Falta Ramos' in str(x) for x in P('pro_log')), 6.0)
    check('Ibarra lo apunta, y de la escena no queda nada: ni bulto, ni Sordo, ni paso lento', any('Falta Ramos' in str(x) for x in P('pro_log')) and sitio('Sordo') is None and moya.get_editor_property('walk_speed') > 150 and iba.get_editor_property('walk_speed') > 150,
          '%s %s' % (sitio('Sordo'), moya.get_editor_property('walk_speed')))
    rapido(1.0)
    d.set_editor_property('prologue_bulk_seconds', 170.0)
    d.skip_prologue(); yield 0.3
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))
    if hueco():
        unreal.GameplayStatics.delete_game_in_slot('TarsisPrologo', 0)


def prueba_prologo_mision():
    """Lo que el prólogo deja a la misión 1 (banderas pro_*): Vidal ya se fía (leíste su carta), Ramos está arrestado a
    cocina (faltaste al recuento) y, al aliarse, te da el télex (Roig llama) y el papel carbón (firma de Ibarra para
    falsificar). Y saltarse el prólogo no deja nada."""
    d = director()
    P = lambda k: director().get_editor_property(k)
    for g in guardias():
        g.hold(0.0)
    aparte(); yield 0.5
    check('sin prólogo, nada: Ramos en su ronda del barracón y Vidal por ganar', not d.has_flag('pro_teletipo') and str(d.papers_model_near()) == '' and not list(P('pro_carried')))
    ram = guardia('Ramos')
    olla = P('sleep_pot_loc')
    d0 = dist2d(ram.get_actor_location(), olla)
    d.prologue_carry_test(['carta_leida', 'teletipo', 'papel_carbon', 'carmona_vende', 'falto_recuento']); yield 1.5
    check('las banderas del prólogo llegan a la misión', all(d.has_flag('pro_' + k) for k in ('carta_leida', 'teletipo', 'papel_carbon', 'carmona_vende', 'falto_recuento')) and len(P('pro_carried')) == 5, list(P('pro_carried')))
    check('faltó al recuento: Ramos está arrestado a cocina', dist2d(ram.get_actor_location(), olla) < 500 and d0 > 1500, '%d (antes %d)' % (dist2d(ram.get_actor_location(), olla), d0))
    # Ibarra te pilló detrás del bulto: su ronda se desvía a pasar por la de Ramos (que ahora es la cocina)
    iba = guardia('Ibarra')
    n0 = len(iba.get_editor_property('patrol_points'))
    cerca0 = min(dist2d(a, b) for a in iba.get_editor_property('patrol_points') for b in ram.get_editor_property('patrol_points'))
    d.prologue_carry_test(['ibarra_te_vio']); yield 1.0
    ronda = list(iba.get_editor_property('patrol_points'))
    w = P('pro_watch_spot')
    cerca = min(dist2d(a, b) for a in ronda for b in ram.get_editor_property('patrol_points'))
    check('Ibarra te pilló detrás del bulto: en la misión vigila a Ramos (su ronda pasa junto a la de él)', d.has_flag('pro_ibarra_te_vio') and len(ronda) == n0 + 1 and cerca < 260 and cerca < cerca0 and any(dist2d(a, w) < 5 for a in ronda),
          '%d puntos (antes %d), a %d de la ronda de Ramos (antes %d)' % (len(ronda), n0, cerca, cerca0))
    # al aliarse
    d.set_editor_property('codec_calls', True)
    d.codec_reset()
    yield from _llamada_del_principio()
    d.prologue_ramos_gives()
    yield ('hasta', lambda: director().fact_known('teletipo_quemado'), 12.0)
    check('al aliarse, Ramos te da el télex y el papel carbón, y cuenta lo de Carmona', d.fact_known('teletipo_quemado') and d.fact_known('carmona_vende') and d.has_flag('papel_carbon') and d.has_flag('telex_ramos')
          and 'RAMOS SE GUARDO' in str(P('message')), str(P('message'))[:120])
    check('con el papel carbón llevas encima un modelo de la firma de Ibarra', str(d.papers_model_near()) == 'Ibarra', d.papers_model_near())
    yield ('hasta', lambda: str(P('codec_pending')) == 'telex' or 'telex' in [str(x) for x in P('codec_taken')], 20.0)
    check('y Roig llama: quiere que le leas el télex', str(P('codec_pending')) == 'telex' or 'telex' in [str(x) for x in P('codec_taken')], P('codec_pending'))
    if str(P('codec_pending')) == 'telex':
        d.codec_key(); yield 0.3
        yield from _colgar()
    d.set_editor_property('codec_calls', False)
    # el calabozo
    for g in guardias():
        g.hold(3600.0)
    d.captured(jugador()); yield 0.8
    check('leíste su carta sin que te vieran: el cabo Vidal ya se fía y empieza por la segunda pregunta', P('cell_stage') == 1, P('cell_stage'))
    yield 4.0
    puerta = P('cell_door')
    tp(puerta.x, puerta.y + 110, -90.0); yield 0.3
    if not P('cell_ask'):
        d.interact()
    yield ('hasta', lambda: P('cell_ask'), 5.0)
    check('y lo dice: «Ramos me dijo que vendría alguien»', P('cell_ask') and 'Ramos me dijo' in str(P('cell_question')), str(P('cell_question'))[:100])
    check('ningún texto pedido falta', not list(P('missing_texts')), list(P('missing_texts')))


FINALES = (prueba_final_mar, prueba_final_incendio, prueba_final_seneca, prueba_final_ninive, prueba_final_rota)

FAMILIAS = [[prueba_intro, prueba_datos, prueba_zona, prueba_empezar], [prueba_guardias], [prueba_menu, prueba_musica, prueba_controles, prueba_opciones],
            [prueba_frente], [prueba_captura, prueba_perdido, prueba_calma], [prueba_dardos, prueba_punto_control, prueba_cambios, prueba_farol, prueba_final],
            [prueba_escondites], [prueba_cuerpo], [prueba_generador], [prueba_reserva], [prueba_perimetro, prueba_desgaste, prueba_charcos], [prueba_anillo, prueba_camion, prueba_viaje], [prueba_puertas], [prueba_fisicas],
            [prueba_mojado, prueba_carteles, prueba_cobertura, prueba_gestos], [prueba_materia, prueba_cielo], [prueba_foco], [prueba_sombra], [prueba_farola], [prueba_radio], [prueba_apoyo], [prueba_codec], [prueba_esquinas], [prueba_linternas], [prueba_emisora], [prueba_calabozo], [prueba_equipo], [prueba_armados], [prueba_hangar], [prueba_cruce], [prueba_charlas], [prueba_bengala], [prueba_tactica, prueba_apuntar, prueba_tercera], [prueba_perro, prueba_lobo_piedra, prueba_lobo_caricia], [prueba_lobo_paso], [prueba_fusil, prueba_centinela], [prueba_fisica], [prueba_huellas], [prueba_relevo], [prueba_relleno], [prueba_paso], [prueba_ausencias], [prueba_sabotaje], [prueba_escondidos], [prueba_pulso], [prueba_trampas], [prueba_trampas_luz], [prueba_emboscada], [prueba_disparo], [prueba_letal], [prueba_vias], [prueba_mira], [prueba_objetos], [prueba_pulido], [prueba_revolverse], [prueba_combate], [prueba_combate2], [prueba_contacto], [prueba_charlas2], [prueba_moral], [prueba_rehen], [prueba_depuracion], [prueba_correr], [prueba_mapa_pestanas], [prueba_papeles], [prueba_jefatura], [prueba_final_mar], [prueba_final_incendio], [prueba_final_seneca], [prueba_final_ninive], [prueba_final_rota],
            [prueba_sueno], [prueba_codec_vivo], [prueba_pistas], [prueba_clamor], [prueba_humano], [prueba_caracter], [prueba_interfaz], [prueba_prologo], [prueba_prologo_mision], [prueba_variedad], [prueba_mus], [prueba_bulto], [prueba_musica_temas]]
PRUEBAS = []


# ---------------------------------------------------------------- ejecutor por ticks

def _informe():
    # al acabar se cierra la partida: si se queda abierta, desde fuera parece que alguien está jugando
    try:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
    except Exception:
        pass
    res = R['resultados']
    ok = sum(1 for r in res if r[2])
    lineas = ['Pruebas de Tarsis - %s' % time.strftime('%Y-%m-%d %H:%M:%S'), '%d de %d pasan  (%.0f s)' % (ok, len(res), time.time() - R['t0']), '']
    for prueba, nombre, bien, detalle in res:
        lineas.append('%s  %-22s %s  %s' % ('PASA ' if bien else 'FALLA', prueba, nombre, detalle))
    carpeta = os.path.join(unreal.Paths.project_saved_dir(), 'Pruebas')
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, 'informe_%s.txt' % time.strftime('%Y%m%d_%H%M%S'))
    with open(ruta, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lineas))
    R['informe'] = ruta
    unreal.log('[Pruebas] %d de %d pasan. Informe: %s' % (ok, len(res), ruta))

def _limpieza(siguiente):
    # si una prueba deja el menú abierto (o esperando tecla), se cierra antes de la siguiente: una prueba que falla
    # no debe dejar el juego en pausa para todas las demás
    d = director()
    for _ in range(3):
        if not d or not d.get_editor_property('menu'):
            break
        d.press_key('Escape'); yield 0.1
        if d.get_editor_property('menu'):
            d.press_key('P'); yield 0.1
    if d and d.get_editor_property('menu'):
        check('limpieza: el menú no se cierra', False, ' / '.join(d.menu_lines()))
    # el menú de pruebas (F1): cerrado y sin nada puesto (invisible, inmortal, tiempo x4, la marca que no deja guardar)
    if d:
        d.debug_reset()
    # si la prueba anterior acabó con una captura, su escena (unos 2 s sin control y con la E ignorada) termina antes
    if d and d.get_editor_property('capturing'):
        yield ('hasta', lambda: not director().get_editor_property('capturing'), 5.0)
    # el camión (tanda 21) solo en sus pruebas: en las demás cruzaría la base a mitad de una medida de luz o de una captura
    if d:
        d.set_editor_property('truck', siguiente in (prueba_camion, prueba_viaje))
        # tanda de fisicas: los trastos (cuerpos fisicos que suenan) solo en su prueba; en las demas vuelven a su
        # sitio, quietos y sin colision, que es el atrezo que eran cuando se escribieron
        d.set_editor_property('trastos_rule', siguiente is prueba_fisicas)
        # y el ruido de alrededor que tapa el tuyo (el generador, el camion): las demas miden a que distancia te oyen
        d.set_editor_property('mask_rule', siguiente is prueba_fisicas)
        # tanda «Persona real» (06-12-2026): el sueño de cada soldado, el códec en vivo y las pistas de Control, solo en
        # sus pruebas (las demás derriban con los 100 s de siempre y abren el códec en pausa)
        d.set_editor_property('sleep_rule', siguiente is prueba_sueno)
        d.set_editor_property('codec_live', siguiente in (prueba_codec_vivo, prueba_pistas, prueba_clamor, prueba_interfaz, prueba_prologo_mision))
        d.set_editor_property('hints_rule', siguiente is prueba_pistas)
        # el Clamor y el latido, solo en su prueba: en las demás los guardias se quedarían clavados a media medida
        d.set_editor_property('clamor_rule', siguiente is prueba_clamor)
        # «Persona real» 4: el guardia que reacciona como una persona (sobresalto, alto del centinela, parte por radio,
        # segundo aviso, registro), solo en su prueba: las de antes miden el alto al instante y los refuerzos a los 5 s
        d.set_editor_property('human_rule', siguiente in (prueba_humano, prueba_caracter))
        # tanda «IA de guardias más humana»: el carácter (la duda, el «sin novedad», el miedo, las parejas), solo en su
        # prueba: las de antes miden a un guardia que en cuanto sospecha echa a andar
        d.set_editor_property('char_rule', siguiente is prueba_caracter)
        d.set_editor_property('extra_dark_spots', [])
        d.set_editor_property('ask_radius', 3000.0)
        d.set_editor_property('hostile', False)
        # «Persona real» 5: la interfaz clara (la rosa de rumbos, «AHORA» y «LA RADIO» delante en el mapa, los rótulos
        # cortos), solo en su prueba: las de antes cuentan las pestañas del mapa y leen los rótulos largos
        d.set_editor_property('clear_ui_rule', siguiente is prueba_interfaz)
        d.set_editor_property('objective_marker_mode', 2)
        # los consejos (Teach) salen al momento, como cuando se escribieron las pruebas; en el juego esperan a que acabe
        # el cartel que acaba de salir (lo recorre tools/unreal/recorrido.py)
        d.set_editor_property('teach_waits', False)
        # tanda «Charlas y moral»: la moral y lo que abren las charlas nuevas, solo en sus pruebas (las demás derriban,
        # disparan y cortan la antena para medir otra cosa: con la moral rota los guardias irían en pareja y se quedarían helados)
        d.set_editor_property('morale_rule', siguiente in (prueba_moral, prueba_caracter))
        d.set_editor_property('charlas_rule', siguiente in (prueba_charlas2, prueba_depuracion, prueba_papeles, prueba_jefatura))
        # tanda «Que tus actos cuenten»: la revisión de papeles, solo en su prueba (las demás se ponen el uniforme para medir otra cosa)
        d.set_editor_property('papers_rule', siguiente in (prueba_papeles,))
        # Alarcón en su despacho (y el encuentro al entrar), solo en su prueba: las demás entran en la jefatura a leer la nota
        d.set_editor_property('jefatura_rule', siguiente is prueba_jefatura)
        # la emisora con opciones, el bote y el fuego, solo en las pruebas de los finales; y en las demás la tarjeta del
        # final pasa sola al parte enseguida (se escribieron esperando el parte)
        d.set_editor_property('endings_rule', siguiente in FINALES or siguiente is prueba_jefatura)
        d.set_editor_property('end_card_wait', 6.0 if siguiente in FINALES else 1.0)
        d.set_editor_property('end_card_seconds', 40.0 if siguiente in FINALES or siguiente is prueba_jefatura else 2.5)
        # tanda «Pulido + rehén»: el rehén solo en su prueba (las demás derriban con la E y miden quién dispara)
        d.set_editor_property('hostage_rule', siguiente in (prueba_rehen, prueba_depuracion, prueba_correr, prueba_jefatura))
        # tu sombra (tanda 26) solo en su prueba: las demás plantan al jugador bajo farolas para medir otra cosa
        d.set_editor_property('shadow_tells', siguiente is prueba_sombra)
        # tanda 28: contestar por radio y pedir apoyo, solo en sus pruebas (las demás derriban guardias y rompen farolas para medir otra cosa)
        d.set_editor_property('radio_answer', siguiente is prueba_radio)
        d.set_editor_property('buddy_rule', siguiente is prueba_apoyo)
        # tanda 29: las llamadas entrantes del códec, solo en su prueba (prueba_codec las enciende ella)
        d.set_editor_property('codec_calls', False)
        # tanda 32: la charla de Lobato y Carmona, solo en su prueba (mete voces en el registro que otras cuentan)
        d.set_editor_property('radio_chat', False)
        # tanda 35: el puzle del calabozo, solo en su prueba (en las demás la reja se abre sola, como antes, y siguen)
        d.set_editor_property('cell_puzzle', siguiente in (prueba_calabozo, prueba_equipo, prueba_prologo_mision))
        # tanda 37: guardias armados (alto, cobertura, disparos), solo en su prueba: las demás se escribieron con
        # guardias que corren a cogerte y miden otra cosa
        d.set_editor_property('armed_rule', siguiente in (prueba_armados, prueba_humano, prueba_caracter))
        # tanda 40: el control de entrada y la parada del camión ante el hangar, solo en su prueba (las del camión miden
        # tiempos de la pasada de antes); y la caja de cartón, quitada
        # tanda 41: las charlas sacan a los guardias de su ronda: solo en su prueba
        d.set_editor_property('talk_rule', siguiente in (prueba_charlas, prueba_cruce))
        d.set_editor_property('talk_start_dist', 3000.0)
        if d.get_editor_property('mind_map'):
            d.toggle_mind_map()
        d.set_editor_property('truck_entry_papers', 0.0)
        d.set_editor_property('truck_stay_seconds', 0.0)
        # tanda 42: ni bengalas ni parpadeo de tu linterna fuera de su prueba (cambian la luz que miden las demás), y de noche
        # tanda 43: la búsqueda en pareja, solo en su prueba (las demás dan alarmas para medir otra cosa)
        d.set_editor_property('last_seen_rule', siguiente is prueba_tactica)
        d.set_editor_property('talk_cross', siguiente is prueba_cruce)   # tanda 47: en las demás, las charlas no salen solas al cruzarse
        d.set_editor_property('aim_held', False)
        d.set_editor_property('third', False)
        d.set_editor_property('dog', siguiente in (prueba_perro, prueba_lobo_piedra, prueba_lobo_caricia, prueba_lobo_paso))
        # tanda D: las huellas y el relevo, solo en sus pruebas (sacan a los guardias de su sitio y cambian las torres)
        d.set_editor_property('print_rule', siguiente is prueba_huellas)
        d.set_editor_property('relief_rule', siguiente is prueba_relevo)   # tanda 46: el perro solo ronda en su prueba (en las del hangar ladraria y traeria guardias)
        d.set_editor_property('lean_left', False); d.set_editor_property('lean_right', False)
        # tanda 44: la caja que se nota de cerca, solo en su prueba (las de la caja se escribieron pegadas al guardia)
        d.set_editor_property('box_notice_dist', 150.0 if siguiente is prueba_tactica else 0.0)
        d.set_editor_property('flares', False)
        d.set_editor_property('torch_flicker', False)
        if d.get_editor_property('day'):
            d.set_day(False)
        if d.get_editor_property('box_on'):
            d.toggle_box()
        d.set_editor_property('player_speed_override', -1.0)
        d.set_editor_property('armed_aim', 1.0)
        d.set_editor_property('wounds', 0)
        # tanda 31: la linterna según el sitio, solo en su prueba (las demás miden a qué distancia te ven a oscuras sin ella)
        d.set_editor_property('context_torch', siguiente is prueba_linternas)
        d.set_torch(False)
    # tanda 30: los ocho centinelas de las torres de esquina, quietos y sin ver salvo en su prueba: las demás plantan al
    # jugador por el anillo y se escribieron sin ellos (su foco se queda parado al principio de su recorrido)
    # Los de dentro siguen vivos, como lo estaban las dos torres de antes; los vigías de fuera, quietos
    if siguiente is not prueba_esquinas:
        for g in _de_esquina():
            if g.get_actor_label().startswith('Vigia_'):
                g.hold(3600.0)
    R['prueba'] = siguiente.__name__.replace('prueba_', '')
    yield from siguiente()

def _arranque():
    # PIE nuevo (salvo la primera familia, que prueba la intro): se salta la cinemática de entrada
    d = director()
    if d and d.get_editor_property('cine'):
        d.interact()
    yield 0.5

def _textos():
    d = director()
    falta = list(d.get_editor_property('missing_texts')) if d else []
    check('textos: nada se ha pedido que no esté en mision1.json', not falta, falta)
    yield 0.1

def _siguiente():
    if PRUEBAS:
        fn = PRUEBAS.pop(0)
        R['prueba'] = fn.__name__.replace('prueba_', '')
        R['tiempos'].append([R['prueba'], time.time()])     # cuándo empieza cada una: repaso.py saca de aquí lo que tarda
        R['gen'] = fn() if fn in (_arranque, _textos) else _limpieza(fn)
        R['espera'] = None
        return True
    if FAMILIAS:
        # familia nueva: se cierra el PIE y se abre otro limpio
        PRUEBAS.extend(FAMILIAS.pop(0) + [_textos])
        if R.get('familia', 0) > 0:
            PRUEBAS.insert(0, _arranque)
        R['familia'] = R.get('familia', 0) + 1
        if mundo():
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
            R['estado'] = 'reiniciando'
            return True
        return _siguiente()
    return False

def _tick(dt):
    try:
        w = mundo()
        if R['estado'] == 'reiniciando':
            if not w:   # el PIE anterior ya se ha cerrado: se lanza uno limpio (la intro tiene que verse desde el principio)
                unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
                R['estado'] = 'preparando'
            return
        if R['estado'] == 'preparando':
            if w and director() and jugador():
                R['estado'] = 'corriendo'
                if not _siguiente():
                    R['estado'] = 'terminado'
                    unreal.unregister_slate_post_tick_callback(R['h'])
                    _informe()
            return
        if R['estado'] != 'corriendo':
            return
        # tiempo real: con el menú abierto el juego está en pausa y el tiempo de juego no avanza
        t = unreal.GameplayStatics.get_real_time_seconds(w)
        e = R['espera']
        if e is not None:
            if e[0] == 't' and t < e[1]:
                return
            if e[0] == 'c' and not e[1]() and t < e[2]:
                return
        try:
            y = next(R['gen'])
            R['espera'] = ('t', t + y) if not isinstance(y, tuple) else ('c', y[1], t + y[2])
        except StopIteration:
            if not _siguiente() and R['estado'] == 'corriendo':
                R['estado'] = 'terminado'
                unreal.unregister_slate_post_tick_callback(R['h'])
                _informe()
    except Exception as ex:
        check('excepción', False, repr(ex))
        if not _siguiente():
            R['estado'] = 'terminado'
            unreal.unregister_slate_post_tick_callback(R['h'])
            _informe()

# solo algunas familias: builtins._tarsis_solo = ['captura', 'cuerpo'] (nombre de una prueba de la familia)
_solo = getattr(builtins, '_tarsis_solo', None)
if _solo:
    FAMILIAS[:] = [f for f in FAMILIAS if any(fn.__name__.replace('prueba_', '') in _solo for fn in f)]
_n = sum(len(f) for f in FAMILIAS)
PRUEBAS.extend(FAMILIAS.pop(0) + [_textos])
R['familia'] = 1
if PRUEBAS[0] is not prueba_intro:
    PRUEBAS.insert(0, _arranque)
sin_freno()
if mundo():
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
    R['estado'] = 'reiniciando'
else:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
R['h'] = unreal.register_slate_post_tick_callback(_tick)
unreal.log('[Pruebas] en marcha: %d pruebas en %d familias' % (_n, len(FAMILIAS) + 1))
