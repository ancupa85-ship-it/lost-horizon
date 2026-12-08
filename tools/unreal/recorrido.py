"""Recorrido de la misión 1 de principio a cada final, con el juego como lo juega Andres.

La batería (pruebas.py) prueba cada mecánica por separado y apaga las demás; aquí va al revés: TODAS las reglas puestas
como en el nivel (códec, charlas, relevos, bengalas, papeles, Alarcón en su mesa, finales...) y una ruta de verdad desde
fuera del muro norte hasta la tarjeta del final y el parte. Sirve para encontrar lo que solo falla cuando todo va junto:
objetivos que no cambian, avisos que no salen, textos que no encajan, puertas que no dejan pasar, puntos de control.

Cada ruta es un PIE limpio. El jugador se mueve con saltos entre sitios y ANDANDO en los pasos estrechos (la brecha, las
puertas, el archivo, el control), y usa la E, las cifras y el clic como un jugador. Va en modo «invisible» del menú de
pruebas (no te ven ni te oyen) para que la ruta no dependa de por dónde pasa cada guardia: el sigilo ya lo prueba la
batería. Las rutas marcadas «a la vista» lo apagan donde hace falta (la captura).

Uso (en el editor, sin PIE; desde fuera: py tools/unreal/remoto/guion.py _recorrido 900 tools/unreal/recorrido.py --set _recorrido_rutas=["rota"]):
    builtins._recorrido_rutas = ['rota', 'ninive', ...]   (sin poner nada, todas)
Deja en builtins._recorrido el estado, los pasos y los fallos, y en Saved/Pruebas/recorrido_<ruta>.txt la crónica de
cada ruta: en cada paso, el objetivo, el aviso de la E, el cartel, lo que se oye y si pasó lo que tenía que pasar.
"""
import builtins, json, math, os, time
import unreal

V = unreal.Vector
ST = {'estado': 'arrancando', 'paso': '', 'ruta': '', 'pasos': [], 'fallos': [], 'gen': None, 'espera': 0.0, 'h': None, 'resumen': []}
builtins._recorrido = ST
PEDIDAS = getattr(builtins, '_recorrido_rutas', None)
PARAR_EN_FALLO = bool(getattr(builtins, '_recorrido_parar', False))
try:
    ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
except NameError:
    ROOT = os.path.join('C:' + os.sep, 'LostHorizon', 'lh-gasp')
MISION = json.load(open(os.path.join(ROOT, 'assets', 'unreal', 'mision1.json'), encoding='utf-8'))
PUNTOS = {q['id']: q for q in MISION['puntos']}
T = 200.0


# ---------------------------------------------------------------- acceso al juego

def mundo():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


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


def P(k):
    return director().get_editor_property(k)


def estado(g):
    return str(g.get_editor_property('state')).split('.')[-1].split(':')[0]


def d2(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def pos():
    return jugador().get_actor_location()


def punto(i):
    q = PUNTOS[i]
    if 'pos' in q:
        return V(q['pos'][0], q['pos'][1], 0.0)
    return V((q['celda'][0] + 0.5) * T, (q['celda'][1] + 0.5) * T, 0.0)


def celda(c, r):
    return V((c + 0.5) * T, (r + 0.5) * T, 0.0)


def treal():
    return unreal.GameplayStatics.get_real_time_seconds(mundo())


def tjuego():
    return unreal.GameplayStatics.get_time_seconds(mundo())


def espera(seg):
    """Segundos de reloj (con el códec o el menú abiertos el juego está en pausa y su tiempo no corre)."""
    t0 = treal()
    while treal() - t0 < seg:
        yield 0.03


def hasta(fn, tmax):
    t0 = treal()
    while treal() - t0 < tmax:
        try:
            if fn():
                return True
        except Exception:
            pass
        yield 0.05
    return False


# ---------------------------------------------------------------- la crónica

def limpio(s):
    return ' / '.join(x.strip() for x in str(s).split('\n') if x.strip())


def foto_estado():
    d = director()
    out = {}
    l = pos()
    for k, fn in (('objetivo', lambda: limpio(d.objective())), ('secundario', lambda: limpio(d.side_objective())), ('aviso', lambda: limpio(d.interact_prompt())),
                  ('cartel', lambda: limpio(P('message')) if P('message_t') > 0.0 else ''), ('radio', lambda: limpio(P('radio')) if P('radio_t') > 0.0 else ''),
                  ('voz', voz), ('consejo', lambda: limpio(P('hint'))), ('base', lambda: int(d.base_state())),
                  ('pos', lambda: [int(l.x), int(l.y), int(l.z)]), ('hora', lambda: str(d.hud_clock()))):
        try:
            out[k] = fn()
        except Exception as ex:
            out[k] = 'ERROR %r' % ex
    return out


_VOZ = {'n': 0}


def voz():
    """Lo último que se ha dicho en voz (con su subtítulo) desde la última vez que se miró."""
    try:
        log = [str(x) for x in P('subtitle_log')]
    except Exception:
        return ''
    nuevo = log[_VOZ['n']:]
    _VOZ['n'] = len(log)
    return ' || '.join(limpio(x) for x in nuevo[-4:])


def paso(titulo, ok=True, detalle=''):
    """Apunta un paso de la ruta: lo que el jugador tiene delante en ese momento, y si pasó lo que tenía que pasar."""
    e = foto_estado()
    e.update({'ruta': ST['ruta'], 'titulo': titulo, 'ok': bool(ok), 'detalle': str(detalle)[:400]})
    ST['pasos'].append(e)
    ST['paso'] = '%s: %s' % (ST['ruta'], titulo)
    if not ok:
        ST['fallos'].append('%s | %s | %s' % (ST['ruta'], titulo, str(detalle)[:300]))
    unreal.log('[Recorrido] %s %s / %s  %s' % ('BIEN ' if ok else 'FALLA', ST['ruta'], titulo, str(detalle)[:200]))
    return bool(ok)


def nota(texto):
    ST['pasos'].append({'ruta': ST['ruta'], 'titulo': '· ' + texto, 'ok': True, 'detalle': '', 'nota': True})


class Abortar(Exception):
    pass


def exige(titulo, ok, detalle=''):
    if not paso(titulo, ok, detalle):
        raise Abortar(titulo)


# ---------------------------------------------------------------- moverse

def suelo(x, y, z0=260.0):
    """Altura del suelo en (x, y): primero desde poco por encima (bajo los tejados) y si no, desde el cielo."""
    for z in (z0, 6000.0):
        h = unreal.SystemLibrary.line_trace_single(mundo(), V(x, y, z), V(x, y, -400.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False,
                                                   [jugador()] + list(guardias()), unreal.DrawDebugTrace.NONE, True)
        if h:
            t = h.to_tuple()
            if not t[1]:      # no empieza dentro de algo
                return t[4].z
    return 0.0


def salto(x, y, yaw=None):
    """Se pone en (x, y), en el suelo. Si no cabe, prueba alrededor. Devuelve si lo ha conseguido."""
    p = jugador()
    pc = unreal.GameplayStatics.get_player_controller(mundo(), 0)
    rot = unreal.Rotator(0.0, 0.0, yaw if yaw is not None else pc.get_control_rotation().yaw)
    cap = p.get_component_by_class(unreal.CapsuleComponent)
    hh = cap.get_scaled_capsule_half_height()
    for r in (0.0, 45.0, 90.0, 140.0):
        for k in range(8 if r > 0 else 1):
            a = k * math.pi / 4.0
            qx, qy = x + r * math.cos(a), y + r * math.sin(a)
            z = suelo(qx, qy) + hh + 4.0
            if p.teleport(V(qx, qy, z), rot):
                p.get_component_by_class(unreal.CharacterMovementComponent).stop_movement_immediately()
                if yaw is not None:
                    pc.set_control_rotation(rot)
                return True
    p.set_actor_location(V(x, y, suelo(x, y) + hh + 30.0), False, True)
    return False


def mirar(pt):
    p = jugador()
    cam = p.get_component_by_class(unreal.CameraComponent).get_world_location()
    unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, pt))


def anda(x, y, tmax=12.0, cerca=55.0):
    """Anda de verdad hasta (x, y). Devuelve '' o el sitio en que se atasca."""
    p = jugador()
    t0 = treal(); ult, tu = p.get_actor_location(), t0
    esperas = 0
    while treal() - t0 < tmax:
        l = p.get_actor_location()
        dv = V(x - l.x, y - l.y, 0.0)
        if dv.length() < cerca:
            return ''
        p.add_movement_input(dv.normal(), 1.0, True)
        if treal() - tu > 2.0:
            if (l - ult).length() < 12.0:
                # si lo que estorba es un guardia en su ronda (en modo invisible no te ve, pero ocupa la puerta), se le
                # deja pasar, como haría un jugador escondido, y se sigue
                cerca_g = [g for g in guardias() if d2(g.get_actor_location(), l) < 190.0 and estado(g) != 'DOWN']
                if cerca_g and esperas < 2:
                    esperas += 1
                    nota('un guardia (%s) ocupa el paso en (%d, %d): se espera a que siga su ronda' % (cerca_g[0].get_actor_label()[8:], l.x, l.y))
                    t1 = treal()
                    while treal() - t1 < 4.0:
                        yield 0.05
                    t0 += 6.0
                    ult, tu = p.get_actor_location(), treal()
                    continue
                if cerca_g:
                    # los dos quieren pasar por la misma puerta y, invisible, el no se aparta: se le rodea de un salto
                    nota('el guardia (%s) y tu os cruzais en la puerta: se le rodea (en modo invisible no se aparta)' % cerca_g[0].get_actor_label()[8:])
                    salto(x, y)
                    return ''
                return 'atascado en (%d, %d) yendo a (%d, %d)' % (l.x, l.y, x, y)
            ult, tu = l, treal()
        yield 0.0
    l = p.get_actor_location()
    return 'sin llegar: en (%d, %d) yendo a (%d, %d)' % (l.x, l.y, x, y)


