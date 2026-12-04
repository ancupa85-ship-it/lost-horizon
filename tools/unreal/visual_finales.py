"""Capturas de los bloques 2 y 3: la jefatura (Alarcon, el encuentro, el expediente) y la tarjeta y el parte de cada final.
builtins._cap_solo = ['jefatura', 'mar', ...] para elegir. Estado en builtins._cap. Imagenes en Saved/Screenshots/WindowsEditor."""
import builtins, math, os, time
import unreal

ST = {'estado': 'arrancando', 'gen': None, 'espera': 0.0, 'h': None, 'notas': []}
builtins._cap = ST
V = unreal.Vector
SOLO = getattr(builtins, '_cap_solo', None) or ['jefatura', 'mar', 'incendio', 'seneca', 'ninive', 'rota']
RES = getattr(builtins, '_cap_res', '1920x1080')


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


def foto(nombre):
    unreal.SystemLibrary.execute_console_command(mundo(), 'HighResShot %s filename="%s"' % (RES, nombre))
    ST['notas'].append(nombre)
    yield 1.6


def mirar(punto):
    p = jugador()
    cam = p.get_component_by_class(unreal.CameraComponent).get_world_location()
    unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, punto))


def tp(x, y, yaw=None):
    p = jugador()
    p.set_actor_location(V(x, y, max(p.get_actor_location().z, 100)), False, True)
    if yaw is not None:
        unreal.GameplayStatics.get_player_controller(mundo(), 0).set_control_rotation(unreal.Rotator(0.0, 0.0, yaw))


def empezar():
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
        d.set_editor_property(k, False)
    for g in guardias():
        g.hold(3600.0)
    d.set_editor_property('papers_rule', True)
    yield from espera(0.5)


def acabar():
    yield 0.5
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
    while mundo():
        yield 0.5
    yield 1.5


def jefatura():
    yield from empezar()
    d = director()
    d.debug_scene('jefatura')
    yield from espera(0.6)
    d.interact()                      # abre con la llave
    yield from espera(4.5)            # que se vaya el cartel de la puerta
    # desde el umbral, sin entrar: Alarcon de espaldas sobre la Vulgata
    tp(900, 3195)
    yield from espera(0.4)
    sp = d.get_editor_property('alarcon_spot')
    mirar(V(sp.x, sp.y, 150))
    yield from espera(1.0)
    yield from foto('b2_jefatura_alarcon_umbral')
    # dentro: el encuentro
    tp(905, 3330)
    yield from espera(0.3)
    mirar(V(sp.x, sp.y, 140))
    yield from espera(1.2)
    yield from foto('b2_jefatura_encuentro')
    ops = [str(x) for x in d.get_editor_property('ask_options')]
    ST['notas'].append('opciones: %s' % ops)
    d.simulate_key('Two')             # la verdad, con tres pruebas: cede
    yield from espera(1.2)
    yield from foto('b2_jefatura_cede')
    yield from espera(9.0)
    # desde el fondo del despacho: Alarcon, la mesa y la puerta
    tp(900, 3700)
    yield from espera(0.3)
    mirar(V(sp.x - 60, sp.y, 120))
    yield from espera(0.8)
    yield from foto('b2_jefatura_desde_dentro')
    # el expediente, abierto (con cuatro pruebas lo dice todo)
    d.set_flag('expediente')
    yield from espera(0.8)
    d.use_item()
    yield from espera(1.2)
    yield from foto('b2_expediente_verdad')
    ST['notas'].append('nivel del expediente %s, pruebas %s' % (d.file_tier(), d.aleph_truth()))
    d.simulate_key('E')
    yield from acabar()
    # el mismo expediente sin pruebas: solo un nombre
    yield from empezar()
    d = director()
    d.set_flag('expediente')
    yield from espera(0.8)
    d.use_item()
    yield from espera(1.2)
    yield from foto('b2_expediente_sin_pruebas')
    yield from acabar()


def tarjeta_y_parte(nombre):
    d = director()
    t0 = tj()
    while not d.get_editor_property('end_card') and tj() - t0 < 12:
        yield 0.1
    yield from espera(2.0)
    yield from foto('b3_final_%s' % nombre)
    d.simulate_key('E')
    yield from espera(1.2)
    yield from foto('b3_parte_%s' % nombre)
    ST['notas'].append('%s: %s por %s' % (nombre, d.ending_title(), d.get_editor_property('end_via')))


def mar():
    yield from empezar()
    d = director()
    d.debug_scene('final_mar')
    yield from espera(1.0)
    d.interact()
    yield from tarjeta_y_parte('mar')
    yield from acabar()


def incendio():
    yield from empezar()
    d = director()
    d.debug_scene('final_incendio')
    yield from espera(0.8)
    d.interact()
    yield from espera(d.get_editor_property('burn_seconds') + 3.5)
    tp(1780, 3640)
    yield from espera(0.3)
    mirar(V(1740, 3232, 150))
    yield from espera(7.0)
    yield from foto('b3_incendio_archivo')
    mirar(V(1930, 3960, 150))
    yield from espera(1.0)
    yield from foto('b3_incendio_archivadores')
    # desde el patio, la jefatura ardiendo de noche: el resplandor y el humo sobre el tejado
    px, py = getattr(builtins, '_cap_patio', (2850, 3350))
    tp(px, py)
    yield from espera(0.4)
    mirar(V(1750, 3600, 650))
    yield from espera(14.0)
    yield from foto('b3_incendio_desde_el_patio')
    tp(3900, 2600)
    yield from espera(0.4)
    mirar(V(1750, 3600, 700))
    yield from espera(1.5)
    yield from foto('b3_incendio_de_lejos')
    bl = d.get_editor_property('boat_loc')
    tp(bl.x, bl.y + 60)
    yield from espera(0.6)
    d.interact()
    yield from tarjeta_y_parte('incendio')
    yield from acabar()


def seneca():
    yield from empezar()
    d = director()
    d.debug_scene('final_seneca')
    yield from espera(4.5)
    el = d.get_editor_property('emisora_loc')
    mirar(V(el.x, el.y, 105))
    yield from espera(0.5)
    d.interact()
    yield from espera(1.0)
    yield from foto('b3_seneca_emisora')
    d.simulate_key('Two')
    yield from tarjeta_y_parte('seneca')
    yield from acabar()


def por_el_control(escena, nombre):
    yield from empezar()
    d = director()
    d.debug_scene(escena)
    yield from espera(1.0)
    e = d.get_editor_property('exit_loc')
    tp(e.x - 100, e.y, 0)
    yield from tarjeta_y_parte(nombre)
    yield from acabar()


def todo():
    for n in SOLO:
        if n == 'jefatura':
            yield from jefatura()
        elif n == 'mar':
            yield from mar()
        elif n == 'incendio':
            yield from incendio()
        elif n == 'seneca':
            yield from seneca()
        elif n == 'ninive':
            yield from por_el_control('final_ninive', 'ninive')
        elif n == 'rota':
            yield from por_el_control('final_rota', 'rota')


def _tick(dt):
    try:
        if ST['gen'] is None:
            ST['gen'] = todo(); ST['estado'] = 'capturando'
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
