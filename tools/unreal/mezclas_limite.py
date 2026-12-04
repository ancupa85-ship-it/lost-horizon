"""Arregla las mezclas BS_mover_<persona> cuya muestra de trote cae fuera del eje.

Al cocer la build, el motor da error de carga («Mezcla Espacio BS_mover_peris tiene muestra MF_Unarmed_Jog_Fwd_peris que
no es válido debido a que está fuera de los límites») y con un solo error la cocción falla. La muestra de correr se
ponía justo en el máximo del eje (tools/unreal/animaciones.py, _mezcla), y en dos personas el redondeo la dejaba un pelo
por encima. Aquí el máximo del eje se sube un 2 % por encima de la muestra más rápida, se reconstruyen los segmentos y
se guarda. Se puede pasar las veces que haga falta.

Uso en el editor (sin PIE): py tools/unreal/mezclas_limite.py     Deja el resultado en builtins._mezclas_limite.
"""
import builtins
import unreal

eal = unreal.EditorAssetLibrary
E = {'estado': 'mirando', 'hechas': []}
builtins._mezclas_limite = E
try:
    for a in eal.list_assets('/Game/Tarsis/Anims', recursive=True):
        if '/BS_mover' not in a:
            continue
        bs = unreal.load_asset(a)
        if not isinstance(bs, unreal.BlendSpace):
            continue
        muestras = bs.get_editor_property('sample_data')
        vals = [m.get_editor_property('sample_value').x for m in muestras]
        params = bs.get_editor_property('blend_parameters')
        p0 = params[0]
        mx = p0.get_editor_property('max')
        tope = max(vals) if vals else mx
        if tope * 1.02 > mx:
            bs.modify()
            p0.set_editor_property('max', float(round(tope * 1.02 + 0.5)))
            params[0] = p0
            bs.set_editor_property('blend_parameters', params)
            bs.set_editor_property('sample_data', list(muestras))
            f = getattr(unreal.TarsisGuard, 'rebuild_blend_space', None)
            if f:
                f(bs)
            eal.save_loaded_asset(bs, False)
            E['hechas'].append('%s: muestras %s, maximo %.2f -> %.2f' % (bs.get_name(), [round(v, 2) for v in vals], mx, p0.get_editor_property('max')))
        else:
            E['hechas'].append('%s: bien (muestras %s, maximo %.2f)' % (bs.get_name(), [round(v, 2) for v in vals], mx))
    E['estado'] = 'terminado'
except Exception as ex:
    E['estado'] = 'error: %r' % ex
    raise