def ruta(puntos, tmax=12.0):
    for k, q in enumerate(puntos):
        mal = yield from anda(q[0], q[1], tmax, 28.0 if k == len(puntos) - 1 else 55.0)   # al último punto se llega del todo
        if mal:
            return mal
    return ''


def junto_a(pt, d=115.0, mira_z=90.0):
    """Se pone a d cm del punto, del lado desde el que se ve (sin nada por medio), mirándolo."""
    for dd in (d, d * 0.75, d * 1.3):
        for k in range(12):
            a = k * math.pi / 6.0
            qx, qy = pt.x + dd * math.cos(a), pt.y + dd * math.sin(a)
            z = suelo(qx, qy)
            h = unreal.SystemLibrary.line_trace_single(mundo(), V(qx, qy, z + 120.0), V(pt.x, pt.y, z + 120.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False,
                                                       [jugador()] + list(guardias()), unreal.DrawDebugTrace.NONE, True)
            if h and d2(h.to_tuple()[4], pt) > 45.0:
                continue
            if abs(z - suelo(pt.x, pt.y)) > 60.0 and abs(z) > 60.0:
                continue
            yaw = math.degrees(math.atan2(pt.y - qy, pt.x - qx))
            if jugador().teleport(V(qx, qy, z + 100.0), unreal.Rotator(0.0, 0.0, yaw)):
                unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(unreal.Rotator(0.0, 0.0, yaw))
                jugador().get_component_by_class(unreal.CharacterMovementComponent).stop_movement_immediately()
                return True
    return salto(pt.x + d, pt.y)


def detras_de(g, d=95.0):
    l = g.get_actor_location(); f = g.get_actor_forward_vector()
    p = jugador()
    p.set_actor_location(V(l.x - f.x * d, l.y - f.y * d, max(l.z, 90.0)), False, True)
    mirar(V(l.x, l.y, l.z + 40.0))


def agachado():
    return bool(jugador().get_editor_property('is_crouched'))


def agachar(si=True):
    if agachado() != si:
        director().simulate_key('C')
    yield from espera(0.35)


# ---------------------------------------------------------------- hacer cosas como un jugador

def usar(titulo, quiero_en_aviso=None, fn_ok=None, tras=0.5, exigir=False):
    """Pulsa la E donde está. Apunta el aviso que había, y si después pasó lo que tenía que pasar (fn_ok)."""
    d = director()
    aviso = limpio(d.interact_prompt())
    bien_aviso = quiero_en_aviso is None or quiero_en_aviso.upper() in aviso.upper()
    d.interact()
    yield from espera(tras)
    bien = bien_aviso and (fn_ok is None or bool(fn_ok()))
    det = ('aviso: «%s»' % aviso) + ('' if bien_aviso else '  (esperaba «%s»)' % quiero_en_aviso)
    if exigir:
        exige(titulo, bien, det)
    else:
        paso(titulo, bien, det)
    return bien


def coger(idp, titulo, quiero_en_aviso, bandera=None):
    """Va junto a un punto de la misión (mision1.json) y pulsa la E."""
    q = PUNTOS[idp]
    junto_a(punto(idp), min(115.0, q.get('radio', 150) * 0.7))
    yield from espera(0.5)
    b = bandera or q.get('pone')
    ok = yield from usar(titulo, quiero_en_aviso, (lambda: director().has_flag(b)) if b else None, 0.6)
    return ok


def _codec_vivo():
    try:
        return bool(P('codec_talk'))
    except Exception:
        return False


def _codec_leer():
    """Lee la conversación abierta adelantándola con la R: vale para el códec en vivo (no pausa) y para el de antes."""
    d = director()
    frases = []
    for _ in range(240):
        vivo = _codec_vivo()
        if not (vivo or P('codec')):
            break
        l = limpio(d.codec_line())
        if l and (not frases or frases[-1] != l):
            frases.append(l)
        if vivo:
            d.codec_key()        # la primera R acaba de escribir la frase; la segunda pasa a la siguiente
            yield from espera(0.06)
            if not _codec_vivo():
                break
            d.codec_key()
            yield from espera(0.1)
        else:
            d.codec_next()
            yield from espera(0.25)
    return frases


def codec_coger(titulo, tmax=14.0, quiero=None):
    """Si suena una llamada, la coge (R) y la lee entera; en vivo puede haber entrado ya sola. Apunta lo que dice."""
    d = director()
    ok = yield from hasta(lambda: str(P('codec_pending')) not in ('None', '') or _codec_vivo(), tmax)
    if not ok:
        paso(titulo, quiero is None, 'no ha sonado ninguna llamada en %.0f s' % tmax)
        return []
    conv = str(P('codec_pending'))
    if not _codec_vivo():
        d.codec_key()
        yield from espera(0.4)
    if conv in ('None', ''):
        tomadas = [str(x) for x in P('codec_taken')]
        conv = tomadas[-1] if tomadas else ''
    frases = yield from _codec_leer()
    paso(titulo, (quiero is None or quiero == conv) and len(frases) > 0, 'llamada «%s»: %s' % (conv, ' | '.join(frases)))
    return frases


def codec_llamar(opcion, titulo):
    """Abre la radio (R), elige frecuencia (1 Control, 2 Roig, 3 la voz) y lee lo que dicen."""
    d = director()
    for _ in range(4):           # lo que este sonando o hablando se atiende antes: con una llamada abierta no hay menu
        if str(P('codec_pending')) in ('None', '') and not _codec_vivo():
            break
        yield from codec_coger('(llamada en espera antes de llamar)')
        yield from espera(0.3)
    d.codec_key()
    yield from espera(0.3)
    menu = [limpio(x) for x in d.codec_menu_lines()]
    d.codec_call(opcion)
    yield from espera(0.4)
    frases = yield from _codec_leer()
    if P('codec_menu'):
        d.codec_key()
        yield from espera(0.2)
    paso(titulo, len(frases) > 0, 'menu: %s -> %s' % (menu, ' | '.join(frases)))
    return frases


def fantasma(si=True):
    """El modo «invisible» del menú de pruebas (F1, línea 7): no te ven ni oyen tus pasos. Se pone como lo pondría Andres."""
    d = director()
    if bool(P('debug_ghost')) == bool(si):
        return True
    if hasattr(d, 'debug_set_ghost'):
        d.debug_set_ghost(bool(si))
        yield from espera(0.1)
        return bool(P('debug_ghost')) == bool(si)
    d.simulate_key('F1')
    yield from espera(0.15)
    lineas = [str(x) for x in d.debug_lines()]
    i = next((k for k, x in enumerate(lineas) if 'INVISIBLE' in x), 6)
    for _ in range(i):
        d.simulate_key('Down')
        yield from espera(0.06)
    d.simulate_key('Enter')
    yield from espera(0.12)
    d.simulate_key('F1')
    yield from espera(0.25)
    ok = bool(P('debug_ghost')) == bool(si)
    if not ok:
        nota('no he podido cambiar el modo invisible por el panel F1: %s' % lineas)
    return ok


def reglas():
    """Las reglas del juego tal como están en el nivel (lo que juega Andres): se apuntan, no se tocan."""
    d = director()
    out = {}
    for k in ('codec_calls', 'radio_chat', 'cell_puzzle', 'armed_rule', 'talk_rule', 'talk_cross', 'relief_rule', 'print_rule', 'dog', 'flares', 'jefatura_rule',
              'endings_rule', 'papers_rule', 'hostage_rule', 'morale_rule', 'charlas_rule', 'shadow_tells', 'radio_answer', 'buddy_rule', 'last_seen_rule',
              'context_torch', 'truck', 'gear_rule', 'lethal', 'play_intro', 'difficulty', 'weather'):
        try:
            out[k] = d.get_editor_property(k)
        except Exception as ex:
            out[k] = 'sin propiedad'
    return out


# ---------------------------------------------------------------- tramos comunes

def arranque(saltar_intro=True):
    """El principio de la noche: la intro, el rótulo, las instrucciones, el primer objetivo y la llamada de Control."""
    d = director()
    ok = yield from hasta(lambda: director().get_editor_property('cine') or director().get_editor_property('mission_time') > 0.2, 10.0)
    cine = bool(P('cine'))
    try:
        rot = limpio(d.movie_caption())
    except Exception:
        rot = ''
    paso('arranca: la intro (video o sobrevuelo)', ok, 'en cinematica: %s; rotulo: «%s»; jugador oculto: %s' % (cine, rot, jugador().get_editor_property('hidden')))
    if cine and saltar_intro:
        d.interact()
        yield from espera(0.8)
    exige('la E salta la intro y salen las instrucciones', not P('cine') and 'TARSIS' in str(P('message')), limpio(P('message'))[:300])
    l = pos()
    paso('empiezas fuera del muro norte, frente a la brecha', d2(l, V(2100, -4200, 0)) < 150, 'en (%d, %d)' % (l.x, l.y))
    paso('primer objetivo: la llave de Ibarra', 'Ibarra' in str(d.objective()), d.objective())
    r = reglas()
    nota('reglas del nivel: ' + ', '.join('%s=%s' % (k, v) for k, v in r.items()))
    yield from codec_coger('Control llama al empezar (se coge con la R)', 12.0, 'inicio')
    yield from fantasma(True)
    yield from espera(0.3)


def cizalla_y_brecha():
    """Coge la cizalla en la obra y cruza la brecha andando, de pie."""
    yield from coger('cizalla', 'la cizalla, en la obra de la brecha', 'CIZALLA', 'obj_cizalla')
    salto(2100, -2500, 90.0)
    yield from espera(0.3)
    mal = yield from ruta([(2100, -2150), (2100, -1700), (2100, -1300)])
    paso('se cruza la brecha andando y de pie', not mal and not agachado(), mal or 'dentro del anillo norte')


def llave_de_ibarra():
    """Ibarra en su ronda: por la espalda, la E lo derriba; la E otra vez le quita la llave. Punto de control."""
    d = director()
    ib = guardia('Ibarra')
    exige('Ibarra esta en la base', ib is not None)
    l = ib.get_actor_location()
    nota('Ibarra anda por (%d, %d), estado %s' % (l.x, l.y, estado(ib)))
    yield from agachar(True)
    # a su espalda hasta que la E ofrezca derribarlo: si esta girando en una esquina de la ronda, «detras» cambia de
    # un fotograma a otro y la E ofrece empujarlo (de frente); se espera a que eche a andar, como haria cualquiera
    aviso = ''
    for k in range(160):
        detras_de(ib, 95.0)
        yield 0.05
        aviso = limpio(d.interact_prompt())
        if k >= 11 and 'DERRIBAR' in aviso.upper():
            break
    d.simulate_key('E')
    yield from espera(0.4)
    ok = yield from hasta(lambda: estado(guardia('Ibarra')) == 'DOWN', 8.0)
    paso('por la espalda, la E derriba a Ibarra', ok and 'DERRIBAR' in aviso.upper(), 'aviso: «%s»; estado: %s' % (aviso, estado(ib)))
    yield from hasta(lambda: not director().takedown_scene_playing(), 6.0)
    yield from espera(0.6)
    yield from agachar(False)
    l = ib.get_actor_location()
    jugador().set_actor_location(V(l.x + 70.0, l.y + 20.0, max(pos().z, 96.0)), False, True)
    yield from espera(0.4)
    yield from usar('la E le quita la llave de la jefatura', 'LLAVE', lambda: director().has_flag('llave_jefatura'), 0.6)
    paso('punto de control «la llave de Ibarra» y objetivo nuevo', 'LLAVE' in str(P('checkpoint_name')).upper() and 'jefatura' in str(d.objective()).lower(),
         'punto: %s; objetivo: %s' % (P('checkpoint_name'), d.objective()))


def abrir_jefatura_con_llave():
    """Por el barracón oeste hasta la puerta de la jefatura (andando por la puerta del barracón) y la E."""
    d = director()
    salto(2560, 2700, 180.0)      # ante la puerta este del barracón oeste, D(11,13): el pasillo de y=2700 va libre
    yield from espera(0.3)
    mal = yield from ruta([(2100, 2700), (950, 2700), (900, 2985)])
    paso('se entra al barracon oeste y se llega a la puerta de la jefatura andando', not mal, mal or 'ante la puerta')
    yield from usar('la llave abre la jefatura', 'ABRIR LA JEFATURA', lambda: director().has_flag('jefatura_abierta'), 0.6)
    paso('punto de control «la jefatura» y objetivo: la mesa de Alarcon', 'JEFATURA' in str(P('checkpoint_name')).upper(), 'punto: %s; objetivo: %s' % (P('checkpoint_name'), d.objective()))


def teclado_y_expediente(andando=True):
    """Ante el teclado: la E, la clave, el archivo abierto, se entra andando y se coge el expediente."""
    d = director()
    salto(1130, 3480, 0.0)
    yield from espera(0.4)
    yield from usar('la E abre el teclado del archivo', 'TECLADO', lambda: director().get_editor_property('keypad'), 0.3)
    for c in str(P('vault_code')):
        d.simulate_key({'0': 'Zero', '1': 'One', '2': 'Two', '3': 'Three', '4': 'Four', '5': 'Five', '6': 'Six', '7': 'Seven', '8': 'Eight', '9': 'Nine'}[c])
        yield from espera(0.25)
    paso('la clave 0129 abre el archivo', P('vault_open'), 'cartel: %s' % limpio(P('message'))[:120])
    paso('objetivo: coger el expediente', 'expediente' in str(d.objective()).lower(), d.objective())
    yield from entrar_y_coger_expediente(andando)


def entrar_y_coger_expediente(andando=True):
    d = director()
    if andando:
        if d2(pos(), V(1130, 3480, 0)) > 250:
            salto(1130, 3480, 0.0)
            yield from espera(0.3)
        mal = yield from ruta([(1500, 3500), (1800, 3440)])
        paso('se entra al archivo andando y de pie', not mal and not agachado(), mal or 'junto a la mesa del expediente')
    else:
        junto_a(celda(9, 17), 110.0)
        yield from espera(0.4)
    yield from usar('la E coge el expediente LH-07', 'EXPEDIENTE', lambda: director().get_editor_property('file'), 0.7)
    paso('punto de control «el expediente», y el objetivo ya es salir', 'EXPEDIENTE' in str(P('checkpoint_name')).upper() and 'Sal de Tarsis' in str(d.objective()),
         'punto: %s; objetivo: %s' % (P('checkpoint_name'), d.objective()))
    paso('el expediente va al selector de objetos, en la mano', P('item_sel') == 10 and d.item_count(10) != 0, '%s: %s' % (P('item_sel'), d.item_name(P('item_sel'))))


def leer_expediente(titulo, quiero):
    d = director()
    if P('paper'):
        hoja = ' | '.join(str(x) for x in P('paper_lines'))
    else:
        d.select_item(10)
        yield from espera(0.2)
        d.use_item()
        yield from espera(0.6)
        hoja = ' | '.join(str(x) for x in P('paper_lines'))
    paso(titulo, P('paper') and quiero in hoja, 'nivel %s, pruebas %s: %s' % (d.file_tier(), d.aleph_truth(), hoja[:600]))
    d.simulate_key('E')
    yield from espera(0.4)
    if P('paper'):
        d.interact()
        yield from espera(0.3)


def pruebas_de_abajo(cuantas=4):
    """Las pruebas de lo de abajo, leyéndolas donde están: cocina, capilla y enfermería (fichas y cámara fría)."""
    d = director()
    lista = [('raciones', 'el parte de raciones de la cocina', 'RACIONES', 'abajo_raciones'),
             ('libro_difuntos', 'el libro de difuntos de la capilla', 'DIFUNTOS', 'abajo_difuntos'),
             ('fichas_medicas', 'las fichas medicas de la enfermeria', 'FICHAS', 'abajo_fichas'),
             ('camara_fria', 'la camara fria de la enfermeria', 'PUERTA METALICA', 'abajo_camara')]
    for idp, tit, av, dato in lista[:cuantas]:
        junto_a(punto(idp), 105.0)
        yield from espera(0.5)
        yield from usar(tit + ': la E lo lee y queda comprobado', av, lambda dato=dato: director().fact_confirmed(dato), 0.6)
        nota('cartel: ' + limpio(P('message'))[:260])
        yield from espera(0.4)
    paso('pruebas de lo de abajo comprobadas: %d' % cuantas, d.aleph_truth() >= cuantas, 'AlephTruth %s, a Alarcon le hacen falta %s' % (d.aleph_truth(), d.alarcon_needs()))


def final_tarjeta_y_parte(titulo, via, en_tarjeta=None, en_parte=None):
    """Lo que cierra la noche: el nombre del final, la tarjeta, la E, el parte del día siguiente y lo que se guarda."""
    d = director()
    ok = yield from hasta(lambda: director().get_editor_property('done'), 8.0)
    fid = str(d.ending_id(P('ending')))
    exige('la noche acaba: final %s por «%s»' % (titulo, via), ok and str(d.ending_title()) == titulo and str(P('end_via')) == via, 'final «%s» (%s) por «%s»' % (d.ending_title(), fid, P('end_via')))
    paso('el objetivo ya es el nombre del final', str(d.objective()) == titulo, d.objective())
    ok = yield from hasta(lambda: director().get_editor_property('end_card'), P('end_card_wait') + 4.0)
    carta = [str(x) for x in P('end_card_lines')]
    junta = ' | '.join(carta)
    paso('sale la tarjeta del final', ok and carta and carta[0] == titulo and (en_tarjeta is None or en_tarjeta in junta), junta[:900])
    yield from espera(1.0)
    d.simulate_key('E')
    yield from espera(0.8)
    rl = [str(x) for x in P('report_lines')]
    junto = ' | '.join(x for x in rl if x)
    paso('la E pasa al parte del dia siguiente, que anuncia el final', P('report') and any(x.startswith('FINAL: ' + titulo) for x in rl) and (en_parte is None or en_parte in junto), junto[:1100])
    sv = unreal.GameplayStatics.load_game_from_slot('TarsisParte', 0)
    paso('el final queda guardado para «Ricino»', sv is not None and str(sv.get_editor_property('ending_id')) == fid and str(sv.get_editor_property('end_via')) == via,
         '%s por %s' % (sv.get_editor_property('ending_id'), sv.get_editor_property('end_via')) if sv else 'sin guardado')
    falta = list(P('missing_texts'))
    paso('ningun texto pedido falta en mision1.json', not falta, falta)


def salir_por_el_control(andando=True):
    """Hasta el control de salida por el camino, andando el último tramo: cruzar la barrera acaba la noche."""
    e = P('exit_loc')
    salto(e.x - 1100.0, e.y, 0.0)
    yield from espera(0.4)
    nota('ante el control: aviso «%s», cartel «%s»' % (limpio(director().interact_prompt()), limpio(P('message'))[:160]))
    mal = yield from ruta([(e.x - 600.0, e.y), (e.x - 300.0, e.y)], 14.0)
    if mal and not P('done'):
        paso('se llega andando a la barrera del control', False, mal)
        salto(e.x - 100.0, e.y, 0.0)
        yield from espera(0.5)


# ---------------------------------------------------------------- las rutas

def ruta_rota():
    """LA CARRETERA DE ROTA por el camino que marcan los objetivos: la llave de Ibarra, la jefatura con Alarcón dentro
    (se calla: alarma), la nota de la mesa, la pista del salmo por la radio, el teclado, el expediente sin abrir y el
    control de salida a pie."""
    d = director()
    yield from arranque()
    yield from cizalla_y_brecha()
    yield from llave_de_ibarra()
    yield from codec_llamar(1, 'Control, por la radio, con la llave en la mano')
    yield from abrir_jefatura_con_llave()
    paso('Alarcon esta en su despacho', d.alarcon_present(), 'presente: %s' % d.alarcon_present())
    # entra de pie: el encuentro
    mal = yield from ruta([(900, 3260), (900, 3360)])
    yield from espera(0.8)
    ops = [limpio(x) for x in P('ask_options')]
    exige('al entrar de pie, Alarcon habla: se abre la conversacion', P('ask') and 'ALARCON' in str(P('ask_who')) and len(ops) == 4, 'entrada «%s»; dice: %s; respuestas: %s' % (P('jef_entry'), limpio(P('ask_question')), ops))
    i = next((k for k, x in enumerate(ops) if 'Callar' in x), 3)
    d.simulate_key(['One', 'Two', 'Three', 'Four'][i])
    yield from espera(0.6)
    paso('callar con la llave: descuelga el telefono', P('jef_phase') == 3 and P('jef_alarm_t') > 0, 'cartel: %s' % limpio(P('message'))[:200])
    # la nota de su mesa, con el al lado
    junto_a(punto('mesa_alarcon'), 100.0)
    yield from espera(0.4)
    yield from usar('la nota de la mesa de Alarcon se lee (con el al lado)', 'NOTA', lambda: director().has_flag('nota_leida'), 0.6)
    nota('cartel: ' + limpio(P('message'))[:300])
    paso('objetivo: abrir el archivo', 'archivo' in str(d.objective()).lower(), d.objective())
    yield from espera(P('jef_alarm_delay') + 1.0)
    paso('llega la alarma: la base en guardia', P('alarcon_alarms') >= 1 and d.base_state() >= 1, 'alarmas %s, base %s, voz: %s' % (P('alarcon_alarms'), d.base_state(), voz()))
    yield from codec_llamar(2, 'Roig, por la radio, da la pista del salmo')
    yield from codec_llamar(1, 'Control, por la radio, con la nota leida')
    yield from teclado_y_expediente(True)
    yield from codec_coger('Control llama al abrir el archivo o al coger el expediente', 8.0)
    yield from codec_coger('otra llamada (el expediente, o Roig)', 8.0)
    mal = yield from ruta([(1500, 3500), (1100, 3500), (900, 3300), (900, 2900)])
    paso('se sale de la jefatura andando y de pie', not mal and not agachado(), mal or 'fuera, en el barracon')
    yield from salir_por_el_control()
    yield from final_tarjeta_y_parte('LA CARRETERA DE ROTA', 'control', 'No lo has abierto', 'control de salida')


def ruta_ninive():
    """NÍNIVE: las pruebas de lo de abajo leídas en su sitio, Alarcón cede y abre el archivo él, el expediente leído y
    entendido (la verdad completa) y el control de salida a pie."""
    d = director()
    yield from arranque()
    yield from cizalla_y_brecha()
    yield from pruebas_de_abajo(4)
    yield from llave_de_ibarra()
    yield from abrir_jefatura_con_llave()
    mal = yield from ruta([(900, 3260), (900, 3360)])
    yield from espera(0.8)
    ops = [limpio(x) for x in P('ask_options')]
    exige('con pruebas, la respuesta de la verdad las nombra', P('ask') and len(ops) >= 3, 'dice: %s; respuestas: %s' % (limpio(P('ask_question')), ops))
    i = next((k for k, x in enumerate(ops) if 'lo que hay abajo' in x), 1)
    d.simulate_key(['One', 'Two', 'Three', 'Four'][i])
    yield from espera(0.8)
    paso('con tres pruebas o mas, Alarcon cede y abre el archivo el mismo', d.has_flag('alarcon_cede') and P('vault_open') and P('jef_alarm_t') <= 0, limpio(P('message'))[:400])
    paso('punto de control «ante Alarcon»', 'ALARCON' in str(P('checkpoint_name')).upper(), P('checkpoint_name'))
    paso('objetivo: coger el expediente', 'expediente' in str(d.objective()).lower(), d.objective())
    yield from espera(1.0)
    yield from entrar_y_coger_expediente(True)
    yield from codec_coger('Control llama al abrir el archivo o al coger el expediente', 8.0)
    yield from leer_expediente('el clic abre el expediente: con cuatro pruebas, la verdad completa', 'la Fuente')
    paso('ALEPH-07 comprobado: la verdad completa', d.truth_complete() and d.fact_confirmed('aleph07'), 'pruebas %s' % d.aleph_truth())
    yield from codec_coger('otra llamada (el expediente, o Roig)', 8.0)
    yield from salir_por_el_control()
    yield from final_tarjeta_y_parte('NINIVE', 'control', 'la verdad entera', 'control de salida')


def ruta_mar_portillo():
    """EL MAR por el portillo: Ramos contigo, la antena cortada (Alarcón sale y deja la puerta abierta), la nota leída
    con el despacho vacío, el teclado, el expediente y el portillo de la marisma con Ramos."""
    d = director()
    yield from arranque()
    yield from cizalla_y_brecha()
    ra = guardia('Ramos')
    exige('Ramos esta en la base', ra is not None)
    yield from agachar(True)
    for _ in range(12):
        detras_de(ra, 95.0)
        yield 0.05
    aviso = limpio(d.interact_prompt())
    d.simulate_key('E')
    yield from espera(0.6)
    exige('por la espalda, la E agarra a Ramos y habla', P('choice') and 'AGARRAR' in aviso.upper(), 'aviso: «%s»; cartel: %s' % (aviso, limpio(P('message'))[:260]))
    d.simulate_key('One')
    yield from espera(0.6)
    paso('«Vente conmigo»: Ramos esta contigo y te da la llave del botiquin', P('ramos_ally') and d.has_flag('llave_botiquin'), limpio(P('message'))[:220])
    paso('objetivo secundario: el botiquin', 'botiquin' in str(d.side_objective()).lower(), d.side_objective())
    yield from agachar(False)
    yield from coger('botiquin', 'el botiquin del veterinario: la pistola de dardos', 'BOTIQUIN', 'botiquin_abierto')
    # la antena
    a = P('antenna_loc')
    junto_a(V(a.x, a.y, 0.0), 110.0)
    yield from espera(0.4)
    yield from usar('la E empieza a cortar el cable de la antena', 'ANTENA', lambda: director().sabotage_work() == 1, 0.3)
    ok = yield from hasta(lambda: director().antenna_cut(), 20.0)
    paso('el cable queda cortado: la base sin radio', ok, limpio(P('message'))[:200])
    ok = yield from hasta(lambda: director().get_editor_property('alarcon_t') > 0.0, 30.0)
    paso('Alarcon sale a mirar la antena y deja la jefatura abierta', ok and d.has_flag('jefatura_abierta'), 'le quedan %.0f s fuera; cartel: %s; voz: %s' % (P('alarcon_t'), limpio(P('message'))[:160], voz()))
    salto(900, 2960, 90.0)
    yield from espera(0.3)
    mal = yield from ruta([(900, 3260), (700, 3480)])
    paso('se entra en el despacho vacio andando', not mal and not P('ask'), mal or 'dentro; conversacion abierta: %s' % P('ask'))
    junto_a(punto('mesa_alarcon'), 100.0)
    yield from espera(0.4)
    yield from usar('con el despacho vacio se lee la nota de su mesa', 'NOTA', lambda: director().has_flag('nota_leida'), 0.6)
    yield from coger('plano', 'y se coge el plano de la base', 'PLANO', 'dato_plano_rondas')
    yield from teclado_y_expediente(True)
    paso('Ramos va al portillo en cuanto tienes el expediente', 'portillo' in str(d.side_objective()).lower(), 'secundario: %s' % d.side_objective())
    mal = yield from ruta([(1500, 3500), (1100, 3500), (900, 3300), (900, 2900)])
    paso('se sale de la jefatura antes de que vuelva Alarcon', not mal, mal or 'a Alarcon le quedan %.0f s' % P('alarcon_t'))
    w = P('wicket_loc')
    salto(w.x + 250.0, w.y - 350.0, 90.0)
    yield from espera(0.5)
    ok = yield from hasta(lambda: d2(guardia('Ramos').get_actor_location(), director().get_editor_property('wicket_loc')) < 650.0, 120.0)
    paso('Ramos llega al portillo', ok, 'a %d cm del portillo, estado %s' % (d2(guardia('Ramos').get_actor_location(), w), estado(guardia('Ramos'))))
    junto_a(V(w.x, w.y, 0.0), 130.0)
    yield from espera(0.4)
    yield from usar('la E en el portillo, con Ramos y el expediente', 'PORTILLO', lambda: director().get_editor_property('done'), 0.8)
    yield from final_tarjeta_y_parte('EL MAR', 'portillo', 'Ramos abre el portillo', 'marisma')


def ruta_mar_bote():
    """EL MAR por el bote: el expediente por el camino corto (el teclado, agachado, sin que Alarcón te oiga) y de vuelta
    a la brecha, al bote en el que llegaste."""
    d = director()
    yield from arranque()
    yield from cizalla_y_brecha()
    bl = P('boat_loc')
    salto(bl.x, bl.y + 60.0)
    yield from espera(0.4)
    paso('sin el expediente, el bote no se ofrece', 'BOTE' not in str(d.interact_prompt()).upper(), 'aviso: «%s»' % limpio(d.interact_prompt()))
    yield from llave_de_ibarra()
    yield from abrir_jefatura_con_llave()
    yield from agachar(True)
    mal = yield from ruta([(900, 3260), (1000, 3440), (1130, 3480)], 20.0)
    paso('agachado y sin linterna se cruza el despacho hasta el teclado sin que Alarcon se entere', not mal and not P('ask') and P('jef_phase') == 0, mal or 'fase %s' % P('jef_phase'))
    yield from agachar(False)
    yield from espera(0.5)
    paso('de pie junto al teclado', True, 'conversacion: %s, fase %s' % (P('ask'), P('jef_phase')))
    if P('ask'):
        ops = [limpio(x) for x in P('ask_options')]
        nota('al ponerte de pie junto al teclado Alarcon te oye: %s; respuestas: %s' % (limpio(P('ask_question')), ops))
        i = next((k for k, x in enumerate(ops) if 'Callar' in x), 3)
        d.simulate_key(['One', 'Two', 'Three', 'Four'][i])
        yield from espera(0.5)
    yield from teclado_y_expediente(True)
    salto(bl.x + 300.0, bl.y + 600.0, -90.0)
    yield from espera(0.4)
    mal = yield from ruta([(bl.x, bl.y + 120.0)])
    paso('de vuelta al bote andando', not mal, mal or 'junto al bote')
    yield from usar('la E en el bote, con el expediente', 'BOTE', lambda: director().get_editor_property('done'), 0.8)
    yield from final_tarjeta_y_parte('EL MAR', 'bote', 'El bote sigue entre los juncos', 'brecha')


def ruta_incendio():
    """EL INCENDIO: los papeles falsos (impreso, sello, firma calcada y capote), Alarcón abre la puerta y el archivo, el
    bidón de gasolina, el archivo arde con el expediente dentro y se sale por el bote."""
    d = director()
    yield from arranque()
    yield from cizalla_y_brecha()
    yield from coger('bidon_generador', 'el bidon de gasolina de junto al generador', 'BIDON', 'bidon')
    nota('HUD de lo que llevas: ' + limpio(d.papers_line()))
    yield from coger('uniforme', 'el capote y el casco del barracon oeste', 'CAPOTE', 'uniforme')
    yield from coger('impreso_transmisiones', 'el impreso en blanco de transmisiones', 'IMPRESO', 'impreso')
    nota('cartel: ' + limpio(P('message'))[:300])
    s = P('sello_loc')
    junto_a(V(s.x, s.y, 0.0), 110.0)
    yield from espera(0.4)
    yield from usar('el sello de Sanz en el impreso', 'SELLAR', lambda: director().has_flag('impreso_sellado'), 0.6)
    # la firma: el cuadrante de relevos del barracón (Ibarra). Primero hay que leerlo
    c = P('roster_loc') if hasattr(d, 'roster_loc') else None
    try:
        c = P('roster_loc')
    except Exception:
        c = V(1202, 2200, 0)
    junto_a(V(c.x, c.y, 0.0), 105.0)
    yield from espera(0.4)
    yield from usar('el cuadrante de relevos se lee', 'CUADRANTE', None, 0.6)
    nota('cartel: ' + limpio(P('message'))[:300])
    yield from espera(0.5)
    av = limpio(d.interact_prompt())
    paso('junto al cuadrante, con el impreso: se ofrece calcar la firma (o pide luz)', 'CALCAR' in av.upper(), 'aviso: «%s»; modelo cerca: %s' % (av, d.papers_model_near()))
    d.set_torch(True)
    yield from espera(0.5)
    yield from usar('con la linterna, la E empieza a calcar la firma de Ibarra', 'CALCAR LA FIRMA', lambda: director().get_editor_property('papers_work') == 1, 0.3)
    ok = yield from hasta(lambda: director().has_flag('impreso_firmado'), P('papers_trace_seconds') + 4.0)
    d.set_torch(False)
    paso('firma calcada: salvoconducto completo', ok and d.has_flag('salvoconducto'), 'cartel: %s; HUD: %s' % (limpio(P('message'))[:260], limpio(d.papers_line())))
    # la puerta de la jefatura, con papeles
    salto(900, 2960, 90.0)
    yield from espera(0.5)
    yield from usar('con el salvoconducto y el capote se llama a la puerta y Alarcon abre', 'LLAMAR', lambda: director().has_flag('jefatura_abierta') and director().has_flag('entro_papeles'), 0.8)
    nota('voz: %s; cartel: %s' % (voz(), limpio(P('message'))[:220]))
    mal = yield from ruta([(900, 3260), (900, 3360)])
    yield from espera(0.8)
    ops = [limpio(x) for x in P('ask_options')]
    exige('entrando con papeles te toma por un oficial de Rota', P('ask') and str(P('jef_entry')) == 'papeles', 'dice: %s; respuestas: %s' % (limpio(P('ask_question')), ops))
    d.simulate_key('One')
    yield from espera(0.8)
    paso('le pides el expediente y te abre el archivo', d.has_flag('alarcon_papeles') and P('vault_open'), limpio(P('message'))[:300])
    mal = yield from ruta([(1130, 3480), (1500, 3500), (1750, 3600)])
    paso('se entra al archivo andando', not mal, mal or 'dentro')
    b = P('burn_loc')
    salto(b.x, b.y, 0.0)
    yield from espera(0.4)
    av = limpio(d.interact_prompt())
    if 'ROCIAR' not in av.upper():
        junto_a(V(b.x, b.y, 0.0), 60.0)
        yield from espera(0.4)
    yield from usar('dentro del archivo, con el bidon: la E empieza a rociar', 'ROCIAR', lambda: director().get_editor_property('burn_work') == 1, 0.3)
    ok = yield from hasta(lambda: director().archive_burned(), P('burn_seconds') + 4.0)
    paso('el archivo arde, con el expediente dentro', ok and not P('file'), limpio(P('message'))[:260])
    paso('objetivo: salir, y ya se puede', d.can_leave() and 'arde' in str(d.objective()), d.objective())
    paso('punto de control «el archivo arde»', 'ARDE' in str(P('checkpoint_name')).upper(), P('checkpoint_name'))
    yield from espera(9.0)
    paso('lo ven: la central da la voz y la base queda en guardia', d.base_state() >= 1, 'base %s; radio: %s; voz: %s; llamas %s, humo %s' % (d.base_state(), limpio(P('radio')), voz(), d.fire_flames_on(), d.fire_smoke_on()))
    mal = yield from ruta([(1500, 3500), (1100, 3500), (900, 3300), (900, 2900)])
    paso('se sale de la jefatura ardiendo, andando', not mal, mal or 'fuera')
    bl = P('boat_loc')
    salto(bl.x, bl.y + 80.0)
    yield from espera(0.5)
    yield from usar('la E en el bote, con el archivo quemado', 'BOTE', lambda: director().get_editor_property('done'), 0.8)
    yield from final_tarjeta_y_parte('EL INCENDIO', 'bote', 'ardiendo detras', 'brecha')


def ruta_seneca_radio():
    """SÉNECA por la emisora de transmisiones: sin llave, sin expediente, sin nada."""
    d = director()
    yield from arranque()
    yield from cizalla_y_brecha()
    e = P('emisora_loc')
    junto_a(V(e.x, e.y, 0.0), 120.0)
    yield from espera(0.5)
    yield from usar('la E en la emisora abre las opciones', 'EMISORA', lambda: director().get_editor_property('ask'), 0.4)
    ops = [limpio(x) for x in P('ask_options')]
    nota('emisora: %s; opciones: %s' % (limpio(P('ask_question')), ops))
    i = next((k for k, x in enumerate(ops) if 'entregarte' in x.lower()), 1)
    d.simulate_key(['One', 'Two', 'Three'][i])
    yield from espera(0.8)
    paso('te entregas por la radio', P('done') and d.has_flag('entrega_radio'), 'voz: %s' % voz())
    yield from final_tarjeta_y_parte('SENECA', 'radio', 'Descuelgas la emisora', 'emisora')


def ruta_seneca_alarcon():
    """SÉNECA ante Alarcón: con la llave de repuesto de Peris (sabiendo el dato) y entregándote en su despacho."""
    d = director()
    yield from arranque()
    yield from cizalla_y_brecha()
    junto_a(punto('llave_repuesto'), 90.0)
    yield from espera(0.4)
    paso('sin saber el dato, la llave de repuesto no existe para ti', 'REPUESTO' not in str(d.interact_prompt()).upper(), 'aviso: «%s»' % limpio(d.interact_prompt()))
    d.learn_fact('peris_repuesto')
    yield from espera(0.5)
    yield from usar('sabiendo el dato (charla de Peris y Ramos), la E coge la llave de repuesto', 'REPUESTO', lambda: director().has_flag('llave_jefatura'), 0.6)
    paso('objetivo: abrir la jefatura', 'Abre la jefatura' in str(d.objective()), d.objective())
    yield from abrir_jefatura_con_llave()
    mal = yield from ruta([(900, 3260), (900, 3360)])
    yield from espera(0.8)
    ops = [limpio(x) for x in P('ask_options')]
    exige('Alarcon habla', P('ask'), 'dice: %s; respuestas: %s' % (limpio(P('ask_question')), ops))
    i = next((k for k, x in enumerate(ops) if 'No corro mas' in x), 2)
    d.simulate_key(['One', 'Two', 'Three', 'Four'][i])
    yield from espera(0.8)
    paso('te entregas ante Alarcon', P('done') and d.has_flag('entrega_alarcon'), '')
    yield from final_tarjeta_y_parte('SENECA', 'alarcon', 'Se lo dices a Alarcon', 'se entrego al que suscribe')


def ruta_camion():
    """LA CARRETERA DE ROTA en el camión: un rehén ante Alarcón (abre el archivo), el expediente leído a medias y la
    caja del camión de suministros."""
    d = director()
    yield from arranque()
    yield from cizalla_y_brecha()
    yield from llave_de_ibarra()
    yield from abrir_jefatura_con_llave()
    mo = guardia('Vega') or guardia('Moya')
    exige('hay a quien coger de rehen', mo is not None)
    yield from agachar(True)
    for _ in range(10):
        detras_de(mo, 100.0)
        yield 0.05
    ok = d.take_hostage(mo)
    yield from espera(0.6)
    paso('rehen: %s va delante de ti' % mo.get_actor_label()[8:], ok and d.hostage_active(), 'aviso: «%s»; cartel: %s' % (limpio(d.interact_prompt()), limpio(P('message'))[:200]))
    jugador().set_actor_location(V(900, 3330, max(pos().z, 96.0)), False, True)
    yield from espera(1.0)
    ops = [limpio(x) for x in P('ask_options')]
    paso('con un rehen delante, Alarcon negocia', P('ask') and str(P('jef_entry')) == 'rehen', 'dice: %s; respuestas: %s' % (limpio(P('ask_question')), ops))
    d.simulate_key('One')
    yield from espera(0.8)
    paso('abre el archivo por el, y la base queda en guardia', d.has_flag('alarcon_rehen') and P('vault_open') and d.base_state() >= 1, limpio(P('message'))[:300])
    d.release_hostage()
    yield from espera(0.5)
    mo.knock_out()
    yield from espera(0.5)
    yield from agachar(False)
    yield from entrar_y_coger_expediente(True)
    yield from leer_expediente('el expediente sin pruebas: un nombre que no te dice nada', 'no te dice nada')
    # el camión. Con la base en guardia registran también la caja: se espera a que vuelva la calma antes de subir (si
    # no, según cuánto tardase el camión, unas veces salía y otras lo sacaban de debajo de la lona)
    yield from espera(0.5)
    calma = yield from hasta(lambda: director().base_state() == 0, 420.0)
    paso('la base vuelve a la calma: hasta entonces el camion no es salida', calma, 'base %s' % d.base_state())
    d.truck_skip_wait()
    ok = yield from hasta(lambda: director().can_board_truck(), 240.0)
    tl = d.truck_location()
    if not ok:
        for _ in range(60):
            tl = d.truck_location()
            salto(tl.x - 290.0, tl.y, 0.0)     # la trasera esta a 2 m del morro; se sube desde menos de 2 m por detras
            yield from espera(1.0)
            if d.can_board_truck():
                ok = True
                break
    else:
        pass
    paso('el camion pasa y se puede subir a la caja', ok, 'camion en (%d, %d); aviso: «%s»' % (tl.x, tl.y, limpio(d.interact_prompt())))
    if ok:
        yield from usar('la E sube a la caja del camion', 'CAMION', lambda: director().get_editor_property('riding'), 0.6)
        nota('cartel: ' + limpio(P('message'))[:260])
        ok = yield from hasta(lambda: director().get_editor_property('done'), 400.0)
        paso('el camion te saca por el control', ok, 'cartel: %s' % limpio(P('message'))[:200])
    yield from final_tarjeta_y_parte('LA CARRETERA DE ROTA', 'camion', 'bajo la lona', 'camion de suministros')


def ruta_captura():
    """Que te cojan y seguir: el calabozo con Vidal, recuperar el equipo del cajón de Peris, la segunda captura (vuelves
    al último punto de control) y cargar el punto de control desde el menú de pausa."""
    d = director()
    yield from arranque()
    yield from cizalla_y_brecha()
    yield from llave_de_ibarra()
    # el latido (tanda «Persona real»): llega solo al poco de estar dentro, al raso y en calma, y mientras dura los
    # guardias se quedan clavados mirando a la nave, sin ver ni oír. Si cae justo al ponerse delante de Vega, este se
    # vuelve, se le va de la cabeza lo que le escamaba y sigue su ronda (el 06-12-2026 la ruta se cortaba aquí). Se
    # pasa antes, como le pasaría a quien lleva un rato dentro, y se espera a que los guardias vuelvan en sí
    if not P('latido_count') and hasattr(d, 'start_latido'):
        d.start_latido(True)
    ok = yield from hasta(lambda: director().get_editor_property('latido_t') <= 0.0 and not director().get_editor_property('codec'), 30.0)
    paso('el latido pasa y la base sigue en calma', ok and P('latido_count') >= 1, 'latidos %s' % P('latido_count'))
    yield from espera(1.5)
    yield from fantasma(False)
    yield from espera(0.3)
    g = guardia('Vega') or guardia('Moya')
    l = g.get_actor_location(); f = g.get_actor_forward_vector()
    jugador().set_actor_location(V(l.x + f.x * 260.0, l.y + f.y * 260.0, max(l.z, 96.0)), False, True)
    ok = yield from hasta(lambda: director().in_cell() or director().get_editor_property('capturing'), 40.0)
    def _como(g):
        try:
            gl, pl = g.get_actor_location(), jugador().get_actor_location()
            return '%s %s medidor %.2f, pasmado %s, respingo %s, a %.0f cm, fantasma %s, alto %s, latidos %s, clamor %s' % (
                g.get_actor_label(), str(g.get_editor_property('state')).split('.')[-1].split(':')[0], g.get_editor_property('meter'),
                g.is_awed(), g.is_startled(), math.hypot(gl.x - pl.x, gl.y - pl.y), P('debug_ghost'), P('halt'), P('latido_count'), P('clamor_stage'))
        except Exception as e:
            return 'sin datos del guardia: %s' % str(e)[:120]
    paso('a la vista de un guardia, quieto: te dan el alto y vienen a por ti', ok, 'capturando %s; %s; cartel: %s; HUD: %s' % (P('capturing'), _como(g), limpio(P('message'))[:160], limpio(d.help_line())[:120]))
    ok = yield from hasta(lambda: director().in_cell() and not director().get_editor_property('capturing'), 40.0)
    exige('primera captura: despiertas en el calabozo', ok and P('captures') == 1, 'capturas %s; cartel: %s' % (P('captures'), limpio(P('message'))[:300]))
    yield from fantasma(True)
    paso('sin equipo: el objetivo secundario lo dice', 'cajon de Peris' in str(d.side_objective()), d.side_objective())
    yield from codec_coger('Control llama al calabozo', 25.0)
    # junto a la reja, del lado de dentro: la E habla con Vidal
    cd, cs = P('cell_door'), P('cell_spot')
    v = V(cs.x - cd.x, cs.y - cd.y, 0.0).normal()
    jugador().set_actor_location(V(cd.x + v.x * 95.0, cd.y + v.y * 95.0, pos().z), False, True)
    mirar(V(cd.x, cd.y, pos().z))
    yield from espera(0.6)
    av = limpio(d.cell_prompt())
    paso('junto a la reja, la E habla con Vidal', 'VIDAL' in av.upper(), 'aviso de la celda: «%s»' % av)
    ok = yield from hasta(lambda: director().get_editor_property('cell_heard_prayer'), P('cell_pray_seconds') + 3.0)
    paso('quieto junto a la reja se oye que salmo reza', ok, 'voz: %s' % voz())
    d.interact()
    yield from espera(0.6)
    rondas = 0
    while rondas < 6 and director().in_cell():
        ok = yield from hasta(lambda: director().get_editor_property('cell_ask'), P('cell_auto_ask') + 6.0)
        if not ok:
            break
        ops = [limpio(x) for x in P('cell_options')]
        bien = int(P('cell_right'))
        nota('Vidal %d/3: %s; respuestas: %s; la que escucha: %d' % (P('cell_stage') + 1, limpio(P('cell_question')), ops, bien))
        d.simulate_key(['One', 'Two', 'Three', 'Four'][max(bien, 1) - 1])
        yield from espera(0.8)
        nota('  -> %s' % limpio(P('message'))[:300])
        rondas += 1
    ok = yield from hasta(lambda: not director().in_cell(), 12.0)
    paso('escuchando a Vidal (ni amenazar ni comprar) la celda se abre', ok, 'cartel: %s' % limpio(P('message'))[:300])
    paso('el objetivo secundario sigue mandando al cajon de Peris', 'cajon de Peris' in str(d.side_objective()), d.side_objective())
    gs = P('gear_spot')
    junto_a(V(gs.x, gs.y, 0.0), 80.0)
    yield from espera(0.4)
    av = limpio(d.interact_prompt())
    if 'CAJON' not in av.upper() and 'DERRIBAR' in av.upper():
        # Peris esta en su mesa, pegado al cajon: la E lo derriba a el primero (como haria quien juega) y luego va el cajon
        nota('Peris esta junto al cajon: la E lo derriba primero (aviso: «%s»)' % av)
        d.interact()
        yield from espera(0.5)
        yield from hasta(lambda: not director().takedown_scene_playing(), 6.0)
        yield from espera(0.6)
        junto_a(V(gs.x, gs.y, 0.0), 80.0)
        yield from espera(0.4)
        av = limpio(d.interact_prompt())
    d.interact()
    ok = yield from hasta(lambda: not director().get_editor_property('gear_taken'), 20.0)
    paso('el cajon de Peris devuelve el equipo', ok and 'CAJON' in av.upper(), 'aviso: «%s»; cartel: %s' % (av, limpio(P('message'))[:200]))
    # segunda captura: vuelves al punto de control
    yield from fantasma(False)
    yield from espera(0.3)
    g = guardia('Moya') or guardia('Vega')
    l = g.get_actor_location(); f = g.get_actor_forward_vector()
    jugador().set_actor_location(V(l.x + f.x * 260.0, l.y + f.y * 260.0, max(l.z, 96.0)), False, True)
    ok = yield from hasta(lambda: director().get_editor_property('captures') >= 2 and not director().get_editor_property('capturing'), 60.0)
    yield from fantasma(True)
    paso('segunda captura: vuelves al ultimo punto de control', ok and 'punto de control' in str(P('message')), 'capturas %s; cartel: %s' % (P('captures'), limpio(P('message'))[:200]))
    paso('y conservas la llave', d.has_flag('llave_jefatura'), d.objective())
    # el menú de pausa: cargar el último punto de control
    d.simulate_key('P')
    yield from espera(0.4)
    menu = [limpio(x) for x in d.menu_lines()]
    paso('la pausa ofrece cargar el ultimo punto de control', P('menu') and any('punto de control' in x.lower() or 'cargar' in x.lower() for x in menu), ' / '.join(menu)[:500])
    d.simulate_key('P')
    yield from espera(0.3)
    ok = d.load_checkpoint()
    yield from espera(0.6)
    paso('cargar el punto de control funciona', ok and 'PARTIDA CARGADA' in str(P('message')), limpio(P('message'))[:200])


def ruta_prologo():
    """EL PROLOGO «El cuartelero» (noche del 7 al 8 de noviembre de 1983), entero y por el camino torcido: lees el sobre
    de Vidal a escondidas, envidas mal en el mus, rescatas el télex, pasas con la contraseña cambiada, no prometes los
    destellos, Moya te alumbra en el apagón, faltas al recuento y quemas el papel carbón. La batería (prueba_prologo)
    juega el camino derecho."""
    d = director()
    tiene = lambda k: bool(director().prologue_has(k))
    log = lambda: [str(x) for x in P('pro_log')]
    def sitio(k):
        for a, b in P('pro_spots').items():
            if str(a) == k:
                return b
        return None
    def junto_g(g, c, dd=125.0):
        l = g.get_actor_location() if hasattr(g, 'get_actor_location') else g
        v = V(c.x - l.x, c.y - l.y, 0.0)
        n = max(v.length(), 1.0)
        return salto(l.x + v.x / n * dd, l.y + v.y / n * dd, math.degrees(math.atan2(-v.y, -v.x)))
    yield from hasta(lambda: P('cine') or P('mission_time') > 0.2, 10.0)
    if P('cine'):
        d.interact()
        yield from espera(0.8)
    d.set_editor_property('prologue_reload', False)   # al acabar no se carga la mision: la ruta acaba en la tarjeta
    if unreal.GameplayStatics.does_save_game_exist('TarsisPrologo', 0):
        unreal.GameplayStatics.delete_game_in_slot('TarsisPrologo', 0)
    ok = d.debug_scene('prologo')
    yield from espera(1.2)
    exige('escena PROLOGO del F1: la tarjeta de 2026', ok and P('prologue') and P('pro_scene') == 1 and P('pro_card'), limpio(' / '.join(str(x) for x in P('pro_card_lines'))))
    d.simulate_key('E')
    ok = yield from hasta(lambda: P('pro_scene') == 2 and not P('pro_card'), 9.0)
    exige('la E entra en la noche: 22:00, barracon oeste, el correo', ok, '%s; objetivo: %s' % (d.hud_clock(), d.objective()))
    yield from espera(1.0)
    c = pos()
    paso('en medio del barracon te miran', str(d.prologue_watcher()) != '', 'te mira: %s' % d.prologue_watcher())
    # a escondidas: un sitio desde el que nadie te vea
    solo = False
    for dx, dy in ((0, 1500), (0, -1500), (1500, 0), (-1500, 0), (1300, 1300), (-1300, -1300)):
        salto(c.x + dx, c.y + dy)
        yield from espera(0.3)
        if str(d.prologue_watcher()) == '':
            solo = True
            break
    paso('te apartas hasta que no te ve nadie', solo, 'en (%d, %d); te mira: «%s»' % (pos().x, pos().y, d.prologue_watcher()))
    d.simulate_key('T')      # la tecla de interrogar: aqui, leer a escondidas (las partidas y opciones van apartadas: teclas de serie)
    yield from espera(0.5)
    if not tiene('carta_leida'):
        nota('la T no ha leido el sobre (tecla cambiada?): se llama a la funcion')
        d.prologue_secret()
        yield from espera(0.5)
    paso('lees el sobre sin remite a escondidas', tiene('carta_leida') and not tiene('carta_vista'), limpio(P('message'))[:200])
    yield from espera(2.0)
    for n in ('Peris', 'Vega', 'Carmona', 'Sanz', 'Moya', 'Ibarra'):
        g = guardia(n)
        junto_g(g, c)
        yield from espera(0.4)
        if P('ask'):
            d.simulate_key('One')
            yield from espera(0.4)
        yield from usar('la carta de %s' % n, n.upper(), lambda n=n: n in [str(x) for x in P('pro_delivered')], 1.6)
    junto_g(sitio('Vidal'), c, 150.0)
    yield from espera(0.4)
    if P('ask'):
        d.simulate_key('One')
        yield from espera(0.4)
    yield from usar('el sobre sin remite, al cabo Vidal', 'VIDAL', lambda: 'Vidal' in [str(x) for x in P('pro_delivered')], 1.6)
    if not tiene('mintio_lobato'):
        junto_g(guardia('Lobato'), c)
        ok = yield from hasta(lambda: P('ask'), 4.0)
        paso('Lobato pregunta por su carta (retenida)', ok and 'RETENIDA' in str(P('ask_question')), limpio(P('ask_question')))
        d.simulate_key('One')
        yield from espera(0.5)
    paso('le mientes a Lobato', tiene('mintio_lobato'))
    ok = yield from hasta(lambda: P('pro_scene') == 3 and not P('pro_card'), 30.0)
    exige('22:40: el mus en el cuerpo de guardia', ok, '%s; %s' % (d.hud_clock(), d.objective()))
    # el mus, mal jugado: te fias de la sena que Peris hace mirando a la puerta (envidas a grande en la segunda mano)
    # y no le quieres a Moya el envite que hace sin mirar la mesa. Lo demas, pasar y no querer
    d.set_editor_property('mus_pace', 0.5)
    ok = yield from hasta(lambda: P('mus'), 30.0)
    paso('se reparte: cuatro cartas, y eres mano', ok and P('mus_hand') == 1 and len(list(P('mus_cards'))) == 16, str(d.mus_hand_text(d.mus_seat_hand(0))))
    senas, n = {}, 0
    while P('mus') and n < 900:
        n += 1
        if P('mus_sena') and P('mus_hand') not in senas:
            senas[P('mus_hand')] = '%s%s' % (P('mus_sena'), ' (mirando a la puerta)' if P('mus_sena_false') else '')
        if not P('ask'):
            yield from espera(0.2)
            continue
        ops = [str(x) for x in P('ask_options')]
        if ops[0].startswith('Otra'):
            tecla = 'Two'                                                         # dejarlo aqui
        elif ops[0].startswith('Paso'):
            tecla = 'Two' if (P('mus_hand') == 2 and P('mus_lance') == 0) else 'One'   # envido a la grande de la mano 2
        else:
            tecla = 'Two'                                                         # no quiero
        d.simulate_key(tecla)
        yield from espera(0.5)
    mus = [str(x) for x in P('mus_log')]
    paso('las senas de Peris: de verdad en la primera, de mentira en la segunda', 'reyes' in senas.get(1, '').lower() or bool(senas.get(1)), ' | '.join('%d: %s' % (k, v) for k, v in sorted(senas.items())))
    paso('envidas fiado de la sena falsa y pierdes el envite', not tiene('mus_bien'), ' | '.join(x for x in mus if 'mano 2' in x or 'cuenta de la mano 2' in x)[:300])
    paso('Moya envida de farol sin mirar la mesa y no se lo quieres', not tiene('mus_farol') and any('farol' in x for x in mus), ' | '.join(x for x in mus if 'farol' in x)[:200])
    paso('se acaba el mus: pagas tu', not P('mus') and not tiene('mus_gana'), '%s a %s' % (P('mus_us'), P('mus_them')))
    ok = yield from hasta(lambda: tiene('carmona_vende'), 40.0)
    paso('Moya compra a Carmona el puesto 4', ok, ' | '.join(log()[-3:]))
    ok = yield from hasta(lambda: P('pro_scene') == 4 and not P('pro_card'), 25.0)
    exige('23:40: de la cocina a transmisiones', ok, '%s; %s' % (d.hud_clock(), d.objective()))
    cen = sitio('cenicero')
    salto(cen.x + 260.0, cen.y)
    mal = yield from anda(cen.x + 150.0, cen.y, 6.0)
    ok = yield from hasta(lambda: any('telex arde' in x for x in log()), 25.0)
    paso('el telex llega y Moya lo quema', ok and any('PUESTO 4. 03:00' in x for x in log()), (mal + ' ' if mal else '') + ' | '.join(log()[-3:]))
    ok = yield from hasta(lambda: 'CENICERO' in str(director().interact_prompt()), 40.0)
    yield from usar('esperas a quedarte solo y rescatas lo que queda', 'CENICERO', lambda: tiene('teletipo'), 1.0)
    coc = sitio('cocina')
    salto(coc.x, coc.y)
    ok = yield from hasta(lambda: P('pro_scene') == 5 and not P('pro_card'), 12.0)
    exige('01:00: el relevo, cafe a las cuatro torres', ok, '%s; %s' % (d.hud_clock(), d.objective()))
    yield from espera(1.0)
    for k, i in enumerate((1, 2, 3, 0)):
        tq = sitio('torre_%d' % i)
        salto(tq.x, tq.y)
        ok = yield from hasta(lambda: P('ask'), 5.0)
        q = limpio(P('ask_question'))
        d.simulate_key('Two')
        yield from espera(0.6)
        if k == 2:
            paso('la tercera torre devuelve «Tarifa»', P('ask') and 'Tarifa' in str(P('ask_question')), limpio(P('ask_question')))
            d.simulate_key('One')
            yield from espera(0.6)
        paso('torre %s: santo y sena, y el termo' % ('NO', 'NE', 'SE', 'SO')[i], ok and i in list(P('pro_towers_done')), 'pregunta: «%s»' % q)
        yield from espera(1.5)
    paso('pasaste con la contrasena cambiada: te lo afean', tiene('santo_mal') and not tiene('santo_bien'), ' | '.join(log()[-2:]))
    ok = yield from hasta(lambda: P('pro_scene') == 6, 12.0)
    exige('01:30: chistan desde el portillo', ok, d.objective())
    por = sitio('portillo')
    salto(por.x + 220.0, por.y - 120.0)
    ok = yield from hasta(lambda: P('ask'), 5.0)
    paso('J. Vidal pide tres destellos a las tres', ok and 'tres destellos' in str(P('ask_question')), limpio(P('ask_question')))
    d.simulate_key('Two')
    yield from hasta(lambda: any('no has visto a nadie' in x for x in log()), 8.0)      # tarda un par de segundos en contestar
    paso('no quieres saber nada', not tiene('prometio') and any('no has visto a nadie' in x for x in log()), ' | '.join(log()[-1:]))
    ok = yield from hasta(lambda: P('pro_scene') == 7 and not P('pro_card'), 20.0)
    exige('02:58: al pie de la torre del suroeste', ok, '%s; %s' % (d.hud_clock(), d.objective()))
    ok = yield from hasta(lambda: P('power_off'), 20.0)
    paso('03:02: se va la luz', ok and P('pro_step') == 1, d.hud_clock())
    ok = yield from hasta(lambda: P('pro_step') == 2, 45.0)
    paso('a oscuras, lo del portillo solo se oye', ok and log().count('[chapuzon]') == 2 and any('en el agua' in x for x in log()), ' | '.join(log()[-6:]))
    moya = guardia('Moya')
    visto = False
    for _ in range(8):
        l, f = moya.get_actor_location(), moya.get_actor_forward_vector()
        salto(l.x + f.x * 380.0, l.y + f.y * 380.0)
        yield from espera(0.8)
        if tiene('moya_te_vio'):
            visto = True
            break
    paso('te cruzas con la linterna de Moya', visto, ' | '.join(log()[-1:]))
    salto(por.x + 600.0, por.y - 900.0)
    # 03:20, el bulto: vas detras, Ibarra se vuelve y te alumbra; sigues hasta la trampilla y faltas al recuento
    ok = yield from hasta(lambda: P('pro_scene') == 8 and not P('pro_card'), P('prologue_blackout_seconds') + 20.0)
    exige('03:20: algo pesado cruza el patio', ok, '%s; %s' % (d.hud_clock(), d.objective()))
    iba = guardia('Ibarra')
    tram = sitio('trampilla')
    yield from espera(1.2)      # la primera vez que Ibarra se vuelve es a los cuatro segundos: hay que estar detras antes
    paso('Moya delante y a oscuras, Ibarra detras con la linterna, y el bulto entre los dos', moya.has_flashlight_on() is False and iba.has_flashlight_on() and d2(moya.get_actor_location(), iba.get_actor_location()) < 480,
         'entre ellos %d cm; a %d m de la trampilla' % (d2(moya.get_actor_location(), iba.get_actor_location()), d2(moya.get_actor_location(), tram) / 100))
    l, f = iba.get_actor_location(), iba.get_actor_forward_vector()
    salto(l.x - f.x * 650.0, l.y - f.y * 650.0, math.degrees(math.atan2(f.y, f.x)))
    yield from espera(0.5)
    paso('a seis metros por detras no te ve', not tiene('ibarra_te_vio'), d.objective())
    ok = yield from hasta(lambda: any('pasos se paran' in x for x in log()), 30.0)
    for _ in range(12):
        if tiene('ibarra_te_vio'):
            break
        l, f = iba.get_actor_location(), iba.get_actor_forward_vector()
        salto(l.x + f.x * 500.0, l.y + f.y * 500.0)      # donde alumbra ahora: se ha vuelto a mirar
        yield from espera(0.4)
    paso('los pasos se paran, Ibarra se vuelve y te alumbra: «Tu estabas en tu litera.»', ok and tiene('ibarra_te_vio') and any('Tu estabas en tu litera' in x for x in log()), ' | '.join(log()[-2:]))
    ok = yield from hasta(lambda: P('pro_step') >= 1, P('prologue_bulk_seconds'))
    l = moya.get_actor_location()
    v = V(l.x - tram.x, l.y - tram.y, 0.0)
    n = max(v.length(), 1.0)
    salto(tram.x + v.x / n * 900.0, tram.y + v.y / n * 900.0, math.degrees(math.atan2(-v.y, -v.x)))
    yield from espera(1.5)
    paso('llegan a la trampilla del hangar: ves el bulto de cerca', ok and tiene('vio_bulto'), d.objective())
    ok = yield from hasta(lambda: tiene('vio_sordo'), 8.0)
    paso('y a alguien de pie en la puerta, mirando: LH-06', ok, ' | '.join(log()[-2:]))
    ok = yield from hasta(lambda: any('Sordo como una tapia' in x for x in log()), 25.0)
    paso('se les oye: «Ese nos esta mirando.» «Sordo como una tapia.» «Pero ve.»', ok, ' | '.join(log()[-3:]))
    ok = yield from hasta(lambda: P('pro_scene') == 9, P('prologue_bulk_seconds') + 20.0)
    paso('03:38 y no estas en tu litera: faltas al recuento', ok and tiene('falto_recuento'), d.hud_clock())
    ok = yield from hasta(lambda: P('pro_scene') == 10 and not P('pro_card'), 30.0)
    exige('amanece en la jefatura: ha vuelto la luz', ok and P('day') and not P('power_off'), ' | '.join(log()[-3:]))
    ok = yield from hasta(lambda: P('pro_step') == 1, 30.0)
    paso('Alarcon dicta el parte de desercion', ok and any('desertor' in x for x in log()), d.objective())
    a = P('alarcon_spot')
    salto(a.x + 170.0, a.y + 230.0)
    yield from espera(0.5)
    yield from usar('el papel carbon, en la mesa', 'CARBON', lambda: P('ask'), 0.6)
    d.simulate_key('Two')
    yield from espera(0.6)
    paso('a la estufa, como te han mandado', not tiene('papel_carbon') and P('pro_step') == 2, d.objective())
    lit = sitio('litera')
    salto(lit.x, lit.y)
    yield from espera(0.5)
    yield from usar('a tu litera: se acabo la guardia', 'TUMBARTE', lambda: P('pro_scene') == 11 and P('pro_card'), 1.0)
    lineas = [str(x) for x in P('pro_card_lines')]
    paso('2026: la tarjeta del final y lo que hiciste', any('veintidos dias' in x for x in lineas), limpio(' / '.join(lineas)))
    yield from espera(1.0)
    d.simulate_key('E')
    yield from espera(0.8)
    hueco = unreal.GameplayStatics.does_save_game_exist('TarsisPrologo', 0)
    paso('la E acaba el prologo y queda escrito para la mision 1', not P('prologue') and P('prologue_over') and hueco, 'hecho: %s' % sorted(str(x) for x in P('pro_flags')))
    # tanda «Pulir»: el repaso de principio a fin. Ningún cambio de sitio con la imagen a la vista (los apunta el juego
    # en pro_cuts), y todo lo que se ha dicho y rotulado queda en Saved/prologo_dicho.txt para leerlo de un tirón
    cortes = [str(x) for x in P('pro_cuts')]
    paso('en todo el prologo, ningun salto de sitio con la imagen a la vista', not cortes, ' | '.join(cortes) or 'ninguno')
    huecos = [x for x in log() if '{' in x or '}' in x]
    paso('y ningun texto con un hueco sin rellenar', not huecos, ' | '.join(huecos) or 'ninguno')
    try:
        ruta = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'prologo_dicho.txt')
        with open(ruta, 'w', encoding='utf-8') as f:
            f.write(chr(10).join(log()) + chr(10))
    except Exception as ex:
        unreal.log_warning('[Recorrido] no pude escribir prologo_dicho.txt: %r' % ex)
    if hueco:
        unreal.GameplayStatics.delete_game_in_slot('TarsisPrologo', 0)


