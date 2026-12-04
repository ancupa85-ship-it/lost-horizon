"""Fotos sueltas del nivel en PIE, para mirar algo concreto sin jugar hasta allí.

uso (en el editor, sin PIE; desde fuera: py tools/unreal/remoto/guion.py _foto 300 tools/unreal/foto.py --set _foto_lista=<json>):
    builtins._foto_lista = [ {"nombre": "caja_patio", "pos": [2600, 3300], "mira": [3000, 2900, 60]}, ... ]
Cada foto: «nombre» (archivo en Saved/Screenshots/WindowsEditor), «pos» [x, y] o [x, y, z] donde se pone el jugador,
«mira» [x, y, z] a donde mira; opcionales: «dia» (true: de día), «clima» (0 despejado, 1 lluvia, 2 niebla),
«linterna» (true), «agachado» (true), «espera» (segundos de juego antes de disparar; 1,5 de serie), «tercera» (true),
«orden» (una orden de consola antes de la foto), «python» (código que se ejecuta con d = director, antes de esperar).
builtins._foto_res = '2560x1440' cambia la resolución (1920x1080 de serie). builtins._foto_guardias = True deja a los
guardias con su ronda (de serie se quedan quietos y sin ver). Estado en builtins._foto.
"""
import builtins, time
import unreal

ST = {'estado': 'arrancando', 'gen': None, 'espera': 0.0, 'h': None, 'notas': []}
builtins._foto = ST
V = unreal.Vector
LISTA = getattr(builtins, '_foto_lista', None) or []
RES = getattr(builtins, '_foto_res', '1920x1080')
CON_GUARDIAS = bool(getattr(builtins, '_foto_guardias', False))


def mundo():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def director():
    return unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.load_class(None, '/Script/PruebaLumen.TarsisDirector'))[0]


def guardias():
    return unreal.GameplayStatics.get_all_actors_of_class(mundo(), unreal.load_class(None, '/Script/PruebaLumen.TarsisGuard'))


def jugador():
    return unreal.GameplayStatics.get_player_pawn(mundo(), 0)


def tj():
    return unreal.GameplayStatics.get_real_time_seconds(mundo())


def espera(seg):
    t0 = tj()
    while tj() - t0 < seg:
        yield 0.05


def mirar(punto):
    p = jugador()
    cam = p.get_component_by_class(unreal.CameraComponent).get_world_location()
    unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, punto))


def suelo(x, y, z0=600.0):
    h = unreal.SystemLibrary.line_trace_single(mundo(), V(x, y, z0), V(x, y, -200.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [jugador()], unreal.DrawDebugTrace.NONE, True)
    if h:
        return h.to_tuple()[4].z
    return 0.0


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
    for k in ('codec_calls', 'radio_chat', 'talk_rule', 'talk_cross', 'truck'):
        try:
            d.set_editor_property(k, False)
        except Exception:
            pass
    if not CON_GUARDIAS:
        for g in guardias():
            g.hold(3600.0)
    d.show_message('', 0.01)
    dia = False
    for f in LISTA:
        ST['paso'] = f['nombre']
        if bool(f.get('dia', False)) != dia:
            dia = bool(f.get('dia', False))
            d.set_day(dia)
            yield from espera(1.0)
        if 'clima' in f:
            d.set_weather(int(f['clima']))
            yield from espera(1.0)
        p = jugador()
        pos = f['pos']
        z = pos[2] if len(pos) > 2 else suelo(pos[0], pos[1]) + 96.0
        p.set_actor_location(V(pos[0], pos[1], z), False, True)
        yield from espera(0.3)
        if f.get('agachado') and not p.get_editor_property('is_crouched'):
            d.simulate_key('C')
        if f.get('tercera') and not d.third_now():
            d.toggle_third()
        if 'linterna' in f:
            d.set_torch(bool(f['linterna']))
        if f.get('python'):
            exec(f['python'], {'d': d, 'unreal': unreal, 'V': V, 'jugador': jugador, 'guardias': guardias, 'mundo': mundo})
        if f.get('orden'):
            unreal.SystemLibrary.execute_console_command(mundo(), f['orden'])
        m = f.get('mira')
        if m:
            mirar(V(m[0], m[1], m[2]))
        d.show_message('', 0.01)
        yield from espera(float(f.get('espera', 1.5)))
        if m:
            mirar(V(m[0], m[1], m[2]))
            yield from espera(0.15)
        unreal.SystemLibrary.execute_console_command(mundo(), 'HighResShot %s filename="%s"' % (RES, f['nombre']))
        ST['notas'].append(f['nombre'])
        yield 1.6
        if f.get('agachado') and jugador().get_editor_property('is_crouched'):
            d.simulate_key('C')
        if f.get('tercera') and d.third_now():
            d.toggle_third()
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
