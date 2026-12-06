"""Sonda: qué luces NO caen en el golpe del latido (06-12-2026, remates del Clamor).

Abre un PIE, apunta lo que da cada luz local encendida, dispara el latido, para el tiempo en lo hondo del primer golpe
y vuelve a apuntar. Deja en builtins._sonda_latido las que no han bajado de la mitad, con su sitio y su etiqueta.

    py tools/unreal/remoto/guion.py _sonda_latido 240 C:/LostHorizon/lh-gasp/tools/unreal/sonda_latido.py
"""
import builtins, time
import unreal

S = {'estado': 'arrancando', 'paso': '', 'h': None, 'gen': None, 'espera': 0.0, 'L': []}
builtins._sonda_latido = S


def mundo():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def director(w):
    ds = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Script/PruebaLumen.TarsisDirector'))
    return ds[0] if ds else None


def luces(w):
    # todas las luces locales encendidas, cuelguen de un actor de luz o de cualquier otro (lamparas colgantes, guardias)
    out = {}
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
        try:
            cs = a.get_components_by_class(unreal.LocalLightComponent)
        except Exception:
            cs = []
        for k, c in enumerate(cs):
            if not c or not c.is_visible():
                continue
            i = c.get_editor_property('intensity')
            if i <= 0.0:
                continue
            l = c.get_world_location()
            out['%s#%d' % (a.get_name(), k)] = (i, a.get_class().get_name(), [str(t) for t in a.tags], (round(l.x), round(l.y), round(l.z)), c.get_class().get_name())
    return out


def pasos():
    w = mundo()
    d = director(w)
    try:
        if d.get_editor_property('cine'):
            d.interact()
    except Exception:
        pass
    yield 2.0
    for k in ('codec_calls', 'radio_chat', 'truck'):
        try:
            d.set_editor_property(k, False)
        except Exception:
            pass
    d.set_editor_property('latido_after', 1.0e9)
    d.debug_set_ghost(True)
    yield 3.0
    antes = luces(w)
    S['paso'] = 'latido'
    if not d.start_latido(True):
        S['L'].append('el latido no arranca')
        return
    unreal.GameplayStatics.set_global_time_dilation(w, 0.05)
    t0 = time.time()
    while d.get_editor_property('latido_t') < 0.285 and time.time() - t0 < 60.0:
        yield 0.0
    unreal.GameplayStatics.set_global_time_dilation(w, 0.003)
    yield 0.3
    S['L'].append('latido_t %.3f, clamor_lamp_k %.3f, luces antes %d' % (d.get_editor_property('latido_t'), d.get_editor_property('clamor_lamp_k'), len(antes)))
    ahora = luces(w)
    n = 0
    for k, (i0, lab, tags, pos, cls) in sorted(antes.items(), key=lambda kv: -kv[1][0]):
        i1 = ahora.get(k, (0.0,))[0]
        if i1 > 0.5 * i0:
            n += 1
            S['L'].append('NO CAE %s %s %s %s: %.0f -> %.0f' % (k, cls, tags, pos, i0, i1))
    S['L'].append('no caen %d de %d' % (n, len(antes)))
    # y lo que no es una luz: exposición
    S['L'].append('exposicion: metodo %s' % unreal.SystemLibrary.get_console_variable_int_value('r.DefaultFeature.AutoExposure.Method'))
    unreal.GameplayStatics.set_global_time_dilation(w, 1.0)
    yield 0.5


def _tick(dt):
    try:
        w = mundo()
        if S['estado'] == 'arrancando':
            if w and unreal.GameplayStatics.get_player_pawn(w, 0):
                S['estado'] = 'midiendo'
                S['gen'] = pasos()
            return
        if S['estado'] != 'midiendo' or time.time() < S['espera']:
            return
        try:
            S['espera'] = time.time() + next(S['gen'])
        except StopIteration:
            S['estado'] = 'terminado'
            unreal.unregister_slate_post_tick_callback(S['h'])
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
    except Exception:
        import traceback
        S['estado'] = 'error: %s' % traceback.format_exc()
        unreal.unregister_slate_post_tick_callback(S['h'])
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()


if mundo():
    S['estado'] = 'error: hay un PIE en marcha'
else:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