RUTAS = {'rota': ruta_rota, 'ninive': ruta_ninive, 'mar_portillo': ruta_mar_portillo, 'mar_bote': ruta_mar_bote, 'incendio': ruta_incendio,
         'seneca_radio': ruta_seneca_radio, 'seneca_alarcon': ruta_seneca_alarcon, 'camion': ruta_camion, 'captura': ruta_captura, 'prologo': ruta_prologo}


# ---------------------------------------------------------------- ejecutor

def cronica(nombre):
    lineas = ['Recorrido de la mision 1 - ruta «%s» - %s' % (nombre, time.strftime('%Y-%m-%d %H:%M:%S')), (RUTAS[nombre].__doc__ or '').strip(), '']
    for e in ST['pasos']:
        if e.get('ruta') != nombre:
            continue
        if e.get('nota'):
            lineas.append('      ' + e['titulo'])
            continue
        lineas.append('%s %s' % ('[bien] ' if e['ok'] else '[FALLA]', e['titulo']))
        if e.get('detalle'):
            lineas.append('         ' + e['detalle'])
        for k, rot in (('objetivo', 'objetivo'), ('secundario', 'secundario'), ('aviso', 'aviso E'), ('cartel', 'cartel'), ('radio', 'radio'), ('voz', 'voz'), ('consejo', 'consejo')):
            if e.get(k):
                lineas.append('         %-10s %s' % (rot + ':', e[k]))
        lineas.append('         %s  base %s  en %s' % (e.get('hora', ''), e.get('base', ''), e.get('pos', '')))
    carpeta = os.path.join(unreal.Paths.project_saved_dir(), 'Pruebas')
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, 'recorrido_%s.txt' % nombre), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lineas))


