"""Fotos del prólogo «El cuartelero» para mirar lo nuevo sin jugarlo entero: la mesa del mus, los cuerpos con sus
piezas (el cabo Vidal, el radiotelegrafista, J. Vidal, LH-06) y la escena del bulto.

uso (en el editor con ventana, sin PIE):
    py tools/unreal/remoto/guion.py _fotos_prologo 600 C:/LostHorizon/lh-gasp/tools/unreal/fotos_prologo.py
    --set _fotos_prologo_solo=["mus","bulto"]   solo esas (julian, vidal, mus, radio, jvidal, bulto)
Deja una docena de capturas como mucho en Saved/Screenshots/WindowsEditor (pro_*.png) y en builtins._fotos_prologo lo que ha
visto en cada una. guion.py aparta y repone las partidas guardadas.
"""
import builtins, math, time
import unreal

ST = {'estado': 'arrancando', 'gen': None, 'espera': 0.0, 'h': None, 'notas': []}
builtins._fotos_prologo = ST
V = unreal.Vector
RES = getattr(builtins, '_fotos_prologo_res', '1600x900')
SOLO = getattr(builtins, '_fotos_prologo_solo', None) or ['julian', 'vidal', 'mus', 'radio', 'jvidal', 'bulto']


def mundo():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def director():
    return unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.load_class(None, '/Script/PruebaLumen.TarsisDirector'))[0]


def jugador():
    return unreal.GameplayStatics.get_player_pawn(mundo(), 0)


def guardia(nombre):
    for g in unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.load_class(None, '/Script/PruebaLumen.TarsisGuard')):
        if g.get_actor_label().endswith(nombre):
            return g
    return None


def P(k):
    return director().get_editor_property(k)


def sitio(k):
    for a, b in P('pro_spots').items():
        if str(a) == k:
            return b
    return None


def tj():
    return unreal.GameplayStatics.get_time_seconds(mundo())


def espera(seg):
    """Segundos de juego (HighResShot frena el reloj de fuera)."""
    t0, r0 = tj(), time.time()
    while tj() - t0 < seg and time.time() - r0 < seg * 6.0 + 20.0:
        yield 0.05


def hasta(fn, tmax):
    t0 = time.time()
    while time.time() - t0 < tmax:
        try:
            if fn():
                return True
        except Exception:
            pass
        yield 0.1
    return False


def suelo(x, y, z0):
    h = unreal.SystemLibrary.line_trace_single(mundo(), V(x, y, z0 + 150.0), V(x, y, z0 - 400.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [jugador()], unreal.DrawDebugTrace.NONE, True)
    return h.to_tuple()[4].z if h else z0


def ponte(desde, mira, z_suelo=None):
    """El jugador en «desde» (x, y; la altura, la del suelo de allí) mirando a «mira»."""
    p = jugador()
    if z_suelo is not None:      # el suelo se sabe (el mismo del que se mira): ni traza ni malla de navegación
        p.set_actor_location(V(desde.x, desde.y, z_suelo + 96.0), False, True)
        unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(unreal.MathLibrary.find_look_at_rotation(V(desde.x, desde.y, z_suelo + 160.0), mira))
        return
    # un sitio en el que se puede estar de pie (la malla de navegación): una traza hacia abajo acaba encima de una caja
    try:
        n = unreal.NavigationSystemV1.project_point_to_navigation(mundo(), V(desde.x, desde.y, mira.z - 100.0), None, None, V(160.0, 160.0, 250.0))
    except Exception:
        n = None
    if n:
        desde = V(n.x, n.y, n.z)
        z = n.z + 96.0
    else:
        z = suelo(desde.x, desde.y, mira.z) + 96.0
    p.set_actor_location(V(desde.x, desde.y, z), False, True)
    cam = p.get_component_by_class(unreal.CameraComponent)
    ojo = cam.get_world_location() if cam else V(desde.x, desde.y, z + 60.0)
    ojo = V(desde.x, desde.y, ojo.z)
    unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(unreal.MathLibrary.find_look_at_rotation(ojo, mira))


def hacia(a, b, d):
    """El punto a d cm de «a» en dirección a «b»."""
    v = V(b.x - a.x, b.y - a.y, 0.0)
    n = max(math.hypot(v.x, v.y), 1.0)
    return V(a.x + v.x / n * d, a.y + v.y / n * d, a.z)


def foto(nombre, nota=''):
    unreal.SystemLibrary.execute_console_command(mundo(), 'HighResShot %s filename="%s"' % (RES, nombre))
    ST['notas'].append('%s: %s' % (nombre, nota))
    yield 1.8


def escena(n, tmax=25.0):
    d = director()
    d.prologue_jump(n)
    ok = yield from hasta(lambda: P('pro_scene') == n and not P('pro_card'), tmax)
    if not ok:
        ST['notas'].append('la escena %d no ha empezado' % n)
    yield from espera(0.8)
    return ok


def todo():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.editor_request_begin_play()
    while not (mundo() and jugador()):
        yield 0.5
    yield 2.0
    d = director()
    if d.get_editor_property('cine'):
        d.interact()
    yield 1.0
    for k in ('codec_calls', 'radio_chat', 'talk_rule', 'talk_cross', 'truck', 'prologue_reload'):
        try:
            d.set_editor_property(k, False)
        except Exception:
            pass
    piezas = lambda: {str(k): int(v) for k, v in P('pro_kit_pieces').items()}

    if 'pausa' in SOLO:
        # tanda «Pulir»: el menú de pausa, con el crédito de la música de licencia libre abajo a la izquierda
        ST['paso'] = 'pausa'
        yield 2.0
        d.press_key('P')
        yield 1.5
        yield from foto('pro_pausa', 'el menú de pausa; crédito: %r' % str(d.music_credits())[:120])
        yield 1.5
        d.press_key('P')
        yield 0.5

    if 'julian' in SOLO:
        # el cuerpo de tercera persona en el prólogo: el de Julián Ramos, por detrás y de frente
        ST['paso'] = 'julian'
        if (yield from escena(2)):
            pc = unreal.GameplayStatics.get_player_controller(mundo(), 0)
            if not d.third_now():
                d.toggle_third()
            d.set_torch(True)
            yield from espera(2.0)
            yield from foto('pro_julian_espalda', 'tercera persona en el barracón: cuerpo «%s»' % d.hero_looks())
            r = pc.get_control_rotation()
            pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=-8.0, yaw=r.yaw + 150.0))
            yield from espera(1.5)
            yield from foto('pro_julian_frente', 'la cámara girada 150 grados: cuerpo «%s»' % d.hero_looks())
            pc.set_control_rotation(r)
            d.set_torch(False)
            if d.third_now():
                d.toggle_third()
            yield from espera(0.5)

    if 'vidal' in SOLO:
        ST['paso'] = 'vidal'
        if (yield from escena(2)):
            c = jugador().get_actor_location()
            s = sitio('Vidal')
            ponte(hacia(s, c, 230.0), V(s.x, s.y, s.z + 130.0))
            d.set_torch(True)
            yield from espera(1.2)
            yield from foto('pro_vidal', 'el cabo Vidal, con el brazalete; piezas %s' % piezas())
            d.set_torch(False)

    if 'mus' in SOLO:
        ST['paso'] = 'mus'
        if (yield from escena(3)):
            # la mesa: como la ves sentado y, desde fuera, los tres en sus taburetes
            yield from espera(1.5)
            mesa = d.mus_table()
            sent = [guardia(n) for n in ('Moya', 'Peris', 'Carmona')]
            datos = 'mesa %s, %d piezas; cadera baja/altura %s; fusil a la espalda %s' % (d.mus_seated(), d.mus_prop_count(),
                [(int(g.sit_drop()), int(g.sit_hip_height())) for g in sent], [g.rifle_slung() for g in sent]) + '; estados %s' % [str(g.get_editor_property('state')).split('.')[-1] for g in sent]
            datos += '; tu linterna %s, las suyas %s' % (P('torch'), [g.has_flashlight_on() for g in sent])
            yield from foto('pro_mus_sentado', 'desde tu taburete: ' + datos)
            if d.mus_seated():
                a0, a1, a2, a3 = (d.mus_seat_spot(i) for i in range(4))
                fx, fy = a2.x - a0.x, a2.y - a0.y
                n = max(math.hypot(fx, fy), 1.0); fx, fy = fx / n, fy / n
                rx, ry = a1.x - a3.x, a1.y - a3.y
                n = max(math.hypot(rx, ry), 1.0); rx, ry = rx / n, ry / n
                aqui = jugador().get_actor_location()
                giro = unreal.GameplayStatics.get_player_controller(mundo(), 0).get_control_rotation()
                d.set_torch(True)
                for nombre, kf, kr in (('pro_mus_fuera_a', -230.0, 260.0), ('pro_mus_fuera_b', 250.0, -230.0), ('pro_mus_fuera_c', 40.0, 330.0)):
                    ponte(V(mesa.x + fx * kf + rx * kr, mesa.y + fy * kf + ry * kr, mesa.z), V(mesa.x, mesa.y, mesa.z + 75.0), mesa.z)
                    yield from espera(0.8)
                    yield from foto(nombre, 'la mesa desde fuera (%+d al frente, %+d a la derecha); estados %s, caderas %s' % (kf, kr, [str(g.get_editor_property('state')).split('.')[-1] for g in sent], [int(g.sit_drop()) for g in sent]))
                d.set_torch(False)
                jugador().set_actor_location(aqui, False, True)
                unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(giro)
            yield from hasta(lambda: P('mus') and P('mus_sena'), 40.0)
            yield from espera(1.0)
            yield from foto('pro_mus_sena', 'la seña de Peris en la primera mano: %s' % P('mus_sena'))
            yield from hasta(lambda: P('ask'), 15.0)
            yield from espera(0.5)
            yield from foto('pro_mus_mesa', 'la mesa con la pregunta abierta: %s / %s' % (P('ask_question'), [str(x) for x in P('ask_options')]))
            # la segunda mano: la seña falsa, mirando a la puerta
            d.set_editor_property('mus_pace', 0.25)
            t0 = time.time()
            while P('mus') and P('mus_hand') < 2 and time.time() - t0 < 60.0:
                if P('ask'):
                    d.answer_ask(1)
                yield 0.1
            d.set_editor_property('mus_pace', 1.0)
            yield from hasta(lambda: P('mus_hand') == 2 and P('mus_sena'), 20.0)
            yield from espera(1.2)
            peris = guardia('Peris')
            yield from foto('pro_mus_sena_falsa', 'la seña de la segunda mano: %s; falsa %s; giro de cabeza %d' % (P('mus_sena'), P('mus_sena_false'), abs(peris.head_turn()) if peris else -1))

    if 'sentarse' in SOLO:
        # tanda «Pulir»: cómo llegan al taburete, se sientan, lo arriman y, al final, se levantan. No está en la lista
        # de siempre: se pide con --set _fotos_prologo_solo=["sentarse"]
        ST['paso'] = 'sentarse'
        d.prologue_jump(3)
        if (yield from hasta(lambda: P('pro_scene') == 3 and not P('pro_card'), 25.0)):
            mesa = d.mus_table()
            sent = [guardia(n) for n in ('Moya', 'Peris', 'Carmona')]
            a0, a1, a2, a3 = (d.mus_seat_spot(i) for i in range(4))
            fx, fy = a2.x - a0.x, a2.y - a0.y
            n = max(math.hypot(fx, fy), 1.0); fx, fy = fx / n, fy / n
            rx, ry = a1.x - a3.x, a1.y - a3.y
            n = max(math.hypot(rx, ry), 1.0); rx, ry = rx / n, ry / n
            vistas = (('a', -230.0, 260.0), ('b', 250.0, -230.0))

            def fuera(nombre, nota):
                for letra, kf, kr in vistas:
                    ponte(V(mesa.x + fx * kf + rx * kr, mesa.y + fy * kf + ry * kr, mesa.z), V(mesa.x, mesa.y, mesa.z + 70.0), mesa.z)
                    yield from espera(0.25)
                    yield from foto('%s_%s' % (nombre, letra), nota + '; fase/segundo/cadera/apartado %s' % [(g.sit_stage(), round(g.sit_anim_time(), 2), int(g.sit_hip_height()), int(g.sit_back_now())) for g in sent])

            d.set_torch(True)
            # para probar otra inclinación sin compilar: --set _fotos_sit_lean=24 (y entonces solo la foto de sentados)
            lean = getattr(builtins, '_fotos_sit_lean', None)
            if lean is not None:
                for g in sent:
                    g.set_editor_property('sit_lean', float(lean))
            for i in range(0 if lean is not None else 4):
                yield from fuera('pro_sit_%d' % i, 'sentándose, foto %d' % i)
            yield from hasta(lambda: d.mus_sat_count() == 3 and all(g.sit_back_now() < 0.5 for g in sent), 20.0)
            yield from espera(1.5)
            yield from fuera('pro_sit_5', 'sentados y arrimados (%d de 3)' % d.mus_sat_count())
            if lean is None:
                d.mus_rise()
                for i in range(3):
                    yield from espera(0.5)
                    yield from fuera('pro_sit_%d' % (6 + i), 'levantándose, foto %d' % i)
            d.set_torch(False)

    if 'radio' in SOLO:
        ST['paso'] = 'radio'
        if (yield from escena(4)):
            s = sitio('Radio')
            c = sitio('cenicero') or jugador().get_actor_location()
            ponte(hacia(s, c, 210.0), V(s.x, s.y, s.z + 140.0))
            d.set_torch(True)
            yield from espera(1.2)
            yield from foto('pro_radio', 'el radiotelegrafista, con los cascos; piezas %s' % piezas())
            d.set_torch(False)

    if 'jvidal' in SOLO:
        ST['paso'] = 'jvidal'
        if (yield from escena(6)):
            s = sitio('JVidal') or sitio('portillo')
            c = sitio('litera') or jugador().get_actor_location()
            ponte(hacia(s, c, 230.0), V(s.x, s.y, s.z + 130.0))
            d.set_torch(True)
            yield from espera(1.2)
            yield from foto('pro_jvidal', 'J. Vidal en el portillo, con la venda y el petate; piezas %s' % piezas())
            d.set_torch(False)
            if P('ask'):
                d.answer_ask(2)

    if 'bulto' in SOLO:
        ST['paso'] = 'bulto'
        if (yield from escena(8)):
            moya, iba = guardia('Moya'), guardia('Ibarra')
            tram = sitio('trampilla')
            yield from espera(5.0)
            l, f = iba.get_actor_location(), iba.get_actor_forward_vector()
            ponte(V(l.x - f.x * 620.0, l.y - f.y * 620.0, l.z), V(l.x + f.x * 150.0, l.y + f.y * 150.0, l.z + 30.0))
            yield from espera(0.6)
            yield from foto('pro_bulto_patio', 'detrás de los dos, a seis metros: entre ellos %d cm; Moya linterna %s, Ibarra %s' % (
                math.hypot(moya.get_actor_location().x - l.x, moya.get_actor_location().y - l.y), moya.has_flashlight_on(), iba.has_flashlight_on()))
            unreal.GameplayStatics.set_global_time_dilation(mundo(), 3.0)
            yield from hasta(lambda: P('pro_step') >= 1, 120.0)
            unreal.GameplayStatics.set_global_time_dilation(mundo(), 1.0)
            l = moya.get_actor_location()
            ponte(hacia(tram, V(2 * tram.x - l.x, 2 * tram.y - l.y, tram.z), -850.0), V(tram.x, tram.y, tram.z + 90.0))
            yield from espera(5.5)
            yield from foto('pro_bulto_trampilla', 'en la trampilla, con el bulto en el suelo: banderas %s' % sorted(str(x) for x in P('pro_flags')))
            s = sitio('Sordo')
            if s:
                # de frente (mira a la trampilla) y de tres cuartos, a su altura y a dos metros y medio
                base = math.atan2(tram.y - s.y, tram.x - s.x)
                d.set_torch(True)
                for nombre, giro in (('pro_sordo', 25.0), ('pro_sordo_izq', 55.0), ('pro_sordo_der', -50.0)):   # de frente del todo lo tapa el gancho de la grua
                    ang = base + math.radians(giro)
                    ponte(V(s.x + math.cos(ang) * 250.0, s.y + math.sin(ang) * 250.0, s.z), V(s.x, s.y, s.z + 105.0), s.z)
                    yield from espera(1.0)
                    yield from foto(nombre, 'LH-06 en la puerta del hangar, con tu linterna (%+d grados); piezas %s' % (giro, piezas()))
                d.set_torch(False)
            else:
                ST['notas'].append('no hay sitio «Sordo» en pro_spots: %s' % sorted(str(a) for a in P('pro_spots').keys()))
    ST['paso'] = 'fin'
    d.skip_prologue()
    yield 0.5
    les.editor_request_end_play()
    while mundo():
        yield 0.5
    yield 1.0


def _tick(dt):
    try:
        if ST['gen'] is None:
            ST['gen'] = todo(); ST['estado'] = 'fotografiando'
        if time.time() < ST['espera']:
            return
        ST['espera'] = time.time() + next(ST['gen'])
    except StopIteration:
        ST['estado'] = 'terminado'
        unreal.unregister_slate_post_tick_callback(ST['h'])
    except Exception as ex:
        import traceback
        ST['estado'] = 'error: %r' % ex
        ST['notas'].append(traceback.format_exc()[-600:])
        unreal.unregister_slate_post_tick_callback(ST['h'])
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception:
            pass


ST['h'] = unreal.register_slate_post_tick_callback(_tick)