def todo():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    nombres = [n for n in (PEDIDAS or list(RUTAS)) if n in RUTAS]
    for nombre in nombres:
        ST['ruta'] = nombre
        if mundo():
            les.editor_request_end_play()
            while mundo():
                yield 0.3
            yield 1.0
        les.editor_request_begin_play()
        while not (mundo() and director() and jugador()):
            yield 0.3
        n0, f0 = len(ST['pasos']), len(ST['fallos'])
        t0 = time.time()
        try:
            yield from RUTAS[nombre]()
        except Abortar as ex:
            nota('RUTA CORTADA en: %s' % ex)
        except Exception as ex:
            paso('excepcion', False, repr(ex))
        cronica(nombre)
        hechos = [e for e in ST['pasos'][n0:] if not e.get('nota')]
        ST['resumen'].append('%s: %d pasos, %d fallos, %.0f s' % (nombre, len(hechos), len(ST['fallos']) - f0, time.time() - t0))
        yield 0.5
    if mundo():
        les.editor_request_end_play()
        while mundo():
            yield 0.3
    yield 0.5


def _tick(dt):
    try:
        if ST['gen'] is None:
            ST['gen'] = todo(); ST['estado'] = 'recorriendo'
        if time.time() < ST['espera']:
            return
        ST['espera'] = time.time() + next(ST['gen'])
    except StopIteration:
        ST['estado'] = 'terminado'
        unreal.unregister_slate_post_tick_callback(ST['h'])
    except Exception as ex:
        ST['estado'] = 'error: %r' % ex
        unreal.unregister_slate_post_tick_callback(ST['h'])
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception:
            pass


o = unreal.find_object(None, '/Script/UnrealEd.Default__EditorPerformanceSettings')
if o:
    o.set_editor_property('bThrottleCPUWhenNotForeground', False)
ST['h'] = unreal.register_slate_post_tick_callback(_tick)
